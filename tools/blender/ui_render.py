"""Art 3D UI renders (task ui3d-panels, 2026-12-12): each DS UI piece as a lit slab of an area3d-kit material.

usage: blender.exe --background --factory-startup --python tools/blender/ui_render.py -- <kit.blend> <work dir> <out dir>

<work dir> comes from `tools/ui3d.py prepare`: spec.json ({'items': [{id, kind, w, h, colours}]}) and per item
<id>_src.png (DS's colours and outline at 3x) and <id>_height.png (16-bit relief: outline bevel times DS's
shading). Per item: a flat plane w x h px at the figures' 60 px/m, the kit material for its kind (KINDS) with
its colour ramp set to the item's dark/mid/light, mixed with DS's own colours (SRC_MIX) so rims and gradients
stay where DS drew them; the relief bumps the surface on top of the kit's pattern; alpha is DS's outline. Lit
by a sun from the upper left (art/style.json `light`), seen straight down by an orthographic camera at
exactly w x h pixels. Writes <out dir>/<id>.png (RGBA), or <id>.jpg for an item with 'format': 'JPEG' (a
panel's opaque stone field, ui3d.FIELDS).
"""
import bpy, json, math, os, sys
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if len(ARGS) < 3:
    sys.exit(__doc__)
KIT, WORK, OUT = (os.path.abspath(a) for a in ARGS[:3])
PPM = 60.0
# kind: (kit material, its pattern's bump strength here, relief bump strength, DS colour mix, roughness)
KINDS = {
    'stone': ('mat_rock_mauve', 0.9, 1.0, 0.5, 0.9),
    'paper': ('mat_salt_flat', 0.12, 0.5, 0.7, 0.95),
    'bone': ('mat_bone', 0.2, 1.0, 0.6, 0.55),
}
LIGHT_DIR = Vector((1.0, -1.0, -1.6)).normalized()   # travels toward the lower right: lit from the upper left


def srgb(c):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def first(nt, kind):
    return next(n for n in nt.nodes if n.bl_idname == kind)


def material(item, base):
    kmat, pat_bump, rel_bump, src_mix, rough = KINDS[item['kind']]
    mat = base[kmat].copy()
    mat.name = f'ui_{item["id"]}'
    nt = mat.node_tree
    N, L = nt.nodes.new, nt.links.new
    ramp, bsdf, bump = first(nt, 'ShaderNodeValToRGB'), first(nt, 'ShaderNodeBsdfPrincipled'), first(nt, 'ShaderNodeBump')
    els = sorted(ramp.color_ramp.elements, key=lambda e: e.position)
    for e, c in zip(els, item['colours']):
        e.color = srgb(c)
    bump.inputs['Strength'].default_value = pat_bump
    bsdf.inputs['Roughness'].default_value = rough
    uv = N('ShaderNodeTexCoord')
    src = N('ShaderNodeTexImage'); src.interpolation = 'Closest'
    src.image = bpy.data.images.load(os.path.join(WORK, f'{item["id"]}_src.png'))
    hgt = N('ShaderNodeTexImage'); hgt.interpolation = 'Linear'
    hgt.image = bpy.data.images.load(os.path.join(WORK, f'{item["id"]}_height.png'))
    hgt.image.colorspace_settings.name = 'Non-Color'
    for t in (src, hgt):
        L(uv.outputs['UV'], t.inputs['Vector'])
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    mix.inputs['Factor'].default_value = src_mix
    L(ramp.outputs['Color'], mix.inputs[6]); L(src.outputs['Color'], mix.inputs[7])
    L(mix.outputs[2], bsdf.inputs['Base Color'])
    rel = N('ShaderNodeBump'); rel.inputs['Strength'].default_value = rel_bump
    rel.inputs['Distance'].default_value = 0.2
    L(hgt.outputs['Color'], rel.inputs['Height']); L(bump.outputs['Normal'], rel.inputs['Normal'])
    L(rel.outputs['Normal'], bsdf.inputs['Normal'])
    L(src.outputs['Alpha'], bsdf.inputs['Alpha'])
    try:
        mat.blend_method = 'BLEND'
    except (AttributeError, TypeError):
        pass
    return mat


def main():
    spec = json.load(open(os.path.join(WORK, 'spec.json'), encoding='utf-8'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT') if e in engines)
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.resolution_percentage = 100
    world = bpy.data.worlds.new('world'); sc.world = world
    try:
        world.use_nodes = True
    except AttributeError:
        pass
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.35, 0.33, 0.3, 1); bg.inputs['Strength'].default_value = 0.55
    names = sorted({k[0] for k in KINDS.values()})
    with bpy.data.libraries.load(KIT) as (src, dst):
        dst.materials = names
    base = {m.name: m for m in dst.materials}
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.2
    sun.rotation_euler = LIGHT_DIR.to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.type = 'ORTHO'
    sc.collection.objects.link(cam); sc.camera = cam
    for item in spec['items']:
        w, h = item['w'] / PPM, item['h'] / PPM
        bpy.ops.mesh.primitive_plane_add(size=1)
        plane = bpy.context.active_object
        plane.scale = (w, h, 1)
        bpy.ops.object.transform_apply(scale=True)
        plane.data.materials.append(material(item, base))
        cam.location = (0, 0, 10)
        cam.rotation_euler = (0, 0, 0)
        cam.data.ortho_scale = max(w, h)
        sc.render.resolution_x, sc.render.resolution_y = item['w'], item['h']
        jpeg = item.get('format') == 'JPEG'          # a stone field (ui3d.FIELDS): opaque, large
        st = sc.render.image_settings
        st.file_format, st.color_mode = ('JPEG', 'RGB') if jpeg else ('PNG', 'RGBA')
        if jpeg:
            st.quality = 90
        sc.render.film_transparent = not jpeg
        sc.render.filepath = os.path.join(OUT, f'{item["id"]}.{"jpg" if jpeg else "png"}')
        bpy.ops.render.render(write_still=True)
        print('ui3d', item['id'], item['kind'], item['w'], item['h'], '->', sc.render.filepath)
        bpy.data.objects.remove(plane, do_unlink=True)


main()
