"""Run GemRB's demo with a trigger.ids entry past MAX_TRIGGERS (300) and compile it from text; report survival.

usage: gemrb_text_trigger_id_test.py <install dir> <out name> [trigger name, default Foo] [expression ...]
Extra expressions are evaluated instead of `<name>()` (e.g. `foo` `!foo`: GenerateTrigger with no "(").
Adds `0x0200 Foo()` to the demo's override/trigger.ids (InitializeIEScript logs it "too high, ignoring",
but it stays in the table) and makes the demo's Game.py EnterGame run, one round later:
  GemRB.EvaluateString('Global("BTI","GLOBAL",0)')   (control: a valid text trigger)
  GemRB.EvaluateString('<name>()')                     (GenerateTrigger must not index triggerflags[512])
Build the install with STL bounds checks (env CL=/D_MSVC_STL_HARDENING=1 for gemrb_build.py) so an
out-of-range triggerflags[] read aborts the process instead of reading junk.
Output: build/texttrigtest/<name>/run.log, plus a summary line (alive after 15s or exit code).
"""
import os
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT


def main(install, name, trig='Foo', *exprs):
    d = os.path.join(CHECKOUT, 'build', 'texttrigtest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    shutil.copytree(os.path.join(install, 'GUIScripts'), os.path.join(d, 'GUIScripts'))
    os.makedirs(os.path.join(d, 'cache'))
    ids = os.path.join(d, 'demo', 'override', 'trigger.ids')
    text = open(ids, newline='').read().rstrip('\r\n')
    with open(ids, 'w', newline='\n') as f:
        f.write(text.replace('\r\n', '\n') + f'\n0x0200 {trig}()\n')
    game = os.path.join(d, 'GUIScripts', 'demo', 'Game.py')
    src = open(game).read()
    marker = '\tGemRB.GamePause (0, 0)\n'
    assert marker in src
    # the area is not loaded yet in EnterGame, so run the probe a round later
    probe = (marker + '\tGemRB.SetTimedEvent(TTIProbe, 1)\n\n'
             'def TTIProbe():\n'
             '\tprint("TTI control", GemRB.EvaluateString(\'Global("BTI","GLOBAL",0)\'))\n'
             + ''.join(f'\tprint("TTI bad {e}", GemRB.EvaluateString({e!r}))\n' for e in exprs or [f'{trig}()']))
    with open(game, 'w', newline='\n') as f:
        f.write(src.replace(marker, probe, 1))
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'GUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\n'
                f'Fullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsttitest')
        time.sleep(15)
        code = p.poll()
        p.kill()
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in ('tti ', 'too high', 'scripting trigger', 'compiling', trig.lower(), 'traceback')):
            print(line.rstrip())
    print('SUMMARY: alive after 15s' if code is None else f'SUMMARY: exited with code 0x{code:08x}')


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
