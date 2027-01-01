"""Object fields, items, money and damage whose object, item or amount only the game knows (task gpl-sites-items-fields).

The expressions of translate/runtime.py, with the functions that GUIScripts/darksun/DSExpr.py adds for them:

    f(25,<id>)  put(25,<id>,<value>)      a scratch field: the global F25_<id> that core.scratch_var uses for a known object
    has(<item>,<who>)                     how many of an item somebody carries
    give(<n>,<item>,<who>)  take(...)  drop(<item>,<who>)  dmg(<who>,<n>)  face(<who>)  turn(<who>,<facing>)

<id> is a number: the DS id, or 100000 + n for party member n (DSExpr.PC). <who> is that number or a name (Player1, DS67_3).
An object that only the engine's own words name (LastTrigger, Myself of a shared dialog) is found by its stat 179
(tools/objid.py); the party members get theirs just before it is read, by the call pcs().
"""
import operator
import re

import areaproj, doors, objid
from translate import core as C
from translate import loops

F_HP2, F_MAX_HP2 = ('ds2', 13), (('ds2', 37), ('ds2', 38), ('ds2', 15, 37), ('ds2', 15, 38))
STAT_HP, STAT_MAX_HP, STAT_CLASS, STAT_RACE, STAT_SEX = 0, 1, 230, 201, 35
STATS = {**C.ABILITY_STAT, **C.SAVE_STAT, C.F_HP: STAT_HP, F_HP2: STAT_HP,
         **{p: STAT_MAX_HP for p in (*C.F_MAX_HP, *F_MAX_HP2)}, C.F_SEX: STAT_SEX, C.F_SEX_BARE: STAT_SEX,
         # the sheet's own abilities (DS1 .71.29-34, DS2 .15.44-49) are the same ones: the port has no temporary copy
         **{(71, 29 + i): s for i, s in enumerate(C.ABILITY_STAT.values())},
         **{('ds2', 15, 44 + i): s for i, s in enumerate(C.ABILITY_STAT.values())},
         **{('ds2', 15, 72 + i): s for i, s in enumerate(C.SAVE_STAT.values())}}         # charrec +0x31, DS1's 62-66
F_DEFENSE, F_VALUE = ('ds2', 19), ('ds2', 3)
F_PSP, F_MAX_PSP = ((68,), ('ds2', 14)), ((45,), (71, 45), ('ds2', 39), ('ds2', 15, 39))
STAT_LEVEL = 34
STAT_EA, STAT_SPECIFIC = 201, 205
STATS[('ds2', 15, 53)] = STATS[(71, 38)] = STAT_LEVEL           # the first class's level
STAT_LEVELS = (STAT_LEVEL, 68, 69)                              # IE_LEVEL, IE_LEVEL2, IE_LEVEL3
for _k in (1, 2):                                               # the second and third class's
    STATS[('ds2', 15, 53 + _k)] = STATS[(71, 38 + _k)] = STAT_LEVELS[_k]
# the sheet's three class codes (charrec +0x1B, DS1 +0x21; 0: none), each beside its level
CLASS_CODES = {**{('ds2', 15, 50 + i): i for i in range(3)}, **{(71, 35 + i): i for i in range(3)}}
# the fields of the sheet a script may set for good
WRITTEN_STATS = {('ds2', 15, 53), (71, 38), *((71, 29 + i) for i in range(6))}
# GPL 24@0x0949, the ranger's tracking roll: its callers put the active member into gname[12] first (187@0x1293,
# 234@0x02ad, 236@0x0af6, 238@0x081b and 0x1089, 39@0x000c; only 245@0x001a leaves whoever was there), and its
# gname[8] is read as him too (.okf/reference/ds2-field-map.md, SEARCH)
TRACKING = 24
TESTS = {'==': operator.eq, '!=': operator.ne, '>': operator.gt, '<': operator.lt, '>=': operator.ge, '<=': operator.le}
R_BIN = {'==': 'eq', '!=': 'ne', '>': 'gt', '<': 'lt', '>=': 'ge', '<=': 'le'}          # runtime.BIN
ANY, NOWHERE = 32767, 9999            # GPL: every one; GIVE from / TAKE to nobody


def _no(why):
    from translate.runtime import _No
    return _No(why)


def who(enc, ref):
    """The number of the object that the IE text `ref` names: `who(k)`, read in the game (DSExpr._id)."""
    m = re.fullmatch(r'"DS(\d+)(?:_\d+)?"', ref)
    if m:
        return m[1]
    m = re.fullmatch(r'Player(\d)', ref)
    if m:
        return str(100000 + int(m[1]))
    owner = enc.env.get('_owner')
    if ref == 'Myself' and owner:
        if not owner[1]:
            raise _no('no creature')
        return str(owner[0])
    k = enc.slot(('stat', ref, objid.STAT), lambda n: [f'GetStat("GLOBAL{n}",{ref},{objid.STAT})'])
    enc.marks = True
    return f'id({k})'


def doer(enc, ref):
    """... as the object of an action: its own name where the text has one."""
    if ref == loops.ME:
        return 'me'
    if re.fullmatch(r'"DS\w+"|Player[1-6]', ref):
        return ref.strip('"')
    return who(enc, ref)


def ref_of(enc, e):
    """IE text of the object expression `e`, else None."""
    e = C.unwrap(e)
    if e[0] == 'num':
        return None
    if e[0] == 'field' and e[1][0] == 'special' and C.fpath(e) == C.F_ID:
        e = ('var', 'gname', e[1][1] - 0x20)
    return C.obj_ref(e, enc.env, enc.chunk)


def register_id(enc, base):
    """The number of the object in `base` (an obj_special register or a fixed object)."""
    env = enc.env
    if base[0] == 'special':
        if base[1] == 0x20 + C.REG_THING and env.get('_in_pack'):
            return 'thing(0)'
        if env.get(f'_number{base[1] - 0x20}'):
            return env[f'_number{base[1] - 0x20}']
    if base[0] == 'special' and env.get(f'_reg{base[1] - 0x20}') == loops.ME:
        return 'member()'
    oid = C._field_oid(base, env)
    if oid is not None:
        return str(abs(oid))
    if base[0] == 'special':
        o = C.field_obj(base, env)
        if o and o[0] == 'ref':
            return who(enc, o[1])
        if base[1] == 0x20 + C.REG_OTHER1:           # SET_OTHER ran in an earlier script
            enc.reads.add(C.OTHER1_GLOBAL)
            return f'some(g({C.OTHER1_GLOBAL}))'
        if base[1] == 0x20 + C.REG_OTHER and (var := env.get(f'_reg{C.REG_OTHER}_var')):
            return object_number(enc, var)
        if base[1] == 0x20 + C.REG_OTHER and o is None and not env.get(f'_reg{C.REG_OTHER}_party') and C.HERE[0] == enc.chunk:
            from translate import byid               # the match of `RANGE(.., NUMTONAME(v))`, v unchanged since
            ids = byid.held(*C.HERE, C.REG_OTHER, enc.ctx)
            if len(ids) == 1 and isinstance(var := next(iter(ids)), tuple):
                return object_number(enc, var)
    raise _no('object')


def object_number(enc, e):
    """An object expression used as a number (NAMETONUM, field 0)."""
    e = C.unwrap(e)
    if e[0] == 'name':
        return str(e[1])
    if e[0] == 'call' and e[1].name in ('NAMETONUM', 'NUMTONAME'):
        return object_number(enc, e[1].args[0])
    if e[0] == 'field' and C.fpath(e) == C.F_ID:
        return register_id(enc, e[1])
    if e[0] == 'var' and e[1] == 'gname' and e[2] >= 5 and e[2] not in (C.REG_MONEY, 9):
        return register_id(enc, ('special', 0x20 + e[2]))
    if e[0] == 'var' and e[1] != 'gname':
        from translate import runtime as R
        v = C.name_value(C.static(e, enc.env, enc.chunk))
        return str(v) if v is not None else R._coord(enc, e)          # a rolled id is in its global
    if e[0] in ('num', 'bin', 'call'):
        return enc(e)
    raise _no('object number')


def scratch_field(path):
    return C.F_DS2_SCRATCH.get(path)


def read(enc, e):
    """The value of field `e` -> expression text, or None when it is no field of this module."""
    env, path = enc.env, C.fpath(e)
    if C.GAME == 'ds2' and enc.chunk == TRACKING and e[1] == ('special', 0x20 + C.REG_OTHER1) and C.field_obj(e[1], env) is None:
        e = ('field', ('special', 0x25), e[2])
    if env.get(f'_lost{e[1:]}'):
        raise _no('its last write is missing')
    if e[1] == ('special', 0x20 + C.REG_THING) and env.get('_in_pack'):
        if path not in (C.F_ID, *THING_VALUE):
            raise _no('field of a thing')
        return 'thing(0)' if path == C.F_ID else 'thing(3)'
    f = scratch_field(path)
    if f is not None:
        sv = C.scratch_var(e, env)
        if sv:
            x = env.get(sv[1])
            if isinstance(x, int) and not isinstance(x, bool):
                return str(x)
            enc.reads.add(sv[0])
            return f'g({sv[0]})'
        return f'f({f},{register_id(enc, e[1])})'
    if path == C.F_DS1_CHARGES:
        v = C.field86_var(e, env)
        if not v:
            raise _no('charges')
        enc.reads.add(v[0])
        return f'sub({v[2]},g({v[0]}))' if v[2] > 0 else f'g({v[0]})'
    if path == C.F_ID:
        return register_id(enc, e[1])
    if path == F_VALUE:                              # what an item is worth, or what a script stored there
        oid = register_id(enc, e[1])
        if not oid.isdigit():
            raise _no('the value of an unknown item')
        return f'worth({oid},{C.ITEM_VALUES.get(int(oid), 0)})'
    if path in F_PSP or path in F_MAX_PSP:
        ref = ref_of_base(e[1], env, enc.chunk)
        if ref is None:
            raise _no('object')
        enc.reads.add('@')
        return f'{"psps" if path in F_PSP else "maxpsp"}({doer(enc, ref)})'
    if path in C.F_FACING:
        o = C.field_obj(e[1], env)
        ref = o and (o[1] if o[0] == 'ref' else f'"DS{o[1]}"' if o[2] else None)
        if not ref:
            raise _no('facing of no creature')
        enc.reads.add('@')
        if C.GAME == 'ds1' and C.WALKER_FACING and not C.CLICK_FACING and ref == 'LastTrigger':
            area = C.REGION_AREAS.get(getattr(enc.ctx, 'region', None))
            if areaproj.is_iso(area):
                return f'walkface({doer(enc, ref)})'
        return f'face({doer(enc, ref)})'
    if path in CLASS_CODES:
        raise _no('class code (its element is not kept)')          # only class_test asks it
    if path == C.F_STATUS and env.get(f'_reg{C.REG_OTHER}') == loops.ME and e[1] == ('special', 0x20 + C.REG_OTHER):
        return f'state({C.STATE_STUNNED})'                       # only the member that a walk over the party is at (onecall._Sum)
    if path in C.F_DS2_ALLEGIANCE:
        ref = ref_of_base(e[1], env, enc.chunk)
        if ref is None or ref == loops.ME:
            raise _no('allegiance of nobody')
        return f'side({enc.stat(ref, STAT_SPECIFIC)},{enc.stat(ref, STAT_EA)})'
    if path == C.F_CLASS_BITS:
        ref = ref_of_base(e[1], env, enc.chunk)
        if ref is None:
            raise _no('object')
        enc.reads.add('@')
        text = doer(enc, ref)
        if e[1] in C.PC_SPECIAL and text.startswith(('id(', 'Player')):
            text = 'party'           # any member's class will do (core.bitsnoop_formula, skill-checks.md)
        return f'clsbits({text})'
    stat = STATS.get(path)
    race = path in C.F_RACE
    if stat is None and not race:
        return None
    o = C.field_obj(e[1], env)
    if o is None:
        oid = C._field_oid(e[1], env)
        if oid is None:
            raise _no('object')
        ref = f'"{C.obj_script_name(abs(oid))}"'
    elif o[0] == 'id' and not o[2]:
        raise _no('field of no creature')
    else:
        ref = o[1] if o[0] == 'ref' else 'Myself'
    if race:
        pairs = ','.join(f'{ie},{ds}' for ds, ie in sorted(C.RACE_IDS.items()))
        return f'pick({enc.stat(ref, STAT_RACE)},{pairs},0)'
    return enc.stat(ref, stat)


def carrier(enc, e):
    """The holder of items in GIVE / TAKE / SEARCH / DROP."""
    from translate import actions as A
    if A._is_party(e, enc.env, enc.chunk):
        return 'party'
    return _actor(enc, e)


def _actor(enc, e):
    ref = ref_of(enc, e)
    if ref is None:
        n = C.unwrap(e)
        if n[0] == 'call' and n[1].name == 'NUMTONAME':
            return object_number(enc, n)
        raise _no('carrier')
    return doer(enc, ref)


def item(enc, e):
    """The item's id. A constant must be a converted item."""
    from translate import actions as A
    oid, res = A._item(e, enc.env, enc.chunk)
    if oid is not None:
        if res is None:
            raise _no('no converted item')
        return str(oid)
    return object_number(enc, e)


def class_test(enc, l, op, r):
    """`obj.<class code> > 12` (GPL 24@0x099a: a ranger) -> expression text; None: another expression. The port keeps no
    element, so only a test that is the same for all four codes of a cleric, druid or ranger, and for a fighter (9) and a
    gladiator (10), can be asked. GPL 125@0x0230 asks for the one element, so it stays a TODO."""
    l, r = C.unwrap(l), C.unwrap(r)
    if l[0] != 'field' or (path := C.fpath(l)) not in CLASS_CODES or r[0] != 'num' or op not in TESTS:
        return None
    if any(len({TESTS[op](code, r[1]) for code in same}) > 1
           for same in (range(1, 5), range(5, 9), range(9, 11), range(13, 17))):
        return None
    if C.GAME == 'ds2' and enc.chunk == TRACKING and l[1] == ('special', 0x20 + C.REG_OTHER1) and C.field_obj(l[1], enc.env) is None:
        l = ('field', ('special', 0x25), l[2])
    ref = ref_of_base(l[1], enc.env, enc.chunk)
    if ref is None:
        raise _no('object')
    enc.reads.add('@')
    levels = ','.join(enc.stat(ref, s) for s in STAT_LEVELS)
    return f'{R_BIN[op]}(cls({doer(enc, ref)},{CLASS_CODES[path]},{levels}),{r[1]})'


def item_call(enc, ins):
    """GIVE / TAKE -> the call that does it and gives how many (DSUN.EXE's result), None: not one of these."""
    if ins.name == 'SEARCH':
        return search(enc, ins)
    if ins.name == 'DROP' and C.GAME == 'ds2' and C.static(ins.args[0], enc.env, enc.chunk) == 1:
        enc.reads.add('@')                           # 0: he has none (GPL 80@0x03d4 then makes one)
        return f'drop({item(enc, ins.args[1])},{carrier(enc, ins.args[2])})'
    if ins.name not in ('GIVE', 'TAKE'):
        return None
    n, what, a, b = ins.args[:4]
    if no_such_item(what, enc.env, enc.chunk):
        return '0'
    stat = lambda e: C.static(e, enc.env, enc.chunk)
    if stat(what) == ANY:
        if ins.name == 'GIVE' or stat(n) != ANY:
            raise _no('some of every item')
        enc.reads.add('@')
        return f'strip({owner_of_pack(enc, a)},{"none" if stat(b) == NOWHERE else owner_of_pack(enc, b)})'
    if ins.name == 'GIVE':
        if stat(b) != NOWHERE or stat(a) == NOWHERE:
            raise _no('GIVE from somebody')
        to = 'Player1' if (w := carrier(enc, a)) == 'party' else w
        text = f'give({enc(n)},{item(enc, what)},{to})'
    else:
        text = f'take({enc(n)},{item(enc, what)},{carrier(enc, a)})'
        if stat(b) != NOWHERE:
            to = carrier(enc, b)
            text = f'give({text},{item(enc, what)},{"Player1" if to == "party" else to})'
    enc.reads.add('@')
    return text


def no_such_item(e, env, chunk):
    """The id of a constant item that no record has: GIVE and TAKE move nothing then (actors.write_item_rolls)."""
    from translate import actions as A
    oid = A._item(e, env, chunk)[0]
    return oid if oid is not None and oid not in (ANY, NOWHERE) and C._no_such_item(oid) else None


def owner_of_pack(enc, e):
    """The one object whose whole pack is meant: gname[5] is the member who acts here, not the party."""
    ref = ref_of(enc, e)
    if ref is None:
        if C.static(e, enc.env, enc.chunk) == 32766:
            return 'party'
        raise _no('carrier')
    return doer(enc, ref)


# SEARCH criteria (field, operator, value) in DS1's numbers (core._search_parts; dsun-exe-reference SEARCH)
S_COUNT, S_AMOUNT, S_VALUE = (72, 3, None), (82, 2, None), (('ds2', 3), 2, None)
PACK = (77, 80), (0, 0)


THING_VALUE = (('ds2', 3), (3,))


def merchant(enc, who):
    """The merchant whose pack `who` is, as the store that holds his things now, else None."""
    who = C.unwrap(who)
    stores = getattr(enc.ctx, 'stores', {})
    oid = C.obj_id(who, enc.env, enc.chunk) if who[0] != 'num' else None
    if oid is None and tuple(who[:3]) in (('var', 'gname', 6), ('var', 'gname', 7), ('var', 'gname', C.REG_OTHER1)):
        sold = [s for s in C.DIALOG_SPEAKERS or () if s in stores]
        oid = sold[0] if len(sold) == 1 and len(C.DIALOG_SPEAKERS) == 1 else None
    if oid is None and (m := re.fullmatch(r'"DS(\d+)"', ref_of(enc, who) or '')):
        oid = int(m[1])
    return oid if oid in stores else None


def search(enc, ins):
    """SEARCH -> how many of an item somebody has, what they are worth, or how much somebody carries in all."""
    who, words, crit = C._search_parts(ins)
    crit = [tuple(c) for c in crit]
    enc.reads.add('@')
    if len(crit) == 1 and crit[0] in (S_COUNT, S_AMOUNT) and words in PACK:
        oid = C.obj_id(who, enc.env, enc.chunk) if who[0] != 'num' else None
        stores = getattr(enc.ctx, 'stores', {})             # a merchant's things are in the store
        if oid is None and tuple(who[:3]) in (('var', 'gname', 6), ('var', 'gname', 7)):
            sold = [s for s in C.DIALOG_SPEAKERS or () if s in stores]
            oid = sold[0] if len(sold) == 1 else None
        if oid is not None and oid in stores:
            return f'stock({oid})'
        return f'items({owner_of_pack(enc, who)},{int(crit[0] == S_AMOUNT)})'
    if not crit or crit[0][:2] != (72, 4) or crit[0][2] is None:
        raise _no('SEARCH criteria')
    if words in PACK and len(crit) == 1 and (oid := merchant(enc, who)) is not None:
        return f'sold({oid},{object_number(enc, crit[0][2])})'
    what = item(enc, crit[0][2])
    if words == 'ready' and len(crit) == 1:
        return f'worn({what},{carrier(enc, who)})'
    if words not in PACK or len(crit) > 2:
        raise _no('SEARCH range')
    if len(crit) == 2 and crit[1][:2] == (85, 4) and C.unwrap(crit[1][2]) in C.DS1_WORN_SLOTS:
        return f'worn({what},{carrier(enc, who)})'          # as core.search_formula
    has = f'has({what},{carrier(enc, who)})'
    if len(crit) == 1:
        return f'gt({has},0)'
    if crit[1] in ((82, 2, None), (82, 3, None), S_COUNT):
        return has
    if crit[1] == S_VALUE and what.isdigit():
        return f'mul({has},{C.ITEM_VALUES.get(int(what), 0)})'
    raise _no('SEARCH criteria')


def held_count(enc, e):
    """A variable that stands for an item's total, or a sum of some, without holding the number (core.count_var_set)
    -> expression text, or None."""
    held = C._held_counts(e, enc.env, enc.chunk)
    if held is None:
        return None
    if any(f'_counted{C.var_key(v, enc.chunk)}' in enc.env for v in C._vars_in(e)):
        raise _no('the items have moved since')
    out = str(held[1])
    for who, res, mark in held[0]:
        t = f'has({int(res[2:])},{"party" if who is None else doer(enc, who)})'
        if mark:
            enc.reads.add(mark)
            t = f'if(g({mark}),{t},0)'
        out = t if out == '0' else f'add({out},{t})'
    enc.reads.add('@')
    return out


# what a script does after SHOP that later talks depend on; the lines it says there are dropped (dlgbuild, SHOP).
# DS1 GPL 25@0x0452-0x04ae: gnum[33] = how many things Kel (107) has left; 0 makes him say so (@0x0054)
AFTER_SHOP = {('ds1', 25, 0x044e): (('gnum', 33), 107)}
# ... or the text itself. DS2 GPL 54@0x1ebb-0x1fc4, gifts of arms for Alhena (8): what she has now is worth more than before
# (gnum[26], counted before the shop opened): everyone gets the difference as experience, 8000 at most
AFTER_SHOP_TEXT = {('ds2', 54, 0x1eb8):
                   'do(let(GN018,0),things(8,when(lt(thing(3),9999),let(GN018,add(g(GN018),thing(3))))),'
                   'when(gt(g(GN018),g(GN026)),let(GN018,sub(g(GN018),g(GN026))),when(gt(g(GN018),8000),let(GN018,8000)),'
                   'award(add(g(GN003),g(GN018))),let(GN003,0)))'}


def after_shop(ins, chunk, ctx):
    """Actions in front of the StartStore: DSStore evaluates the token's text once the store closes."""
    text = AFTER_SHOP_TEXT.get((C.GAME, chunk, ins.addr))
    if text:
        return [f'SetToken("DSCLOSE",{ctx.string_ref(text)})']
    site = AFTER_SHOP.get((C.GAME, chunk, ins.addr))
    if site is None:
        return []
    (kind, idx), oid = site
    text = f'let({C.var_name(kind, idx, chunk)},stock({oid}))'
    return [f'SetToken("DSCLOSE",{ctx.string_ref(text)})']


def _run(ctx, env, chunk, build):
    """`build(encoder)` -> the expression -> the actions that run it, or None."""
    from translate import runtime as R
    enc = R._Encoder(env, chunk, ctx)
    try:
        text = build(enc)
    except R._No:
        return None
    return None if text is None else R._call(enc, text, ctx)


def item_actions(ins, env, chunk, ctx):
    """A GIVE, TAKE or DROP statement that no action can say -> actions, or None."""
    if ins.name == 'DROP':
        n, what, a = ins.args[:3]
        if C.static(n, env, chunk) != 1:
            return None

        def drop(enc):
            who = carrier(enc, a)
            if C.GAME == 'ds1' and (who == 'party' or who.startswith('Player') or who.startswith('id(')):
                # right after a GIVE that found room (DS1 GPL 137@0x1ea1, 8@0x11b3): as written the filled pot would lie on
                # the ground at once. DSUN.EXE's DROP is not read yet, so these stay TODOs. DS2's scripts show what it
                # does there: the gem a player does not want to keep (267@0x0951, 0x0a76), and 80@0x03d4 and 297@0x1787,
                # where the script lays a new one at his cell when he has none to DROP
                raise _no('DROP by the party')
            return f'drop({item(enc, what)},{who})'
        return _run(ctx, env, chunk, drop)
    return _run(ctx, env, chunk, lambda enc: item_call(enc, ins))


def lay_on_scenery(item_id, n, to, env, chunk, ctx):
    """GIVE of new items to an object that is no creature (GPL 185@0x0244: the cache under a rune; 325@0x08a7: the chest the
    party has opened) -> actions, or None. The port's scenery has no pack: the items lie where the region has the object; of
    several copies on the one whose click started the dialog, when that is known (C.loot_name; 300@0x016b); else, and when a
    TRANSFORM made the object (chest -> 2210), at the feet of the party's first member."""
    from translate import runtime as R
    oid = C.obj_id(to, env, chunk)
    if oid is None and C.unwrap(to)[:3] == ('var', 'gname', 7):
        oid = env.get('_click_host')                       # a dialog the click on it started
    if not isinstance(oid, int) or not C.MINDS or abs(oid) in C.MINDS or ctx.placed_actor(oid):
        return None
    n_here = ctx.max_times_placed(oid)
    enc = R._Encoder(env, chunk, ctx)
    text = f'spot({oid})' if n_here == 1 else (f'laid({oid},' if n_here else 'feet(') + f'{enc.point("Player1")})'
    if n_here > 1 and env.get('_click_at') and oid == env.get('_click_host'):
        text = f'g({env["_click_at"]})'                    # the clicked copy told where it stands (bafbuild.start_dialog)
    make = f'CreateCreatureImpassableAllowOverlap("{C.roll_name(item_id, 1)}",[@],0)'
    return R._call(enc, '|'.join([text] + [make] * n), ctx)


def damage_actions(ins, env, chunk, ctx):
    from translate import actions as A, runtime as R
    target, amount = ins.args[:2]

    def damage(enc):
        # Only explicit PARTY hits everyone. gname[5] acts for the shared pack alone.
        if C.static(target, env, chunk) == A.PARTY:
            who = 'party'
        elif C.GAME == 'ds2' and chunk == 9 and ref_of(enc, target) == 'LastTrigger':
            # The grate's move boxes start on Entered(Player1). LastTrigger can
            # change on resume, and a PC has no scenery/creature id in stat 179.
            who = 'Player1'
        else:
            who = _actor(enc, target)
        return f'dmg({who},{R._coord(enc, amount)})'

    return _run(ctx, env, chunk, damage)


def target(enc, base):
    """The creature in `base` (a name or a register) as an action's object: its name, else the number the game finds."""
    ref = ref_of_base(base, enc.env, enc.chunk)
    return register_id(enc, base) if ref is None else doer(enc, ref)


def transition_line(line, env, chunk, ctx):
    """DS2 REQUEST 39 with a rolled line number (GPL 163@0x0530: 31 + RAND(4))."""
    from translate import runtime as R
    return _run(ctx, env, chunk, lambda enc: f'intr({R._coord(enc, line)})')


def turn_actions(base, val, env, chunk, ctx):
    """obj.32 = a computed facing."""
    return _run(ctx, env, chunk, lambda enc: f'turn({target(enc, base)},{enc(val)})')


def base_of(e):
    """gname[k] / name(-n) -> the object part of a ('field', object, path) node."""
    e = C.unwrap(e)
    if e[0] == 'name':
        return ('obj', e[1])
    if e[0] == 'var' and e[1] == 'gname':
        return ('special', 0x20 + e[2])
    if e[0] == 'field' and C.fpath(e) == C.F_ID:
        return e[1]
    return None


def write(tgt, val, env, chunk, ctx, unknown):
    """`tgt = val` for a field that needs the game (SET, SETRECORD, REQUEST 49) -> actions, or None. `unknown`: core.STALE
    in scripts, core.OPAQUE in dialogs, for what later tests know of the field."""
    from translate import runtime as R
    if tgt[0] != 'field' or ctx is None or tgt[1] is None:
        return None
    path = C.fpath(tgt)
    f = scratch_field(path)
    if f is None:
        if path == F_DEFENSE:
            return _defense(tgt, val, env, chunk)
        if path in C.F_FACING:
            return turn_actions(tgt[1], val, env, chunk, ctx)
        if path in (C.F_HP, F_HP2) or path in WRITTEN_STATS:
            return _set_stat(tgt, STATS[path], val, env, chunk, ctx)
        if path in F_PSP:
            ref = ref_of_base(tgt[1], env, chunk)
            return ref and _run(ctx, env, chunk, lambda enc: f'psp({doer(enc, ref)},{enc(val)})')
        if path == C.F_FLAGS:
            return _door_state(tgt, val, env, chunk, ctx)
        if path == F_VALUE:
            return _run(ctx, env, chunk, lambda enc: f'put(3,{register_id(enc, tgt[1])},{enc(val)})')
        return None
    sv = C.scratch_var(tgt, env)
    if sv:
        known = env.get(sv[1])
        env.pop(f'_lost{tgt[1:]}', None)
        got = R.store(sv[0], _bytes(val, f), env, chunk, ctx)
        if got is None:
            env[f'_lost{tgt[1:]}'] = True
            return None
        env[sv[1]] = unknown
        C._drop_copies(env, sv[1], unknown)
        del known
        return got[0]
    acts = _run(ctx, env, chunk, lambda enc: f'put({f},{register_id(enc, tgt[1])},{enc(val)})')
    if acts is None:
        return None
    # it may be an object that this script also knows by name: what it knew of any field f waits for the game
    for k in [k for k in env if isinstance(k, tuple) and len(k) == 2 and k[0] == f'f{f}']:
        env[k] = unknown
        C._drop_copies(env, k, unknown)
    return acts


def _defense(tgt, val, env, chunk):
    """DS2 obj.19 = a special-defense code, or `obj.19 | k` of a creature that no script changed yet."""
    base = ('field', tgt[1], tgt[2])
    ref, oid = ref_of_base(tgt[1], env, chunk), C._field_oid(tgt[1], env)
    old = C.DEFENSE_CODES.get(abs(oid)) if oid is not None else None
    if ref is None or old is None:
        return None
    e = C.unwrap(val)
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '|' and C.unwrap(e[1][0]) == base:
        k = C.static(e[1][2], env, chunk)
        new = old | k if isinstance(k, int) else None
    else:
        new = C.static(val, env, chunk)
    if not isinstance(new, int) or not 0 <= new < 100:
        return None
    import defcode
    return [f'ApplySpellRES("{defcode.spell(old, new)}",{ref})']


def ref_of_base(base, env, chunk):
    """IE text of the object part of a field node, else None."""
    return C.obj_ref(('name', abs(base[1])) if base[0] == 'obj' else ('var', 'gname', base[1] - 0x20), env, chunk)


def _bytes(val, f):
    return val if f == 7 else ('bin', (val, '&', ('num', 255)))


def _set_stat(tgt, stat, val, env, chunk, ctx):
    """obj.13 = v: the hit points (DS1 67); an ability of the character sheet; a level."""
    v = C.static(val, env, chunk)
    ref = ref_of_base(tgt[1], env, chunk)
    oid = C._field_oid(tgt[1], env)
    if ref is None or oid is not None and C.MINDS and abs(oid) not in C.MINDS:      # an item (the Grate, GPL 137@0x0acc)
        return None
    if isinstance(v, int) and not isinstance(v, bool):
        return [f'ChangeStat({ref},{stat},{v},FALSE)']
    return _run(ctx, env, chunk, lambda enc: f'stat({doer(enc, ref)},{stat},{enc(val)})')


# The drain in Romila's room (DS2 GPL 180@0x0608, field 8 &~ 8). In the port it can be looked at from the start, and what
# its LOOK handler finds hangs on gflag[408], which the same page sets (GPL 185@0x0097)
DRAIN = 1926


def _door_state(tgt, val, env, chunk, ctx):
    """`obj.8 &~ 4` of a door (GPL 91@0x16a4: its key fits): no longer stuck, the player can work it."""
    e, oid = C.unwrap(val), C._field_oid(tgt[1], env)
    door = ctx.door(abs(oid)) if oid is not None else None
    if C.GAME == 'ds2' and oid is not None and abs(oid) == DRAIN and door is None and val == ('bin', (tgt, '&~', ('num', 8))):
        return []
    if door is None or e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != '&~' or C.unwrap(e[1][0]) != tgt \
            or C.static(e[1][2], env, chunk) != doors.STUCK:
        return None
    return [f'Unlock("{door.name}")'] if door.stuck else []


def no_effect(tgt, env):
    """Why a write to field `tgt` changes nothing, else None. DS2 field 8 is a byte of the item record; a creature's
    combat record has no such field (offset -1 in OBJEX FNFO 1; .okf/reference/ds2-field-map.md)."""
    path, oid = C.fpath(tgt), C._field_oid(tgt[1], env) if tgt[0] == 'field' else None
    if oid is None or not C.MINDS:
        return None
    if C.GAME == 'ds2' and abs(oid) in C.MINDS and path == C.F_FLAGS:
        return f'object {abs(oid)} is a creature, whose record has no field {tgt[2][0]} (an item field)'
    return None


def why_not(tgt, val, env, chunk):
    """The reason of the note for an assignment that has no actions."""
    if tgt[0] == 'field' and (why := no_effect(tgt, env)):
        return f'assignment; no effect: {why}'
    return 'assignment not expressible'
