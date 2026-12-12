"""sprite3d-sd-textures: the views of a render_sprites.py figure that ComfyUI paints, headless.

usage: blender.exe --background --factory-startup --python tools/blender/paint_views.py -- <out dir>
                   [--body mannequin|thrikreen|mpfb] [--size 1024]

Builds the figure (no gear) in its rest pose, as render_sprites.py does before animating, and renders it with
orthographic cameras from the front, back, left and right (square, --size px, the whole figure plus 5%):
  depth_<view>.png   16-bit grey, the point's distance along the view, 0 nearest .. 1 (centre +- range / 2),
                     the background 0; render_sprites.py --paint reads it to skip points hidden behind others
  normal_<view>.png  the surface normal in view space (x right, y up, z towards the camera), 0.5 + n / 2
  id_<view>.png      each material flat in its clown-colour role's ID colour (render_sprites.ROLE_RGB)
  views.json         centre, scale (metres per image width), depth_range, and each view's right / up /
                     forward axes, so render_sprites.py --paint projects a rest-pose point the same way
tools/sprite3d_paint.py makes the ControlNet hints from these, paints each view and writes detail_<view>.png.
"""
import json, os, sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def opt(name, default, kind=str):
    return kind(argv[argv.index(name) + 1]) if name in argv else default


OUT = os.path.abspath(argv[0]) if argv and not argv[0].startswith('--') else os.path.abspath('build/paint_views')
BODY = opt('--body', 'mpfb')
SIZE = opt('--size', 1024, int)
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [OUT, '--body', BODY, '--gear', 'none']
import render_sprites as rs                                  # noqa: E402  (reads the argv set just above)

# name: (right, up, forward); the figure faces -Y, its left is +X
VIEWS = {'front': ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
         'back': ((-1, 0, 0), (0, 0, 1), (0, -1, 0)),
         'left': ((0, 1, 0), (0, 0, 1), (-1, 0, 0)),      # the camera on the figure's left (+X)
         'right': ((0, -1, 0), (0, 0, 1), (1, 0, 0))}


def build():
    sc, _ = rs.setup_scene()
    if BODY == 'mpfb':
        facing, _ = rs.build_figure(parts_too=False)
        rs.build_mpfb(facing)
    else:
        rs.build_figure(figure=BODY)
    bpy.context.view_layer.update()
    return sc, [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]


def bounds(body):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in body:
        e = o.evaluated_get(dg)
        pts += [e.matrix_world @ v.co for v in e.to_mesh().vertices]
        e.to_mesh_clear()
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return (lo + hi) / 2, max(hi - lo) * 1.05


def override(kind, centre, scale, right, up, fwd):
    """An emission material: kind 'depth' (grey, 0 nearest .. 1) or 'normal' (view-space normal, 0.5 + n / 2)."""
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    em = nodes.new('ShaderNodeEmission')
    links.new(em.outputs[0], out.inputs['Surface'])
    geo = nodes.new('ShaderNodeNewGeometry')

    def dot(sock, axis, k=1.0, add=0.0):
        d = nodes.new('ShaderNodeVectorMath')
        d.operation = 'DOT_PRODUCT'
        links.new(sock, d.inputs[0])
        d.inputs[1].default_value = Vector(axis) * k
        n = nodes.new('ShaderNodeMath')
        n.operation = 'ADD'
        links.new(d.outputs['Value'], n.inputs[0])
        n.inputs[1].default_value = add
        return n.outputs[0]

    rgb = nodes.new('ShaderNodeCombineXYZ')
    if kind == 'depth':
        sub = nodes.new('ShaderNodeVectorMath')
        sub.operation = 'SUBTRACT'
        links.new(geo.outputs['Position'], sub.inputs[0])
        sub.inputs[1].default_value = centre
        val = dot(sub.outputs['Vector'], fwd, 1 / scale, 0.5)
        for i in range(3):
            links.new(val, rgb.inputs[i])
    else:
        for i, axis in enumerate((right, up, fwd)):
            links.new(dot(geo.outputs['Normal'], axis, -0.5 if i == 2 else 0.5, 0.5), rgb.inputs[i])
    links.new(rgb.outputs[0], em.inputs['Color'])
    return m


def main():
    os.makedirs(OUT, exist_ok=True)
    sc, body = build()
    centre, scale = bounds(body)
    r = sc.render
    r.resolution_x = r.resolution_y = SIZE
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    r.filter_size = 0.0                                 # no edge blend: a depth or normal is one surface's
    r.dither_intensity = 0.0
    sc.view_settings.view_transform = 'Raw'             # emission values written as they are
    cam = sc.camera
    cam.data.ortho_scale, cam.data.sensor_fit = scale, 'AUTO'
    lit = r.engine
    views = []
    for name, (right, up, fwd) in VIEWS.items():
        rx, uy, f = Vector(right), Vector(up), Vector(fwd)
        cam.matrix_world = Matrix.Translation(centre - 10 * f) @ Matrix((rx, uy, -f)).transposed().to_4x4()
        for kind in ('depth', 'normal'):
            r.engine = lit
            sc.view_layers[0].material_override = override(kind, centre, scale, right, up, fwd)
            # depth: 16-bit grey (PIL reads no 16-bit RGBA), the background 0; the figure's mask is id's alpha
            r.image_settings.color_mode = 'BW' if kind == 'depth' else 'RGBA'
            r.image_settings.color_depth = '16' if kind == 'depth' else '8'
            r.filepath = os.path.join(OUT, f'{kind}_{name}.png')
            bpy.ops.render.render(write_still=True)
        sc.view_layers[0].material_override = None
        r.engine = 'BLENDER_WORKBENCH'                  # the role pass, as render_sprites.py main draws it
        sh = sc.display.shading
        sh.light, sh.color_type = 'FLAT', 'MATERIAL'
        sh.show_object_outline = sh.show_cavity = sh.show_shadows = sh.show_specular_highlight = False
        sc.display.render_aa = 'OFF'
        r.image_settings.color_depth = '8'
        r.filepath = os.path.join(OUT, f'id_{name}.png')
        bpy.ops.render.render(write_still=True)
        views.append({'name': name, 'right': right, 'up': up, 'forward': fwd})
    info = {'body': BODY, 'size': SIZE, 'centre': list(centre), 'scale': scale, 'depth_range': scale,
            'blender': bpy.app.version_string, 'views': views,
            'roles': list(rs.ROLES), 'role_rgb': [[255 * c for c in rgb] for rgb in rs.ROLE_RGB]}
    with open(os.path.join(OUT, 'views.json'), 'w', encoding='utf-8') as fh:
        json.dump(info, fh, indent=1)
    print('PAINT VIEWS', BODY, 'centre', [round(c, 3) for c in centre], 'scale', round(scale, 3), 'to', OUT)


main()
