"""Run GemRB's demo with NextTriggerObject test blocks in ar0100.bcs; print the trigger/action debug lines.

usage: gemrb_next_trigger_object_test.py <install dir> <out name> [NextTriggerObject trigger id, default 16608 = 0x40e0;
       16640 = 0x4100 tests the second gemtrig.ids entry]
Block 1: NextTriggerObject(Player1) Range(Player1,1,LESS_OR_EQUALS) -> DayNight   (fires only if Range is measured from Player1)
Block 2: Range(Player1,1,LESS_OR_EQUALS) (control, from the area)  -> Wait        (should never fire)
Block 3: NextTriggerObject("NoSuchObj") True()                 -> SmallWait   (fires only if a missing object is ignored)
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

OBJ0 = '0 0 0 0 0 0 0 0 0 0 0 0 ""'
P1 = '0 0 0 0 0 0 0 21 0 0 0 0 ""'
NOSUCH = '0 0 0 0 0 0 0 0 0 0 0 0 "NoSuchObj"'


def tr(line, obj=OBJ0):
    return f'TR\n{line} OB\n{obj}OB\nTR\n'


def ac(aid, ints, s0=''):
    return f'AC\n{aid}OB\n{OBJ0}OB\nOB\n{OBJ0}OB\nOB\n{OBJ0}OB\n{ints}"{s0}" "" AC\n'


def block(n, triggers, marker):
    guard = tr(f'16399 0 0 0 0 "GLOBALNTO{n}" ""')
    acts = ac(30, '1 0 0 0 0', f'GLOBALNTO{n}') + marker
    return f'CR\nCO\n{guard}{triggers}CO\nRS\nRE\n100{acts}RE\nRS\nCR\n'


def main(install, name, nto=16608):
    d = os.path.join(CHECKOUT, 'build', 'ntotest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    with open(os.path.join(ov, 'trigger.ids'), 'a', newline='\n') as f:
        f.write('0x4024 Range(O:Object*,I:Range*)\n')
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    blocks = (block(1, tr(f'{nto} 0 0 0 0 "" ""', P1) + tr('16420 1 0 0 0 "" ""', P1), ac(66, '0 0 0 0 0'))
              + block(2, tr('16420 1 0 0 0 "" ""', P1), ac(63, '1 0 0 0 0'))
              + block(3, tr(f'{nto} 0 0 0 0 "" ""', NOSUCH) + tr('16419 0 0 0 0 "" ""'), ac(83, '1 0 0 0 0')))
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + blocks + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsntotest')
        time.sleep(15)
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    keys = ('range(', 'true(', 'daynight', 'wait(', 'unhandled')
    seen = {}
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in keys):
            seen[line.rstrip()] = seen.get(line.rstrip(), 0) + 1
    print('\n'.join(f'{n}x {line}' for line, n in seen.items()))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:4]))
