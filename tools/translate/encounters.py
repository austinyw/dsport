"""DS1 region-entry random encounters (GPL 98) as a compact runtime state machine (task ds1-encounter-runtime-form).

GPL 98@0x0001 rolls `RAND(99) < gnum[77]`, picks a 9-monster table and 4 + 4 spawn cells by region (`gname[4]`),
a monster bucket by `RAND(999)` (`RAND(666)` with gflag[138]) and a count, then CLONEs one group, with 50 % a
second one. Walked statically it forks at every RAND and never reaches its CLONE (`NUMTONAME(lnum[1])`), so the
walk runs only its tail (core.CALL_ENTRY) and the call site leaves the chance in DS_ENCP (`start_actions`). This
module reads the tables from GPL 98's IR and writes the area blocks that roll and spawn at runtime (`area_blocks`,
one step per script pass, weighted RESPONSEs for the random picks):

  DS_ENCP = -7          the call, its chance not foldable: GN077 -> DS_ENCP, GF394 -> DS_ENCF, both reset (the tail's job)
  DS_ENCP = p (1..100)  the call: roll RESPONSE #p / #(100-p) -> -1 (and gflag[189] = 1) or 0
  DS_ENCP = -1          the groups: 25 % one (DS_ENCS 1), 25 % none (DS quirk, below), 50 % two (DS_ENCS 2)
  DS_ENCP = -2          the monster bucket (DS_ENCM) by the RAND(999) / RAND(666) thresholds
  DS_ENCP = -3          its count (DS_ENCK)
  DS_ENCP = -4          the cell (DS_ENCC): one of 4 A cells for group A (DS_ENCG 0), of 4 B cells for group B
  DS_ENCP = -5          one copy per pass while DS_ENCK > 0; then hostile (REQUEST 18), the sight handler, the
                        2 escorts of 289/290/293
  DS_ENCP = -6          group B (A's bucket with a new count, or a fresh bucket when gflag[394] was set at the
                        call, DS_ENCF = 1) or the end (0)

DS quirk kept: with no second group and the "B cell first" half (lflag[1] = 1, 25 % of the encounters) GPL 98
CLONEs `NUMTONAME(lnum[3])` with lnum[3] unset, so nothing spawns but gflag[189] is set.
Not kept: CLONE's retry on a blocked cell (up to 6 tries with a new cell); GemRB's CreateCreature finds the
nearest free spot itself.
"""
import gplir
from translate import core as C

CHUNK = 98
TAIL = 0x0280                       # gnum[77] = 0 ... : where the walk of CALL_GLOBAL(@0001, 98) starts
VAR_P, VAR_M, VAR_F = 'DS_ENCP', 'DS_ENCM', 'DS_ENCF'
# monster buckets in GPL 98@0x0359 order: (table variable gnum[n], upper bound of lnum[0], count = RAND(r) + c)
BUCKETS = ((62, 50, 0, 1), (61, 125, 1, 2), (60, 225, 2, 2), (59, 325, 1, 2), (58, 450, 2, 2),
           (3, 575, 2, 3), (13, 725, 4, 2), (57, 875, 5, 2), (27, 1000, 4, 3))
ESCORTED, ESCORT = (289, 290, 293), 296     # GPL 98@0x0292: these bring 2 of 296 to their cell
RANGE = 18                                  # CREATE_INLOS_TRIGGER(22, 74, copy, 18)
SIGHT = (74, 0x16)                          # the copies' sight handler (GPL 74@0x0016)
GF_CHANCE, GF_FRESH, GF_DONE = 138, 394, 189
RESOLVE = -7                        # DS_ENCP -7: the chance is in GN077 (the walk could not fold it); the tail's
RESOLVE_ACT = f'SetGlobal("{VAR_P}","GLOBAL",{RESOLVE})'    # resets of gnum[77] and gflag[394] (0x0280, 0x0285)
RESOLVED = (('var', 'gnum', 77), ('var', 'gflag', GF_FRESH))  # move to the area blocks that read them; the walk
TAIL_RESOLVED = 0x028b                                         # goes on at gflag[395] = 0


def _num(e):
    e = C.unwrap(e)
    return e[1] if e[0] == 'num' else None


def _oid(e):
    """NAMETONUM(name(-oid)) -> oid."""
    found = []

    def walk(x):
        if isinstance(x, gplir.Instr):
            for y in x.args:
                walk(y)
        elif isinstance(x, tuple):
            if len(x) == 2 and x[0] == 'name' and isinstance(x[1], int):
                found.append(abs(x[1]))
            for y in x[1:]:
                walk(y)
    walk(e)
    return found[0] if found else None


def tables(g, ft):
    """{region: (monsters, cells)}: the 9 template oids in BUCKETS order and the 8 cells (lnum[13..28]:
    4 A cells, then 4 B cells) of every `gname[4]` case of GPL 98."""
    ch = gplir.Chunk(g, 'GPL ', CHUNK, ft)
    cases, out = {}, {}
    pending = None
    for ins in ch.ins:                      # COMPARE(gname[4]) IFCOMPARE(r) CALL_LOCAL(region routine)
        if ins.name == 'IFCOMPARE':
            pending = _num(ins.args[0])
        elif ins.name == 'CALL_LOCAL' and pending is not None:
            cases[pending] = gplir.addr_of(ins.args[0]); pending = None
        elif ins.name == 'CMPEND' and cases:
            break
    for region, addr in cases.items():
        k = ch.index(addr)
        table, cells = None, {}
        while k is not None and k < len(ch.ins) and ch.ins[k].name not in ('LOCAL_RET', 'END_FUNCTION'):
            ins = ch.ins[k]
            if ins.name == 'CALL_LOCAL' and table is None:
                table = gplir.addr_of(ins.args[0])
            dst = ins.args[0] if ins.args else None
            if dst and isinstance(dst, tuple) and dst[0] == 'var' and dst[1] == 'lnum' and 13 <= dst[2] <= 28:
                cells[dst[2]] = _num(ins.args[-1])
            k += 1
        mons = {}
        k = ch.index(table) if table is not None else None
        while k is not None and k < len(ch.ins) and ch.ins[k].name != 'LOCAL_RET':
            ins = ch.ins[k]
            dst = ins.args[0] if ins.args else None
            if dst and isinstance(dst, tuple) and dst[0] == 'var' and dst[1] == 'gnum':
                mons[dst[2]] = _oid(ins.args[-1])
            k += 1
        if len(cells) == 16 and all(mons.get(b[0]) for b in BUCKETS):
            out[region] = ([mons[b[0]] for b in BUCKETS],
                           [(cells[13 + 2 * i], cells[14 + 2 * i]) for i in range(8)])
    return out


def buckets(fresh_max):
    """[(bucket index, weight)] of `lnum[0] = RAND(fresh_max)` (0..fresh_max)."""
    out, lo = [], 0
    for i, (_, hi, _, _) in enumerate(BUCKETS):
        n = min(hi, fresh_max + 1) - lo
        if n > 0:
            out.append((i, n))
        lo = hi
    return out


def counts(i, chance):
    """Counts of bucket i (equal odds): RAND(r) + c, + RAND(1) + 1 with gflag[138]."""
    _, _, r, c = BUCKETS[i]
    base = [c + k for k in range(r + 1)]
    if not chance:
        return base
    from collections import Counter
    return sorted(Counter(b + e for b in base for e in (1, 2)).elements())


# Where the copies of a group stand around its cell, nearest first: two search-map cells (16x12 px) apart. On one
# point GemRB leaves some 6 px apart, and those block each other's path searches for good (D1RG05, 3-7 copies:
# 43 of 72 groups on one point had copies that never left, 0 of 65 on these spots).
SPOTS = sorted(((32 * x, 24 * y) for x in range(-2, 3) for y in range(-2, 3)),
               key=lambda c: (c[0] ** 2 + c[1] ** 2, -c[0], -c[1]))


def start_actions(env, chunk, ctx, region=None):
    """At GPL 98's tail (the walk's entry for CALL_GLOBAL(@0001, 98)): leave the chance gnum[77] and gflag[394]
    for the area blocks. `region`: the region when the caller knows it (a MAS init runs in its own region).
    -> (actions, why) ; why: a TODO note."""
    if C.GAME != 'ds1':
        return [], None
    p = C.static(('var', 'gnum', 77), env, chunk)
    r = C.static(('var', 'gname', C.REG_REGION), env, chunk)
    region = r if isinstance(r, int) else region
    if p == 0:
        return [], None                     # no chance: GPL 98 rolls nothing
    if isinstance(p, int) and not isinstance(region, int):
        return [], f'GPL 98 random encounter (chance {p}) in a computed region'
    if isinstance(p, int) and region not in encounter_tables(ctx):
        return [], None                     # no table: nothing spawns (MAS 3)
    if not isinstance(p, int):
        # a resume unit after a join cut (MAS 9, 27), or a call with no set of its own (MAS 35's first, GPL 78;
        # DS: the 0 the last call left): GN077 and GF394 hold them at runtime and the area blocks read them
        return [RESOLVE_ACT], None
    fresh = C.static(('var', 'gflag', GF_FRESH), env, chunk)
    acts = [f'SetGlobal("{VAR_P}","GLOBAL",{min(max(p, 1), 100)})']
    if isinstance(fresh, int):
        acts.append(f'SetGlobal("{VAR_F}","GLOBAL",{1 if fresh else 0})')
    else:
        acts.append(f'SetGlobal("{VAR_F}","GLOBAL",0)')
    return acts, None if isinstance(fresh, int) else 'GPL 98: computed gflag[394] taken as 0'


def template_oids(g, ft):
    """Every encounter monster (and the escort): CLONE templates, so SET_ALLEGIANCE reaches all copies."""
    out = set()
    for mons, _ in tables(g, ft).values():
        out |= set(mons) | ({ESCORT} if set(mons) & set(ESCORTED) else set())
    return out


_TABLES = {}    # (game, id of the GPL data) -> tables(): a pure function of the game data, so dialog jobs
                # (driver._RecordCtx, which allows no new Ctx fields) read it too


def encounter_tables(ctx):
    key = (C.GAME, id(ctx.g))
    if key not in _TABLES:
        _TABLES[key] = tables(ctx.g, ctx.ft) if C.GAME == 'ds1' else {}
    return _TABLES[key]


def register(ctx, regions):
    """Before the handler loop: the templates' sight handler (one T<L><oid>; the copies share the template's
    CRE script) and their creatures, for the regions being built. -> {oid: handler number}"""
    out = {}
    tabs = encounter_tables(ctx)
    for rid in regions:
        if rid not in tabs or rid not in ctx.areas:
            continue
        ctx.region = rid
        for oid in set(tabs[rid][0]) | ({ESCORT} if set(tabs[rid][0]) & set(ESCORTED) else set()):
            ctx.templates.add(oid)
            ctx.creature(oid)
            out[oid] = ctx.entity_handler('L', oid, SIGHT[0], SIGHT[1], RANGE, 'CREATE_INLOS_TRIGGER')
    return out


# GPL 99 (on leaving a region with gflag[189] set) TELEPORTs every encounter monster of the region to storage.
# A GemRB name reaches one of the copies the area blocks spawn (they all share DS<oid>), and a map without the
# party runs no scripts (Map::UpdateScripts), so the copies clear themselves on re-entry: the cleanup sets
# DS_ENCL<rr>; the region's area script, first thing on re-entry, flips the region's generation DS_ENCV<rr>
# (0/1); every copy notes the generation it was born in (its LOCALS DS_ENCV = generation + 1) and destroys
# itself once the region's generation differs. One flip per visit at most, so two generations are enough.
STAMP = 'DS_ENCV'


def _gen_vars(rid):
    return f'DS_ENCL{rid:02X}', f'DS_ENCV{rid:02X}'


def cleanup_actions(ctx, env, chunk, oid):
    """TELEPORT(name(-oid), 255) in GPL 99: with the region's first table monster (one per cleanup; GPL 99
    stores all of them), mark the region left with an encounter out (DS_ENCL<rr> = 1)."""
    if C.GAME != 'ds1' or chunk != 99 or oid is None:
        return []
    rid = C.static(('var', 'gname', C.REG_REGION), env, chunk)
    mons = encounter_tables(ctx).get(rid, ((),))[0] if isinstance(rid, int) else ()
    if not mons or oid != mons[0] or rid not in ctx.areas:
        return []
    return [f'SetGlobal("{_gen_vars(rid)[0]}","GLOBAL",1)']


def copy_blocks(ctx, oid, regions):
    """Blocks of template oid's CRE script (shared by every copy): note the generation of birth, then destroy
    itself after the region's generation flipped (see STAMP)."""
    out = ''
    for rid in sorted(regions):
        mons = encounter_tables(ctx).get(rid, ((),))[0]
        if rid not in ctx.areas or not (oid in mons or (oid == ESCORT and set(mons) & set(ESCORTED))):
            continue
        here = f'AreaCheck("{ctx.region_area(rid)}")'
        left, v = _gen_vars(rid)
        out += f'\n// GPL 99 removes the encounter copies of region {rid} on leaving it (encounters.py)\n'
        # the region still marked left (the area script's flip is queued, so on re-entry the copies run a pass
        # before it lands): only old copies see this; going now keeps a copy from opening a dialog first,
        # which freezes its script (ds1_encounter_cleanup failed so)
        out += f'IF\n  {here}\n  Global("{left}","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    DestroySelf()\nEND\n'
        for gen in (0, 1):
            out += (f'IF\n  {here}\n  Global("{STAMP}","LOCALS",0)\n  Global("{v}","GLOBAL",{gen})\nTHEN\n'
                    f'  RESPONSE #100\n    SetGlobal("{STAMP}","LOCALS",{gen + 1})\n    Continue()\nEND\n')
        for gen in (0, 1):
            out += (f'IF\n  {here}\n  Global("{STAMP}","LOCALS",{gen + 1})\n  !Global("{v}","GLOBAL",{gen})\n'
                    f'THEN\n  RESPONSE #100\n    DestroySelf()\nEND\n')
    return out


def _block(cond, responses, comment=None):
    """A block ending in Continue(): it never holds off the init's units below it (region_encounter_init_fast);
    its SetGlobals are queued, so the next step's block matches only on the next pass."""
    out = (f'\n// {comment}\n' if comment else '\n') + 'IF\n' + ''.join(f'  {c}\n' for c in cond) + 'THEN\n'
    for w, acts in responses:
        out += f'  RESPONSE #{w}\n' + ''.join(f'    {a}\n' for a in acts + ['Continue()'])
    return out + 'END\n'


def area_blocks(ctx, rid, handlers):
    """The encounter blocks of region rid's area script (above its init: each fires once per step, one step
    per script pass). DS_ENCP: p > 0 roll; -1 one or two groups (DS_ENCS 1/2); -2 pick the bucket (DS_ENCM);
    -3 its count (DS_ENCK); -4 the cell (DS_ENCC, A cells for group DS_ENCG 0, B cells for 1); -5 one copy per
    pass while DS_ENCK > 0, then hostility, the sight handler and the escort; -6 group B or the end."""
    tabs = encounter_tables(ctx)
    if rid not in tabs or not handlers:
        return ''
    from translate import actions as A
    ctx.region = rid
    mons, cells = tabs[rid]
    g = lambda var, v: f'Global("{var}","GLOBAL",{v})'
    s = lambda var, v: f'SetGlobal("{var}","GLOBAL",{v})'
    P, M, K, CELL, GRP, TWO = VAR_P, VAR_M, 'DS_ENCK', 'DS_ENCC', 'DS_ENCG', 'DS_ENCS'
    gf138 = C.var_name('gflag', GF_CHANCE, None)
    out = (f'\n// GPL 98: region-entry random encounter of region {rid} (tools/translate/encounters.py); '
           f'{P} {"/".join(str(m) for m in mons)}\n')
    left, gen = _gen_vars(rid)
    for v in (0, 1):
        out += _block([g(left, 1), g(gen, v)], [(100, [s(left, 0), s(gen, 1 - v)])],
                      f'left with an encounter out (GPL 99): a new generation, the old copies destroy themselves')
    chances = sorted(v for v in C.VAR_VALUES.get(C.var_key(('var', 'gnum', 77), None), range(10, 101, 5))
                     if isinstance(v, int) and 0 < v < 100)
    done = s(C.var_name('gflag', GF_DONE, None), 1)
    gn77, gf394 = C.var_name('gnum', 77, None), C.var_name('gflag', GF_FRESH, None)
    reset = [s(gn77, 0), s(gf394, 0)]               # GPL 98@0x0280, 0x0285: the tail's resets the call skipped
    for p in chances + [100]:
        for f in (0, 1):
            out += _block([g(P, RESOLVE), g(gn77, p), ('' if f else '!') + g(gf394, 1)],
                          [(100, [s(P, p), s(VAR_F, f)] + reset)], f'the chance from {gn77}: {p}, {gf394} {f}')
    out += _block([g(P, RESOLVE)] + ['!' + g(gn77, p) for p in chances + [100]], [(100, [s(P, 0)] + reset)],
                  f'{gn77} 0 (a call with no set: the last call reset it) or no table chance: no roll')
    for p in chances:
        out += _block([g(P, p)], [(p, [s(P, -1), done]), (100 - p, [s(P, 0)])], f'roll RAND(99) < {p}')
    out += _block([g(P, 100)], [(100, [s(P, -1), done])], 'roll RAND(99) < 100')
    out += _block([g(P, -1)], [(25, [s(TWO, 1), s(GRP, 0), s(P, -2)]), (25, [s(P, 0)]),
                               (50, [s(TWO, 2), s(GRP, 0), s(P, -2)])],
                  'one group, none (DS: the B cell first with no second group), or two')
    for chance in (False, True):
        cond = [('' if chance else '!') + g(gf138, 1)]
        tag = ' (gflag[138])' if chance else ''
        pick = buckets(666 if chance else 999)
        out += _block([g(P, -2)] + cond, [(w, [s(M, i), s(P, -3)]) for i, w in pick],
                      f'the monster: RAND({666 if chance else 999}) by 50/125/225/325/450/575/725/875{tag}')
        for i, _ in pick:
            cs = counts(i, chance)
            out += _block([g(P, -3), g(M, i)] + cond, [(cs.count(k), [s(K, k), s(P, -4)]) for k in sorted(set(cs))],
                          f'count of monster {mons[i]}{tag}')
    for grp, base in ((0, 0), (1, 4)):
        out += _block([g(P, -4), g(GRP, grp)], [(1, [s(CELL, base + c), s(P, -5)]) for c in range(4)],
                      f'cell of group {"AB"[grp]}')

    def spot(c, k):
        _, px, py = ctx.point(rid, *cells[c])
        return f'[{max(px + SPOTS[k][0], 0)}.{max(py + SPOTS[k][1], 0)}]'

    out += '\n// one copy per pass, each on its own spot (SPOTS)'
    for i, oid in enumerate(mons):
        for c in range(len(cells)):
            for k in range(max(counts(i, True)), 0, -1):
                out += _block([g(P, -5), g(M, i), g(CELL, c), g(K, k)],
                              [(100, [f'CreateCreature("{ctx.creature(oid)}",{spot(c, k - 1)},0)',
                                      f'IncrementGlobal("{K}","GLOBAL",-1)'])])
    out += '\n// the group is out: hostile (REQUEST 18 reaches every copy), sight handler GPL 74@0x16, 296 escort'
    for i, oid in enumerate(mons):
        who = f'"{C.obj_script_name(oid)}"'
        acts = A.set_allegiance(who, oid, A.allegiance_ea(2), ctx) + [
            s(A.trig_var('L', oid), handlers[oid]), s(P, -6)]
        if oid not in ESCORTED:
            out += _block([g(P, -5), g(M, i), g(K, 0)], [(100, acts)])
            continue
        esc = f'"{C.obj_script_name(ESCORT)}"'
        esc_acts = A.set_allegiance(esc, ESCORT, A.allegiance_ea(2), ctx) + [s(A.trig_var('L', ESCORT), handlers[ESCORT])]
        n = max(counts(i, True))
        for c in range(len(cells)):
            out += _block([g(P, -5), g(M, i), g(CELL, c), g(K, 0)],
                          [(100, [f'CreateCreature("{ctx.creature(ESCORT)}",{spot(c, k)},0)' for k in (n, n + 1)]
                            + esc_acts + acts)])
    out += _block([g(P, -6), g(GRP, 0), g(TWO, 2), g(VAR_F, 1)], [(100, [s(GRP, 1), s(P, -2)])],
                  'group B: a fresh monster roll (gflag[394] at the call)')
    out += _block([g(P, -6), g(GRP, 0), g(TWO, 2)], [(100, [s(GRP, 1), s(P, -3)])],
                  "group B: group A's monster, a new count")
    out += _block([g(P, -6)], [(100, [s(P, 0), s(GRP, 0), s(TWO, 0)])], 'done')
    return out + '\n'
