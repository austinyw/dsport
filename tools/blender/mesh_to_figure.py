"""sprite3d-image-to-mesh: fit a generated mesh (TRELLIS / any image-to-3D GLB or OBJ) to a render_sprites.py figure,
headless, and render it next to the scripted figure.

usage: blender.exe --background --factory-startup --python tools/blender/mesh_to_figure.py -- <out dir>
                   (--mesh FILE.glb|.obj | --standin) [--body thrikreen|mannequin] [--faces N] [--turn DEG]

--mesh: the image-to-3D result. --standin: no generated mesh yet; the scripted figure's parts are joined and voxel
remeshed into one closed surface (what an image-to-3D model returns: one dense mesh, no parts, no rig), written to
<out>/standin.glb and read back through the same path, so the whole chain runs before ComfyUI has TRELLIS.
Steps (each timed in the report):
  1. import, join into one mesh, turn --turn degrees about Z (the figure faces -Y, the camera's south)
  2. scale to the scripted figure's height, stand it on z = 0 centred on the figure's footprint
  3. decimate (collapse) to --faces (default 3000: a sprite is about 100 px tall, so more faces are never seen)
  4. rig: each vertex weighted to its two nearest bones that carry parts in the scripted figure (inverse distance
     to the fourth power, rest pose), an Armature modifier on render_sprites.py's own rig, so every keyed sequence
     (stand, walk, attack) drives it unchanged; bone names are the FIGURES ones (the mannequin's, plus a figure's own)
  5. roles: each face takes the clown-colour material of the scripted parts on its main bone (render_sprites.py's
     materials: lit colour + Workbench role-ID colour)
Writes, for 'scripted' (render_sprites.py's own parts) and 'mesh' (the fitted mesh):
  <out>/<variant>_<seq>_d<dir>_<frame>.png and ..._id.png (the role pass)    POSES below
  <out>/sheet.png    rows: scripted lit, scripted roles, mesh lit, mesh roles; a column per pose
  <out>/mesh_to_figure.json   input, faces before/after, scale, seconds per step, bones used, roles per face
"""
import json, math, os, sys, time

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import intersect_point_line

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(name, default, kind=str):
    return kind(argv[argv.index(name) + 1]) if name in argv else default


OUT = os.path.abspath(argv[0]) if argv and not argv[0].startswith('--') else os.path.abspath('build/mesh_to_figure')
BODY = opt('--body', 'thrikreen')
MESH = opt('--mesh', None)
STANDIN = '--standin' in argv
FACES = opt('--faces', 3000, int)
TURN = opt('--turn', 0.0, float)
if not MESH and not STANDIN:
    sys.exit('give --mesh FILE or --standin')
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [OUT, '--body', BODY, '--gear', 'none', '--seq', 'stand,walk,attack']
import render_sprites as rs                                  # noqa: E402  (reads the argv set just above)

POSES = [('stand', 0, 1), ('stand', 0, 6), ('stand', 0, 4), ('walk', 3, 1), ('attack', 4, 1)]


def figure_parts(arm):
    return [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.parent == arm and o.parent_type == 'BONE']


def world_bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def select_only(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def make_standin(parts):
    """The scripted parts, copied, joined and voxel remeshed into one surface, exported as <OUT>/standin.glb."""
    copies = []
    for p in parts:
        c = p.copy()
        c.data = p.data.copy()
        bpy.context.scene.collection.objects.link(c)
        mw = p.matrix_world.copy()
        c.parent = None
        c.matrix_world = mw
        copies.append(c)
    select_only(copies)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.data.materials.clear()
    rm = o.modifiers.new('remesh', 'REMESH')
    rm.mode, rm.voxel_size = 'VOXEL', 0.012
    bpy.ops.object.modifier_apply(modifier=rm.name)
    path = os.path.join(OUT, 'standin.glb')
    select_only([o])
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_materials='NONE')
    bpy.data.objects.remove(o)
    return path


def import_mesh(path):
    before = set(bpy.data.objects)
    if path.lower().endswith('.obj'):
        bpy.ops.wm.obj_import(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    for o in set(bpy.data.objects) - before - set(meshes):
        bpy.data.objects.remove(o)                     # glTF empties, cameras, lights
    for o in meshes:                                   # unparent (keep world)
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    select_only(meshes)
    if len(meshes) > 1:
        bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = 'generated'
    o.data.materials.clear()
    o.rotation_euler.z += math.radians(TURN)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # glTF splits vertices along hard edges and UV seams: weld them, or the decimator collapses loose triangles
    bm = bmesh.new()
    bm.from_mesh(o.data)
    size = max(o.dimensions)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * 1e-5)
    bm.to_mesh(o.data)
    bm.free()
    return o


def fit(o, lo, hi):
    """Scale o to the height hi.z - lo.z, feet on lo.z, centred on the footprint of (lo, hi)."""
    mlo, mhi = world_bbox([o])
    s = (hi.z - lo.z) / (mhi.z - mlo.z)
    centre = Vector(((mlo.x + mhi.x) / 2, (mlo.y + mhi.y) / 2, mlo.z))
    target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for v in o.data.vertices:
        v.co = (v.co - centre) * s + target
    o.data.update()
    return s


def decimate(o, faces):
    n = len(o.data.polygons)
    if n > faces:
        d = o.modifiers.new('decimate', 'DECIMATE')
        d.ratio = faces / n
        select_only([o])
        bpy.ops.object.modifier_apply(modifier=d.name)
    return n, len(o.data.polygons)


def rig_and_paint(o, arm, parts):
    """Weights to the two nearest part-carrying bones, the Armature modifier, a role material per face."""
    mats, count = {}, {}
    for p in parts:
        m = p.data.materials[0] if p.data.materials else None
        if m:
            count.setdefault(p.parent_bone, {}).setdefault(m.name, [m, 0])[1] += 1
    for b, c in count.items():
        mats[b] = max(c.values(), key=lambda e: e[1])[0]
    segs = {b: (arm.matrix_world @ arm.data.bones[b].head_local, arm.matrix_world @ arm.data.bones[b].tail_local)
            for b in mats}

    def dist(p, a, b):
        q, t = intersect_point_line(p, a, b)
        q = a if t < 0 else b if t > 1 else q
        return (p - q).length

    groups = {b: o.vertex_groups.new(name=b) for b in mats}
    main = []
    for v in o.data.vertices:
        d = sorted((dist(v.co, *segs[b]), b) for b in mats)[:2]
        w = [1 / max(x, 1e-4) ** 4 for x, _ in d]
        for (_, b), wi in zip(d, w):
            groups[b].add([v.index], wi / sum(w), 'REPLACE')
        main.append(d[0][1])
    slot = {}
    for b, m in mats.items():
        if m.name not in slot:
            slot[m.name] = len(o.data.materials)
            o.data.materials.append(m)
    roles = {}
    for p in o.data.polygons:
        vb = [main[i] for i in p.vertices]
        b = max(set(vb), key=vb.count)
        p.material_index = slot[mats[b].name]
        roles[mats[b].name] = roles.get(mats[b].name, 0) + 1
    mod = o.modifiers.new('rig', 'ARMATURE')
    mod.object = arm
    o.parent = arm                                     # rest pose: identity parent inverse keeps it in place
    o.matrix_parent_inverse = arm.matrix_world.inverted()
    select_only([o])
    bpy.ops.object.shade_smooth()
    return sorted(mats), roles


def render(sc, facing, start, variant):
    files = []
    for engine, tag in ((LIT, ''), ('BLENDER_WORKBENCH', '_id')):
        sc.render.engine = engine
        if tag:
            sh = sc.display.shading
            sh.light, sh.color_type = 'FLAT', 'MATERIAL'
            sh.show_object_outline = sh.show_cavity = sh.show_shadows = sh.show_specular_highlight = False
            sc.display.render_aa = 'OFF'
            sc.render.dither_intensity = 0.0
        for seq, k, d in POSES:
            facing.rotation_euler = (0, 0, math.radians(-45 * d))
            sc.frame_set(start[seq] + k)
            sc.render.filepath = os.path.join(OUT, f'{variant}_{seq}_d{d}_{k:02d}{tag}.png')
            bpy.ops.render.render(write_still=True)
            files.append(os.path.basename(sc.render.filepath))
    return files


def sheet(files, path):
    """Rows scripted lit, scripted roles, mesh lit, mesh roles; a column per pose; on mid grey."""
    import numpy as np
    rows = [[f for f in files if f.startswith(v) and f.endswith('_id.png') == role] for v in ('scripted_', 'mesh_')
            for role in (False, True)]
    tiles = [[np.array(bpy.data.images.load(os.path.join(OUT, f)).pixels[:]).reshape(rs.SIZE, rs.SIZE, 4)
              for f in row] for row in rows]
    out = np.zeros((rs.SIZE * len(rows), rs.SIZE * len(POSES), 4))
    out[...] = (0.35, 0.35, 0.35, 1)
    for r, row in enumerate(reversed(tiles)):        # Blender images are bottom-up
        for c, t in enumerate(row):
            a = t[..., 3:4]
            cell = out[r * rs.SIZE:(r + 1) * rs.SIZE, c * rs.SIZE:(c + 1) * rs.SIZE]
            cell[..., :3] = t[..., :3] * a + cell[..., :3] * (1 - a)
    img = bpy.data.images.new('sheet', out.shape[1], out.shape[0], alpha=True)
    img.pixels[:] = out.ravel()
    img.filepath_raw, img.file_format = path, 'PNG'
    img.save()


def main():
    global LIT
    os.makedirs(OUT, exist_ok=True)
    sc, cam = rs.setup_scene()
    LIT = sc.render.engine
    facing, arm = rs.build_figure(figure=BODY)
    rs.DERIVE = rs.FIGURES[BODY][2]
    rs.GRIP = rs.grip_points(arm)
    bpy.context.view_layer.update()
    parts = figure_parts(arm)
    lo, hi = world_bbox(parts)
    secs = {}
    t = time.time()
    src = make_standin(parts) if STANDIN else os.path.abspath(MESH)
    secs['standin'] = round(time.time() - t, 2) if STANDIN else None
    t = time.time()
    o = import_mesh(src)
    secs['import'] = round(time.time() - t, 2)
    t = time.time()
    scale = fit(o, lo, hi)
    before, after = decimate(o, FACES)
    secs['fit_decimate'] = round(time.time() - t, 2)
    t = time.time()
    bones, roles = rig_and_paint(o, arm, parts)
    secs['rig_paint'] = round(time.time() - t, 2)
    start = rs.animate(arm)
    t = time.time()
    o.hide_render = True
    files = render(sc, facing, start, 'scripted')
    o.hide_render = False
    for p in parts:
        p.hide_render = True
    files += render(sc, facing, start, 'mesh')
    secs['render'] = round(time.time() - t, 2)
    sheet(files, os.path.join(OUT, 'sheet.png'))
    report = {'body': BODY, 'input': src, 'standin': STANDIN, 'turn': TURN, 'faces_in': before, 'faces': after,
              'scale': round(scale, 4), 'height_m': round(hi.z - lo.z, 3), 'bones': bones, 'roles': roles,
              'seconds': secs, 'blender': bpy.app.version_string, 'poses': POSES, 'files': files}
    with open(os.path.join(OUT, 'mesh_to_figure.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1)
    print('MESH_TO_FIGURE', BODY, f'{before} -> {after} faces', 'scale', round(scale, 3), 'seconds', secs, 'to', OUT)


LIT = None
if __name__ == '__main__':
    main()
