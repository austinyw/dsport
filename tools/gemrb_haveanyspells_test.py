"""Run GemRB's demo with a HaveAnySpells() check on Player1; print the trigger/action debug lines.

usage: gemrb_haveanyspells_test.py <install dir> <out name> [--nospell]
Player1 is the demo's protagon.cre with one memorised level 1 wizard spell added to its spell tables
(an override copy; the SPL is the port's DSSP019, a plain wizard spell, unchanged); --nospell keeps the stock CRE.
The area script (ar0100.bcs, once) sets the override script HAS (ChangeAIScript, slot 0: runs with party AI off).
HAS block 1: HaveAnySpells()  -> DayNight
HAS block 2: !HaveAnySpells() -> Wait
"""
import os
import shutil
import struct
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT, MAIN

OBJ0 = '0 0 0 0 0 0 0 0 0 0 0 0 ""'
P1 = '0 0 0 0 0 0 0 21 0 0 0 0 ""'
SPELL = 'DSSP019'


def tr(line, obj=OBJ0):
    return f'TR\n{line} OB\n{obj}OB\nTR\n'


def ac(aid, ints, s0='', over=OBJ0):
    return f'AC\n{aid}OB\n{over}OB\nOB\n{OBJ0}OB\nOB\n{OBJ0}OB\n{ints}"{s0}" "" AC\n'


def block(triggers, acts):
    return f'CR\nCO\n{triggers}CO\nRS\nRE\n100{acts}RE\nRS\nCR\n'


def once(name, acts):
    return block(tr(f'16399 0 0 0 0 "{name}" ""'), ac(30, '1 0 0 0 0', name) + acts)


def memorise(cre):
    """Add SPELL as a memorised level 1 wizard spell (one slot) to a CRE V1.0."""
    d = bytearray(cre)
    info, ninfo = struct.unpack_from('<2I', d, 0x2a8)
    for i in range(ninfo):
        o = info + 16 * i
        level, _, _, kind = struct.unpack_from('<4H', d, o)
        if (level, kind) == (0, 1):
            struct.pack_into('<2H', d, o + 2, 1, 1)
            struct.pack_into('<2I', d, o + 8, 0, 1)
            break
    else:
        raise SystemExit('no wizard level 1 entry')
    struct.pack_into('<2I', d, 0x2b0, len(d), 1)
    return bytes(d + SPELL.encode().ljust(8, b'\0') + struct.pack('<I', 1))


def main(install, name, nospell):
    d = os.path.join(CHECKOUT, 'build', 'hastest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    if not nospell:
        shutil.copy(os.path.join(MAIN, 'build', 'ds1', 'override', SPELL + '.SPL'), ov)
        cre = os.path.join(ov, 'protagon.cre')
        data = memorise(open(cre, 'rb').read())
        open(cre, 'wb').write(data)
    with open(os.path.join(ov, 'trigger.ids'), 'a', newline='\n') as f:
        f.write('0x4032 HaveAnySpells()\n')
    with open(os.path.join(ov, 'action.ids'), 'a', newline='\n') as f:
        f.write('82 ChangeAIScript(S:ScriptFile*,I:Level*)\n')
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    setup = once('GLOBALHAS0', ac(82, '0 0 0 0 0', 'HAS', P1))
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + setup + 'SC\n')
    pc = (block(tr('16434 0 0 0 0 "" ""'), ac(66, '0 0 0 0 0'))
          + block(tr('16434 0 1 0 0 "" ""'), ac(63, '1 0 0 0 0')))
    with open(os.path.join(ov, 'has.bcs'), 'w', newline='\n') as f:
        f.write('SC\n' + pc + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dshastest')
        time.sleep(15)
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    keys = ('trigger code', 'changeaiscript', 'daynight', 'wait(', 'unhandled', 'error')
    seen = {}
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in keys):
            seen[line.rstrip()] = seen.get(line.rstrip(), 0) + 1
    print('\n'.join(f'{n}x {line}' for line, n in seen.items()))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], '--nospell' in sys.argv[3:])
