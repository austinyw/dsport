"""Run GemRB's demo with a BCS block that has no response set (RS) in ar0100.bcs; report whether GemRB survives.

usage: gemrb_bcs_null_rs_test.py <install dir> <out name> [missing: rs (default) | co]
Block 1: Global guard -> DayNight            (control: shows the script ran)
Block 2: True() with its RS (or CO) section left out: CacheScript used to keep it with a null
         response set (or condition), and GameScript::Update dereferenced it on the next round.
Output: build/bcsnullrs/<name>/run.log, plus a summary line (alive after 15s or exit code).
"""
import os
import shutil
import sys
import time

import harness as H
from gemrb_next_trigger_object_test import ac, tr
from paths import CHECKOUT


def main(install, name, missing='rs'):
    d = os.path.join(CHECKOUT, 'build', 'bcsnullrs', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    guard = tr('16399 0 0 0 0 "GLOBALBNR1" ""')
    control = f'CR\nCO\n{guard}CO\nRS\nRE\n100{ac(30, "1 0 0 0 0", "GLOBALBNR1")}{ac(66, "0 0 0 0 0")}RE\nRS\nCR\n'
    true = tr('16419 0 0 0 0 "" ""')
    rs = f'RS\nRE\n100{ac(63, "1 0 0 0 0")}RE\nRS\n'
    badblock = f'CR\nCO\n{true}CO\nCR\n' if missing == 'rs' else f'CR\n{rs}CR\n'
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + control + badblock + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsbnrtest')
        time.sleep(15)
        code = p.poll()
        p.kill()
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in ('daynight', 'wait(', 'response set', 'ar0100')):
            print(line.rstrip())
    print('SUMMARY: alive after 15s' if code is None else f'SUMMARY: exited with code 0x{code:08x}')


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:4])
