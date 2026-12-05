"""Run GemRB's demo and compile action strings from text with GemRB.ExecuteString; report what each became.

usage: gemrb_text_action_test.py <install dir> <out name> [action string | ids:<action.ids line> ...]
Default strings: `smallwait` and `daynight` (no "(": GenerateAction looks them up with a 0-length key).
`ids:` arguments are appended to the demo's override/action.ids (e.g. `ids:7 PlayDead(I:Time*)`), so they
become the last entry. `gemact:<game>` copies the install's unhardcoded/<game>/gemact.ids into the demo's
override (GemRB's own action table, searched first: `gemact:bg2ee` makes AdvanceTime(I:Seconds*) its last entry).
`py:<statement>` runs a Python line after the strings (e.g. `py:GemRB.SetGlobal("TTA","GLOBAL",7)`);
`eval:<trigger>` then prints GemRB.EvaluateString(trigger, True), the text trigger's result in the area context.
The demo's Game.py EnterGame runs, one round later, on Player1:
  GemRB.ExecuteString('SetGlobal("BTA","GLOBAL",1)', 1)   (control: a valid text action)
  GemRB.ExecuteString('<string>', 1)                       for each string
DebugMode=24 logs "Compiling: ..." and every action that runs. Use an install built with STL bounds checks
(env CL=/D_MSVC_STL_HARDENING=1 for gemrb_build.py) so a bad index aborts instead of reading junk.
Output: build/textacttest/<name>/run.log, plus a summary line (alive after 15s or exit code).
"""
import os
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT


def main(install, name, *args):
    extra = [a[4:] for a in args if a.startswith('ids:')]
    gemact = [a[7:] for a in args if a.startswith('gemact:')]
    pys = [a[3:] for a in args if a.startswith('py:')]
    evals = [a[5:] for a in args if a.startswith('eval:')]
    strings = [a for a in args if not a.startswith(('ids:', 'gemact:', 'py:', 'eval:'))] or ['smallwait', 'daynight']
    d = os.path.join(CHECKOUT, 'build', 'textacttest', name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(install, 'demo'), os.path.join(d, 'demo'))
    shutil.copytree(os.path.join(install, 'GUIScripts'), os.path.join(d, 'GUIScripts'))
    os.makedirs(os.path.join(d, 'cache'))
    for game in gemact:
        shutil.copy(os.path.join(install, 'unhardcoded', game, 'gemact.ids'), os.path.join(d, 'demo', 'override'))
    if extra:
        ids = os.path.join(d, 'demo', 'override', 'action.ids')
        text = open(ids, newline='').read().rstrip('\r\n').replace('\r\n', '\n')
        with open(ids, 'w', newline='\n') as f:
            f.write(text + '\n' + '\n'.join(extra) + '\n')
    game = os.path.join(d, 'GUIScripts', 'demo', 'Game.py')
    src = open(game).read()
    marker = '\tGemRB.GamePause (0, 0)\n'
    assert marker in src
    # the area is not loaded yet in EnterGame, so run the probe a round later
    probe = (marker + '\tGemRB.SetTimedEvent(TTAProbe, 1)\n\n'
             'def TTAProbe():\n'
             '\tprint("TTA control")\n'
             '\tGemRB.ExecuteString(\'SetGlobal("BTA","GLOBAL",1)\', 1)\n'
             + ''.join(f'\tprint({"TTA bad " + s!r})\n\tGemRB.ExecuteString({s!r}, 1)\n' for s in strings)
             + ''.join(f'\t{s}\n' for s in pys)
             + ''.join(f'\tprint({"TTA eval " + s + " ="!r}, GemRB.EvaluateString({s!r}, True))\n' for s in evals))
    with open(game, 'w', newline='\n') as f:
        f.write(src.replace(marker, probe, 1))
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={d}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'GUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\nWidth=800\nHeight=600\nBpp=32\n'
                f'Fullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsttatest')
        time.sleep(15)
        code = p.poll()
        p.kill()
    keys = ('tta ', 'compiling', 'scripting action', 'sender: protagon', 'traceback', 'assert')
    seen = {}
    for line in open(logp, errors='replace'):
        if any(k in line.lower() for k in keys):
            seen[line.rstrip()] = seen.get(line.rstrip(), 0) + 1
    print('\n'.join(f'{n}x {line}' for line, n in seen.items()))
    print('SUMMARY: alive after 15s' if code is None else f'SUMMARY: exited with code 0x{code:08x}')


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
