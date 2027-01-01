"""DS2 sub-map table (ds2-submap-table): per region, the sub-maps its scripts switch between.

A DS2 sub-map change is a TELEPORT(32766, region, x, y, 0) next to REQUEST(34, who, bmp, 0)
(automap picture `region*25 + bmp + 20100`), REQUEST(33, who, origin, size) (camera border in
cells, x*1000+y each) and REQUEST(38, who, x, y) (view). Most borders are literals; some come
from `lbignum` locals computed from `lnum` corners that a COMPARE table (or an IF chain) sets
to constants per case (GPL 4@0x03cd). Both kinds are resolved here at build time:
 - a "run" is a stretch of SET(var, literal) instructions; inside an IFCOMPARE case it records
   the case (selector var, value), and the selector var counts as set to that value;
 - a computed border's free locals are filled from every run that sets them (with the
   constants the routine set unconditionally before it).
The region of a border comes from the TELEPORT before it (literal, or a run's local), else from
the regions whose MAS reaches the chunk (CALL_GLOBAL and trigger handlers).

table(game) -> {region: [SubMap]}; `python tools/translate/submaps.py [--md]` prints the table
and the checks (overlaps, entries outside every sub-map). See .okf/reference/ds2-sub-maps.md.
"""
import collections, functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import gpl, gplir
from gff import GFF, game_file
import paths

W, H = 128, 98   # cells per DS2 region (REQUEST 33 clamps to this)
# rect = (x, y, w, h) cells; variants = other borders of the same room; sites = 'GPL n@0xaddr'
# rects = the cells of a part no single rect holds (DS1's PARTS; rect is then their bounding box), else empty
SubMap = collections.namedtuple('SubMap', 'rect variants bmps entries sites rects', defaults=((),))
Site = collections.namedtuple('Site', 'chunk addr rect bmp region how alts')  # alts: all candidate regions

# chunk-reference argument per instruction: index of the GPL chunk number
CHUNK_ARG = {'CALL_GLOBAL': 1, 'CREATE_NOORDERS_TRIGGER': 1, 'CREATE_INLOS_TRIGGER': 1,
             'CREATE_NOTINLOS_TRIGGER': 1, 'CREATE_ATTACK_TRIGGER': 1, 'CREATE_LOOK_TRIGGER': 1,
             'CREATE_USE_TRIGGER': 1, 'CREATE_USEWITH_TRIGGER': 3, 'CREATE_PICKUP_TRIGGER': 1,
             'CREATE_TALKTO_TRIGGER': 1, 'CREATE_MOVE_TILE_TRIGGER': 3, 'CREATE_MOVE_BOX_TRIGGER': 5}
BLOCK_END = {'LOCAL_RET', 'END_FUNCTION', 'RETURN', 'JUMP', 'IFCOMPARE', 'COMPARE', 'CMPEND'}


def clear_for_travel(tests):
    """Before a whole-party LeaveAreaLUA, discard queued orders (as in rgn2area.way_script).
    Continue keeps Entered live for the move. Repeat only stable tests, never e.g. a random roll.
    Clearing also ends stealth, so leave hidden and idle party members alone."""
    guard = ''.join(f'  {t}\n' for t in tests)
    return ''.join(f'IF\n{guard}  InMyArea(Player{k})\n  !ObjectActionListEmpty(Player{k})\n'
                   f'  !ModalStateObject(Player{k},3)\nTHEN\n  RESPONSE #100\n'
                   f'    ClearActions(Player{k})\n    Continue()\nEND\n\n' for k in range(1, 7))


def _lit(e):
    return e[1] if e and e[0] == 'num' else None


def _req(ins):
    return _lit(ins.args[0]) if ins.name == 'REQUEST' and ins.args else None


def _var(e):
    return (e[1], e[2]) if e and e[0] == 'var' else None


def _party_teleport(ins):
    return ins.name == 'TELEPORT' and ins.args and ins.args[0] == ('num', 32766)


def evaluate(e, env):
    """Value of an expression with locals from env (dict (kind, idx) -> int), or None."""
    if e[0] == 'num':
        return e[1]
    if e[0] == 'var':
        return env.get((e[1], e[2]))
    if e[0] != 'bin':
        return None
    t = e[1]
    v = evaluate(t[0], env)
    for op, x in zip(t[1::2], t[2::2]):          # left to right, no precedence (GPL)
        w = evaluate(x, env)
        if v is None or w is None:
            return None
        if op == '+': v += w
        elif op == '-': v -= w
        elif op == '*': v *= w
        elif op == '/' and w: v //= w
        else:
            return None
    return v


def _free(e, out):
    if e[0] == 'var':
        out.add((e[1], e[2]))
    elif e[0] == 'bin':
        for x in e[1][0::2]:
            _free(x, out)
    return out


class ChunkScan:
    """One decoded chunk: its constant runs and computed-local definitions."""

    def __init__(self, tag, num, ins):
        self.tag, self.num, self.ins = tag, num, ins
        self.runs = []      # (first index, {var: value}, selector (var, value) or None)
        self.case = []      # per instruction: the COMPARE case (var, value) it sits in, or None
        # vars a REQUEST 34 shows as its picture (GPL 81: after the room table, bmp = gnum[60])
        self.bmp_vars = {_var(i.args[2]) for i in ins if _req(i) == 34 and len(i.args) > 2} - {None}
        sel, cmpvar, cur = None, None, None
        for k, i in enumerate(ins):
            if i.name == 'IFCOMPARE':
                sel = (cmpvar, _lit(i.args[0])) if cmpvar else None
            elif i.name in ('COMPARE', 'CMPEND', 'END_FUNCTION', 'LOCAL_RET'):
                sel = None
            self.case.append(sel)
            v = _var(i.args[0]) if i.name == 'SET' and i.args else None
            if v and _lit(i.args[1]) is not None:
                if cur is None:
                    cur = (k, {}, sel)
                    self.runs.append(cur)
                cur[1][v] = _lit(i.args[1])
                continue
            cur = None
            if i.name == 'COMPARE':          # a case lasts to the next case or the table's end
                cmpvar = _var(i.args[0])

    def formula(self, e, k):
        """Expand computed locals in e from the last non-constant SET before index k."""
        if e[0] == 'var':
            for j in range(k - 1, -1, -1):
                i = self.ins[j]
                if i.name == 'SET' and _var(i.args[0]) == (e[1], e[2]):
                    if _lit(i.args[1]) is None and i.args[1][0] in ('var', 'bin'):
                        return self.formula(i.args[1], j)
                    break
            return e
        if e[0] == 'bin':
            t = e[1]
            return ('bin', tuple(self.formula(x, k) if n % 2 == 0 else x for n, x in enumerate(t)))
        return e

    def merged(self, n):
        """Run n's constants over those the unconditional runs before it in its routine set
        (GPL 21 sets lbignum[0] once, then each COMPARE case sets lbignum[1])."""
        k0, env, sel = self.runs[n]
        start = max((j for j in range(k0) if self.ins[j].name in ('END_FUNCTION', 'LOCAL_RET')), default=-1)
        base = {}
        for k, e, s in self.runs[:n]:
            if k > start and s is None:
                base.update(e)
        if sel:                              # inside case v of COMPARE(x), x == v (GPL 100: bmp = gnum[26])
            base[sel[0]] = sel[1]
        base.update(env)
        base.update(self.callee(n))
        return base

    def callee(self, n):
        """Constants the unconditional runs of the routine run n's CALL_LOCAL enters set, in
        order (GPL 30's tree handlers: SET lnum[0..4]; CALL_LOCAL 181, which sets lnum[5..6]
        and calls the border routine), so each caller run is its own case."""
        k = self.runs[n][0]
        while k < len(self.ins) and self.ins[k].name == 'SET':
            k += 1
        if k >= len(self.ins) or self.ins[k].name != 'CALL_LOCAL' or _lit(self.ins[k].args[0]) is None:
            return {}
        start = next((j for j, i in enumerate(self.ins) if i.addr == _lit(self.ins[k].args[0])), None)
        if start is None:
            return {}
        end = next((j for j in range(start, len(self.ins))
                    if self.ins[j].name in ('END_FUNCTION', 'LOCAL_RET')), len(self.ins))
        out = {}
        for j, e, s in self.runs:
            if start <= j < end and s is None and j != self.runs[n][0]:
                out.update(e)
        return out

    def envs(self, need):
        """Every run that sets one of `need` and, with its routine's earlier constants, all of
        them (a computed border's cases)."""
        out = []
        for n, (k, env, sel) in enumerate(self.runs):
            if need & set(env):
                m = self.merged(n)
                if need <= set(m):
                    out.append((k, m, sel))
        return out


def _decode(gpldata):
    ft = gpl.field_types(gpldata)
    for tag in ('GPL ', 'MAS '):
        for n in sorted(gpldata.types.get(tag, {})):
            yield ChunkScan(tag, n, gplir.decode(gpl.chunk(gpldata, tag, n), ft))


def chunk_regions(chunks):
    """(tag, num) -> set of regions whose MAS reaches the chunk (CALL_GLOBAL, trigger handlers)."""
    edges = collections.defaultdict(set)
    for c in chunks:
        for i in c.ins:
            a = CHUNK_ARG.get(i.name)
            if a is not None and len(i.args) > a and _lit(i.args[a]) is not None:
                edges[(c.tag, c.num)].add(('GPL ', _lit(i.args[a])))
    owner = collections.defaultdict(set)
    for c in chunks:
        if c.tag != 'MAS ' or c.num == 99:
            continue
        todo, seen = [(c.tag, c.num)], set()
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x); owner[x].add(c.num)
            todo.extend(edges.get(x, ()))
    return owner


def _rect(a, b):
    """REQUEST 33's (x*1000+y, w*1000+h) -> (x, y, w, h); None when it is not a rect on the
    128x98 canvas (a run that sets the corners for something else)."""
    if a is None or b is None or a < 0 or b <= 0:
        return None
    r = (a // 1000, a % 1000, b // 1000, b % 1000)
    if r[0] >= W or r[1] >= H or r[2] <= 0 or r[3] <= 0 or r[2] > W + 2 or r[3] > H + 2:
        return None
    return r


def _window(c, k, lo=8, hi=4):
    """Instruction indices around k in the same straight-line block."""
    before = []
    for j in range(k - 1, max(-1, k - lo - 1), -1):
        if c.ins[j].name in BLOCK_END:
            break
        before.append(j)
    after = []
    for j in range(k + 1, min(len(c.ins), k + hi + 1)):
        if c.ins[j].name in BLOCK_END:
            break
        after.append(j)
    return before, after


def scan_sites(chunks, owner):
    """Every REQUEST 33 as Site rows (one per resolved case); unresolved ones with rect None."""
    out = []
    for c in chunks:
        # a shared GPL (81: reached from several MAS) belongs to the regions it teleports into
        own = {_lit(x.args[1]) for x in c.ins if _party_teleport(x)}
        # GPL 4@0x03c3 has no TELEPORT of its own; its cases set the local the chunk's
        # TELEPORT(32766, lnum[11], ..) reads
        reg_vars = [x.args[1] for x in c.ins if _party_teleport(x) and x.args[1][0] == 'var']
        fallback = owner.get((c.tag, c.num), set())
        if fallback & own:
            fallback = fallback & own
        if c.tag == 'MAS ':
            fallback = {c.num}
        for k, i in enumerate(c.ins):
            if _req(i) != 33:
                continue
            before, after = _window(c, k)
            bmp_e = next((c.ins[j].args[2] for j in before + after if _req(c.ins[j]) == 34), None)
            for j in range(k + 1, len(c.ins)) if bmp_e is None else ():
                # a computed picture later in the routine (GPL 313: the runs set lnum[2] with the
                # border; REQUEST(34, .., lnum[2]) follows a few IFs after the REQUEST 33)
                x = c.ins[j]
                if x.name in ('END_FUNCTION', 'LOCAL_RET') or _req(x) == 33:
                    break
                if _req(x) == 34 and _var(x.args[2]) and _var(x.args[2])[0] in ('lnum', 'lbignum'):
                    bmp_e = x.args[2]
                    break
            tel = next((c.ins[j] for j in before if _party_teleport(c.ins[j])), None)
            if tel is None:     # the GPL 4 shape: TELEPORT a few lines up, past the IF of a cutscene line
                tel = next((c.ins[j] for j in range(k - 1, max(-1, k - 16), -1) if _party_teleport(c.ins[j])), None)
            reg_e = tel.args[1] if tel else None
            fa, fb = c.formula(i.args[2], k), c.formula(i.args[3], k)
            need = _free(fa, set()) | _free(fb, set())

            def region(env):
                if (sure := SITE_REGIONS.get(f'{c.tag.strip()} {c.num}@0x{i.addr:04x}')) is not None:
                    return (sure,), 'table'
                r = evaluate(reg_e, env) if reg_e is not None else None
                if r is None:
                    r = next((evaluate(v, env) for v in reg_vars if evaluate(v, env) is not None), None)
                if r is not None:
                    return (r,), 'teleport'
                return tuple(sorted(fallback)), 'caller'

            # first instruction of the routine holding this border (a CALL_LOCAL target)
            entry = max((j + 1 for j in range(k) if c.ins[j].name in ('END_FUNCTION', 'LOCAL_RET')), default=0)

            def called(k0):
                """Literal pictures a run at k0 shows after calling this border's routine and
                before its own routine returns (GPL 244: SET lnum[0..3]; CALL_LOCAL border; ..;
                REQUEST(34, .., 4)); every branch's picture."""
                out, call = [], False
                for j in range(k0, len(c.ins)):
                    x = c.ins[j]
                    if x.name in ('END_FUNCTION', 'LOCAL_RET'):
                        break
                    if j > k0 and call and x.name == 'SET' and _var(x.args[0]) in need:
                        break                        # the next case's corners
                    if x.name == 'CALL_LOCAL' and _lit(x.args[0]) is not None \
                            and c.ins[entry].addr <= _lit(x.args[0]) <= i.addr:
                        call = True
                    elif call and _req(x) == 34 and _lit(x.args[2]) is not None:
                        out.append(_lit(x.args[2]))
                return out

            def bmp(env, sel=None):
                if bmp_e is not None:
                    return evaluate(bmp_e, env)
                # a room table's case whose selector the chunk's REQUEST 34 shows (GPL 81, 96,
                # 119, 327: COMPARE(gnum[60]) cases set the border, then REQUEST(34, .., gnum[60]))
                return sel[1] if sel and sel[0] in c.bmp_vars else None

            name = (c.tag.strip(), c.num)
            if not need:
                regs, how = region({})
                for r in regs or (None,):
                    out.append(Site(name, i.addr, _rect(evaluate(fa, {}), evaluate(fb, {})),
                                    bmp({}, c.case[k]), r, how, regs))
                continue
            need = {v for v in need if v[0] in ('lnum', 'gnum', 'lbignum', 'gbignum')}
            cases = c.envs(need)
            if not cases:
                out.append(Site(name, i.addr, None, None, None, f'no constant run sets {sorted(need)}', ()))
                continue
            if any(sel for _, _, sel in cases):
                # in a COMPARE table, a run that spans the whole canvas is the no-room default after
                # the last case (GPL 4, 119: 0,0+128,98, the room search found nothing), not a room
                def whole(env):
                    r = _rect(evaluate(fa, env), evaluate(fb, env))
                    return r is not None and r[2] * r[3] >= (W - 2) * (H - 2)
                cases = [x for x in cases if not whole(x[1])] or cases
            for k0, env, sel in cases:
                regs, how = region(env)
                how = f'{how}, case {sel[0][0]}[{sel[0][1]}]={sel[1]}' if sel else f'{how}, run'
                b = bmp(env, sel)
                for r in regs or (None,):
                    for bb in ([b] if b is not None else called(k0) or [None]):
                        out.append(Site(name, i.addr, _rect(evaluate(fa, env), evaluate(fb, env)),
                                        bb, r, how, regs))
    return out


def scan_entries(chunks):
    """Party TELEPORT(32766, region, x, y) targets: literal ones, and computed ones whose locals
    come from a run that also sets a selector the COMPARE run of the region local matches."""
    out = collections.defaultdict(set)   # region -> {(x, y)}
    for c in chunks:
        for i in c.ins:
            if not _party_teleport(i):
                continue
            r, x, y = (_lit(a) for a in i.args[1:4])
            if None not in (r, x, y):
                out[r].add((x, y)); continue
            xv, yv, rv = _var(i.args[2]), _var(i.args[3]), _var(i.args[1])
            if not (xv and yv):
                continue
            for _, env, _sel in c.runs:
                if xv in env and yv in env:
                    rr = env.get(rv) if rv else r
                    if rr is None and rv:        # region from the case the run selects
                        for s, sv in env.items():
                            rr = next((e[rv] for _, e, sel in c.runs if sel == (s, sv) and rv in e), None)
                            if rr is not None:
                                break
                    if rr is not None:
                        out[rr].add((env[xv], env[yv]))
    return out


def _inside(rect, p):
    x, y, w, h = rect
    return x <= p[0] < x + w and y <= p[1] < y + h


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _near(a, b, tol=2):
    return all(abs(x - y) <= tol for x, y in zip((a[0], a[1], a[0] + a[2], a[1] + a[3]),
                                                 (b[0], b[1], b[0] + b[2], b[1] + b[3])))


def _contains(a, b):
    return a[0] <= b[0] and a[1] <= b[1] and b[0] + b[2] <= a[0] + a[2] and b[1] + b[3] <= a[1] + a[3]


# Borders whose region the calls alone do not give (gpl-sites-ds2-rooms, 2026-12-24). GPL 210 and 218 serve both
# regions of the volcano temple. GPL 210@0x0433 runs the routine of @0x0636 when the party is in region 62 and those of
# @0x0867 / @0x09e8 when it is in 61, whose floor gflag[442] picks (GPL 218@0x0683 / @0x0697 sets it just before its
# TELEPORT there). Both borders of GPL 218 are the caves before the temple, x < 45 of region 62: MAS 62 calls @0x077c
# on the first visit, GPL 200@0x0e20 ("Enter the temple?" / "Leave the temple?") on each crossing.
SITE_REGIONS = {'GPL 210@0x0636': 62, 'GPL 210@0x0867': 61, 'GPL 210@0x09e8': 61, 'GPL 218@0x079b': 62, 'GPL 218@0x07c5': 62}
# the picture of the caves before the temple: no REQUEST 34 stands with their border (RESOURCE.GFF's 21650 is their
# shape, 74x139; 21651, 148x139, is the temple's)
SITE_BMPS = {'GPL 218@0x079b': 0, 'GPL 218@0x07c5': 0}


def _key(s):
    return f'{s.chunk[0]} {s.chunk[1]}@0x{s.addr:04x}'


@functools.lru_cache(maxsize=2)
def _scan(game):
    if game != 'ds2':
        return [], {}
    g = GFF(game_file(paths.DS2_DATA, 'GPLDATA.GFF'))
    chunks = list(_decode(g))
    return scan_sites(chunks, chunk_regions(chunks)), scan_entries(chunks)


def _assigned(sites, entries):
    """Sites kept per region. A site reached from several regions' MAS stays in each region
    where a single-region site sets a near rect, or where it covers an entry cell no
    single-region rect covers (GPL 38: D2RG36 has the room from GPL 241, D2RG01 has a party
    TELEPORT to 83,9 that only this room holds). With neither, it stays where it overlaps no
    single-region rect, else everywhere. Returns (kept, ambiguous)."""
    sure = collections.defaultdict(set)
    for s in sites:
        if s.rect and len(s.alts) == 1:
            sure[s.region].add(s.rect)
    pick = {}
    for s in sites:
        if not s.rect or len(s.alts) < 2 or _key(s) in pick:
            continue
        rects = {x.rect for x in sites if _key(x) == _key(s) and x.rect}
        fits = set()
        for r in s.alts:
            loose = [p for p in entries.get(r, ()) if not any(_inside(x, p) for x in sure[r])]
            if any(_near(a, x) or _contains(x, a) or _contains(a, x) for a in rects for x in sure[r]) \
                    or any(_inside(a, p) for a in rects for p in loose):
                fits.add(r)
        if not fits:
            fits = {r for r in s.alts if not any(_overlap(a, x) for a in rects for x in sure[r])}
        pick[_key(s)] = fits or set(s.alts)
    keep, ambiguous = [], {}
    for s in sites:
        if not s.rect or s.region is None:
            continue
        if len(s.alts) == 1 or s.region in pick[_key(s)]:
            keep.append(s)
        if len(s.alts) > 1 and len(pick[_key(s)]) > 1:
            ambiguous[_key(s)] = tuple(sorted(pick[_key(s)]))
    return keep, ambiguous


@functools.lru_cache(maxsize=2)
def table(game='ds2'):
    """{region: [SubMap(rect, variants, bmps, entries, sites)]} sorted by rect; DS1's are its PARTS.
    One SubMap per room: rects within 2 cells of each other, or one inside another from the same
    site (GPL 38 grows the room as its doors open), are variants of the largest; the parts of JOIN are
    variants of their room, which spans them all. A part keeps its own row (the area names count the
    rows) and stands in DROP. rects: what a room with EDGE cells holds; its rect stays the border DS2 sets."""
    if game != 'ds2':
        return {r: [SubMap(_bounds(p.rects + p.walls + p.ground), (), (), (), (), p.rects) for p in parts] for r, parts in PARTS.items()}
    out = {r: list(subs) for r, subs in _rects(game).items()}
    for r, joins in JOIN.items():
        for i, parts in joins.items():
            all_ = [out[r][k] for k in (i, *parts)]
            seen = {x for s in all_ for x in (s.rect, *s.variants)}
            rect = _bounds([s.rect for s in all_])
            out[r][i] = SubMap(rect, tuple(sorted(seen - {rect})), tuple(sorted({b for s in all_ for b in s.bmps})),
                               tuple(sorted({e for s in all_ for e in s.entries})), tuple(sorted({k for s in all_ for k in s.sites})))
    for r, edges in EDGE.items():
        for i, cells in edges.items() if r in out else ():
            out[r][i] = out[r][i]._replace(rects=(out[r][i].rect, *cells))
    return out


def pictures(region, i):
    """[(rect, bmps)]: which automap pictures room i shows on which cells: its own on its rect; a room of JOIN without
    one shows its part's there, or each part's on the part (the game master's room)."""
    rows = _rects('ds2')[region]
    parts = [rows[k] for k in JOIN.get(region, {}).get(i, ()) if rows[k].bmps]
    if rows[i].bmps or not parts:
        return [(rows[i].rect, rows[i].bmps)]
    return [(table('ds2')[region][i].rect if len(parts) == 1 else s.rect, s.bmps) for s in parts]


@functools.lru_cache(maxsize=2)
def _rects(game):
    """table() before JOIN."""
    sites, entries = _scan(game)
    keep, _ = _assigned(sites, entries)
    per = collections.defaultdict(list)
    for s in keep:
        per[s.region].append(s)
    out = {}
    for r, ss in per.items():
        rects = sorted({s.rect for s in ss})
        from_site = collections.defaultdict(set)
        for s in ss:
            from_site[s.rect].add(_key(s))
        parent = {x: x for x in rects}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for n, a in enumerate(rects):
            for b in rects[n + 1:]:
                if _near(a, b) or ((_contains(a, b) or _contains(b, a)) and from_site[a] & from_site[b]):
                    parent[find(a)] = find(b)
        groups = collections.defaultdict(list)
        for x in rects:
            groups[find(x)].append(x)
        subs = []
        for g in groups.values():
            main = max(g, key=lambda x: (x[2] * x[3], x))
            mine = [s for s in ss if s.rect in g]
            pts = tuple(sorted(p for p in entries.get(r, ()) if any(_inside(x, p) for x in g)))
            subs.append(SubMap(main, tuple(sorted(x for x in g if x != main)),
                               tuple(sorted({SITE_BMPS.get(_key(s), s.bmp) for s in mine} - {None})), pts,
                               tuple(sorted({_key(s) for s in mine}))))
        out[r] = sorted(subs)
    return out


# ---------------------------------------------------------------- travel between sub-areas (ds2-submap-teleports)
# rects the area split leaves out of a region: GPL 38@0x0b03's room is reached from the MAS of D2RG01 and D2RG36,
# but only D2RG36 has the cell doors at 97,14..19 its door IF chain moves the border around (C36610E, C366113,
# C366213; ds2-submap-area-split, 2026-12-10)
DROP = {0x01: {(63, 0, 63, 27)}, 0x36: {(63, 46, 58, 16), (85, 27, 36, 15)}, 0x39: {(0, 0, 20, 13)},
        0x3A: {(41, 53, 20, 13), (61, 53, 23, 13)}, 0x3C: {(27, 0, 24, 16)}, 0x41: {(1, 22, 85, 76)},
        0x45: {(108, 78, 20, 20)}}
# Borders of one room (gpl-sites-ds2-rooms): the border grows as something in the room opens, or two scripts border the
# same room. {region: {index in table(): indexes of the other parts, all in DROP}}
JOIN = {
    0x36: {2: (3,), 7: (8,)},     # one corridor each, from GPL 237 and 244 and from GPL 241 and 244 (gflag[530], [546])
    0x39: {1: (0,)},              # row 0 is no room: the 0,0 runs of GPL 268@0x0b59, its one-screen window
    0x3A: {6: (5, 9)},            # the game master's room: GPL 96 shows the half the party is in, GPL 95 both
    0x3C: {5: (3,)},              # the gallery: GPL 101 shows its far half for 5 rounds, then the near one again
    0x41: {1: (2,)},              # the main island, from GPL 119 and from GPL 4
    0x45: {1: (2,)},              # the ruins: GPL 327 shows the corner behind the rubble first
}
# Cells two rooms' borders share that belong to the larger one, {region: ((rect, index), ...)}: elsewhere the smallest
# room owns them. A move box is owned with its cells, so one that leads out of a room must stay that room's. Read off the regions' pictures; what stands there is the larger room's.
CLAIMS = {
    # the north wall of the burnt ground floor, with its door; the box in front of the door (Move3) is the vault's way out
    0x33: (((64, 17, 7, 3), 2), ((74, 17, 55, 3), 2), ((71, 18, 3, 2), 2)),
    0x36: (((84, 25, 42, 1), 1),),                              # the last row of ground of room 1
    0x3B: (((30, 30, 4, 1), 4),),                               # the foot of room 4's way south, with its box (Move9)
    0x3C: (((27, 46, 4, 51), 4),),                              # the west bulges of the winding path
    0x41: (((65, 29, 7, 11), 1), ((65, 40, 12, 7), 1)),         # two capes of the main island, one with a cave mouth
}
# Cells just outside a room's border where a door or an exit of that room stands, no other room as near: the room's
# area holds them too ({region: {index: rects}}; ds2-room-edge-objects). submap_rooms.edge_objects finds them.
EDGE = {
    0x34: {1: ((104, 49, 1, 2),)},                              # the last two cells of its row of cell doors
    0x42: {1: ((117, 0, 8, 1),)},                               # the tunnel at the top of the cave ("Enter the tunnel?")
}
# region areas whose picture no sub-map gives; D2RG32's (21350) comes from its one whole-region border
REGION_BMPS = {}
# A REQUEST 34 that names no picture of the game (MAS 62@0x036c: 21652; GPL 100@0x080b with gnum[26] = 6: 21606) or the
# other room's (MAS 62@0x034c shows the temple's while the party stands before it): the room's own picture stands in.
# {(region, bmp): rooms}
PICTURE_SLIPS = {(0x3C, 6): (4,), (0x3E, 1): (0,), (0x3E, 2): (1,)}
# Borders that are no room: one screen (20 x 13 cells) round the party. Nothing holds the view there yet.
WINDOWS = {'GPL 189@0x0369': "a one-screen view round the party's landing after the eruption",
           'GPL 268@0x0b59': "a one-screen view computed from the party's cell"}
ALIGN = 4      # sub-area origins step by 4 cells = 192 area px: whole 64-px tiles, 16x12 search cells, 1x minimap
CELL_PX = 48   # area pixels per DS cell
# {region: indexes in table()} of the rooms that are areas of their own for the party (ds2-submap-cross-area-refs):
# every room tools/submap_rooms.py finds fit. A region's main room (main_room) is the region area. Ground that goes on past
# a border does not count: it is black space or water between the pictures, and DS2's border keeps the view, and so every
# click to walk, inside the room (ds2-rooms-joined-ground).
OPEN_ROOMS = frozenset((r, i) for r, rooms in {
    0x01: (0, 1, 2, 3, 4, 5, 7, 9, 10),
    0x33: (0, 1),
    0x34: (1,),
    0x36: (1, 2, 4, 5, 6, 7),
    0x38: (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24),
    0x39: (1, 3, 4, 5, 6, 7, 8, 9, 10, 11),
    0x3A: (0, 1, 2, 3, 4, 6, 7, 8, 10, 12),
    0x3B: (0, 1, 2, 3, 4, 5, 6),
    0x3C: (0, 1, 2, 5),
    0x3D: (0,),
    0x3E: (0,),
    0x41: (0, 3, 4, 5, 6, 7, 8, 9),
    0x42: (1, 2, 3, 4),
    0x43: (0, 2, 3, 4, 5, 6, 7, 8),
    0x44: (1,),
    0x45: (1,),
}.items() for i in rooms)


# DS1's separate places that share a region's map with others and become areas of their own (ds1-split-areas-tool;
# survey, rects and crossings: .okf/reference/ds1-area-parts.md). No DS1 script tells them apart (REQUEST 33 is
# DS2's), so the table is written by hand: {region: (Part, ...)}, rects in cells x, y, w, h. The area of part n of
# region rr is D1<rr><nn> (D12B00). Unlike DS2's rooms the part leaves the region area altogether, ground included.
# A house drawn without a roof on a street map (ds1-split-03-houses) also names its `rooms` (rects: the floor inside
# the ring of wall tops) and its doorways (`ways`): the street keeps the walls and the doorway, its rooms are dimmed and
# shut, and rgn2area.add_ways puts an exit into each doorway on both sides.
# Way: box = the doorway's cells x, y, w, h; outside, inside = the cells where the party arrives on either side.
Way = collections.namedtuple('Way', 'box outside inside')
# A part one walks into (ds1-split-1d-terrace) also has
#   walls:  rects whose picture both areas show (the walls between them); only the owner's ground is walked on
#   ground: rects both areas show and walk on: the openings, which hold the exits
#   links:  the openings (submap_rooms.write_links): the region area's exit box and the cell of the part it leads to,
#           the part's exit box and the cell of the region it leads to. An arrival cell lies outside the exit box there,
#           and no exit box touches a move trigger's box: GemRB clears the one trap an actor is in a tick late, so the
#           Entered of a touching exit can come a script pass late and walk_in_guard drops it (seen in 1 of 6 walks)
#   levels: a jump a script makes inside the region always leads to the other level (ds1-split-1e-levels' cliffs), so a
#           talk used on both sides knows from its jump where the party stands
Part = collections.namedtuple('Part', 'name rects outdoor rooms ways walls ground links levels', defaults=((),) * 5 + (False,))
Link = collections.namedtuple('Link', 'out to_part back to_region')
PARTS = {
    0x03: (                                               # Gedron
        Part('north-west house', ((22, 21, 13, 16), (33, 26, 6, 11)), False, ((24, 22, 9, 12), (33, 27, 4, 7)),
             (Way((28, 34, 3, 3), (29, 39), (29, 31)),)),
        Part("the mayor's house", ((43, 35, 41, 18), (56, 50, 24, 13)), False, ((45, 36, 38, 14), (58, 50, 20, 10)),
             (Way((66, 60, 4, 3), (67, 65), (67, 57)),)),
        Part("Linara's house", ((89, 28, 15, 19), (96, 38, 12, 9)), False, ((91, 29, 12, 15), (103, 39, 4, 5)),
             (Way((97, 44, 3, 3), (98, 49), (97, 42)),)),
        Part('west house', ((30, 57, 20, 15),), False, ((32, 58, 16, 11),), (Way((47, 63, 3, 2), (52, 64), (44, 64)),)),
        Part('east house', ((86, 58, 13, 15), (82, 64, 7, 9)), False, ((88, 59, 9, 11), (84, 65, 4, 5)),
             (Way((90, 70, 3, 3), (91, 75), (91, 67)),)),
        Part('south-west house', ((30, 74, 17, 12), (34, 83, 13, 9)), False, ((32, 75, 13, 8), (36, 83, 9, 6)),
             (Way((44, 85, 3, 2), (49, 86), (42, 86)),)),
        Part('house by the gate', ((86, 80, 20, 13),), False, ((88, 81, 16, 9),), (Way((86, 86, 3, 2), (83, 87), (91, 87)),)),
    ),
    0x0B: (                                               # Teaquetzl
        Part('house with the porch', ((6, 10, 33, 21), (20, 31, 5, 1)), False, ((8, 11, 29, 17),),
             (Way((21, 28, 3, 4), (22, 34), (22, 25)), Way((36, 18, 3, 3), (41, 19), (33, 21)))),
        Part('council hall', ((44, 10, 37, 23), (57, 33, 11, 1)), False, ((46, 11, 33, 19),),
             (Way((61, 30, 3, 4), (62, 36), (62, 27)), Way((52, 11, 3, 2), (53, 8), (53, 15)),
              Way((61, 11, 3, 2), (62, 8), (62, 15)), Way((71, 11, 3, 2), (72, 8), (72, 15)))),
        Part('north-east house', ((86, 12, 33, 21),), False, ((88, 13, 29, 17),),
             (Way((100, 30, 3, 3), (101, 35), (101, 27)), Way((94, 13, 3, 2), (95, 10), (94, 17)))),
        Part('east house', ((98, 40, 19, 11),), False, ((100, 41, 15, 7),), (Way((102, 48, 3, 3), (103, 53), (103, 46)),)),
        Part("Father Garyn's house", ((6, 50, 23, 23),), False, ((8, 51, 19, 19),), (Way((26, 59, 3, 4), (31, 60), (23, 60)),)),
        Part('house with the corner door', ((80, 53, 14, 20), (93, 56, 6, 17)), False,
             ((82, 54, 10, 16), (92, 59, 5, 11), (95, 57, 2, 2)), (Way((92, 57, 3, 2), (94, 54), (92, 62)),)),
        Part('house of the banners', ((102, 56, 19, 17),), False, ((104, 57, 15, 13),), (Way((102, 63, 3, 2), (99, 64), (107, 63)),)),
        Part("the armourer's", ((6, 76, 19, 11),), False, ((8, 77, 15, 7),), (Way((10, 84, 3, 3), (11, 89), (14, 83)),)),
        Part("the Visionary's house", ((78, 76, 19, 13),), False, ((80, 77, 15, 9),), (Way((82, 77, 3, 2), (83, 74), (83, 81)),)),
        Part('south-east house', ((100, 76, 19, 11),), False, ((102, 77, 15, 7),), (Way((104, 84, 3, 3), (105, 89), (105, 81)),)),
    ),
    # The castle keeps DS1's move triggers in the three openings (GPL 17@0x0916 cells 79..82,38; 11@0x0001 67,62..65;
    # 17@0x0964 69,76..79): DS fires them on every crossing, so the party coming in arrives on them. The fourth link is
    # the secret passage from the terrace's south end up into the hidden rooms, open once the wall 1354/1355 is gone.
    0x1D: (Part('terrace', ((69, 39, 59, 37), (70, 76, 58, 4), (103, 1, 25, 38), (111, 80, 17, 19), (101, 88, 10, 11)), True,
                walls=((65, 35, 38, 4), (100, 1, 3, 34), (66, 39, 3, 41), (65, 79, 45, 1), (108, 80, 3, 8), (100, 87, 11, 4),
                       (98, 87, 3, 12)),
                ground=((79, 37, 4, 4), (67, 62, 3, 5), (67, 77, 4, 3), (69, 76, 3, 4), (102, 88, 3, 1)),
                links=(Link((79, 40, 4, 1), (81, 42), (79, 37, 4, 2), (81, 38)),
                       Link((69, 62, 1, 5), (71, 64), (67, 62, 2, 5), (67, 64)),
                       Link((71, 76, 1, 4), (73, 78), (67, 77, 2, 3), (69, 78)),
                       Link((102, 88, 3, 1), (103, 91), (102, 88, 3, 2), (103, 86)))),),
    # The caves under the mountain ("We cannot follow you to the lower level."): two cliffs lead down, climbed by GPL 193's
    # boxes (17,66 <-> 17,69 and 59,72 <-> 59,75). Each area shows the face of the cliff (rows 67..68 and 73..74).
    0x1E: (Part('lower level', ((0, 68, 24, 30), (24, 50, 20, 48), (44, 74, 34, 24), (78, 52, 50, 46)), False,
                walls=((0, 67, 24, 2), (44, 73, 34, 2), (84, 49, 12, 3)), levels=True),),
    # Over the sewer wall, which one climbs (GPL 120@0x0b00: a TELEPORT, so no links); both areas show its rows 13 and 14.
    0x28: (Part("the Red Slaad's room", ((0, 0, 42, 14),), False, walls=((0, 13, 42, 2),)),),
    0x2B: (Part('tombs', ((100, 3, 28, 45), (108, 48, 20, 50)), False),),
    # Tynan's room below Teaquetzl; his heart (item 30030) works the circles at 120,12 and 67,49 (GPL 163@0x06d2)
    0x2D: (Part('circle room', ((108, 2, 18, 15),), False),),
}


# Creatures a region's scripts make all round a town and send at the party ({region: object ids}): the Drajian soldiers
# at Teaquetzl (GPL 177), at round cells like 20,20 and 100,80, two of which lie in the walls of houses. They start in
# front of the house's doorway; in the house they would wait in a room nobody fights in (submap_rooms.made_at).
BESIEGERS = {0x0B: {214}}


def _bounds(rects):
    x, y = min(q[0] for q in rects), min(q[1] for q in rects)
    return x, y, max(q[0] + q[2] for q in rects) - x, max(q[1] + q[3] for q in rects) - y


def outdoor_parts():
    """Area names of the DS1 parts under the open sky."""
    return {f'D1{r:02X}{i:02d}' for r, parts in PARTS.items() for i, p in enumerate(parts) if p.outdoor}


def floor(region, i, game):
    """The rects of part i that only its own area shows: a house's rooms (its walls and doorway stay on the street too),
    else all it holds."""
    return game == 'ds1' and PARTS[region][i].rooms or own(table(game)[region][i])


def own(sub):
    """The rects of cells a sub-map holds."""
    return sub.rects or (sub.rect,)


def box(sub):
    """The rect of cells round all a sub-map's area shows: its border or part, and its EDGE cells."""
    return _bounds((sub.rect, *sub.rects))


def open_rooms(game='ds2'):
    """{(region, index in table(game))} of the areas of their own for the party: OPEN_ROOMS, or every DS1 part."""
    return OPEN_ROOMS if game == 'ds2' else frozenset((r, i) for r, parts in PARTS.items() for i in range(len(parts)))


def rooms(region):
    """Indexes in table() of region's rooms (no part of another one)."""
    return [i for i, s in enumerate(table('ds2').get(region, ())) if s.rect not in DROP.get(region, ())]


def main_room(region):
    """The room the region area stands for: the largest; of two halves the lower (D2RG3D); or None."""
    size = lambda i: (table('ds2')[region][i].rect[2] * table('ds2')[region][i].rect[3], i)
    return max(rooms(region), key=size, default=None)


def main_alone(region):
    """Does the region area show and hold its main room alone, so that the area's edge is the room's border?
    submap_rooms.room_cut takes the open rooms, and the ground in no room, out of a region that has open rooms
    (ds2-main-rooms-own-crop); a room that is not open stays there, for the party walks it there."""
    here = [i for i in rooms(region) if (region, i) not in OPEN_ROOMS and table('ds2')[region][i].rect not in DROP.get(region, ())]
    return here == [main_room(region)] and any(r == region for r, _ in OPEN_ROOMS)


def claimed(region, x, y):
    """The room CLAIMS gives cell (x, y) to, or None."""
    return next((i for rect, i in CLAIMS.get(region, ()) if _inside(rect, (x, y))), None)


def room_at(region, x, y, game='ds2'):
    """Index in table() of the sub-map that owns cell (x, y): the smallest one holding it, as the split; or None."""
    best = None
    if game == 'ds2' and claimed(region, x, y) is not None:
        return claimed(region, x, y)
    for i, s in enumerate(table(game).get(region, ())):
        if (game != 'ds2' or s.rect not in DROP.get(region, ())) and any(_inside(q, (x, y)) for q in own(s)):
            size = sum(q[2] * q[3] for q in own(s))
            if best is None or size < best[0]:
                best = (size, i)
    return best and best[1]


def origin(rect, crop):
    """Area px of a sub-area's top left corner in its region area (rgn2area.split_submaps' cut)."""
    return tuple((max(rect[k], crop[k] // 16) - crop[k] // 16) // ALIGN * ALIGN * CELL_PX for k in (0, 1))


def closed_reason(region, code, a, b, site=None):
    """REQUEST 33 (border a, b) or 34 (picture a) in a script of `region` -> None when the area the party is in
    already shows it (the sub-area is the border, its minimap the picture), else why it does not.

    site: (chunk tag, number, address). The rooms are those of `region` that a, b name; where a or b is computed, or
    the statement belongs to the region the party goes on to (GPL 210, 218, 4), they are the rooms the table has for
    the site itself: every constant its corners are set to anywhere, so one of them is the border."""
    key = f'{site[0].strip()} {site[1]}@0x{site[2]:04x}' if site else None
    if key in WINDOWS:
        return WINDOWS[key]
    chunk = key and key.split('@')[0] + '@'
    known = isinstance(a, int) and (code == 34 or isinstance(b, int))
    if code == 34 and a in REGION_BMPS.get(region, ()):
        return None                                    # the region area's own map
    rect = _rect(a, b) if known and code == 33 else None
    if rect == (0, 0, W, H):
        return None                                    # the whole region: the region area (GPL 119 with no room)

    def fits(r, i, s, own):
        if code == 34:
            return a in s.bmps or i in PICTURE_SLIPS.get((r, a), ()) if known else own
        if not known or own and rect is None:
            return own
        return rect == s.rect or rect in s.variants or own and rect is not None and _contains(s.rect, rect)
    mine = lambda s: bool(key) and (key in s.sites if code == 33 else any(k.startswith(chunk) for k in s.sites))
    every = [(r, i, table('ds2')[r][i]) for r in table('ds2') for i in rooms(r)]
    found = [(r, i) for r, i, s in every if r == region and fits(r, i, s, mine(s) and known)] if known else []
    found = found or [(r, i) for r, i, s in every if mine(s) and fits(r, i, s, True)]
    if not found:
        return 'no sub-area of this region has it' if known else 'the room is not known at build time'
    shut = [(r, i) for r, i in found if (r, i) not in OPEN_ROOMS and table('ds2')[r][i].rect != (0, 0, W, H)]
    names = lambda ks: ', '.join(f'D2{r:02X}{i:02d}' for r, i in ks)
    main = [k for k in shut if k[1] == main_room(k[0])]
    if len(main) < len(shut):
        return (f'the party walks room {names(k for k in shut if k not in main)} in the region area: not in '
                'submaps.OPEN_ROOMS (tools/submap_rooms.py says why; ds2-submap-cross-area-refs)')
    whole = [k for k in main if not main_alone(k[0])]
    if whole and code == 33:                           # its picture is there: build_ds2.split_submaps
        return f'room {names(whole)} is the region area, which also shows ground outside it (submaps.main_alone)'
    return None


def checks(game='ds2'):
    """Per region: overlapping sub-map pairs (kind 'contains', 'edge' (1 cell) or 'overlap'),
    entries outside every sub-map, entries in several; plus unresolved and ambiguous sites."""
    sites, entries = _scan(game)
    out = {}
    for r, subs in table(game).items():
        over = []
        for n, a in enumerate(subs):
            for b in subs[n + 1:]:
                if not _overlap(a.rect, b.rect):
                    continue
                if _contains(a.rect, b.rect) or _contains(b.rect, a.rect):
                    kind = 'contains'
                else:
                    dx = min(a.rect[0] + a.rect[2], b.rect[0] + b.rect[2]) - max(a.rect[0], b.rect[0])
                    dy = min(a.rect[1] + a.rect[3], b.rect[1] + b.rect[3]) - max(a.rect[1], b.rect[1])
                    kind = 'edge' if min(dx, dy) <= 1 else 'overlap'
                over.append((kind, a.rect, b.rect))
        pts = sorted(entries.get(r, ()))
        outside = [p for p in pts if not any(p in s.entries for s in subs)]
        multi = [p for p in pts if sum(p in s.entries for s in subs) > 1]
        out[r] = dict(overlaps=over, outside=outside, multi=multi, entries=len(pts))
    unresolved = [s for s in sites if s.rect is None or s.region is None]
    return out, unresolved, _assigned(sites, entries)[1]


def _r(x):
    return '%d,%d+%d,%d' % x


def report(md=False):
    t, (chk, unresolved, ambiguous) = table('ds2'), checks('ds2')
    lines = []
    for r in sorted(t):
        c = chk[r]
        head = f'D2RG{r:02X} (region {r}): {len(t[r])} sub-maps, {c["entries"]} entry cells'
        lines += [f'### {head}', '', '| rect x,y+w,h | variants | BMP | entry cells | sites |', '|---|---|---|---|---|'] \
            if md else [head]
        for s in t[r]:
            var = ' '.join(map(_r, s.variants)) or '-'
            bm = ' '.join(map(str, s.bmps)) or '-'
            en = ' '.join('%d,%d' % p for p in s.entries) or '-'
            st = ', '.join(s.sites[:3]) + (f' +{len(s.sites) - 3}' if len(s.sites) > 3 else '')
            lines.append(f'| {_r(s.rect)} | {var} | {bm} | {en} | {st} |' if md else
                         f'  {_r(s.rect):15} bmp {bm:5} entries {en}  [{st}]' + (f' variants {var}' if s.variants else ''))
        notes = []
        for kind in ('contains', 'edge', 'overlap'):
            ps = [f'{_r(a)} / {_r(b)}' for k, a, b in c['overlaps'] if k == kind]
            if ps:
                notes.append(f'{kind}: ' + '; '.join(ps))
        if c['multi']:
            notes.append('entries in several sub-maps: ' + ' '.join('%d,%d' % p for p in c['multi']))
        if c['outside']:
            notes.append('entries outside every sub-map: ' + ' '.join('%d,%d' % p for p in c['outside']))
        if md:
            lines += ['', *(f'- {n}' for n in notes)] + ([''] if notes else [])
        else:
            lines += [f'  ! {n}' for n in notes]
    lines.append(f'{len(t)} regions, {sum(map(len, t.values()))} sub-maps; '
                 f'{len(unresolved)} ignored rows, {len(ambiguous)} ambiguous sites')
    for s in unresolved:
        why = s.how if s.how.startswith('no ') else f'a run ({s.how}) that gives no rect on the canvas'
        lines.append(f'  ignored {_key(s)}: {why}')
    for k, rs in sorted(ambiguous.items()):
        lines.append(f'  ambiguous {k}: kept in regions {rs}')
    return '\n'.join(lines)


# the 18 DS2 regions whose scripts set a border (= the built region BAFs with MAP_BORDER TODOs, 2026-12-10)
REGIONS = {1, 50, 51, 52, 54, 56, 57, 58, 59, 60, 61, 62, 63, 65, 66, 67, 68, 69}


def selftest():
    print(report())
    t = table('ds2')
    sites, _ = _scan('ds2')
    _, unresolved, ambiguous = checks('ds2')
    listed = {k for subs in t.values() for s in subs for k in s.sites}
    lost = {_key(s) for s in sites} - listed
    ok = [(set(t) == REGIONS, f'regions {sorted(set(t) ^ REGIONS)} differ from the 18 expected'),
          (not lost, f'sites with no rect in any region: {sorted(lost)}'),
          (all(s.how.startswith('caller, run') or s.how.startswith('teleport, run') for s in unresolved),
           'a COMPARE case or literal border did not resolve'),
          ([s.bmps for s in t[66]] == [(1,), (2,), (3,), (4,), (5,)], 'D2RG42: GPL 4 table, BMPs 1-5'),
          (len(t[56]) >= 24, 'D2RG38: the 24 rooms of GPL 81'),
          ({(24, 0, 22, 15), (44, 0, 27, 15), (69, 0, 28, 15), (96, 0, 32, 15)} <= {tuple(s.rect) for s in t[1]},
           'D2RG01: the four tree tops of GPL 30 (CALL_LOCAL 181 sets y)'),
          (set(ambiguous) <= {'GPL 38@0x0b03'}, f'new ambiguous sites {sorted(ambiguous)}'),
          (all(_rects('ds2')[r][k].rect in DROP[r] for r, js in JOIN.items() for ks in js.values() for k in ks),
           'a part of JOIN is not in DROP'),
          (all(x in {s.rect for s in _rects('ds2')[r]} for r, rects in DROP.items() for x in rects),
           'DROP names a rect no script sets'),
          ([s.rect for s in t[0x3E]] == [(0, 0, 45, 98), (47, 0, 81, 98)] and
           [s.rect for s in t[0x3D]] == [(0, 0, 128, 49), (0, 49, 128, 49)], 'the volcano temple: GPL 210 and 218'),
          (main_room(0x3D) == 1 and main_room(0x3E) == 1 and main_room(0x41) == 1, 'main rooms'),
          (not any(k in OPEN_ROOMS and k[1] == main_room(k[0]) for k in OPEN_ROOMS), 'a main room is open'),
          (room_at(0x41, 66, 34) == 1 and room_at(0x41, 76, 25) == 4 and room_at(0x33, 72, 18) == 2 and room_at(0x33, 72, 17) == 1 and
           room_at(0x3B, 32, 30) == 4, 'CLAIMS'),
          (all((r, i) in OPEN_ROOMS and room_at(r, x + a, y + b) == i and not any(_inside(s.rect, (x + a, y + b)) for s in t[r])
               for r, edges in EDGE.items() for i, cells in edges.items() for x, y, w, h in cells for a in range(w) for b in range(h)),
           'EDGE: cells of no other room, beside an open one'),
          (closed_reason(0x3D, 33, 0, 45098, ('GPL ', 218, 0x07C5)) is None, 'GPL 218 leads into region 62: D23E00, an area of its own'),
          (closed_reason(0x36, 33, None, None, ('GPL ', 38, 0x0B03)) is None, 'GPL 38: every case is D23601, an area of its own'),
          (closed_reason(0x36, 33, 65027, 20015) is None, 'D23606 is an area of its own'),
          (closed_reason(0x39, 33, None, 20013, ('GPL ', 268, 0x0B59)) == WINDOWS['GPL 268@0x0b59'], 'a window is no room'),
          (closed_reason(0x36, 33, None, None) == 'the room is not known at build time', 'no site, no room')]
    bad = [m for good, m in ok if not good]
    for m in bad:
        print('FAIL', m)
    print('selftest', 'failed' if bad else 'passed')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['dump']:
        g = GFF(game_file(paths.DS2_DATA, 'GPLDATA.GFF'))
        tag, n, a, b = sys.argv[2].ljust(4), int(sys.argv[3]), int(sys.argv[4], 16), int(sys.argv[5], 16)
        for i in gplir.decode(gpl.chunk(g, tag, n), gpl.field_types(g)):
            if a <= i.addr <= b:
                print(i)
        sys.exit()
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    print(report('--md' in sys.argv))
