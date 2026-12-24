"""GPL expressions computed at run time (task gpl-runtime-expressions).

What no IE action or trigger can express (a cell read into a variable, a distance between two other objects, an ability
score plus a roll, a product of two variables) is written as text and evaluated by Python in the game:

    FixEngineRoom()                                does nothing here, but is queued: see below
    SaveObjectLocation("GLOBALDSX0","",<obj>)      the operands the engine must read, taken by the script itself, so
    GetStat("GLOBALDSX1",<obj>,<stat>)             Myself, LastTalkedToBy, ... mean what they mean there
    SetToken("DSOP",@text)                         the expression (GUIScripts/darksun/DSExpr.py evaluates it)
    SetGlobal("EnginInMaze","GLOBAL",1)
    FixEngineRoom()                                runs Maze.CustomizeArea at once; the value is in DSOV
    SetGlobal("<target>","GLOBAL",0)
    AddGlobals("<target>","DSOV")

All of it is in dlginst.ids, so in a dialog the value is there when the next state is tested. `AddGlobals` last on
purpose: both translators already know that a test of its target must wait (bafbuild cuts, dlgbuild's 'sum' states).

GemRB runs an actor's non-blocking actions in one go (Scriptable::ProcessActions), so two scripts never mix their operands;
the one exception is an actor that still has a walk path, where it stops after each action. A SetGlobal in front of
an empty queue runs by itself, before the queue does (scrinst.ids), so the call starts with an action that never does.

`encode` returns None for whatever it cannot say exactly; the caller then keeps its TODO.
"""
import re

import areaproj, gplir, objid
from plain.dsrc import BREAK, immediate
from translate import core as C
from translate import actions as A

OPERANDS = 16                   # DSX0..DSX15
BIN = {'+': 'add', '-': 'sub', '*': 'mul', '/': 'div', '&': 'and', '|': 'or', '&~': 'clr', '==': 'eq', '!=': 'ne',
       '>': 'gt', '<': 'lt', '>=': 'ge', '<=': 'le', '&&': 'land', '||': 'lor'}
TRUTH = {'==', '!=', '>', '<', '>=', '<=', '&&', '||'}      # the operators that give 0 or 1
REG_X, REG_Y = 1, 2             # gname[1], gname[2]: the cell of the last GETXY object
CALL = ['SetGlobal("EnginInMaze","GLOBAL",1)', 'FixEngineRoom()']


STAT_STATE = 206                # IE_STATE_ID
ABSENT = 999                    # RANGE to an object that is not there


# object texts that never name a party member (ident)
ID_REFS = re.compile(r'"DS\w+"')


class _No(Exception):
    """The expression holds something the runtime cannot read."""


class _Encoder:
    def __init__(self, env, chunk, ctx):
        self.env, self.chunk, self.ctx = env, chunk, ctx
        self.reads = set()          # globals; '@' for the state of a creature
        self.pre, self.slots = [], {}
        self.marks = False          # an operand is an object that may be a party member (translate/fields.py)

    def slot(self, key, acts):
        """The operand slot of `key`, captured by `acts(name)` the first time."""
        if key not in self.slots:
            k = len(self.slots)
            if k >= OPERANDS:
                raise _No('operands')
            self.slots[key] = k
            self.reads.add('@')
            self.pre += acts(f'DSX{k}')
        return self.slots[key]

    def operands(self):
        """The actions that take the operands."""
        mark = [f'SetToken("DSOP",{self.ctx.string_ref("pcs()")})', *CALL] if self.marks else []
        return mark + self.pre

    def point(self, ref):
        return self.slot(('at', ref), lambda n: [f'SetGlobal("{n}","GLOBAL",-1)',
                                                 f'SaveObjectLocation("GLOBAL{n}","",{ref})'])

    def stat(self, ref, stat):
        k = self.slot(('stat', ref, stat), lambda n: [f'GetStat("GLOBAL{n}",{ref},{stat})'])
        return f'g(DSX{k})'

    def ident(self, ref):
        """The DS id of the object that the IE text `ref` names, as a number: the constant of a name, else the stat that
        every converted creature carries it in (tools/objid.py). _No for what may hold an object without that stat: a
        party member (made in character generation), and Myself when no creature runs the actions. An object that is
        not there fails the expression in the game (DSExpr._id): value 0 and a line in the log."""
        m = re.fullmatch(r'"DS(\d+)(?:_\d+)?"', ref)
        if m:
            return m[1]
        if ref == 'Myself':
            owner = self.env.get('_owner')
            if not (owner[1] if owner else C.DIALOG_SPEAKERS):
                raise _No('no creature')
        elif not ID_REFS.fullmatch(ref):
            raise _No('may be a party member')
        k = self.slot(('stat', ref, objid.STAT), lambda n: [f'GetStat("GLOBAL{n}",{ref},{objid.STAT})'])
        return f'id({k})'

    def near(self, ref):
        """Slot of a RANGE side, with a second one that tells a corpse (DS removes the dead: RANGE is 999, as
        core.here_formula). Of an object with copies DS takes the nearest, a name in GemRB only one: _No."""
        m = re.fullmatch(r'"DS(\d+)(?:_\d+)?"', ref)
        if m:
            oid = int(m[1])
            if A.has_copies(oid, self.ctx) or self.placements(oid) > 1:
                raise _No('several copies')
            if ref in C.STORED_NAMES:
                raise _No('hidden in storage')
            return self.point(ref), self.stat(ref, STAT_STATE)
        return self.point(ref), None

    def placements(self, oid):
        """How many of creature `oid` the current region places."""
        area = (getattr(self.ctx, 'areas', None) or {}).get(getattr(self.ctx, 'region', None))
        return sum(1 for a in getattr(area, 'actors', ()) if a['oid'] == oid)

    def geometry(self):
        """x0,y0,scale of the current region's area: area pixels -> DS cells (DSExpr._cell)."""
        area = (getattr(self.ctx, 'areas', None) or {}).get(getattr(self.ctx, 'region', None))
        if area is None:
            raise _No('no area')
        p = areaproj.of(area, self.ctx.scale)
        if p.iso:
            raise _No('iso area')
        return f'{p.crop[0]},{p.crop[1]},{p.scale}'

    def corners(self, region):
        """The area of `region` for DSExpr's points: crop box and scale (driver.Ctx.point)."""
        area = (getattr(self.ctx, 'areas', None) or {}).get(region)
        if area is None:
            raise _No('no area')
        p = areaproj.of(area, self.ctx.scale)
        if p.iso:
            raise _No('iso area')
        return ','.join(str(v) for v in (*p.crop, p.scale))

    def cell(self, axis, ref):
        return f'{"cy" if axis else "cx"}({self.point(ref)},{self.geometry()})'

    def creature(self, e):
        """IE text of an object the engine finds as an actor; None-safe (scenery has no actor: _No)."""
        ref = C.obj_ref(C.unwrap(e), self.env, self.chunk)
        if ref is None:
            raise _No('object')
        owner = self.env.get('_owner')
        if ref == 'Myself' and owner and not owner[1]:
            raise _No('an area has no place')
        m = ref.strip('"')
        if m.startswith('DS') and m[2:].isdigit() and not self.ctx.placed_actor(int(m[2:])) \
                and int(m[2:]) not in getattr(self.ctx, 'templates', ()):
            raise _No('scenery')
        return ref

    def var(self, e):
        _, kind, idx = e
        if kind == 'gname':
            if idx in C.GNAME_STATIC:
                return str(C.GNAME_STATIC[idx])
            if idx in (REG_X, REG_Y):
                at = self.env.get('getxy') or self.env.get('_reg_getxy')
                if not at:
                    raise _No('no GETXY')
                return self.cell(idx - REG_X, at)
            if idx == C.REG_MONEY:
                self.reads.add('@')
                return 'money()'
            raise _No('register')
        key = C.var_key(e, self.chunk)
        v = self.env.get(key)
        name = C.var_name(kind, idx, self.chunk)
        kept = self.env.get('_cellvar', {}).get(key)
        if kept and v is C.OPAQUE:                      # gname[1|2] +- n, never written (actions.cell_var)
            axis, off, ref = kept[:3]
            return f'add({self.cell(axis, ref)},{off})'
        # OPAQUE: the global was never written with the value, so reading it would be wrong
        if name is None or v is C.OPAQUE or any(f'_{p}{key}' in self.env for p in ('lin', 'mask', 'randx', 'cases')):
            raise _No('unknown variable')
        if isinstance(v, tuple):
            raise _No('object or bits in a variable')
        self.reads.add(name)
        return f'g({name})'

    def field(self, e):
        from translate import fields
        text = fields.read(self, e)
        if text is not None:
            return text
        o, path = C.field_obj(e[1], self.env), C.fpath(e)
        if path not in C.ABILITY_STAT:
            raise _No('field')
        if o is None or (o[0] == 'id' and not o[2]):
            raise _No('field of no creature')
        return self.stat(o[1] if o[0] == 'ref' else 'Myself', C.ABILITY_STAT[path])

    def call(self, ins):
        if ins.name == 'RAND':
            if C.static(ins.args[0], self.env, self.chunk) == 0:
                return '0'
            return f'rand({self(ins.args[0])})'
        if ins.name == 'RANGE':
            a, b = (self.creature(x) for x in ins.args[:2])
            owner = self.env.get('_owner')
            me = f'"DS{owner[0]}"' if owner and owner[1] else 'Myself'
            if (me if a == 'Myself' else a) == (me if b == 'Myself' else b):
                raise _No('an object and itself, or another copy of it')
            (ka, da), (kb, db) = self.near(a), self.near(b)
            dead = [f'and({d},{C.STATE_DEAD})' for d in (da, db) if d]
            out = f'range({ka},{kb},{self.geometry()})'
            for d in dead:                  # a corpse is no object any more
                out = f'if({d},{ABSENT},{out})'
            return out
        from translate import fields
        if ins.name in ('NAMETONUM', 'NUMTONAME'):
            return fields.object_number(self, ('call', ins))
        if ins.name == 'REQUEST' and C.GAME == 'ds2' and ins.args[0] == ('num', 48):      # GET_FIELD
            base, f = fields.base_of(ins.args[1]), C.static(ins.args[2], self.env, self.chunk)
            if base is None or not isinstance(f, int):
                raise _No('field of a computed object')
            return self.field(('field', base, (f,)))
        text = fields.item_call(self, ins)
        if text is None:
            raise _No(ins.name)
        return text

    def __call__(self, e):
        e = C.unwrap(e)
        v = C.static(e, self.env, self.chunk)
        if isinstance(v, int):
            return str(int(v))
        t = e[0]
        if t in ('var', 'bin'):
            from translate import fields
            held = fields.held_count(self, e)
            if held is not None:
                return held
        if t == 'var':
            return self.var(e)
        if t == 'field':
            return self.field(e)
        if t == 'call':
            return self.call(e[1])
        if t == 'toggle':
            return f'not({self(e[1])})'
        if t == 'bin':                      # left to right: GPL has no precedence
            items, start = e[1], 0
            for i in range(3, len(items), 2):   # `a && b < 2`: a truth value, 0 or 1, is below 2 whatever a and b are
                k = C.static(items[i + 1], self.env, self.chunk)
                if items[i] == '<' and items[i - 2] in TRUTH and isinstance(k, int) and k > 1:
                    start = i + 1
            out = '1' if start else self(items[0])
            for op, x in zip(items[start + 1::2], items[start + 2::2]):
                if op not in BIN:
                    raise _No(op)
                out = f'{BIN[op]}({out},{self(x)})'
            return out
        raise _No(t)


def encode(e, env, chunk, ctx):
    """-> (actions that take the operands, expression text, what it reads), or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = enc(e)
    except _No:
        return None
    return enc.operands(), text, frozenset(enc.reads)


def store(target, e, env, chunk, ctx):
    """(actions that put the value of `e` into the global `target`, what it reads), or None."""
    got = encode(e, env, chunk, ctx)
    if got is None:
        return None
    pre, text, reads = got
    return _call(pre, text, ctx) + \
        [f'SetGlobal("{target}","GLOBAL",0)', f'AddGlobals("{target}","DSOV")'], reads


_READS = {}         # action that names a call's text -> the variables the text reads (read_names)


def _call(pre, text, ctx):
    token = f'SetToken("DSOP",{ctx.string_ref(text)})'
    _READS[token] = frozenset(re.findall(r'\bg\((\w+)\)', text))
    return CALL[1:] + pre + [token] + CALL


def read_names(actions):
    """The variables that the calls among `actions` read. Their names are in the strings, not in the actions: what
    drops a write nothing reads (keep_read_resets, drop_dead_copies) asks here."""
    return {n for a in actions for n in _READS.get(a, ())}


def keep_locals(keys, prefix):
    """GPL locals are GLOBALs that every handler of their chunk shares, and any of them clears them as it starts. A
    handler that waits a tick for a computed test keeps its own values in `prefix`_<local> (GPL 143: creature 88
    walked to the cell (0, 0) that DS29's handler had left). -> (actions before the wait, actions after it)"""
    save, load = [], []
    for k in keys:
        name = C.var_name(*k)
        own = f'{prefix}_{name}'
        save += [f'SetGlobal("{own}","GLOBAL",0)', f'AddGlobals("{own}","{name}")']
        load += [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{own}")']
    return save, load


def orders(x, y, actions, env, chunk, ctx, region=None):
    """`actions` (written as for a fixed cell, with [@] for the point) at the computed cell (x, y) of `region` (this one
    when None) -> actions, or None. The area runs them right after this one."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'pt({enc(x)},{enc(y)},{enc.corners(ctx.region if region is None else region)})'
    except _No:
        return None
    return _call(enc.operands(), '|'.join([text, *actions]), ctx)


def orders_at(var, actions, ctx):
    """... at the point an earlier `keep_point` / `keep_code` put into the global `var`."""
    return _call([], '|'.join([f'g({var})', *actions]), ctx)


def keep_point(var, x, y, env, chunk, ctx):
    """Put the point of the computed cell (x, y) into the global `var` -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'pt({enc(x)},{enc(y)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc.operands(), text, ctx) + [f'SetGlobal("{var}","GLOBAL",0)', f'AddGlobals("{var}","DSOV")']


def keep_code(var, code, env, chunk, ctx):
    """... of DS2's cell code x * 1000 + y."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'code({enc(code)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc.operands(), text, ctx) + [f'SetGlobal("{var}","GLOBAL",0)', f'AddGlobals("{var}","DSOV")']


def create(cre, x, y, env, chunk, ctx):
    """Creature `cre` at the computed cell (x, y), in this queue: what follows may name it -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'tp({enc(x)},{enc(y)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc.operands(), text, ctx) + [f'CreateCreatureAtLocation("GLOBALDSOV","{cre}")']


def walker(who, env, ctx):
    """IE text by which the area can name creature `who` of this script, or None."""
    if who == 'Myself':
        owner = env.get('_owner')
        if not owner or not owner[1] or A.has_copies(owner[0], ctx):
            return None
        return f'"DS{owner[0]}"'
    return who if re.fullmatch(r'"DS\w+"|Player[1-6]', who or '') else None


def save_cells(env, ctx):
    """The variables that hold a GETXY cell only in `env` (actions.cell_var) into their globals: a resumed unit no longer
    knows the object. -> actions"""
    out = []
    for key, (axis, off, ref) in ((k, c[:3]) for k, c in sorted(env.get('_cellvar', {}).items())):
        name = C.var_name(key[0], key[1], key[2] if len(key) > 2 else None)
        if env.get(key) is not C.OPAQUE or name is None:
            continue
        enc = _Encoder(env, None, ctx)
        try:
            text = f'add({enc.cell(axis, ref)},{off})'
        except _No:
            continue
        out += _call(enc.operands(), text, ctx) + [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","DSOV")']
    return out


def assign(tgt, val, env, chunk, ctx, stale):
    """`tgt = val` for a numeric variable -> actions (tgt's value is then `stale`: C.STALE in scripts; in dialogs
    unknown, its write pending), or None."""
    if tgt[0] != 'var' or tgt[1] == 'gname' or tgt[1] in ('gstr', 'lstr'):
        return None
    name = C.var_name(tgt[1], tgt[2], chunk)
    got = store(name, val, env, chunk, ctx) if name else None
    if got is None:
        return None
    key = C.var_key(tgt, chunk)
    env.pop(key, None)
    env.pop(f'_cases{key}', None)
    if stale is not None:
        env[key] = stale
    return got[0]


def step(tgt, op, amt, env, chunk, ctx):
    """`tgt op= amt` for a numeric variable, `env` as it is before the step -> (actions, what they read), or None."""
    if tgt[0] != 'var' or tgt[1] in ('gname', 'gstr', 'lstr'):
        return None
    name = C.var_name(tgt[1], tgt[2], chunk)
    return store(name, ('bin', (tgt, op, amt)), env, chunk, ctx) if name else None


def renaming(ins, addr):
    """The instruction at `addr` is in a WHILE whose body gives an object another id (`other.72 = name(-270)`, DS1
    GPL 104@0x083e): in DS each pass takes the copy it found out of the test. Names are fixed here, so a distance
    computed again would find the same one for ever."""
    for i in ins:
        if i.name == 'WHILE' and i.addr <= addr < gplir.addr_of(i.args[0]):
            if any(j.name in ('SET', 'SETRECORD') and j.args[0][0] == 'field' and C.fpath(j.args[0]) == C.F_ID
                   for j in ins if i.addr < j.addr < gplir.addr_of(i.args[0])):
                return True
    return False


def test_name(chunk, addr):
    """The global that holds the truth of the condition at (chunk, addr)."""
    return f'DSJ{chunk}_{addr:X}'


def test(e, env, chunk, addr, ctx, ins):
    """(actions, formula to test once they ran, what it reads) for a condition no trigger can express, or None."""
    if renaming(ins, addr):
        return None
    name = test_name(chunk, addr)
    got = store(name, ('bin', (e, '!=', ('num', 0))), env, chunk, ctx)
    return None if got is None else (got[0], ('not', ('lit', f'Global("{name}","GLOBAL",0)')), got[1])


# actions that leave every creature where and as it is: a call may run ahead of them
_HARMLESS = re.compile(r'(?:SetGlobal|BitGlobal|AddGlobals|IncrementGlobal|Global\w+|SetGlobalTimer|SetToken\w*|'
                       r'AddJournalEntry|PlaySound\w*|DisplayString\w*|SetDialog|SetName|SetRegularNameStrRef)\(')


def before_page(actions, call, reads):
    """A dialog transition's `actions` plus a `call` whose result the next page tests -> the list, or None. GemRB runs
    the list before that page only when all of it (or all up to a BreakInstants) is in dlginst.ids; otherwise the call
    goes in front, if nothing it passes changes what it reads."""
    if immediate(actions + call):
        return actions + call
    head, rest = [], actions
    if BREAK in actions:
        head, rest = actions[:actions.index(BREAK)], actions[actions.index(BREAK) + 1:]
    for a in rest:
        if '@' in reads and not _HARMLESS.match(a) or reads & set(re.findall(r'"(\w+)"', a)):
            return None
    return head + call + [BREAK] + rest if immediate(head + call) else None
