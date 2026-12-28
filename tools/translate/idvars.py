"""Object ids and counts that a variable holds only while the game runs (task gpl-sites-objects).

`lnum[4] = NAMETONUM(name(-441))` in one branch, `= NAMETONUM(name(-416))` in another, then, after both, `CLONE(NUMTONAME(
lnum[4]), ..)` (DS2 GPL 123@0x0451). No IE action takes its object from a variable, but every value the scripts can put
into this one is known (`scan`), so the walk splits right before the instruction, one path per value, each under
`Global(lnum[4], value)`, and then goes on as if the id stood there (`pick`: both builders take it as an IF on that
variable whose two sides are the instruction itself).

DS1 REQUEST(8, who, a, b), the random monsters (`REQUEST_MONSTER`; DSUN.EXE 87B3:0CB4, ref/yuan-ti dsun-exe-reference
request 8), is such a value too: RESOURCE.GFF MONR 1 has a record of ten {creature, strength} per region. a = 0 takes three
random filled slots and keeps the one whose strength is nearest the party's; a != 0 is how many of that one to make, 1..6.
The party's strength is a value of the running game, so Python picks (runtime.py `monster` / `monsters`, DSExpr.py); which
creatures it can be is known here.
"""
import struct

import gff, gplir

REQUEST_MONSTER = 8
SLOTS = 10
ANY_REGION = 255                # the record REQUEST(8) with b != 0 reads
COUNTS = frozenset(range(1, 7))  # REQUEST(8, who, 1, b): 87B3:0D6B keeps it within 1..6
MAX_VALUES = 24                 # as core.MAX_VAR_VALUES
MAX_MONSTERS = 2 * SLOTS + 1    # ... of a variable REQUEST(8) sets: the creatures of ROLLS_IN's regions, and 0
# the regions whose scripts run the chunks with a REQUEST(8, ..). GPL 99@0x0492: the handler of 1356 (99@0x0489, called
# from MAS 5) and of 2303 (MAS 15@0x0018); GPL 106@0x0001: a move trigger of MAS 43
ROLLS_IN = {99: (5, 15), 106: (43,)}
KINDS = ('gnum', 'gbignum', 'lnum', 'lbignum')

# {(game, chunk, first, last address, variable): the ids it can hold there}, where a routine's callers set fewer than the
# whole chunk does. DS2 GPL 244 (the camp of region 36): 0x083e wakes the still figures (callers 0x008f, 0x03ab, 0x03c9,
# 0x03e7), 0x073f (0x05aa, 0x06e2, 0x0700, 0x071e) and 0x0799 (0x058c, 0x05c8) put creatures to sleep. With the others'
# ids `TRANSFORM(gname[8], lnum[4] - 6000)` had a way to go for a figure 95, whose creature would be -5905
AT = {('ds2', 244, 0x073f, 0x0798, ('var', 'lnum', 4)): frozenset({95, 97, 98, 454}),
      ('ds2', 244, 0x0799, 0x083d, ('var', 'lnum', 4)): frozenset({403, 550}),
      ('ds2', 244, 0x083e, 0x08f4, ('var', 'lnum', 4)): frozenset({6095, 6097, 6098, 6454})}

VALUES = {}                     # core.var_key -> frozenset of all the numbers it can hold once it is set
LOOSE = set()                   # those of them a step (`v += 2`) changes: taken as run once at most
ROLLED = set()                  # those a REQUEST(8, who, 0, b) sets
MONSTERS = {}                   # DS1: region -> [(creature, strength)] * SLOTS + [(None, strength past the end)]
ENTRIES = set()                 # (chunk, address) that other chunks or triggers run
_OPERANDS, _PREDS, _OTHERS, _REACHING = {}, {}, {}, {}     # caches, per game data


def monsters(path):
    """RESOURCE.GFF MONR 1 -> MONSTERS. The strength past a record's last slot is the next record's first creature, which
    is what the EXE divides by there."""
    try:
        d = gff.GFF(path).get('MONR', 1)
    except (OSError, KeyError):
        return {}
    w = struct.unpack(f'<{len(d) // 2}h', d[:len(d) // 2 * 2])
    out = {}
    for at in range(0, len(w) - 2 * SLOTS, 2 * SLOTS + 1):
        after = w[at + 2 * SLOTS + 2] if at + 2 * SLOTS + 2 < len(w) else 0
        out.setdefault(w[at], [(w[at + 1 + 2 * i], w[at + 2 + 2 * i]) for i in range(SLOTS)] + [(None, after)])
    return out


def is_monster(ins):
    """Is the instruction DS1's REQUEST(8, ..)?"""
    from translate import core as C
    return C.GAME == 'ds1' and ins.name == 'REQUEST' and len(ins.args) > 3 \
        and C.unwrap(ins.args[0]) == ('num', REQUEST_MONSTER)


def _values(e, cid, held):
    """Every number expression `e` can have, None if that is not known. `held`: variable -> its values so far."""
    from translate import core as C, gamelevel
    e = C.unwrap(e)
    if e[0] == 'num':
        return {e[1]}
    if e[0] == 'var':
        return held(C.var_key(e, cid)) if e[1] in KINDS else None
    if e[0] == 'call':
        ins = e[1]
        if ins.name == 'NAMETONUM':
            a = C.unwrap(ins.args[0])
            return {a[1]} if a[0] == 'name' and isinstance(a[1], int) and a[1] > 0 else None
        if ins.name == 'RAND':
            n = C.unwrap(ins.args[0])
            return set(range(n[1] + 1)) if n[0] == 'num' and 0 <= n[1] < MAX_VALUES else None
        if gamelevel.is_level(ins):
            return set(gamelevel.LEVELS)
        if is_monster(ins):
            a, b = (C.unwrap(x) for x in ins.args[2:4])
            if a[0] != 'num' or b[0] != 'num':
                return None
            if a[1]:
                return set(COUNTS)
            regions = (ANY_REGION,) if b[1] else ROLLS_IN.get(cid, ())
            return {o for r in regions for o, _ in MONSTERS.get(r, ()) if o} or None
        return None
    if e[0] == 'bin' and all(op in ('+', '-', '*') for op in e[1][1::2]):
        out = _values(e[1][0], cid, held)
        for op, x in zip(e[1][1::2], e[1][2::2]):
            r = _values(x, cid, held)
            if out is None or r is None or len(out) * len(r) > 4096:
                return None
            out = {a + b if op == '+' else a - b if op == '-' else a * b for a in out for b in r}
        return out
    return None


def scan(gpldata, field_types, monr):
    """Fill VALUES and LOOSE from every write in the game's scripts. A variable with one write of another kind (a field, a
    search, a step in a loop) is not among them."""
    import gpl
    from translate import core as C
    for d in (VALUES, LOOSE, ROLLED, MONSTERS, ENTRIES, _OPERANDS, _PREDS, _OTHERS, _REACHING):
        d.clear()
    if C.GAME == 'ds1' and monr:
        MONSTERS.update(monsters(monr))
    sets, bad, steps = {}, set(), []
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:                              # as core.scan_var_values: a chunk that is no code
                continue
            cid = num if tag == 'GPL ' else 1000 + num
            ENTRIES.update(s for i in ins_list for s in _starts(i))
            loops = [(i.addr, gplir.addr_of(i.args[0])) for i in ins_list if i.name == 'WHILE']
            for ins in ins_list:
                t = ins.args[0] if ins.args else None
                if not (isinstance(t, tuple) and t[:1] == ('var',) and t[1] in KINDS):
                    continue
                k = C.var_key(t, cid)
                if ins.name == 'SET':
                    v = C.unwrap(ins.args[1])
                    if v[0] == 'call' and is_monster(v[1]) and C.unwrap(v[1].args[2]) == ('num', 0):
                        ROLLED.add(k)
                    sets.setdefault(k, []).append((None, ins.args[1], cid))
                elif ins.name[-2:] in ('+=', '-=') and not any(a <= ins.addr < b for a, b in loops):
                    sets.setdefault(k, []).append((ins.name[-2], ins.args[1], cid)); steps.append((tag, num, cid, ins.addr, k))
                elif ins.name.endswith(('=', '_INC', '_DEC')):
                    bad.add(k)
    held = {k: set() for k in sets}
    changed = True
    while changed:                                         # up from nothing until no write adds a value
        changed = False
        for k, writes in sets.items():
            if k in bad:
                continue
            got = [(op, _values(e, cid, lambda x: None if x in bad else held.get(x))) for op, e, cid in writes]
            if any(v is None for _, v in got):
                bad.add(k); changed = True; continue
            vals = {v for op, vs in got if op is None for v in vs}
            for op, vs in got:                             # each step once, in the scripts' order
                if op is not None:
                    vals |= {v + a if op == '+' else v - a for v in vals for a in vs}
            if len(vals) > (MAX_MONSTERS if k in ROLLED else MAX_VALUES):
                bad.add(k); changed = True
            elif not vals <= held[k]:
                held[k] |= vals; changed = True
    VALUES.update({k: frozenset(v) for k, v in held.items() if k not in bad and v})
    for tag, num, cid, addr, k in steps:
        if k in VALUES and not _just_set(gplir.Chunk(gpldata, tag, num, field_types), cid, addr, k):
            LOOSE.add(k)


def _just_set(ch, chunk, addr, key):
    """Does every way to the step at `addr` come past a plain SET of the local `key` and no other step after it? Then the
    step runs once per SET, and VALUES has every number it makes (GPL 99@0x058d, after the SET at 0x0577)."""
    if key[0][0] != 'l' or maybe_unset(ch, chunk, addr, key):
        return False
    from translate import core as C
    todo, seen = [addr], set()
    while todo:
        a = todo.pop()
        for p in _preds(ch, chunk).get(a, ()):
            i = ch.ins[ch.index(p)]
            t = C.unwrap(i.args[0]) if i.args else None
            writes = isinstance(t, tuple) and t[:1] == ('var',) and t[1] in KINDS and C.var_key(t, chunk) == key
            if i.name in ('CALL_LOCAL', 'CALL_GLOBAL') or writes and i.name != 'SET':
                return False                               # another step, or code that may hold one
            if not writes and p not in seen:
                seen.add(p); todo.append(p)
    return True


def at(var, chunk, addr):
    """The ids AT names for `var` at this place, or None."""
    from translate import core as C
    for (game, ch, first, last, v), ids in AT.items():
        if (game, ch, v) == (C.GAME, chunk, tuple(var[:3])) and first <= addr <= last:
            return ids
    return None


def _named(x):
    """The expressions in instruction or expression `x` that say by number which object it works on, or how many."""
    from translate import core as C
    if hasattr(x, 'args'):
        own = list(x.args[:2]) if x.name == 'CLONE' else list(x.args[:1]) if x.name == 'NUMTONAME' else \
            [x.args[2]] if x.name == 'REQUEST' and len(x.args) > 2 and C.unwrap(x.args[0]) == ('num', 9) else []
        return own + [y for a in x.args for y in _named(a)] + _named(x.extra)
    if isinstance(x, dict):
        return [y for v in x.values() for y in _named(v)]
    if isinstance(x, (list, tuple)):
        return [y for p in x for y in _named(p)]
    return []


def operands(ins, chunk):
    """[(variable, key)] that `ins` takes an object or a count from and whose values are known (VALUES)."""
    from translate import core as C
    at = (chunk, ins.addr)
    if at not in _OPERANDS:
        found = {}
        for e in _named(ins):
            for v in C._vars_in(e):
                if v[1] in KINDS and C.var_key(v, chunk) in VALUES:
                    found.setdefault(C.var_key(v, chunk), v)
        _OPERANDS[at] = tuple((v, k) for k, v in found.items())
    return _OPERANDS[at]


def _targets(ins, ch):
    n = ins.name
    if n in ('IF', 'WHILE'):
        return [ch.false_target(ins)]                      # an IF that lands on an ELSE goes into its body
    if n in ('ELSE', 'WEND', 'JUMP', 'ORELSE', 'CALL_LOCAL'):
        return [gplir.addr_of(ins.args[0])]
    if n == 'MENU' and ins.extra:                          # a reply goes to its address
        return [a[1] for _, a, _ in ins.extra['entries'] if a[0] == 'num']
    return [gplir.addr_of(ins.args[1])] if n == 'IFCOMPARE' else []


def _starts(ins):
    """(chunk, address) that `ins` names as code to run from elsewhere: a call into another chunk, a trigger's handler."""
    from translate import core as C
    n, a = ins.name, ins.args
    if n == 'CALL_GLOBAL':
        off, ch = a[0], a[1]
        return [(C.unwrap(ch)[1], gplir.addr_of(off))] if C.unwrap(ch)[0] == 'num' else []
    if not n.startswith('CREATE_') or len(a) < 3:
        return []
    off, ch = a[-3:-1] if '_MOVE_' in n else a[2:4] if 'USEWITH' in n else a[:2]
    off, ch = C.unwrap(off), C.unwrap(ch)
    return [(ch[1], off[1])] if off[0] == ch[0] == 'num' else []


STOPS = ('ELSE', 'WEND', 'JUMP', 'EXIT_GPL', 'LOCAL_RET', 'END_FUNCTION')      # no way on to the next instruction


def _preds(ch, chunk):
    """{address: the addresses of the instructions the code comes from to it}; a local call goes on after itself."""
    if chunk not in _PREDS:
        preds = {}
        for i in ch.ins:
            for t in _targets(i, ch):
                preds.setdefault(t, []).append(i.addr)
            if i.name not in STOPS:
                preds.setdefault(i.addr + i.size, []).append(i.addr)
        _PREDS[chunk] = preds
    return _PREDS[chunk]


def _set_others(x):
    """The arguments of every SET_OTHER in instruction or expression `x`."""
    if hasattr(x, 'args'):
        return ([x.args[0]] if x.name == 'SET_OTHER' and x.args else []) + [y for a in x.args for y in _set_others(a)]
    if isinstance(x, (list, tuple)):
        return [y for p in x for y in _set_others(p)]
    return []


def _reached(ch, addr):
    """The instructions a local call to `addr` can run."""
    todo, seen, out = [addr], set(), []
    while todo:
        k = ch.index(todo.pop())
        if k is None or k in seen:
            continue
        seen.add(k)
        i = ch.ins[k]
        out.append(i)
        todo += _targets(i, ch)
        if i.name not in STOPS:
            todo.append(i.addr + i.size)
    return out


def others_at(ch, chunk, addr):
    """The objects gname[12] can be at `addr`, by the SET_OTHERs the code comes past -> (ids, whether that is all: every
    way back from `addr` meets a SET_OTHER of a fixed object)."""
    from translate import core as C
    at = (chunk, addr)
    if at in _OTHERS:
        return _OTHERS[at]
    preds, todo, seen, ids, all_known = _preds(ch, chunk), [addr], set(), set(), True
    while todo:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        if not preds.get(a) or (chunk, a) in ENTRIES:
            all_known = False
        for p in preds.get(a, ()):
            i = ch.ins[ch.index(p)]
            called = _reached(ch, gplir.addr_of(i.args[0])) if i.name == 'CALL_LOCAL' and p + i.size == a else ()
            if i.name == 'CALL_GLOBAL' or any(c.name == 'CALL_GLOBAL' for c in called):
                all_known = False                          # another chunk may set it
            who = [C.unwrap(x) for x in _set_others(i) or [x for c in called for x in _set_others(c)]]
            who = [x for x in who if x[:3] != ('var', 'gname', C.REG_OTHER1)]
            ids |= {x[1] for x in who if x[0] == 'name'}
            if any(x[0] != 'name' for x in who):
                all_known = False
            if not who or called:
                todo.append(p)
    _OTHERS[at] = frozenset(ids), all_known
    return _OTHERS[at]


def _pick_other1(ins, env, chunk, ch):
    """... of gname[12], SET_OTHER's object, which no static value reaches: it is in the global C.OTHER1_GLOBAL."""
    from translate import core as C
    k = C.REG_OTHER1
    if env.get(f'_reg{k}') or not C.uses_register(ins, k) or ins.name == 'SET_OTHER' \
            or ins.name in ('IF', 'WHILE', 'IFCOMPARE', 'COMPARE') \
            or ins.name == 'ACCUM' and not _untranslated(ins, env, chunk):
        return None
    ids, all_known = others_at(ch, chunk, ins.addr)
    tried = env.get('_tried12', ())
    left = sorted(ids - set(tried))
    if not left or len(ids) > MAX_VALUES:
        return None

    def is_(oid):
        return {f'_reg{k}': f'"{C.obj_script_name(oid)}"', f'_regid{k}': oid, '_tried12': None}
    if len(left) == 1 and len(ids) == 1 and all_known:
        return ('num', 1), is_(left[0]), {}
    other = is_(left[1]) if len(left) == 2 and all_known else {'_tried12': tuple(tried) + (left[0],)}
    return ('bin', (('field', ('special', 0x20 + k), [72] if C.GAME == 'ds1' else [0]), '==', ('name', left[0]))), \
        is_(left[0]), other


def maybe_unset(ch, chunk, addr, key):
    """Can the code of chunk `ch` come to `addr` without having set the local `key`? It holds 0 then. Back from
    `addr` over every way in; the start of a handler, or a call from another chunk, has none."""
    from translate import core as C
    _preds(ch, chunk)
    todo, seen = [addr], set()
    while todo:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        before = _PREDS[chunk].get(a)
        if not before or (chunk, a) in ENTRIES:
            return True
        for p in before:
            i = ch.ins[ch.index(p)]
            if not (i.name == 'SET' and C.unwrap(i.args[0])[0] == 'var' and C.var_key(C.unwrap(i.args[0]), chunk) == key):
                todo.append(p)
    return False


def reaching(ch, chunk, addr, key):
    """The values a SET of the local `key` can have left in it when the code of chunk `ch` comes to `addr`; None when that
    is not known. Another routine's values are not among them: GPL 197@0x0500 makes one of the townsmen 124 and 128-130,
    and only 197@0x06bc's schedule puts 61-73 into the same local."""
    from translate import core as C
    if len(key) == 2 or key in LOOSE or key in ROLLED:
        return None
    at = (chunk, addr, key)
    if at in _REACHING:
        return _REACHING[at]

    def values(i):
        tgt = C.unwrap(i.args[0]) if i.args else ()
        if tgt[:1] != ('var',) or tgt[1] not in KINDS or C.var_key(tgt, chunk) != key:
            return None                                    # does not write it
        return (_values(i.args[1], chunk, VALUES.get) if i.name == 'SET' else None) or {None}
    preds, todo, seen, out = _preds(ch, chunk), [addr], set(), set()
    while todo:
        a = todo.pop()
        if a in seen:
            continue
        seen.add(a)
        for p in preds.get(a, ()):
            i = ch.ins[ch.index(p)]
            if i.name == 'CALL_LOCAL' and p + i.size == a:         # what the routine sets on its way
                out.update(*(values(c) or () for c in _reached(ch, gplir.addr_of(i.args[0]))))
            got = values(i)
            out |= got or set()
            if got is None:
                todo.append(p)
    _REACHING[at] = None if None in out else frozenset(out)
    return _REACHING[at]


def nonzero(ch, addr, key, chunk):
    """Does `IF (v != 0)` stand right before the instruction at `addr`?"""
    from translate import core as C
    k = ch.index(addr)
    if k is None or k < 2 or ch.ins[k - 1].name != 'IF' or ch.ins[k - 2].name != 'ACCUM':
        return False
    e = C.unwrap(ch.ins[k - 2].args[0])
    return e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '!=' and C.unwrap(e[1][2]) == ('num', 0) \
        and C.unwrap(e[1][0])[0] == 'var' and C.var_key(C.unwrap(e[1][0]), chunk) == key


def pick(ins, env, chunk, ch):
    """The first object or count of `ins` that is in a variable not known on this path -> (condition `v == value`, what
    the path where it holds adds to its env, what the other one adds), both to go on at `ins` again; None: nothing (more)
    to pick. The path left when every value failed keeps `ins` as it is, and its note."""
    from translate import core as C
    for var, key in operands(ins, chunk):
        held = env.get(key)
        if held is C.OPAQUE or C.static(var, env, chunk) is not C.UNKNOWN or isinstance(held, tuple):
            continue                                       # OPAQUE: this path never wrote the value
        if ins.name == 'ACCUM' and not _untranslated(ins, env, chunk):
            continue
        tried = env.get(f'_tried{key}', ())
        here = at(var, chunk, ins.addr)
        every = set(here or VALUES[key])
        if key in ROLLED and ins.name == 'CLONE':          # what REQUEST(8) has just picked: from this region's record
            region = C.static(('var', 'gname', C.REG_REGION), env, chunk)
            every &= {o for o, _ in MONSTERS.get(region, ())} or every
        elif not here and (len(key) == 2 or maybe_unset(ch, chunk, ins.addr, key)):
            every.add(0)
        if C.GAME == 'ds2' and (got := reaching(ch, chunk, ins.addr, key)):
            every &= got | {0}
        if nonzero(ch, ins.addr, key, chunk):
            every.discard(0)
        left = sorted(every - set(tried), key=lambda v: (v == 0, v))     # 0, "none", last
        if not left:
            continue
        this, rest = left[0], left[1:]
        if len(rest) == 1 and key not in LOOSE:
            other = {key: rest[0], f'_tried{key}': None}
        else:
            other = {f'_tried{key}': tuple(tried) + (this,)}
        return ('bin', (var, '==', ('num', this))), {key: this, f'_tried{key}': None}, other
    return _pick_other1(ins, env, chunk, ch)


def _untranslated(ins, env, chunk):
    """An ACCUM: is there no trigger for it as it is? CLONE, GIVE and TAKE in it are orders: they need their object."""
    from translate import core as C
    if any(f"{n}(" in repr(ins.args) for n in ('CLONE', 'GIVE', 'TAKE')):
        return True
    try:
        C.formula(ins.args[0], dict(env), chunk)
    except C.NeedsCut:
        return False
    except C.Untranslatable:
        return True
    return False


def split(env, more):
    """`env` with what `pick` adds to it (None: taken out)."""
    out = {**env, **more}
    return {k: v for k, v in out.items() if not (v is None and k in more)}
