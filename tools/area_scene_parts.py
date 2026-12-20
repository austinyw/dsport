"""Inventory the features painted into DS1/DS2 ground art (task area-scene-feature-inventory).

DS backgrounds are 128x98 grids of 16x16 tiles (RMAP / MAP), plus in DS1 the GPLDATA WALL frames
GMAP bits 0-4 draw over a cell (cliff faces, wall tops, doorways). Tile ids are per region file, so
tiles are matched across regions (and games) by their image (md5 of the palette indexes).

1. Fill: per region, the tile images on >= FILL_FRAC of the cells, and the ones whose neighbours are
   mostly fill (floor variants), are ground materials (sand, flagstone, brick top). Fill tiles that
   touch are one material; materials sharing an image across regions are one material.
2. Features: every other cell carries a token (its wall image if DS1 draws one, else its tile
   image). Tokens that sit next to each other form a weighted graph over all regions of both games;
   its Louvain communities are the parts (a feature's tiles are drawn next to each other far more
   often than next to another feature's). An instance is a 4-connected run of one part's cells.
3. Parts and materials are ranked by the number of areas that show them. A DS1 area is a region;
   DS2 areas are sub-map crops of a region (each area yaml's `crop`), and a DS2 whole-region area
   (D2RGxx) counts only the cells no sub-map of its region covers, so each cell is in one area.

Writes into OUT (default <work>/area_scene_parts, <work> = paths.WORK, override with DS_WORK):
parts.json (part -> areas with cells, instances, sample crop), crops/<id>.png (the largest instance,
at most 384 px a side, background with DS1 walls, no objects), sheets/<kind>_NN.png (contact sheets).
Names come from tools/area_scene_parts_names.json, keyed by a part's key (its most used image).

usage: area_scene_parts.py [-o OUT] [--resolution R]
"""
import argparse, collections, hashlib, json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, region

W, H, T = region.W, region.H, region.T
FILL_FRAC = 0.006      # a tile image on >= 0.6 % of a region's cells (75 cells) is fill
FILL_NEIGH = 0.85      # ... or one whose neighbours are >= 85 % fill (a fill variant)
MIN_CELLS = 2          # single stray cells are speckle, not features
MAT_RGB = 48           # fill tiles join one material only if their mean colours are this close (RGB distance)
MEAN = {}              # tile image -> mean RGB under its region's palette (first region that uses it)
NAMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'area_scene_parts_names.json')


def h(b):
    return hashlib.md5(bytes(b)).hexdigest()[:10]


def area_crops(game):
    """{area name: (rid, (x0, y0, x1, y1) in DS pixels)} from the Stage A area yamls."""
    d = os.path.join(paths.WORK, game, 'src', 'areas')
    out = {}
    for f in sorted(os.listdir(d)):
        if not f.endswith('.yaml'):
            continue
        name = f[:-5]
        rid = int(name[4:6] if name[2:4] == 'RG' else name[2:4], 16)
        with open(os.path.join(d, f), encoding='utf-8') as fh:
            m = re.search(r'^crop: \[(\d+), (\d+), (\d+), (\d+)\]', fh.read(), re.M)
        out[name] = (rid, tuple(int(v) for v in m.groups()))
    return out


class UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.p[max(a, b)] = min(a, b)


def _one_level(G, res):
    n = len(G)
    k = [sum(nb.values()) for nb in G]
    m2 = sum(k) or 1
    comm, tot = list(range(n)), k[:]
    moved = False
    improved = True
    while improved:
        improved = False
        for i in range(n):
            ci = comm[i]
            links = collections.defaultdict(float)
            for j, w in G[i].items():
                if j != i:
                    links[comm[j]] += w
            tot[ci] -= k[i]
            best, gain = ci, links.get(ci, 0) - res * tot[ci] * k[i] / m2
            for c, w in links.items():
                g = w - res * tot[c] * k[i] / m2
                if g > gain + 1e-9:
                    best, gain = c, g
            tot[best] += k[i]
            if best != ci:
                comm[i] = best
                improved = moved = True
    return comm, moved


def louvain(adj, res=1.0):
    """Louvain communities of a symmetric weighted graph {node: {nbr: w}} -> {node: community}."""
    nodes = sorted(adj)
    idx = {v: i for i, v in enumerate(nodes)}
    G = [{idx[m]: w for m, w in adj[v].items() if w} for v in nodes]
    member = list(range(len(nodes)))
    while True:
        comm, moved = _one_level(G, res)
        if not moved:
            break
        ids = {c: i for i, c in enumerate(sorted(set(comm)))}
        member = [ids[comm[s]] for s in member]
        NG = [collections.Counter() for _ in ids]
        for i, nb in enumerate(G):
            for j, w in nb.items():
                NG[ids[comm[i]]][ids[comm[j]]] += w
        G = [dict(c) for c in NG]
    return {v: member[i] for i, v in enumerate(nodes)}


def load_regions():
    """[(game, rid, Region, tile-image grid, wall-image grid or None)] for regions with areas."""
    out = []
    for game, root in (('ds1', paths.DS1_DATA), ('ds2', paths.DS2_DATA)):
        g = region.Game(root)
        for rid in sorted({rid for rid, _ in area_crops(game).values()}):
            r = region.Region(g, rid)
            th = {}
            for tid in set(r.map):
                px = r.tile(tid)
                if px is None:
                    th[tid] = None
                elif len(set(px)) == 1:
                    th[tid] = f'flat{px[0]:02x}'
                else:
                    th[tid] = h(px)
                if th[tid] and th[tid] not in MEAN:
                    MEAN[th[tid]] = np.array([r.pal[v] for v in px], float).mean(0)
            grid = np.array([th[t] for t in r.map], dtype=object).reshape(H, W)
            walls = None
            if not g.ds2:
                wh = {}
                walls = np.full((H, W), None, dtype=object)
                for i, v in enumerate(r.gmap):
                    w = v & region.GM_WALLMASK
                    if w:
                        if w not in wh:
                            f = r.wall_frame(w)
                            wh[w] = 'w' + h(f.px) if f is not None else None
                        walls[i // W, i % W] = wh[w]
            out.append((game, rid, r, grid, walls))
    return out


def isin(grid, keys):
    return np.vectorize(lambda k: k in keys)(grid)


def fill_mask(grid, walls):
    cnt = collections.Counter(grid.ravel())
    fill = {k for k, n in cnt.items() if k and (n >= FILL_FRAC * W * H or k.startswith('flat'))}
    for _ in range(3):      # add tiles that sit mostly among fill (ripple variants of a floor)
        isf = isin(grid, fill)
        nb, tot = collections.Counter(), collections.Counter()
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            for k, f in zip(grid.ravel(), np.roll(isf, (dy, dx), (0, 1)).ravel()):
                tot[k] += 1
                nb[k] += f
        new = {k for k in cnt if k and k not in fill and nb[k] >= FILL_NEIGH * tot[k]}
        if not new:
            break
        fill |= new
    m = isin(grid, fill)
    if walls is not None:
        m &= np.vectorize(lambda w: w is None)(walls)
    return m, fill


def components(mask):
    """Label 4-connected True cells; returns (labels, n)."""
    lab = np.zeros(mask.shape, dtype=np.int32)
    n = 0
    for y, x in zip(*np.nonzero(mask)):
        if lab[y, x]:
            continue
        n += 1
        st = [(y, x)]
        lab[y, x] = n
        while st:
            cy, cx = st.pop()
            for ny, nx in ((cy+1, cx), (cy-1, cx), (cy, cx+1), (cy, cx-1)):
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    st.append((ny, nx))
    return lab, n


def area_masks(crops):
    """{(game, rid): [(area, cell mask)]}, D2RGxx reduced to the cells no sub-map area covers."""
    out = collections.defaultdict(list)
    for g, ar in crops.items():
        for name, (rid, (x0, y0, x1, y1)) in ar.items():
            m = np.zeros((H, W), bool)
            m[y0 // T:(y1 + T - 1) // T, x0 // T:(x1 + T - 1) // T] = True
            out[(g, rid)].append((name, m))
    for key, lst in out.items():
        subs = [m for n, m in lst if n[2:4] != 'RG']
        if key[0] == 'ds2' and subs:
            cov = np.logical_or.reduce(subs)
            lst[:] = [(n, m & ~cov if n[2:4] == 'RG' else m) for n, m in lst]
            lst[:] = [(n, m) for n, m in lst if m.any()]
    return out


MD_MARK = '<!-- generated by tools/area_scene_parts.py --md: edit the script or the names file, not below -->'
PILOTS = ('D1RG09', 'D1RG28')
SMALL = 30      # parts under this many cells are listed in one line, not a table row


def write_md(path, out, all_areas):
    def area_list(e, n=8):
        names = sorted(e['areas'], key=lambda k: -e['areas'][k])
        return ', '.join(names[:n]) + (f' (+{len(names) - n})' if len(names) > n else '')

    L = [MD_MARK, '']
    for kind, title in (('F', 'Feature parts'), ('M', 'Ground materials')):
        ents = [e for e in out if e['kind'] == kind]
        big = [e for e in ents if e['cells'] >= SMALL]
        L += [f'## {title} ({len(ents)}, ranked by areas)', '',
              '| id | part | areas | cells | games | areas (most cells first) |', '|---|---|---|---|---|---|']
        L += [f"| {e['id']} | {e['name']} | {e['n_areas']} | {e['cells']} | {' '.join(e['games'])} | {area_list(e)} |"
              for e in big]
        small = [e for e in ents if e['cells'] < SMALL]
        if small:
            L += ['', f"Small details (under {SMALL} cells, door jambs, sills, trims): " +
                  ', '.join(f"{e['id']} ({area_list(e, 3)})" for e in small)]
        L.append('')
    for area in PILOTS:
        rows = sorted((e for e in out if area in e['areas']), key=lambda e: (e['kind'], -e['areas'][area]))
        L += [f'## Pilot {area}: every part', '', '| id | part | cells here | areas using it |', '|---|---|---|---|']
        L += [f"| {e['id']} | {e['name']} | {e['areas'][area]} | {e['n_areas']} |" for e in rows]
        L.append('')
    L += ['## Every area: its parts', '',
          'Part ids with the cells they cover in the area, most first (a cell is 16x16 DS pixels).', '',
          '| area | features | materials |', '|---|---|---|']
    for area in all_areas:
        cols = []
        for kind in 'FM':
            es = sorted((e for e in out if e['kind'] == kind and area in e['areas']), key=lambda e: -e['areas'][area])
            cols.append(' '.join(f"{e['id']}:{e['areas'][area]}" for e in es) or '-')
        L.append(f'| {area} | {cols[0]} | {cols[1]} |')
    text = open(path, encoding='utf-8').read() if os.path.exists(path) else MD_MARK
    head = text.split(MD_MARK)[0]
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(head + '\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', default=os.path.join(paths.WORK, 'area_scene_parts'))
    ap.add_argument('--resolution', type=float, default=1.0, help='Louvain resolution (higher: smaller parts)')
    ap.add_argument('--md', help='markdown file whose text after the MD_MARK line is replaced by the tables')
    a = ap.parse_args()
    for d in ('crops', 'sheets'):
        os.makedirs(os.path.join(a.o, d), exist_ok=True)
    amask = area_masks({g: area_crops(g) for g in ('ds1', 'ds2')})
    names = json.load(open(NAMES, encoding='utf-8')) if os.path.exists(NAMES) else {}
    regs = load_regions()

    # feature tokens and their adjacency graph
    toks, fills = [], []
    adj = collections.defaultdict(collections.Counter)
    for game, rid, r, grid, walls in regs:
        fm, fill = fill_mask(grid, walls)
        tk = grid.copy()
        if walls is not None:
            hw = np.vectorize(lambda w: w is not None)(walls)
            tk[hw] = walls[hw]
        tk[fm] = None
        toks.append(tk)
        fills.append((fm, fill))
        for dy, dx in ((0, 1), (1, 0)):
            for p, q in zip(tk[:H-dy, :W-dx].ravel(), tk[dy:, dx:].ravel()):
                if p is not None and q is not None:
                    adj[p][q] += 1
                    adj[q][p] += 1
        for p in set(tk.ravel()) - {None}:
            adj[p][p] += 0
    comm = louvain(adj, a.resolution)

    # instances: 4-connected runs of one part's cells
    groups = []         # [{'kind', 'members': [(ri, cell mask)], 'tokens'}]
    gi = {}
    lab_of = []         # per region: grid of group index + 1 (0 = none)
    for ri, tk in enumerate(toks):
        lab = np.zeros((H, W), np.int32)
        cl_tok = np.vectorize(lambda k: -1 if k is None else comm[k])(tk)
        for c in np.unique(cl_tok[cl_tok >= 0]):
            cl, n = components(cl_tok == c)
            for k in range(1, n + 1):
                m = cl == k
                if m.sum() < MIN_CELLS:
                    continue
                if ('F', c) not in gi:
                    gi[('F', c)] = len(groups)
                    groups.append({'kind': 'F', 'members': [], 'tokens': collections.Counter()})
                g_ = groups[gi[('F', c)]]
                g_['members'].append((ri, m))
                g_['tokens'].update(tk[m].tolist())
                lab[m] = gi[('F', c)] + 1
        lab_of.append(lab)

    # fill materials, per region: fill tiles that touch >= 8 times are one material, a rare fill
    # tile (a variant) joins the fill tile it touches most; flat tiles (one colour: the black void
    # round a map) stay apart. Across regions, materials sharing >= half the smaller one's images
    # are one material.
    mats = []
    for ri, (game, rid, r, grid, walls) in enumerate(regs):
        fm, fill = fills[ri]
        cnt = collections.Counter(grid[fm].tolist())
        uf = UF()
        best = collections.defaultdict(collections.Counter)
        for dy, dx in ((0, 1), (1, 0)):
            f12 = fm[:H-dy, :W-dx] & fm[dy:, dx:]
            pairs = collections.Counter(zip(grid[:H-dy, :W-dx][f12], grid[dy:, dx:][f12]))
            for (p, q), c in pairs.items():
                if p == q or p.startswith('flat') or q.startswith('flat'):
                    continue
                if np.linalg.norm(MEAN[p] - MEAN[q]) > MAT_RGB:
                    continue
                best[p][q] += c
                best[q][p] += c
                if c >= 8:
                    uf.union(p, q)
        for k, nb in best.items():
            if cnt[k] < FILL_FRAC * W * H and nb:
                uf.union(k, nb.most_common(1)[0][0])
        sets = collections.defaultdict(set)
        for k in fill:
            sets[uf.find(k)].add(k)
        for s in sets.values():
            mats.append((ri, s, isin(grid, s) & fm))
    uf = UF()
    by_tok = collections.defaultdict(list)
    for i, (ri, s, m) in enumerate(mats):
        for t in s:
            by_tok[t].append(i)
    for i, (ri, s, m) in enumerate(mats):
        shared = collections.Counter(j for t in s for j in by_tok[t] if j > i)
        for j, c in shared.items():
            if c >= 0.5 * min(len(s), len(mats[j][1])):
                uf.union(i, j)
    for i, (ri, s, m) in enumerate(mats):
        key = ('M', uf.find(i))
        if key not in gi:
            gi[key] = len(groups)
            groups.append({'kind': 'M', 'members': [], 'tokens': collections.Counter()})
        g_ = groups[gi[key]]
        g_['members'].append((ri, m))
        g_['tokens'].update(regs[ri][3][m].tolist())

    # area use
    for g_ in groups:
        g_['areas'] = collections.Counter()
        for ri, m in g_['members']:
            game, rid = regs[ri][0], regs[ri][1]
            for name, am in amask[(game, rid)]:
                n = int((m & am).sum())
                if n:
                    g_['areas'][name] += n

    rgb = {}

    def render(ri):
        if ri not in rgb:
            r = regs[ri][2]
            im = Image.frombytes('P', (W*T, H*T), bytes(r.render_indexed()))
            im.putpalette([c for px in r.pal for c in px])
            rgb[ri] = im.convert('RGB')
        return rgb[ri]

    def crop_box(m, cap=384):
        ys, xs = np.nonzero(m)
        x0, x1 = int(xs.min()) * T - T, (int(xs.max()) + 2) * T
        y0, y1 = int(ys.min()) * T - T, (int(ys.max()) + 2) * T
        if x1 - x0 > cap:
            cx = int(np.median(xs)) * T
            x0, x1 = cx - cap // 2, cx + cap // 2
        if y1 - y0 > cap:
            cy = int(np.median(ys)) * T
            y0, y1 = cy - cap // 2, cy + cap // 2
        return max(0, x0), max(0, y0), min(W*T, x1), min(H*T, y1)

    out, used = [], set()
    for kind in 'FM':
        gs = [g_ for g_ in groups if g_['kind'] == kind and g_['areas']]
        gs.sort(key=lambda g_: (-len(g_['areas']), -sum(g_['areas'].values())))
        for rank, g_ in enumerate(gs):
            pid = f'{kind}{rank:03d}'
            ri, m = max(g_['members'], key=lambda x: x[1].sum())
            box = crop_box(m)
            im = render(ri).crop(box)
            # cells outside the instance at a third of their brightness
            big = Image.fromarray((m * 255).astype(np.uint8)).resize((W*T, H*T), Image.NEAREST).crop(box)
            im = Image.composite(im, im.point(lambda v: v // 3), big)
            im.save(os.path.join(a.o, 'crops', pid + '.png'))
            key = next(t for t, _ in g_['tokens'].most_common() if t not in used)
            used.add(key)
            areas = dict(sorted(g_['areas'].items()))
            cells = sum(areas.values())
            name = names.get(key) or ('small detail' if cells < 30 else 'unnamed')
            out.append({'id': pid, 'key': key, 'name': name, 'kind': kind,
                        'n_areas': len(areas), 'cells': cells,
                        'games': sorted({'ds1' if n.startswith('D1') else 'ds2' for n in areas}),
                        'instances': len(g_['members']), 'images': len(g_['tokens']),
                        'sample': {'region': f'{regs[ri][0]} rgn {regs[ri][1]:02x}',
                                   'box_px': [int(v) for v in box], 'crop': f'crops/{pid}.png'},
                        'areas': areas})
    with open(os.path.join(a.o, 'parts.json'), 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1)
    for kind in 'FM':
        ents = [e for e in out if e['kind'] == kind]
        for s in range(0, len(ents), 9):
            sheet = Image.new('RGB', (3 * 292, 3 * 306), (0, 0, 0))
            dr = ImageDraw.Draw(sheet)
            for j, e in enumerate(ents[s:s + 9]):
                im = Image.open(os.path.join(a.o, e['sample']['crop']))
                im.thumbnail((288, 288))
                x, y = (j % 3) * 292, (j // 3) * 306
                sheet.paste(im, (x, y + 16))
                dr.text((x + 2, y + 2), f"{e['id']} a{e['n_areas']} c{e['cells']} {e['sample']['region']}", fill=(255, 255, 0))
            sheet.save(os.path.join(a.o, 'sheets', f'{kind}_{s // 9:02d}.png'))
    if a.md:
        write_md(a.md, out, sorted(n for lst in amask.values() for n, _ in lst))
    nf = sum(e['kind'] == 'F' for e in out)
    print(f'{len(regs)} regions, {len(adj)} feature images -> {nf} parts; {len(out) - nf} fill materials; {a.o}')


if __name__ == '__main__':
    main()
