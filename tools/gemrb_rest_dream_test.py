"""Rest once in GemRB's demo (which has no drmtxt2.2da) and show whether the engine survives it.

usage: gemrb_rest_dream_test.py <install dir> <out name>
Block 1: Global("GLOBALREST",0) -> SetGlobal("GLOBALREST",1) RestParty()   (Game::RestParty with dream 0)
Block 2: Global("GLOBALREST",1) -> SetGlobal("GLOBALREST",2) DayNight(0)   (runs only if the rest returned)
Output in build/resttest/<name>/run.log; prints the matching log lines and whether gemrb.exe was still running.
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

OBJ0 = '0 0 0 0 0 0 0 0 0 0 0 0 ""'


def tr(line):
    return f'TR\n{line} OB\n{OBJ0}OB\nTR\n'


def ac(aid, ints, s0=''):
    return f'AC\n{aid}OB\n{OBJ0}OB\nOB\n{OBJ0}OB\nOB\n{OBJ0}OB\n{ints}"{s0}" "" AC\n'


def block(value, acts):
    guard = tr(f'16399 {value} 0 0 0 "GLOBALREST" ""')
    return f'CR\nCO\n{guard}CO\nRS\nRE\n100{ac(30, f"{value + 1} 0 0 0 0", "GLOBALREST")}{acts}RE\nRS\nCR\n'


def main(install, name):
    d = os.path.join(CHECKOUT, 'build', 'resttest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    assert not any(f.lower().startswith('drmtxt2') for f in os.listdir(ov))
    with open(os.path.join(ov, 'action.ids'), 'a', newline='\n') as f:
        f.write('106 RestParty()\n')
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    blocks = block(0, ac(106, '0 0 0 0 0')) + block(1, ac(66, '0 0 0 0 0'))
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + blocks + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsresttest')
        time.sleep(15)
        alive = p.poll() is None if hasattr(p, 'poll') else None
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    keys = ('restparty', 'daynight', 'restmov', 'drmtxt', 'crash', 'exception', 'fatal')
    seen = {}
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in keys):
            seen[line.rstrip()] = seen.get(line.rstrip(), 0) + 1
    print('\n'.join(f'{n}x {line}' for line, n in seen.items()))
    print(f'alive after 15 s: {alive}')


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2])
