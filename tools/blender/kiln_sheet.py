"""sprite3d-kiln-sheet-fidelity: the thri-kreen built from the user's stocky turnaround sheet by blender-kiln's
reference-fidelity method, on a rig that keeps render_sprites.py's thri-kreen bone names.

usage: blender.exe --background --factory-startup --python-exit-code 1 --python tools/blender/kiln_sheet.py --
           build  <out dir>                      SK_SheetKreen (.blend, .glb, stats json) in <out dir>
           render <frames dir> [render_sprites.py options]    render_sprites.py's main with --body sheetkreen
           slide  <out dir> [thrikreen]          the walk's foot slip: per frame, how far each foot's lowest
                                                 point moves against the game's walk speed (slide_<figure>.json)

Source: art/turnaround_sheets/ds1_00291_thrikreen_stocky.jpg, cut out by sprite3d-image-to-mesh-trellis-run
(work/review/sprite3d-image-to-mesh-trellis-run/stocky_front.png, _left.png, _back.png: one common scale, 1024 px).
Every point below is read off those cut-outs (kiln's references/reference-fidelity.md: measure, don't eyeball):
  P(front_x, side_x, row) -> metres: x = (front_x - 512) * S (the figure's left, +X, is the front view's right),
  y = (side_x - 505) * S (the side view faces left: its right is the figure's back, +Y), z = (969 - row) * S,
  S = 1.79 m / 843 px. The height is an assumption (kiln step 1: a photo has no scale): head top 1.79 m, so the
  leg root (row 470, 41 % down) stands at 1.06 m and the figure keeps the scripted one's size in game (1.84 m).
Rig: THRI_BONES' names and parents, joints moved to where the sheet bends (kiln: joints where the reference
bends). The legs are the sheet's (knee forward, hock back, a long clawed foot), so render_sprites.LEG, which the
walk's IK solves on, is replaced by this leg's (SHEET_LEG) while this figure renders: the feet do not slide.
Skin: kiln's creature rule, one skin of metaball volumes (VOLUMES), voxel remesh, QuadriFlow (run at x10: 5.3
cancels it at metre scale, see sprite3d-kiln-trial), weights from each vertex's nearest volume, smoothed. The hard
bits are rigid parts on their bones (RIGID): carapace shell, shoulder plates, eyes, mandibles, antennae, forearm
and shin spikes, hand and foot claws, wrist and ankle bands. Colours: kiln step 4, the sheet's own palette
(PALETTE, sampled by tools in the task); roles as the scripted thri-kreen (chitin skin, plates minor, bands and eyes
metal), and the abdomen's segments alternate chitin / plate along its axis as the sheet's bands do.
"""
import json, math, os, sys, time

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import intersect_point_line

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_dd = sys.argv.index('--') if '--' in sys.argv else len(sys.argv)
ARGV = sys.argv[_dd + 1:]
if len(ARGV) < 2 or ARGV[0] not in ('build', 'render', 'slide'):
    sys.exit(__doc__)
MODE, OUT = ARGV[0], os.path.abspath(ARGV[1])
FIGURE = ARGV[2] if MODE == 'slide' and len(ARGV) > 2 else 'sheetkreen'
sys.argv = sys.argv[:_dd + 1] + [OUT] + (ARGV[2:] if MODE == 'render' else [])
import render_sprites as rs                                    # noqa: E402

S = 1.79 / 843


def P(fx, sx, row):
    """A point read off the cut-outs: front-view x, side-view x, row (both views share rows)."""
    return ((fx - 512) * S, (sx - 505) * S, (969 - row) * S)


def M(p, sgn):
    """Mirror a left-side point (+X) to side sgn."""
    return (p[0] * sgn, p[1], p[2])


# ---- measured landmarks (left side, +X; mirrored for the right) -------------------------------------------------
HIP = P(570, 510, 470)
KNEE = P(622, 430, 652)
HOCK = P(618, 575, 760)
ANKLE = P(640, 545, 862)
TOE = P(660, 430, 948)
HEEL = P(632, 610, 935)
SHOULDER = P(622, 515, 278)
ELBOW = P(688, 488, 348)
WRIST = P(744, 418, 432)
HAND_TIP = P(762, 398, 548)
SHOULDER2 = P(585, 505, 322)
ELBOW2 = P(640, 470, 402)
WRIST2 = P(664, 495, 487)
HAND2_TIP = P(668, 500, 590)
NECK_BASE = P(512, 480, 232)
HEAD_TOP = P(512, 455, 127)
ABD_ROOT = P(512, 560, 448)
ABD_TIP = P(512, 740, 690)

# bone: (head, tail, parent) -- THRI_BONES' names
_hips = (0.0, 0.03, 0.99)
_chest = (0.0, 0.055, 1.56)
SHEET_BONES = {
    'hips': (_hips, (0.0, 0.03, 1.12), None),
    'spine': ((0.0, 0.03, 1.12), _chest, 'hips'),
    'head': (NECK_BASE, (0.0, HEAD_TOP[1] - 0.06, HEAD_TOP[2]), 'spine'),
    'abdomen': (ABD_ROOT, ABD_TIP, 'hips'),
}
for s, g in (('L', 1), ('R', -1)):
    SHEET_BONES.update({
        f'upper_arm.{s}': (M(SHOULDER, g), M(ELBOW, g), 'spine'),
        f'forearm.{s}': (M(ELBOW, g), M(WRIST, g), f'upper_arm.{s}'),
        f'upper_arm2.{s}': (M(SHOULDER2, g), M(ELBOW2, g), 'spine'),
        f'forearm2.{s}': (M(ELBOW2, g), M(WRIST2, g), f'upper_arm2.{s}'),
        f'thigh.{s}': (M(HIP, g), M(KNEE, g), 'hips'),
        f'shin.{s}': (M(KNEE, g), M(ANKLE, g), f'thigh.{s}'),
        # straight forward (-Y) like the mannequin's foot: Blender flips a -Y bone's X axis, and the walk's foot
        # key (psi + thigh + shin, +X lifts the toes) relies on it; a foot sloping to the toe pitched the wrong way
        f'foot.{s}': (M(ANKLE, g), M((ANKLE[0], ANKLE[1] - 0.2, ANKLE[2]), g), f'shin.{s}'),
    })
# the walk's leg (render_sprites.LEG): hip joint height, the sole's x, thigh and shin as (y, z), sole relative to Q
SHEET_LEG = {'hip': HIP[2], 'foot_x': ANKLE[0],
             'thigh': (KNEE[1] - HIP[1], KNEE[2] - HIP[2]),
             'shin': (ANKLE[1] - KNEE[1], ANKLE[2] - KNEE[2]),
             'sole': {'heel': (HEEL[1] - ANKLE[1], -ANKLE[2]), 'toe': (TOE[1] - ANKLE[1], -ANKLE[2])}}

# ---- colours (kiln step 4: the sheet's own palette, linear). Sampled 10th / 50th / 90th luminance percentiles of
# the cut-outs (2026-12-18): chitin (front thorax) mid 0.112 0.031 0.014, light 0.539 0.195 0.041; plate (back
# shell, lit) mid 0.456 0.147 0.038; abdomen bands mid 0.074 0.017 0.007, light 0.402 0.095 0.026; metal band mid
# 0.25 0.205 0.15, light 0.644 0.591 0.479; eye mid 0.026 0.078 0.279, light 0.242 0.386 0.658. The painting's
# mid tones carry its painted shading, so the base colours sit between mid and light (the render adds its own).
PALETTE = {'chitin': (0.33, 0.11, 0.03), 'plate': (0.26, 0.075, 0.02), 'band': (0.42, 0.37, 0.30),
           'eye': (0.05, 0.12, 0.40)}


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def volumes():
    """The skin: (bone, kind, data, material key). kind 'ell': (centre, radii, rot deg); 'cap': (a, b, r);
    'abd': the abdomen, an ellipsoid whose surface alternates chitin / plate along its axis."""
    v = [('spine', 'ell', (P(512, 535, 292), (0.20, 0.15, 0.17), (8, 0, 0)), 'chitin'),        # thorax barrel
         ('spine', 'ell', (P(512, 470, 268), (0.15, 0.06, 0.12), (0, 0, 0)), 'chitin'),         # chest plates
         ('spine', 'ell', (P(512, 508, 352), (0.13, 0.11, 0.08), (0, 0, 0)), 'chitin'),         # lower ribs
         ('spine', 'cap', (P(512, 505, 380), P(512, 508, 420), 0.075), 'chitin'),              # waist
         ('hips', 'ell', (P(512, 525, 470), (0.165, 0.12, 0.10), (0, 0, 0)), 'plate'),         # pelvis plate
         ('head', 'cap', (NECK_BASE, P(512, 455, 205), 0.05), 'chitin'),                       # neck
         ('head', 'ell', (P(512, 412, 195), (0.125, 0.135, 0.105), (-35, 0, 0)), 'chitin'),    # head capsule
         ('head', 'ell', (P(512, 430, 172), (0.17, 0.08, 0.06), (-20, 0, 0)), 'chitin'),      # brow flare (front: widest at the eyes)
         ('head', 'ell', (P(512, 375, 238), (0.05, 0.07, 0.04), (-50, 0, 0)), 'chitin'),       # face plates
         ('abdomen', 'abd', (lerp(ABD_ROOT, ABD_TIP, 0.47), (0.15, 0.14, 0.33), (36, 0, 0)), 'chitin')]
    for s, g in (('L', 1), ('R', -1)):
        v += [(f'upper_arm.{s}', 'cap', (M(SHOULDER, g), M(ELBOW, g), 0.053), 'chitin'),
              (f'upper_arm.{s}', 'ell', (M(ELBOW, g), (0.04, 0.04, 0.04), (0, 0, 0)), 'plate'),       # elbow knob
              (f'forearm.{s}', 'cap', (M(ELBOW, g), M(WRIST, g), 0.047), 'chitin'),
              (f'forearm.{s}', 'ell', (lerp(M(WRIST, g), M(HAND_TIP, g), 0.25), (0.055, 0.045, 0.065), (0, 0, 0)), 'chitin'),  # palm
              (f'upper_arm2.{s}', 'cap', (M(SHOULDER2, g), M(ELBOW2, g), 0.040), 'chitin'),
              (f'upper_arm2.{s}', 'ell', (M(ELBOW2, g), (0.032, 0.032, 0.032), (0, 0, 0)), 'plate'),
              (f'forearm2.{s}', 'cap', (M(ELBOW2, g), M(WRIST2, g), 0.036), 'chitin'),
              (f'forearm2.{s}', 'ell', (lerp(M(WRIST2, g), M(HAND2_TIP, g), 0.25), (0.045, 0.04, 0.055), (0, 0, 0)), 'chitin'),
              (f'thigh.{s}', 'cap', (M(HIP, g), M(KNEE, g), 0.080), 'chitin'),
              (f'thigh.{s}', 'ell', (M(KNEE, g), (0.052, 0.05, 0.05), (0, 0, 0)), 'plate'),           # knee cap
              (f'shin.{s}', 'cap', (M(KNEE, g), M(HOCK, g), 0.066), 'chitin'),
              (f'shin.{s}', 'ell', (M(HOCK, g), (0.042, 0.042, 0.042), (0, 0, 0)), 'plate'),           # hock
              (f'shin.{s}', 'cap', (M(HOCK, g), M(ANKLE, g), 0.052), 'chitin'),
              (f'foot.{s}', 'cap', (M(ANKLE, g), lerp(M(ANKLE, g), M(TOE, g), 0.6), 0.05), 'chitin')]
    return v


def cone(bone, a, b, r1, r2, mat):
    return (bone, 'cone', (r1, r2), (tuple(a), tuple(b)), mat)


def rigid_parts(mats):
    """Hard parts on their bones, in render_sprites' part form."""
    ch, pl, bd, ey = mats['chitin'], mats['plate'], mats['band'], mats['eye']
    parts = [
        # carapace: the back shell from the nape over the thorax, and its rim
        ('spine', 'sphere', (0.215, 0.13, 0.26), P(512, 580, 262), pl, (-12, 0, 0)),
        ('spine', 'sphere', (0.17, 0.05, 0.06), P(512, 470, 222), pl, (0, 0, 0)),             # collar plate
    ]
    for s, g in (('L', 1), ('R', -1)):
        x = g
        parts += [
            # shoulder plates (pauldrons) over the upper arm roots
            (f'upper_arm.{s}', 'sphere', (0.085, 0.075, 0.07), M(P(628, 512, 250), g), pl, (0, 0, 0)),
            # eyes: big blue compound eyes on the head's sides
            ('head', 'sphere', (0.05, 0.066, 0.062), M(P(560, 405, 184), g), ey, (-20, 0, 0)),
            # mandibles
            cone('head', M(P(530, 360, 250), g), M(P(519, 350, 276), g), 0.018, 0.004, pl),
            # antennae, two segments
            cone('head', M(P(535, 425, 150), g), M(P(570, 360, 95), g), 0.009, 0.006, pl),
            cone('head', M(P(570, 360, 95), g), M(P(610, 285, 57), g), 0.006, 0.003, pl),
            # wrist and ankle bands (metal)
            cone(f'forearm.{s}', lerp(M(ELBOW, g), M(WRIST, g), 0.86), lerp(M(ELBOW, g), M(WRIST, g), 1.0), 0.047,
                 0.047, bd),
            cone(f'forearm2.{s}', lerp(M(ELBOW2, g), M(WRIST2, g), 0.84), lerp(M(ELBOW2, g), M(WRIST2, g), 1.0),
                 0.038, 0.038, bd),
            cone(f'shin.{s}', lerp(M(HOCK, g), M(ANKLE, g), 0.72), lerp(M(HOCK, g), M(ANKLE, g), 0.9), 0.052, 0.052,
                 bd),
        ]
        # forearm spikes: three along the outer edge of each upper-pair forearm, two on each shin (back edge)
        for t in (0.25, 0.5, 0.72):
            base = lerp(M(ELBOW, g), M(WRIST, g), t)
            tip = (base[0] + 0.06 * x, base[1] + 0.01, base[2] + 0.05)
            parts.append(cone(f'forearm.{s}', base, tip, 0.016, 0.002, pl))
        for t in (0.3, 0.6):
            base = lerp(M(KNEE, g), M(HOCK, g), t)
            parts.append(cone(f'shin.{s}', base, (base[0], base[1] + 0.06, base[2] + 0.04), 0.014, 0.002, pl))
        parts.append(cone(f'upper_arm.{s}', M(P(640, 505, 300), g), M(P(668, 515, 262), g), 0.014, 0.002, pl))
        # hands: three long claws from each palm, two on the lower pair
        for (w, a, b) in ((M(WRIST, g), M(HAND_TIP, g), f'forearm.{s}'), (M(WRIST2, g), M(HAND2_TIP, g),
                                                                           f'forearm2.{s}')):
            n = 3 if b.startswith('forearm.') else 2
            for k in range(n):
                off = (k - (n - 1) / 2) * 0.028
                parts.append(cone(b, (w[0] + off, w[1] - 0.01, w[2] - 0.06),
                                  (a[0] + off * 1.6, a[1] - 0.03 + 0.02 * abs(off) / 0.028, a[2]), 0.02, 0.003,
                                  pl))
        # feet: three toe claws forward, spread, and a heel spur
        mid = lerp(M(ANKLE, g), M(TOE, g), 0.45)
        for dx in (-0.06, 0.0, 0.06):
            parts.append(cone(f'foot.{s}', mid, (TOE[0] * x + dx, TOE[1] - (0.0 if dx else 0.03), 0.01), 0.028,
                              0.003, pl))
        parts.append(cone(f'foot.{s}', M(ANKLE, g), (HEEL[0] * x, HEEL[1] + 0.03, 0.02), 0.03, 0.003, pl))
    return parts


# ---- skin -------------------------------------------------------------------------------------------------------
RES, FACES, SMOOTH, STIFF = 0.008, 7000, 3, 6.0
PLATE_MARGIN, STRIPES = 0.006, 7          # stripes: abdomen segments
SPREAD = {'upper_arm': 12, 'upper_arm2': 6}   # arms a little further out while the skin is built (no fusing)
STATS = {}
MATS = {}


def mats():
    if not MATS:
        for k, rgb in PALETTE.items():
            role = {'chitin': 'skin', 'plate': 'minor', 'band': 'metal', 'eye': 'metal'}[k]
            MATS[k] = rs.material(k, rgb, role, {'eye': 0.15, 'band': 0.3}.get(k, 0.45))
    return MATS


def _factor(kind):
    mb = bpy.data.metaballs.new('cal')
    mb.resolution = mb.render_resolution = 0.02
    mb.threshold = 0.6
    e = mb.elements.new(type=kind)
    e.co, e.radius, e.stiffness = (0, 0, 0), 1.0, STIFF
    if kind == 'CAPSULE':
        e.size_x = 0.0
    else:                                         # a new ellipsoid's size defaults to (1.2, 0.8, 1.0)
        e.size_x = e.size_y = e.size_z = 1.0
    o = bpy.data.objects.new('cal', mb)
    bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    k = max(v.co.length for v in me.vertices)
    bpy.data.objects.remove(o)
    bpy.data.metaballs.remove(mb)
    return k


def pose_spread(arm):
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


def make_skin(arm):
    t0 = time.time()
    k_ell, k_cap = _factor('ELLIPSOID'), _factor('CAPSULE')
    pose_spread(arm)
    mw, mwi = arm.matrix_world, arm.matrix_world.inverted()
    D = {pb.name: mw @ pb.matrix @ pb.bone.matrix_local.inverted() @ mwi for pb in arm.pose.bones}
    mb = bpy.data.metaballs.new('MB_SheetKreen')
    mb.resolution = mb.render_resolution = RES
    mb.threshold = 0.6
    vols = []
    for bone, kind, data, mk in volumes():
        T = D[bone]
        if kind in ('ell', 'abd'):
            c, radii, rot = data
            q = T.to_quaternion() @ Euler([math.radians(a) for a in rot]).to_quaternion()
            c = T @ Vector(c)
            e = mb.elements.new(type='ELLIPSOID')
            e.co, e.radius, e.stiffness = c, 1.0 / k_ell, STIFF
            e.size_x, e.size_y, e.size_z = radii
            e.rotation = q
            vols.append((bone, mk, kind, (c, q.to_matrix().inverted(), Vector(radii))))
        else:
            a, b, r = Vector(data[0]), Vector(data[1]), data[2]
            a, b = T @ a, T @ b
            e = mb.elements.new(type='CAPSULE')
            e.co, e.radius, e.stiffness = (a + b) / 2, r / k_cap, STIFF
            e.size_x = (b - a).length / 2
            e.rotation = Vector((1, 0, 0)).rotation_difference(b - a)
            vols.append((bone, mk, 'cap', (a, b, r)))
    mobj = bpy.data.objects.new('MB_SheetKreen', mb)
    bpy.context.scene.collection.objects.link(mobj)
    me = bpy.data.meshes.new_from_object(mobj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(mobj)
    bpy.data.metaballs.remove(mb)
    skin = bpy.data.objects.new('SK_SheetKreen_Body', me)
    bpy.context.scene.collection.objects.link(skin)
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
    skin.data.transform(Matrix.Scale(10, 4))      # QuadriFlow cancels at metre scale in 5.3 (sprite3d-kiln-trial)
    res = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=FACES, use_mesh_symmetry=True, seed=0)
    skin.data.transform(Matrix.Scale(0.1, 4))
    STATS['quadriflow'] = f'{sorted(res)} -> {len(skin.data.polygons)} faces'
    me = skin.data

    def dist(p, v):
        kind, d = v[2], v[3]
        if kind in ('ell', 'abd'):
            c, rinv, sz = d
            q = rinv @ (p - c)
            return (Vector((q.x / sz.x, q.y / sz.y, q.z / sz.z)).length - 1.0) * min(sz)
        a, b, r = d
        _, t = intersect_point_line(p, a, b)
        t = max(0.0, min(1.0, t))
        return (p - a.lerp(b, t)).length - r

    def stripe(p, v):                             # the abdomen's segments: chitin / plate along its long axis
        c, rinv, sz = v[3]
        t = (rinv @ (p - c)).z / sz.z             # -1 (root) .. 1 (tip)
        return 'plate' if int((t + 1) / 2 * STRIPES) % 2 else 'chitin'
    near, mk_of = [], []
    for vt in me.vertices:
        ds = sorted(((dist(vt.co, v), v) for v in vols), key=lambda t: t[0])
        best = ds[0][1]
        mk = stripe(vt.co, best) if best[2] == 'abd' else best[1]
        if mk == 'plate' and best[2] != 'abd':
            dc = next((d for d, v in ds if v[1] != 'plate'), None)
            if dc is not None and dc - ds[0][0] < PLATE_MARGIN:
                mk = 'chitin'
        near.append(best)
        mk_of.append(mk)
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
    for i, w in enumerate(W):
        top = sorted(w.items(), key=lambda kv: -kv[1])[:2]
        s = sum(x for _, x in top)
        W[i] = {bn: x / s for bn, x in top}
    for i, vt in enumerate(me.vertices):          # back to the rig's rest pose (inverse linear blend skinning)
        T = Matrix([[0.0] * 4 for _ in range(4)])
        for bn, x in W[i].items():
            T += D[bn] * x
        vt.co = T.inverted() @ vt.co
    me.update()
    bones = sorted({n[0] for n in near})
    for bn in bones:
        skin.vertex_groups.new(name=bn)
    for i, w in enumerate(W):
        for bn, x in w.items():
            skin.vertex_groups[bn].add([i], x, 'REPLACE')
    order = ['chitin', 'plate']
    for k in order:
        me.materials.append(mats()[k])
    for p in me.polygons:
        votes = [mk_of[i] for i in p.vertices]
        p.material_index = order.index(max(set(votes), key=votes.count))
        p.use_smooth = True
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    skin.parent = arm
    skin.matrix_parent_inverse = arm.matrix_world.inverted()
    skin.modifiers.new('Armature', 'ARMATURE').object = arm
    STATS.update(faces=len(me.polygons), verts=len(me.vertices), bones=len(bones),
                 verts_per_bone=round(len(me.vertices) / len(bones), 1), volumes=len(vols),
                 skin_s=round(time.time() - t0, 1))
    return skin


rs.FIGURES['sheetkreen'] = (SHEET_BONES, lambda: rigid_parts(mats()), rs.thrikreen_pose)
_build_figure = rs.build_figure


def build_figure(parts_too=True, figure='mannequin'):
    facing, arm = _build_figure(parts_too, figure)
    if figure == 'sheetkreen' and parts_too:
        make_skin(arm)
    return facing, arm


rs.build_figure = build_figure


def slide():
    """Key the walk on the sheet figure and measure, for each stance frame pair, the drift of each foot's lowest
    point (skin, claws and spur on the foot bone) against the walk speed v: the ground moves back v per frame, so a
    planted point must too. FIGURE thrikreen measures the scripted figure the same way, as a baseline."""
    if FIGURE == 'sheetkreen':
        rs.LEG = SHEET_LEG
    rs.SEQS = {'walk': rs.SEQS['walk']}                # alone: the two-handed ones need their weapon
    rs.DERIVE = rs.FIGURES[FIGURE][2]
    _, arm = build_figure(figure=FIGURE)
    start = rs.animate(arm)['walk']
    n = rs.SEQS['walk']
    v = rs.WALK_PX_PER_TICK * rs.STRETCH / rs.PPM
    skin = bpy.data.objects.get('SK_SheetKreen_Body')
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    groups = {s: [(skin, vt.index) for vt in skin.data.vertices for g in vt.groups
                  if skin.vertex_groups[g.group].name == f'foot.{s}' and g.weight > 0.5] if skin else []
              for s in 'LR'}
    for o in sc.objects:                              # the claws and spur on the foot bone touch the ground
        if o.type == 'MESH' and o.parent_type == 'BONE' and o.parent_bone in ('foot.L', 'foot.R'):
            groups[o.parent_bone[-1]] += [(o, i) for i in range(len(o.data.vertices))]
    objs = {o for g in groups.values() for o, _ in g}
    frames = []
    for k in range(n + 1):
        sc.frame_set(start + k)
        pts = {}
        for o in objs:
            me = o.evaluated_get(dg).to_mesh()
            pts[o] = [o.matrix_world @ vt.co for vt in me.vertices]
            o.evaluated_get(dg).to_mesh_clear()
        frames.append(pts)
    rows, slips = [], []
    for s, idx in groups.items():
        floor = min(frames[k][o][i].z for k in range(n + 1) for o, i in idx)
        for k in range(n):
            o, i = min(idx, key=lambda oi: frames[k][oi[0]][oi[1]].z)
            a, b = frames[k][o][i], frames[k + 1][o][i]
            if a.z < floor + 0.04 and b.z < floor + 0.04:  # planted in both frames (the claws roll the contact ±2 cm)
                slip = math.hypot(b.y - a.y - v, b.x - a.x)
                slips.append(slip)
                rows.append({'foot': s, 'floor': round(floor, 3), 'frame': k, 'z': round(a.z, 4), 'dy': round(b.y - a.y, 4),
                             'slip_mm': round(slip * 1000, 1)})
    low_z = {s: [round(min(frames[k][o][i].z for o, i in idx), 3) for k in range(n + 1)] for s, idx in groups.items()}
    res = {'low_z': low_z, 'v_m_per_frame': round(v, 4), 'pairs': len(rows), 'max_slip_mm': round(max(slips) * 1000, 1),
           'mean_slip_mm': round(sum(slips) / len(slips) * 1000, 1), 'rows': rows}
    json.dump(res, open(os.path.join(OUT, f'slide_{FIGURE}.json'), 'w'), indent=1)
    print('SLIDE', json.dumps({k: res[k] for k in res if k != 'rows'}))


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    if MODE == 'build':
        build_figure(figure='sheetkreen')
        print('SCENE', len(bpy.context.scene.objects), 'objects')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'SK_SheetKreen.blend'))
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'SK_SheetKreen.glb'), export_format='GLB',
                                  export_apply=False)
        info = {'figure': STATS, 'rigid_parts': len(rigid_parts(mats())), 'leg': SHEET_LEG,
                'build_s': round(time.time() - t0, 1), 'blender': bpy.app.version_string}
        json.dump(info, open(os.path.join(OUT, 'SK_SheetKreen_stats.json'), 'w'), indent=1)
        print('SHEETKREEN', json.dumps(info))
    elif MODE == 'slide':
        slide()
    else:
        if rs.BODY == 'sheetkreen':
            rs.LEG = SHEET_LEG
        rs.main()
        if STATS:
            json.dump(STATS, open(os.path.join(OUT, 'kiln_figure.json'), 'w'), indent=1)


main()
