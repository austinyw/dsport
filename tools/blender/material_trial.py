"""Trial free CC0 image materials (leather, wood, sand, clay) against the procedural ones at sprite size, headless.

usage: blender.exe --background --factory-startup --python tools/blender/material_trial.py -- <out dir> [--src DIR]

--src: the downloaded textures (default <main checkout>/extract/art-free/materials, never committed; see
.okf/reference/free-art-assets.md, "Materials"). The MPFB figure render_sprites.py builds (same camera, light, rig,
keyed sequences) holds a shield and a staff; each VARIANT re-materials its leather (belt, boots, shield) and wood
(staff) and renders the lit pass and the Workbench role pass (as render_sprites.py, for the clown-colour preview):
  <out dir>/fig_<variant>_<pose>.png, fig_<variant>_<pose>_id.png    pose: stand_d1, stand_d6, attack_d1
Swatches beside them: a 1.6 m ground tile (art/area3d/kit.blend's procedural mat_sand_ochre vs aerial_sand) and a
1.2 m wall block (mat_mudbrick vs clay_plaster), same camera and light:
  <out dir>/swatch_<name>.png
  <out dir>/material_trial.json    variants, swatches, texture files, tile sizes
Image textures are box-projected on object coordinates (no UVs needed), one texture repeat per TILE metres.
"""
import json, math, os, sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv and not argv[0].startswith('--') else os.path.abspath('build/material_trial')
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [OUT, '--body', 'mpfb', '--gear', 'none'] if '--' in sys.argv else sys.argv
import render_sprites as rs                                  # noqa: E402  (reads the argv set just above)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
MAIN = REPO.split(os.sep + '.claude' + os.sep)[0]             # a worktree: the downloads live in the main checkout
SRC = argv[argv.index('--src') + 1] if '--src' in argv else os.path.join(MAIN, 'extract', 'art-free', 'materials')

# texture name -> (colour file, roughness file, metres per repeat)
TEX = {
    'ph_brown_leather': ('brown_leather_diff_1k.jpg', 'brown_leather_rough_1k.jpg', 0.5),
    'acg_leather026': ('Leather026/Leather026_1K-JPG_Color.jpg', 'Leather026/Leather026_1K-JPG_Roughness.jpg', 0.5),
    'ph_bark_brown_02': ('bark_brown_02_diff_1k.jpg', 'bark_brown_02_rough_1k.jpg', 1.0),
    'acg_wood092': ('Wood092/Wood092_1K-JPG_Color.jpg', 'Wood092/Wood092_1K-JPG_Roughness.jpg', 1.0),
    'ph_aerial_sand': ('aerial_sand_diff_1k.jpg', 'aerial_sand_rough_1k.jpg', 2.0),
    'ph_clay_plaster': ('clay_plaster_diff_1k.jpg', 'clay_plaster_rough_1k.jpg', 1.5),
}
# variant -> (leather, wood): 'flat' = render_sprites.py's flat colours as shipped, 'proc' = procedural shaders
VARIANTS = [('flat', None, None), ('proc', 'proc', 'proc'), ('polyhaven', 'ph_brown_leather', 'ph_bark_brown_02'),
            ('ambientcg', 'acg_leather026', 'acg_wood092'), ('ph_leather_acg_wood', 'ph_brown_leather', 'acg_wood092')]
SWATCHES = [('sand_kit', 'ground', 'kit:mat_sand_ochre'), ('sand_ph', 'ground', 'ph_aerial_sand'),
            ('wall_kit', 'wall', 'kit:mat_mudbrick'), ('wall_ph', 'wall', 'ph_clay_plaster')]
POSES = [('stand', 0, 1), ('stand', 0, 6), ('attack', 4, 1)]
GEAR = ['shield', 'staff']


def image_mat(name, tex, role_rgb):
    """A Principled material from TEX[tex]: colour and roughness images box-projected on object coordinates."""
    col, rough, tile = TEX[tex]
    m = bpy.data.materials.new(name)
    m.diffuse_color = role_rgb
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1 / tile,) * 3
    nt.links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    for f, sock, colour in ((col, 'Base Color', True), (rough, 'Roughness', False)):
        img = nt.nodes.new('ShaderNodeTexImage')
        img.image = bpy.data.images.load(os.path.join(SRC, f), check_existing=True)
        if not colour:
            img.image.colorspace_settings.name = 'Non-Color'
        img.projection, img.projection_blend = 'BOX', 0.25
        nt.links.new(mapping.outputs['Vector'], img.inputs['Vector'])
        nt.links.new(img.outputs['Color'], bsdf.inputs[sock])
    return m


def proc_mat(name, kind, role_rgb):
    """Procedural: ringed wood (as gear_trial.py) or grain-mottled leather."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = role_rgb
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexWave' if kind == 'wood' else 'ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = 3.0 if kind == 'wood' else 40.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    lo, hi = ((0.20, 0.11, 0.05), (0.42, 0.27, 0.13)) if kind == 'wood' else ((0.14, 0.07, 0.03), (0.30, 0.17, 0.08))
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*lo, 1), (*hi, 1)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.75 if kind == 'wood' else 0.6
    return m


def kit_mat(name):
    path = os.path.join(REPO, 'art', 'area3d', 'kit.blend')
    with bpy.data.libraries.load(path) as (_, dst):
        dst.materials = [name]
    return dst.materials[0]


def slots(obj, base):
    """Material slot indices of obj whose material name starts with base ('leather' -> leather, leather.001)."""
    return [i for i, s in enumerate(obj.material_slots) if s.material and s.material.name.split('.')[0] == base]


def render(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    sc, cam = rs.setup_scene()
    facing, arm = rs.build_figure(parts_too=False)
    rig = rs.build_mpfb(facing)
    rs.TARGET = rs.Retarget(arm, rig, rs.MPFB_BONES, rs.MPFB_ARM_DOWN)
    rs.GRIP = rs.grip_points(arm, rig)
    gear = rs.build_gear(arm, rig, rs.MPFB_GEAR_BONES, GEAR)
    start = rs.animate(arm)
    body = [o for o in sc.objects if o.type == 'MESH' and o not in gear.values() and o.data.materials]
    # (object, slot) per surface: leather = belt and boots on the body plus the shield; wood = the staff
    surf = {'leather': [(o, i) for o in body for i in slots(o, 'leather')] + [(gear['shield'], i) for i in slots(gear['shield'], 'leather')],
            'wood': [(gear['staff'], i) for i in slots(gear['staff'], 'wood')]}
    assert all(surf.values()), {k: len(v) for k, v in surf.items()}
    orig = {k: [o.material_slots[i].material for o, i in v] for k, v in surf.items()}
    role = {k: tuple(orig[k][0].diffuse_color) for k in surf}
    lit = sc.render.engine
    report = []
    for name, leather, wood in VARIANTS:
        for kind, tex in (('leather', leather), ('wood', wood)):
            if tex is None:
                mats = orig[kind]
            else:
                m = proc_mat(f'{kind}_proc', kind, role[kind]) if tex == 'proc' else image_mat(f'{kind}_{tex}', tex, role[kind])
                mats = [m] * len(surf[kind])
            for (o, i), m in zip(surf[kind], mats):
                o.material_slots[i].material = m
        report.append({'variant': name, 'leather': leather, 'wood': wood})
        for engine, tag in ((lit, ''), ('BLENDER_WORKBENCH', '_id')):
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
                render(sc, os.path.join(OUT, f'fig_{name}_{seq}_d{d}{tag}.png'))
        sc.render.engine = lit
        sc.render.dither_intensity = 1.0
        print('VARIANT', name, leather, wood)
    # swatches: hide the figure, show one block at a time at the figure's spot
    for o in sc.objects:
        if o.type in ('MESH', 'ARMATURE'):
            o.hide_render = True
    sc.frame_set(start['stand'])
    for name, shape, mat in SWATCHES:
        if shape == 'ground':
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.05))
            ob = bpy.context.object
            ob.scale = (1.6, 1.6, 0.1)
        else:
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.6))
            ob = bpy.context.object
            ob.scale = (1.6, 0.4, 1.2)
        bpy.ops.object.transform_apply(scale=True)
        ob.data.materials.append(kit_mat(mat[4:]) if mat.startswith('kit:') else image_mat(mat, mat, (1, 1, 1, 1)))
        render(sc, os.path.join(OUT, f'swatch_{name}.png'))
        bpy.data.objects.remove(ob, do_unlink=True)
        report.append({'swatch': name, 'shape': shape, 'material': mat})
    with open(os.path.join(OUT, 'material_trial.json'), 'w', encoding='utf-8') as f:
        json.dump({'src': SRC, 'tex': TEX, 'poses': POSES, 'role_rgb': [[255 * c for c in rgb] for rgb in rs.ROLE_RGB],
                   'roles': list(rs.ROLES), 'items': report}, f, indent=1)
    print('TRIAL rendered', len(VARIANTS), 'variants and', len(SWATCHES), 'swatches to', OUT)


main()
