"""Build and render one DS1 area in 3D from its layout (task area3d-pilot).

    blender.exe --background --factory-startup --python tools/blender/area_scene.py -- \
        art/area3d/kit.blend art/area3d/D1RG02 out.png [--percent 25] [--border x0 y0 x1 y1] [--blend out.blend]

Reads <layout>/layout.npz and props.json (tools/area3d_layout.py), appends the terrain materials and props
from the kit (tools/blender/area_kit.py), and renders the area at the figures' camera (art/style.json
camera.figures, tools/blender/render_sprites.py): orthographic from the south, ELEV degrees down, PPM px
per metre vertically in the image plane and PPM / STRETCH horizontally, so a figure rendered by
render_sprites stands in it at its own size. The light is style.json's sun.

Area pixels (3x DS) map to the ground as x / (PPM / STRETCH) metres east and y / (PPM * sin ELEV) metres
south, so the ground plane lands on the area's own pixel grid (search map, walls and exits unchanged);
a raised footprint of CLIFF 1x px band is lifted CLIFF * 3 / (PPM * cos ELEV) metres, which puts its top
where DS drew the mesa top. --border renders a part (area px) at full size, --percent a scaled preview.
The cliffs are their own mesh (build_cliffs, task area3d-cliff-geometry): the footprint's rim line (marching
squares) extruded in PROFILE's rows (talus foot, jutting strata bands, two ledges that come and go, a cap
folded over the top), pushed in and out by noise, with fallen kit boulders along the foot; the heightfield's
own steep ramp stays hidden behind it. Ground materials get coarser, softer waves and broad colour patches.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
KIT, LAYOUT, OUT = (os.path.abspath(a) for a in argv[:3])


def opt(name, default, n=1):
    if name not in argv:
        return default
    i = argv.index(name)
    vals = [type(default if n == 1 else default[0])(v) for v in argv[i + 1:i + 1 + n]]
    return vals[0] if n == 1 else vals


ELEV, PPM, STRETCH, SCALE = 50.0, 60.0, 1.1, 3          # figures' camera (style.json), area px per 1x px
SUN_EULER = (40, -25, -35)                               # style.json light.blender_sun_euler_deg
PERCENT = opt('--percent', 100)
BORDER = opt('--border', [0, 0, 0, 0], 4) if '--border' in argv else None
BLEND = opt('--blend', '')
PX_X = PPM / STRETCH                                     # area px per metre east
PX_Y = PPM * math.sin(math.radians(ELEV))                # area px per metre north on the ground
PX_Z = PPM * math.cos(math.radians(ELEV))                # area px per metre up
CONTRAST = 0.5, 0.3                                      # share of the kit's colour spread kept: cliff, ground
RIPPLE = 0.6                                             # ground wave patterns at this share of the kit's
BUMP = 0.35                                              # ... and this share of its bump: softer ripples
PATCH = 0.04, 0.25                                       # large colour patches: noise scale (/m), value spread
FACE, WALL = 'cliff_face', False                         # props.json 'face' / 'profile': set in main
PROP_SCALE = {'cactus': 1.6, 'boulder': 1.4}             # DS draws its scenery large next to the figures


def tune_material(m, ground):
    """The kit's materials at the game's scale: less colour spread (it reads as stripes at 3x); on the
    ground also coarser, softer wave patterns and broad light/dark patches so wide flats are not uniform."""
    nt = m.node_tree
    ramp = bsdf = None
    for n in list(nt.nodes):
        if n.type == 'VALTORGB' and len(n.color_ramp.elements) == 3:
            ramp = n
            els = sorted(n.color_ramp.elements, key=lambda e: e.position)
            mid = tuple(els[1].color)
            for e in (els[0], els[2]):
                e.color = tuple(a + (b - a) * CONTRAST[ground] for a, b in zip(mid, e.color))
        elif n.type == 'BSDF_PRINCIPLED':
            bsdf = n
        elif n.type == 'TEX_WAVE':
            if ground:
                n.inputs['Scale'].default_value *= RIPPLE
            else:                                            # strata: level bands, the geometry adds relief
                n.inputs['Distortion'].default_value *= 0.3
        elif ground and n.type == 'BUMP':
            n.inputs['Strength'].default_value *= BUMP
    if not (ground and ramp and bsdf):
        return
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = PATCH[0]
    nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')                  # noise 0.3-0.7 -> value 1 -+ spread
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 0.3, 0.7
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1 - PATCH[1], 1 + PATCH[1]
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    hs = nt.nodes.new('ShaderNodeHueSaturation')
    nt.links.new(ramp.outputs['Color'], hs.inputs['Color'])
    nt.links.new(mr.outputs['Result'], hs.inputs['Value'])
    nt.links.new(hs.outputs['Color'], bsdf.inputs['Base Color'])


def to_world(x1, y1):
    """1x DS screen px on the ground -> world metres."""
    return x1 * SCALE / PX_X, -y1 * SCALE / PX_Y


def smooth(m, r):
    m = np.pad(m.astype(np.float32), r, mode='edge')
    c = np.pad(m.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    k = 2 * r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def noise(shape, seed, cells):
    """Smooth value noise in [-1, 1] on a grid, feature size about `cells`."""
    rng = np.random.default_rng(seed)
    gh, gw = shape[0] // cells + 2, shape[1] // cells + 2
    g = rng.uniform(-1, 1, (gh, gw)).astype(np.float32)
    ys = np.arange(shape[0]) / cells; xs = np.arange(shape[1]) / cells
    y0 = ys.astype(int); x0 = xs.astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def build_terrain(lay, mats):
    height, surface = lay['height'], lay['surface']
    step, cliff = int(lay['step']), int(lay['cliff'])
    more = cliff // step + 4                  # ground south of the map edge, seen raised up into the frame
    height = np.pad(height, ((0, more), (0, 0)), mode='edge')
    surface = np.pad(surface, ((0, more), (0, 0)), mode='edge')
    gh, gw = height.shape
    lift = cliff * SCALE / PX_Z
    # Vertex grid on cell corners: smoothed footprint, steepened, so rims round off in plan.
    f = np.pad(height.astype(np.float32), ((0, 1), (0, 1)), mode='edge')
    f = smooth(f, 1)
    f = np.clip((f - 0.5) * 3 + 0.5 + (0.0 if WALL else 0.35) * noise(f.shape, 1, 3), 0, 1)
    rim = f.copy()                            # the rim line (0.5) the cliff mesh follows
    f = np.clip((f - 0.5) * 3 + 0.5, 0, 1)    # a steep ramp: it stays hidden behind the cliff mesh
    f = f * f * (3 - 2 * f)
    z = f * lift + 0.08 * noise(f.shape, 2, 6) + 0.03 * noise(f.shape, 3, 1)
    jy, jx = np.mgrid[0:gh + 1, 0:gw + 1].astype(np.float32)
    if not WALL:
        jx += 0.6 * noise(f.shape, 4, 5); jy += 0.4 * noise(f.shape, 5, 5)
    lay['_grid'] = (rim, z, jx, jy)
    wx, wy = to_world(jx * step, jy * step)
    verts = np.stack([wx, wy, z], -1).reshape(-1, 3)
    ii, jj = np.mgrid[0:gh, 0:gw]
    v0 = (ii * (gw + 1) + jj).ravel()
    faces = np.stack([v0 + gw + 1, v0 + gw + 2, v0 + 1, v0], -1)   # counter-clockwise seen from above
    me = bpy.data.meshes.new('terrain')
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    names = lay['surfaces'] + [FACE]
    for n in names:
        me.materials.append(mats[n])
    # Each face shows the class DS drew there on screen: a raised face appears `cliff` px higher.
    shift = cliff // step
    up = height.astype(bool)
    src_i = np.where(up, np.maximum(ii - shift, 0), ii)
    idx = surface[src_i, jj].astype(np.int32)
    nrm = np.zeros(len(faces) * 3, np.float32); me.polygons.foreach_get('normal', nrm)
    steep = nrm.reshape(-1, 3)[:, 2].reshape(idx.shape) < 0.55     # faces steeper than about 57 degrees
    top = idx[up & ~steep]
    lay['_top'] = int(np.bincount(top).argmax()) if top.size else 0     # the cliff cap's class
    idx[steep] = len(names) - 1
    me.polygons.foreach_set('material_index', idx.ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    ob = bpy.data.objects.new('terrain', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, lift


def bilinear(a, i, j):
    """Sample grid `a` at float (row i, col j), clamped to the grid."""
    i = np.clip(i, 0, a.shape[0] - 1.001); j = np.clip(j, 0, a.shape[1] - 1.001)
    i0 = i.astype(int); j0 = j.astype(int); fi = i - i0; fj = j - j0
    return ((a[i0, j0] * (1 - fj) + a[i0, j0 + 1] * fj) * (1 - fi)
            + (a[i0 + 1, j0] * (1 - fj) + a[i0 + 1, j0 + 1] * fj) * fi)


def contours(f, level=0.5):
    """Marching squares on grid f: lines as (n, 2) arrays of (row, col), oriented so the high side is
    consistent, each with a closed flag."""
    hi = f >= level
    a = hi[:-1, :-1]
    cells = np.argwhere((a != hi[:-1, 1:]) | (a != hi[1:, :-1]) | (a != hi[1:, 1:]))
    pos, nxt = {}, {}
    corner = [(0, 0), (0, 1), (1, 1), (1, 0)]                        # a b c d (row, col offsets)
    edges = [(('h', 0, 0), 0, 1), (('v', 0, 1), 1, 2), (('h', 1, 0), 3, 2), (('v', 0, 0), 0, 3)]  # top right bottom left
    for i, j in cells.tolist():
        v = [f[i + di, j + dj] for di, dj in corner]
        h = [x >= level for x in v]
        cross = []
        for (kind, di, dj), p, q in edges:
            if h[p] != h[q]:
                key = (kind, i + di, j + dj)
                t = (level - v[p]) / (v[q] - v[p])
                (pi, pj), (qi, qj) = corner[p], corner[q]
                pos[key] = (i + pi + (qi - pi) * t, j + pj + (qj - pj) * t)
                cross.append((key, p, q))
        if len(cross) == 2:
            pairs = [(cross[0][0], cross[1][0])]
        elif len(cross) == 4:
            centre = sum(v) / 4 >= level
            keys = [c[0] for c in cross]                             # top right bottom left
            cut = [(0, 3), (0, 1), (1, 2), (2, 3)]                   # each corner's two edges
            pairs = [(keys[a], keys[b]) for n, (a, b) in enumerate(cut) if h[n] != centre]
        else:
            continue
        hc = [(i + di, j + dj) for (di, dj), x in zip(corner, h) if x]
        hc = (sum(p[0] for p in hc) / len(hc), sum(p[1] for p in hc) / len(hc))
        for a, b in pairs:
            (ai, aj), (bi, bj) = pos[a], pos[b]
            if (bj - aj) * (hc[0] - ai) - (bi - ai) * (hc[1] - aj) < 0:
                a, b = b, a
            nxt[a] = b
    lines, seen = [], set()
    ends = set(nxt.values())
    heads = [k for k in nxt if k not in ends]
    for start in heads + list(nxt):
        if start in seen:
            continue
        line, k = [], start
        while k is not None and k not in seen:
            seen.add(k); line.append(pos[k]); k = nxt.get(k)
        lines.append((np.array(line, np.float32), k == start))
    return lines


def resample(p, closed, spacing):
    for _ in range(3):                                               # soften the cell staircase
        q = p.copy()
        if closed:
            q = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        elif len(p) > 2:
            q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        p = q
    if closed:
        p = np.vstack([p, p[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(int(s[-1] / spacing), 3)
    t = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1), s[-1]


# Cliff profile rows: (height share of the lift, outward offset in cells, jag share). The foot is a talus
# apron sunk into the floor; two ledges come and go along the face; the cap row folds back over the top.
CELL_M = 0.24                                                        # a 4 px cell is about 0.24 m on the ground
def make_profile(layers=12, lip=0.9):
    """Foot talus, then `layers` strata from 0.18 to 0.97 of the lift, each a hard band that juts out `lip`
    cells over the softer one below it (a lit shelf over a shaded undercut), two ledges, the rim and the cap."""
    rows = [(-0.03, 6.5, 0.3), (0.05, 5.2, 0.6), (0.13, 4.4, 0.8)]
    for t in np.linspace(0.18, 0.97, layers, endpoint=False):
        base = 4.0 - (t - 0.18) / 0.79 * 2.2
        rows += [(t, base + lip, 1.0), (t + 0.045, base, 1.0)]
        for lt, back in ((0.46, 3.0), (0.72, 2.0)):
            if t < lt <= t + 0.79 / layers:
                rows.append(('ledge', lt, back))
    return [(float(a), b, c) if a not in ('ledge', 'cap') else (a, b, c) for a, b, c in rows] + \
        [(1.0, 1.4, 0.3), ('cap', -3.0, 0.0)]


PROFILE = make_profile()
# A built wall (city areas, task area3d-from-layout): straight, plumb and even, no strata, ledges or jag.
WALL_PROFILE = [(-0.02, 0.9, 0.0), (0.5, 0.9, 0.0), (1.0, 0.9, 0.0), (1.0, 0.4, 0.0), ('cap', -3.0, 0.0)]
MIN_OFF = 0.8                                                        # cells: the face stays outside the hidden ramp


def build_cliffs(lay, mats, lift):
    """The cliffs as their own mesh: the footprint's rim line extruded up in PROFILE's rows, pushed in and
    out by noise. Returns the foot points (world, outward) for fallen rock."""
    rim, z, jx, jy = lay['_grid']
    step = int(lay['step'])
    verts, faces, fmat, feet = [], [], [], []
    rng = np.random.default_rng(11)
    for n_line, (line, closed) in enumerate(contours(rim)):
        p, length = resample(line, closed, 1.0)                     # a point every cell (about 0.24 m)
        if length < 8:
            continue                                                 # specks stay heightfield
        m = len(p)
        tan = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
        nrm = np.stack([tan[:, 1], -tan[:, 0]], 1)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
        if (bilinear(rim, p[:, 0] + nrm[:, 0], p[:, 1] + nrm[:, 1]) > 0.5).mean() > 0.5:
            nrm = -nrm                                               # point the normals down the slope
        prof = WALL_PROFILE if WALL else PROFILE
        rows = len(prof)
        jag = 2.0 * noise((rows, m), 20 + n_line, 8) + 0.6 * noise((rows, m), 40 + n_line, 2)   # buttresses, gullies
        ledge = np.clip(noise((28, m), 60 + n_line, 14)[[0, 27]] * 2.5, 0, 1)  # where each ledge shows
        base = len(verts)
        out_prev = None
        for r, row in enumerate(prof):
            if row[0] == 'cap':
                t, off, zz = 1.0, np.full(m, row[1]), None
            elif WALL:
                t, off = row[0], np.full(m, row[1])
            elif row[0] == 'ledge':
                k = 0 if row[1] < 0.6 else 1
                t, off = row[1], out_prev - row[2] * ledge[k]   # a shelf where the face steps back
            else:
                t, off = row[0], row[1] + row[2] * jag[r]
                if r and prof[r - 1][0] == 'ledge':
                    off = np.minimum(off, out_prev)
            if row[0] != 'cap':
                off = np.maximum(off, MIN_OFF)
            out_prev = off
            gi, gj = p[:, 0] + nrm[:, 0] * off, p[:, 1] + nrm[:, 1] * off
            wx, wy = to_world(bilinear(jx, gi, gj) * step, bilinear(jy, gi, gj) * step)
            if row[0] == 'cap':
                zz = bilinear(z, gi, gj) + 0.02
            else:
                zz = t * lift + (np.zeros(m) if WALL else 0.06 * jag[r] + (0.03 * rng.standard_normal(m) if 0 < t < 1 else 0))
            verts.extend(np.stack([wx, wy, zz], 1).tolist())
            if r:
                a = base + (r - 1) * m + np.arange(m); b = base + r * m + np.arange(m)
                k = m if closed else m - 1
                for q in range(k):
                    q1 = (q + 1) % m
                    faces.append((a[q], a[q1], b[q1], b[q]))
                    fmat.append(1 if row[0] == 'cap' else 0)
        foot = to_world(bilinear(jx, p[:, 0] + nrm[:, 0] * 5, p[:, 1] + nrm[:, 1] * 5) * step,
                        bilinear(jy, p[:, 0] + nrm[:, 0] * 5, p[:, 1] + nrm[:, 1] * 5) * step)
        feet.extend(zip(foot[0], foot[1]))
    # Faces must point outward (the shading uses the normal): wind them so the caps face up.
    V = np.array(verts, np.float64); F = np.array(faces, np.int64); fmat = np.array(fmat, np.int32)
    caps = fmat == 1
    if caps.any():
        c = F[caps]
        nz = np.cross(V[c[:, 1]] - V[c[:, 0]], V[c[:, 3]] - V[c[:, 0]])[:, 2]
        if nz.mean() < 0:
            F = F[:, ::-1]
    me = bpy.data.meshes.new('cliffs')
    me.from_pydata(V.tolist(), [], F.tolist())
    me.materials.append(mats[FACE])
    me.materials.append(mats[lay['surfaces'][lay['_top']]])
    me.polygons.foreach_set('material_index', fmat)
    me.update()
    ob = bpy.data.objects.new('cliffs', me)
    bpy.context.scene.collection.objects.link(ob)
    print('cliffs: %d faces, top class %s' % (len(F), lay['surfaces'][lay['_top']]))
    return feet


def scatter_rocks(feet, kit_objs, mats):
    """Fallen rock along the cliff foot: small kit boulders in the cliff's own material."""
    src = kit_objs.get('prop_boulder')
    if src is None or not feet or WALL:
        return 0
    rng = np.random.default_rng(13)
    count = 0
    for x, y in feet[::3]:
        if rng.random() > 0.35:
            continue
        o = src.copy(); o.data = src.data
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mats['cliff_face']
        o.location = (x + rng.normal(0, 0.3), y + rng.normal(0, 0.3), -0.05)
        o.rotation_euler = tuple(rng.uniform(0, 2 * math.pi, 3))
        s = rng.uniform(0.25, 0.7)
        o.scale = (s, s * rng.uniform(0.7, 1.3), s * 0.8)
        bpy.context.scene.collection.objects.link(o)
        count += 1
    return count


def place_props(props, kit_objs, lift, cliff):
    rng = np.random.default_rng(7)
    for kind, x, y, on_top in props:
        src = kit_objs.get('prop_' + kind)
        if src is None:
            continue
        o = src.copy(); o.data = src.data             # linked duplicate: shares the mesh
        gy = y + cliff if on_top else y
        wx, wy = to_world(x, gy)
        o.location = (wx, wy, lift if on_top else 0.0)
        o.rotation_euler = (0, 0, rng.uniform(0, 2 * math.pi))
        s = PROP_SCALE.get(kind, 1.0) * rng.uniform(0.8, 1.2)
        o.scale = (s, s, s)
        bpy.context.scene.collection.objects.link(o)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH') if e in engines)
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('world'); sc.world = world
    try:
        world.use_nodes = True
    except AttributeError:
        pass
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.42, 0.38, 0.36, 1); bg.inputs['Strength'].default_value = 0.7

    lay = dict(np.load(os.path.join(LAYOUT, 'layout.npz')))
    meta = json.load(open(os.path.join(LAYOUT, 'props.json')))
    lay['surfaces'] = meta['surfaces']
    global FACE, WALL
    FACE, WALL = meta.get('face', 'cliff_face'), meta.get('profile') == 'wall'
    want_m = set(meta['surfaces']) | {FACE, 'cliff_face'}
    want_o = {'prop_' + p[0] for p in meta['props']} | {'prop_boulder'}
    with bpy.data.libraries.load(KIT, link=False) as (src, dst):
        dst.materials = [m for m in src.materials if m.removeprefix('mat_') in want_m]
        dst.objects = [o for o in src.objects if o in want_o]
    mats = {m.name.removeprefix('mat_'): m for m in dst.materials}
    for name, m in mats.items():
        tune_material(m, name != FACE)
    kit_objs = {o.name: o for o in dst.objects}
    ob, lift = build_terrain(lay, mats)
    feet = build_cliffs(lay, mats, lift)
    print('fallen rocks', scatter_rocks(feet, kit_objs, mats))
    place_props(meta['props'], kit_objs, lift, int(lay['cliff']))

    w1, h1 = (int(v) for v in lay['size'])
    W, H = w1 * SCALE, -(-h1 * SCALE // 64) * 64            # the area canvas: whole 64 px tiles
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, PERCENT
    r.pixel_aspect_x, r.pixel_aspect_y = STRETCH, 1.0
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
    cam.ortho_scale = W / PX_X                              # the wider side (W * aspect) is the width
    cam.clip_start, cam.clip_end = 1, 1000
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    co.rotation_euler = (math.radians(90 - ELEV), 0, 0)
    tx, ty = W / 2 / PX_X, -(H / 2) / PX_Y                   # screen centre on the ground
    fwd = (0, math.cos(math.radians(ELEV)), -math.sin(math.radians(ELEV)))
    co.location = (tx - 300 * fwd[0], ty - 300 * fwd[1], -300 * fwd[2])
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(4)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    so.rotation_euler = tuple(math.radians(a) for a in SUN_EULER)
    if BORDER:
        x0, y0, x1, y1 = BORDER
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = x0 / W, x1 / W
        r.border_min_y, r.border_max_y = 1 - y1 / H, 1 - y0 / H
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'
    r.filepath = os.path.abspath(OUT)
    os.makedirs(os.path.dirname(r.filepath), exist_ok=True)
    if BLEND:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND), compress=True)
    bpy.ops.render.render(write_still=True)
    print('render', OUT, W, H, PERCENT, BORDER, 'lift %.2f m' % lift)


main()
