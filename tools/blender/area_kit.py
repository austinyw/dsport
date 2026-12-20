"""Art 3D area kit (area3d-kit, 2026-12-11): one Blender library of terrain materials and scenery props for
every DS area, so the 3D areas share one look.

usage: blender.exe --background --factory-startup --python tools/blender/area_kit.py -- <kit.blend> [<sheet.png>]

Builds every material and prop procedurally (no downloaded assets: nothing to license, nothing to fetch),
saves them to <kit.blend> as assets, and with <sheet.png> also renders a contact sheet of the kit at the
figures' camera and light (art/style.json `camera.figures`, `light`), one labelled tile per material and one
per prop.

Names: materials `mat_<class>`, props `prop_<class>` (one object each, origin at its foot); the sheet's own
tiles, labels, camera and sun are `sheet_*`. An area scene appends what it needs by name:
    with bpy.data.libraries.load(os.path.abspath('art/area3d/kit.blend')) as (src, dst): dst.materials = ['mat_sand_ochre']
(an absolute path: Blender reads a relative one against the open .blend's folder, not the cwd).

Terrain classes and colours come from the DS1 areas themselves (median, 10th and 90th percentile colour of a
patch of one surface in the merged area PNG, work/ds1/merged/areas): see TERRAIN. Props get the art/style.json
palette (dull olive, bone, obsidian). Units: metres; 1 m = 60 px at the figures' camera (ppm).
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if not ARGS:
    sys.exit(__doc__)
KIT = os.path.abspath(ARGS[0])
SHEET = os.path.abspath(ARGS[1]) if len(ARGS) > 1 else None
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STYLE = json.load(open(os.path.join(ROOT, 'art', 'style.json'), encoding='utf-8'))
CAM = STYLE['camera']['figures']
ELEV, PPM, STRETCH = CAM['elev_deg'], CAM['ppm'], CAM['stretch']
SUN = STYLE['light']['blender_sun_euler_deg']
random.seed(18071995)


def srgb(c):
    """An sRGB 0-255 triple as Blender's linear RGBA."""
    f = lambda v: (v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


# Terrain classes: (class, DS1 sample area, dark, mid, light (sRGB), pattern, roughness, bump strength, note).
# Colours measured on 2026-12-11 from one patch of each surface (see the module docstring).
TERRAIN = [
    ('sand_ochre', 'D1RG04', (120, 64, 24), (144, 88, 44), (184, 120, 60), 'ripples', 0.95, 0.35, 'mesa tops, D1RG02-05'),
    ('sand_gold', 'D1RG04', (196, 132, 68), (208, 144, 72), (236, 164, 88), 'dunes', 0.95, 0.3, 'loose sand patches'),
    ('salt_flat', 'D1RG02', (132, 100, 140), (156, 128, 132), (184, 140, 168), 'grain', 0.9, 0.15, 'lavender floor, D1RG02-05'),
    ('pale_flats', 'D1RG09', (172, 140, 140), (196, 164, 164), (236, 200, 200), 'scour', 0.9, 0.4, 'wind-carved flats, D1RG09-14'),
    ('red_sand', 'D1RG07', (150, 40, 0), (196, 48, 0), (210, 80, 20), 'ripples', 0.95, 0.25, 'D1RG07/08 desert'),
    ('rock_mauve', 'D1RG09', (80, 52, 60), (100, 72, 80), (120, 92, 100), 'rock', 0.85, 0.6, 'outcrop tops, D1RG09-14'),
    ('cliff_face', 'D1RG02', (70, 36, 14), (128, 74, 34), (196, 132, 64), 'strata', 0.9, 0.8, 'south faces of mesas and canyon rims'),
    ('obsidian', 'D1RG06', (4, 4, 20), (40, 28, 36), (68, 64, 80), 'glass', 0.15, 0.5, 'black rock fields, D1RG06/1B'),
    ('lava_crust', 'D1RG06', (12, 12, 32), (156, 24, 0), (228, 52, 0), 'lava', 0.7, 0.4, 'orange ground with bright flecks, D1RG06/1B'),
    ('packed_earth', 'D1RG1E', (88, 68, 40), (124, 92, 64), (144, 112, 80), 'rock', 0.95, 0.3, 'caves and tunnels, D1RG1C-1E'),
    ('farm_soil', 'D1RG26', (96, 48, 32), (164, 104, 64), (200, 132, 80), 'furrows', 0.95, 0.5, 'tilled fields, D1RG26'),
    ('flagstone_blue', 'D1RG0D', (84, 84, 116), (120, 120, 152), (140, 140, 170), 'flags', 0.8, 0.4, 'city floors, D1RG0D'),
    ('flagstone_green', 'D1RG2D', (110, 140, 120), (168, 184, 172), (190, 204, 192), 'flags', 0.8, 0.4, 'temple floors, D1RG2C/2D'),
    ('flagstone_pink', 'D1RG28', (150, 100, 88), (193, 140, 121), (222, 172, 152), 'flags', 0.8, 0.4, 'city floors, D1RG28'),
    ('stone_grey', 'D1RG27', (76, 64, 44), (108, 92, 80), (168, 140, 140), 'flags', 0.85, 0.5, 'stone streets, D1RG27'),
    ('mudbrick', 'D1RG1F', (120, 60, 50), (200, 130, 100), (240, 170, 130), 'bricks', 0.9, 0.5, 'ruin and house walls, D1RG0F/1F'),
    ('brick_red', 'D1RG28', (90, 30, 20), (160, 64, 40), (196, 96, 64), 'bricks', 0.9, 0.5, 'city walls, D1RG28'),
    ('oasis_water', 'D1RG12', (40, 70, 50), (88, 124, 88), (120, 150, 110), 'water', 0.1, 0.05, 'ponds, D1RG12/21'),
]

# Prop materials: (name, dark, mid, light, pattern, roughness, bump). Palette from art/style.json.
PROP_MATS = [
    ('cactus_green', (48, 62, 34), (76, 96, 52), (110, 124, 70), 'ribs', 0.7, 0.3),
    ('scrub_dry', (70, 62, 40), (110, 100, 62), (150, 140, 90), 'grain', 0.9, 0.2),
    ('bone', (170, 150, 120), (220, 205, 175), (240, 232, 214), 'grain', 0.6, 0.2),
    ('bark_dead', (60, 50, 42), (100, 85, 70), (140, 124, 104), 'bark', 0.95, 0.6),
    ('crystal_blue', (40, 80, 120), (110, 170, 210), (190, 230, 250), 'glass', 0.08, 0.2),
]


def nodes_of(mat):
    try:
        mat.use_nodes = True
    except AttributeError:
        pass
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt


def pattern(nt, kind, vec):
    """A height field (0..1 output socket) for a pattern, read at `vec` (object coordinates in metres)."""
    N = nt.nodes.new
    def noise(scale, detail=6, rough=0.55, src=vec):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        nt.links.new(src, n.inputs['Vector']); return n.outputs['Fac']
    def wave(scale, dist, axis='X', kind='BANDS'):
        w = N('ShaderNodeTexWave'); w.wave_type = kind; w.bands_direction = axis
        w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = dist
        w.inputs['Detail'].default_value = 3; nt.links.new(vec, w.inputs['Vector']); return w.outputs['Fac']
    def voronoi(scale, feature='F1'):
        v = N('ShaderNodeTexVoronoi'); v.feature = feature; v.inputs['Scale'].default_value = scale
        nt.links.new(vec, v.inputs['Vector']); return v.outputs['Distance']
    def mix(a, b, f):
        m = N('ShaderNodeMix'); m.data_type = 'FLOAT'; m.inputs['Factor'].default_value = f
        nt.links.new(a, m.inputs['A']); nt.links.new(b, m.inputs['B']); return m.outputs['Result']
    def bricks(w, h, mortar):
        b = N('ShaderNodeTexBrick'); b.inputs['Scale'].default_value = 1.0
        b.inputs['Brick Width'].default_value = w; b.inputs['Row Height'].default_value = h
        b.inputs['Mortar Size'].default_value = mortar; b.inputs['Bias'].default_value = 0.0
        b.inputs['Color1'].default_value = (0.75, 0.75, 0.75, 1); b.inputs['Color2'].default_value = (1, 1, 1, 1)
        b.inputs['Mortar'].default_value = (0, 0, 0, 1)
        # floors (faces up) read bricks on the (x, y) plane, walls on (x + y, z), so a wall's courses run level
        sep = N('ShaderNodeSeparateXYZ'); nt.links.new(vec, sep.inputs[0])
        add = N('ShaderNodeMath'); add.operation = 'ADD'
        nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
        com = N('ShaderNodeCombineXYZ'); nt.links.new(add.outputs[0], com.inputs['X'])
        nt.links.new(sep.outputs['Z'], com.inputs['Y'])
        geo = N('ShaderNodeNewGeometry'); nsep = N('ShaderNodeSeparateXYZ')
        nt.links.new(geo.outputs['Normal'], nsep.inputs[0])
        up = N('ShaderNodeMath'); up.operation = 'GREATER_THAN'; up.inputs[1].default_value = 0.5
        nt.links.new(nsep.outputs['Z'], up.inputs[0])
        pick = N('ShaderNodeMix'); pick.data_type = 'VECTOR'
        nt.links.new(up.outputs[0], pick.inputs['Factor'])
        nt.links.new(com.outputs[0], pick.inputs[4]); nt.links.new(vec, pick.inputs[5])
        nt.links.new(pick.outputs[1], b.inputs['Vector'])
        return mix(b.outputs['Fac'], noise(6), 0.25)
    if kind == 'ripples':
        return mix(wave(1.6, 6, 'Y'), noise(8), 0.35)
    if kind == 'dunes':
        return mix(wave(0.7, 3, 'Y'), noise(3), 0.3)
    if kind == 'grain':
        return mix(noise(14, 8, 0.7), noise(2), 0.4)
    if kind == 'scour':
        return mix(voronoi(2.5, 'SMOOTH_F1'), wave(1.2, 8, 'X'), 0.5)
    if kind == 'rock':
        return mix(noise(3, 10, 0.65), voronoi(4, 'DISTANCE_TO_EDGE'), 0.35)
    if kind == 'strata':
        return mix(wave(2.2, 2.5, 'Z'), noise(5, 8, 0.7), 0.35)
    if kind == 'glass':
        return mix(voronoi(3), noise(10), 0.2)
    if kind == 'lava':        # orange crust with dark cracks: the edge distance is small, so stretch it 3x
        m = N('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.use_clamp = True; m.inputs[1].default_value = 3.0
        nt.links.new(mix(voronoi(2.5, 'DISTANCE_TO_EDGE'), noise(9), 0.25), m.inputs[0]); return m.outputs[0]
    if kind == 'furrows':
        return mix(wave(1.4, 0.8, 'Y'), noise(10), 0.3)
    if kind == 'flags':
        return bricks(0.9, 0.6, 0.03)
    if kind == 'bricks':
        return bricks(0.36, 0.15, 0.015)
    if kind == 'water':
        return noise(1.5, 3, 0.4)
    if kind == 'ribs':
        return mix(wave(0.0, 0.5, 'X', 'RINGS'), noise(12), 0.3)
    if kind == 'bark':
        return mix(wave(2.0, 10, 'Z'), noise(6), 0.4)
    raise ValueError(kind)


def make_material(name, dark, mid, light, kind, rough, bump, emit=None):
    mat = bpy.data.materials.new('mat_' + name)
    nt = nodes_of(mat)
    N = nt.nodes.new
    out = N('ShaderNodeOutputMaterial'); bsdf = N('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs[0], out.inputs['Surface'])
    tc = N('ShaderNodeTexCoord')
    h = pattern(nt, kind, tc.outputs['Object'])
    ramp = N('ShaderNodeValToRGB')
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.25, srgb(dark)      # most fields sit in 0.3-0.7: spread them
    els[1].position, els[1].color = 0.75, srgb(light)
    e = els.new(0.5); e.color = srgb(mid)
    nt.links.new(h, ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.05
    nt.links.new(h, bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    if kind == 'lava':        # the bright flecks glow: emission where the crust is thinnest (high field)
        g = N('ShaderNodeValToRGB'); g.color_ramp.elements[0].position = 0.85
        g.color_ramp.elements[0].color = (0, 0, 0, 1); g.color_ramp.elements[1].color = srgb((255, 140, 20))
        nt.links.new(h, g.inputs['Fac']); nt.links.new(g.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.5
    mat.use_fake_user = True
    return mat


def flat_material(name, rgba, emit=0.0):
    mat = bpy.data.materials.new(name)
    nt = nodes_of(mat)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if emit:
        sh = nt.nodes.new('ShaderNodeEmission'); sh.inputs['Color'].default_value = rgba
        sh.inputs['Strength'].default_value = emit
    else:
        sh = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh.inputs['Base Color'].default_value = rgba
    nt.links.new(sh.outputs[0], out.inputs['Surface'])
    return mat


# --- props -------------------------------------------------------------------------------------------------

def link(obj, coll):
    coll.objects.link(obj)
    return obj


def mesh_obj(name, bm, coll, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    return link(o, coll)


def join(name, parts, coll):
    """Join parts (each with its own material slots) into one object `name`, origin at world 0."""
    bm = bmesh.new()
    mats = []
    for o in parts:
        me = o.data.copy()
        me.transform(o.matrix_world)
        remap = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        for p in me.polygons:
            p.material_index = remap[p.material_index] if remap else 0
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in parts:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    out = mesh_obj(name, bm, coll)
    for m in mats:
        out.data.materials.append(m)
    return out


def part(kind, coll, mat, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), **kw):
    bm = bmesh.new()
    if kind == 'cone':
        bmesh.ops.create_cone(bm, cap_ends=True, segments=kw.get('segments', 8), radius1=kw['r1'],
                              radius2=kw['r2'], depth=kw['depth'])
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, kw['depth'] / 2))   # base at the origin
    elif kind == 'ico':
        bmesh.ops.create_icosphere(bm, subdivisions=kw.get('sub', 3), radius=kw.get('r', 1.0))
    elif kind == 'uv':
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=kw.get('r', 1.0))
    elif kind == 'cube':
        bmesh.ops.create_cube(bm, size=1.0)
    o = mesh_obj('part', bm, coll, mat)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    bpy.context.view_layer.update()
    return o


def displace(o, strength, size, subdiv=3, simple=True):
    sub = o.modifiers.new('subdiv', 'SUBSURF')
    sub.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'
    sub.levels = sub.render_levels = subdiv
    tex = bpy.data.textures.new(o.name + '_noise', 'CLOUDS'); tex.noise_scale = size
    d = o.modifiers.new('displace', 'DISPLACE'); d.texture = tex; d.strength = strength
    d.texture_coords = 'OBJECT' if False else 'LOCAL'
    return o


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data
    o.modifiers.clear()
    o.data = me
    bpy.data.meshes.remove(old)


def prop_boulder(coll, M):
    o = part('ico', coll, M['rock_mauve'], loc=(0, 0, 0.35), scale=(0.9, 0.7, 0.55), sub=3, r=1.0)
    displace(o, 0.35, 0.6, subdiv=1); apply_mods(o)
    return join('prop_boulder', [o], coll)


def prop_mesa(coll, M):
    """A mesa/cliff block 3 x 2.4 x 1.6 m: sand top, strata on the sides, a ragged rim."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(3.0, 2.4, 1.6), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, 0.8), verts=bm.verts)
    for f in bm.faces:
        f.material_index = 0 if f.normal.z > 0.7 else 1
    o = mesh_obj('mesa', bm, coll)
    o.data.materials.append(M['sand_ochre']); o.data.materials.append(M['cliff_face'])
    sub = o.modifiers.new('subdiv', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = sub.render_levels = 5
    tex = bpy.data.textures.new('mesa_noise', 'CLOUDS'); tex.noise_scale = 0.5; tex.noise_depth = 4
    d = o.modifiers.new('displace', 'DISPLACE'); d.texture = tex; d.strength = 0.25; d.texture_coords = 'LOCAL'
    apply_mods(o)
    for v in o.data.vertices:             # keep the foot on the ground
        v.co.z = max(v.co.z, 0.0)
    return join('prop_mesa', [o], coll)


def prop_cactus(coll, M):
    parts = []
    def ribbed(h, r, loc, rot=(0, 0, 0)):
        o = part('cone', coll, M['cactus_green'], loc=loc, rot=rot, r1=r, r2=r * 0.8, depth=h, segments=16)
        for i, v in enumerate(o.data.vertices):     # ribs: every other vertex pulled in
            if i % 2:
                v.co.x *= 0.82; v.co.y *= 0.82
        cap = part('uv', coll, M['cactus_green'], r=r * 0.8)
        cap.parent = None
        cap.location = Vector(loc) + (o.matrix_world.to_3x3() @ Vector((0, 0, h)))
        cap.scale = (1, 1, 0.6)
        return [o, cap]
    parts += ribbed(1.8, 0.16, (0, 0, 0))
    parts += ribbed(0.5, 0.09, (0.14, 0, 0.7), (0, math.radians(60), 0))
    parts += ribbed(0.7, 0.09, (0.38, 0, 0.92))
    parts += ribbed(0.45, 0.08, (-0.13, 0, 0.95), (0, math.radians(-55), 0))
    parts += ribbed(0.55, 0.08, (-0.33, 0, 1.18))
    bpy.context.view_layer.update()
    return join('prop_cactus', parts, coll)


def prop_scrub(coll, M):
    parts = []
    for i in range(18):
        a, t = random.uniform(0, 2 * math.pi), random.uniform(0.2, 1.0)
        parts.append(part('cone', coll, M['scrub_dry'], rot=(t * math.cos(a), t * math.sin(a), 0),
                          r1=0.025, r2=0.004, depth=random.uniform(0.35, 0.8), segments=5))
    for i in range(10):
        a, d = random.uniform(0, 2 * math.pi), random.uniform(0.1, 0.35)
        c = part('ico', coll, M['cactus_green'], loc=(d * math.cos(a), d * math.sin(a), random.uniform(0.25, 0.55)),
                 sub=1, r=random.uniform(0.07, 0.13))
        parts.append(c)
    o = join('prop_scrub', parts, coll)
    o.data.transform(Matrix.Scale(1.6, 4))
    return o


def prop_dead_tree(coll, M):
    parts = [part('cone', coll, M['bark_dead'], r1=0.14, r2=0.05, depth=2.2, segments=9)]
    for z, a, t, L in ((1.0, 0.3, 0.9, 0.9), (1.4, 2.6, 0.8, 0.8), (1.8, 4.4, 0.6, 0.6), (1.2, 4.9, 1.1, 0.7)):
        parts.append(part('cone', coll, M['bark_dead'], loc=(0, 0, z), rot=(t * math.cos(a), t * math.sin(a), 0),
                          r1=0.06, r2=0.01, depth=L, segments=6))
    return join('prop_dead_tree', parts, coll)


def prop_bones(coll, M):
    parts = []
    skull = part('uv', coll, M['bone'], loc=(0.35, -0.15, 0.13), scale=(0.13, 0.17, 0.13))
    parts.append(skull)
    for i in range(4):     # long bones lying about
        a = random.uniform(0, math.pi)
        x, y = random.uniform(-0.5, 0.3), random.uniform(-0.3, 0.4)
        b = part('cone', coll, M['bone'], loc=(x, y, 0.04), rot=(math.pi / 2, 0, a), r1=0.03, r2=0.025, depth=0.6, segments=8)
        parts.append(b)
        for s in (0, 0.6):
            k = Vector((x, y, 0.04)) + b.matrix_world.to_3x3() @ Vector((0, 0, s))
            parts.append(part('uv', coll, M['bone'], loc=k, r=0.05))
    for i in range(5):     # a ribcage: half-hoops standing up
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=False, segments=16, radius=0.22)
        verts = [v for v in bm.verts if v.co.y >= -1e-6]
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -1e-6], context='VERTS')
        geom = bmesh.ops.extrude_edge_only(bm, edges=bm.edges)
        bmesh.ops.translate(bm, verts=[e for e in geom['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, 0.03))
        o = mesh_obj('rib', bm, coll, M['bone'])
        o.location = (-0.35 + i * 0.09, 0.35, 0.0); o.rotation_euler = (math.pi / 2, 0, math.pi / 2)
        sol = o.modifiers.new('solid', 'SOLIDIFY'); sol.thickness = 0.025
        bpy.context.view_layer.update(); apply_mods(o)
        parts.append(o)
    bpy.context.view_layer.update()
    o = join('prop_bones', parts, coll)
    o.data.transform(Matrix.Scale(1.5, 4))
    return o


def prop_shards(coll, M, mat, name):
    parts = []
    for i in range(7):
        a, d = random.uniform(0, 2 * math.pi), random.uniform(0, 0.4)
        t = random.uniform(0.05, 0.5)
        parts.append(part('cone', coll, M[mat], loc=(d * math.cos(a), d * math.sin(a), -0.05),
                          rot=(t * math.cos(a), t * math.sin(a), random.uniform(0, 3)),
                          r1=random.uniform(0.08, 0.18), r2=0.0, depth=random.uniform(0.4, 1.3), segments=5))
    for p in parts:
        for poly in p.data.polygons:
            poly.use_smooth = False
    return join(name, parts, coll)


def prop_wall(coll, M, mat, name, coping):
    """A 3 m wall segment 0.5 m thick, 2 m high, with a rough coping."""
    body = part('cube', coll, M[mat], loc=(0, 0, 1.0), scale=(3.0, 0.5, 2.0))
    cop = part('cube', coll, M[coping], loc=(0, 0, 2.06), scale=(3.1, 0.6, 0.14))
    displace(cop, 0.06, 0.15, subdiv=3); apply_mods(cop)
    return join(name, [body, cop], coll)


def build_props(coll, M):
    return [
        prop_mesa(coll, M), prop_boulder(coll, M), prop_cactus(coll, M), prop_scrub(coll, M),
        prop_dead_tree(coll, M), prop_bones(coll, M),
        prop_shards(coll, M, 'obsidian', 'prop_obsidian_shards'), prop_shards(coll, M, 'crystal_blue', 'prop_crystals'),
        prop_wall(coll, M, 'mudbrick', 'prop_wall_mudbrick', 'packed_earth'),
        prop_wall(coll, M, 'brick_red', 'prop_wall_brick_red', 'packed_earth'),
        prop_wall(coll, M, 'stone_grey', 'prop_wall_stone', 'rock_mauve'),
    ]


# --- sheet -------------------------------------------------------------------------------------------------

def label(text, loc, coll, mat):
    cu = bpy.data.curves.new('sheet_label', 'FONT'); cu.body = text; cu.size = 0.32; cu.align_x = 'CENTER'
    o = bpy.data.objects.new('sheet_label', cu); o.data.materials.append(mat)
    o.location = loc; o.rotation_euler = (math.pi / 2 - math.radians(ELEV), 0, 0)   # face the camera
    return link(o, coll)


def build_sheet(sc, M, props):
    coll = bpy.data.collections.new('sheet'); sc.collection.children.link(coll)
    txt = flat_material('sheet_text', (1, 1, 0.75, 1), emit=1.0)
    COLS, DX, DY, TILE = 6, 3.6, 5.2, 3.0
    cells = [('mat', n) for n, *_ in TERRAIN] + [('prop', p) for p in props]
    for i, (kind, it) in enumerate(cells):
        cx, cy = (i % COLS) * DX, -(i // COLS) * DY
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        hgt = 1.2 if it == 'cliff_face' else 0.3     # cliff_face is a wall material: show its south face
        bmesh.ops.scale(bm, vec=(TILE, TILE, hgt), verts=bm.verts); bmesh.ops.translate(bm, vec=(0, 0, -hgt / 2), verts=bm.verts)
        tile = mesh_obj('sheet_tile', bm, coll, M[it] if kind == 'mat' else M['salt_flat'])
        tile.location = (cx, cy, 0)
        if kind == 'prop':
            it.location = (cx, cy + 0.2, 0)
        label(it if kind == 'mat' else it.name, (cx, cy - TILE / 2 - 0.45, -1.2 if it == 'cliff_face' else 0), coll, txt)
    bpy.context.view_layer.update()

    e = math.radians(ELEV)
    up, fwd = Vector((0, math.sin(e), math.cos(e))), Vector((0, math.cos(e), -math.sin(e)))
    pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type in ('MESH', 'FONT') for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.dot(up) for p in pts]
    pad = 0.6
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    cd = bpy.data.cameras.new('sheet_cam'); cd.type = 'ORTHO'; cd.sensor_fit = 'VERTICAL'; cd.ortho_scale = y1 - y0
    cam = link(bpy.data.objects.new('sheet_cam', cd), sc.collection)
    cam.location = Vector(((x0 + x1) / 2, 0, 0)) + up * ((y0 + y1) / 2) - fwd * 40
    cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    cd.clip_end = 200
    sc.camera = cam
    r = sc.render
    r.resolution_y = round((y1 - y0) * PPM)
    r.resolution_x = round((x1 - x0) * PPM / STRETCH)
    r.pixel_aspect_x, r.pixel_aspect_y = STRETCH, 1.0
    r.resolution_percentage = 100
    sun = link(bpy.data.objects.new('sheet_sun', bpy.data.lights.new('sheet_sun', 'SUN')), sc.collection)
    sun.data.energy = 3.5
    sun.rotation_euler = tuple(math.radians(a) for a in SUN)


def pilot_parts(coll, M):
    """Pilot crop IDs. Local X follows the rim, south is -Y. Modules span four metres."""
    for key, pattern_name, dark, mid, light in [
        ('F009', 'rock', (64,16,32), (100,72,80), (184,140,168)),
        ('M023', 'grain', (80,40,52), (100,72,80), (120,92,100)),
        ('F007', 'rock', (120,92,100), (212,176,176), (236,200,200)),
        ('M016', 'ripples', (184,152,152), (196,164,164), (224,188,184)),
        ('F042', 'grain', (64,24,8), (128,36,12), (196,88,44)),
        ('M065', 'bricks', (29,13,1), (128,36,12), (196,88,44)),
        ('M069', 'flags', (184,144,68), (164,112,112), (252,164,164)),
        ('M079', 'grain', (112,88,44), (128,96,52), (132,116,48)),
    ]:
        M[key] = make_material(key, dark, mid, light, pattern_name, .9, .45)
    for key, rgb in [('twig', (42,12,4)), ('brass', (184,144,68)),
                     ('red', (255,46,14)), ('green', (46,240,128))]:
        M[key] = flat_material('mat_' + key, srgb(rgb), 2 if key in ('red', 'green') else 0)

    rng = random.Random(928)
    props, pieces = [], []

    def add(mat, pos, size, kind='cube', angle=0):
        o = part(kind, coll, M[mat], pos, (0,0,angle), size, sub=2)
        if kind == 'cube':
            bevel = o.modifiers.new('worn edges', 'BEVEL')
            bevel.width = .045
            apply_mods(o)
        pieces.append(o)

    def finish(name):
        obj = join('prop_' + name, pieces, coll)
        for poly in obj.data.polygons:
            poly.use_smooth = False
        props.append(obj)
        pieces.clear()

    def vine(z, crest=False):
        for i in range(32):
            x = -1.9375 + i / 8
            a = math.pi * x
            y = .23 * math.sin(a)
            if crest:
                add('twig', (x,-.34,z+y), (.18,.11,.11), 'ico')
                if i%4 == 1:
                    add('twig', (x,-.34,z+y-.24), (.05,.06,.32), 'ico')
                    add('twig', (x+.09,-.34,z+y+.12), (.06,.05,.18), 'ico')
                continue
            add('twig', (x,y,z), (.18,.055,.05), angle=.65*math.cos(a))
            if i % 4 == 1:
                d = (-1)**(i//4)
                add('twig', (x+.09,y+.14*d,z), (.38,.037,.04), angle=d)
                add('twig', (x+.13,y+.32*d,z), (.19,.025,.03), angle=-d)

    for key in ('M023', 'M016', 'M065', 'M069', 'M079'):
        add(key, (0,0,-.08), (4,4,.16))
        if key == 'M016':
            for _ in range(22):
                r = rng.uniform(.025,.11)
                add('M023', (rng.uniform(-1.8,1.8),rng.uniform(-1.8,1.8),0), (r,r*.7,r*.5), 'ico')
        if key == 'M069':
            vine(.02)
        finish(key)

    # Continuous open strip with identical edge profiles for Array + Curve.
    h = 64*3/(PPM*math.cos(math.radians(ELEV)))
    bm = bmesh.new()
    rows = []
    for j in range(21):
        row = []
        for i in range(17):
            edge = i in (0,16) or j in (0,20)
            jitter = 0 if edge else rng.uniform(-.07,.07)
            y = .12*math.cos(j*.84) if j != 20 else 0
            if not edge:
                y += rng.uniform(-.17,.17) + .16*math.sin(i*1.7+j*.23)
            row.append(bm.verts.new((-2+i/4+jitter,y,h*j/20+jitter)))
            if i and j:
                a,b = rows[-1][i-1:i+1]
                bm.faces.new((a,b,row[i]))
                bm.faces.new((a,row[i],row[i-1]))
        rows.append(row)
    pieces.append(mesh_obj('rim', bm, coll, M['F009']))
    finish('F009')
    for v in range(3):
        for i in range(7+v*3):
            x = rng.uniform(-1.4,1.4)
            r = rng.uniform(.25,.7)
            add('F007', (x,x*.5+rng.uniform(-.5,.5),r*.19),
                (r*1.35,r*.66,r*(.38+.15*v)), 'ico', rng.uniform(-.6,.3))
        finish('F007_' + str(v+1))

    def run(x,y,n,turn=False):
        def block(mat,u,z,w,t,d,offset=0):
            pos = (x-offset,y+u,z) if turn else (x+u,y+offset,z)
            add(mat,pos,(t,w,d) if turn else (w,t,d))
        block('twig',0,1.15,n,.92,2.3)
        for j in range(8):
            for i in range(n+1):
                start = i - .5*(j%2)
                lo,hi = max(0,start),min(n,start+1)
                if hi > lo:
                    block('F042',(lo+hi-n)/2,.15+.29*j,hi-lo-.012,1,.28)
        block('M065',0,2.41,n,1.08,.2)

    for style in ('straight','lamp','crest','outer','inner','end'):
        if style in ('outer','inner'):
            run(0,0,4)
            run(1.5,2 if style == 'outer' else -2,3,True)
        elif style == 'end':
            run(-.5,0,3)
            add('F042',(1.5,0,1.3),(1,1.22,2.6))
            add('M065',(1.5,0,2.68),(1,1.36,.18))
        else:
            run(0,0,4)
        if style == 'crest':
            vine(2.8, crest=True)
        if style == 'lamp':
            for x,c in [(-1,'red'),(1,'green')]:
                add('twig',(x,-.54,1.62),(.56,.18,.82))
                add(c,(x,-.73,1.65),(.19,.19,.27),'ico')
                for z in (1.36,1.94):
                    add('brass',(x,-.73,z),(.48,.47,.11))
        finish('F042_' + style)
    return props


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH') if e in engines)
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('world'); sc.world = world
    try:
        world.use_nodes = True
    except AttributeError:
        pass
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.35, 0.33, 0.3, 1); bg.inputs['Strength'].default_value = 0.6

    M = {}
    for name, _area, dark, mid, light, kind, rough, bump, _note in TERRAIN:
        M[name] = make_material(name, dark, mid, light, kind, rough, bump)
    for name, dark, mid, light, kind, rough, bump in PROP_MATS:
        M[name] = make_material(name, dark, mid, light, kind, rough, bump)
    pc = bpy.data.collections.new('kit_props'); sc.collection.children.link(pc)
    props = build_props(pc, M)
    props.extend(pilot_parts(pc, M))
    for m in M.values():
        m.asset_mark()
    for o in props:
        o.asset_mark()
    if SHEET:
        build_sheet(sc, M, props)
        sc.render.filepath = SHEET
        sc.render.image_settings.file_format = 'PNG'
        os.makedirs(os.path.dirname(SHEET), exist_ok=True)
        bpy.ops.render.render(write_still=True)
        print('sheet', SHEET, sc.render.resolution_x, sc.render.resolution_y)
        for o in [o for o in sc.objects if o.name.startswith('sheet_')]:   # the kit file holds the kit only
            bpy.data.objects.remove(o, do_unlink=True)
        for o in props:
            o.location = (0, 0, 0)
        bpy.data.collections.remove(bpy.data.collections['sheet'])
    os.makedirs(os.path.dirname(KIT), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0      # no kit.blend1 backup beside the committed file
    bpy.ops.wm.save_as_mainfile(filepath=KIT, compress=True)
    print('kit', KIT, len(M), 'materials', len(props), 'props')


main()
