"""Run GemRB's demo with a BCS trigger ID past MAX_TRIGGERS (300) in ar0100.bcs; report whether GemRB survives.

usage: gemrb_bcs_trigger_id_test.py <install dir> <out name> [bad trigger id, default 16000]
Block 1: Global guard -> DayNight            (control: shows the script ran)
Block 2: trigger <bad id> with an object      (ReadTrigger must drop it without indexing triggerflags)
Build the install with STL bounds checks (env CL=/D_MSVC_STL_HARDENING=1 for gemrb_build.py; MSVC 14.44
rejects the older _CONTAINER_DEBUG_LEVEL) so an
out-of-range triggerflags[] read aborts the process instead of reading junk.
Output: build/bcstrigtest/<name>/run.log, plus a summary line (alive after 15s or exit code).
"""
import os
import shutil
import sys
import time

import harness as H
from gemrb_next_trigger_object_test import P1, ac, tr
from paths import CHECKOUT


def main(install, name, bad=16000):
    d = os.path.join(CHECKOUT, 'build', 'bcstrigtest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    guard = tr('16399 0 0 0 0 "GLOBALBTI1" ""')
    control = f'CR\nCO\n{guard}CO\nRS\nRE\n100{ac(30, "1 0 0 0 0", "GLOBALBTI1")}{ac(66, "0 0 0 0 0")}RE\nRS\nCR\n'
    badtr = tr(f'{bad} 0 0 0 0 "" ""', P1)
    badblock = f'CR\nCO\n{badtr}CO\nRS\nRE\n100{ac(63, "1 0 0 0 0")}RE\nRS\nCR\n'
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + control + badblock + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsbtitest')
        time.sleep(15)
        code = p.poll()
        p.kill()
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in ('daynight', 'wait(', 'unhandled', 'trigger', 'ar0100')):
            print(line.rstrip())
    print('SUMMARY: alive after 15s' if code is None else f'SUMMARY: exited with code 0x{code:08x}')


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:4]))
