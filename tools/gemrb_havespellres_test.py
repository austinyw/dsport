"""Run GemRB's demo with a HaveSpellRES check on Player1; print the trigger/action debug lines.

usage: gemrb_havespellres_test.py <install dir> <out name> [SPL file to give Player1]
The area script (ar0100.bcs, once) gives Player1 the spell as a special ability (AddSpecialAbility, memorised)
(the copy is made innate, so no class slots are needed) and the override script HSRPC (ChangeAIScript, slot 0: runs with party AI off). Player1 never marks a spell.
HSRPC block 1: HaveSpellRES("HSRNONE") -> Wait      (control: a spell Player1 lacks, should never fire)
HSRPC block 2: HaveSpellRES("<spell>") -> DayNight   (fires only if HaveSpellRES works without a marked spell)
Default spell: the port's DSSP019.SPL from the main checkout's build.
"""
import os
import shutil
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


def main(install, name, spl):
    d = os.path.join(CHECKOUT, 'build', 'hsrtest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    os.makedirs(os.path.join(d, 'cache'))
    ov = os.path.join(d, 'demo', 'override')
    data = bytearray(open(spl, 'rb').read())
    data[0x1c:0x1e] = (4).to_bytes(2, 'little')     # innate: memorised without class slots
    open(os.path.join(ov, SPELL + '.SPL'), 'wb').write(data)
    with open(os.path.join(ov, 'trigger.ids'), 'a', newline='\n') as f:
        f.write('0x40A5 HaveSpellRES(S:Spell*)\n')
    with open(os.path.join(ov, 'action.ids'), 'a', newline='\n') as f:
        f.write('82 ChangeAIScript(S:ScriptFile*,I:Level*)\n172 AddSpecialAbility(S:ResRef*)\n')
    bcs = open(os.path.join(ov, 'ar0100.bcs'), newline='').read().rstrip()
    assert bcs.endswith('SC')
    setup = once('GLOBALHSR0', ac(172, '0 0 0 0 0', SPELL, P1) + ac(82, '0 0 0 0 0', 'HSRPC', P1))
    with open(os.path.join(ov, 'ar0100.bcs'), 'w', newline='\n') as f:
        f.write(bcs[:-2] + setup + 'SC\n')
    pc = (block(tr('16549 0 0 0 0 "HSRNONE" ""'), ac(63, '1 0 0 0 0'))
          + block(tr(f'16549 0 0 0 0 "{SPELL}" ""'), ac(66, '0 0 0 0 0')))
    with open(os.path.join(ov, 'hsrpc.bcs'), 'w', newline='\n') as f:
        f.write('SC\n' + pc + 'SC\n')
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\n'
                f'SkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dshsrtest')
        time.sleep(15)
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    keys = ('trigger code', 'addspecial', 'changeaiscript', 'daynight', 'wait(', 'unhandled', 'error')
    seen = {}
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in keys):
            seen[line.rstrip()] = seen.get(line.rstrip(), 0) + 1
    print('\n'.join(f'{n}x {line}' for line, n in seen.items()))


if __name__ == '__main__':
    spl = sys.argv[3] if len(sys.argv) > 3 else os.path.join(MAIN, 'build', 'ds1', 'override', SPELL + '.SPL')
    main(os.path.abspath(sys.argv[1]), sys.argv[2], spl)
