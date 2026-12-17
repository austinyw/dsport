"""Click a stock creature of circle size 1 standing on its search-map tile's top row, on a GemRB build.

Melicamp the chicken (MELICA, AR3700, stock BG1 and BG:EE) is placed at (4628, 468): 468 = 39 * 12 is the
first pixel row of their 16x12 tile. Upstream's Selectable::IsOverCircle left that row (and the left
column) out, so a click exactly on their Pos hit nobody (task upstream-isover-tile-edge).

usage: gemrb_isover_edge_test.py <gemrb install dir> <out name> <bg1|bgee> [<dx> <dy>]
The game folder is only read. A GUIScripts copy with its own <type>/Start.py skips the menus: a new game
with one PC, moved near Melicamp (which centres the view on the PC, Melicamp in sight)
and invisible, so that Melicamp does not walk over first, the game paused. Then a left click is posted to the
hidden-desktop window at Pos + (dx, dy) (default 0 0), and the game unpaused.
Output: build/isovertest/<name>-<game>-<dx>_<dy>/run.log; the printed lines show the area point under the
mouse at the click and the action it gave the PC: NIDSpecial1 (talk; after.png shows the dialog) on a hit, none on a
miss (Melicamp blocks that tile, so there is no move either).
"""
import os
import re
import shutil
import sys
import time

import harness as H
from gemrb_viewport_size_test import GAMES
from paths import CHECKOUT

TARGET = (4628, 468)
MOUSE = r'IOTEST mouse \S+ (-?\d+) (-?\d+)'
START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("IoSetup")
'''
SETUP = '''import GemRB
ticks = [0]
def Poll():
    # one repeating timer drives it all: timers set from timers stop firing after about seven on BG:EE
    ticks[0] += 1
    t = ticks[0]
    if t == 12:
        try:
            import TextScreen  # a new game's chapter screen pauses the game; close it
            TextScreen.EndTextScreen()
        except Exception as e:
            print("IOTEST no text screen: %%s" %% e)
        GemRB.GamePause(0, 1)
        GemRB.ExecuteString('ChangeEnemyAlly(Myself,PC)', 1)
        # invisible (the stock Invisibility spell): else Melicamp sees the PC and walks over to talk
        GemRB.ApplySpell(1, "SPWI206")
        GemRB.ExecuteString('LeaveAreaLUA("AR3700","",[4540.560],0)', 1)
    elif t == 20:
        # LeaveAreaLUA moves the PC but leaves the old area current
        GemRB.GameSelectPC(0, 1)
        GemRB.MoveToArea("AR3700")
    elif t == 24:
        # the fog is cleared
        GemRB.GamePause(1, 1)
        GemRB.GameSelectPC(0, 1)
    elif t == 60:
        print("IOTEST unpause", flush=True)
        GemRB.GamePause(0, 1)
    if t == 30:
        print("IOTEST paused", flush=True)
    if t >= 30:
        i = GemRB.GetAreaInfo()
        print("IOTEST mouse %%s %%d %%d" %% (i["CurrentArea"], i["PositionX"], i["PositionY"]), flush=True)
def OnLoad():
    GemRB.CreatePlayer("%s", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Poll, 250, 100000)
'''


def wait_for(logp, what, p, timeout=60):
    """Return the last regex match once the log has one."""
    end = time.time() + timeout
    while time.time() < end and p.poll() is None:
        m = re.findall(what, open(logp, errors='replace').read())
        if m:
            return m[-1]
        time.sleep(0.2)
    raise SystemExit(f'no "{what}" in {logp} (exit={p.poll()})')


def main(install, name, game, dx=0, dy=0):
    gtype, gpath, sub, cre = GAMES[game]
    d = os.path.join(CHECKOUT, 'build', 'isovertest', f'{name}-{game}-{dx}_{dy}')
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('IoSetup.py', SETUP % cre)):
        with open(os.path.join(gs, sub, fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'test.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={gtype}\nGamePath={gpath}\n' + ('GameLanguagePath=lang\\en_US\n' if game == 'bgee' else '') +
                f'GemRBPath={install}\nPluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\n'
                f'SavePath={d}\nWidth=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\n'
                f'AudioDriver=none\nDebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsisover')
        try:
            wait_for(logp, 'IOTEST paused', p)
            hwnd = H.find_window(p.pid, p.desktop)
            want = (TARGET[0] + dx, TARGET[1] + dy)
            # the mouse has not moved yet (0, 0), so the area point under it is the view's origin
            ox, oy = (int(v) for v in wait_for(logp, MOUSE, p))
            x, y = want[0] - ox, want[1] - oy
            if not (0 < x < 800 and 0 < y < 480):
                raise SystemExit(f'the target is not in view: origin {ox},{oy}')
            H.center_on_cursor(hwnd, x, y)
            H.post_move(hwnd, x, y)
            time.sleep(1.5)
            at = tuple(int(v) for v in wait_for(logp, MOUSE, p))
            print(f'click at area point {at}, wanted {want}')
            H.screenshot(hwnd, os.path.join(d, 'before-click.png'))
            mark = len(open(logp, errors='replace').read())
            H.post_click(hwnd, x, y)
            wait_for(logp, 'IOTEST unpause', p)
            time.sleep(8)
            H.screenshot(hwnd, os.path.join(d, 'after.png'))
        finally:
            p.kill()
            p.close()
    seen = []
    for line in open(logp, errors='replace').read()[mark:].splitlines():
        if re.search(r'NIDSpecial1|MoveToPoint|Traceback|Error', line, re.I) and line not in seen:
            seen.append(line)
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], *(int(v) for v in sys.argv[4:6]))
