"""Render a rigged humanoid as IE creature-animation frames, headless.

usage: blender.exe --background --factory-startup --python tools/blender/render_sprites.py -- <out dir> [--size N]
                   [--elev DEG] [--ppm PX] [--seq name,...] [--body mannequin|mpfb]

--body mannequin (default): primitive body parts parented to a simple armature. --body mpfb: a MakeHuman body
from the MPFB extension (installed in the user's Blender: `blender --online-mode --command extension install
--sync --enable mpfb`), male and muscular, with its default rig; the mannequin's key poses are retargeted onto it
(class Retarget) and a tunic, belt and boots are painted onto body regions (no clothes asset pack needed).
Each sequence is keyed on its own stretch of the timeline, and every sequence is rendered in the 8 IE
directions with an orthographic camera and a transparent background:
  <out dir>/<seq>_d<dir>_<frame>.png   d 0 S, 1 SW, 2 W, 3 NW, 4 N, 5 NE, 6 E, 7 SE (IE orient / 2)
  <out dir>/<seq>_d<dir>_<frame>_id.png  the role pass: each material flat in its clown-colour role's ID colour
  <out dir>/frames.json                sequences, frame counts, the feet's pixel position (the BAM centre), roles
The camera looks from the south (screen down = world -Y), tilted --elev degrees below the horizon; --ppm is
pixels per metre in the image plane, so a 1.8 m figure is about 1.8 * ppm * cos(elev) px tall plus its foot.
"""
import json, math, os, sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.abspath('build/sprite3d/frames')


def opt(name, default, cast=float):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


SIZE = opt('--size', 256, int)          # square render, px: a body lying down needs about 110 px beside the feet
# DS1's own view (measured on D1RG02, 2026-12-03, sprite3d-camera-angle): square 16 px tiles and
# horizontal cliff edges with only south faces showing, so the camera looks straight from the south
# along the world grid (not the IE diagonal); the painted stone rings on the ground are ellipses of
# about 0.77 height/width (255x195 and 195x155 area px), sin(elev) = 0.77, so about 50 degrees down.
ELEV = opt('--elev', 50.0)              # camera tilt below the horizon, degrees
# 68 px/m keeps a 1.8 m figure at 1.8 * 68 * cos(50) = 79 px, the DS human PC's 78 px (3x upscaled)
PPM = opt('--ppm', 68.0)                # px per metre in the image plane
ONLY = set(opt('--seq', '', str).split(',')) - {''}
BODY = opt('--body', 'mannequin', str)

# mannequin bone -> MPFB default-rig bone; MPFB splits each limb in two (01 parent of 02): the 01 bone moves it
MPFB_BONES = {'hips': 'root', 'spine': 'spine03', 'head': 'head',
              'upper_arm.L': 'upperarm01.L', 'forearm.L': 'lowerarm01.L', 'upper_arm.R': 'upperarm01.R',
              'forearm.R': 'lowerarm01.R', 'thigh.L': 'upperleg01.L', 'shin.L': 'lowerleg01.L',
              'thigh.R': 'upperleg01.R', 'shin.R': 'lowerleg01.R'}
# MPFB's rest pose holds the arms about 41 degrees out: each key pose starts from arms hanging this way
MPFB_ARM_DOWN = {'upperarm01.L': (0.16, 0.0, -1.0), 'upperarm01.R': (-0.16, 0.0, -1.0)}
MPFB_MACRO = {'gender': 1.0, 'muscle': 0.8, 'weight': 0.55, 'height': 0.6}

# sequence: frame count (15 fps, as GemRB plays creature animations by default)
SEQS = {'stand': 8, 'walk': 8, 'attack': 10, 'cast': 10, 'hit': 5, 'die': 10}
SPAN = 100                               # timeline frames reserved per sequence

# bone: (head, tail, parent); the figure faces -Y, its left is +X
BONES = {
    'hips': ((0, 0, 0.95), (0, 0, 1.05), None),
    'spine': ((0, 0, 1.05), (0, 0, 1.45), 'hips'),
    'head': ((0, 0, 1.50), (0, 0, 1.78), 'spine'),
    'upper_arm.L': ((0.21, 0, 1.43), (0.21, 0, 1.15), 'spine'),
    'forearm.L': ((0.21, 0, 1.15), (0.21, 0, 0.90), 'upper_arm.L'),
    'upper_arm.R': ((-0.21, 0, 1.43), (-0.21, 0, 1.15), 'spine'),
    'forearm.R': ((-0.21, 0, 1.15), (-0.21, 0, 0.90), 'upper_arm.R'),
    'thigh.L': ((0.10, 0, 0.95), (0.10, 0, 0.52), 'hips'),
    'shin.L': ((0.10, 0, 0.52), (0.10, 0, 0.0), 'thigh.L'),
    'thigh.R': ((-0.10, 0, 0.95), (-0.10, 0, 0.52), 'hips'),
    'shin.R': ((-0.10, 0, 0.52), (-0.10, 0, 0.0), 'thigh.R'),
}


# IE clown-colour roles in palette order (CharAnimations SetupPaperdollColours); the role pass draws each
# material flat in its role's colour here, and sprite3d.py maps every pixel to that role's 12-entry range
ROLES = ('metal', 'minor', 'major', 'skin', 'leather', 'armor', 'hair')
ROLE_RGB = ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1))


def material(name, rgb, role):
    """A lit material (the Principled base colour) whose viewport colour is its role's ID colour, which the
    Workbench role pass draws."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*ROLE_RGB[ROLES.index(role)], 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*rgb, 1)
        bsdf.inputs['Roughness'].default_value = 0.8
    return m


def build_figure(parts_too=True):
    """The mannequin: an armature under the 'facing' empty, plus its body parts unless parts_too is False (then the
    armature only supplies rest axes for Retarget and is hidden)."""
    global FALL
    # fall (world axes: the death fall, the walk bob) > facing (the IE direction) > the rig
    FALL = bpy.data.objects.new('fall', None)
    bpy.context.scene.collection.objects.link(FALL)
    facing = bpy.data.objects.new('facing', None)
    bpy.context.scene.collection.objects.link(facing)
    facing.parent = FALL
    arm_data = bpy.data.armatures.new('rig')
    arm = bpy.data.objects.new('rig', arm_data)
    bpy.context.scene.collection.objects.link(arm)
    arm.parent = facing
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (h, t, p) in BONES.items():
        b = arm_data.edit_bones.new(name)
        b.head, b.tail = h, t
        if p:
            b.parent = arm_data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
    if not parts_too:
        arm.hide_render = True
        return facing, arm

    skin, cloth, leather, metal = (material('skin', (0.55, 0.32, 0.2), 'skin'),
                                   material('cloth', (0.45, 0.3, 0.12), 'major'),
                                   material('leather', (0.25, 0.15, 0.08), 'leather'),
                                   material('metal', (0.6, 0.6, 0.62), 'metal'))
    # part: (bone, primitive, size, centre in world, material)
    parts = [
        ('hips', 'cube', (0.36, 0.2, 0.22), (0, 0, 0.98), cloth),
        ('spine', 'cube', (0.40, 0.22, 0.44), (0, 0, 1.25), cloth),
        ('head', 'sphere', (0.13, 0.13, 0.15), (0, 0, 1.63), skin),
        ('upper_arm.L', 'cyl', (0.06, 0.06, 0.30), (0.21, 0, 1.29), skin),
        ('forearm.L', 'cyl', (0.05, 0.05, 0.27), (0.21, 0, 1.02), skin),
        ('upper_arm.R', 'cyl', (0.06, 0.06, 0.30), (-0.21, 0, 1.29), skin),
        ('forearm.R', 'cyl', (0.05, 0.05, 0.27), (-0.21, 0, 1.02), skin),
        ('thigh.L', 'cyl', (0.075, 0.075, 0.44), (0.10, 0, 0.73), leather),
        ('shin.L', 'cyl', (0.06, 0.06, 0.52), (0.10, 0, 0.26), skin),
        ('thigh.R', 'cyl', (0.075, 0.075, 0.44), (-0.10, 0, 0.73), leather),
        ('shin.R', 'cyl', (0.06, 0.06, 0.52), (-0.10, 0, 0.26), skin),
        ('forearm.R', 'cube', (0.04, 0.70, 0.05), (-0.21, -0.33, 0.88), metal),   # sword, pointing forward
    ]
    bpy.context.view_layer.update()
    for bone, kind, size, centre, mat in parts:
        if kind == 'cube':
            bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
        elif kind == 'sphere':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=centre, segments=16, ring_count=8)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=12, location=centre)
        o = bpy.context.active_object
        o.scale = size
        o.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        bpy.context.view_layer.update()
        world = o.matrix_world.copy()
        pb = arm.pose.bones[bone]
        tail = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
        o.parent = arm
        o.parent_type = 'BONE'
        o.parent_bone = bone
        o.matrix_parent_inverse = tail.inverted()
        o.matrix_world = world
    return facing, arm


def build_mpfb(facing):
    """A MakeHuman body with MPFB's default rig under facing; returns the rig."""
    import addon_utils
    from importlib import import_module
    mod = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith('.mpfb')), None)
    if not mod:
        sys.exit('MPFB is not installed in this Blender (see the module docstring)')
    addon_utils.enable(mod, default_set=True)
    HS = import_module(mod + '.services.humanservice').HumanService
    TS = import_module(mod + '.services.targetservice').TargetService
    macro = TS.get_default_macro_info_dict()
    for k, v in MPFB_MACRO.items():
        if k in macro:
            macro[k] = v
    body = HS.create_human(macro_detail_dict=macro)
    rig = HS.add_builtin_rig(body, 'default')
    rig.parent = facing
    # clothing painted on by region (rest pose, metres; the arms hang out sideways there, so |x| picks the torso)
    mats = (material('skin', (0.55, 0.32, 0.2), 'skin'), material('cloth', (0.62, 0.42, 0.16), 'major'),
            material('leather', (0.22, 0.12, 0.06), 'leather'), material('hair', (0.12, 0.08, 0.05), 'hair'))
    base = len(body.data.materials)                   # MPFB may already have given the body a material
    for m in mats:
        body.data.materials.append(m)
    mw = body.matrix_world
    top = max((mw @ v.co).z for v in body.data.vertices)
    for p in body.data.polygons:
        c = mw @ p.center
        torso = abs(c.x) < 0.22
        if torso and 0.90 < c.z < 0.97:
            k = 2                                     # belt
        elif torso and 0.72 < c.z < 1.42:
            k = 1                                     # tunic down to mid-thigh
        elif c.z < 0.30:
            k = 2                                     # boots
        elif c.z > top - 0.07 or (c.z > top - 0.17 and c.y > 0.0):
            k = 3                                     # short hair: the crown and the back of the head (face is -Y)
        else:
            k = 0
        p.material_index = base + k
    body.data.update()
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.shade_smooth()
    # a sword in the right hand, pointing forward
    bpy.context.view_layer.update()
    wrist = rig.matrix_world @ rig.data.bones['wrist.R'].head_local
    bpy.ops.mesh.primitive_cube_add(size=1, location=wrist + Vector((0, -0.36, 0)))
    sword = bpy.context.active_object
    sword.scale = (0.035, 0.72, 0.05)
    sword.data.materials.append(material('metal', (0.6, 0.6, 0.62), 'metal'))
    bpy.context.view_layer.update()
    world = sword.matrix_world.copy()
    pb = rig.pose.bones['wrist.R']
    tail = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    sword.parent, sword.parent_type, sword.parent_bone = rig, 'BONE', 'wrist.R'
    sword.matrix_parent_inverse = tail.inverted()
    sword.matrix_world = world
    return rig


class Retarget:
    """Plays the mannequin's key poses on another rig. A mannequin bone's local rotation E is turned into the same
    rotation in armature rest axes, R = Ms E Ms^-1, and given to the mapped bone as Md^-1 R B Md, where Ms and Md
    are the two bones' rest orientations and B a fixed rest correction (MPFB_ARM_DOWN). Both rigs face -Y with
    their left at +X, and a rotation is relative to the parent in both, so a pose reads the same on either."""

    def __init__(self, src, dst, mapping, rest_dirs):
        self.src, self.dst, self.mapping = src, dst, mapping
        self.ms = {n: src.data.bones[n].matrix_local.to_3x3() for n in mapping}
        self.md = {d: dst.data.bones[d].matrix_local.to_3x3() for d in mapping.values()}
        self.base = {}
        for d, want in rest_dirs.items():
            b = dst.data.bones[d]
            self.base[d] = (b.tail_local - b.head_local).normalized().rotation_difference(
                Vector(want).normalized()).to_matrix()
        for d in mapping.values():
            dst.pose.bones[d].rotation_mode = 'QUATERNION'

    def key(self, frame, rot, obj_rot, obj_z):
        from mathutils import Euler
        for s, d in self.mapping.items():
            e = Euler([math.radians(a) for a in rot.get(s, (0, 0, 0))], 'XYZ').to_matrix()
            r = self.ms[s] @ e @ self.ms[s].inverted()
            if d in self.base:
                r = r @ self.base[d]
            pb = self.dst.pose.bones[d]
            pb.rotation_quaternion = (self.md[d].inverted() @ r @ self.md[d]).to_quaternion()
            pb.keyframe_insert('rotation_quaternion', frame=frame)
        key_object(self.dst, frame, obj_rot, obj_z)


TARGET = None      # a Retarget when the mannequin's poses drive another rig
FALL = None        # the empty above 'facing' (build_figure)


def key_object(_rig, frame, obj_rot, obj_z):
    """The whole-figure motion goes on FALL, in world axes, so it looks the same from every IE direction: a death
    fall about world Y lies across the screen whichever way the figure faced (a fall in the figure's own axes lies
    along the view axis for some directions and then reads as standing with raised arms)."""
    FALL.rotation_euler = [math.radians(a) for a in obj_rot]
    FALL.location = (0, 0, obj_z)
    FALL.keyframe_insert('rotation_euler', frame=frame)
    FALL.keyframe_insert('location', frame=frame)


def key_pose(arm, frame, rot=None, obj_rot=(0, 0, 0), obj_z=0.0):
    """Key every bone (unlisted ones at rest) and the rig object at a frame; rot: bone -> (x, y, z) degrees.
    Positive X swings a limb backward (the figure faces -Y), negative forward."""
    rot = rot or {}
    if TARGET:
        TARGET.key(frame, rot, obj_rot, obj_z)
        return
    for pb in arm.pose.bones:
        pb.rotation_euler = [math.radians(a) for a in rot.get(pb.name, (0, 0, 0))]
        pb.keyframe_insert('rotation_euler', frame=frame)
    key_object(arm, frame, obj_rot, obj_z)


def animate(arm):
    """Key each sequence; returns {seq: first timeline frame}. Loops key their last+1 frame = first."""
    start = {}
    for i, (seq, n) in enumerate(SEQS.items()):
        f0 = 1 + i * SPAN
        start[seq] = f0
        if seq == 'stand':
            for k in range(0, n + 1, n // 2):
                b = 2 if k == n // 2 else 0       # breathing: a slight lean and arm sway
                key_pose(arm, f0 + k, {'spine': (b, 0, 0), 'upper_arm.L': (0, 0, 4 + b),
                                       'upper_arm.R': (0, 0, -4 - b), 'forearm.R': (-20, 0, 0)})
        elif seq == 'walk':
            for k in range(0, n + 1, 2):
                s = math.sin(2 * math.pi * k / n)
                key_pose(arm, f0 + k, {
                    'thigh.L': (-28 * s, 0, 0), 'thigh.R': (28 * s, 0, 0),
                    'shin.L': (30 * max(0, -s) + 5, 0, 0), 'shin.R': (30 * max(0, s) + 5, 0, 0),
                    'upper_arm.L': (22 * s, 0, 4), 'upper_arm.R': (-22 * s, 0, -4),
                    'forearm.R': (-25, 0, 0), 'spine': (-4, 0, 0)},
                    obj_z=0.03 * abs(math.cos(2 * math.pi * k / n)))
        elif seq == 'attack':
            ready = {'upper_arm.R': (-30, 0, -10), 'forearm.R': (-40, 0, 0), 'spine': (-5, 0, 0)}
            raised = {'upper_arm.R': (-150, 0, -15), 'forearm.R': (-30, 0, 0), 'spine': (5, 0, -15),
                      'thigh.L': (-15, 0, 0), 'thigh.R': (10, 0, 0)}
            struck = {'upper_arm.R': (-60, 0, 5), 'forearm.R': (-10, 0, 0), 'spine': (-15, 0, 15),
                      'thigh.L': (-30, 0, 0), 'shin.L': (25, 0, 0), 'thigh.R': (15, 0, 0)}
            for k, pose in ((0, ready), (4, raised), (6, struck), (8, struck), (n, ready)):
                key_pose(arm, f0 + k, pose)
        elif seq == 'cast':
            rest = {'forearm.R': (-20, 0, 0)}
            up = {'upper_arm.L': (-110, 0, 20), 'upper_arm.R': (-110, 0, -20), 'forearm.L': (-20, 0, 0),
                  'forearm.R': (-20, 0, 0), 'spine': (8, 0, 0), 'head': (12, 0, 0)}
            out = {'upper_arm.L': (-80, 0, 35), 'upper_arm.R': (-80, 0, -35), 'spine': (-6, 0, 0)}
            for k, pose in ((0, rest), (3, up), (6, up), (8, out), (n, rest)):
                key_pose(arm, f0 + k, pose)
        elif seq == 'hit':
            rest = {'forearm.R': (-20, 0, 0)}
            recoil = {'spine': (18, 0, 0), 'head': (20, 0, 0), 'upper_arm.L': (-30, 0, 25),
                      'upper_arm.R': (-30, 0, -25), 'thigh.R': (12, 0, 0)}
            for k, pose in ((0, rest), (2, recoil), (n, rest)):
                key_pose(arm, f0 + k, pose)
        elif seq == 'die':
            rest = {'forearm.R': (-20, 0, 0)}
            buckle = {'spine': (25, 0, 0), 'head': (20, 0, 0), 'thigh.L': (-20, 0, 0), 'shin.L': (40, 0, 0),
                      'upper_arm.L': (-40, 0, 30), 'upper_arm.R': (-40, 0, -30)}
            # arms along the body: overhead ones made the lying figure about 140 px long, past a 256 px frame
            flat = {'upper_arm.L': (-15, 0, 25), 'upper_arm.R': (-15, 0, -25), 'forearm.L': (-20, 0, 0),
                    'forearm.R': (-20, 0, 0), 'head': (-10, 0, 0), 'thigh.L': (0, 0, 6), 'thigh.R': (0, 0, -4)}
            # falls toward screen left (world axes, key_object): a body lying along the view axis is foreshortened
            # at the IE camera angle and reads as standing with raised arms (pilot shots, 2026-12-03)
            key_pose(arm, f0, rest)
            key_pose(arm, f0 + 3, buckle, obj_rot=(0, -12, 0))
            key_pose(arm, f0 + n - 2, flat, obj_rot=(0, -88, 0), obj_z=0.12)
            key_pose(arm, f0 + n, flat, obj_rot=(0, -88, 0), obj_z=0.12)
    return start


def setup_scene():
    sc = bpy.context.scene
    for o in list(sc.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH') if e in engines)
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.fps = 15
    sc.view_settings.view_transform = 'Standard'
    world = sc.world or bpy.data.worlds.new('world')
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.35, 0.33, 0.3, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6

    cam_data = bpy.data.cameras.new('cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = SIZE / PPM
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    e = math.radians(ELEV)
    target = Vector((0, 0, 0.75))
    cam.location = target + 20 * Vector((0, -math.cos(e), math.sin(e)))
    cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.camera = cam

    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(40), math.radians(-25), math.radians(-35))   # light from the upper left, as DS1's boulders and statues
    sc.collection.objects.link(sun)
    return sc, cam


def main():
    os.makedirs(OUT, exist_ok=True)
    global TARGET
    sc, cam = setup_scene()
    if BODY == 'mpfb':
        facing, arm = build_figure(parts_too=False)
        TARGET = Retarget(arm, build_mpfb(facing), MPFB_BONES, MPFB_ARM_DOWN)
    else:
        facing, arm = build_figure()
    start = animate(arm)
    from bpy_extras.object_utils import world_to_camera_view
    feet = world_to_camera_view(sc, cam, Vector((0, 0, 0)))
    anchor = (round(feet.x * SIZE), round((1 - feet.y) * SIZE))
    info = {'size': SIZE, 'elev': ELEV, 'ppm': PPM, 'engine': sc.render.engine, 'anchor': anchor,
            'blender': bpy.app.version_string, 'seqs': {},
            'roles': list(ROLES), 'role_rgb': [[255 * c for c in rgb] for rgb in ROLE_RGB]}
    seqs = {s: n for s, n in SEQS.items() if not ONLY or s in ONLY}
    info['seqs'] = seqs
    lit = sc.render.engine
    # pass 1 lit (luminance), pass 2 roles: Workbench, flat material (= role ID) colour, no antialiasing or
    # dithering, so every pixel holds exactly one role colour
    for engine, tag in ((lit, ''), ('BLENDER_WORKBENCH', '_id')):
        sc.render.engine = engine
        if tag:
            sh = sc.display.shading
            sh.light, sh.color_type = 'FLAT', 'MATERIAL'
            sh.show_object_outline = sh.show_cavity = sh.show_shadows = sh.show_specular_highlight = False
            sc.display.render_aa = 'OFF'
            sc.render.dither_intensity = 0.0
        for seq, n in seqs.items():
            for d in range(8):
                facing.rotation_euler = (0, 0, math.radians(-45 * d))
                for k in range(n):
                    sc.frame_set(start[seq] + k)
                    sc.render.filepath = os.path.join(OUT, f'{seq}_d{d}_{k:02d}{tag}.png')
                    bpy.ops.render.render(write_still=True)
    with open(os.path.join(OUT, 'frames.json'), 'w', encoding='utf-8') as f:
        json.dump(info, f, indent=1)
    print('RENDERED', sum(info['seqs'].values()) * 8, 'frames (+ role pass) to', OUT, 'engine', lit, 'anchor', anchor)


main()
