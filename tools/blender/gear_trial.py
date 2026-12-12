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
BUTT = {'sword': 0.10}          # the pommel's distance behind the fist (the placeholder has no hilt)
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


NAMED = (('hard', ('steel', 'grey', 'gray', 'metal', 'iron', 'silver')), ('soft', ('wood', 'leather', 'brown')),
         ('accent', ('red', 'blue', 'green', 'gold', 'gem')))


def face_classes(o):
    """Per polygon of o: hard / soft / accent, by its material's name, else its source colour (the atlas texel at
    the face's UV centre, else the base colour; KayKit's one gradient atlas)."""
    out = []
    uv = o.data.uv_layers.active.data if o.data.uv_layers.active else None
    cache = {}
    for p in o.data.polygons:
        mat = o.material_slots[p.material_index].material if o.material_slots else None
        col, img = (0.6, 0.6, 0.6), None
        named = next((c for c, words in NAMED if mat and any(w in mat.name.lower() for w in words)), None)
        if named:                   # Quaternius names its flat materials (Steel, DarkWood, Red)
            out.append(named)
            continue
        if mat and mat.use_nodes:
            b = mat.node_tree.nodes.get('Principled BSDF')
            if b:
                inp = b.inputs['Base Color']
                col = tuple(inp.default_value[:3])
                if inp.is_linked and inp.links[0].from_node.type == 'TEX_IMAGE':
                    img = inp.links[0].from_node.image
        if img and uv:
            if img.name not in cache:
                cache[img.name] = (img.size[0], img.size[1], list(img.pixels[:]))
            w, h, px = cache[img.name]
            u = sum(uv[i].uv.x for i in p.loop_indices) / p.loop_total
            v = sum(uv[i].uv.y for i in p.loop_indices) / p.loop_total
            x, y = min(w - 1, max(0, int(u % 1.0 * w))), min(h - 1, max(0, int(v % 1.0 * h)))
            k = 4 * (y * w + x)
            col = tuple(px[k:k + 3])
        out.append(classify(col))
    return out


def classify(rgb):
    mx, mn = max(rgb), min(rgb)
    sat = (mx - mn) / mx if mx > 1e-4 else 0.0
    lum = 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]
    if sat < 0.25 and lum > 0.18:
        return 'hard'               # grey: steel blades, axe heads, rims
    if sat > 0.45 and (rgb[0] < 0.45 * mx or rgb[2] > 0.6 * mx or lum > 0.45):
        return 'accent'             # blue, green, gold paint and gems
    return 'soft'                   # browns and darks: hafts, grips, wood


def import_model(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    verts, faces, cls = [], [], []
    for o in new:
        if o.type != 'MESH':
            continue
        cols = face_classes(o)
        base = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        for p, c in zip(o.data.polygons, cols):
            faces.append([base + i for i in p.vertices])
            cls.append(c)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return verts, faces, cls


def bbox(pts):
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def fit(item, mode, ph_verts, verts):
    """The imported verts in the placeholder's mesh space -> (verts, scale)."""
    plo, phi = bbox(ph_verts)
    ilo, ihi = bbox(verts)
    pext, iext = phi - plo, ihi - ilo
    pax = sorted(range(3), key=lambda i: -pext[i])
    iax = sorted(range(3), key=lambda i: -iext[i])
    pc = sum(ph_verts, Vector()) / len(ph_verts)
    ic = sum(verts, Vector()) / len(verts)
    pmid, imid = (plo + phi) / 2, (ilo + ihi) / 2
    sign = [1.0] * 3
    L, Li = pax[0], iax[0]
    if mode == 'grip':
        # the tip is the long axis' end farther from the origin (placeholder: the fist; model: its root, the hilt)
        ptip = -1.0 if abs(plo[L]) > abs(phi[L]) else 1.0
        itip = -1.0 if abs(ilo[Li]) > abs(ihi[Li]) else 1.0
        sign[0] = ptip * itip
        p_tip = plo[L] if ptip < 0 else phi[L]
        p_butt = -ptip * BUTT[item] if item in BUTT else (phi[L] if ptip < 0 else plo[L])
        s = abs(p_tip - p_butt) / iext[Li]
    else:
        s = pext[L] / iext[Li]
    for j in (1, 2):                # secondary axes: the heavier side (centroid off the box centre) to the same side
        dp, di = pc[pax[j]] - pmid[pax[j]], ic[iax[j]] - imid[iax[j]]
        if abs(dp) > 0.1 * pext[pax[j]] and abs(di) > 0.05 * iext[iax[j]]:
            sign[j] = 1.0 if dp * di > 0 else -1.0
    out = []
    for v in verts:
        q = Vector((0, 0, 0))
        for j in range(3):
            q[pax[j]] = sign[j] * (v[iax[j]] - imid[iax[j]]) * s
        out.append(q)
    lo, hi = bbox(out)
    shift = Vector((0, 0, 0))
    for j in range(3):
        shift[j] = pmid[j] - (lo[j] + hi[j]) / 2
    if mode == 'grip':              # the long axis: the butt and tip onto the placeholder's span
        tip_now = lo[L] if p_tip < p_butt else hi[L]
        shift[L] = p_tip - tip_now
    return [v + shift for v in out], s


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
