"""Run a GemRB build on the stock BG2:EE install and walk a real dialog loop (upstream-dim-spoken-dialog-choices,
gemrb/gemrb#1245: dim the dialog replies already picked, behind GUIEnhancements bit 128).

usage: gemrb_dim_choices_bg2ee_test.py <gemrb install dir> <out name> <on|off|opts> [<hover x> <hover y>] [<BG2:EE dir>]
The game folder is only read. A GUIScripts copy with its own bg2/Start.py skips the menus: a new game with
IMOEN as Player1, the GUIEnhancements variable with bit 128 set (on) or cleared (off), the shipped
creature GORAPR next to him, and it starts its dialog with Player1 (GORAPR.DLG: state 0 offers three replies, reply 1
leads to state 1, whose reply 2 leads back to state 0). Keys 1 then 2 walk that loop through the real option
TextArea. Shots: shot0 (state 0, first visit), shot1 (state 0 again: reply 1 picked before), with hover
coordinates also shot2 (mouse over that reply) and shot3 (mouse moved away again), then shot4 (the Python
console with two commands in its history, which uses the same option list).
With opts, Step1 opens the GemRB GUI enhancements window (bit 128 set) and shot0 shows it.
Output: build/dimbg2ee/<name>/run.log and the shots.
"""
import os
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT

BG2EE = r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition"

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("DimSetup")
'''

SETUP = '''import GemRB
def Log(msg):
    print("DIMTEST " + msg)
def Talk():
    GemRB.ExecuteString('ActionOverride("GorApr",StartDialogNoSet(Player1))')
    Log("talk")
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    ge = GemRB.GetVar("GUIEnhancements")
    GemRB.SetVar("GUIEnhancements", (ge | 128) if %%ON%% else (ge & ~128))
    Log("GUIEnhancements %d" % GemRB.GetVar("GUIEnhancements"))
    GemRB.ExecuteString('CreateCreatureObjectOffset("GORAPR",Player1,[40.0])')
    if %%OPTS%%:  # the options window with the new checkbox, instead of the dialog
        import GUIOPTExtra
        GUIOPTExtra.OpenGUIEnhancementsWindow()
        Log("talk")
        return
    GemRB.SetTimer(Talk, 2000, 0)
def OnLoad():
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('DIMTEST', 'DialogHandler', 'Traceback', 'Error', 'rror:')
H.KEYS.update({'1': (0x31, 0x02), '2': (0x32, 0x03)})


def wait_for(logp, key, p, limit=90):
    end = time.time() + limit
    while time.time() < end and p.poll() is None:
        if key in open(logp, errors='replace').read():
            return True
        time.sleep(0.5)
    return False


def main(install, name, mode, hx=None, hy=None, game=BG2EE):
    d = os.path.join(CHECKOUT, 'build', 'dimbg2ee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('DimSetup.py', SETUP.replace('%%ON%%', str(mode in ('on', 'opts'))).replace('%%OPTS%%', str(mode == 'opts')))):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'bg2ee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=bg2ee\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsdimbg2ee')
        try:
            if not wait_for(logp, 'DIMTEST talk', p):
                print('timed out waiting for the dialog')
                return
            time.sleep(4)
            hwnd = H.find_window(p.pid, p.desktop)

            def move(x, y):  # as harness.py's hover step: place the window under the cursor, then post the move
                H.center_on_cursor(hwnd, x, y)
                time.sleep(0.3)
                H.post_move(hwnd, x, y)

            def shot(png):
                time.sleep(1.5)
                print(png, H.screenshot(hwnd, os.path.join(d, png))[:2])
            move(5, 5)
            shot('shot0.png')
            H.post_key(hwnd, '1')
            time.sleep(2)
            H.post_key(hwnd, '2')
            shot('shot1.png')
            if hx is not None:
                move(int(hx), int(hy))
                shot('shot2.png')
                move(5, 5)
                shot('shot3.png')
            H.post_key(hwnd, 'esc')
            time.sleep(1)
            H.post_key(hwnd, 'ctrl+space')
            time.sleep(1)
            for cmd in ('print(1)', 'print(2)'):
                H.post_text(hwnd, cmd)
                H.post_key(hwnd, 'enter')
                time.sleep(1)
            shot('shot4.png')
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS):
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
