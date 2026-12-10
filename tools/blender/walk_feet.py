"""Foot slide of the rendered walk, measured on the rig (sprite3d-walk-speed-ingame).

usage: blender.exe --background --factory-startup --python tools/blender/walk_feet.py -- [--body mannequin|thrikreen|mpfb]

Builds the figure of tools/blender/render_sprites.py without rendering, keys its sequences and prints, per walk
frame, each foot's sole corners (heel and toe) in world metres (the figure faces -Y; +y is backward). While a foot
is planted (corner z ~0) its heel, then its toe, should move back the game's walk speed per frame (printed as v,
WALK_PX_PER_TICK on the render camera); anything else is foot slide in game.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'render_sprites.py')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
body = argv[argv.index('--body') + 1] if '--body' in argv else 'mannequin'
src = open(SRC, encoding='utf-8').read()
src = src[:src.rstrip().rfind('main()')]                 # everything but the render
sys.argv = [sys.argv[0], '--', 'unused', '--gear', 'none', '--body', body]
g = {'__name__': 'render_sprites', '__file__': SRC}
exec(compile(src, SRC, 'exec'), g)

import bpy
g['setup_scene']()
if body == 'mpfb':                                       # as render_sprites.main
    facing, arm = g['build_figure'](parts_too=False)
    rig = g['build_mpfb'](facing)
    g['TARGET'] = g['Retarget'](arm, rig, g['MPFB_BONES'], g['MPFB_ARM_DOWN'])
    mesh = next(o for o in bpy.context.scene.objects if o.type == 'MESH' and o.parent == rig)
    print('LEG', g['LEG'])
else:
    facing, arm = g['build_figure'](figure=body)
    g['DERIVE'] = g['FIGURES'][body][2]
start = g['animate'](arm)
sc = bpy.context.scene
n = g['SEQS']['walk']
print(f"WALK {body}: {n} frames, v = {g['WALK_PX_PER_TICK'] * g['STRETCH'] / g['PPM']:.4f} m per frame")
feet = {s: [o for o in sc.objects if o.type == 'MESH' and o.parent_bone == f'foot.{s}'] for s in 'LR'}
for k in range(n + 1):
    sc.frame_set(start['walk'] + k)
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for s in 'LR':
        vs = []
        if body == 'mpfb':
            vs = g['mpfb_foot_verts'](mesh, s)
        for o in feet[s]:
            ev = o.evaluated_get(dg)
            vs += [ev.matrix_world @ v.co for v in ev.data.vertices]
        heel = max(vs, key=lambda p: p.y - p.z)          # the sole's back corner
        toe = min(vs, key=lambda p: p.y + p.z)           # the sole's front corner
        out.append(f'{s} heel y{heel.y:+.3f} z{heel.z:+.3f}  toe y{toe.y:+.3f} z{toe.z:+.3f}')
    print(f'WALK f{k:02d}  ' + '   '.join(out))
