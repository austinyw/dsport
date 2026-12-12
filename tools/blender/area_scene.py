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
CONTRAST = 0.5                                           # share of the kit's colour spread kept on terrain
PROP_SCALE = {'cactus': 1.6, 'boulder': 1.4}             # DS draws its scenery large next to the figures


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
    f = np.clip((f - 0.5) * 3 + 0.5 + 0.35 * noise(f.shape, 1, 3), 0, 1)
    f = f * f * (3 - 2 * f)
    z = f * lift + 0.08 * noise(f.shape, 2, 6) + 0.03 * noise(f.shape, 3, 1)
    jy, jx = np.mgrid[0:gh + 1, 0:gw + 1].astype(np.float32)
    jx += 0.6 * noise(f.shape, 4, 5); jy += 0.4 * noise(f.shape, 5, 5)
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
    names = lay['surfaces'] + ['cliff_face']
    for n in names:
        me.materials.append(mats[n])
    # Each face shows the class DS drew there on screen: a raised face appears `cliff` px higher.
    shift = cliff // step
    up = height.astype(bool)
    src_i = np.where(up, np.maximum(ii - shift, 0), ii)
    idx = surface[src_i, jj].astype(np.int32)
    nrm = np.zeros(len(faces) * 3, np.float32); me.polygons.foreach_get('normal', nrm)
    steep = nrm.reshape(-1, 3)[:, 2].reshape(idx.shape) < 0.55     # faces steeper than about 57 degrees
    idx[steep] = len(names) - 1
    me.polygons.foreach_set('material_index', idx.ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    ob = bpy.data.objects.new('terrain', me)
    bpy.context.scene.collection.objects.link(ob)
    return ob, lift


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
    want_m = set(meta['surfaces']) | {'cliff_face'}
    want_o = {'prop_' + p[0] for p in meta['props']}
    with bpy.data.libraries.load(KIT, link=False) as (src, dst):
        dst.materials = [m for m in src.materials if m.removeprefix('mat_') in want_m]
        dst.objects = [o for o in src.objects if o in want_o]
    mats = {m.name.removeprefix('mat_'): m for m in dst.materials}
    for m in mats.values():                   # the kit's full contrast reads as stripes at 3x: halve it
        for n in m.node_tree.nodes:
            if n.type == 'VALTORGB' and len(n.color_ramp.elements) == 3:
                els = sorted(n.color_ramp.elements, key=lambda e: e.position)
                mid = tuple(els[1].color)
                for e in (els[0], els[2]):
                    e.color = tuple(a + (b - a) * CONTRAST for a, b in zip(mid, e.color))
    kit_objs = {o.name: o for o in dst.objects}
    ob, lift = build_terrain(lay, mats)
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
