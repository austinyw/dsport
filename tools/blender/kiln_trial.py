"""sprite3d-kiln-trial: blender-kiln's scripted route for a figure and a gear item, plugged into render_sprites.py.

usage: blender.exe --background --factory-startup --python-exit-code 1 --python tools/blender/kiln_trial.py --
           kreen  <out dir>                      build SK_Thrikreen (.blend, .glb, stats json) in <out dir>
           shield <out dir>                      build SM_Shield (.blend, .glb) in <out dir>
           render <frames dir> [render_sprites.py options] [--shield GLB]
                                                 render_sprites.py's main with --body kilnkreen available and, with
                                                 --shield, the kiln shield in place of FREE_GEAR's CC0 one

Kiln's rules for an animated creature (its references/characters.md, "An animated creature"): the body is ONE skin,
one family of metaballs and one voxel remesh, then QuadriFlow; eyes and other hard bits stay separate objects, each
100% on one bone. Here the skin is built on render_sprites.py's own thri-kreen rig (THRI_BONES), so it bends where
the rig's joints are (the Pixal3D meshes of sprite3d-image-to-mesh-trellis-run tore because their joints were not):
  - the skin's volumes are thrikreen_parts' thick chitin and plate pieces (spheres -> ellipsoid elements, tapered
    segments -> capsules); thin pieces (claws, antennae, spurs, mandibles), the eyes, belt and strap, and the new
    wrist and ankle bands (from the user's turnaround sheet, ds1_00291_thrikreen_*.jpg) stay rigid parts
  - the metaballs are laid out with the limbs spread (SPREAD), so hanging arms do not fuse with the thighs and
    thorax; each vertex takes the bone (and material) of its nearest volume, the weights are smoothed, and the mesh
    is moved back to the rig's rest pose by inverting the blended bone transforms (linear blend skinning)
  - render_sprites.py is imported, not changed: FIGURES gets 'kilnkreen' (THRI_BONES, the rigid parts,
    thrikreen_pose), and build_figure is wrapped to add the skin, so every keyed sequence, the camera, the clown-
    colour role pass and frames.json are the same as for --body thrikreen
The shield is a kiln prop: separate parts (a domed hide-over-wood board, a bone rim and boss, obsidian studs, a
grip), one material per physical material, named so free_gear.face_classes sorts them (hard = bone, soft = wood,
accent = obsidian), fitted into the GEAR placeholder by free_gear.fit as the CC0 shield is.
"""
import json, math, os, sys, time

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from mathutils.geometry import intersect_point_line

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_dd = sys.argv.index('--') if '--' in sys.argv else len(sys.argv)
ARGV = sys.argv[_dd + 1:]
if len(ARGV) < 2 or ARGV[0] not in ('kreen', 'shield', 'render'):
    sys.exit(__doc__)
MODE, OUT = ARGV[0], os.path.abspath(ARGV[1])
SHIELD = ARGV[ARGV.index('--shield') + 1] if '--shield' in ARGV else None
rest_args = [a for i, a in enumerate(ARGV[2:]) if a != '--shield' and (i == 0 or ARGV[2:][i - 1] != '--shield')]
sys.argv = sys.argv[:_dd + 1] + [OUT] + rest_args
import render_sprites as rs                                    # noqa: E402  (reads the argv set just above)

RES = 0.008            # metaball and voxel resolution, metres (a 2 m figure is ~100 px tall: 1 px ~ 2 cm)
FACES = 6000           # QuadriFlow target
SMOOTH = 3             # weight smoothing passes over the vertex graph (~1 cm per edge)
THIN = 0.015           # a tapered segment thinner than this at either end stays a rigid part
SPREAD = {'upper_arm': 50, 'upper_arm2': 22, 'thigh': 9}      # degrees out from the body while the skin is built
STIFF = 6.0            # metaball stiffness: higher keeps each field close to its surface, so overlaps bulge less
PLATE_MARGIN = 0.006   # a vertex takes plate colour only when a plate volume is this much nearer than any chitin one


def band(bone, a, b, t, r, mat):
    """A ring around segment a-b at fraction t: a short cone of equal radii, as a rigid part."""
    a, b = Vector(a), Vector(b)
    p, d = a.lerp(b, t), (b - a).normalized() * 0.018
    return (bone, 'cone', (r, r), (tuple(p - d), tuple(p + d)), mat)


def split_parts():
    """thrikreen_parts -> (skin volumes [(bone, kind, size, centre, mat, rot)], rigid parts in render_sprites form)."""
    parts = rs.thrikreen_parts()
    skin, rigid = [], []
    for p in parts:
        bone, kind, size, centre, mat, *rot = p
        thick = (kind == 'sphere' and min(size) >= 0.02) or (kind == 'cone' and min(size) >= THIN)
        if mat.name.split('.')[0] in ('chitin', 'plate') and thick:
            skin.append((bone, kind, size, centre, mat, rot[0] if rot else (0, 0, 0)))
        else:
            rigid.append(p)
    metal = rs.material('band', (0.62, 0.62, 0.64), 'metal', 0.3)
    for s, x in (('L', 1), ('R', -1)):
        rigid += [band(f'forearm.{s}', (0.24 * x, 0, 1.10), (0.23 * x, 0, 0.70), 0.82, 0.032, metal),
                  band(f'forearm2.{s}', (0.19 * x, -0.03, 0.96), (0.18 * x, -0.03, 0.64), 0.82, 0.024, metal),
                  band(f'shin.{s}', (0.12 * x, 0.08, 0.25), (0.11 * x, 0.0, 0.04), 0.45, 0.044, metal)]
    return skin, rigid


SKIN, RIGID = None, None


def kiln_parts():
    global SKIN, RIGID
    SKIN, RIGID = split_parts()
    return RIGID


rs.FIGURES['kilnkreen'] = (rs.THRI_BONES, kiln_parts, rs.thrikreen_pose)
STATS = {}


def _ball_factor(kind, stiff):
    """Surface radius of a lone metaball element of radius 1 (size 1), measured at this resolution and threshold."""
    mb = bpy.data.metaballs.new('cal')
    mb.resolution = mb.render_resolution = 0.02
    mb.threshold = 0.6
    e = mb.elements.new(type=kind)
    e.co, e.radius, e.stiffness = (0, 0, 0), 1.0, stiff
    if kind == 'CAPSULE':
        e.size_x = 0.0
    o = bpy.data.objects.new('cal', mb)
    bpy.context.scene.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    k = max(v.co.length for v in me.vertices)
    o.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(o)
    bpy.data.metaballs.remove(mb)
    return k


def pose_spread(arm, sign_probe=True):
    """Pose the rig with the limbs spread out (SPREAD); the sign of each swing is picked so the bone's tail moves
    away from the body (x grows in magnitude)."""
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    for name, deg in SPREAD.items():
        for s in ('L', 'R'):
            pb = arm.pose.bones[f'{name}.{s}']
            x0 = abs((arm.matrix_world @ pb.tail).x)
            pb.rotation_euler = (0, 0, math.radians(deg))
            bpy.context.view_layer.update()
            if abs((arm.matrix_world @ pb.tail).x) < x0:
                pb.rotation_euler = (0, 0, -math.radians(deg))
    bpy.context.view_layer.update()


def bone_deltas(arm):
    """bone -> world-space matrix taking the rest pose to the current pose."""
    mw, mwi = arm.matrix_world, arm.matrix_world.inverted()
    return {pb.name: mw @ pb.matrix @ pb.bone.matrix_local.inverted() @ mwi for pb in arm.pose.bones}


def make_skin(arm):
    """The one-skin body of the kiln thri-kreen, weighted to arm's bones, in the rig's rest pose."""
    t0 = time.time()
    k_ell, k_cap = _ball_factor('ELLIPSOID', STIFF), _ball_factor('CAPSULE', STIFF)
    STATS['ball_factors'] = [round(k_ell, 3), round(k_cap, 3)]
    pose_spread(arm)
    D = bone_deltas(arm)
    mb = bpy.data.metaballs.new('MB_Thrikreen')
    mb.resolution = mb.render_resolution = RES
    mb.threshold = 0.6
    vols = []          # (bone, mat, kind, data) in the spread pose, for the nearest-volume lookups
    for bone, kind, size, centre, mat, rot in SKIN:
        M = D[bone]
        if kind == 'sphere':
            q = M.to_quaternion() @ Euler([math.radians(a) for a in rot]).to_quaternion()
            c = M @ Vector(centre)
            e = mb.elements.new(type='ELLIPSOID')
            e.co, e.radius, e.stiffness = c, 1.0 / k_ell, STIFF
            e.size_x, e.size_y, e.size_z = size
            e.rotation = q
            vols.append((bone, mat, 'ell', (c, q.to_matrix().inverted(), Vector(size))))
        else:          # a tapered segment: one capsule of the mean radius (stepped capsules ringed the limbs)
            a, b = M @ Vector(centre[0]), M @ Vector(centre[1])
            e = mb.elements.new(type='CAPSULE')
            e.co, e.radius, e.stiffness = (a + b) / 2, (size[0] + size[1]) / 2 / k_cap, STIFF
            e.size_x = (b - a).length / 2
            e.rotation = Vector((1, 0, 0)).rotation_difference(b - a)
            vols.append((bone, mat, 'seg', (a, b, size[0], size[1])))
    mobj = bpy.data.objects.new('MB_Thrikreen', mb)
    bpy.context.scene.collection.objects.link(mobj)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mobj.evaluated_get(dg))
    bpy.data.objects.remove(mobj)
    bpy.data.metaballs.remove(mb)
    skin = bpy.data.objects.new('SK_Thrikreen_Body', me)
    bpy.context.scene.collection.objects.link(skin)
    STATS['metaball_elements'] = len(vols)
    STATS['metaball_verts'] = len(me.vertices)
    t1 = time.time()

    # one voxel remesh, merge by distance (kiln: before QuadriFlow), QuadriFlow
    bpy.ops.object.select_all(action='DESELECT')
    skin.select_set(True)
    bpy.context.view_layer.objects.active = skin
    rm = skin.modifiers.new('voxel', 'REMESH')
    rm.mode, rm.voxel_size = 'VOXEL', RES
    bpy.ops.object.modifier_apply(modifier='voxel')
    bm = bmesh.new()
    bm.from_mesh(skin.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(skin.data)
    bm.free()
    STATS['voxel_faces'] = len(skin.data.polygons)
    # QuadriFlow (Blender 5.3) cancels on this skin at metre scale with "The mesh needs to be manifold and have face
    # normals that point in a consistent direction", though it is one closed all-quad piece with every directed edge
    # paired (checked 2026-12-18); the same mesh scaled x10 remeshes. So it runs at x10 and is scaled back.
    STATS['quadriflow'] = []
    skin.data.transform(Matrix.Scale(10, 4))
    for sym in (True, False):                      # the operator cancels quietly (no exception) on some meshes
        try:
            res = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=FACES, use_mesh_symmetry=sym, seed=0)
        except RuntimeError as ex:
            res = {f'error: {ex}'}
        STATS['quadriflow'].append(f'x10, symmetry {sym}: {sorted(res)} -> {len(skin.data.polygons)} faces')
        if len(skin.data.polygons) < STATS['voxel_faces']:
            break
    skin.data.transform(Matrix.Scale(0.1, 4))
    me = skin.data
    STATS['faces'], STATS['verts'] = len(me.polygons), len(me.vertices)
    t2 = time.time()

    # nearest volume per vertex: its bone (weight) and material
    def dist(p, v):
        kind, d = v[2], v[3]
        if kind == 'ell':
            c, rinv, sz = d
            q = rinv @ (p - c)
            n = Vector((q.x / sz.x, q.y / sz.y, q.z / sz.z)).length
            return (n - 1.0) * min(sz)
        a, b, r1, r2 = d
        cp, t = intersect_point_line(p, a, b)
        t = max(0.0, min(1.0, t))
        return (p - a.lerp(b, t)).length - (r1 + (r2 - r1) * t)
    bones = sorted({v[0] for v in vols})
    mats = list(dict.fromkeys(v[1] for v in vols))
    near = []
    for v_ in me.vertices:
        ds = sorted(((dist(v_.co, v), v) for v in vols), key=lambda t: t[0])
        best = ds[0][1]
        if best[1].name.startswith('plate'):      # plate colour only with a clear margin (no speckle)
            dc, vc = next(((d, v) for d, v in ds if not v[1].name.startswith('plate')), (None, None))
            if dc is not None and dc - ds[0][0] < PLATE_MARGIN:
                best = (best[0], vc[1]) + best[2:]  # the plate volume's bone, the chitin's material
        near.append(best)
    W = [{n[0]: 1.0} for n in near]
    nbr = [[] for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices
        nbr[a].append(b)
        nbr[b].append(a)
    for _ in range(SMOOTH):
        new = []
        for i, w in enumerate(W):
            acc = dict(w)
            for j in nbr[i]:
                for bn, x in W[j].items():
                    acc[bn] = acc.get(bn, 0.0) + x
            tot = 1 + len(nbr[i])
            new.append({bn: x / tot for bn, x in acc.items()})
        W = new
    for i, w in enumerate(W):                     # two bones at most, normalised
        top = sorted(w.items(), key=lambda kv: -kv[1])[:2]
        s = sum(x for _, x in top)
        W[i] = {bn: x / s for bn, x in top}

    # back to the rest pose: v_rest = (sum w_i M_i)^-1 v_spread
    for i, v in enumerate(me.vertices):
        M = Matrix([[0.0] * 4 for _ in range(4)])
        for bn, x in W[i].items():
            M += D[bn] * x
        v.co = M.inverted() @ v.co
    me.update()
    for bn in bones:
        skin.vertex_groups.new(name=bn)
    for i, w in enumerate(W):
        for bn, x in w.items():
            skin.vertex_groups[bn].add([i], x, 'REPLACE')
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        votes = {}
        for vi in p.vertices:
            m = near[vi][1]
            votes[m] = votes.get(m, 0) + 1
        p.material_index = mats.index(max(votes, key=votes.get))
    for p in me.polygons:
        p.use_smooth = True
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    skin.parent = arm
    skin.matrix_parent_inverse = arm.matrix_world.inverted()
    mod = skin.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    deform = len(bones)
    STATS.update(bones=deform, verts_per_bone=round(len(me.vertices) / deform, 1),
                 seconds={'metaballs': round(t1 - t0, 1), 'remesh': round(t2 - t1, 1),
                          'weights_unpose': round(time.time() - t2, 1)},
                 materials=[m.name for m in mats])
    return skin


_build_figure = rs.build_figure


def build_figure(parts_too=True, figure='mannequin'):
    facing, arm = _build_figure(parts_too, figure)
    if figure == 'kilnkreen' and parts_too:
        make_skin(arm)
    return facing, arm


rs.build_figure = build_figure


# ---- the shield -------------------------------------------------------------------------------------------------
def lathe(bm, profile, segs=48, mat=0, z0=0.0, xy=(0.0, 0.0)):
    """A closed solid of revolution about Z: profile [(r, z)] from the axis round to the axis."""
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((xy[0], xy[1], z0 + z))])
        else:
            rings.append([bm.verts.new((xy[0] + r * math.cos(2 * math.pi * i / segs),
                                        xy[1] + r * math.sin(2 * math.pi * i / segs), z0 + z)) for i in range(segs)])
    faces = []
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1:
                faces.append(bm.faces.new((a[0], b[j], b[i])))
            elif len(b) == 1:
                faces.append(bm.faces.new((a[i], a[j], b[0])))
            else:
                faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    for f in faces:
        f.material_index = mat
        f.smooth = True
    return faces


def build_shield():
    """SM_Shield: a 0.60 m Athasian round shield, front +Z, the grip behind (-Z)."""
    R, H, T = 0.30, 0.045, 0.022                   # radius, dome height, board thickness
    Rs = (R * R + H * H) / (2 * H)                 # the dome's sphere radius
    front = [(R * k / 8, math.sqrt(Rs * Rs - (R * k / 8) ** 2) - (Rs - H)) for k in range(9)]
    board = front + [(R, front[-1][1] - T)] + [(r, z - T) for r, z in reversed(front[:-1])]
    mats = [('M_Wood_Hide', (0.52, 0.38, 0.24), 0.8), ('M_Bone_Grey', (0.78, 0.68, 0.50), 0.55),
            ('M_Obsidian_Gem', (0.03, 0.028, 0.035), 0.12)]
    objs = []

    def part(name, mat, build):
        bm = bmesh.new()
        build(bm)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)        # kiln rule 10: weld, then normals out
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        nm, rgb, rough = mats[mat]
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
        m.diffuse_color = (*rgb, 1)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1)
        b.inputs['Roughness'].default_value = rough
        me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    part('SM_Shield_Board', 0, lambda bm: lathe(bm, board, 64))
    # rim: a bone-wrapped ring round the edge (a torus by lathe of a circle)
    rim = [(R + 0.012 * math.cos(a), -T / 2 + 0.016 * math.sin(a))
           for a in [math.pi / 2 + 2 * math.pi * i / 12 for i in range(13)]]
    part('SM_Shield_Rim', 1, lambda bm: lathe(bm, [(R, 0.016 - T / 2)] + rim[1:-1] + [(R, 0.016 - T / 2 - 1e-4)], 64))
    # boss: a bone dome at the centre, a lip round it
    boss = [(0.0, H + 0.055)] + [(0.075 * math.sin(a), H + 0.055 * math.cos(a)) for a in
                                 [math.pi / 2 * k / 6 for k in range(1, 7)]] + [(0.085, H - 0.002), (0.0, H - 0.01)]
    part('SM_Shield_Boss', 1, lambda bm: lathe(bm, boss, 32))
    # eight obsidian studs on a ring, and eight bone lashing pads on the rim

    def studs(bm):
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            r = 0.21
            z = math.sqrt(Rs * Rs - r * r) - (Rs - H)
            lathe(bm, [(0.0, 0.014), (0.012, 0.008), (0.016, 0.0), (0.0, -0.004)], 12, 0, z,
                  (r * math.cos(a), r * math.sin(a)))
    part('SM_Shield_Studs', 2, studs)
    # grip: a hide-wrapped bar behind the boss

    def grip(bm):
        g = bmesh.ops.create_cube(bm, size=1)['verts']
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, -T - 0.03)) @ Matrix.Diagonal((0.03, 0.16, 0.03, 1)),
                            verts=g)
    part('SM_Shield_Grip', 0, grip)
    return objs


def save(path_noext, objs=None):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=path_noext + '.blend')
    bpy.ops.export_scene.gltf(filepath=path_noext + '.glb', export_format='GLB', export_apply=False)


def mesh_stats(objs):
    return {o.name: {'verts': len(o.data.vertices), 'tris': sum(len(p.vertices) - 2 for p in o.data.polygons),
                     'size_m': [round(x, 3) for x in o.dimensions]} for o in objs}


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    if MODE == 'kreen':
        facing, arm = build_figure(figure='kilnkreen')
        objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        print('SCENE', ', '.join(sorted(o.name for o in bpy.context.scene.objects)))
        save(os.path.join(OUT, 'SK_Thrikreen'))
        info = {'figure': STATS, 'rigid_parts': len(RIGID), 'skin_volumes': len(SKIN),
                'objects': len(objs), 'build_s': round(time.time() - t0, 1), 'blender': bpy.app.version_string}
        json.dump(info, open(os.path.join(OUT, 'SK_Thrikreen_stats.json'), 'w'), indent=1)
        print('KREEN', json.dumps(info))
    elif MODE == 'shield':
        objs = build_shield()
        print('SCENE', ', '.join(sorted(o.name for o in bpy.context.scene.objects)))
        save(os.path.join(OUT, 'SM_Shield'))
        info = {'parts': mesh_stats(objs), 'build_s': round(time.time() - t0, 1), 'blender': bpy.app.version_string}
        json.dump(info, open(os.path.join(OUT, 'SM_Shield_stats.json'), 'w'), indent=1)
        print('SHIELD', json.dumps(info))
    else:
        if SHIELD:
            rs.FREE_GEAR['shield'] = (os.path.abspath(SHIELD), 'center',
                                      {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'})
        rs.main()
        if STATS:
            json.dump(STATS, open(os.path.join(OUT, 'kiln_figure.json'), 'w'), indent=1)


main()
