"""Kiln-built Athasian gear meshes for render_sprites.py's FREE_GEAR (sprite3d-kiln-athasian-gear).

usage: blender.exe --background --factory-startup --python-exit-code 1 --python tools/blender/kiln_gear.py --
           build  <sword|axe|spear|bow|shield|all> <out dir> [--review <review dir>]
           render <item> <frames dir> [render_sprites.py options] [--glb PATH] [--matmap JSON]

Follows blender-kiln's prop method: each item is a brief with Athasian materials only (bone, obsidian, hide,
wood; no metal), built as separate welded parts with recalculated outward normals, exported as GLB, and reviewed
from four angles before swapping into render_sprites.py's FREE_GEAR.

Material names follow tools/blender/free_gear.py's NAMED table so free_gear.face_classes maps them cleanly:
  hard   -> contains 'Grey' (e.g. M_Bone_Grey, M_Obsidian_Grey)
  soft   -> contains 'Wood' or 'Leather' (e.g. M_Wood_Hide, M_Wood_Haft)
  accent -> contains 'Gem' (e.g. M_Obsidian_Gem, M_Bone_Gem)

Real-world sizes match render_sprites.GEAR placeholders (mannequin hand at 60 px/m):
  sword  0.80 m (grip at origin, tip +Y 0.69 m, pommel -Y 0.11 m; fit mode 'grip')
  axe    0.64 m (grip at origin, head +Y 0.46 m, main blade +Z 0.155 m; fit mode 'grip')
  spear  1.90 m (grip at origin, tip +Y 1.50 m, butt -Y 0.40 m; fit mode 'grip')
  bow    1.28 m (grip at origin, limbs +-Y 0.64 m curving toward archer +Z 0.17 m; fit mode 'center')
  shield 0.60 m (domed round board, front +Z, grip -Z; fit mode 'center', from kiln_trial.py)
"""
import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# Material definitions: (name, rgb, roughness, flat_shade)
# Names intentionally include Grey / Wood / Gem for free_gear.face_classes (hard / soft / accent).
MAT_WOOD_HIDE = ('M_Wood_Hide', (0.52, 0.38, 0.24), 0.80, False)
MAT_WOOD_HAFT = ('M_Wood_Haft', (0.36, 0.22, 0.11), 0.75, False)
MAT_WOOD_GRIP = ('M_Wood_Leather_Grip', (0.28, 0.17, 0.09), 0.85, False)
MAT_BONE_HARD = ('M_Bone_Grey', (0.78, 0.68, 0.50), 0.55, False)
MAT_BONE_ACCENT = ('M_Bone_Gem', (0.80, 0.70, 0.52), 0.55, False)
MAT_OBSIDIAN_HARD = ('M_Obsidian_Grey', (0.03, 0.028, 0.035), 0.12, True)
MAT_OBSIDIAN_ACCENT = ('M_Obsidian_Gem', (0.03, 0.028, 0.035), 0.12, True)

# FREE_GEAR target entries for each kiln item: (glb filename, fit mode, {class: FREE_MATS key})
KILN_FREE_GEAR = {
    'sword': ('kiln_sword.glb', 'grip', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
    'axe': ('kiln_axe.glb', 'grip', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
    'spear': ('kiln_spear.glb', 'grip', {'hard': 'obsidian', 'soft': 'wood', 'accent': 'bone'}),
    'bow': ('kiln_bow.glb', 'center', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
    'shield': ('kiln_shield.glb', 'center', {'hard': 'bone', 'soft': 'wood', 'accent': 'obsidian'}),
}


# ---- geometry primitives ----------------------------------------------------------------------------------------

def make_part(objs, name, mat_spec, build_fn):
    """Build one welded mesh part with outward normals and an Athasian Principled BSDF material."""
    nm, rgb, rough, flat = mat_spec
    bm = bmesh.new()
    build_fn(bm)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = not flat
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    m.diffuse_color = (*rgb, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    objs.append(o)
    return o


def lathe(bm, profile, segs=48, z0=0.0, xy=(0.0, 0.0), axis='Z'):
    """Closed solid of revolution: profile [(r, h)] from axis round to axis, along Z or Y."""
    rings = []
    for r, h in profile:
        if r < 1e-6:
            p = (xy[0], xy[1], z0 + h) if axis == 'Z' else (xy[0], z0 + h, xy[1])
            rings.append([bm.verts.new(p)])
        else:
            ring = []
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                c, s = r * math.cos(a), r * math.sin(a)
                p = (xy[0] + c, xy[1] + s, z0 + h) if axis == 'Z' else (xy[0] + c, z0 + h, xy[1] + s)
                ring.append(bm.verts.new(p))
            rings.append(ring)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1 and len(b) == 1:
                continue
            elif len(a) == 1:
                faces.append(bm.faces.new((a[0], b[j], b[i])))
            elif len(b) == 1:
                faces.append(bm.faces.new((a[i], a[j], b[0])))
            else:
                faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    return faces


def loft(bm, sections, cap_start=True, cap_end=True):
    """Connect a sequence of 3D rings (each a list of Vector/tuples, or a 1-element tip) into a solid."""
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        elif len(a) == 1:
            n = len(b)
            for i in range(n):
                bm.faces.new((a[0], b[(i + 1) % n], b[i]))
        elif len(b) == 1:
            n = len(a)
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[0]))
        else:
            n = len(a)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_start and len(rings[0]) >= 3:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end and len(rings[-1]) >= 3:
        bm.faces.new(rings[-1])


def tube_along(bm, points, radii, segs=16, rx_scale=1.0, ry_scale=1.0, cap=True):
    """Sweep a circular/elliptical cross-section along 3D polyline points with parallel-transport frames."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    tangents = []
    for i in range(n):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        tangents.append(t)
    # initial normal frame perpendicular to tangents[0]
    ref = Vector((1, 0, 0)) if abs(tangents[0].x) < 0.8 else Vector((0, 0, 1))
    u = ref.cross(tangents[0]).normalized()
    v = tangents[0].cross(u).normalized()
    sections = []
    for i, (p, r, t) in enumerate(zip(pts, radii, tangents)):
        if i > 0:
            q = tangents[i - 1].rotation_difference(t)
            u = (q @ u).normalized()
            v = t.cross(u).normalized()
        if r < 1e-6:
            sections.append([p])
        else:
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                ring.append(p + u * (r * rx_scale * math.cos(a)) + v * (r * ry_scale * math.sin(a)))
            sections.append(ring)
    loft(bm, sections, cap_start=cap, cap_end=cap)


# ---- item builders ----------------------------------------------------------------------------------------------

def build_shield():
    """SM_Shield: 0.60 m Athasian round hide-over-wood shield, bone rim/boss, 8 obsidian studs, hide grip."""
    R, H, T = 0.30, 0.045, 0.022
    Rs = (R * R + H * H) / (2 * H)
    front = [(R * k / 8, math.sqrt(Rs * Rs - (R * k / 8) ** 2) - (Rs - H)) for k in range(9)]
    board = front + [(R, front[-1][1] - T)] + [(r, z - T) for r, z in reversed(front[:-1])]
    objs = []
    make_part(objs, 'SM_Shield_Board', MAT_WOOD_HIDE, lambda bm: lathe(bm, board, 64))
    rim = [(R + 0.012 * math.cos(a), -T / 2 + 0.016 * math.sin(a))
           for a in [math.pi / 2 + 2 * math.pi * i / 12 for i in range(13)]]
    make_part(objs, 'SM_Shield_Rim', MAT_BONE_HARD,
              lambda bm: lathe(bm, [(R, 0.016 - T / 2)] + rim[1:-1] + [(R, 0.016 - T / 2 - 1e-4)], 64))
    boss = ([(0.0, H + 0.055)]
            + [(0.075 * math.sin(a), H + 0.055 * math.cos(a)) for a in [math.pi / 2 * k / 6 for k in range(1, 7)]]
            + [(0.085, H - 0.002), (0.0, H - 0.01)])
    make_part(objs, 'SM_Shield_Boss', MAT_BONE_HARD, lambda bm: lathe(bm, boss, 32))

    def studs(bm):
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8
            r = 0.21
            z = math.sqrt(Rs * Rs - r * r) - (Rs - H)
            lathe(bm, [(0.0, 0.014), (0.012, 0.008), (0.016, 0.0), (0.0, -0.004)], 12, z,
                  (r * math.cos(a), r * math.sin(a)))
    make_part(objs, 'SM_Shield_Studs', MAT_OBSIDIAN_ACCENT, studs)

    def grip(bm):
        g = bmesh.ops.create_cube(bm, size=1)['verts']
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, -T - 0.03)) @ Matrix.Diagonal((0.03, 0.16, 0.03, 1)),
                            verts=g)
    make_part(objs, 'SM_Shield_Grip', MAT_WOOD_HIDE, grip)
    return objs


def build_sword():
    """SM_Sword: 0.80 m Athasian carved-bone broadsword with inlaid obsidian edge teeth, horn guard, hide grip."""
    objs = []

    def blade(bm):
        # Hexagonal/diamond carved bone blade with central spine ridge, organic leaf swell, tip at Y = +0.69
        # (y, half_width_x, edge_z, spine_z)
        stations = [
            (0.08, 0.028, 0.005, 0.013),
            (0.14, 0.030, 0.004, 0.013),
            (0.32, 0.033, 0.004, 0.012),
            (0.48, 0.035, 0.004, 0.011),
            (0.58, 0.031, 0.003, 0.009),
            (0.64, 0.019, 0.002, 0.006),
        ]
        secs = []
        for y, wx, ez, sz in stations:
            secs.append([
                (wx, y, 0.0),
                (wx * 0.55, y, ez),
                (0.0, y, sz),
                (-wx * 0.55, y, ez),
                (-wx, y, 0.0),
                (-wx * 0.55, y, -ez),
                (0.0, y, -sz),
                (wx * 0.55, y, -ez),
            ])
        secs.append([(0.0, 0.69, 0.0)])
        loft(bm, secs, cap_start=True, cap_end=False)

    make_part(objs, 'SM_Sword_Blade', MAT_BONE_HARD, blade)

    def guard(bm):
        # Curved beast-horn crossguard sweeping along X from -0.095 to +0.095, curving slightly forward (+Y)
        pts, rads = [], []
        for k in range(13):
            t = -1.0 + 2.0 * k / 12.0
            x = 0.095 * t
            y = 0.072 + 0.022 * (t * t)
            r = 0.019 * (1.0 - 0.68 * abs(t) ** 1.3)
            pts.append((x, y, 0.0))
            rads.append(max(0.004, r))
        tube_along(bm, pts, rads, segs=12, rx_scale=1.0, ry_scale=0.85, cap=True)

    make_part(objs, 'SM_Sword_Guard', MAT_BONE_HARD, guard)

    def obsidian_teeth(bm):
        # 6 pairs of serrated knapped obsidian blades inlaid along both edges of the bone blade
        for side in (-1.0, 1.0):
            for i in range(6):
                y0 = 0.14 + i * 0.074
                ym = y0 + 0.034
                y1 = y0 + 0.066
                # follow blade width contour
                bx = 0.029 + 0.005 * math.sin(math.pi * i / 5.5)
                tx = bx + 0.015  # protruding obsidian edge
                secs = [
                    [(side * (bx - 0.004), y0, 0.0), (side * (bx - 0.002), y0, 0.005),
                     (side * (bx - 0.002), y0, -0.005)],
                    [(side * tx, ym, 0.0), (side * (bx + 0.003), ym, 0.006),
                     (side * (bx + 0.003), ym, -0.006)],
                    [(side * (bx - 0.004), y1, 0.0), (side * (bx - 0.002), y1, 0.005),
                     (side * (bx - 0.002), y1, -0.005)],
                ]
                loft(bm, secs, cap_start=True, cap_end=True)

    make_part(objs, 'SM_Sword_Obsidian_Edges', MAT_OBSIDIAN_ACCENT, obsidian_teeth)

    def pommel(bm):
        # Faceted obsidian pommel stone at Y = -0.11..-0.075
        prof = [
            (0.0, -0.110),
            (0.016, -0.104),
            (0.021, -0.092),
            (0.015, -0.078),
            (0.0, -0.074),
        ]
        lathe(bm, prof, segs=8, axis='Y')

    make_part(objs, 'SM_Sword_Pommel', MAT_OBSIDIAN_ACCENT, pommel)

    def grip(bm):
        # Hide-wrapped oval handle (Y = -0.08 to +0.075) with raised sinew ridges + collar wrap
        prof = [(0.0, -0.080)]
        for k in range(15):
            y = -0.078 + 0.152 * k / 14.0
            ridge = 0.0022 * math.sin(k * math.pi)
            r = 0.0155 + 0.002 * (1.0 - abs(y) / 0.08) + ridge
            prof.append((r, y))
        prof.append((0.0, 0.078))
        lathe(bm, prof, segs=16, axis='Y')
        # Scale slightly oval (wider in X)
        for v in bm.verts:
            v.co.x *= 1.18
            v.co.z *= 0.92
        # Lashing collar over the blade-guard junction (Y = 0.065..0.115)
        collar = [
            (0.0, 0.065), (0.024, 0.068), (0.026, 0.090), (0.022, 0.112), (0.0, 0.115)
        ]
        verts_before = set(bm.verts)
        lathe(bm, collar, segs=16, axis='Y')
        for v in bm.verts:
            if v not in verts_before:
                v.co.x *= 1.35
                v.co.z *= 0.78

    make_part(objs, 'SM_Sword_Grip', MAT_WOOD_GRIP, grip)
    return objs


def build_axe():
    """SM_Axe: 0.64 m Athasian obsidian-bladed battleaxe, wooden haft, bone socket lashings & pommel."""
    objs = []

    def haft(bm):
        # Subtle S-curve hardwood shaft from Y = -0.075 to +0.555
        pts = [
            (0.0, -0.075, -0.006),
            (0.0, -0.020, -0.002),
            (0.0, 0.080, 0.002),
            (0.0, 0.220, 0.005),
            (0.0, 0.360, 0.002),
            (0.0, 0.460, 0.000),
            (0.0, 0.555, 0.000),
        ]
        rads = [0.019, 0.015, 0.015, 0.016, 0.017, 0.020, 0.018]
        tube_along(bm, pts, rads, segs=16, rx_scale=0.88, ry_scale=1.15, cap=True)

    make_part(objs, 'SM_Axe_Haft', MAT_WOOD_HAFT, haft)

    def blade(bm):
        # Heavy knapped obsidian crescent main blade on +Z (Z up to +0.160, Y from 0.33 to 0.57)
        # Lofted along Z from haft socket (Z = +0.010) out to curved 5-point crescent edge (Z = +0.160)
        main_stations = [
            # (z, y_min, y_max, half_x, arch)
            (0.010, 0.415, 0.505, 0.018, 0.002),
            (0.045, 0.395, 0.525, 0.016, 0.006),
            (0.085, 0.370, 0.545, 0.013, 0.012),
            (0.125, 0.345, 0.562, 0.007, 0.018),
            (0.155, 0.332, 0.572, 0.0015, 0.022),
        ]
        secs = []
        for z, y0, y1, hx, arch in main_stations:
            ym = 0.5 * (y0 + y1)
            dy = 0.5 * (y1 - y0)
            # 12-vertex smooth crescent profile in Y-Z with faceted bevel in X
            secs.append([
                (0.0, y0, z - arch * 0.8),
                (hx * 0.65, ym - dy * 0.72, z - arch * 0.2),
                (hx * 0.92, ym - dy * 0.35, z + arch * 0.65),
                (hx, ym, z + arch),
                (hx * 0.92, ym + dy * 0.35, z + arch * 0.65),
                (hx * 0.65, ym + dy * 0.72, z - arch * 0.2),
                (0.0, y1, z - arch * 0.8),
                (-hx * 0.65, ym + dy * 0.72, z - arch * 0.2),
                (-hx * 0.92, ym + dy * 0.35, z + arch * 0.65),
                (-hx, ym, z + arch),
                (-hx * 0.92, ym - dy * 0.35, z + arch * 0.65),
                (-hx * 0.65, ym - dy * 0.72, z - arch * 0.2),
            ])
        loft(bm, secs, cap_start=True, cap_end=True)

        # Rear counterweight obsidian spike on -Z (Z from -0.010 to -0.068)
        spike_stations = [
            (-0.010, 0.435, 0.485, 0.014),
            (-0.038, 0.445, 0.480, 0.009),
            (-0.068, 0.460, 0.465, 0.002),
        ]
        ssecs = []
        for z, y0, y1, hx in spike_stations:
            ym = 0.5 * (y0 + y1)
            ssecs.append([
                (0.0, y0, z),
                (hx, ym, z),
                (0.0, y1, z),
                (-hx, ym, z),
            ])
        loft(bm, ssecs, cap_start=True, cap_end=True)

    make_part(objs, 'SM_Axe_Blade', MAT_OBSIDIAN_HARD, blade)

    def bone_lashing(bm):
        # Carved bone socket collar & cheek plates binding the obsidian head to the haft (Y = 0.39..0.52)
        collar = [
            (0.0, 0.392),
            (0.022, 0.398),
            (0.025, 0.420),
            (0.023, 0.460),
            (0.025, 0.500),
            (0.022, 0.520),
            (0.0, 0.525),
        ]
        verts_before = set(bm.verts)
        lathe(bm, collar, segs=16, axis='Y')
        for v in bm.verts:
            if v not in verts_before:
                v.co.x *= 1.05
                v.co.z *= 1.35
        # Bone pommel cap at butt (Y = -0.085..-0.060)
        pom = [(0.0, -0.085), (0.021, -0.078), (0.022, -0.064), (0.0, -0.060)]
        lathe(bm, pom, segs=16, axis='Y')
        # Bone crown cap at top of haft (Y = 0.545..0.568)
        top = [(0.0, 0.545), (0.019, 0.550), (0.016, 0.562), (0.0, 0.568)]
        lathe(bm, top, segs=16, axis='Y')

    make_part(objs, 'SM_Axe_Bone_Lashing', MAT_BONE_ACCENT, bone_lashing)
    return objs


def build_spear():
    """SM_Spear: 1.90 m Athasian obsidian-headed war spear, hardwood shaft, bone cross-lugs & butt-cap."""
    objs = []

    def shaft(bm):
        # Long tapered hardwood shaft from Y = -0.36 to +1.22, with hide grip wrap around Y = -0.08..+0.12
        prof = [
            (0.0, -0.360),
            (0.013, -0.355),
            (0.0145, -0.100),
            (0.0175, -0.080),
            (0.0175, 0.120),
            (0.0150, 0.140),
            (0.0165, 0.850),
            (0.0180, 1.180),
            (0.0160, 1.230),
            (0.0, 1.235),
        ]
        lathe(bm, prof, segs=16, axis='Y')

    make_part(objs, 'SM_Spear_Shaft', MAT_WOOD_HAFT, shaft)

    def head(bm):
        # Broad knapped obsidian leaf spearhead (Y = 1.19..1.50, max width 0.096 m in X, diamond ridge in Z)
        stations = [
            # (y, half_x, half_z)
            (1.190, 0.018, 0.014),
            (1.235, 0.042, 0.017),
            (1.285, 0.048, 0.017),
            (1.355, 0.038, 0.013),
            (1.425, 0.022, 0.009),
            (1.472, 0.009, 0.005),
        ]
        secs = []
        for y, hx, hz in stations:
            secs.append([
                (hx, y, 0.0),
                (hx * 0.45, y, hz * 0.6),
                (0.0, y, hz),
                (-hx * 0.45, y, hz * 0.6),
                (-hx, y, 0.0),
                (-hx * 0.45, y, -hz * 0.6),
                (0.0, y, -hz),
                (hx * 0.45, y, -hz * 0.6),
            ])
        secs.append([(0.0, 1.500, 0.0)])
        loft(bm, secs, cap_start=True, cap_end=False)

    make_part(objs, 'SM_Spear_Head', MAT_OBSIDIAN_HARD, head)

    def bone_collar(bm):
        # Carved bone socket collar (Y = 1.10..1.21) + twin bone cross-lugs (X = +-0.060)
        collar = [
            (0.0, 1.100),
            (0.023, 1.112),
            (0.026, 1.155),
            (0.024, 1.200),
            (0.0, 1.210),
        ]
        lathe(bm, collar, segs=16, axis='Y')
        # Twin bone cross-lugs at Y = 1.16
        pts = [(-0.060, 1.150, 0.0), (-0.030, 1.160, 0.0), (0.0, 1.165, 0.0),
               (0.030, 1.160, 0.0), (0.060, 1.150, 0.0)]
        rads = [0.006, 0.012, 0.016, 0.012, 0.006]
        tube_along(bm, pts, rads, segs=10, cap=True)
        # Bone butt-cap at Y = -0.40..-0.34
        butt = [(0.0, -0.400), (0.012, -0.388), (0.016, -0.355), (0.015, -0.340), (0.0, -0.335)]
        lathe(bm, butt, segs=14, axis='Y')

    make_part(objs, 'SM_Spear_Collar', MAT_BONE_ACCENT, bone_collar)
    return objs


def build_bow():
    """SM_Bow: 1.28 m Athasian horn-and-wood composite recurve bow, limbs +-Y curving toward +Z, sinew string."""
    objs = []

    def bow_curve(t):
        """t in [-1, 1] -> (0, y, z) along the bow's belly; grip at (0,0,0), tips at (0, +-0.64, +0.255)."""
        a = abs(t)
        y = 0.64 * t
        # Deep Athasian composite recurve: bold D-arc toward +Z so silhouette + string read at 60 px/m
        z = 0.305 * (a ** 1.55) - 0.050 * (a ** 3.8)
        return (0.0, y, z)

    def limbs(bm):
        # Wooden composite limbs from t = -0.78 to +0.78 (bone/horn siyahs take over toward the tips)
        ts = [-0.78 + 1.56 * k / 24.0 for k in range(25)]
        pts = [bow_curve(t) for t in ts]
        rads = [0.0175 - 0.0040 * abs(t) for t in ts]
        tube_along(bm, pts, rads, segs=12, rx_scale=1.15, ry_scale=0.90, cap=True)

    make_part(objs, 'SM_Bow_Limbs', MAT_WOOD_HAFT, limbs)

    def grip(bm):
        # Hide-wrapped central grip (t in [-0.13, +0.13])
        ts = [-0.13 + 0.26 * k / 8.0 for k in range(9)]
        pts = [bow_curve(t) for t in ts]
        rads = [0.0210 + 0.0020 * math.cos(math.pi * t / 0.13) for t in ts]
        tube_along(bm, pts, rads, segs=14, rx_scale=1.05, ry_scale=1.10, cap=True)

    make_part(objs, 'SM_Bow_Grip', MAT_WOOD_GRIP, grip)

    def horn_tips_and_string(bm):
        # Bone/horn siyahs (recurve tips) at both ends: |t| in [0.71, 1.0], socketing cleanly over limbs
        for s in (-1.0, 1.0):
            ts = [s * (0.71 + 0.29 * k / 8.0) for k in range(9)]
            pts = [bow_curve(t) for t in ts]
            rads = [0.0175 * (1.0 - 0.50 * (k / 8.0)) for k in range(9)]
            tube_along(bm, pts, rads, segs=12, rx_scale=1.18, ry_scale=1.05, cap=True)
            # Bone limb-binding band midway up each limb
            bt = [s * (0.36 + 0.08 * k / 4.0) for k in range(5)]
            bpts = [bow_curve(t) for t in bt]
            brads = [0.0185 for _ in bt]
            tube_along(bm, bpts, brads, segs=12, rx_scale=1.18, ry_scale=0.95, cap=True)
        # Pale sinew bowstring stretched between the nocks (thick enough to read cleanly at 60 px/m)
        p0 = bow_curve(-0.96)
        p1 = bow_curve(0.96)
        tube_along(bm, [p0, (0.0, 0.0, p0[2]), p1], [0.0055, 0.0055, 0.0055], segs=8, cap=True)

    make_part(objs, 'SM_Bow_Horn_String', MAT_BONE_HARD, horn_tips_and_string)

    def riser_accents(bm):
        # Two small dark obsidian/chitin collar rings flanking the hide grip
        for s in (-1.0, 1.0):
            ts = [s * (0.125 + 0.035 * k / 3.0) for k in range(4)]
            pts = [bow_curve(t) for t in ts]
            rads = [0.0225 for _ in ts]
            tube_along(bm, pts, rads, segs=12, rx_scale=1.10, ry_scale=1.10, cap=True)

    make_part(objs, 'SM_Bow_Accents', MAT_OBSIDIAN_ACCENT, riser_accents)
    return objs


BUILDERS = {
    'sword': build_sword,
    'axe': build_axe,
    'spear': build_spear,
    'bow': build_bow,
    'shield': build_shield,
}


# ---- export & close-up review renders ---------------------------------------------------------------------------

def mesh_stats(objs):
    return {
        o.name: {
            'verts': len(o.data.vertices),
            'tris': sum(len(p.vertices) - 2 for p in o.data.polygons),
            'size_m': [round(x, 3) for x in o.dimensions],
            'mat': o.data.materials[0].name if o.data.materials else None,
        }
        for o in objs
    }


def render_review_views(objs, out_dir, prefix):
    """Render 4 close-up inspection views (front, side, q1, q3) with a clean studio light rig."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH') if e in engines)
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'
    world = sc.world or bpy.data.worlds.new('review_world')
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.28, 0.26, 0.24, 1.0)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8

    # Compute combined bounding box
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    centre = (lo + hi) * 0.5
    span = max((hi - lo).length, 0.2)

    key = bpy.data.objects.new('rev_key', bpy.data.lights.new('rev_key', 'SUN'))
    key.data.energy = 3.2
    key.rotation_euler = tuple(math.radians(a) for a in (45, -20, -35))
    sc.collection.objects.link(key)
    rim = bpy.data.objects.new('rev_rim', bpy.data.lights.new('rev_rim', 'SUN'))
    rim.data.energy = 1.4
    rim.rotation_euler = tuple(math.radians(a) for a in (30, 15, 145))
    sc.collection.objects.link(rim)

    cam = bpy.data.objects.new('rev_cam', bpy.data.cameras.new('rev_cam'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = span * 1.15
    sc.collection.objects.link(cam)
    sc.camera = cam

    views = [
        ('front', Vector((0, 0, 1)) if (hi.z - lo.z) < 0.2 * span else Vector((0, -1, 0.2))),
        ('side', Vector((1, 0, 0.15))),
        ('q1', Vector((0.8, -0.7, 0.7))),
        ('q3', Vector((-0.8, 0.7, 0.5))),
    ]
    for vname, vdir in views:
        d = vdir.normalized()
        cam.location = centre + d * (span * 3.0)
        cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out_dir, f'{prefix}_{vname}.png')
        bpy.ops.render.render(write_still=True)

    for o in (key, rim, cam):
        bpy.data.objects.remove(o, do_unlink=True)


def build_item(name, out_dir, review_dir=None):
    os.makedirs(out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    objs = BUILDERS[name]()
    glb_path = os.path.join(out_dir, f'kiln_{name}.glb')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB', export_apply=False)
    build_s = round(time.time() - t0, 2)
    info = {
        'item': name,
        'glb': os.path.basename(glb_path),
        'parts': mesh_stats(objs),
        'total_verts': sum(len(o.data.vertices) for o in objs),
        'total_tris': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs),
        'build_s': build_s,
        'blender': bpy.app.version_string,
    }
    if review_dir:
        item_rev = os.path.join(review_dir, name)
        os.makedirs(item_rev, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(item_rev, f'SM_{name.capitalize()}.blend'))
        with open(os.path.join(item_rev, f'SM_{name.capitalize()}_stats.json'), 'w', encoding='utf-8') as f:
            json.dump(info, f, indent=1)
        render_review_views(objs, os.path.join(item_rev, 'review'), name)
    print('BUILT', name, json.dumps({'tris': info['total_tris'], 'build_s': build_s, 'glb': glb_path}))
    return info


def main():
    dd = sys.argv.index('--') if '--' in sys.argv else len(sys.argv)
    argv = sys.argv[dd + 1:]
    if len(argv) < 3 or argv[0] not in ('build', 'render'):
        sys.exit(__doc__)
    mode = argv[0]
    if mode == 'build':
        target, out_dir = argv[1], os.path.abspath(argv[2])
        review_dir = os.path.abspath(argv[argv.index('--review') + 1]) if '--review' in argv else None
        items = list(BUILDERS) if target == 'all' else [target]
        for it in items:
            if it not in BUILDERS:
                sys.exit(f'unknown item {it}; expected one of {list(BUILDERS)} or all')
            build_item(it, out_dir, review_dir)
    else:
        item, frames_dir = argv[1], os.path.abspath(argv[2])
        glb = os.path.abspath(argv[argv.index('--glb') + 1]) if '--glb' in argv else None
        matmap = json.loads(argv[argv.index('--matmap') + 1]) if '--matmap' in argv else None
        skip = set()
        for flag in ('--glb', '--matmap'):
            if flag in argv:
                idx = argv.index(flag)
                skip.update((idx, idx + 1))
        rest = [a for i, a in enumerate(argv[3:], start=3) if i not in skip]
        sys.argv = sys.argv[:dd + 1] + [frames_dir] + rest
        import render_sprites as rs  # noqa: E402
        if glb:
            _, fit_mode, default_map = KILN_FREE_GEAR[item]
            rs.FREE_GEAR[item] = (glb, fit_mode, matmap or default_map)
        rs.main()


if __name__ == '__main__':
    main()
