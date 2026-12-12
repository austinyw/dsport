"""Trial free animation clips (KayKit, Quaternius UAL 1/2, CMU BVH, 100STYLE BVH) on the MPFB figure, headless.

usage: blender.exe --background --factory-startup --python tools/blender/clip_trial.py -- <out dir>
                   [--src DIR] [--dirs 1,6] [--only set,set|set:stance,...] [--bones] [--debug]

--src: the downloaded packs (default <main checkout>/extract/art-free, never committed; see
.okf/reference/free-art-assets.md, "Animations"). --bones: print the MPFB rig's bones and exit. --debug: print
each clip's source limb directions (yaw-corrected world, joint to joint) at its first and middle frame.
Each CLIPS entry is imported once, sampled at its window and resampled to the stance's frame count (SEQS in
render_sprites.py), retargeted onto the MPFB figure render_sprites.py builds (same camera, light, size) and
rendered in --dirs (IE orient / 2, default 1 SW and 6 E):
  <out dir>/<set>_<stance>_d<dir>_<frame>.png
  <out dir>/clips.json   per clip: file, action, window (source frames), source fps, frames, bone misses

Retarget (world orientation deltas, not render_sprites.Retarget's Euler key poses): a mapped MPFB bone's armature
orientation is the source bone's pose orientation (heading removed, see Clip.yaw) times a fixed offset
O = S_rest^-1 @ swing @ D_rest, where swing turns the MPFB limb's rest direction onto the source limb's rest
direction (the sources rest in a T-pose, MPFB in an A-pose; torso bones get no swing: both rest upright). Unmapped
MPFB bones (shoulders, twist bones, extra spine bones) follow their parent at rest. The hips' travel is scaled by
the hip heights (hips to toes at rest); a walk's forward travel is removed (in place, the engine moves the actor).
"""
import json, math, os, sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv and not argv[0].startswith('--') else os.path.abspath('build/clip_trial')
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [OUT, '--body', 'mpfb', '--gear', 'none'] if '--' in sys.argv else sys.argv
import render_sprites as rs                                  # noqa: E402  (reads the argv set just above)


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.normpath(os.path.join(HERE, '..', '..'))
if os.sep + '.claude' + os.sep + 'worktrees' + os.sep in MAIN:  # a worktree: the downloads live in the main checkout
    MAIN = MAIN.split(os.sep + '.claude' + os.sep)[0]
SRC = opt('--src', os.path.join(MAIN, 'extract', 'art-free'))
DIRS = [int(d) for d in opt('--dirs', '1,6').split(',')]
ONLY = [o for o in opt('--only', '').split(',') if o]

# canonical bone -> MPFB default-rig bone (spine05 sits on root, spine01 under neck01)
MPFB = {'hips': 'root', 'spine': 'spine04', 'chest': 'spine02', 'neck': 'neck01', 'head': 'head',
        'upperarm.L': 'upperarm01.L', 'forearm.L': 'lowerarm01.L', 'hand.L': 'wrist.L',
        'upperarm.R': 'upperarm01.R', 'forearm.R': 'lowerarm01.R', 'hand.R': 'wrist.R',
        'thigh.L': 'upperleg01.L', 'shin.L': 'lowerleg01.L', 'foot.L': 'foot.L',
        'thigh.R': 'upperleg01.R', 'shin.R': 'lowerleg01.R', 'foot.R': 'foot.R'}
NEXT = {'upperarm': 'forearm', 'forearm': 'hand', 'thigh': 'shin', 'shin': 'foot', 'foot': 'toe'}
SWING = {k for k in MPFB if k.split('.')[0] in NEXT}

# per source rig: canonical bone -> source bone, and its toe bones (hip height = hips - toes at rest)
RIGS = {
    'ual': ({'hips': 'pelvis', 'spine': 'spine_01', 'chest': 'spine_03', 'neck': 'neck_01', 'head': 'Head',
             'upperarm.L': 'upperarm_l', 'forearm.L': 'lowerarm_l', 'hand.L': 'hand_l',
             'upperarm.R': 'upperarm_r', 'forearm.R': 'lowerarm_r', 'hand.R': 'hand_r',
             'thigh.L': 'thigh_l', 'shin.L': 'calf_l', 'foot.L': 'foot_l',
             'thigh.R': 'thigh_r', 'shin.R': 'calf_r', 'foot.R': 'foot_r'}, ('ball_l', 'ball_r')),
    'kaykit': ({'hips': 'hips', 'spine': 'spine', 'chest': 'chest', 'head': 'head',
                'upperarm.L': 'upperarm.l', 'forearm.L': 'lowerarm.l', 'hand.L': 'wrist.l',
                'upperarm.R': 'upperarm.r', 'forearm.R': 'lowerarm.r', 'hand.R': 'wrist.r',
                'thigh.L': 'upperleg.l', 'shin.L': 'lowerleg.l', 'foot.L': 'foot.l',
                'thigh.R': 'upperleg.r', 'shin.R': 'lowerleg.r', 'foot.R': 'foot.r'}, ('toes.l', 'toes.r')),
    'cmu': ({'hips': 'Hips', 'spine': 'Spine', 'chest': 'Spine1', 'neck': 'Neck', 'head': 'Head',
             'upperarm.L': 'LeftArm', 'forearm.L': 'LeftForeArm', 'hand.L': 'LeftHand',
             'upperarm.R': 'RightArm', 'forearm.R': 'RightForeArm', 'hand.R': 'RightHand',
             'thigh.L': 'LeftUpLeg', 'shin.L': 'LeftLeg', 'foot.L': 'LeftFoot',
             'thigh.R': 'RightUpLeg', 'shin.R': 'RightLeg', 'foot.R': 'RightFoot'}, ('LeftToeBase', 'RightToeBase')),
    '100style': ({'hips': 'Hips', 'spine': 'Chest2', 'chest': 'Chest4', 'neck': 'Neck', 'head': 'Head',
                  'upperarm.L': 'LeftShoulder', 'forearm.L': 'LeftElbow', 'hand.L': 'LeftWrist',
                  'upperarm.R': 'RightShoulder', 'forearm.R': 'RightElbow', 'hand.R': 'RightWrist',
                  'thigh.L': 'LeftHip', 'shin.L': 'LeftKnee', 'foot.L': 'LeftAnkle',
                  'thigh.R': 'RightHip', 'shin.R': 'RightKnee', 'foot.R': 'RightAnkle'}, ('LeftToe', 'RightToe')),
}

UAL1 = 'ual1/x/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb'
UAL2 = 'ual2/x/Universal Animation Library 2[Standard]/Unreal-Godot/UAL2_Standard.glb'
KK = 'kaykit/x/KayKit_Character_Animations_1.1/Animations/gltf/Rig_Medium/Rig_Medium_'
# (set, stance, rig, file under --src, action or None (a BVH's one), window): window 'loop' (the whole action, a
# cycle: its last frame = its first), 'once' (the whole action, one-shot), 'cycle' (a mocap walk: one stride, from
# one forward peak of the left foot to the next, past the first quarter), 'fall' (a mocap fall: from just before
# the hips start to drop to where they settle), or (first, last) source frames
CLIPS = [
    ('kaykit', 'stand', 'kaykit', KK + 'General.glb', 'Idle_A', 'loop'),
    ('kaykit', 'walk', 'kaykit', KK + 'MovementBasic.glb', 'Walking_A', 'loop'),
    ('kaykit', 'attack', 'kaykit', KK + 'CombatMelee.glb', 'Melee_1H_Attack_Slice_Diagonal', 'once'),
    ('kaykit', 'cast', 'kaykit', KK + 'CombatRanged.glb', 'Ranged_Magic_Spellcasting', 'once'),
    ('kaykit', 'hit', 'kaykit', KK + 'General.glb', 'Hit_A', 'once'),
    ('kaykit', 'die', 'kaykit', KK + 'General.glb', 'Death_A', 'once'),
    ('ual1', 'stand', 'ual', UAL1, 'Idle_Loop', 'loop'),
    ('ual1', 'walk', 'ual', UAL1, 'Walk_Loop', 'loop'),
    ('ual1', 'attack', 'ual', UAL1, 'Sword_Attack', 'once'),
    ('ual1', 'cast', 'ual', UAL1, 'Spell_Simple_Shoot', 'once'),
    ('ual1', 'hit', 'ual', UAL1, 'Hit_Chest', 'once'),
    ('ual1', 'die', 'ual', UAL1, 'Death01', 'once'),
    ('ual2', 'attack', 'ual', UAL2, 'Sword_Regular_A', 'once'),
    ('ual2', 'hit', 'ual', UAL2, 'Hit_Knockback', 'once'),
    ('cmu', 'stand', 'cmu', 'cmu/137_41.bvh', None, (120, 360)),
    ('cmu', 'walk', 'cmu', 'cmu/02_01.bvh', None, 'cycle'),
    ('cmu', 'die', 'cmu', 'cmu/90_16.bvh', None, 'fall'),
    ('100style', 'stand', '100style', '100style/Neutral_ID.bvh', None, (600, 720)),
    ('100style', 'walk', '100style', '100style/Neutral_FW.bvh', None, 'cycle'),
    ('100style', 'walk_proud', '100style', '100style/Proud_FW.bvh', None, 'cycle'),
    ('100style', 'walk_old', '100style', '100style/Old_FW.bvh', None, 'cycle'),
]
FRAMES = {'stand': 12, 'walk': 12, 'attack': 10, 'cast': 10, 'hit': 5, 'die': 10}


def rot3(m):
    return m.to_3x3().normalized()


def yaw_to(left):
    """The rotation about Z that turns the horizontal 'left' vector onto +X (the figure then faces -Y)."""
    return Matrix.Rotation(-math.atan2(left.y, left.x), 3, 'Z')


class Source:
    """An imported clip file: its armature (meshes hidden) and actions."""
    cache = {}

    @classmethod
    def get(cls, path):
        if path not in cls.cache:
            cls.cache[path] = cls(path)
        return cls.cache[path]

    def __init__(self, path):
        before = set(bpy.data.objects)
        acts = set(bpy.data.actions)
        if path.endswith('.bvh'):
            bpy.ops.import_anim.bvh(filepath=path, rotate_mode='NATIVE')
        else:
            bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            o.hide_render = True
        self.arm = next(o for o in new if o.type == 'ARMATURE')
        self.actions = {a.name: a for a in bpy.data.actions if a not in acts}
        self.fps = bpy.context.scene.render.fps          # glTF: keyed at the scene rate; BVH: one frame per frame
        if path.endswith('.bvh'):
            with open(path, encoding='utf-8', errors='replace') as f:
                ft = next((ln for ln in f if ln.startswith('Frame Time:')), None)
            self.fps = round(1 / float(ft.split(':')[1])) if ft else 120
        ad = self.arm.animation_data_create()
        for t in list(ad.nla_tracks):
            ad.nla_tracks.remove(t)

    def play(self, action):
        ad = self.arm.animation_data
        if action and action not in self.actions:
            sys.exit(f'no action {action}; this file has: {" ".join(sorted(self.actions))}')
        act =self.actions[action] if action else next(iter(self.actions.values()))
        ad.action = act
        if hasattr(ad, 'action_slot') and ad.action_slot is None and len(getattr(act, 'slots', [])):
            ad.action_slot = act.slots[0]
        return act

    def orient(self, bone):
        """The bone's pose orientation in world axes."""
        return rot3(self.arm.matrix_world) @ rot3(self.arm.pose.bones[bone].matrix)

    def head(self, bone):
        return self.arm.matrix_world @ self.arm.pose.bones[bone].head

    def rest(self, bone):
        b = self.arm.data.bones[bone]
        return rot3(self.arm.matrix_world) @ rot3(b.matrix_local), self.arm.matrix_world @ b.head_local


def at(sc, f):
    sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f))


def window(sc, src, act, spec, mapping, toes):
    """-> (first, last, loop) source frames for a CLIPS window spec."""
    a, b = (int(x) for x in act.frame_range)
    if spec in ('loop', 'once'):
        return a, b, spec == 'loop'
    if isinstance(spec, tuple):
        return spec[0], spec[1], True
    frames = range(a, b + 1)
    if spec == 'cycle':
        sig = []
        for f in frames:
            at(sc, f)
            left = src.head(mapping['thigh.L']) - src.head(mapping['thigh.R'])
            fwd = Vector((0, 0, 1)).cross(Vector((left.x, left.y, 0)).normalized())   # facing (left x up = back)
            sig.append(-(src.head(mapping['foot.L']) - src.head(mapping['foot.R'])).dot(fwd))
        w = max(1, int(0.3 * src.fps))               # a peak is the highest within 0.3 s (mocap jitters)
        peaks = [i for i in range(w, len(sig) - w) if sig[i] == max(sig[i - w:i + w + 1])
                 and sig[i] > 0.5 * max(sig) and i > len(sig) // 4]
        pairs = [(p, q) for p, q in zip(peaks, peaks[1:]) if 0.6 * src.fps <= q - p <= 2 * src.fps]
        if not pairs:
            sys.exit(f'no stride found in {act.name}')
        return a + pairs[0][0], a + pairs[0][1], True
    # fall: the hips' height over the clip
    hz = []
    for f in frames:
        at(sc, f)
        hz.append(src.head(mapping['hips']).z)
    top, low = max(hz[:len(hz) // 3]), min(hz)
    start = next(i for i, z in enumerate(hz) if z < top - 0.1 * (top - low))
    end = next(i for i, z in enumerate(hz) if i > start and z < low + 0.05 * (top - low))
    return a + max(0, start - (end - start) // 3), a + end, False


def retarget(sc, rig, f0, entry, toes_dst):
    """Key the MPFB rig from frame f0 with one CLIPS entry; returns its clips.json record."""
    name, stance, rigname, rel, action, spec = entry
    mapping, toes = RIGS[rigname]
    src = Source.get(os.path.join(SRC, rel))
    act = src.play(action)
    a, b, loop = window(sc, src, act, spec, mapping, toes)
    n = FRAMES[stance.split('_')[0]]
    if stance == 'stand':                    # an idle at its own pace: squeezed into 12 frames it plays 2-5x fast
        n = max(6, round((b - a) / src.fps * sc.render.fps))
    times = [a + k * (b - a) / (n if loop else n - 1) for k in range(n)]
    mapped = {c: s for c, s in mapping.items() if c in MPFB and MPFB[c] in rig.data.bones and s in src.arm.data.bones}
    missing = sorted(set(MPFB) - set(mapped))

    # rest: the source's facing (its hips' left side along +X), hip height, and each mapped bone's offset O
    def facing_left():
        return src.head(mapping['thigh.L']) - src.head(mapping['thigh.R'])
    s_rest = {c: src.rest(s) for c, s in mapped.items()}
    yr = yaw_to(s_rest['thigh.L'][1] - s_rest['thigh.R'][1])
    toe_rest = min((src.rest(t)[1].z for t in toes if t in src.arm.data.bones), default=0.0)
    h_src = s_rest['hips'][1].z - toe_rest
    md = {bb.name: rot3(bb.matrix_local) for bb in rig.data.bones}
    root = rig.data.bones[MPFB['hips']]
    h_dst = root.head_local.z - min(rig.data.bones[t].head_local.z for t in toes_dst)
    scale = h_dst / h_src
    offset = {}
    for c, s in mapped.items():
        d = MPFB[c]
        sw = Matrix.Identity(3)
        if c in SWING:
            # limb directions from joint to joint: a glTF bone keeps its node's axes, so its Y need not run along
            # the limb (and MPFB's 01 bones are half a limb)
            nxt = NEXT[c.split('.')[0]]
            side = c.split('.')[1]
            if nxt == 'toe':
                t = toes[side == 'R']
                send = src.rest(t)[1] if t in src.arm.data.bones else None
                dend = rig.data.bones[MPFB[c]].tail_local
            else:
                send = s_rest[f'{nxt}.{side}'][1] if f'{nxt}.{side}' in s_rest else None
                dend = rig.data.bones[MPFB[f'{nxt}.{side}']].head_local
            if send is not None:
                sdir = yr @ (send - s_rest[c][1])
                sw = (dend - rig.data.bones[d].head_local).rotation_difference(sdir).to_matrix()
        offset[d] = (yr @ s_rest[c][0]).inverted() @ sw @ md[d]

    # the clip's heading: the mean left side over the window
    lefts, hips, ground = Vector(), [], []
    for t in times:
        at(sc, t)
        lefts += facing_left()
    # glTF clips are authored facing forward (a fencing stance turns the hips, so their mean is no heading);
    # mocap walks wherever the actor went, so it takes the mean hip line over the window
    ya = yaw_to(lefts) if rel.endswith('.bvh') else yr
    poses, sdirs = [], []
    for t in times:
        at(sc, t)
        poses.append(({MPFB[c]: ya @ src.orient(s) for c, s in mapped.items()}, ya @ src.head(mapping['hips'])))
        sdirs.append({c: (ya @ (src.head(mapped[f'{NEXT[c[:-2]]}.{c[-1]}']) - src.head(s))).normalized()
                      for c, s in mapped.items() if c[:-2] in ('upperarm', 'forearm', 'thigh', 'shin')})
        ground.append(min((ya @ src.head(x)).z for x in toes if x in src.arm.data.bones))
    g = min(ground)
    p0, p1 = poses[0][1], poses[-1][1]
    mean = sum((p for _, p in poses), Vector()) / len(poses)
    for k, (orient, hp) in enumerate(poses):
        if stance.startswith('walk'):            # in place: drop the travel along the stride
            ref = p0 + (p1 - p0) * (k / (len(poses) - 1))
        elif loop:
            ref = mean
        else:
            ref = p0
        d = (hp - ref) * scale
        d.z = (hp.z - g) * scale - (root.head_local.z - min(rig.data.bones[t].head_local.z for t in toes_dst))
        key_rig(rig, f0 + k, orient, offset, md, d)
    if '--debug' in argv:
        for k in (0, len(sdirs) // 2):
            print('DEBUG', act.name, k, {c: tuple(round(x, 2) for x in v) for c, v in sdirs[k].items()})
    # check: each limb's direction on MPFB (joint to joint, posed) against the source's, in degrees
    miss = {}
    for k, want in enumerate(sdirs):
        sc.frame_set(f0 + k)
        for c, w in want.items():
            pb = rig.pose.bones
            got = pb[MPFB[f'{NEXT[c[:-2]]}.{c[-1]}']].head - pb[MPFB[c]].head
            miss[c] = max(miss.get(c, 0.0), math.degrees(got.angle(w)))
    return {'set': name, 'stance': stance, 'file': rel, 'action': act.name, 'window': [a, b], 'loop': loop,
            'src_fps': src.fps, 'frames': n,
            'speed': round((b - a) / src.fps / ((n if loop else n - 1) / sc.render.fps), 2),   # >1: plays faster 'unmapped': missing,
            'limb_miss_deg': {c: round(v, 1) for c, v in sorted(miss.items())}}


def key_rig(rig, frame, orient, offset, md, root_move):
    def walk(b, parent_pose):
        rest = parent_pose @ md[b.parent.name].inverted() @ md[b.name] if b.parent else md[b.name]
        pose = rest
        pb = rig.pose.bones[b.name]
        if b.name in orient:
            pose = orient[b.name] @ offset[b.name]
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = (rest.inverted() @ pose).to_quaternion()
            pb.keyframe_insert('rotation_quaternion', frame=frame)
        for c in b.children:
            walk(c, pose)
    for b in rig.data.bones:
        if not b.parent:
            walk(b, None)
    root = rig.pose.bones[MPFB['hips']]
    root.location = md[MPFB['hips']].inverted() @ root_move
    root.keyframe_insert('location', frame=frame)


def main():
    os.makedirs(OUT, exist_ok=True)
    sc, cam = rs.setup_scene()
    facing, _ = rs.build_figure(parts_too=False)
    rig = rs.build_mpfb(facing)
    if '--bones' in argv:
        print('RIG', rig.name, 'matrix_basis', [list(r) for r in rig.matrix_basis])
        print('BONES', ' '.join(f'{b.name}<{b.parent.name if b.parent else "-"}>' for b in rig.data.bones))
        return
    toes = [b.name for b in rig.data.bones if b.name.startswith('toe') and b.parent and b.parent.name.startswith('foot')]
    toes_dst = toes or ['foot.L', 'foot.R']
    clips = [c for c in CLIPS if not ONLY or c[0] in ONLY or f'{c[0]}:{c[1]}' in ONLY]
    start, records = {}, []
    for i, c in enumerate(clips):
        start[i] = 1 + i * rs.SPAN
        rec = retarget(sc, rig, start[i], c, toes_dst)
        records.append(rec)
        print('CLIP', rec)
    for i, c in enumerate(clips):
        for d in DIRS:
            facing.rotation_euler = (0, 0, math.radians(-45 * d))
            for k in range(records[i]['frames']):
                sc.frame_set(start[i] + k)
                sc.render.filepath = os.path.join(OUT, f'{c[0]}_{c[1]}_d{d}_{k:02d}.png')
                bpy.ops.render.render(write_still=True)
    with open(os.path.join(OUT, 'clips.json'), 'w', encoding='utf-8') as f:
        json.dump({'dirs': DIRS, 'size': rs.SIZE, 'clips': records}, f, indent=1)
    print('TRIAL rendered', len(records), 'clips to', OUT)


main()
