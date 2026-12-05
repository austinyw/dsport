"""Type action strings into GemRB's console on the stock BG:EE install; report how each compiled.

usage: gemrb_console_action_bgee_test.py <gemrb install dir> <out name> <action string>... [--game <dir>]
The game folder is only read. A GUIScripts copy with its own bg2/Start.py (bgee uses the bg2 scripts)
starts a new game with IMOEN as Player1, closes the chapter screen, then hands each string to
Console.Exec as `ex("<string>", 1)`: the function GemRB's in-game console (Ctrl+Space) calls with the
typed line, and `ex` is the console's shorthand for GemRB.ExecuteString, so the text goes through the
shipped GenerateAction with BG:EE's own action.ids. A valid control action runs first.
DebugMode=24 logs "Compiling: ..." for each string. Prints those lines, then whether gemrb.exe was still
alive after the wait (CON_WAIT seconds, default 20) or its exit code.
Output: build/conbgee/<name>/run.log
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

BGEE = r"C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition"

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("ConSetup")
'''

SETUP = '''import GemRB
STRINGS = %r
def Log(msg):
    print("CONTEST " + msg)
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    import Console
    for s in ['SetGlobal("CONTEST","GLOBAL",1)'] + STRINGS:
        Log("typed: ex(%%r, 1)" %% s)
        Console.Exec("ex(%%r, 1)" %% s)
    Log("all typed")
def OnLoad():
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('CONTEST', 'Compiling: ', 'Malformed', 'Invalid scripting', 'Assertion', 'abort', 'Fatal')


def main(install, name, *strings, game=BGEE):
    d = os.path.join(CHECKOUT, 'build', 'conbgee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('ConSetup.py', SETUP % list(strings))):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'bgee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=bgee\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n'
                f'DebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsconbgee')
        time.sleep(int(os.environ.get('CON_WAIT', '20')))
        code = p.poll() if hasattr(p, 'poll') else None
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS) and 'synonym' not in line:
            print(line.rstrip()[:300])
    print('RESULT', 'alive after wait' if code is None else f'exited 0x{code & 0xffffffff:08x}')


if __name__ == '__main__':
    args = sys.argv[1:]
    game = BGEE
    if '--game' in args:
        i = args.index('--game')
        game = args[i + 1]
        del args[i:i + 2]
    main(os.path.abspath(args[0]), args[1], *args[2:], game=game)
