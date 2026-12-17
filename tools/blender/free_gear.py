"""Free CC0 gear meshes fitted into render_sprites.py's primitive GEAR placeholders (art-trial-free-gear,
art-free-gear-adopt). Used by render_sprites.gear_object (the picks, FREE_GEAR there) and gear_trial.py (the trial).

import_model: a glTF/GLB file -> world-space verts, faces and a class per face (hard / soft / accent, by the face's
material name or source colour: texture atlas texel or base colour); the imported objects are removed again.
fit: those verts into the placeholder's mesh space (the long axis and its tip end matched, uniform scale, the other
axes by size; mode 'grip': tip to the placeholder's tip, butt behind the fist; 'center': bounding-box centres).
"""
import bpy
from mathutils import Vector

BUTT = {'sword': 0.10}          # the pommel's distance behind the fist (the placeholder has no hilt)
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
