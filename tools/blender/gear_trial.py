"""Trial free CC0 weapon and shield shapes in place of render_sprites.py's primitive gear, headless.

usage: blender.exe --background --factory-startup --python tools/blender/gear_trial.py -- <out dir> [--src DIR]

--src: the downloaded packs (default <main checkout>/extract/art-free, never committed; see
.okf/reference/free-art-assets.md, "Gear"). Each VARIANTS model is imported, fitted into its placeholder's frame
(the placeholder item's mesh space: the long axis and its tip end matched, uniform scale, the other axes by size),
its faces sorted by material name or source colour (texture atlas or base colour) into hard / soft / accent and
re-materialed with procedural Athasian shaders (obsidian, bone, wood). The MPFB figure render_sprites.py builds
holds each (same camera, light, rig, keyed sequences), rendered lit with the body:
  <out dir>/<item>_<variant>_<pose>.png    pose: stand_d1, attack_d1 (shoot for the bow), stand_d6
  <out dir>/gear_trial.json                per variant: file, scale, faces per class
"""
import json, math, os, sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv and not argv[0].startswith('--') else os.path.abspath('build/gear_trial')
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [OUT, '--body', 'mpfb', '--gear', 'none'] if '--' in sys.argv else sys.argv
import render_sprites as rs                                  # noqa: E402  (reads the argv set just above)
from free_gear import fit, import_model                      # noqa: E402

rs.FREE_GEAR = {}               # the trial fits each candidate into the primitive placeholder, not into the picks

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.normpath(os.path.join(HERE, '..', '..'))
if os.sep + '.claude' + os.sep + 'worktrees' + os.sep in MAIN:  # a worktree: the downloads live in the main checkout
    MAIN = MAIN.split(os.sep + '.claude' + os.sep)[0]
SRC = argv[argv.index('--src') + 1] if '--src' in argv else os.path.join(MAIN, 'extract', 'art-free')

KK, QW = 'kaykit-adventures', 'quaternius-weapons'
# item -> [(variant, file under SRC, {class: material})]; mode 'grip' (tip end to the placeholder's tip, butt
# behind the fist) or 'center' (bounding-box centres matched)
VARIANTS = {
    'sword': ('grip', [('kaykit', f'{KK}/sword_1handed.gltf', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
                       ('quat_a', f'{QW}/Sword_a.glb', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
                       ('quat_b', f'{QW}/Sword_b.glb', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'})]),
    'axe': ('grip', [('kaykit', f'{KK}/axe_1handed.gltf', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
                     ('quat_a', f'{QW}/Axe_a.glb', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
                     ('quat_b', f'{QW}/Axe_Double.glb', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'})]),
    'spear': ('grip', [('quat_a', f'{QW}/Spear.glb', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'})]),
    'bow': ('center', [('quat_a', f'{QW}/Wooden_Bow.glb', {'hard': 'bone', 'soft': 'wood', 'accent': 'wood'})]),
    'shield': ('center', [('kaykit', f'{KK}/shield_round.gltf', {'hard': 'wood', 'soft': 'bone', 'accent': 'bone'}),
                          ('quat_a', f'{QW}/Shield_Round_a.glb', {'hard': 'bone', 'soft': 'wood', 'accent': 'bone'}),
                          ('quat_b', f'{QW}/Shield_b.glb', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'})]),
}
POSES = [('stand', 0, 1), ('attack', 4, 1), ('stand', 0, 6)]


def shader(name):
    """Procedural Athasian materials: glassy black obsidian, mottled bone, ringed wood."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    if name == 'obsidian':
        bsdf.inputs['Base Color'].default_value = (0.025, 0.022, 0.03, 1)
        bsdf.inputs['Roughness'].default_value = 0.12
        return m
    tex = nt.nodes.new('ShaderNodeTexNoise' if name == 'bone' else 'ShaderNodeTexWave')
    tex.inputs['Scale'].default_value = 6.0 if name == 'bone' else 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    lo, hi = (((0.55, 0.48, 0.36), (0.86, 0.80, 0.66)) if name == 'bone' else ((0.20, 0.11, 0.05), (0.42, 0.27, 0.13)))
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*lo, 1), (*hi, 1)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.55 if name == 'bone' else 0.75
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    sc, cam = rs.setup_scene()
    facing, arm = rs.build_figure(parts_too=False)
    rig = rs.build_mpfb(facing)
    rs.TARGET = rs.Retarget(arm, rig, rs.MPFB_BONES, rs.MPFB_ARM_DOWN)
    rs.GRIP = rs.grip_points(arm, rig)
    gear = rs.build_gear(arm, rig, rs.MPFB_GEAR_BONES, list(VARIANTS))
    start = rs.animate(arm)
    mats = {n: shader(n) for n in ('obsidian', 'bone', 'wood')}
    objs, report = {}, []
    for item, (mode, variants) in VARIANTS.items():
        ph = gear[item]
        objs[(item, 'placeholder')] = ph
        ph_verts = [v.co.copy() for v in ph.data.vertices]
        for name, rel, matmap in variants:
            path = os.path.join(SRC, rel)
            verts, faces, cls = import_model(path)
            verts, s = fit(item, mode, ph_verts, verts)
            mesh = bpy.data.meshes.new(f'{item}_{name}')
            mesh.from_pydata([tuple(v) for v in verts], [], faces)
            order = list(dict.fromkeys(matmap[c] for c in ('hard', 'soft', 'accent')))
            for m in order:
                mesh.materials.append(mats[m])
            for p, c in zip(mesh.polygons, cls):
                p.material_index = order.index(matmap[c])
            mesh.update()
            o = ph.copy()
            o.data = mesh
            o.name = f'{item}_{name}'
            sc.collection.objects.link(o)
            objs[(item, name)] = o
            counts = {c: cls.count(c) for c in ('hard', 'soft', 'accent')}
            report.append({'item': item, 'variant': name, 'file': rel, 'scale': round(s, 4), 'faces': counts})
            print('GEAR', item, name, rel, 'scale', round(s, 4), counts)
    for (item, name), o in objs.items():
        for other in objs.values():
            other.hide_render = other is not o
        for seq, k, d in POSES:
            seq = 'shoot' if item == 'bow' and seq == 'attack' else seq
            facing.rotation_euler = (0, 0, math.radians(-45 * d))
            sc.frame_set(start[seq] + k)
            sc.render.filepath = os.path.join(OUT, f'{item}_{name}_{seq if seq != "shoot" else "attack"}_d{d}.png')
            bpy.ops.render.render(write_still=True)
    with open(os.path.join(OUT, 'gear_trial.json'), 'w', encoding='utf-8') as f:
        json.dump({'src': SRC, 'poses': POSES, 'variants': report}, f, indent=1)
    print('TRIAL rendered', len(objs), 'gear variants to', OUT)


main()
