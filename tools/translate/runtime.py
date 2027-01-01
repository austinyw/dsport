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

import areaproj, gplir, objid, spells
from plain.dsrc import BREAK, immediate
from translate import core as C
from translate import actions as A
from translate import gamelevel, idvars, loops

OPERANDS = 64                   # DSX0..DSX63
BIN = {'+': 'add', '-': 'sub', '*': 'mul', '/': 'div', '&': 'and', '|': 'or', '&~': 'clr', '==': 'eq', '!=': 'ne',
       '>': 'gt', '<': 'lt', '>=': 'ge', '<=': 'le', '&&': 'land', '||': 'lor'}
TRUTH = {'==', '!=', '>', '<', '>=', '<=', '&&', '||'}      # the operators that give 0 or 1
ORDER = {'>': '<', '<': '>', '>=': '<=', '<=': '>='}
REG_X, REG_Y = 1, 2             # gname[1], gname[2]: the cell of the last GETXY object
CALL = ['SetGlobal("EnginInMaze","GLOBAL",1)', 'FixEngineRoom()']


NUMBERED = '_number'            # env[NUMBERED + '8']: the text of the id that gname[8] holds (onecall._Sum)
IN_PACK = '_in_pack'            # env has it inside a walk over someone's things (gname[11]; onecall._Sum.things)
SPOKE_AT = 'DSSPKAT'            # where the creature stood that started the dialog (bafbuild.start_dialog)


def _sides(ins):
    """The two objects of each distance or sight query in `ins`."""
    from translate.byid import _calls
    return [[C.unwrap(a)[:3] for a in c.args[:2]] for c in _calls(ins) if c.name in ('RANGE', 'NEXTTO', 'GET_LOS')]


def speaker_query(ins):
    """Does `ins` measure from gname[6|7] to an object it names? A dialog must then know which copy started it."""
    return any(s[k][:2] == ('var', 'gname') and s[k][2] in (6, 7) and s[1 - k][0] == 'name' for s in _sides(ins) for k in (0, 1))


def clicked_place(ins):
    """Does `ins` read the place of gname[7]: a query on it, GETXY, or a GIVE of a new item, which the port lays there?"""
    g7 = ('var', 'gname', 7)
    if ins.name == 'GIVE' and C.unwrap(ins.args[2])[:3] == g7 and ins.args[3] == ('num', 9999):
        return True
    return any(g7 in s and any(x[0] == 'name' for x in s) for s in _sides(ins)) or \
        ins.name == 'GETXY' and C.unwrap(ins.args[0])[:3] == g7


# condition 26, which no IE state stands for, and the spell that gives it (spells.ds2_find_traps: effects of its own for 3 turns)
DETECT_TRAPS, FIND_TRAPS = 26, 134
PEEL = 8                       # copies that may share one name (objects a script makes) a query looks at


# object texts that never name a party member (ident)
ID_REFS = re.compile(r'"DS\w+"')


class _No(Exception):
    """The expression holds something the runtime cannot read."""


class _Encoder:
    def __init__(self, env, chunk, ctx):
        self.env, self.chunk, self.ctx = env, chunk, ctx
        self.reads = set()          # globals; '@' for the state of a creature
        self.pre, self.slots = [], {}
        self.post = []              # after the call
        self.several = False        # does a query measure to an object that can have copies?
        self.anywhere = False       # does the test only ask whether b is in the region (C.REGION_REACH)?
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

    def now(self, ref):
        """The name `ref` goes by while its copies are renamed (copies): the newest, as a lookup of `ref` finds."""
        new = ref[:-1] + '_P1"'
        return new if ('at', new) in self.slots else ref

    def operands(self):
        """The actions that take the operands."""
        mark = [f'SetToken("DSOP",{self.ctx.string_ref("pcs()")})', *CALL] if self.marks else []
        return mark + self.pre

    def point(self, ref):
        ref = self.now(ref)
        return self.slot(('at', ref), lambda n: [f'SetGlobal("{n}","GLOBAL",-1)',
                                                 f'SaveObjectLocation("GLOBAL{n}","",{ref})'])

    def spoke_at(self):
        """... of the copy that started this dialog; the game stands still since."""
        return self.slot(('spoke',), lambda n: [f'SetGlobal("{n}","GLOBAL",0)', f'AddGlobals("{n}","{SPOKE_AT}")'])

    def stat(self, ref, stat):
        if ref == loops.ME:
            return f'mst({stat})'
        ref = self.now(ref)
        k = self.slot(('stat', ref, stat), lambda n: [f'GetStat("GLOBAL{n}",{ref},{stat})'])
        return f'g(DSX{k})'

    def objects(self, e, source=False):
        """DSExpr's of(...) for one side of a query (RANGE, NEXTTO, GET_LOS): what DS would look at. A name matches
        every living copy: those an area places have names of their own (actors.instance_name), the ones scripts make
        share DS<oid>, which finds the newest only (copies). An index register holds one object. source: only the
        first match counts, so the oldest copy goes first."""
        e = C.unwrap(e)
        ref = C.obj_ref(e, self.env, self.chunk)
        if ref == loops.ME:
            return 'of(n(member()))'
        if ref is None:
            if e[:3] == ('var', 'gname', 7) and self.env.get('_click_host') is not None:
                return self.clicked()
            return self.computed_object(e)
        if self.env.get('_spoke_at') and e[:2] == ('var', 'gname') and e[2] in (6, 7) and ref == C.GNAME_OBJECT.get(e[2]) \
                and not self.env.get(f'_reg{e[2]}'):
            return f'of({self.spoke_at()})'
        owner = self.env.get('_owner')
        one = e[0] != 'name'                  # a register: one object, not all of its kind
        if ref == 'Myself' and owner and not owner[1]:
            return self.scenery(owner[0], one)
        m = re.fullmatch(r'"DS(\d+)((?:_\d+)?)"', ref)
        if not m:
            return f'of({self.point(ref)})'                   # the party, or the script's own creature
        oid = int(m[1])
        if oid in C.ITEMS:
            raise _No('item')                 # in a pack or on the ground, no creature of that name
        if not self.ctx.placed_actor(oid) and not self.ctx.is_made(oid):
            near = self.found_from(e, ref) if one and self.ctx.times_placed(self.ctx.region, oid) > 1 else None
            if near:
                return f'of(c({near},{self.scenery(oid, False)}))'
            return self.scenery(oid, one)
        if m[2]:
            return f'of(o({self.point(ref)},{ref[1:-1]}))'
        placed, made = self.ctx.copies(oid)
        if one:                               # the copy every order to this register goes to
            if placed > 1:
                near = self.found_from(e, ref)
                if not near:
                    raise _No('which copy')
                return f'of(c({near},{self.copies(oid, placed, PEEL if made else 1, source)}))'
            return f'of(o({self.point(ref)},DS{oid}))'
        return self.copies(oid, placed, PEEL if made else 1, source)


    def found_from(self, e, ref):
        """of(...) of the object that the RANGE which put a match into register `e` measured from: the register holds the
        copy nearest to it. None when that is not known."""
        near = self.env.get(f'_reg{e[2]}_near') if e[:2] == ('var', 'gname') else None
        owner = self.env.get('_owner')
        if not near or near == ref or not re.fullmatch(r'Player1|Myself|"DS\w+"', near) or \
                near == 'Myself' and owner and not owner[1]:
            return None
        return f'of({self.point(near)})'

    def computed_object(self, e):
        """... whose id only the game knows: gname[12] that an earlier script set, NUMTONAME of a variable. DSExpr finds
        its place by the id (_by_id)."""
        from translate import fields
        if e[:2] == ('var', 'gname') and e[2] not in (C.REG_OTHER, C.REG_OTHER1) and not self.env.get(NUMBERED + str(e[2])) or e[0] not in ('var', 'call', 'field'):
            raise _No('object')
        if e[0] == 'call' and e[1].name != 'NUMTONAME':
            raise _No('object')
        self.reads.add('@')
        return f'of(n({fields.object_number(self, e)}))'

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

    def clicked(self):
        """gname[7], the scenery whose LOOK or USE handler this is. One of several: the one the party stands at."""
        oid = self.env['_click_host']
        if C.GAME == 'ds1' and self.ctx.times_placed(self.ctx.region, oid) > 1:
            return f'of(c(of({self.point("Player1")}),{self.scenery(oid, False)}))'
        return self.scenery(oid, True)

    def scenery(self, oid, one):
        """An object no actor stands for: where the region has it (tools/cellmap.py)."""
        at = self.env.get('_click_at')
        if one and at and oid == self.env.get('_click_host'):      # the copy whose click started this dialog
            return 'of(' + str(self.slot(('clicked',), lambda n: [
                f'SetGlobal("{n}","GLOBAL",0)', f'AddGlobals("{n}","{at}")'])) + ')'
        if one and self.ctx.times_placed(self.ctx.region, oid) != 1:
            raise _No('which of the scenery')
        if oid in getattr(self.ctx, 'transformed', ()) or f'"{C.obj_script_name(oid)}"' in C.STORED_NAMES:
            raise _No('scenery that comes and goes')
        self.reads.add('@')
        return f'of(e({oid}))'

    def copies(self, oid, placed, shared, source):
        """`shared` copies may bear the name DS<oid> itself: each gives it up once its place is read, so the next one
        answers to it (as instances._peel), and gets it back after the call (self.post)."""
        me, out = f'DS{oid}', []
        self.several |= placed > 1 or shared > 1
        for k in range(1, shared + 1) if shared > 1 else ():
            name = f'{me}_P{k}'
            out.append((self.slot(('at', f'"{name}"'), lambda n: [
                f'SetGlobal("{n}","GLOBAL",-1)', f'SaveObjectLocation("GLOBAL{n}","","{me}")',
                f'SetScriptName("{me}","{name}")']), name))
            back = f'SetScriptName("{name}","{me}")'
            if back not in self.post:
                self.post.append(back)
        if shared == 1:
            out.append((self.point(f'"{me}"'), me))
        out = out[::-1] + [(self.point(f'"{me}_{k}"'), f'{me}_{k}') for k in range(2, placed + 1)]
        return 'of(' + ','.join(f'o({k},{n})' for k, n in out) + ')'

    def source(self, a, b, refs):
        """The side of a query it measures from. Where the distance itself does not matter (`< 900`), any place in the
        region does for one of several copies: that of a match of b, which then is not counted, or the party's."""
        try:
            return self.objects(a, True)
        except _No:
            if not self.anywhere or refs[0] is None or b[0] != 'name':
                raise
        return self.objects(b, True) if refs[0] == refs[1] else f'of({self.point("Player1")})'

    def query(self, ins):
        """RANGE(a, b) and NEXTTO(a, b), the same below 2, and GET_LOS(a, b, r)."""
        a, b = (C.unwrap(x) for x in ins.args[:2])
        refs = [C.obj_ref(x, self.env, self.chunk) for x in (a, b)]
        owner = self.env.get('_owner')
        me = f'"DS{owner[0]}"' if owner and owner[1] else None
        # an id only the game knows can be anybody's, the source's too: _pairs then leaves out the match at its place
        same = refs[0] == refs[1] or 'Myself' in refs and me in refs or None in refs
        if refs[0] == refs[1] == 'Player1' and {C._reg_side(a), C._reg_side(b)} == {5, 6}:
            # a USE handler: gname[6], who used the object, is the active member, and a query leaves its source out
            # (GPL 87@0x0f3e, shared with the mind flayers' sight handler, where gname[6] is one of them)
            return '0' if ins.name in ('GET_LOS', 'NEXTTO') else '999'
        if same and b[0] != 'name' and (None not in refs or a == b):
            raise _No('an object and itself')                 # two registers
        # both by name (bafbuild writes a register it knows as the name): DS leaves the source out, so this asks for
        # another copy (GPL 38@0x0592). With three or more the distance can be that of another pair
        source = self.source(a, b, refs)
        # GPL 15@0248/025e: SET_OTHER(gname[8]) uses the RANGE winner's
        # field 7 in GPL 9, even if the last LOOK was on another grate.
        if C.GAME == 'ds2' and self.chunk == 15 and ins.name == 'RANGE' and refs[1] in ('"DS3090"', '"DS3091"'):
            return f'grate({source},{refs[1][3:-1]},{self.geometry()})'
        # The dying rock's check for the summoned 208 matches _damage_actions.
        if C.GAME == 'ds2' and refs[1] == '"DS208"' and re.fullmatch(r'of\(e\(50(?:3[5-9]|4[01])\)\)', source):
            target = f'of(o({self.point(refs[1])},{refs[1][1:-1]}))'
        else:
            target = self.objects(b)
        args = f'{source},{target},{int(same)},{self.geometry()}'
        if ins.name == 'GET_LOS':
            self.reads.add('%sight')
            return f'los({self(ins.args[2])},{args})'
        return f'near({args})' if ins.name == 'RANGE' else f'lt(near({args}),2)'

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
        if ref == loops.ME:                   # a member of the party, in a loop over it (translate/loops.py)
            return f'{"my" if axis else "mx"}({self.geometry()})'
        here = self.env.get('_click_here')
        if here is not None and ref == f'"{C.obj_script_name(here)}"' and not self.ctx.placed_actor(here):
            ref = 'Myself'                    # the clicked copy of scenery: its script runs on the info point (GPL 9@0x0399)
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
                if not at and self.env.get(C.CELL_OF) == C.REG_OTHER1:          # SET_OTHER in an earlier script
                    self.reads |= {C.OTHER1_GLOBAL, '@'}
                    return f'n{"y" if idx == REG_Y else "x"}(of(n(g({C.OTHER1_GLOBAL}))),{self.geometry()})'
                if not at and self.env.get(C.CELL_OF) == 7 and self.env.get('_click_host') is not None:
                    return f'n{"y" if idx == REG_Y else "x"}({self.clicked()},{self.geometry()})'
                if not at:
                    raise _No('no GETXY')
                return self.cell(idx - REG_X, at)
            if idx == C.REG_MONEY:
                self.reads |= {'@', '$'}
                return 'money()'
            if idx == C.REG_REGION and C.DIALOG_CELLS is not None:
                self.reads.add('DS_AREA')     # every region's init stores it (core._region_cmp, bafbuild.AREA_VAR)
                return 'sub(g(DS_AREA),1000)'
            if idx == C.CLOCK[2]:
                return self.now_seconds()
            raise _No('register')
        key = C.var_key(e, self.chunk)
        v = self.env.get(key)
        name = C.var_name(kind, idx, self.chunk)
        kept = self.env.get('_cellvar', {}).get(key)
        if kept and v is C.OPAQUE:                      # gname[1|2] +- n, never written (actions.cell_var)
            axis, off, ref = kept[:3]
            return f'add({self.cell(axis, ref)},{off})'
        if name is None:
            raise _No('unknown variable')
        if name in (getattr(self.ctx, 'clock', None) or {}):
            return self.time(name, key)
        # OPAQUE: the global was never written with the value, so reading it would be wrong
        if (v is C.OPAQUE or any(f'_{p}{key}' in self.env for p in ('lin', 'mask', 'randx', 'cases'))) \
                and not self.held(key, v):
            if self.env.get(f'_callv{key}'):              # a query whose objects are the same still: asked again
                return self(self.env[f'_callv{key}'])
            raise _No('unknown variable')
        if isinstance(v, tuple) and not (C.is_bits(v) or C.is_flag(v)):       # these two are in the global as well
            raise _No('object in a variable')
        self.reads.add(name)
        return f'g({name})'

    def held(self, key, v):
        """Is the value in the variable's global once the actions queued so far have run, though no trigger may ask it
        yet? The call goes behind them (before_page), or a script cuts first. The marks that say so: `_sum` (an
        arithmetic write, core.forget_bits; DialogBuilder.do_set), a condstore assignment, a copy (core.copy_set), a
        roll (core.rand_global_set; a saving throw's own test is another matter), a masked copy
        (core.masked_set_actions)."""
        env = self.env
        if not C.MORE_VALUES or f'_lin{key}' in env or f'_save{key}' in env or f'_srch{key}' in env:
            return False
        cases = env.get(f'_cases{key}')
        if cases is not None and cases[:1] not in (('cond',), ('flagsum',)):
            return False
        return v is not C.OPAQUE or f'_sum{key}' in env or cases is not None or f'_randx{key}' in env \
            or f'_copyu{key}' in env

    def now_seconds(self):
        """gname[9], the DS clock: GemRB's game time in DS seconds (core.CLOCK_TICKS), its zero apart. Scripts only
        use differences of it; a timer set to expire at once holds the game time in ticks."""
        k = self.slot(('now',), lambda n: [f'SetGlobalTimer("{n}","GLOBAL",0)'])
        return f'div(g(DSX{k}),{C.CLOCK_TICKS})'

    def time(self, name, key):
        """A variable that holds a clock time: the port keeps it as timers (core.clock_set), `time + K` each. A
        variable never set is 0, and so are its timers."""
        if f'_randx{key}' in self.env or name in C.CLOCK_SCALED:
            raise _No('unknown time')
        K = min(self.ctx.clock[name], key=lambda k: (k < 0, abs(k)))     # one below 0 is cut off at `now` (clock_set)
        if K < 0:
            raise _No('time of the past')
        t = C.clock_timer(name, K)
        self.reads.add(t)
        return f'if(g({t}),sub(div(g({t}),{C.CLOCK_TICKS}),{round(K)}),0)'

    def population(self, ins):
        """DS2 REQUEST(20, -, a, -), the creatures of the region with an allegiance bit of a. DSUN.EXE ovr35+0x1a15
        (file 0x8d7d5): over the combat records in slots 5..0x13f (the party's four are below), one more for each
        with `a == 0` or `a & <byte +0x15>`, the allegiance's number (SET_FIELD 23, `who` is not read). The faction
        mark of every creature (CRE SPECIFIC, core.ds2_specific) tells the numbers 2..11 apart."""
        a = C.static(ins.args[2], self.env, self.chunk)
        if not isinstance(a, int):
            raise _No('request')
        self.reads.add('@')
        return f'count({a & 15 if a else 15})'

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
        if ins.name == 'BITSNOOP':              # (v & k) == k (core.bitsnoop_formula)
            v, k = (self(a) for a in ins.args[:2])
            return f'eq(and({v},{k}),{k})'
        if ins.name in C.REG_SETTING_CALLS:
            return self.query(ins)
        if ins.name == 'READORDERS':
            oid = C.obj_id(ins.args[0], self.env, self.chunk)
            if oid is not None:
                self.reads.add(C.order_var(oid))
                return f'g({C.order_var(oid)})'
            if C.unwrap(ins.args[0])[:3] == ('var', 'gname', C.REG_OTHER1):      # SET_OTHER leaves the id in a global
                self.reads |= {C.OTHER1_GLOBAL, '@'}
                return f'order(g({C.OTHER1_GLOBAL}))'
            raise _No('orders of an unknown object')
        if idvars.is_monster(ins):
            return self.monster(ins)
        if gamelevel.is_level(ins):
            self.reads.add('@')
            return 'level()'
        if ins.name == 'REQUEST' and C.GAME == 'ds2' and ins.args[0] == ('num', 20):
            return self.population(ins)
        if ins.name == 'REQUEST' and C.GAME == 'ds2' and ins.args[0] == ('num', 45):
            # These value expressions poll scenery (including 3511's placed proxies).
            # No pending walk or timed SCMD in the port. Keep unknown targets explicit.
            if self.chunk in (1, 9, 45, 101, 185):
                return '0'
            raise _No('REQUEST 45 animation of another object')
        if ins.name == 'REQUEST' and C.GAME == 'ds2' and [C.unwrap(a) for a in ins.args[:3]] == \
                [('num', 24), ('var', 'gname', 5), ('num', DETECT_TRAPS)]:     # GPL 9@0x0fdc, 137@0x02fb
            self.reads.add('@')
            return f'under({spells.resref(FIND_TRAPS)})'
        if ins.name == 'REQUEST' and ins.args[0] == ('num', 3) and C.unwrap(ins.args[1]) in C.PARTY_CHECK_WHO \
                and (stat := C.DS_SKILL_STAT.get(C.static(ins.args[2], self.env, self.chunk))) is not None:
            self.reads.add('@')               # as core.skill_check_formula, with a situation that a variable holds
            return f'skill({stat},{C.SKILL_PASS},{self(ins.args[3])})'
        if ins.name == 'STRING_COMPARE':                 # two string variables: is this member the speaker (GPL 278@0x029b)?
            names = [C.token_name(a[1], a[2], self.chunk) for a in map(C.unwrap, ins.args[:2])
                     if a[0] == 'var' and a[1] in ('gstr', 'lstr')]
            if len(names) != 2:
                raise _No('string')
            self.reads |= set(names)
            return f'same({",".join(names)})'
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

    def monster(self, ins):
        """DS1 REQUEST(8, who, a, b) (idvars): the region's ten {creature, strength} and the strength after them."""
        a, b = (C.static(x, self.env, self.chunk) for x in ins.args[2:4])
        region = C.static(('var', 'gname', C.REG_REGION), self.env, self.chunk)
        region = region if isinstance(region, int) else getattr(self.ctx, 'region', None)
        if not isinstance(a, int) or not isinstance(b, int):
            raise _No('request')
        row = idvars.MONSTERS.get(idvars.ANY_REGION if b else region)
        if row is None:
            return '0'
        self.reads.add('@')
        return f'{"monsters" if a else "monster"}({",".join(f"{o or 0},{s}" for o, s in row)})'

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
        if t == 'track':                    # core.track_roll
            return 'track()'
        if t == 'bin' and len(e[1]) == 3 and e[1][1] in ORDER and C.unwrap(e[1][2])[0] == 'num' \
                and C.unwrap(e[1][2])[1] >= 0 and C.unwrap(e[1][0])[0] == 'field' and C.fpath(C.unwrap(e[1][0])) == C.F_ID:
            return str(int(e[1][1] in ('<', '<=')))              # ids are negative in the records (GPL 54@0x1ed1)
        if t == 'bin' and len(e[1]) == 3 and e[1][1] in ORDER and C.unwrap(e[1][2])[0] == 'name' \
                and C.unwrap(e[1][0])[0] == 'field' and C.fpath(C.unwrap(e[1][0])) == C.F_ID:
            # `other.0 >= name(-231) && other.0 <= name(-233)` (DS2 GPL 253@0x0036): ids are negative in the records, so
            # which of two is the greater turns round (and no id is in this range: DS2 never takes that branch)
            from translate import fields
            mine, its = (fields.object_number(self, x) for x in (e[1][0], e[1][2]))
            return f'{BIN[ORDER[e[1][1]]]}({mine},{its})'
        if C.GAME == 'ds2' and t == 'bin' and len(e[1]) == 3 and not self.anywhere and C.unwrap(e[1][0])[0] == 'call' and \
                C.unwrap(e[1][0])[1].name == 'RANGE' and isinstance(n := C.static(e[1][2], self.env, self.chunk), int) and \
                n >= C.REGION_REACH:
            self.anywhere = True
            try:
                return self(e)
            finally:
                self.anywhere = False
        if t == 'bin' and len(e[1]) == 3:
            from translate import fields
            if (text := fields.class_test(self, *e[1])) is not None:
                return text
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
    """-> (the encoder, with the actions that take the operands; expression text; what it reads), or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = enc(e)
    except _No:
        return None
    return enc, text, frozenset(enc.reads)


def store(target, e, env, chunk, ctx):
    """(actions that put the value of `e` into the global `target`, what it reads), or None."""
    got = encode(e, env, chunk, ctx)
    if got is None:
        return None
    enc, text, reads = got
    return _call(enc, text, ctx) + \
        [f'SetGlobal("{target}","GLOBAL",0)', f'AddGlobals("{target}","DSOV")'], reads


_ACTS = set()       # actions that name a call's text that does more than compute: orders, and DSExpr's functions that act
_ACTING = re.compile(r'\b(?:put|turn|dup|snap|give|take|strip|let|drop|dmg|stat|psp|make|walk|go|jump|gone|gave|intr|acts|clone|lay|stand)\(')
_READS = {}         # action that names a call's text -> the variables the text reads (read_names)


def reset_calls():
    """Forget the calls (call_scope): for a dialog job, and for each try of one (driver._start_try)."""
    global _ACTS, _READS
    _ACTS, _READS = set(), {}


class call_scope:
    """`with call_scope():` one dialog job runs on empty _ACTS and _READS, and the caller's are back afterwards. A job
    names its texts by their place in its own list (driver._TRA_BASE), so @900000005 is another text in the next job:
    kept over, a pool worker took its calls for those of whatever job it did before, and the dialog depended on which
    worker built it (GPL 164@0x03ed a TODO or not, G016005A's reset of L016N00; dialog-action-order-hash-seed)."""
    def __enter__(self):
        self.saved = _ACTS, _READS
        reset_calls()
        return self

    def __exit__(self, *exc):
        global _ACTS, _READS
        _ACTS, _READS = self.saved
        return False


def _call(enc, text, ctx):
    pre, post = (enc.operands(), enc.post) if isinstance(enc, _Encoder) else (enc, [])
    token = f'SetToken("DSOP",{ctx.string_ref(text)})'
    if '|' in text or _ACTING.search(text):
        _ACTS.add(token)
    _READS[token] = frozenset(re.findall(r'\bg\((\w+)\)', text))
    return CALL[1:] + pre + [token] + CALL + post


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
        cx, cy = _coord(enc, x), _coord(enc, y)
        # GPL 197@0682, from the lower city's west gate (4,50). DSUN backs
        # along the line from either blocked goal to (26,56). GemRB can
        # instead walk around to the far side of the wall for (47,56).
        if (C.GAME, ctx.region, chunk, cx, cy) == ('ds2', 61, 197, 'g(L197N01)', 'g(L197N04)'):
            cx = f'if(land(eq({cy},56),pick({cx},35,1,47,1,0)),26,{cx})'
        text = f'pt({cx},{cy},{enc.corners(ctx.region if region is None else region)})'
    except _No:
        return None
    return _call(enc, '|'.join([text, *actions]), ctx)


def orders_at(var, actions, ctx):
    """... at the point an earlier `keep_point` / `keep_code` put into the global `var`."""
    return _call([], '|'.join([f'g({var})', *actions]), ctx)


def keep_point(var, x, y, env, chunk, ctx):
    """Put the point of the computed cell (x, y) into the global `var` -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'pt({_coord(enc, x)},{_coord(enc, y)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc, text, ctx) + [f'SetGlobal("{var}","GLOBAL",0)', f'AddGlobals("{var}","DSOV")']


def keep_code(var, code, env, chunk, ctx):
    """... of DS2's cell code x * 1000 + y."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'code({enc(code)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc, text, ctx) + [f'SetGlobal("{var}","GLOBAL",0)', f'AddGlobals("{var}","DSOV")']


def create(cre, x, y, env, chunk, ctx):
    """Creature `cre` at the computed cell (x, y): what follows may name it -> actions, or None. (Not by
    CreateCreatureAtLocation: GemRB then takes the file's name for the script name, and nothing finds a "D1C00168".)"""
    return copies(cre, ('num', 1), x, y, env, chunk, ctx)


def copies(cre, count, x, y, env, chunk, ctx):
    """A computed number of creatures `cre` at the cell (x, y), made at once -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'make({enc(count)},{cre},{_coord(enc, x)},{_coord(enc, y)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc, text, ctx)


def copies_of(var, count, x, y, env, chunk, ctx):
    """... of the creature whose id is in the variable `var`."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'make({enc(count)},{_coord(enc, var)},{_coord(enc, x)},{_coord(enc, y)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc, text, ctx)


def stand(cre, var, ctx):
    """Creature `cre` at the point in the variable `var` (actions.clicked_at_var) -> actions."""
    return _call([], f'stand({cre},g({var}))', ctx)


def _object(enc, e):
    """The DS id of the object expression `e`, as expression text (fields.object_number)."""
    from translate import fields
    return fields.object_number(enc, e)


def go(e, x, y, env, chunk, ctx):
    """GOXY(x, y, e) of an object that only the game knows by its id -> actions, or None. The area gives the order; it
    runs nothing while a dialog is open (Interface::GameLoop skips UpdateScripts), so the walk follows the talk as in DS."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'go({_object(enc, e)},{_coord(enc, x)},{_coord(enc, y)},{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc, text, ctx)


def stay(e, env, chunk, ctx):
    """GETXY(e), GOXY(gname[1], gname[2], e): e walks to where it stands; only READORDERS can tell -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'gave({_object(enc, e)},{C.ORDER_KIND["GOXY"]})'
    except _No:
        return None
    return _call(enc, text, ctx)


def jump(e, x, y, env, chunk, ctx):
    """TELEPORT of an object that only the game knows by its id to a cell of this region -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'jump({_object(enc, e)},{ctx.region_area(ctx.region)},{_coord(enc, x)},{_coord(enc, y)},' \
               f'{enc.corners(ctx.region)})'
    except _No:
        return None
    return _call(enc, text, ctx)


MAX_RETURNING = 3000    # characters of a list of objects in an expression


def store_away(e, env, chunk, ctx, ids=None):
    """TELEPORT to region 255 of an object that only the game knows by its id -> actions, or None. ids: the only ones it
    can be. An object that comes back is hidden, any other goes (actions.map_action TELEPORT)."""
    enc = _Encoder(env, chunk, ctx)
    back = ''.join(f',{o}' for o in sorted(ctx.returning) if ids is None or o in ids)
    if len(back) > MAX_RETURNING:
        return None
    try:
        text = f'gone({_object(enc, e)}{back})'
    except _No:
        return None
    return _call(enc, text, ctx)


WALK_TO = 'DSWX', 'DSWY'        # the point walk_self takes from Python


def walk_self(who, x, y, env, chunk, ctx):
    """GOXY to a computed cell of a creature that only this script can name (IE text `who`: Myself, one of several copies, or
    LastAttackerOf(Myself)): the point goes into its own stats and it walks there (gen_ids 451, 452) -> actions, or None.
    The point is 0, 0 (no walk) if Python fails."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'walk(pt({_coord(enc, x)},{_coord(enc, y)},{enc.corners(ctx.region)}))'
    except _No:
        return None
    return _walk_self(who, enc, text, ctx)


def walk_near(objects, reach, env, chunk, ctx):
    """GO of this script's creature to the first of the scenery `objects` it has in clear sight within `reach` cells, the
    one its chain of GET_LOS tests found -> actions, or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'walk(seek({reach},of({enc.point("Myself")}),{enc.geometry()},{",".join(map(str, objects))}))'
    except _No:
        return None
    return _walk_self('Myself', enc, text, ctx)


# (game, chunk, address) of a routine -> (scenery ids, what is added to the id of the one taken, the counter it steps)
PICKERS = {('ds2', 45, 0x0554): ((3519, 3520, 3521), 6, ('var', 'gnum', 43))}


def pick_routine(addr, env, chunk, ctx):
    """CALL_LOCAL of a routine of PICKERS -> actions, None: another call. GPL 45@0x0554, Soothsurg and the berries: its
    WHILE looks for the first bush less than 2 cells from him (it becomes a picked one, REQUEST 9, and gnum[43] goes on) and
    else for the nearest, to which he GOes. One script pass can't hold the loop's ranges, so Python runs it (DSExpr._graze)."""
    row = PICKERS.get((C.GAME, chunk, addr))
    area = (getattr(ctx, 'areas', None) or {}).get(getattr(ctx, 'region', None))
    if row is None or area is None or not hasattr(area, 'region'):
        return None
    oids, off, count = row
    enc = _Encoder(env, chunk, ctx)
    try:
        text = f'graze(of({enc.point("Myself")}),{enc.geometry()},{",".join(map(str, oids))})'
    except _No:
        return None
    x0, y0, scale = (int(v) for v in enc.geometry().split(','))
    for oid in oids:
        at = [(x, y) for x, y, _z, _fl, o in area.region.etab if abs(o) == oid]
        for k, (x, y) in enumerate(at):              # the new object stands where the bush was, as when the party picks it
            text += (f'|#{oid + 32768 * k}|TriggerActivation("Obj{oid}_{k}",0)|CreateCreatureImpassableAllowOverlap('
                     f'"{ctx.creature(oid + off)}",[{(x - x0) * scale}.{(y - y0) * scale}],0)|'
                     f'IncrementGlobal("{C.var_name(count[1], count[2], chunk)}","GLOBAL",1)')
    key = C.var_key(count, chunk)
    C._written(env, key)
    env[key] = C.STALE
    return _walk_self('Myself', enc, text, ctx)


def walk_beside(oid, down, env, chunk, ctx):
    """GOXY of this script's creature to `down` cells below the scenery object `oid` that is nearest to it -> actions,
    or None."""
    enc = _Encoder(env, chunk, ctx)
    try:
        near = f'of(c(of({enc.point("Myself")}),of(e({oid})))),{enc.geometry()}'
        text = f'walk(pt(nx({near}),add(ny({near}),{down}),{enc.corners(ctx.region)}))'
    except _No:
        return None
    return _walk_self('Myself', enc, text, ctx)


def _walk_self(who, enc, text, ctx):
    acts = _call(enc, text, ctx)
    return acts[:1] + [f'SetGlobal("{v}","GLOBAL",0)' for v in WALK_TO] + acts[1:] + \
        [f'ChangeStatGlobal({who},"GLOBAL{v}",{stat},0)' for v, stat in zip(WALK_TO, (236, 237))] + \
        A._who_actions(who, 'ReturnToSavedLocation(Myself)')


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
        out += _call(enc, text, ctx) + [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","DSOV")']
    return out


def _coord(enc, e):
    """A cell coordinate as expression text. A variable a RAND was rolled into (core.rand_global_set) has the roll in
    its global: tests roll again (RandomNum), a place must not. So has a copy `v = u + k + RAND(m)` (core.copy_set, DS1 GPL
    206@0x0074), until u changes."""
    u = C.unwrap(e)
    if u[0] == 'var' and u[1] != 'gname':
        key = C.var_key(u, enc.chunk)
        if enc.env.get(key) is C.OPAQUE and (f'_randx{key}' in enc.env or f'_copyu{key}' in enc.env):
            name = C.var_name(u[1], u[2], enc.chunk)
            enc.reads.add(name)
            return f'g({name})'
    return enc(e)


def nearest(near, names, cases, env, chunk, ctx, *, limit=None):
    """[actions] of cases[k] for the k-th of the creatures `names` that is nearest to the object `near`; a dead or absent
    one is 999 away. An integer origin names fixed scenery. With a limit, only
    distances strictly below it qualify. None when that can't be asked."""
    enc = _Encoder(env, chunk, ctx)
    try:
        at = enc.scenery(near, True) if isinstance(near, int) else f'of({enc.point(near)})'
        d = [f'near({at},of(o({enc.point(chr(34) + n + chr(34))},{n})),0,{enc.geometry()})' for n in names]
    except _No:
        return None
    count = len(names) - 1 if limit is None else len(names)
    text = str(count) if limit is None else '-1'
    for k in reversed(range(count)):
        test = '1' if limit is None else f'lt({d[k]},{limit})'
        for other in d[k + 1:]:
            test = f'land({test},le({d[k]},{other}))'
        text = f'if({test},{k},{text})'
    return _call(enc, '|'.join([text] + [x for k, acts in cases.items() for x in (f'#{k}', *acts)]), ctx)


def by_case(which, cases, env, chunk, ctx):
    """[actions] that do what `cases` ('#<id>', action, ..., '#<id>', ...) says for the object whose id the expression
    `which` gives (a variable, or text), or for the speaker (Myself)."""
    enc = _Encoder(env, chunk, ctx)
    try:
        if which == C.ATTACKER:             # no party member (byid.ATTACKERS). A conjured one has no id: 0, no case
            k = enc.slot(('stat', which, objid.STAT), lambda n: [f'GetStat("GLOBAL{n}",{which},{objid.STAT})'])
            text = f'g(DSX{k})'
        else:
            text = enc.ident(which) if which == 'Myself' else _coord(enc, which) if isinstance(which, tuple) else which
    except _No:
        return None
    return _call(enc, '|'.join([text, *cases]), ctx)


def view_other1(ctx):
    """[actions] that move the view to gname[12], an object an earlier handler left there (core.OTHER1_GLOBAL)."""
    return _call([], f'view(g({C.OTHER1_GLOBAL}))', ctx)


def assign(tgt, val, env, chunk, ctx, stale):
    """`tgt = val` for a numeric variable -> actions (tgt's value is then `stale`: C.STALE in scripts; in dialogs
    unknown, its write pending), or None."""
    if tgt[0] != 'var' or tgt[1] == 'gname' or tgt[1] in ('gstr', 'lstr'):
        return None
    name = C.var_name(tgt[1], tgt[2], chunk)
    if name and name in (getattr(ctx, 'clock', None) or {}):
        return assign_time(tgt, name, val, env, chunk, ctx)
    got = store(name, val, env, chunk, ctx) if name else None
    if got is None:
        return None
    key = C.var_key(tgt, chunk)
    C._written(env, key)
    env.pop(key, None)
    env.pop(f'_sum{key}', None)
    if stale is not None:
        env[key] = stale
    return got[0]


def assign_time(tgt, name, val, env, chunk, ctx):
    """`v = gname[9] / d + x`, x known only in the game (DS2 GPL 21@0x0ad5 `gname[9] + lbignum[2] * 60`): core.clock_set
    with the offset added to each timer by the game -> actions, or None."""
    e = C.unwrap(val)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in ('+', '-'):
        return None
    l, op, r = e[1]
    for clk, x, sign in ((l, r, 1 if op == '+' else -1),) + (((r, l, 1),) if op == '+' else ()):
        lin = C.clock_lin(clk, env, chunk)
        if lin is None or lin[0] is not None or lin[2] <= 0 or (1 / lin[2]).denominator != 1:
            continue
        d = int(1 / lin[2])
        got = encode(('bin', (x, '*', ('num', sign * d * C.CLOCK_TICKS))), env, chunk, ctx)
        if got is None:
            return None
        key = C.var_key(tgt, chunk)
        C._written(env, key)
        for p in ('_clock', '_clockd', '_sum'):
            env.pop(f'{p}{key}', None)
        env[key] = C.OPAQUE
        acts = _call(got[0], got[1], ctx) + C.clock_mark(name)
        for K in sorted(ctx.clock[name]):
            t = C.clock_timer(name, K)
            acts += [f'SetGlobalTimer("{t}","GLOBAL",0)', f'AddGlobals("{t}","DSOV")']
            by = round((lin[3] * d + K) * C.CLOCK_TICKS)
            if by:
                acts.append(f'IncrementGlobal("{t}","GLOBAL",{by})')
        return acts
    return None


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


def looping(ins, addr):
    """Is the test at `addr` a WHILE's own, or inside a WHILE?"""
    return any(i.name == 'WHILE' and i.addr <= addr < gplir.addr_of(i.args[0]) for i in ins)


def test_name(chunk, addr):
    """The global that holds the truth of the condition at (chunk, addr)."""
    return f'DSJ{chunk}_{addr:X}'


def test(e, env, chunk, addr, ctx, ins):
    """(actions, formula to test once they ran, what it reads) for a condition no trigger can express, or None."""
    if renaming(ins, addr):
        return None
    if looping(ins, addr):
        # `WHILE RANGE(gname[5], name(-2206)) < 20 { .. gname[8] .. }` (DS2 GPL 188@0x0c23): each pass takes another copy
        # out of the test, but the orders in the body reach the one its name finds here, and the loop need not end
        enc = encode(e, env, chunk, ctx)
        if enc is not None and enc[0].several:
            return None
    name = test_name(chunk, addr)
    got = store(name, ('bin', (e, '!=', ('num', 0))), env, chunk, ctx)
    return None if got is None else (got[0], ('not', ('lit', f'Global("{name}","GLOBAL",0)')), got[1])


# what a creature does on its own: a call that reads nothing of it may run ahead of it. So may one ahead of a walk
_OWN = re.compile(r'ActionOverride\("(DS\d+)(?:_\d+)?",(?:DestroySelf\(\)|JumpToPoint\(\[\d+\.\d+\]\))\)')
_WALK = re.compile(r'ActionOverride\("DS\w+",(?:MoveToObject(?:Follow)?\((?:Player1|"DS\w+")\)|MoveToPoint\(\[\d+\.\d+\]\))\)|'
                   r'ActionOverride\("DS\w+",Attack\(Player1\)\)|ChangeEnemyAlly\("DS\w+",\d+\)')
_CREATES = re.compile(r'(?:ActionOverride\("DS\w+",)?CreateCreature(?:ObjectOffset)?\("D\dC0*(\d+)",(?:Myself,)?\[\d+\.\d+\](?:,\d+)?\)+')
# actions that leave every creature where and as it is: a call may run ahead of them
_HARMLESS = re.compile(r'(?:SetGlobal|BitGlobal|AddGlobals|IncrementGlobal|Global\w+|SetGlobalTimer|SetToken\w*|'
                       r'AddJournalEntry|PlaySound\w*|PlaySong|DisplayString\w*|SetDialog|SetName|SetRegularNameStrRef|'
                       r'AddXPObject|AddXP2DA|Unlock|ForceAIScript|SaveObjectLocation|GetStat|FixEngineRoom)\(')
# DS1: a door, unless the call looks along a line of sight, and the picture beside the text
_DOOR = re.compile(r'(?:OpenDoor|CloseDoor|Lock)\("DR\d+"\)|ApplySpell\("DSPIC\d+",\w+\)')


_GOLD = re.compile(r'(?:Give|Take)(?:Party|Object)Gold(?:Global)?\(')     # ... which only a call that counts money sees


# take a turn of the queue, but no computation reads what they change except the counter itself
_COUNTS = re.compile(r'(?:IncrementGlobal|AddXP2DA|AddJournalEntry)\(')


def writes_first(actions):
    """`actions` with the instant ones in front of the counters and awards among them (IncrementGlobal, AddXP2DA) when
    no instant one behind them has their variables, or None: `lflag[4] = 0; lnum[1] += 1`, then a test of lflag[4] (DS2 GPL
    11@0x039a: the last question is asked, so the talk ends)."""
    first, late, counters = [], [], set()
    for a in actions:
        names = set(re.findall(r'"(\w+)"', a)) - {'GLOBAL', 'LOCALS', 'MYAREA'}
        if _COUNTS.match(a):
            late.append(a); counters |= names
        elif (names | read_names([a])) & counters:
            return None
        else:
            first.append(a)
    if not late or BREAK in actions or any(a in _ACTS for a in actions) or not immediate(first):
        return None
    return first + [BREAK] + late


def before_page(actions, call, reads):
    """A dialog transition's `actions` plus a `call` whose result the next page tests -> the list, or None. GemRB runs
    the list before that page only when all of it (or all up to a BreakInstants) is in dlginst.ids; otherwise the call
    goes in front, if nothing it passes changes what it reads."""
    if immediate(actions + call):
        return actions + call
    head, rest = [], actions
    if C.GAME == 'ds2':
        actions = writes_first(actions) or actions
    if BREAK in actions:
        head, rest = actions[:actions.index(BREAK)], actions[actions.index(BREAK) + 1:]
    for a in rest:
        if a in _ACTS:                                    # it moves or changes things (orders, items, fields)
            return None
        own, new = _OWN.fullmatch(a), _CREATES.fullmatch(a)
        if new and not any(f'"DS{new[1]}"' in c for c in call):
            continue
        if _WALK.fullmatch(a) or own and not any(re.search(rf'"{own[1]}(?:_\w+)?"', c) for c in call):
            continue
        if C.GAME == 'ds1' and _DOOR.fullmatch(a) and '%sight' not in reads:
            continue
        if '@' in reads and not (_HARMLESS.match(a) or '$' not in reads and _GOLD.match(a)) or reads & set(re.findall(r'"(\w+)"', a)):
            return None
    return head + call + [BREAK] + rest if immediate(head + call) else None
