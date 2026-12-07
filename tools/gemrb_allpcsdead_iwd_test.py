"""Press the stock quicksave or rest key on a GemRB build running stock Icewind Dale or Icewind Dale 2
just after the whole party died, and report whether GemRB survives and the death screen still opens.

usage: gemrb_allpcsdead_iwd_test.py <gemrb install dir> <out name> <iwd|iwd2> <save|rest|restcall|none>
In IWD and IWD2 (protagonist mode 2) GUIWORLD.DeathWindow hides the GUI once every PC is dead and opens
the death screen 10 ticks later; GameControl hotkeys still work in between. The game's own Keymap.ini
binds them: Quick Save = Q (IWD and IWD2), Rest = Z (IWD2 only; IWD has no rest key).
A GUIScripts copy with its own <game>/Start.py starts a new game with CHARBASE (the chargen base
creature) as Player1, closes the chapter screen if one is up (IWD2: this script answers Hedron's
opening dialog with the "1" key until the game runs again), and kills Player1 with the stock
Kill(Myself) action outside combat. When Player1's state shows STATE_DEAD it writes a marker file; this
script then posts the real key press (WM_KEYDOWN/WM_KEYUP, the scan code SDL reads) to the game window.
"none" posts no key (control: the death screen opens). "restcall" calls MenuWindow.RestPress(), the
function the Rest key runs, in the same tick the death is seen (IWD has no rest key, and in IWD2 the
opening dialog does not take posted number keys, so the key path could not be driven there). The game folder is only read.
Output: build/pcsdeadiwd/<name>/run.log; prints the PCSDEAD lines and GemRB's exit code.
"""
import os
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT

GAMES = {'iwd': r'D:\GOG Galaxy\Games\Icewind Dale Complete', 'iwd2': r'D:\GOG Galaxy\Games\Icewind Dale 2'}
KEYS = {'save': (0x51, 0x10), 'rest': (0x5A, 0x2C)}   # Q, Z: (virtual-key, scan code)

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("PcsDeadSetup")
'''

SETUP = '''import GemRB
import time
MARK, MODE = %r, %r
st = {"t0": time.perf_counter(), "step": 0, "dead": None}
def Log(msg):
    print("PCSDEAD " + msg)
def Tick():
    t = time.perf_counter() - st["t0"]
    if st["step"] == 0 and t > 3:
        st["step"] = 1
        try:
            import TextScreen  # a new game's chapter screen pauses the game; close it
            TextScreen.EndTextScreen()
        except Exception as e:
            Log("no text screen: %%r" %% e)
    # IWD2 opens with Hedron's dialog, which pauses the game: this script's driver answers it with the
    # real "1" key until it ends, so wait for the game to run
    if st["step"] == 1 and t > 5 and not GemRB.GamePause(3, 1):
        st["step"] = 2
        Log("area %%s, party %%d, pause %%d" %% (GemRB.GetCurrentArea(), GemRB.GetPartySize(), GemRB.GamePause(3, 1)))
        Log("Kill(Myself) on Player1")
        GemRB.ExecuteString("Kill(Myself)", 1)
    if st["step"] == 2 and GemRB.GetPlayerStat(1, 206) & 2048:
        st["step"] = 3
        st["dead"] = t
        open(MARK, "w").close()
        Log("Player1 dead")
        if MODE == "restcall":   # what IWD2's Rest key (Z) runs; IWD has no rest key
            import MenuWindow
            Log("MenuWindow.RestPress()")
            MenuWindow.RestPress()
    if st["step"] == 3 and t > st["dead"] + 3:
        st["step"] = 4
        Log("alive 3 s after the death, pause %%d" %% GemRB.GamePause(3, 1))
        Log("DONE")
def OnLoad():
    GemRB.CreatePlayer("CHARBASE", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Tick, 1)
'''


def main(install, name, game, key):
    d = os.path.join(CHECKOUT, 'build', 'pcsdeadiwd', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    mark = os.path.join(d, 'dead.mark')
    for fn, text in (('Start.py', START), ('PcsDeadSetup.py', SETUP % (mark, key))):
        with open(os.path.join(gs, game, fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, f'{game}.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={game}\nGamePath={GAMES[game]}\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    pressed = None
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], d, log, 'dspcsdead')
        try:
            end = time.time() + 90
            last1 = 0
            while time.time() < end and p.poll() is None:
                if game == 'iwd2' and not os.path.exists(mark) and time.time() > last1 + 0.7                         and 'PCSDEAD Kill' not in open(logp, errors='replace').read():
                    last1 = time.time()   # answer the opening dialog: first option, real key press
                    hwnd = H.find_window(p.pid, p.desktop)
                    if hwnd:
                        H.user32.PostMessageW(hwnd, 0x0100, 0x31, 1 | (0x02 << 16))
                        time.sleep(0.05)
                        H.user32.PostMessageW(hwnd, 0x0101, 0x31, 1 | (0x02 << 16) | (1 << 30) | (1 << 31))
                if pressed is None and os.path.exists(mark):
                    pressed = time.time()
                    if key in KEYS:
                        vk, sc = KEYS[key]
                        hwnd = H.find_window(p.pid, p.desktop)
                        H.user32.PostMessageW(hwnd, 0x0100, vk, 1 | (sc << 16))
                        time.sleep(0.05)
                        H.user32.PostMessageW(hwnd, 0x0101, vk, 1 | (sc << 16) | (1 << 30) | (1 << 31))
                if pressed and time.time() > pressed + 15:
                    break
                if 'PCSDEAD DONE' in open(logp, errors='replace').read():
                    break
                time.sleep(0.005)
            code = p.poll()
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if 'PCSDEAD' in line or 'Assertion' in line or 'Traceback' in line or "can't save" in line.lower() \
                or 'Saving' in line or 'rest' in line.lower() and 'Error' in line:
            print(line.rstrip())
    print(f'key {key} posted: {pressed is not None}; GemRB exit code: '
          + ('still running (killed by this script)' if code is None else f'0x{code & 0xffffffff:08X}'))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), *sys.argv[2:])
