"""art-concept-thrikreen-four-arms: a grey four-armed, two-legged A-pose capsule blockout of the thri-kreen, front,
side and back side by side, as ControlNet control images for art/concept/make_sheets.py --control.

usage: blender.exe --background --factory-startup --python tools/blender/kreen_blockout.py -- <out dir>

Writes <out>/kreen_blockout_depth.png (near = white on black: union ControlNet type 'depth') and
<out>/kreen_blockout_shade.png (grey shaded on light grey: for type 'canny' after Canny), 1344x768 like the sheets.
The upper arms angle a little forward and the lower ones a little back, so all four stay apart in the side view.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

W, H = 1344, 768
SPACING = 1.6          # metres between the three figures
VIEWS = (0, -90, 180)  # Z turn of each copy: front, side (facing left), back


def capsule(p0, p1, r, parts):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(p0 + p1) / 2, vertices=24)
    c = bpy.context.object
    c.rotation_mode = 'QUATERNION'
    c.rotation_quaternion = d.to_track_quat('Z', 'Y')
    parts.append(c)
    for p in (p0, p1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=24, ring_count=12)
        parts.append(bpy.context.object)


def ellipsoid(loc, scale, parts):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=loc, segments=32, ring_count=16)
    o = bpy.context.object
    o.scale = scale
    parts.append(o)


def limb(origin, dirs_lengths, r, parts):
    """A chain of capsules from ORIGIN: each (direction, length) adds one segment; radii taper by 15 %."""
    p = Vector(origin)
    for d, length in dirs_lengths:
        q = p + Vector(d).normalized() * length
        capsule(p, q, r, parts)
        p, r = q, r * 0.85


def kreen():
    """One figure facing -Y (towards the camera), feet on z=0, about 2.2 m to the antenna tips."""
    parts = []
    # Torso: thorax upright, a short abdomen hanging behind (thri-kreen silhouette), neck.
    ellipsoid((0, 0, 1.45), (0.22, 0.17, 0.38), parts)
    ellipsoid((0, 0.18, 1.0), (0.17, 0.22, 0.2), parts)
    capsule((0, -0.03, 1.8), (0, -0.06, 1.9), 0.06, parts)
    # Head: long triangular wedge, compound eyes, mandibles, antennae.
    ellipsoid((0, -0.1, 2.0), (0.13, 0.15, 0.11), parts)
    for s in (-1, 1):
        ellipsoid((s * 0.11, -0.16, 2.03), (0.05, 0.05, 0.06), parts)
        capsule((s * 0.04, -0.22, 1.93), (s * 0.02, -0.27, 1.86), 0.018, parts)
        capsule((s * 0.05, -0.12, 2.1), (s * 0.18, -0.05, 2.32), 0.012, parts)
    for s in (-1, 1):
        # Upper arms: shoulder at 1.7 m, A-pose 45 degrees down, a little forward; elbow bend forward.
        limb((s * 0.24, -0.03, 1.68), [((s, -0.25, -0.9), 0.42), ((s * 0.8, -0.5, -0.9), 0.4),
                                      ((s * 0.4, -0.3, -1), 0.12)], 0.055, parts)
        # Lower arms: shoulder at 1.35 m, steeper, a little back.
        limb((s * 0.2, 0.02, 1.33), [((s, 0.3, -1.4), 0.36), ((s * 0.6, 0.15, -1), 0.34),
                                    ((s * 0.3, 0.1, -1), 0.1)], 0.045, parts)
        # Digitigrade legs: thigh forward-down, shin back-down, long foot down to the ground, toes.
        limb((s * 0.13, 0.12, 0.92), [((s * 0.15, -0.45, -1), 0.42), ((s * 0.05, 0.55, -1), 0.4),
                                     ((0, -0.2, -1), 0.14)], 0.075, parts)
        capsule((s * 0.2, 0.14, 0.07), (s * 0.22, -0.12, 0.04), 0.04, parts)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    # Bring the feet onto the ground whatever the leg angles came to.
    zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    o.location.z -= zmin
    return o


def depth_material():
    """Emission grey from the camera distance (world Y): near white, far dark grey; background stays black."""
    m = bpy.data.materials.new('depth')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    rng = nt.nodes.new('ShaderNodeMapRange')
    rng.inputs['From Min'].default_value, rng.inputs['From Max'].default_value = -0.45, 0.45
    rng.inputs['To Min'].default_value, rng.inputs['To Max'].default_value = 1.0, 0.3
    em = nt.nodes.new('ShaderNodeEmission')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    nt.links.new(sep.outputs['Y'], rng.inputs['Value'])
    nt.links.new(rng.outputs['Result'], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def main(out):
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    base = kreen()
    figs = [base]
    for _ in VIEWS[1:]:
        c = base.copy()
        c.data = base.data.copy()
        sc.collection.objects.link(c)
        figs.append(c)
    for i, (o, turn) in enumerate(zip(figs, VIEWS)):
        o.rotation_euler = (0, 0, math.radians(turn))
        o.location.x = (i - 1) * SPACING
    cam_d = bpy.data.cameras.new('cam')
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = 3 * SPACING + 0.2
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    cam.location = (0, -10, 1.12)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('w')
    sc.world = world

    # Shaded: Workbench studio light, grey figures on light grey.
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light, sh.color_type = 'STUDIO', 'SINGLE'
    sh.single_color = (0.45, 0.45, 0.45)
    sh.background_type = 'VIEWPORT'
    sh.background_color = (0.82, 0.82, 0.82)
    sh.show_cavity = False
    sh.show_object_outline = True
    sc.render.filepath = os.path.join(out, 'kreen_blockout_shade.png')
    bpy.ops.render.render(write_still=True)

    # Depth: EEVEE, emission material, black world.
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT') if e in
                            bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys())
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    sc.view_settings.view_transform = 'Raw'   # linear grey levels, not sRGB-lifted
    m = depth_material()
    for o in figs:
        o.data.materials.clear()
        o.data.materials.append(m)
    sc.render.filepath = os.path.join(out, 'kreen_blockout_depth.png')
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
