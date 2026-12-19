"""Render the gear models (render_sprites.GEAR) as inventory icons and ground sprites, headless (items3d-icons).

usage: blender.exe --background --factory-startup --python tools/blender/render_items.py -- <out dir> [--only a,b] [--grime G]

For each GEAR item and each metal-role colour it can take (VARIANTS: the equip effects of items.gear_colours paint
its overlay's metal role steel, bone or wood; an item with no metal-role material has one look, 'own'):
  <out dir>/<item>_<variant>.png         32x32 RGBA inventory icon: three-quarter view, the long axis from lower
                                         left to upper right (tip up), lit by art/style.json's sun
  <out dir>/<item>_<variant>_ground.png  the item lying on the ground at the area camera (render_sprites: 50 degrees
                                         from the south, 60 px/m vertically, 1.1 horizontal stretch), cropped
  <out dir>/index.json                   {item: [variants]}
tools/items.py turns these into the ITMs' inventory and ground BAMs (ITEM3D).
"""
import json, math, os, sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_sprites as rs   # noqa: E402  (its own argv parsing only reads --size etc., which we never pass)

# the figures' --grime default (0.5, sprite3d-grime-default) is not the icons' look: the shipped art/items3d icons and
# ground sprites keep the free models' own grain, so grime stays off here unless --grime is given
rs.GRIME = rs.opt('--grime', 0.0)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.abspath('art/items3d')
ONLY = [n for n in (argv[argv.index('--only') + 1] if '--only' in argv else '').split(',') if n]
ICON = 32
# metal role colours, close to the shipped pal16 rows items.gear_colours picks (1 grey steel, 3 tan bone, 4 brown)
VARIANTS = {'steel': None, 'bone': (0.78, 0.66, 0.46), 'wood': (0.35, 0.22, 0.1)}
ICON_TILT = ((30, 'U'), (-20, 'V'))     # three-quarter: roll about the long axis, then turn about the cross axis
# icon only: the long hafted items are 1.3-1.7 m and a few cm thick, a 1 px line at 32 px; widened across the long
# axis by this factor so they read (the ground sprites keep the true size, next to the figures)
ICON_THICKEN = {'spear': 3.0, 'staff': 3.0, 'halberd': 2.0, 'bow': 2.5, 'sling': 2.0}
GROUND_YAW = 20                        # the lying item's long axis, degrees from screen right (east), counter-clockwise


def scene():
    sc = bpy.context.scene
    for o in list(sc.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH') if e in engines)
    sc.render.film_transparent = True
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    world = sc.world or bpy.data.worlds.new('world')
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35, 0.33, 0.3, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = tuple(math.radians(a) for a in (40, -25, -35))   # art/style.json light.blender_sun_euler_deg
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.type = 'ORTHO'
    cam.data.sensor_fit = 'VERTICAL'
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def frame(o):
    """Signed local unit axes (long, mid, short) of o's mesh by extent, each pointing to where the mesh lies (the
    hand point is the origin, so the long axis points to the tip), as a right-handed set."""
    vs = [v.co for v in o.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)])
    hi = Vector([max(v[i] for v in vs) for i in range(3)])
    order = sorted(range(3), key=lambda i: -(hi[i] - lo[i]))
    axes = []
    for i in order:
        a = Vector((0, 0, 0))
        a[i] = -1.0 if lo[i] + hi[i] < -1e-4 else 1.0
        axes.append(a)
    if axes[0].cross(axes[1]).dot(axes[2]) < 0:
        axes[2] = -axes[2]
    return axes


def orient(o, targets):
    """Turn o so its (long, mid, short) axes land on the world vectors `targets`."""
    t, m, s = frame(o)
    src = Matrix((t, m, s)).transposed()            # columns: local axes
    dst = Matrix(targets).transposed()
    o.matrix_world = (dst @ src.inverted()).to_4x4()
    bpy.context.view_layer.update()


def _outer(a):
    return Matrix([[a[i] * a[j] for j in range(3)] for i in range(3)])


def world_verts(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]


def render_icon(sc, cam, o, path):
    """Camera from the south (-Y), looking north; the item's long axis up-right in the picture plane (X right, Z up),
    then tilted for a three-quarter view. A helmet keeps its own up (Z) and a shield faces the camera."""
    if o.name.startswith('helmet'):
        o.matrix_world = (Matrix.Rotation(math.radians(15), 4, 'X') @ Matrix.Rotation(math.radians(-30), 4, 'Z'))
    elif o.name.startswith('shield'):
        o.matrix_world = (Matrix.Rotation(math.radians(15), 4, 'X') @ Matrix.Rotation(math.radians(-60), 4, 'Z'))
    else:
        u = Vector((1, 0, 1)).normalized()
        v = Vector((-1, 0, 1)).normalized()
        w = u.cross(v)
        orient(o, (u, v, w))
        k = ICON_THICKEN.get(o.name.rsplit('_', 1)[0], 1.0)
        thick = Matrix.Identity(3) + (_outer(v) + _outer(w)) * (k - 1)
        o.matrix_world = thick.to_4x4() @ o.matrix_world
        axis = {'U': u, 'V': v}
        tilt = Matrix.Identity(4)
        for deg, a in ICON_TILT:
            tilt = Matrix.Rotation(math.radians(deg), 4, axis[a]) @ tilt
        o.matrix_world = tilt @ o.matrix_world
    bpy.context.view_layer.update()
    vs = world_verts(o)
    xs, zs = [v.x for v in vs], [v.z for v in vs]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    cam.data.ortho_scale = max(max(xs) - min(xs), max(zs) - min(zs)) * 1.08
    cam.location = (cx, -20, cz)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = ICON
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1.0
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_ground(sc, cam, o, path):
    """The item lying on the ground (short axis up), seen by the figures' camera at their scale."""
    yaw = math.radians(GROUND_YAW)
    u = Vector((math.cos(yaw), math.sin(yaw), 0))
    w = Vector((0, 0, 1))
    orient(o, (u, w.cross(u), w))
    vs = world_verts(o)
    o.matrix_world = Matrix.Translation((0, 0, -min(v.z for v in vs))) @ o.matrix_world
    bpy.context.view_layer.update()
    e = math.radians(rs.ELEV)
    up = Vector((0, math.sin(e), math.cos(e)))           # the picture's up on the ground plane camera
    vs = world_verts(o)
    xs, ys = [v.x for v in vs], [v.dot(up) for v in vs]
    w_px = math.ceil((max(xs) - min(xs)) * rs.PPM / rs.STRETCH) + 4
    h_px = math.ceil((max(ys) - min(ys)) * rs.PPM) + 4
    w_px += w_px % 2
    h_px += h_px % 2
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    centre = Vector((cx, 0, 0)) + up * cy
    cam.data.ortho_scale = h_px / rs.PPM
    cam.location = centre + 20 * Vector((0, -math.cos(e), math.sin(e)))
    cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = w_px, h_px
    sc.render.pixel_aspect_x, sc.render.pixel_aspect_y = rs.STRETCH, 1.0
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    sc, cam = scene()
    index = {}
    if ONLY and os.path.exists(os.path.join(OUT, 'index.json')):   # --only: the other items' entries stay
        with open(os.path.join(OUT, 'index.json')) as f:
            index = json.load(f)
    for name in ONLY or list(rs.GEAR):
        _, _, item_mat = rs.GEAR[name]
        metal = item_mat[2] == 'metal'
        index[name] = list(VARIANTS) if metal else ['own']
        for var in index[name]:
            rgb = VARIANTS.get(var)
            o = rs.gear_object(name, recolour={item_mat[0]: rgb} if rgb else None)
            o.name = f'{name}_{var}'
            render_icon(sc, cam, o, os.path.join(OUT, f'{name}_{var}.png'))
            render_ground(sc, cam, o, os.path.join(OUT, f'{name}_{var}_ground.png'))
            bpy.data.objects.remove(o, do_unlink=True)
    with open(os.path.join(OUT, 'index.json'), 'w') as f:
        json.dump(index, f, indent=1)
    print('RENDERED', sum(map(len, index.values())), 'looks of', len(index), 'items to', OUT)


main()
