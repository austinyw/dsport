"""Show that deleting one button with a global hotkey unbinds every other button's global hotkey on that key.

usage: gemrb_hotkey_unregister_test.py <gemrb install dir> <out name> <same|other>
Runs a GemRB build on stock Icewind Dale data (the game folder is only read) with a GUIScripts copy whose
iwd/Start.py loads two stock GUICONN windows, A (0) and B (1), and gives each a new button with a global
hotkey (Button.SetHotKey(key, 0, True)): A on "q", B on "q" (same) or "w" (other, the control). This script
posts a real "q" key press (WM_KEYDOWN/WM_KEYUP) to the game window; Start.py logs which button's OnPress ran.
Then Start.py closes B and loads window C (24): GemRB deletes the closed B in that MakeWindow, so B's button
destructor unregisters its hotkey. A second "q" press must still run A's OnPress.
Output: build/hotkeyunreg/<name>/run.log; prints the HOTKEY lines.
"""
import os
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT

GAME = r'D:\GOG Galaxy\Games\Icewind Dale Complete'
Q = (0x51, 0x10)   # virtual-key, scan code

START = '''import GemRB
import time
DIR, BKEY = %r, %r
st = {"t0": time.perf_counter(), "step": 0}
wins = {}
def Log(msg):
    print("HOTKEY " + msg)
def Mark(name):
    open(DIR + "\\\\" + name, "w").close()
def Make(name, wid, key):
    w = GemRB.LoadWindow(wid, "GUICONN")
    b = w.CreateButton(100, 0, 0, 20, 20)
    b.OnPress(lambda: Log("pressed " + name))
    Log("window %%s: SetHotKey(%%r, 0, True) -> %%r" %% (name, key, b.SetHotKey(key, 0, True)))
    w.Focus()
    wins[name] = w
def Tick():
    t = time.perf_counter() - st["t0"]
    if st["step"] == 0 and t > 2:
        st["step"] = 1
        Log("press 1 (A and B open)")
        Mark("press1")
    if st["step"] == 1 and t > 4:
        st["step"] = 2
        wins["B"].Close()
        Log("closed B")
        Make("C", 24, "e")   # MakeWindow deletes the closed window B
        Log("press 2 (A open, B deleted)")
        Mark("press2")
    if st["step"] == 2 and t > 6:
        st["step"] = 3
        Log("DONE")
def OnLoad():
    Make("A", 0, "q")
    Make("B", 1, BKEY)
    GemRB.SetTimer(Tick, 1)
'''


def post_q(p):
    hwnd = H.find_window(p.pid, p.desktop)
    vk, sc = Q
    H.user32.PostMessageW(hwnd, 0x0100, vk, 1 | (sc << 16))
    time.sleep(0.05)
    H.user32.PostMessageW(hwnd, 0x0101, vk, 1 | (sc << 16) | (1 << 30) | (1 << 31))


def main(install, name, mode):
    d = os.path.join(CHECKOUT, 'build', 'hotkeyunreg', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    with open(os.path.join(gs, 'iwd', 'Start.py'), 'w', newline='\n') as f:
        f.write(START % (d, 'q' if mode == 'same' else 'w'))
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'iwd.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=iwd\nGamePath={GAME}\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    posted = set()
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], d, log, 'dshotkey')
        try:
            end = time.time() + 60
            while time.time() < end and p.poll() is None:
                for m in ('press1', 'press2'):
                    if m not in posted and os.path.exists(os.path.join(d, m)):
                        posted.add(m)
                        post_q(p)
                if 'HOTKEY DONE' in open(logp, errors='replace').read():
                    break
                time.sleep(0.01)
            code = p.poll()
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if 'HOTKEY' in line or 'Traceback' in line or 'Error' in line:
            print(line.rstrip())
    print(f'q posted: {sorted(posted)}; GemRB ' + ('still running (killed)' if code is None else f'exit 0x{code & 0xffffffff:08X}'))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), *sys.argv[2:])
