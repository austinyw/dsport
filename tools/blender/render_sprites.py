"""Render a rigged humanoid as IE creature-animation frames, headless.

usage: blender.exe --background --factory-startup --python tools/blender/render_sprites.py -- <out dir> [--size N]
                   [--elev DEG] [--ppm PX] [--seq name,...] [--body mannequin|thrikreen|mpfb]
                   [--gear sword,axe,...|all|weapons|none] [--grime G (default 0.5, 0 = off)] [--seams S (default 1, 0 = off)]
                   [--light bg2|flat] [--key BEARING,ELEV] [--shadow 1|0]

--body mannequin (default): primitive body parts parented to a simple armature. --body thrikreen: a four-armed
insect figure of primitives on its own rig (FIGURES: a figure is its bones, its parts and a pose derivation that
keys its extra bones from the shared sequences; the camera, render loop and frames.json are shared). --body mpfb: a MakeHuman body
from the MPFB extension (installed in the user's Blender: `blender --online-mode --command extension install
--sync --enable mpfb`), male and muscular, with its default rig; the mannequin's key poses are retargeted onto it
(class Retarget) and clothes are painted onto body regions by bone weights, one per clown-colour role (paint_mpfb:
tunic major, sleeves minor, trousers armor, belt and boots leather, scalp hair; no clothes asset pack needed).
Each sequence is keyed on its own stretch of the timeline, and every sequence is rendered in the 8 IE
directions with an orthographic camera and a transparent background:
  <out dir>/<seq>_d<dir>_<frame>.png   d 0 S, 1 SW, 2 W, 3 NW, 4 N, 5 NE, 6 E, 7 SE (IE orient / 2)
  <out dir>/<seq>_d<dir>_<frame>_id.png  the role pass: each material flat in its clown-colour role's ID colour
  <out dir>/<seq>_d<dir>_<frame>_sh.png  the shadow pass (body only): a white ground, the figure's cast shadow dark
  <out dir>/frames.json                sequences, frame counts, the feet's pixel position (the BAM centre), roles,
                                       the gear rendered, light rig, shadow, render seconds per pass
Lighting (LIGHTS, --light bg2): a hard key from the left, a weak cool fill, a grazing rim from behind, dim ambient
with EEVEE's ambient occlusion; --light flat is the earlier single sun.
  <out dir>/gear/<item>/...            the same per gear item (GEAR; --gear, default all): the item alone, the
                                       body a holdout in the lit pass, so the body is never baked with gear
The camera looks from the south (screen down = world -Y), tilted --elev degrees below the horizon; --ppm is
pixels per metre in the image plane, so a 1.8 m figure is about 1.8 * ppm * cos(elev) px tall plus its foot;
--stretch (default 1.1) narrows the image horizontally to ppm / stretch px/m, so figures read taller.
"""
import json, math, os, sys, time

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
PPM = opt('--ppm', 60.0)                # px per metre in the image plane, vertically
# DS art draws figures less foreshortened than its ground: at 50 degrees a figure read ~10% too wide next to the
# DS figures (vertical:horizontal 0.64 vs 0.71 at 45 degrees). The user chose (2026-12-03, sprite3d-camera-signoff)
# to keep 50 degrees and stretch figures vertically by 0.71 / 0.64 = 1.1, keeping the feet anchor, with px/m
# trimmed so the figure stays the DS PC's height. Done as a horizontal squeeze (pixel aspect): vertically PPM,
# horizontally PPM / STRETCH px/m. Measured (2026-12-04, mannequin, no gear): the DS human PC's stand (DPC00G1)
# is 78 px tall (opaque rows); `stand` was 86-95 px at 68 px/m, and is 75-84 px (mean 79) over the 8
# directions at 60 px/m, 30 px wide at S (38 at 68 px/m without the stretch).
STRETCH = opt('--stretch', 1.1)         # vertical : horizontal scale of the figure; 1 = true orthographic
ONLY = set(opt('--seq', '', str).split(',')) - {''}
BODY = opt('--body', 'mannequin', str)
GEAR_NAMES = [g for g in opt('--gear', 'all', str).split(',') if g and g != 'none']   # 'all' / 'weapons': GEAR_SETS

# mannequin bone -> MPFB default-rig bone; MPFB splits each limb in two (01 parent of 02): the 01 bone moves it
MPFB_BONES = {'hips': 'root', 'spine': 'spine03', 'head': 'head',
              'upper_arm.L': 'upperarm01.L', 'forearm.L': 'lowerarm01.L', 'upper_arm.R': 'upperarm01.R',
              'forearm.R': 'lowerarm01.R', 'thigh.L': 'upperleg01.L', 'shin.L': 'lowerleg01.L',
              'thigh.R': 'upperleg01.R', 'shin.R': 'lowerleg01.R', 'foot.L': 'foot.L', 'foot.R': 'foot.R'}
# MPFB's rest pose (an A-pose) holds the arms about 41 degrees out and bends the forearm about 50 degrees forward:
# each key pose starts from the whole arm hanging straight this way, as the mannequin's does
MPFB_ARM_DOWN = {f'{b}.{s}': (0.16 * sgn, 0.0, -1.0) for b in ('upperarm01', 'lowerarm01')
                 for s, sgn in (('L', 1), ('R', -1))}
MPFB_MACRO = {'gender': 1.0, 'muscle': 0.8, 'weight': 0.55, 'height': 0.6}

# sequence: frame count (15 fps, as GemRB plays creature animations by default); one per IE stance file
# (sprite3d.STANCES): stand SD, headturn SC, walk WK, attack A1, jab A2, shoot A4, conjure CA, cast SP, hit GH,
# die DE, getup GU, sleep SL, twitch TW. walk: its stride follows the frame count (seq_walk, WALK_PX_PER_TICK).
# attack2h, jab2h: the two-handed slash and jab (IE A2 A4, A6), the left hand on the haft (TWO_HANDED)
SEQS = {'stand': 12, 'headturn': 12, 'walk': 12, 'attack': 10, 'jab': 9, 'shoot': 10, 'conjure': 12, 'cast': 10,
        'hit': 5, 'die': 10, 'getup': 12, 'sleep': 6, 'twitch': 6, 'attack2h': 10, 'jab2h': 9}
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
    'foot.L': ((0.10, 0.04, 0.03), (0.10, -0.16, 0.03), 'shin.L'),
    'foot.R': ((-0.10, 0.04, 0.03), (-0.10, -0.16, 0.03), 'shin.R'),
}


# IE clown-colour roles in palette order (CharAnimations SetupPaperdollColours); the role pass draws each
# material flat in its role's colour here, and sprite3d.py maps every pixel to that role's 12-entry range
ROLES = ('metal', 'minor', 'major', 'skin', 'leather', 'armor', 'hair')
ROLE_RGB = ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1))


# --grime G (sprite3d-grime-pass; default 0.5, the user's pick over the SDXL-painted look, sprite3d-grime-default;
# 0 turns it off): Athas wear on every lit material. sprite3d.clown keeps only each role's luminance (hue comes from the CRE
# palette) and stretches it over the role's 1-99th percentile, so the wear is drawn as light and dark: dust that
# lifts dark colours and dulls bright ones (sun-bleached, low contrast), mottled patches and scuffs (two noise
# scales), and dirt that darkens the feet and hands (the 'grime' mesh attribute, grime_attrs). Noise runs on the
# 'rest' attribute (rest-pose position), so the pattern sticks to the skin when the rig moves.
GRIME = opt('--grime', 0.5)
DUST = (0.50, 0.42, 0.31)
DIRT = (0.09, 0.065, 0.045)

# --paint DIR (sprite3d-sd-textures; off by default): painted views of the figure (tools/blender/paint_views.py
# renders the depth / normal / role views, tools/sprite3d_paint.py paints them in ComfyUI and turns each into a
# greyscale detail map, detail_<view>.png, 0.5 = unchanged). Every lit material multiplies its base colour by the
# detail of the views that see the point: projected from the rest-pose position ('rest'), weighted by how squarely
# the rest-pose normal ('rest_n') faces each view, and dropped where that view's depth map shows something in
# front (an arm before the chest). Rest-pose coordinates keep the paint stuck to the skin while the rig moves, so
# nothing is baked per frame (no flicker). Only brightness changes, never hue: sprite3d.clown keeps a role's
# luminance and takes its hue from the CRE palette.
PAINT = opt('--paint', '', str)

# --light bg2 (default, sprite3d-light-shadow, 2026-12-20) | flat (the earlier rig: one sun at 3.5, world 0.6).
# BG2's figures read by strong light and dark contrast, lit edges and a cast shadow, not by geometry. Suns, fixed
# in screen space while the figure turns: (energy, colour, rotation XYZ degrees, casts shadows, angular size). A
# sun at rotation (x, 0, z) shines along Rz(z) Rx(x) (0, 0, -1); the camera looks north (+Y).
KEY_ROT = (40, -25, -35)        # from the upper left (front left, high), as DS1's boulders and statues are lit
# --key BEARING,ELEV: the key's direction (sun_from). KEY_ROT, the flat rig's sun, is bearing 242 (front left),
# 44 up: so close to the camera's side (180) that every face the camera sees is lit and the figure reads flat.
# 280 (from the left, a little behind) keeps the light on the figure's upper left on screen and puts a shadow
# side and a terminator down the figure (stand S, kiln 2: luminance std 30 flat, 38 at 242, 42 at 285)
KEY = tuple(opt('--key', '280,40', str).split(','))
LIGHTS = {
    'sun': (5.0, (1.0, 0.95, 0.86), tuple(map(float, KEY)), True, 0.0),   # key: hard shadows on the figure
    'fill': (0.4, (0.70, 0.80, 1.0), (135, 30), False, 0.0),     # weak cool fill from the front right
    # rim from behind right, 15 degrees up: it grazes the silhouette's edges and leaves the tops to the key
    'rim': (2.5, (1.0, 0.95, 0.86), (30, 15), False, 0.0),
}
WORLD_BG2 = 0.1                 # world (ambient) strength, was 0.6: the shadow side stays dark
AO_DISTANCE = 0.3               # m, EEVEE horizon scan: ambient occlusion in folds, armpits, between the legs
LIGHT = opt('--light', 'bg2', str)
# --shadow 1 (default) | 0: render the shadow pass (<frame>_sh.png, the body pass only; frames.json "shadow").
# The cast shadow falls along the key's bearing (to the right, a little north) from a sun raised to SHADOW_ELEV
# degrees: the key itself (44 degrees up) casts a shadow longer than the figure (about 90 px), BG2's are compact,
# about half the figure's height, and a long one leaves the frame
SHADOW_ELEV = 62
SHADOW = bool(opt('--shadow', 0 if LIGHT == 'flat' else 1, int))
PAINT_VIEWS = json.load(open(os.path.join(PAINT, 'views.json'), encoding='utf-8')) if PAINT else None


def _mix(nodes, links, blend, fac, a, b):
    """An RGBA Mix node (blend MIX / MULTIPLY): fac and a, b are a value or an output socket."""
    n = nodes.new('ShaderNodeMix')
    n.data_type, n.blend_type = 'RGBA', blend
    ins = [s for s in n.inputs if s.enabled]          # Factor, A, B of the RGBA variant
    for sock, v in zip(ins, (fac, a, b)):
        if isinstance(v, bpy.types.NodeSocket):
            links.new(v, sock)
        else:
            sock.default_value = v if isinstance(v, float) else (*v, 1)
    return next(s for s in n.outputs if s.enabled)


def grime_nodes(m, bsdf, rgb, role, rough):
    nodes, links = m.node_tree.nodes, m.node_tree.links
    rest = nodes.new('ShaderNodeAttribute')
    rest.attribute_name = 'rest'
    dirt = nodes.new('ShaderNodeAttribute')
    dirt.attribute_name = 'grime'
    noise = []
    for scale, detail in ((4.0, 3.0), (20.0, 2.0)):  # patches a forearm wide, scuffs a few cm (2-4 px in game)
        t = nodes.new('ShaderNodeTexNoise')
        t.inputs['Scale'].default_value, t.inputs['Detail'].default_value = scale, detail
        links.new(rest.outputs['Vector'], t.inputs['Vector'])
        ramp = nodes.new('ShaderNodeMapRange')       # noise 0.35..0.65 -> 0..1, clamped: crisp patches
        ramp.inputs['From Min'].default_value, ramp.inputs['From Max'].default_value = 0.35, 0.65
        links.new(t.outputs['Fac'], ramp.inputs['Value'])
        noise.append(ramp.outputs['Result'])
    g = min(GRIME, 1.0)
    base = (*rgb,) if role != 'metal' else tuple(c * 0.8 for c in rgb)   # duller metal (Athas has little)
    c = _mix(nodes, links, 'MIX', 0.25 * g, base, DUST)                  # an even film of dust

    def scaled(sock, k):
        n = nodes.new('ShaderNodeMath')
        n.operation, n.inputs[1].default_value = 'MULTIPLY', k
        links.new(sock, n.inputs[0])
        return n.outputs[0]

    # sun bleach: faces turned up (shoulders, crown, thighs' tops) fade towards pale dust
    geo = nodes.new('ShaderNodeNewGeometry')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(geo.outputs['Normal'], sep.inputs[0])
    up = nodes.new('ShaderNodeMath')
    up.operation, up.use_clamp = 'MAXIMUM', True
    links.new(sep.outputs['Z'], up.inputs[0])
    up.inputs[1].default_value = 0.0
    c = _mix(nodes, links, 'MIX', scaled(up.outputs[0], 0.45 * g), c, (0.80, 0.72, 0.58))
    c = _mix(nodes, links, 'MIX', scaled(noise[0], 0.55 * g), c, DUST)                 # dust patches
    c = _mix(nodes, links, 'MULTIPLY', scaled(noise[1], 0.6 * g), c, (0.45, 0.4, 0.36))   # scuffs
    feet = nodes.new('ShaderNodeMath')                                    # dirt at the feet and hands
    feet.operation, feet.inputs[1].default_value = 'MULTIPLY', 1.0 * g
    links.new(dirt.outputs['Fac'], feet.inputs[0])
    c = _mix(nodes, links, 'MIX', feet.outputs[0], c, DIRT)
    links.new(c, bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = min(1.0, rough + 0.2 * g)


# --seams S (sprite3d-seams-noise; default 1, 0 = off): BG2's figures read by texture, dark seams 1-2 px wide and
# mottling, not geometry. Every lit material gets (a) cavity darkening by the body's 'cavity' attribute
# (cavity_attrs: rest-pose occlusion within CAVITY_DIST, baked per vertex by rays against every body part), dark
# in the creases where a rigid part meets the skin, folds and joints; EEVEE's own AO (AO_DISTANCE) and its Ambient
# Occlusion shader node changed under 1.5 % of a frame's pixels by more than 8 levels at 6-12 cm, so the
# seams were baked instead; and (b) its surface's pattern (SURFACES, by material name, else
# by role), drawn both in the base colour (a seam is dark at any light, so it shows on the shadow side too) and as
# bump. Sizes are in metres; at 60 px/m one pixel is about 1.7 cm, so a seam is 1.5-2.5 cm wide and a plate
# 8-15 cm. Patterns run on the 'rest' attribute (rest-pose position, grime_attrs), so they do not swim in the walk.
#   cells: plate size (Voronoi edge lines, the seams between scales or plates), 0 = none; line: seam width
#   bands: segment spacing along the rest-pose height (abdomen and limb segment lines), 0 = none
#   mottle: brightness noise, +-; grain: its feature size; dark: how dark a seam is (base colour x 1 - dark)
#   bump: normal strength of seams and grain
# Gear (material(seams=False): build_gear, free_mesh) gets no pattern and no cavity: a blade is 1-2 px wide, so
# mottle there is single pixels, and the item icons (render_items.py) stay as they were
SEAMS = opt('--seams', 1.0)
CAVITY_DIST, CAVITY_DARK, CAVITY_RAYS = 0.06, 0.8, 16   # m, the rays' reach; darkness at full occlusion; rays
SURFACES = {
    'chitin':  dict(cells=0.17, line=0.026, bands=0.09, mottle=0.14, grain=0.03, dark=0.75, bump=0.6),
    'plate':   dict(cells=0.24, line=0.026, bands=0.0, mottle=0.12, grain=0.04, dark=0.75, bump=0.6),
    'hide':    dict(cells=0.0, line=0.0, bands=0.0, mottle=0.14, grain=0.025, dark=0.0, bump=0.3),
    'cloth':   dict(cells=0.0, line=0.0, bands=0.0, mottle=0.16, grain=0.05, dark=0.0, bump=0.3),
    'leather': dict(cells=0.07, line=0.012, bands=0.0, mottle=0.18, grain=0.03, dark=0.35, bump=0.4),
    'bone':    dict(cells=0.09, line=0.012, bands=0.0, mottle=0.18, grain=0.03, dark=0.35, bump=0.0),
}
SURFACE_OF = {'chitin': 'chitin', 'plate': 'plate', 'band': 'bone', 'eye': None, 'skin': 'hide', 'hair': 'cloth',
              'cloth': 'cloth', 'tunic': 'cloth', 'sleeves': 'cloth', 'strap': 'leather', 'trousers': 'cloth',
              'leather': 'leather', 'belt': 'leather'}
SURFACE_OF_ROLE = {'skin': 'hide', 'major': 'cloth', 'minor': 'cloth', 'armor': 'cloth', 'leather': 'leather',
                   'hair': 'cloth', 'metal': None}


def seam_nodes(m, bsdf, name, role):
    """Cavity darkening and the material's SURFACES pattern over whatever drives its base colour now."""
    nodes, links = m.node_tree.nodes, m.node_tree.links
    k = min(SEAMS, 1.0)
    base_in = bsdf.inputs['Base Color']
    c = base_in.links[0].from_socket if base_in.links else tuple(base_in.default_value)[:3]

    def op(kind, a, b, clamp=False):
        n = nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = kind, clamp
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                links.new(v, sock)
            else:
                sock.default_value = v
        return n.outputs[0]

    def ramp(sock, lo, hi):                     # lo..hi -> 0..1, clamped (lo > hi inverts)
        n = nodes.new('ShaderNodeMapRange')
        n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = lo, hi
        links.new(sock, n.inputs['Value'])
        return n.outputs['Result']

    cav = nodes.new('ShaderNodeAttribute')     # 0 where the attribute is missing (gear): no darkening
    cav.attribute_name = 'cavity'
    shade = op('SUBTRACT', 1.0, op('MULTIPLY', cav.outputs['Fac'], CAVITY_DARK * k))
    s = SURFACES.get(SURFACE_OF[name] if name in SURFACE_OF else SURFACE_OF_ROLE.get(role))
    height = None
    if s:
        rest = nodes.new('ShaderNodeAttribute')
        rest.attribute_name = 'rest'
        groove = None
        if s['cells']:                          # seams between plates: within line / 2 of a Voronoi cell edge
            v = nodes.new('ShaderNodeTexVoronoi')
            v.feature = 'DISTANCE_TO_EDGE'
            v.inputs['Scale'].default_value = 1.0 / s['cells']
            v.inputs['Randomness'].default_value = 0.85
            links.new(rest.outputs['Vector'], v.inputs['Vector'])
            # Distance is in cell units: a seam line / 2 m from the edge is line / 2 / cells of them
            half = s['line'] / 2 / s['cells']
            groove = ramp(v.outputs['Distance'], half * 1.6, half * 0.6)
        if s['bands']:                          # segment lines across the rest-pose height, a little wavy
            w = nodes.new('ShaderNodeTexWave')
            w.wave_type, w.bands_direction, w.wave_profile = 'BANDS', 'Z', 'SAW'
            # Wave bands: period 2 pi / 20 / scale m
            w.inputs['Scale'].default_value = 2 * math.pi / 20 / s['bands']
            w.inputs['Distortion'].default_value = 1.5
            w.inputs['Detail Scale'].default_value = 0.5
            links.new(rest.outputs['Vector'], w.inputs['Vector'])
            frac = 0.025 / s['bands']           # a 2.5 cm line at the top of each segment
            band = ramp(w.outputs['Fac'], 1.0 - frac * 1.6, 1.0 - frac * 0.4)
            groove = band if groove is None else op('MAXIMUM', groove, band)
        n = nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 1.0 / s['grain']
        n.inputs['Detail'].default_value = 2.0
        n.inputs['Roughness'].default_value = 0.6
        links.new(rest.outputs['Vector'], n.inputs['Vector'])
        mot = ramp(n.outputs['Fac'], 0.3, 0.7)  # 0..1, crisp at game size
        # brightness x (1 - mottle .. 1 + mottle), seams x (1 - dark)
        shade = op('MULTIPLY', shade, op('ADD', 1.0 - s['mottle'] * k, op('MULTIPLY', mot, 2 * s['mottle'] * k)))
        height = op('MULTIPLY', mot, 0.4)
        if groove is not None:
            shade = op('MULTIPLY', shade, op('SUBTRACT', 1.0, op('MULTIPLY', groove, s['dark'] * k)))
            height = op('SUBTRACT', height, groove)
    out = _mix(nodes, links, 'MULTIPLY', 1.0, c, (1, 1, 1))
    mul = out.node
    links.new(shade, [i for i in mul.inputs if i.enabled][2])
    links.new(out, base_in)
    if height is not None and s['bump']:
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = s['bump'] * k
        bump.inputs['Distance'].default_value = 0.01
        links.new(height, bump.inputs['Height'])
        links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])



def material(name, rgb, role, rough=0.8, seams=True):
    """A lit material (the Principled base colour) whose viewport colour is its role's ID colour, which the
    Workbench role pass draws."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*ROLE_RGB[ROLES.index(role)], 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*rgb, 1)
        bsdf.inputs['Roughness'].default_value = rough
        if GRIME > 0:
            grime_nodes(m, bsdf, rgb, role, rough)
        if PAINT:
            paint_nodes(m, bsdf)
        if SEAMS > 0 and seams:            # gear passes seams=False (see SURFACES)
            seam_nodes(m, bsdf, name, role)
    return m


def paint_nodes(m, bsdf):
    """--paint: base colour x 2 * (the views' detail maps, weighted, see PAINT)."""
    nodes, links = m.node_tree.nodes, m.node_tree.links

    def op(kind, a, b=None, clamp=False):
        n = nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = kind, clamp
        for sock, v in zip(n.inputs, (a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                links.new(v, sock)
            elif v is not None:
                sock.default_value = v
        return n.outputs[0]

    def vmath(op, a, b):
        n = nodes.new('ShaderNodeVectorMath')
        n.operation = op
        links.new(a, n.inputs[0])
        n.inputs[1].default_value = b
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    def image(path, interp):
        t = nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'
        t.interpolation, t.extension = interp, 'EXTEND'
        return t

    attr = {}
    for a in ('rest', 'rest_n'):
        attr[a] = nodes.new('ShaderNodeAttribute')
        attr[a].attribute_name = a
    q = vmath('SUBTRACT', attr['rest'].outputs['Vector'], PAINT_VIEWS['centre'])
    acc = wsum = None
    half = PAINT_VIEWS['depth_range'] / 2
    for v in PAINT_VIEWS['views']:
        s = PAINT_VIEWS['scale']
        uv = nodes.new('ShaderNodeCombineXYZ')
        for i, axis in enumerate(('right', 'up')):
            links.new(op('ADD', op('DIVIDE', vmath('DOT_PRODUCT', q, v[axis]), s), 0.5), uv.inputs[i])
        depth = image(os.path.join(PAINT, f"depth_{v['name']}.png"), 'Closest')
        detail = image(os.path.join(PAINT, f"detail_{v['name']}.png"), 'Linear')
        for t in (depth, detail):
            links.new(uv.outputs[0], t.inputs['Vector'])
        # this point's depth along the view, 0 (nearest) .. 1, as paint_views.py writes it; seen when the depth
        # map holds nothing nearer than it by more than 3 cm
        dn = op('DIVIDE', op('ADD', vmath('DOT_PRODUCT', q, v['forward']), half), 2 * half)
        seen = op('LESS_THAN', op('SUBTRACT', dn, depth.outputs['Color']), 0.03 / (2 * half))
        facing = op('MAXIMUM', op('MULTIPLY', vmath('DOT_PRODUCT', attr['rest_n'].outputs['Vector'],
                                                        v['forward']), -1.0), 0.0)
        w = op('MULTIPLY', op('MULTIPLY', facing, facing), seen)
        g = op('MULTIPLY', w, detail.outputs['Color'])
        acc = g if acc is None else op('ADD', acc, g)
        wsum = w if wsum is None else op('ADD', wsum, w)
    # unseen points (wsum 0) keep their colour: 0.5 * 1e-4 / 1e-4 = 0.5
    k = op('MULTIPLY', op('DIVIDE', op('ADD', acc, 0.5e-4), op('ADD', wsum, 1e-4)), 2.0)
    base = bsdf.inputs['Base Color']
    src = base.links[0].from_socket if base.is_linked else base.default_value[:3]
    links.new(_mix(nodes, links, 'MULTIPLY', 1.0, src, (1, 1, 1)), base)
    mul = base.links[0].from_node
    links.new(k, [s for s in mul.inputs if s.enabled][2])


def grime_attrs(body, gear, rig):
    """Per-vertex mesh attributes for --grime: 'rest' (rest-pose world position, the noise's coordinates) on
    every mesh, 'grime' (0..1 dirt) on the body: up from the ground to 0.4 m (feet, boots, shins), and round each
    hand (MPFB: its wrist bones; mannequin and thri-kreen: each forearm's tail, the fist)."""
    bones = rig.data.bones
    hands = ([(rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in bones
              if b.name.startswith('wrist')] or
             [(rig.matrix_world @ b.tail_local,) * 2 for b in bones if b.name.startswith('forearm')])

    def seg_dist(p, a, b):
        ab = b - a
        t = 0.0 if ab.length_squared == 0 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        return (p - (a + t * ab)).length

    for o in [*body, *gear.values()]:
        me, mw = o.data, o.matrix_world
        pos = [mw @ v.co for v in me.vertices]
        rest = me.attributes.get('rest') or me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        rest.data.foreach_set('vector', [x for p in pos for x in p])
        if PAINT and o in body:   # rest-pose world normals for paint_nodes (inverse transpose: the parts are
            # scaled); gear has none, so its facing weight is 0 and the body's views never paint it
            nm = mw.to_3x3().inverted().transposed()
            rn = me.attributes.get('rest_n') or me.attributes.new('rest_n', 'FLOAT_VECTOR', 'POINT')
            rn.data.foreach_set('vector', [x for v in me.vertices for x in (nm @ v.normal).normalized()])
        if o in body:
            val = []
            for p in pos:
                foot = max(0.0, min(1.0, (0.40 - p.z) / 0.30))
                hand = max([0.0, *(0.8 * (1 - seg_dist(p, a, b) / 0.12) for a, b in hands)])
                val.append(max(foot, hand))
            gr = me.attributes.get('grime') or me.attributes.new('grime', 'FLOAT', 'POINT')
            gr.data.foreach_set('value', val)


def cavity_attrs(body):
    """The 'cavity' point attribute (0 open .. 1 enclosed) on every body mesh, in the rest pose: the share of
    CAVITY_RAYS rays (a fixed cosine-weighted hemisphere round the vertex normal) that hit any body part within
    CAVITY_DIST. A rigid part sitting on the skin darkens the skin round it and its own underside; the result
    moves with the skin, so it does not flicker in the walk."""
    from mathutils.bvhtree import BVHTree
    trees = []
    for o in body:
        mw = o.matrix_world
        trees.append(BVHTree.FromPolygons([mw @ v.co for v in o.data.vertices],
                                          [tuple(p.vertices) for p in o.data.polygons]))
    golden = math.pi * (3 - math.sqrt(5))
    dirs = []                                  # local hemisphere (z up), cosine-weighted, Fibonacci spread
    for i in range(CAVITY_RAYS):
        r = math.sqrt((i + 0.5) / CAVITY_RAYS)
        a = i * golden
        dirs.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - r * r))))
    t0 = time.time()
    for o in body:
        me, mw = o.data, o.matrix_world
        nm = mw.to_3x3().inverted().transposed()
        val = []
        for v in me.vertices:
            n = (nm @ v.normal).normalized()
            if n.length < 0.5:
                val.append(0.0)
                continue
            rot = Vector((0, 0, 1)).rotation_difference(n).to_matrix()
            p = mw @ v.co + n * 0.002
            hits = 0
            for d in dirs:
                w = rot @ d
                if any(t.ray_cast(p, w, CAVITY_DIST)[0] is not None for t in trees):
                    hits += 1
            val.append(hits / CAVITY_RAYS)
        cav = me.attributes.get('cavity') or me.attributes.new('cavity', 'FLOAT', 'POINT')
        cav.data.foreach_set('value', val)
    print('CAVITY', sum(len(o.data.vertices) for o in body), 'verts', round(time.time() - t0, 1), 's')


def mannequin_parts():
    """The mannequin's body parts: (bone, primitive, size, centre in world, material[, rotation in degrees])."""
    skin, cloth, leather = (material('skin', (0.55, 0.32, 0.2), 'skin'), material('cloth', (0.45, 0.3, 0.12), 'major'),
                            material('leather', (0.25, 0.15, 0.08), 'leather'))
    return [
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
        ('foot.L', 'cube', (0.09, 0.22, 0.06), (0.10, -0.05, 0.03), leather),
        ('foot.R', 'cube', (0.09, 0.22, 0.06), (-0.10, -0.05, 0.03), leather),
    ]


# Thri-kreen (--body thrikreen): an insect body built from primitives on its own rig. It keeps the mannequin's
# bone names for the legs, the upper arm pair, spine and head (so every mannequin sequence keys it, with the same
# stride: the feet do not slide), and adds the lower arm pair (upper_arm2 / forearm2, the same axis conventions
# as the arms) and the abdomen behind the hips; thrikreen_pose derives their keys. About 2.0 m to the antenna tips.
THRI_BONES = {
    **{k: v for k, v in BONES.items() if not k.startswith(('upper_arm', 'forearm', 'spine', 'head'))},
    'spine': ((0, 0, 1.05), (0, 0, 1.55), 'hips'),
    'head': ((0, -0.04, 1.60), (0, -0.04, 1.84), 'spine'),
    # long gangly arms (sprite3d-thrikreen-arms-colour): the upper pair's claws hang to mid-thigh, the lower
    # pair's just above them
    'upper_arm.L': ((0.22, 0, 1.48), (0.24, 0, 1.10), 'spine'),
    'forearm.L': ((0.24, 0, 1.10), (0.23, 0, 0.68), 'upper_arm.L'),
    'upper_arm.R': ((-0.22, 0, 1.48), (-0.24, 0, 1.10), 'spine'),
    'forearm.R': ((-0.24, 0, 1.10), (-0.23, 0, 0.68), 'upper_arm.R'),
    'upper_arm2.L': ((0.17, -0.03, 1.27), (0.19, -0.03, 0.96), 'spine'),
    'forearm2.L': ((0.19, -0.03, 0.96), (0.18, -0.03, 0.62), 'upper_arm2.L'),
    'upper_arm2.R': ((-0.17, -0.03, 1.27), (-0.19, -0.03, 0.96), 'spine'),
    'forearm2.R': ((-0.19, -0.03, 0.96), (-0.18, -0.03, 0.62), 'upper_arm2.R'),
    'abdomen': ((0, 0.08, 0.98), (0, 0.34, 0.84), 'hips'),
}


def thrikreen_parts():
    """A bulky, upright mantis-like body (sprite3d-thrikreen-model-rework): a broad segmented thorax with a back
    carapace and shoulder plates on a narrow waist, a short banded abdomen behind, a forward-pointing wedge head
    with big compound eyes, mandibles and swept-back antennae, four long, thin, loosely hanging clawed arms
    (sprite3d-thrikreen-arms-colour) and digitigrade legs (knee forward, hock back, toe claws). Roles: chitin
    skin (our pal16 row 88, sandy orange, tools/pal16.py), the carapace, bands, joints and claws minor (row 89,
    rust orange-brown), a harness strap
    major, the belt leather, the eyes metal. Built from 'cone' segments between two points, spheres and cubes."""
    chitin, plate, strap, belt, eye = (material('chitin', (0.80, 0.45, 0.14), 'skin', 0.45),
                                       material('plate', (0.50, 0.22, 0.07), 'minor', 0.5),
                                       material('strap', (0.45, 0.3, 0.12), 'major'),
                                       material('belt', (0.25, 0.15, 0.08), 'leather'),
                                       material('eye', (0.12, 0.12, 0.10), 'metal', 0.25))
    parts = [
        ('hips', 'sphere', (0.15, 0.13, 0.10), (0, 0.02, 0.97), plate),
        ('spine', 'sphere', (0.11, 0.09, 0.10), (0, 0, 1.08), chitin),
        ('spine', 'cyl', (0.125, 0.105, 0.04), (0, 0, 1.07), belt),
        # thorax: a broad chitin barrel, three ridged bands, the back carapace and the shoulder plates
        ('spine', 'sphere', (0.19, 0.14, 0.24), (0, 0.01, 1.32), chitin),
        ('spine', 'sphere', (0.17, 0.125, 0.025), (0, 0.0, 1.17), plate),
        ('spine', 'sphere', (0.195, 0.145, 0.025), (0, 0.0, 1.29), plate),
        ('spine', 'sphere', (0.185, 0.14, 0.025), (0, 0.0, 1.41), plate),
        ('spine', 'sphere', (0.20, 0.09, 0.23), (0, 0.08, 1.35), plate),
        ('spine', 'sphere', (0.09, 0.09, 0.075), (0.20, 0.0, 1.48), plate),
        ('spine', 'sphere', (0.09, 0.09, 0.075), (-0.20, 0.0, 1.48), plate),
        ('spine', 'cube', (0.05, 0.25, 0.46), (0, 0, 1.30), strap, (0, 32, 0)),
        ('spine', 'cone', (0.065, 0.05), ((0, 0, 1.50), (0, -0.05, 1.63)), chitin),
        # head: a wedge pointing forward and down, a crest, compound eyes, mandibles, antennae
        ('head', 'sphere', (0.10, 0.17, 0.105), (0, -0.10, 1.69), chitin, (-25, 0, 0)),
        ('head', 'sphere', (0.035, 0.12, 0.035), (0, -0.06, 1.75), plate, (-20, 0, 0)),
        ('head', 'sphere', (0.055, 0.07, 0.065), (0.085, -0.10, 1.72), eye),
        ('head', 'sphere', (0.055, 0.07, 0.065), (-0.085, -0.10, 1.72), eye),
    ]
    for s, sgn in (('L', 1), ('R', -1)):
        x = sgn
        parts += [
            ('head', 'cone', (0.025, 0.006), ((0.04 * x, -0.19, 1.62), (0.012 * x, -0.27, 1.55)), plate),
            ('head', 'cone', (0.012, 0.007), ((0.04 * x, -0.10, 1.77), (0.11 * x, -0.02, 1.91)), plate),
            ('head', 'cone', (0.007, 0.003), ((0.11 * x, -0.02, 1.91), (0.17 * x, 0.12, 2.00)), plate),
            # upper arms: long thin segments, a knobbly elbow with a spur, a wrist joint, three long claws
            (f'upper_arm.{s}', 'cone', (0.045, 0.032), ((0.22 * x, 0, 1.48), (0.24 * x, 0, 1.10)), chitin),
            (f'upper_arm.{s}', 'sphere', (0.042, 0.042, 0.045), (0.24 * x, 0, 1.10), plate),
            (f'forearm.{s}', 'cone', (0.032, 0.022), ((0.24 * x, 0, 1.10), (0.23 * x, 0, 0.70)), chitin),
            (f'forearm.{s}', 'cone', (0.022, 0.004), ((0.24 * x, 0.03, 1.08), (0.26 * x, 0.10, 1.17)), plate),
            (f'forearm.{s}', 'sphere', (0.028, 0.028, 0.028), (0.23 * x, 0, 0.70), plate),
            (f'forearm.{s}', 'cone', (0.018, 0.003), ((0.23 * x, -0.01, 0.69), (0.25 * x, -0.06, 0.56)), plate),
            (f'forearm.{s}', 'cone', (0.018, 0.003), ((0.23 * x, -0.01, 0.69), (0.21 * x, -0.07, 0.56)), plate),
            (f'forearm.{s}', 'cone', (0.015, 0.003), ((0.23 * x, 0.01, 0.69), (0.23 * x, 0.05, 0.57)), plate),
            # lower arms: as long and thinner, two claws
            (f'upper_arm2.{s}', 'cone', (0.034, 0.025), ((0.17 * x, -0.03, 1.27), (0.19 * x, -0.03, 0.96)), chitin),
            (f'upper_arm2.{s}', 'sphere', (0.032, 0.032, 0.034), (0.19 * x, -0.03, 0.96), plate),
            (f'forearm2.{s}', 'cone', (0.025, 0.017), ((0.19 * x, -0.03, 0.96), (0.18 * x, -0.03, 0.64)), chitin),
            (f'forearm2.{s}', 'sphere', (0.022, 0.022, 0.022), (0.18 * x, -0.03, 0.64), plate),
            (f'forearm2.{s}', 'cone', (0.015, 0.003), ((0.18 * x, -0.04, 0.63), (0.20 * x, -0.08, 0.52)), plate),
            (f'forearm2.{s}', 'cone', (0.015, 0.003), ((0.18 * x, -0.04, 0.63), (0.16 * x, -0.08, 0.52)), plate),
            # digitigrade legs: the thigh forward to the knee, the shin back to the hock, the foot claws
            (f'thigh.{s}', 'cone', (0.08, 0.05), ((0.11 * x, 0, 0.95), (0.13 * x, -0.12, 0.60)), chitin),
            (f'thigh.{s}', 'sphere', (0.055, 0.055, 0.055), (0.13 * x, -0.12, 0.60), plate),
            (f'shin.{s}', 'cone', (0.058, 0.042), ((0.13 * x, -0.12, 0.60), (0.12 * x, 0.08, 0.25)), chitin),
            (f'shin.{s}', 'cone', (0.02, 0.003), ((0.12 * x, 0.0, 0.44), (0.12 * x, 0.08, 0.50)), plate),
            (f'shin.{s}', 'sphere', (0.04, 0.04, 0.04), (0.12 * x, 0.08, 0.25), plate),
            (f'shin.{s}', 'cone', (0.042, 0.03), ((0.12 * x, 0.08, 0.25), (0.11 * x, 0.0, 0.04)), chitin),
            (f'foot.{s}', 'cone', (0.026, 0.005), ((0.11 * x, 0.0, 0.03), (0.14 * x, -0.16, 0.01)), plate),
            (f'foot.{s}', 'cone', (0.026, 0.005), ((0.11 * x, 0.0, 0.03), (0.08 * x, -0.15, 0.01)), plate),
            (f'foot.{s}', 'cone', (0.02, 0.004), ((0.11 * x, 0.0, 0.03), (0.11 * x, 0.08, 0.01)), plate),
        ]
    # abdomen: a short tapering banded stub under the carapace (sprite3d-thrikreen-arms-colour: the long one
    # read as a grasshopper), chitin and carapace in turn
    for i, (y, z, r) in enumerate(((0.13, 0.96, 0.12), (0.22, 0.92, 0.12), (0.30, 0.87, 0.09), (0.35, 0.84, 0.055))):
        parts.append(('abdomen', 'sphere', (r, 0.08, r * 0.85), (0, y, z), plate if i % 2 else chitin, (-25, 0, 0)))
    return parts


# the lower arms' rest (sprite3d-thrikreen-arms-colour): hanging loose a little forward and out from the upper
# pair, elbows slightly bent, so all four long arms read (no longer folded mantis-style against the thorax)
THRI_FOLD = {'upper_arm2.L': (-12, 0, 10), 'forearm2.L': (-18, 0, 0), 'upper_arm2.R': (-12, 0, -10),
             'forearm2.R': (-18, 0, 0)}
THRI_ELBOW = -10   # the upper pair's extra forward elbow bend (forearm X), so the long arms do not hang stiff
TWO_HANDED = ('attack2h', 'jab2h')                  # keyed every frame, the left hand on the haft (grip_left)
ATTACKS = ('attack', 'jab') + TWO_HANDED


def thrikreen_pose(seq, pose):
    """The thri-kreen's own keys for the lower arm pair and the abdomen, from the mannequin pose of a sequence.
    Each lower arm hangs loose (THRI_FOLD) and follows its own side's upper arm at 80%, and the upper pair's
    elbows bend THRI_ELBOW more (not the weapon arm in the attacks); in the attacks the
    lower pair also strikes, claws forward, with the weapon arm; lying down the abdomen folds along the legs.
    The abdomen counter-swings the hips' twist, so the walk and the idle sway carry through to its tip."""
    out = dict(pose)
    for s in ('L', 'R'):
        ux, uy, uz = pose.get(f'upper_arm.{s}', (0, 0, 0))
        fx = pose.get(f'forearm.{s}', (0, 0, 0))[0]
        a, b = THRI_FOLD[f'upper_arm2.{s}'], THRI_FOLD[f'forearm2.{s}']
        # the lower pair swings with the upper one, a little behind it (gangly, out of step)
        up = (a[0] + 0.8 * ux, 0.8 * uy, a[2] + 0.8 * uz)
        fore = (min(b[0] + 0.6 * fx, -5), 0, 0)
        if not (seq in ATTACKS and s == 'R'):
            fx_, fy_, fz_ = pose.get(f'forearm.{s}', (0, 0, 0))
            out[f'forearm.{s}'] = (fx_ + THRI_ELBOW, fy_, fz_)
        if seq in ATTACKS:
            # the weapon arm's forward swing (negative X) drives both lower claws: a grab under the blow
            rx = pose.get('upper_arm.R', (0, 0, 0))[0]
            reach = max(0.0, min(1.0, -rx / 100))
            up = (a[0] - 65 * reach, 0, a[2] * (1 - reach))
            fore = (b[0] - 10 * reach, 0, 0)
        out[f'upper_arm2.{s}'], out[f'forearm2.{s}'] = up, fore
    hx, hy, hz = pose.get('hips', (0, 0, 0))
    # lying (the FLAT-based keys of die, getup, sleep, twitch): the abdomen folds down along the legs, or it
    # stands up off the ground; -X lowers its tip
    lying = pose.get('foot.L') == FLAT['foot.L']
    out['abdomen'] = ((-55 if lying else -12 if seq == 'die' else 4) - hx, -1.5 * hy, -1.5 * hz)
    return out


# --body name: (bones, parts or None for a hidden rig that only drives another body, pose derivation)
FIGURES = {'mannequin': (BONES, mannequin_parts, None), 'thrikreen': (THRI_BONES, thrikreen_parts, thrikreen_pose)}
DERIVE = None      # the --body figure's pose derivation (FIGURES), applied by animate


def build_figure(parts_too=True, figure='mannequin'):
    """A figure: an armature under the 'facing' empty (FIGURES[figure] bones), plus its body parts unless
    parts_too is False (then the armature only supplies rest axes for Retarget and is hidden)."""
    bones, make_parts, _ = FIGURES[figure]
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
    for name, (h, t, p) in bones.items():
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

    bpy.context.view_layer.update()
    for bone, kind, size, centre, mat, *rot in make_parts():
        if kind == 'cone':
            # a tapered segment: size (radius at a, radius at b), centre (a, b) its end points
            a, b = Vector(centre[0]), Vector(centre[1])
            bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=size[0], radius2=size[1], depth=(b - a).length,
                                            location=(a + b) / 2,
                                            rotation=Vector((0, 0, 1)).rotation_difference(b - a).to_euler())
        elif kind == 'cube':
            bpy.ops.mesh.primitive_cube_add(size=1, location=centre)
        elif kind == 'sphere':
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=centre, segments=16, ring_count=8)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=12, location=centre)
        o = bpy.context.active_object
        if kind != 'cone':
            o.scale = size
        if rot:
            o.rotation_euler = [math.radians(a) for a in rot[0]]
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
    paint_mpfb(body, rig)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.shade_smooth()
    LEG.update(mpfb_leg(body, rig))
    return rig


def mpfb_foot_verts(body, side):
    """World positions of the body's vertices that weigh most on side's foot or toe bones (the evaluated mesh, so
    the macro shape keys and the current pose are in). MPFB's MASK modifier (hiding the helper geometry) is off
    while measuring, so the evaluated vertices line up with the mesh's."""
    names = {g.index: g.name for g in body.vertex_groups}
    bones = body.parent.data.bones                   # the deform groups (MPFB also has region groups: body, Left)
    masks = [m for m in body.modifiers if m.type == 'MASK' and m.show_viewport]
    for m in masks:
        m.show_viewport = False
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = []
    keep = [(body.vertex_groups[m.vertex_group].index, m.invert_vertex_group) for m in masks if m.vertex_group]
    for v, ve in zip(body.data.vertices, ev.data.vertices):
        if any((i in {x.group for x in v.groups if x.weight > 0}) == inv for i, inv in keep):
            continue                                 # helper geometry the mask hides
        g = max((x for x in v.groups if names[x.group] in bones), key=lambda x: x.weight, default=None)
        n = names[g.group] if g else ''
        if n.endswith('.' + side) and n.startswith(('foot', 'toe')):
            out.append(ev.matrix_world @ ve.co)
    for m in masks:
        m.show_viewport = True
    return out


def mpfb_leg(body, rig):
    """MPFB's left leg at rest for the walk's IK (LEG): the sole's x, hip joint (upperleg01's head), knee (lowerleg01's head) and
    ankle Q (foot's head) in rig axes, and the sole's heel and toe corners (the foot vertices furthest back-down and
    front-down, as walk_feet.py picks them) relative to Q."""
    bpy.context.view_layer.update()
    bones = rig.data.bones
    hip, knee, q = (bones[b].head_local for b in ('upperleg01.L', 'lowerleg01.L', 'foot.L'))
    vs = [rig.matrix_world.inverted() @ p for p in mpfb_foot_verts(body, 'L')]
    heel = max(vs, key=lambda p: p.y - p.z)
    toe = min(vs, key=lambda p: p.y + p.z)
    sag = lambda a, b: (b.y - a.y, b.z - a.z)
    return {'hip': hip.z, 'foot_x': (heel.x + toe.x) / 2, 'thigh': sag(hip, knee), 'shin': sag(knee, q),
            'sole': {'heel': sag(q, heel), 'toe': sag(q, toe)}}


# MPFB clothing regions, one per clown-colour role: the polygon's bone (the deform bone most of its vertices
# weigh most on) picks the body part, rest-pose height (metres) cuts it. Hair is the MakeHuman 'scalp' vertex
# group (the hairline cap; the face, ears and neck stay skin) plus the back of the skull down to the nape.
MPFB_REGIONS = (('skin', (0.55, 0.32, 0.2), 'skin'), ('tunic', (0.62, 0.42, 0.16), 'major'),
                ('sleeves', (0.30, 0.36, 0.55), 'minor'), ('leather', (0.22, 0.12, 0.06), 'leather'),
                ('trousers', (0.28, 0.26, 0.22), 'armor'), ('hair', (0.12, 0.08, 0.05), 'hair'))
MPFB_TORSO = ('pelvis', 'spine', 'breast', 'clavicle', 'shoulder01')
MPFB_LEG = ('upperleg', 'lowerleg', 'foot', 'toe')
MPFB_BARE = ('neck01', 'lowerarm01.L', 'lowerarm01.R')     # these bones and their children are skin


def paint_mpfb(body, rig):
    """Give each body polygon its MPFB_REGIONS material: tunic (major) on the torso from the collar to
    mid-thigh, belt (leather) at the waist, short sleeves (minor) on the upper arms, trousers (armor) on the
    legs below the tunic, boots (leather) below mid-shin, hair on the scalp; the rest (face, neck, forearms,
    hands) is skin."""
    base = len(body.data.materials)                   # MPFB may already have given the body a material
    for name, rgb, role in MPFB_REGIONS:
        body.data.materials.append(material(name, rgb, role))
    k = {name: base + i for i, (name, _, _) in enumerate(MPFB_REGIONS)}
    deform = {b.name for b in rig.data.bones if b.use_deform}
    bare = {b.name for b in rig.data.bones
            if any(a.name in MPFB_BARE for a in [b, *b.parent_recursive])}   # bones under neck01, lowerarm01
    names = {g.index: g.name for g in body.vertex_groups}
    scalp = body.vertex_groups['scalp'].index if 'scalp' in body.vertex_groups else None
    bone, hair, arm = [], [], []
    for v in body.data.vertices:
        w = [(g.weight, names[g.group]) for g in v.groups if names[g.group] in deform]
        bone.append(max(w)[1] if w else '')
        hair.append(any(g.group == scalp and g.weight > 0.5 for g in v.groups))
        arm.append(sum(x for x, n in w if n.startswith('upperarm')) > 0.5)   # summed: a smooth sleeve edge
    mw = body.matrix_world
    for p in body.data.polygons:
        c = mw @ p.center
        vs = p.vertices
        part = max(set(bone[i] for i in vs), key=[bone[i] for i in vs].count)
        torso = part.startswith(MPFB_TORSO)
        # rest pose: the head spans y -0.17 (nose) to 0.04, z 1.44 (chin) to 1.67, eyes at z 1.55; the scalp group
        # reaches the brows, so the hairline is cut at z 1.645 over the forehead (y < -0.08): the camera looks
        # down 50 degrees, so the crown already fills most of the head and the face needs every row it can get
        if (sum(hair[i] for i in vs) * 2 > len(vs) and not (c.y < -0.08 and c.z < 1.645)
                or part == 'head' and c.y > -0.02 and c.z > 1.50):
            r = 'hair'                                # the scalp, and the back of the skull down to the nape
        elif part in bare:
            r = 'skin'                                # head, neck, forearms, hands
        elif torso and 0.90 < c.z < 0.97:
            r = 'leather'                             # belt
        elif sum(arm[i] for i in vs) * 2 > len(vs):
            r = 'sleeves'
        elif part.startswith(MPFB_LEG) and c.z < 0.30:
            r = 'leather'                             # boots
        elif c.z > 0.72 and (not part.startswith(MPFB_LEG) or abs(c.x) < 0.22):
            r = 'tunic'                               # collar and shoulders down to mid-thigh
        else:
            r = 'trousers'
        p.material_index = k[r]
    body.data.update()


# Equipment (sprite3d-equipment-overlays): each item is its own object, rendered in its own pass with the body as
# a holdout, so GemRB draws it as an IE_ANI_TWENTYTWO overlay (sprite3d.GEAR names its ITM animation code).
# gear: (anchor, [(primitive, size, offset, rotation deg)], material). An anchor is (mannequin bone, fraction
# along it); offsets and rotations are in the mannequin's rest axes (arms hanging, -Y forward, +X left) and are
# turned with the bone onto another rig (MPFB's A-pose arms). The hand point is the forearm's tail. A piece may
# name its own material (5th element; the item's material otherwise), e.g. a wooden haft under a metal head.
# Primitives: cube and cyl (unit size, along Z), sphere, cone (tip at +Z; rotation X 90 points it forward, -Y),
# dome. One-handed weapons point forward from the fist (-Y), the long hafted ones (spear, halberd, staff) too, with
# 0.4-0.5 m behind the hand; bow and crossbow sit in the left hand, the bow's limbs along Y so it stands upright
# when the arm aims forward (seq_shoot), its tips bent towards the archer (+Z); the sling's strap hangs from the fist.
WOOD = ('wood', (0.35, 0.22, 0.1), 'leather')
GEAR = {
    'sword': (('forearm.R', 1.0), [('cube', (0.035, 0.66, 0.05), (0, -0.37, -0.02), (0, 0, 0)),     # blade
                                   ('cube', (0.20, 0.035, 0.04), (0, -0.05, -0.02), (0, 0, 0))],    # guard
              ('metal', (0.62, 0.62, 0.66), 'metal')),
    'shortsword': (('forearm.R', 1.0), [('cube', (0.035, 0.42, 0.045), (0, -0.26, -0.02), (0, 0, 0)),
                                        ('cube', (0.15, 0.03, 0.035), (0, -0.05, -0.02), (0, 0, 0))],
                   ('metal', (0.62, 0.62, 0.66), 'metal')),
    'dagger': (('forearm.R', 1.0), [('cube', (0.03, 0.24, 0.035), (0, -0.16, -0.02), (0, 0, 0)),
                                    ('cube', (0.09, 0.025, 0.03), (0, -0.04, -0.02), (0, 0, 0))],
               ('metal', (0.62, 0.62, 0.66), 'metal')),
    'axe': (('forearm.R', 1.0), [('cyl', (0.022, 0.022, 0.62), (0, -0.25, -0.02), (90, 0, 0), WOOD),  # haft
                                 ('cube', (0.03, 0.15, 0.20), (0, -0.50, 0.06), (0, 0, 0))],        # head
            ('metal', (0.55, 0.55, 0.58), 'metal')),
    'mace': (('forearm.R', 1.0), [('cyl', (0.02, 0.02, 0.50), (0, -0.20, -0.02), (90, 0, 0), WOOD),
                                  ('sphere', (0.065, 0.065, 0.065), (0, -0.47, -0.02), (0, 0, 0)),
                                  ('cube', (0.17, 0.04, 0.04), (0, -0.47, -0.02), (0, 0, 0)),        # flanges
                                  ('cube', (0.04, 0.04, 0.17), (0, -0.47, -0.02), (0, 0, 0))],
             ('metal', (0.55, 0.55, 0.58), 'metal')),
    'spear': (('forearm.R', 1.0), [('cyl', (0.018, 0.018, 1.70), (0, -0.45, -0.02), (90, 0, 0), WOOD),
                                   ('cone', (0.035, 0.035, 0.20), (0, -1.40, -0.02), (90, 0, 0))],
              ('metal', (0.62, 0.62, 0.66), 'metal')),
    'halberd': (('forearm.R', 1.0), [('cyl', (0.02, 0.02, 1.70), (0, -0.45, -0.02), (90, 0, 0), WOOD),
                                     ('cube', (0.025, 0.16, 0.24), (0, -1.15, 0.10), (0, 0, 0)),     # blade
                                     ('cube', (0.02, 0.05, 0.10), (0, -1.15, -0.10), (0, 0, 0)),     # back hook
                                     ('cone', (0.03, 0.03, 0.18), (0, -1.38, -0.02), (90, 0, 0))],   # spike
                ('metal', (0.55, 0.55, 0.58), 'metal')),
    'staff': (('forearm.R', 1.0), [('cyl', (0.022, 0.022, 1.70), (0, -0.35, -0.02), (90, 0, 0))], WOOD),
    'bow': (('forearm.L', 1.0), [('cyl', (0.016, 0.016, 0.66), (0, -0.32, 0.06), (79, 0, 0)),      # upper limb
                                 ('cyl', (0.016, 0.016, 0.66), (0, 0.32, 0.06), (-79, 0, 0)),      # lower limb
                                 ('cube', (0.03, 0.10, 0.035), (0, 0, 0), (0, 0, 0))], WOOD),      # grip
    'crossbow': (('forearm.L', 1.0), [('cube', (0.05, 0.05, 0.55), (0, 0, 0.05), (0, 0, 0), WOOD),  # stock
                                      ('cube', (0.56, 0.035, 0.035), (0, 0, -0.19), (0, 0, 0))],   # prod
                 ('metal', (0.55, 0.55, 0.58), 'metal')),
    'sling': (('forearm.R', 1.0), [('cyl', (0.006, 0.006, 0.36), (0, 0, -0.18), (0, 0, 0)),         # strap
                                   ('sphere', (0.035, 0.025, 0.035), (0, 0, -0.38), (0, 0, 0))],   # pouch
              ('leather', (0.3, 0.2, 0.1), 'leather')),
    # chatkcha (sprite3d-thrikreen-gear): the thri-kreen's crystal throwing wedge, a flat hub with three blades
    # in the plane of the forearm's swing (Y-Z), one pointing forward from the fist; ITM animation code CK
    'chatkcha': (('forearm.R', 1.0), [('cyl', (0.05, 0.05, 0.02), (0, -0.11, -0.02), (0, 90, 0)),      # hub
                                      *[('cone', (0.008, 0.04, 0.16), (0, -0.11 - 0.11 * math.sin(math.radians(a)),
                                                                        -0.02 + 0.11 * math.cos(math.radians(a))),
                                         (a, 0, 0)) for a in (90, 210, 330)]],                       # blades
                 ('crystal', (0.70, 0.72, 0.75), 'metal')),
    'shield': (('forearm.L', 0.55), [('cyl', (0.24, 0.24, 0.035), (0.08, 0, 0), (0, 90, 0))],
               ('leather', (0.35, 0.22, 0.1), 'leather')),
    'helmet': (('head', 0.0), [('dome', (0.150, 0.155, 0.16), (0, 0.005, 0.135), (0, 0, 0))],
               ('metal', (0.5, 0.5, 0.52), 'metal')),
}
# Athasian gear meshes in place of the primitives (sprite3d-kiln-athasian-gear, replacing CC0 picks from
# art-free-gear-adopt; CC0 files kept in art/gear3d/ until kiln meshes are accepted, see art/gear3d/CREDITS.md):
# item -> (file under art/gear3d, fit mode, {face class: Athasian material}). gear_object builds the primitive
# placeholder, fits the mesh into its frame (free_gear.fit) and gives each face class one of FREE_MATS. The item's
# hard-class material keeps the item's material name (render_items.py recolours by it) and the source colours go.
GEAR3D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'gear3d')
FREE_GEAR = {
    'sword': ('kiln_sword.glb', 'grip', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
    'axe': ('kiln_axe.glb', 'grip', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
    'spear': ('kiln_spear.glb', 'grip', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
    'bow': ('kiln_bow.glb', 'center', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
    'shield': ('kiln_shield.glb', 'center', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
}
# Athasian material -> (rgb, clown-colour role, roughness): obsidian the metal role, bone minor, wood leather
FREE_MATS = {'obsidian': ((0.025, 0.022, 0.03), 'metal', 0.12), 'bone': ((0.78, 0.66, 0.46), 'minor', 0.55),
             'wood': ((0.35, 0.22, 0.1), 'leather', 0.75)}
# --gear all: every item; --gear weapons: no shield or helmet (thri-kreen wear neither, sprite3d-thrikreen-gear)
GEAR_SETS = {'all': lambda: list(GEAR), 'weapons': lambda: [g for g in GEAR if g not in ('shield', 'helmet')]}
# mannequin bone -> ((first, last bone of the target rig's span: its head-to-tail is compared with the mannequin
# bone's, and frac runs along it), grip bone or None). MPFB splits the forearm in two (lowerarm01 ends mid-forearm)
# and has a hand: an anchor at the forearm's tail (frac 1.0, the mannequin's hand point) goes to the grip bone's
# tail instead (metacarpal2, the base of the middle finger, where a fist closes round a hilt) and follows that bone.
MPFB_GEAR_BONES = {'forearm.R': (('lowerarm01.R', 'lowerarm02.R'), 'metacarpal2.R'),
                   'forearm.L': (('lowerarm01.L', 'lowerarm02.L'), 'metacarpal2.L'), 'head': (('head', 'head'), None)}


def build_gear(man, rig, bone_map, names):
    """The listed GEAR items, parented to rig's bones -> {name: object}. man: the mannequin armature (rest axes)."""
    bpy.context.view_layer.update()
    out = {}
    for name in GEAR_SETS[names[0]]() if names[:1] and names[0] in GEAR_SETS else names:
        (mbone, frac), _, _ = GEAR[name]
        mb = man.data.bones[mbone]
        m_head, m_tail = man.matrix_world @ mb.head_local, man.matrix_world @ mb.tail_local
        (first, last), grip = bone_map.get(mbone, ((mbone, mbone), None))
        tb = rig.data.bones[last]
        t_head, t_tail = rig.matrix_world @ rig.data.bones[first].head_local, rig.matrix_world @ tb.tail_local
        q = (m_tail - m_head).rotation_difference(t_tail - t_head)
        scale = (t_tail - t_head).length / (m_tail - m_head).length if mbone == 'head' else 1.0
        anchor = t_head + (t_tail - t_head) * frac
        if grip and frac == 1.0:
            tb = rig.data.bones[grip]
            anchor = rig.matrix_world @ tb.tail_local
        o = gear_object(name, scale)
        o.matrix_world = Matrix.Translation(anchor) @ q.to_matrix().to_4x4()
        bpy.context.view_layer.update()
        world = o.matrix_world.copy()
        pb = rig.pose.bones[tb.name]
        tail = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
        o.parent, o.parent_type, o.parent_bone = rig, 'BONE', tb.name
        o.matrix_parent_inverse = tail.inverted()
        o.matrix_world = world
        out[name] = o
    return out


def gear_object(name, scale=1.0, recolour=None):
    """GEAR item `name` as one mesh object in its own (mannequin rest) axes, the hand point at the origin, linked to
    the scene. recolour: {material name: rgb} overrides (render_items.py's bone and wood variants)."""
    import bmesh
    _, pieces, item_mat = GEAR[name]
    mats = list(dict.fromkeys([item_mat] + [p[4] for p in pieces if len(p) > 4]))
    bm = bmesh.new()
    for kind, size, off, rot, *pmat in pieces:
        local = (Matrix.Translation(Vector(off) * scale)
                 @ (Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y')
                    @ Matrix.Rotation(math.radians(rot[0]), 4, 'X'))
                 @ Matrix.Diagonal((*(s * scale for s in size), 1)))
        piece = bmesh.new()
        if kind == 'cube':
            bmesh.ops.create_cube(piece, size=1)
        elif kind in ('cyl', 'cone'):
            bmesh.ops.create_cone(piece, cap_ends=True, segments=16, radius1=1,
                                  radius2=1 if kind == 'cyl' else 0, depth=1)
        elif kind == 'sphere':
            bmesh.ops.create_uvsphere(piece, u_segments=16, v_segments=8, radius=1)
        else:                                   # dome: the upper half of a sphere, open at the bottom
            bmesh.ops.create_uvsphere(piece, u_segments=16, v_segments=8, radius=1)
            bmesh.ops.delete(piece, geom=[v for v in piece.verts if v.co.z < -0.01], context='VERTS')
        bmesh.ops.transform(piece, matrix=local, verts=piece.verts)
        for f in piece.faces:
            f.material_index = mats.index(pmat[0] if pmat else item_mat)
        tmp = bpy.data.meshes.new('tmp')
        piece.to_mesh(tmp)
        piece.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if name in FREE_GEAR:
        mesh = free_mesh(name, mesh, item_mat[0], recolour)
    else:
        for mname, rgb, role in mats:
            mesh.materials.append(material(mname, (recolour or {}).get(mname, rgb), role, seams=False))
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def free_mesh(name, ph, hard_name, recolour):
    """FREE_GEAR item `name`'s mesh fitted into the placeholder mesh ph (which is removed) -> the new mesh. The
    hard-class material is named hard_name, so recolour {name: rgb} reaches it as it reached the placeholder's."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import free_gear
    fname, mode, matmap = FREE_GEAR[name]
    ph_verts = [v.co.copy() for v in ph.vertices]
    bpy.data.meshes.remove(ph)
    verts, faces, cls = free_gear.import_model(os.path.normpath(os.path.join(GEAR3D, fname)))
    verts, _ = free_gear.fit(name, mode, ph_verts, verts)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    order = list(dict.fromkeys(matmap[c] for c in ('hard', 'soft', 'accent')))
    for kind in order:
        rgb, role, rough = FREE_MATS[kind]
        mname = hard_name if kind == matmap['hard'] else kind
        rgb = (recolour or {}).get(mname, rgb)
        m = material(mname, rgb, role, rough, seams=False)
        if kind != 'obsidian' and GRIME <= 0 and not PAINT and (recolour or {}).get(mname) is None:
            grain(m, kind, rgb)
        mesh.materials.append(m)
    for p, c in zip(mesh.polygons, cls):
        p.material_index = order.index(matmap[c])
    mesh.update()
    return mesh


def grain(m, kind, rgb):
    """Bone's mottling (noise) or wood's rings (wave) on m's base colour, between 0.7x and 1.1x rgb."""
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexNoise' if kind == 'bone' else 'ShaderNodeTexWave')
    tex.inputs['Scale'].default_value = 6.0 if kind == 'bone' else 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*(0.7 * c for c in rgb), 1)
    ramp.color_ramp.elements[1].color = (*(min(1.0, 1.1 * c) for c in rgb), 1)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])


class Retarget:
    """Plays the mannequin's key poses on another rig. Both rigs face -Y with their left at +X. A mannequin bone's
    pose is its accumulated rotation in armature axes, G = G_parent Ms E Ms^-1 (Ms its rest orientation, E its
    local rotation). The mapped bone gets the armature orientation G B Md, Md its rest orientation and B a fixed
    rest correction (MPFB_ARM_DOWN: the A-pose arm turned to hang straight); its local rotation is solved from its
    parent's pose, walking the target rig from the root, so a correction on one bone (the upper arm) is not carried
    into its children's (the forearm's) and bones between two mapped ones (MPFB's shoulder and twist bones) follow
    their parent at rest."""

    def __init__(self, src, dst, mapping, rest_dirs):
        mapping = {s: d for s, d in mapping.items() if d in dst.data.bones}   # a rig without feet keeps them still
        self.src, self.dst, self.mapping = src, dst, mapping
        self.of = {d: s for s, d in mapping.items()}
        self.ms = {b.name: b.matrix_local.to_3x3() for b in src.data.bones}
        self.md = {b.name: b.matrix_local.to_3x3() for b in dst.data.bones}
        self.want = {}                                       # mapped bone -> corrected rest orientation B Md
        for d in mapping.values():
            b, base = dst.data.bones[d], Matrix.Identity(3)
            if d in rest_dirs:
                base = (b.tail_local - b.head_local).normalized().rotation_difference(
                    Vector(rest_dirs[d]).normalized()).to_matrix()
            self.want[d] = base @ self.md[d]
            dst.pose.bones[d].rotation_mode = 'QUATERNION'

    def key(self, frame, rot, obj_rot, obj_z):
        for name, quat in self.solve(rot).items():
            pb = self.dst.pose.bones[name]
            pb.rotation_quaternion = quat
            pb.keyframe_insert('rotation_quaternion', frame=frame)
        key_object(self.dst, frame, obj_rot, obj_z)

    def fk(self, rot):
        """-> point(bone, rest point): where a point of the target rig's bone goes in this key pose (armature
        axes), without keying or Blender's depsgraph (grip_left solves on it)."""
        orient, _ = self.solve(rot, True)
        bones = self.dst.data.bones

        def point(s, p):
            b = bones[s]
            h = b.head_local
            return ((point(b.parent.name, h) if b.parent else h)
                    + orient[s] @ self.md[s].inverted() @ (Vector(p) - h))
        return point

    def solve(self, rot, orient=False):
        """-> {mapped bone: local rotation quaternion}; orient: (every bone's armature orientation, that)."""
        from mathutils import Euler
        g, out, poses = {}, {}, {}                          # mannequin bone -> G

        def glob(s):
            if s not in g:
                b = self.src.data.bones[s]
                e = Euler([math.radians(a) for a in rot.get(s, (0, 0, 0))], 'XYZ').to_matrix()
                g[s] = (glob(b.parent.name) if b.parent else Matrix.Identity(3)) @ self.ms[s] @ e @ self.ms[s].inverted()
            return g[s]

        def walk(b, parent_pose):
            # the bone's armature orientation with an identity local rotation, then the rotation that turns it
            # into the wanted one
            rest = parent_pose @ self.md[b.parent.name].inverted() @ self.md[b.name] if b.parent else self.md[b.name]
            pose = rest
            if b.name in self.of:
                pose = glob(self.of[b.name]) @ self.want[b.name]
                out[b.name] = (rest.inverted() @ pose).to_quaternion()
            poses[b.name] = pose
            for c in b.children:
                walk(c, pose)

        for b in self.dst.data.bones:
            if not b.parent:
                walk(b, None)
        return (poses, out) if orient else out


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


# Pose conventions (Euler XYZ degrees in each bone's rest axes; the figure faces -Y, its left is +X):
#   hips/spine/head (pointing up): +X leans forward, Y twists about the vertical, Z leans sideways
#   arms/legs (pointing down): +X swings the limb backward, -X forward; a forearm bends at -X, a shin at +X
#   upper_arm.L +Z / upper_arm.R -Z hold the arms out from the body; foot +X lifts the toes
# Keys are Bezier-interpolated by Blender, so every move eases in and out; snappy moves get a key on each side.
REST = {'upper_arm.L': (0, 0, 4), 'upper_arm.R': (0, 0, -4), 'forearm.L': (-8, 0, 0), 'forearm.R': (-20, 0, 0)}
READY = {**REST, 'upper_arm.R': (-30, 0, -10), 'forearm.R': (-40, 0, 0), 'spine': (5, 0, 0),
         'thigh.L': (-8, 0, 0), 'shin.L': (8, 0, 0), 'thigh.R': (6, 0, 0), 'shin.R': (4, 0, 0)}
# lying on the back, fallen toward screen left (FALL axes: see key_object); arms along the body: overhead ones
# made the lying figure about 140 px long, past a 256 px frame
FLAT = {'upper_arm.L': (-15, 0, 25), 'upper_arm.R': (-15, 0, -25), 'forearm.L': (-20, 0, 0),
        'forearm.R': (-20, 0, 0), 'head': (-10, 0, 0), 'thigh.L': (0, 0, 6), 'thigh.R': (0, 0, -4),
        'foot.L': (-20, 0, 0), 'foot.R': (-25, 0, 0)}
LIE = ((0, -88, 0), 0.12)


def wave(k, n, phase=0.0):
    return math.sin(2 * math.pi * k / n + phase)


def seq_stand(n):
    """Idle loop: breathing and a slow weight shift from foot to foot."""
    keys = []
    for k in range(0, n + 1, n // 4):
        b, w = wave(k, n), wave(k, n, math.pi / 2)
        keys.append((k, {**REST, 'spine': (1.5 + 1.5 * b, 0, 0), 'head': (-1 - b, 0, 0),
                         'hips': (0, 0, 2 * w), 'thigh.L': (0, 0, -2 * w), 'thigh.R': (0, 0, -2 * w),
                         'upper_arm.L': (-2 * b, 0, 4 + 1.5 * b), 'upper_arm.R': (2 * b, 0, -4 - 1.5 * b)}))
    return keys


def seq_headturn(n):
    """SC: the idle head turn: a look over one shoulder, then the other, the shoulders following a little."""
    look = lambda a: {**REST, 'head': (0, a, 0), 'spine': (1, a / 4, 0), 'hips': (0, 0, a / 15)}
    return [(0, look(0)), (3, look(38)), (5, look(36)), (8, look(-32)), (10, look(-30)), (n, look(0))]


# Walk speed in game (sprite3d-walk-speed-ingame, GemRB 0.9.5 Movable::DoStep / Map::NormalizeDeltas): an
# actor at moverate 9 (the PCs', and the rendered figures' moverate.2da row, build_game.py) moves ceil(2 * 566 /
# (1500 // 9)) = 7 px per AI tick east-west and ceil(1.5 * 566 / 166) = 6 px north-south, 15 ticks a second, and
# the walk plays one frame per tick (15 fps). On our camera that is 7 / (PPM / STRETCH) = 0.128 m east-west and
# 6 / (PPM * sin(ELEV)) = 0.131 m north-south per frame (diagonals ~0.126): the planted foot moves back this much
# per frame, whatever the frame count. 12 frames: a 1.54 m stride, 2.5 steps a second.
WALK_PX_PER_TICK = 7
WALK_STANCE = 0.6            # share of the cycle a foot is on the ground (heel strike to toe-off)
# the leg the walk's IK solves, in the sagittal plane (y back, z up), at rest: the hip joint's height, the sole's x
# (the pelvis twist about the vertical moves the planted foot by it; MPFB's legs splay out to the ankle), the
# thigh (hip joint to knee) and the shin (knee to the foot bone's head Q, the ankle pivot) as (y, z) vectors, and
# the sole's heel and toe relative to Q. The mannequin's, from BONES (the foot part spans y -0.16..+0.06, z 0..0.06;
# Q lies 0.04 m behind the shin bone's line); build_mpfb measures MPFB's (mpfb_leg: its thigh leans forward, its
# legs splay out, its sole is a rounded mesh), so its stride is solved on its own legs: Retarget then plays the
# same rotations on them (sprite3d-walk-ik-mpfb: a fixed heel or toe vertex on the ground moves 0.127-0.128 m).
LEG = {'hip': 0.95, 'foot_x': BONES['foot.L'][0][0], 'thigh': (0.0, -0.43), 'shin': (0.04, -0.49),
       'sole': {'heel': (0.02, -0.03), 'toe': (-0.20, -0.03)}}


def _toes_up(v, psi):
    """Rotate a foot-relative (y, z) vector by the foot's pitch psi (radians, toes up positive)."""
    return v[0] * math.cos(psi) + v[1] * math.sin(psi), -v[0] * math.sin(psi) + v[1] * math.cos(psi)


def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def walk_foot(u, n, v):
    """The foot of a leg at cycle phase u (0 = heel strike): (Q's (y, z) relative to the hip joint's ground point,
    its pitch in radians), with the heel strike at y = 0 (walk_leg_keys centres the stance). On the ground the
    heel, then the flat foot, then the toe moves back exactly v per frame; in the swing Q arcs forward."""
    t_st = WALK_STANCE * n
    SOLE = LEG['sole']
    flat0, flat1 = 0.15 * t_st, 0.55 * t_st          # heel strike .. foot flat .. heel lifts .. toe-off
    hs_psi, to_psi = math.radians(14), math.radians(-34)

    def stance(t):
        if t <= flat0:
            psi, pt, y = hs_psi * (1 - _ease(t / flat0)), 'heel', v * t
        elif t <= flat1:
            psi, pt, y = 0.0, 'heel', v * t
        else:
            psi, pt, y = to_psi * _ease((t - flat1) / (t_st - flat1)), 'toe', v * t + SOLE['toe'][0] - SOLE['heel'][0]
        ry, rz = _toes_up(SOLE[pt], psi)
        return (y - ry, -rz), psi

    t = (u % 1.0) * n
    if t <= t_st:
        return stance(t)
    (y0, z0), p0 = stance(t_st)
    (y1, z1), p1 = stance(0.0)                        # relative to the hip the next heel strike is the last one's
    w =(t - t_st) / (n - t_st)
    e = _ease(w)
    return (y0 + (y1 - y0) * e, z0 + (z1 - z0) * e + 0.11 * math.sin(math.pi * w)), p0 + (p1 - p0) * _ease(1.6 * w)


def walk_leg_ik(hip_z, q):
    """Planar two-bone IK: thigh and shin X rotations (degrees, + swings back) putting Q at q (y, z), the hip
    joint at (0, hip_z); the knee bends forward. Each bone's rest direction in LEG (angle from straight down,
    + back) is taken off, so the rotations turn the rest leg into the solved one."""
    (ty, tz), (sy, sz) = LEG['thigh'], LEG['shin']
    l_t, l_s = math.hypot(ty, tz), math.hypot(sy, sz)
    dy, dz = q[0], hip_z - q[1]
    d = min(math.hypot(dy, dz), leg_reach() - 1e-4)
    toward = math.atan2(dy, dz)                       # hip-to-Q direction, from straight down, + back
    at_hip = math.acos(max(-1.0, min(1.0, (l_t ** 2 + d * d - l_s ** 2) / (2 * l_t * d))))
    a = toward - at_hip                               # the thigh's direction
    ky, kz = l_t * math.sin(a), hip_z - l_t * math.cos(a)
    thigh = a - math.atan2(ty, -tz)
    shin = math.atan2(q[0] - ky, kz - q[1]) - math.atan2(sy, -sz) - thigh
    return math.degrees(thigh), math.degrees(shin)


def leg_reach():
    return math.hypot(*LEG['thigh']) + math.hypot(*LEG['shin'])


def seq_walk(n):
    """A key on every frame, the legs by IK so the feet do not slide in game: each foot lands on its heel toes up,
    rolls flat and pushes off from its toe while its ground contact moves back exactly the game's walk speed per
    frame (WALK_PX_PER_TICK), then swings forward lifted; the hips ride as high as the planted legs reach (a
    slight rise mid-stance), the pelvis twists with the forward leg and rolls over the standing one, the chest
    and arms counter-swing. Change the frame count freely: the stride follows it."""
    v = WALK_PX_PER_TICK * STRETCH / PPM
    reach = leg_reach() * 0.995
    hip_max = lambda q: q[1] + math.sqrt(max(0.0, reach ** 2 - q[0] ** 2))
    # place the stance under the hip so the hips stand equally high where Q lands and where it leaves the ground
    land, leave = walk_foot(0.0, n, v)[0], walk_foot(WALK_STANCE, n, v)[0]
    lo, hi = -leave[0], -land[0]
    for _ in range(40):
        shift = (lo + hi) / 2
        if hip_max((land[0] + shift, land[1])) < hip_max((leave[0] + shift, leave[1])):
            lo = shift
        else:
            hi = shift
    keys = []
    for k in range(n + 1):
        s, c = wave(k, n, math.pi / 2), wave(k, n, math.pi)  # s > 0: the left leg forward; c > 0 it swings forward
        twist, roll = 6 * s, 3 * c
        feet = {}
        hip_z = LEG['hip'] - 0.01
        for side, sgn, ph in (('L', 1, 0.0), ('R', -1, 0.5)):
            u = (k / n + ph) % 1.0
            (qy, qz), psi = walk_foot(u, n, v)
            # the pelvis twist turns the leg about the vertical, moving the planted sole along y; Q relative to it
            # and the pelvis roll about the forward axis lifts or lowers it
            q = (qy + shift - sgn * LEG['foot_x'] * math.sin(math.radians(twist)),
                 qz - sgn * LEG['foot_x'] * math.sin(math.radians(roll)))
            feet[side] = (q, psi)
            if u <= WALK_STANCE:
                hip_z = min(hip_z, hip_max(q))
        pose = {'spine': (4, -9 * s, 0), 'hips': (0, twist, roll), 'head': (-3, 3 * s, 0)}
        for side, sgn in (('L', 1), ('R', -1)):
            q, psi = feet[side]
            thigh, shin = walk_leg_ik(hip_z, q)
            pose[f'thigh.{side}'] = (thigh, 0, 0)
            pose[f'shin.{side}'] = (shin, 0, 0)
            pose[f'foot.{side}'] = (math.degrees(psi) + thigh + shin, 0, 0)   # foot +X lifts the toes
            ss = sgn * s
            pose[f'upper_arm.{side}'] = (22 * ss, 0, sgn * 5)
            pose[f'forearm.{side}'] = (-12 - 14 * max(0, -ss) - (8 if side == 'R' else 0), 0, 0)
        keys.append((k, pose, (0, 0, 0), hip_z - LEG['hip']))
    return keys


def seq_attack(n):
    """A1: overhead slash with anticipation (a twist back), the strike on one frame, follow-through, recovery."""
    windup = {**READY, 'upper_arm.R': (-100, 0, -20), 'forearm.R': (-70, 0, 0), 'spine': (0, -15, 0),
              'hips': (0, -6, 0), 'upper_arm.L': (-20, 0, 15)}
    raised = {**windup, 'upper_arm.R': (-160, 0, -15), 'forearm.R': (-45, 0, 0), 'spine': (-6, -25, -4),
              'head': (-6, 10, 0), 'thigh.L': (-15, 0, 0), 'shin.L': (10, 0, 0), 'thigh.R': (10, 0, 0)}
    strike = {**raised, 'upper_arm.R': (-105, 0, 0), 'forearm.R': (-15, 0, 0), 'spine': (8, 10, 8),
              'hips': (0, 4, 0), 'head': (4, -4, 0), 'thigh.L': (-25, 0, 0), 'shin.L': (20, 0, 0)}
    struck = {**strike, 'upper_arm.R': (-50, 0, 10), 'forearm.R': (-5, 0, 0), 'spine': (18, 25, 15),
              'hips': (0, 10, 0), 'upper_arm.L': (10, 0, 25), 'thigh.L': (-32, 0, 0), 'shin.L': (28, 0, 0),
              'thigh.R': (18, 0, 0), 'foot.R': (-15, 0, 0)}
    through = {**struck, 'upper_arm.R': (-35, 0, 18), 'spine': (20, 30, 15), 'head': (8, -8, 0)}
    return [(0, READY), (2, windup), (4, raised), (5, strike, (0, 0, 0), -0.03), (6, struck, (0, 0, 0), -0.05),
            (8, through, (0, 0, 0), -0.04), (n, READY)]


def seq_jab(n):
    """A2: draw the blade back to the hip, lunge and thrust, hold, step back."""
    back = {**READY, 'upper_arm.R': (15, 0, -15), 'forearm.R': (-95, 0, 0), 'spine': (0, -18, 0),
            'hips': (0, -8, 0), 'upper_arm.L': (-25, 0, 15)}
    thrust = {**READY, 'upper_arm.R': (-85, 0, -5), 'forearm.R': (-5, 0, 0), 'spine': (14, 20, 0),
              'hips': (0, 8, 0), 'upper_arm.L': (25, 0, 20), 'forearm.L': (-30, 0, 0), 'thigh.L': (-38, 0, 0),
              'shin.L': (35, 0, 0), 'thigh.R': (22, 0, 0), 'shin.R': (6, 0, 0), 'foot.R': (-20, 0, 0)}
    return [(0, READY), (3, back), (5, thrust, (0, 0, 0), -0.06), (6, thrust, (0, 0, 0), -0.06), (n, READY)]


# Two-handed key poses: both fists stay in front of the chest, within the left arm's reach of the right fist (the
# torso turned right, spine and hips Y negative, brings the left shoulder forward). The right arm comes in across
# the body by Z while it hangs and by Y (a yaw) once raised; the left arm keeps REST's and is solved per frame.
READY2H = {**READY, 'upper_arm.R': (-30, 0, -50), 'spine': (5, -20, 0), 'hips': (0, -8, 0)}


def seq_attack2h(n):
    """A2 / A4: the two-handed overhead chop: raise the weapon over the head (it points back), swing both fists
    down in front of the body to the belt (the haft points forward), follow through bent over, recover."""
    windup = {**READY2H, 'upper_arm.R': (-105, -55, -10), 'forearm.R': (-30, 0, 0), 'spine': (0, -28, 0),
              'hips': (0, -10, 0), 'head': (-6, 10, 0)}
    raised = {**windup, 'upper_arm.R': (-128, -50, -5), 'forearm.R': (-25, 0, 0), 'spine': (-2, -28, 0),
              'head': (-8, 5, 0), 'thigh.L': (-15, 0, 0), 'shin.L': (10, 0, 0), 'thigh.R': (10, 0, 0)}
    strike = {**raised, 'upper_arm.R': (-110, -35, -10), 'forearm.R': (-25, 0, 0), 'spine': (10, -12, 0),
              'hips': (0, -4, 0), 'head': (4, 0, 0), 'thigh.L': (-25, 0, 0), 'shin.L': (20, 0, 0)}
    struck = {**strike, 'upper_arm.R': (-45, -20, -40), 'forearm.R': (-20, 0, 0), 'spine': (25, -10, 0),
              'hips': (0, 0, 0), 'thigh.L': (-32, 0, 0), 'shin.L': (28, 0, 0), 'thigh.R': (18, 0, 0),
              'foot.R': (-15, 0, 0)}
    through = {**struck, 'upper_arm.R': (-25, -10, -45), 'forearm.R': (-15, 0, 0), 'spine': (28, -8, 0)}
    return [(0, READY2H), (2, windup), (4, raised), (5, strike, (0, 0, 0), -0.03), (6, struck, (0, 0, 0), -0.05),
            (8, through, (0, 0, 0), -0.04), (n, READY2H)]


def seq_jab2h(n):
    """A6: the two-handed thrust: draw the weapon back to the hip, lunge and drive it forward, hold, step back."""
    back = {**READY2H, 'upper_arm.R': (30, -20, -35), 'forearm.R': (-60, 0, 0), 'spine': (0, -28, 0),
            'hips': (0, -12, 0)}
    thrust = {**READY2H, 'upper_arm.R': (-35, -25, -45), 'forearm.R': (-10, 0, 0), 'spine': (16, -10, 0),
              'hips': (0, 0, 0), 'thigh.L': (-38, 0, 0), 'shin.L': (35, 0, 0), 'thigh.R': (22, 0, 0),
              'shin.R': (6, 0, 0), 'foot.R': (-20, 0, 0)}
    return [(0, READY2H), (3, back), (5, thrust, (0, 0, 0), -0.06), (6, thrust, (0, 0, 0), -0.06), (n, READY2H)]


# The left hand's grip on a two-handed weapon: a point in the right fist's GEAR axes (the mannequin's rest axes at
# the forearm.R tail; the weapon points -Y), GRIP2 metres behind the fist along the haft. One point for every
# weapon (the body BAM is shared by all of them): close enough behind the fist to stay on a two-handed sword's
# hilt, on the halberd's and staff's haft (0.35-0.40 m of it behind the fist).
GRIP2 = (0.0, 0.16, -0.02)


def arm_fk(arm, rot):
    """Posed points of a figure's rig (armature axes) for a key pose, without Blender's depsgraph -> point(bone,
    rest point). A bone turns about its head by G = G_parent Ms E Ms^-1 (as Retarget.glob)."""
    from mathutils import Euler
    bones, g = arm.data.bones, {}

    def glob(s):
        if s not in g:
            b = bones[s]
            ms = b.matrix_local.to_3x3()
            e = Euler([math.radians(a) for a in rot.get(s, (0, 0, 0))], 'XYZ').to_matrix()
            g[s] = (glob(b.parent.name) if b.parent else Matrix.Identity(3)) @ ms @ e @ ms.inverted()
        return g[s]

    def point(s, p):
        b = bones[s]
        h = b.head_local
        return (point(b.parent.name, h) if b.parent else h) + glob(s) @ (Vector(p) - h)
    return point


GRIP = None        # (fk(pose) -> point(bone, rest point), left hand point, haft point): set by main, used by animate


def grip_points(arm, rig=None):
    """-> GRIP, at rest (before animate): for the mannequin's own rig, its left forearm's tail (the hand point) and
    GRIP2 at the right one's (the gear's frame is its rest axes); for another rig the mannequin drives (TARGET),
    its left grip bone's tail and GRIP2 in the frame build_gear gives a right-hand item there (a staff built to
    measure it, then removed, so the body pass without gear is posed the same as the gear passes)."""
    if rig is None:
        fr, fl = arm.data.bones['forearm.R'], arm.data.bones['forearm.L']
        return (lambda r: arm_fk(arm, r), ('forearm.L', fl.tail_local), ('forearm.R', fr.tail_local + Vector(GRIP2)))
    o = build_gear(arm, rig, MPFB_GEAR_BONES, ['staff'])['staff']
    bpy.context.view_layer.update()
    haft, bone = rig.matrix_world.inverted() @ o.matrix_world @ Vector(GRIP2), o.parent_bone
    mesh = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    left = MPFB_GEAR_BONES['forearm.L'][1]
    return TARGET.fk, (left, rig.data.bones[left].tail_local), (bone, haft)


def grip_left(pose):
    """-> (pose, miss in metres): the mannequin's left arm (upper_arm.L X Y Z, forearm.L X) solved by damped least
    squares, starting from the pose's own left arm, so the left hand point holds the haft (GRIP: on the rig that
    is rendered, so MPFB's longer arms and hand are measured, not the mannequin's); the elbow bends forward only."""
    fk, (hb, hp), (gb, gp) = GRIP
    target = fk(pose)(gb, gp)
    ux, uy, uz = pose.get('upper_arm.L', (0, 0, 0))
    p = [ux, uy, uz, pose.get('forearm.L', (0, 0, 0))[0]]

    def hand(q):
        return fk({**pose, 'upper_arm.L': tuple(q[:3]), 'forearm.L': (q[3], 0, 0)})(hb, hp)
    for _ in range(80):
        h = hand(p)
        e = target - h
        if e.length < 2e-4:
            break
        jac = []                                         # columns: metres per degree of each parameter
        for i in range(4):
            q = list(p)
            q[i] += 0.5
            jac.append((hand(q) - h) / 0.5)
        jjt = Matrix([[sum(jac[k][i] * jac[k][j] for k in range(4)) + (1e-5 if i == j else 0) for j in range(3)]
                      for i in range(3)])
        y = jjt.inverted() @ e
        step = [jac[k].dot(y) for k in range(4)]
        big = max(abs(s) for s in step)
        p = [a + s * min(1.0, 10.0 / big) for a, s in zip(p, step)]
        p[3] = max(-150.0, min(0.0, p[3]))
    miss = (target - hand(p)).length
    return {**pose, 'upper_arm.L': tuple(p[:3]), 'forearm.L': (p[3], 0, 0)}, miss


def every_frame(keys, n):
    """A sequence's keys on every frame 0..n, eased between them as Blender's Bezier keys are (smoothstep), so a
    solve per frame (grip_left) holds between the key poses too."""
    ks = [(k, pose, *(list(obj) + [(0, 0, 0), 0.0][len(obj):])) for k, pose, *obj in keys]
    out = []
    for f in range(n + 1):
        i = max(j for j in range(len(ks)) if ks[j][0] <= f)
        a, b = ks[i], ks[min(i + 1, len(ks) - 1)]
        t = 0.0 if b[0] == a[0] else _ease((f - a[0]) / (b[0] - a[0]))
        mix = lambda u, v: tuple(x + (y - x) * t for x, y in zip(u, v))
        pose = {bn: mix(a[1].get(bn, (0, 0, 0)), b[1].get(bn, (0, 0, 0))) for bn in {*a[1], *b[1]}}
        out.append((f, pose, mix(a[2], b[2]), a[3] + (b[3] - a[3]) * t))
    return out


def seq_shoot(n):
    """A4: a bow shot: the left arm aims, the right draws to the chin, releases and flies back, then lowers.
    The torso turns right (hips + spine Y negative), bringing the left shoulder forward; upper_arm.L's Y
    (a yaw once X has raised the arm; Z would only twist it) turns the arm back by the same angle, so the bow
    arm points straight ahead and the bow stands upright in front of the figure."""
    aim = {**REST, 'upper_arm.L': (-88, -32, 0), 'forearm.L': (0, 0, 0), 'upper_arm.R': (-85, 0, -25),
           'forearm.R': (-110, 0, 0), 'spine': (2, -22, 0), 'head': (0, 20, 0), 'hips': (0, -10, 0),
           'thigh.L': (-10, 0, 4), 'thigh.R': (8, 0, -4)}
    drawn = {**aim, 'upper_arm.R': (-80, 0, -55), 'forearm.R': (-150, 0, 0), 'spine': (-2, -26, 0),
             'upper_arm.L': (-88, -36, 0)}
    loose = {**drawn, 'upper_arm.R': (-60, 0, -70), 'forearm.R': (-60, 0, 0), 'upper_arm.L': (-84, -36, 0)}
    return [(0, REST), (3, aim), (6, drawn), (7, loose), (8, loose), (n, REST)]


def seq_conjure(n):
    """CA: the loop played while a spell is being cast: hands weave circles in front of the chest."""
    keys = []
    for k in range(0, n + 1, 2):
        s, c = wave(k, n), wave(k, n, math.pi / 2)
        keys.append((k, {**REST, 'upper_arm.L': (-55 + 15 * s, 0, 18 + 8 * c), 'forearm.L': (-65 + 18 * c, 0, 0),
                         'upper_arm.R': (-55 - 15 * s, 0, -18 - 8 * c), 'forearm.R': (-65 - 18 * c, 0, 0),
                         'spine': (5, 4 * s, 0), 'head': (8, 0, 0), 'hips': (0, 0, 2 * c),
                         'thigh.L': (-4, 0, 0), 'shin.L': (6, 0, 0)}))
    return keys


def seq_cast(n):
    """SP: the release: gather at the chest, raise both hands, throw forward with a step, settle."""
    gather = {**REST, 'upper_arm.L': (-40, 0, 10), 'upper_arm.R': (-40, 0, -10), 'forearm.L': (-115, 0, 0),
              'forearm.R': (-115, 0, 0), 'spine': (10, 0, 0), 'head': (10, 0, 0), 'shin.L': (10, 0, 0),
              'shin.R': (10, 0, 0)}
    up = {**REST, 'upper_arm.L': (-150, 0, 25), 'upper_arm.R': (-150, 0, -25), 'forearm.L': (-20, 0, 0),
          'forearm.R': (-20, 0, 0), 'spine': (-8, 0, 0), 'head': (-15, 0, 0)}
    throw = {**REST, 'upper_arm.L': (-80, 0, 38), 'upper_arm.R': (-80, 0, -38), 'forearm.L': (-5, 0, 0),
             'forearm.R': (-5, 0, 0), 'spine': (14, 0, 0), 'head': (6, 0, 0), 'thigh.L': (-20, 0, 0),
             'shin.L': (18, 0, 0), 'thigh.R': (10, 0, 0)}
    return [(0, REST), (2, gather, (0, 0, 0), -0.02), (4, up), (5, up), (7, throw, (0, 0, 0), -0.03),
            (8, throw, (0, 0, 0), -0.03), (n, REST)]


def seq_hit(n):
    """GH: a recoil peaking on the second frame, a rebound, back to rest."""
    recoil = {**REST, 'spine': (22, 0, 6), 'head': (25, 0, 0), 'upper_arm.L': (-35, 0, 25),
              'upper_arm.R': (-35, 0, -25), 'forearm.L': (-50, 0, 0), 'forearm.R': (-55, 0, 0),
              'hips': (0, 0, -4), 'thigh.R': (14, 0, 0), 'shin.L': (14, 0, 0), 'shin.R': (10, 0, 0)}
    rebound = {**REST, 'spine': (6, 0, 2), 'head': (4, 0, 0), 'shin.L': (5, 0, 0)}
    return [(0, REST), (1, recoil, (0, 0, 0), -0.03), (3, rebound), (n, REST)]


def seq_die(n):
    """DE: struck upright, knees buckle, the body topples (world axes, key_object), hits the ground with an
    overshoot and a bounce, and lies flat on the last rendered frame."""
    arch = {**REST, 'spine': (-10, 0, 4), 'head': (-22, 0, 0), 'upper_arm.L': (-25, 0, 35),
            'upper_arm.R': (-25, 0, -35), 'forearm.L': (-40, 0, 0)}
    buckle = {'spine': (28, 0, 0), 'head': (22, 0, 0), 'thigh.L': (-25, 0, 0), 'shin.L': (50, 0, 0),
              'thigh.R': (-10, 0, 0), 'shin.R': (35, 0, 0), 'upper_arm.L': (-40, 0, 30),
              'upper_arm.R': (-40, 0, -30), 'forearm.L': (-40, 0, 0), 'forearm.R': (-30, 0, 0)}
    topple = {**buckle, 'spine': (10, 0, 0), 'head': (0, 0, 0), 'upper_arm.L': (-70, 0, 50),
              'upper_arm.R': (-50, 0, -45), 'shin.L': (25, 0, 0), 'shin.R': (15, 0, 0)}
    impact = {**FLAT, 'head': (-25, 0, 0), 'upper_arm.L': (-25, 0, 40), 'upper_arm.R': (-25, 0, -38)}
    return [(0, REST), (1, arch), (3, buckle, (0, -12, 0), -0.12), (6, topple, (0, -58, 0), -0.02),
            (7, impact, (0, -93, 0), 0.10), (8, FLAT, (0, -85, 0), 0.13), (n - 1, FLAT, *LIE), (n, FLAT, *LIE)]


def seq_getup(n):
    """GU: from lying flat: push up on the arms, sit up onto one knee, rise to standing."""
    push = {**FLAT, 'upper_arm.L': (30, 0, 35), 'upper_arm.R': (30, 0, -35), 'forearm.L': (-60, 0, 0),
            'forearm.R': (-60, 0, 0), 'spine': (25, 0, 0), 'head': (20, 0, 0), 'thigh.L': (-50, 0, 0),
            'shin.L': (80, 0, 0), 'thigh.R': (-30, 0, 0), 'shin.R': (50, 0, 0)}
    kneel = {**REST, 'thigh.L': (-85, 0, 0), 'shin.L': (88, 0, 0), 'thigh.R': (-5, 0, 0), 'shin.R': (95, 0, 0),
             'foot.R': (-40, 0, 0), 'spine': (14, 0, 0), 'upper_arm.L': (-30, 0, 10), 'forearm.L': (-40, 0, 0)}
    rise = {**REST, 'thigh.L': (-40, 0, 0), 'shin.L': (45, 0, 0), 'thigh.R': (-12, 0, 0), 'shin.R': (35, 0, 0),
            'spine': (12, 0, 0), 'head': (-4, 0, 0)}
    return [(0, FLAT, *LIE), (1, FLAT, *LIE), (3, push, (0, -62, 0), 0.06), (5, kneel, (0, -15, 0), -0.36),
            (7, kneel, (0, 0, 0), -0.42), (9, rise, (0, 0, 0), -0.12), (n - 1, REST), (n, REST)]


def seq_sleep(n):
    """SL: lying flat (also HIDE), breathing; a loop."""
    return [(k, {**FLAT, 'spine': (2 * wave(k, n), 0, 0), 'head': (-10 - wave(k, n), 0, 0)}, *LIE)
            for k in range(0, n + 1, n // 2)]


def seq_twitch(n):
    """TW: lying flat, a leg kicks, an arm and the head jerk; starts and ends flat."""
    kick = {**FLAT, 'thigh.R': (-25, 0, -4), 'shin.R': (35, 0, 0), 'foot.R': (-35, 0, 0)}
    jerk = {**FLAT, 'upper_arm.L': (-45, 0, 35), 'forearm.L': (-50, 0, 0), 'head': (-20, 0, 8)}
    return [(0, FLAT, *LIE), (1, kick, *LIE), (2, FLAT, *LIE), (3, jerk, *LIE), (4, FLAT, *LIE), (n, FLAT, *LIE)]


KEYS = {'stand': seq_stand, 'headturn': seq_headturn, 'walk': seq_walk, 'attack': seq_attack, 'jab': seq_jab,
        'shoot': seq_shoot, 'conjure': seq_conjure, 'cast': seq_cast, 'hit': seq_hit, 'die': seq_die,
        'getup': seq_getup, 'sleep': seq_sleep, 'twitch': seq_twitch, 'attack2h': seq_attack2h, 'jab2h': seq_jab2h}
GRIP_MISS = {}     # two-handed sequence -> the largest grip_left miss over its frames (metres), set by animate


def animate(arm):
    """Key each sequence; returns {seq: first timeline frame}. A key is (frame, pose[, obj_rot, obj_z]); loops key
    their last+1 frame = first, one-shots their last+1 frame = the pose they hand over to. A two-handed sequence
    is keyed on every frame with the left hand solved onto the haft (grip_left)."""
    start = {}
    for i, (seq, n) in enumerate(SEQS.items()):
        f0 = 1 + i * SPAN
        start[seq] = f0
        keys = KEYS[seq](n)
        if seq in TWO_HANDED:
            keys = every_frame(keys, n)
        for k, pose, *obj in keys:
            pose = DERIVE(seq, pose) if DERIVE else pose
            if seq in TWO_HANDED:
                pose, miss = grip_left(pose)
                GRIP_MISS[seq] = max(GRIP_MISS.get(seq, 0.0), miss)
            key_pose(arm, f0 + k, pose, *obj)
    for seq, miss in GRIP_MISS.items():
        print(f'GRIP {seq}: the left hand at most {miss * 1000:.0f} mm off the haft')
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
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6 if LIGHT == 'flat' else WORLD_BG2

    cam_data = bpy.data.cameras.new('cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = SIZE / PPM       # the frame's height in metres (sensor fit vertical)
    cam_data.sensor_fit = 'VERTICAL'
    sc.render.pixel_aspect_x = STRETCH      # wide pixels: the same metres in fewer columns
    sc.render.pixel_aspect_y = 1.0
    cam = bpy.data.objects.new('cam', cam_data)
    sc.collection.objects.link(cam)
    e = math.radians(ELEV)
    target = Vector((0, 0, 0.75))
    cam.location = target + 20 * Vector((0, -math.cos(e), math.sin(e)))
    cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    sc.camera = cam

    if LIGHT == 'flat':         # the rig before sprite3d-light-shadow: one sun, a bright grey world
        rig = {'sun': (3.5, (1, 1, 1), KEY_ROT, True, 0.0)}
    else:
        rig = LIGHTS
        ee = sc.eevee
        ee.use_raytracing = True            # horizon scan: ambient occlusion on the (dim) world light
        ee.use_fast_gi = True
        ee.fast_gi_distance = AO_DISTANCE
    for name, (energy, colour, rot, shadow, angle) in rig.items():
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN'))
        light.data.energy, light.data.color, light.data.use_shadow = energy, colour, shadow
        light.data.angle = math.radians(angle)
        light.rotation_euler = tuple(math.radians(a) for a in rot) if len(rot) == 3 else sun_from(*rot)
        sc.collection.objects.link(light)
    return sc, cam


def sun_from(bearing, elev):
    """A sun shining from compass bearing (degrees: 0 north = +Y, 90 east = +X, 180 south = the camera's side)
    and elev degrees above the ground -> its rotation (a sun shines along its -Z)."""
    b, e = math.radians(bearing), math.radians(elev)
    towards = -Vector((math.sin(b) * math.cos(e), math.cos(b) * math.cos(e), math.sin(e)))
    return towards.to_track_quat('-Z', 'Y').to_euler()


def shadow_catcher(sc):
    """A white ground plane at the feet for the shadow pass (<frame>_sh.png): only it is seen by the camera, lit
    by the key alone, so its dark pixels are the figure's cast shadow (sprite3d.py bam: palette index 1)."""
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.name = 'shadow_catcher'
    mat = bpy.data.materials.new('shadow_catcher')
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
    bsdf.inputs['Roughness'].default_value = 1.0
    plane.data.materials.append(mat)
    plane.hide_render = True
    return plane


def main():
    os.makedirs(OUT, exist_ok=True)
    global TARGET, DERIVE, GRIP
    sc, cam = setup_scene()
    if BODY == 'mpfb':
        facing, arm = build_figure(parts_too=False)
        rig = build_mpfb(facing)
        TARGET = Retarget(arm, rig, MPFB_BONES, MPFB_ARM_DOWN)
        GRIP = grip_points(arm, rig)
        gear = build_gear(arm, rig, MPFB_GEAR_BONES, GEAR_NAMES)
    else:
        facing, arm = build_figure(figure=BODY)
        DERIVE = FIGURES[BODY][2]
        gear = build_gear(arm, arm, {}, GEAR_NAMES)
        GRIP = grip_points(arm)
    body = [o for o in sc.objects if o.type == 'MESH' and o.name not in gear and not o.hide_render]
    if GRIME > 0 or PAINT or SEAMS > 0:
        grime_attrs(body, gear, rig if BODY == 'mpfb' else arm)
    if SEAMS > 0:
        cavity_attrs(body)
    start = animate(arm)
    plane = shadow_catcher(sc) if SHADOW else None
    from bpy_extras.object_utils import world_to_camera_view
    feet = world_to_camera_view(sc, cam, Vector((0, 0, 0)))
    anchor = (round(feet.x * SIZE), round((1 - feet.y) * SIZE))
    info = {'size': SIZE, 'elev': ELEV, 'ppm': PPM, 'stretch': STRETCH,'engine': sc.render.engine, 'anchor': anchor, 'body': BODY,
            'blender': bpy.app.version_string, 'seqs': {},
            'roles': list(ROLES), 'role_rgb': [[255 * c for c in rgb] for rgb in ROLE_RGB]}
    seqs = {s: n for s, n in SEQS.items() if not ONLY or s in ONLY}
    info['seqs'] = seqs
    info['gear'] = list(gear)
    lit = sc.render.engine
    # pass 1 lit (luminance), pass 2 roles: Workbench, flat material (= role ID) colour, no antialiasing or
    # dithering, so every pixel holds exactly one role colour. Per engine: the body (no gear), then each gear
    # item alone into gear/<name>/: lit with the body as a holdout (the body hides the parts behind it), the
    # role pass without the body (sprite3d.py reads roles only where the lit pass is opaque)
    passes = [(None, OUT)] + [(g, os.path.join(OUT, 'gear', g)) for g in gear]
    for _, out in passes:
        os.makedirs(out, exist_ok=True)
    # pass 3 (SHADOW, the body only): the shadow catcher alone seen by the camera, lit by the key alone, the body
    # still casting shadows (visible_camera off)
    tags = [(lit, ''), ('BLENDER_WORKBENCH', '_id')] + ([(lit, '_sh')] if SHADOW else [])
    bg = sc.world.node_tree.nodes['Background'].inputs['Strength']
    times = {}
    for engine, tag in tags:
        t0 = time.time()
        sc.render.engine = engine
        if tag == '_id':
            sh = sc.display.shading
            sh.light, sh.color_type = 'FLAT', 'MATERIAL'
            sh.show_object_outline = sh.show_cavity = sh.show_shadows = sh.show_specular_highlight = False
            sc.display.render_aa = 'OFF'
            sc.render.dither_intensity = 0.0
        if tag == '_sh':
            bg.default_value = 0.0
            sc.eevee.use_raytracing = False
            sc.eevee.taa_render_samples = 1
            for o in sc.objects:
                if o.type == 'LIGHT' and o.name != 'sun':
                    o.hide_render = True
            plane.hide_render = False
            key = sc.objects['sun']
            key.data.shadow_filter_radius = 0.0     # a hard outline, no filtered penumbra
            d = key.matrix_world.to_3x3() @ Vector((0, 0, -1))      # the key's bearing, raised to SHADOW_ELEV
            flat = Vector((d.x, d.y, 0)).normalized() * math.cos(math.radians(SHADOW_ELEV))
            key.rotation_euler = (flat + Vector((0, 0, -math.sin(math.radians(SHADOW_ELEV))))).to_track_quat(
                '-Z', 'Y').to_euler()
        for item, out in passes:
            if tag == '_sh' and item:
                continue
            for g, o in gear.items():
                o.hide_render = g != item
            for o in body:
                o.hide_render = bool(item and tag)
                o.is_holdout = bool(item)
                o.visible_camera = tag != '_sh'
            for seq, n in seqs.items():
                for d in range(8):
                    facing.rotation_euler = (0, 0, math.radians(-45 * d))
                    for k in range(n):
                        sc.frame_set(start[seq] + k)
                        sc.render.filepath = os.path.join(out, f'{seq}_d{d}_{k:02d}{tag}.png')
                        bpy.ops.render.render(write_still=True)
        times[tag or '_lit'] = round(time.time() - t0, 1)
    info['shadow'] = SHADOW
    info['light'] = LIGHT
    info['seams'] = SEAMS
    nframes = sum(info['seqs'].values()) * 8
    info['render_s'] = {**times, 'per_body_frame': round(sum(times.values()) / (nframes * len(passes)), 3)}
    for item, out in passes:
        with open(os.path.join(out, 'frames.json'), 'w', encoding='utf-8') as f:
            json.dump({**info, 'gear': [] if item else info['gear'], 'shadow': SHADOW and not item}, f, indent=1)
    print('RENDERED', nframes * len(passes), 'frames (+ role pass' + (', shadow pass' if SHADOW else '') + ') to',
          OUT, 'engine', lit, 'light', LIGHT, 'anchor', anchor, 'gear', ' '.join(gear) or 'none', 'seconds', times)


if __name__ == '__main__':      # clip_trial.py imports the figure, camera and scene from here
    main()
