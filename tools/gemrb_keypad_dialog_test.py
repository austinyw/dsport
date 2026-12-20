"""Press keypad digits in a real dialog of a stock BG2 / BG2:EE install (upstream-keypad-dialog-digits).

usage: gemrb_keypad_dialog_test.py <gemrb install dir> <out name> <bg2ee|bg2> [dialog|kp5|manual] [<game dir>]
The game folder is only read. As gemrb_dim_choices_bg2ee_test.py: a GUIScripts copy whose bg2/Start.py starts a new
game with IMOEN as Player1 and the shipped creature GORAPR next to her, which starts its dialog (GORAPR.DLG state 0
offers three replies, reply 1 leads to state 1). Then it posts key presses to the game window (WM_KEYDOWN/WM_KEYUP
with the scan code SDL reads, as a keyboard sends them) and takes a shot after each:
dialog: shot0 dialog open; shot1 after keypad 1; shot2 after NumLock, then keypad 1; shot3 after top-row 1 (the control).
manual: the dialog setup in a visible window, for a check with a real keypad (run by the user, never an agent).
kp5: the shipped GUARD3 instead (GUARD3.DLG state 0 offers five replies): shot0; shot1 after keypad 5; shot2 after top-row 5.
A shot whose dialog text differs from the one before means the key chose a reply.
Output: build/keypaddlg/<name>/run.log and the shots, with the md5 of each shot's dialog text area.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import time

from PIL import Image

import harness as H
from paths import CHECKOUT

TEXT_BOX = {'bg2ee': (0, 250, 760, 340), 'bg2': (80, 330, 710, 420)}  # the NPC line and replies at 800x600

GAMES = {'bg2ee': r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition",
         'bg2': r"E:\games\Baldurs Gate 2"}

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("KeypadSetup")
'''

SETUP = '''import GemRB
def Log(msg):
    print("KPTEST " + msg)
Open = [False]
def Talk():  # retried: the new creature is not always there yet, and the intro cutscene can take over
    if Open[0]:
        return
    GemRB.ExecuteString('ActionOverride("%%NAME%%",StartDialogNoSet(Player1))')
    Log("talk")
    GemRB.SetTimer(Talk, 1500, 0)
def Step1():
    try:
        import TextScreen  # the new game's chapter screen pauses the game; close it
        TextScreen.EndTextScreen()
    except Exception as e:
        Log("no text screen: %s" % e)
    GemRB.ExecuteString('CreateCreatureObjectOffset("%%CRE%%",Player1,[40.0])')
    GemRB.SetTimer(Talk, 2000, 0)
def DialogStarted():  # the engine calls GUIWORLD.DialogStarted when the dialog window opens
    Open[0] = True
    Started()
    Log("dialog open")
def OnLoad():
    global Started
    import GUIWORLD
    Started = GUIWORLD.DialogStarted
    GUIWORLD.DialogStarted = DialogStarted
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('KPTEST', 'DialogHandler', 'Traceback', 'Error', 'rror:')
H.KEYS.update({'1': (0x31, 0x02), '5': (0x35, 0x06), 'kp1': (0x61, 0x4F), 'kp5': (0x65, 0x4C), 'numlock': (0x90, 0x45)})


def wait_for(logp, key, p, limit=90):
    end = time.time() + limit
    while time.time() < end and p.poll() is None:
        if key in open(logp, errors='replace').read():
            return True
        time.sleep(0.5)
    return False


def main(install, name, gtype, mode='dialog', game=None):
    game = game or GAMES[gtype]
    d = os.path.join(CHECKOUT, 'build', 'keypaddlg', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    cre, sname = ('GUARD3', 'guard3' if gtype == 'bg2ee' else 'COPGUARD') if mode in ('kp5', 'manual') else ('GORAPR', 'GorApr')
    setup = SETUP.replace('%%CRE%%', cre).replace('%%NAME%%', sname)
    for fn, text in (('Start.py', START), ('KeypadSetup.py', setup)):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'game.cfg')
    lang = 'GameLanguagePath=lang\\en_US\n' if gtype == 'bg2ee' else ''
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={gtype}\nGamePath={game}\n{lang}GemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    if mode == 'manual':  # the user's real keypad check: a visible window, keys pressed by hand
        with open(logp, 'w') as log:
            subprocess.run([os.path.join(install, 'gemrb.exe'), '-c', cfg], cwd=install, stdout=log, stderr=log)
        return
    shots = []
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dskeypaddlg')
        try:
            if not wait_for(logp, 'KPTEST dialog open', p):
                print('timed out waiting for the dialog')
                return
            time.sleep(2)
            hwnd = H.find_window(p.pid, p.desktop)
            H.center_on_cursor(hwnd, 5, 5)
            time.sleep(0.3)
            H.post_move(hwnd, 5, 5)

            def shot(png):
                time.sleep(2)
                path = os.path.join(d, png)
                if not H.screenshot(hwnd, path) or not os.path.exists(path):  # an occasional failed grab
                    time.sleep(1)
                    H.screenshot(hwnd, path)
                with Image.open(path) as im:  # the dialog text only: the area above it animates
                    shots.append((png, hashlib.md5(im.crop(TEXT_BOX[gtype]).tobytes()).hexdigest()))
            if mode == 'kp5':
                shot('shot0.png')
                H.post_key(hwnd, 'kp5')
                shot('shot1.png')
                H.post_key(hwnd, '5')
                shot('shot2.png')
            else:
                shot('shot0.png')
                H.post_key(hwnd, 'kp1')
                shot('shot1.png')
                H.post_key(hwnd, 'numlock')
                time.sleep(0.5)
                H.post_key(hwnd, 'kp1')
                shot('shot2.png')
                H.post_key(hwnd, '1')
                shot('shot3.png')
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS):
            print(line.rstrip())
    prev = None
    for png, h in shots:
        print(png, h, '' if prev is None else ('changed' if h != prev else 'same'))
        prev = h


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
