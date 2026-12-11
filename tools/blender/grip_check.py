"""Two-handed grip of the rendered attacks, measured on the posed rig (sprite3d-two-handed-hold).

usage: blender.exe --background --factory-startup --python tools/blender/grip_check.py -- [--body mannequin|thrikreen|mpfb]

Builds the figure of tools/blender/render_sprites.py with a halberd, without rendering, keys its sequences and
prints, per frame of each two-handed sequence (TWO_HANDED), how far the left hand point (the mannequin's forearm.L
tail; MPFB's metacarpal2.L tail, where its right fist holds the gear) is from the haft point GRIP2 behind the
right fist, in mm, after Blender's own pose evaluation (so it also checks the retarget onto MPFB).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'render_sprites.py')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
body = argv[argv.index('--body') + 1] if '--body' in argv else 'mannequin'
src = open(SRC, encoding='utf-8').read()
src = src[:src.rstrip().rfind('main()')]                 # everything but the render
sys.argv = [sys.argv[0], '--', 'unused', '--gear', 'halberd', '--body', body]
g = {'__name__': 'render_sprites', '__file__': SRC}
exec(compile(src, SRC, 'exec'), g)

import bpy
from mathutils import Vector
g['setup_scene']()
if body == 'mpfb':                                       # as render_sprites.main
    facing, arm = g['build_figure'](parts_too=False)
    rig = g['build_mpfb'](facing)
    g['TARGET'] = g['Retarget'](arm, rig, g['MPFB_BONES'], g['MPFB_ARM_DOWN'])
    g['GRIP'] = g['grip_points'](arm, rig)
    gear = g['build_gear'](arm, rig, g['MPFB_GEAR_BONES'], ['halberd'])
    hand_rig, hand_bone = rig, 'metacarpal2.L'
else:
    facing, arm = g['build_figure'](figure=body)
    g['DERIVE'] = g['FIGURES'][body][2]
    gear = g['build_gear'](arm, arm, {}, ['halberd'])
    g['GRIP'] = g['grip_points'](arm)
    hand_rig, hand_bone = arm, 'forearm.L'
start = g['animate'](arm)
sc = bpy.context.scene
for seq in g['TWO_HANDED']:
    off = []
    for k in range(g['SEQS'][seq]):
        sc.frame_set(start[seq] + k)
        grip = gear['halberd'].matrix_world @ Vector(g['GRIP2'])
        hand = hand_rig.matrix_world @ hand_rig.pose.bones[hand_bone].tail
        off.append(round((grip - hand).length * 1000))
    print(f'HAND {body} {seq}: left hand to haft, mm per frame:', ' '.join(map(str, off)), '| max', max(off))
