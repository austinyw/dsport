"""Run a GemRB build on a stock IE install and show whether GameControl's scroll clamp follows a frame
change made from GUIScript (task upstream-gamecontrol-viewport-follows-frame).

usage: gemrb_viewport_size_test.py <gemrb install dir> <out name> <game> [<cre>]
  <game>: bg1 bg2 iwd iwd2 pst bgee (paths in GAMES; the game folder is only read)
A GUIScripts copy with its own <type>/Start.py skips the menus: a new game with one party member
(IWD: moved to AR1000, as its start area opens a dialog), then, 1.5-3 s apart (ExecuteString only queues
the action on the area):
  1. MoveViewPoint far west, then far east (the engine clamps both: 64 px past each edge);
  2. the console line GetView("GC", 0).SetSize(600, 600) (Console.Exec, as typed after Ctrl+Space): the
     GameControl now ends 200 px left of the 800 px screen's right edge, as when a UI docks a window
     beside the map;
  3. MoveViewPoint far west and far east again;
  4. SetSize(800, 600) back, logged with no move: fixed, the resize itself clamps the view (right = areaw + 64).
VP_ZOOM=<x> (EE only) first runs SetZoomViewport([x.0]) with Zoom Lock cleared (x 1000 gives 25%).
  (SetZoomViewport always lands on 25%: its search keeps the most negative difference, so it cannot zoom out.)
VP_ZOOMOUT=1 (with VP_ZOOM) runs only the zoom, a move far east and ZoomLock(TRUE), which zooms back to 100%
around the view's centre, logged with no move: fixed, the zoom clamps the view (right = areaw + 64).
GetAreaInfo's PositionX is the area point under the mouse, which stays at 0,0 on the hidden desktop: the
view origin. Lines: VPTEST <step> frame=<GameControl frame> origin=<view origin x> right=<origin x +
frame width, the area x at the GameControl's right edge (at 100% zoom)> areaw=<area width from the first
east clamp>. Fixed: after the shrink, the east origin grows by 200 (x zoom), so right = areaw + 64.
Unfixed: the east origin is unchanged, so right falls 200 px short and that strip cannot be reached.
GOG IWD and PST read a stock Override copy (STOCK_OVERRIDE, pitfalls.md).
Output: build/vptest/<name>-<game>/run.log
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

GOG = r'E:\games'   # the classic installs (moved from D:\GOG Galaxy\Games)
GAMES = {   # game: (GameType, GamePath, GUIScripts subfolder, default CRE)
    'bg1': ('bg1', GOG + r'\Baldurs Gate', 'bg1', 'charbase'),
    'bg2': ('bg2', GOG + r'\Baldurs Gate 2', 'bg2', 'charbase'),
    'iwd': ('how', GOG + r'\Icewind Dale Complete', 'iwd', 'charbase'),
    'iwd2': ('iwd2', GOG + r'\Icewind Dale 2', 'iwd2', 'charbase'),
    'pst': ('pst', GOG + r'\Planescape Torment', 'pst', 'charbase'),
    'bgee': ('bgee', r"C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition", 'bg2', 'IMOEN'),
}
# the GOG IWD and PST Override folders hold non-stock files (WorldMap.WMP naming missing MOS files): use
# the stock file list instead (pitfalls.md, "The GOG IWD and PST installs are not stock")
STOCK_OVERRIDE = {g: rf'D:\Downloads\gemrb\gemrb-build\{g}-stock-override' for g in ('iwd', 'pst')}
AREA = {"iwd": "AR1000"}
# PST: the 0x8000 flag crashes loading AR0202's regions; FillPlayerInfo gives the PC its animation
CREATE = {'pst': 'GemRB.CreatePlayer(CRE, 1)\n    GemRB.FillPlayerInfo(1)'}

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("VpSetup")
'''

SETUP = '''import GemRB
import GUICommon
CRE = %r
AREA = %r
ZOOM = %r
ZOOMOUT = %r
st = {}
def Log(tag):
    f = GUICommon.GameControl.GetFrame()
    x = GemRB.GetAreaInfo()["PositionX"]
    o = x  # the mouse never moves on the hidden desktop: it stays at 0,0, so the point under it is the origin
    if tag == "east-full":
        st["areaw"] = o + f["w"] - 64
    print("VPTEST %%s frame=%%d,%%d,%%d,%%d origin=%%d right=%%d areaw=%%s area=%%s" %% (tag, f["x"], f["y"], f["w"], f["h"],
          o, o + f["w"], st.get("areaw"), GemRB.GetAreaInfo()["CurrentArea"]))
def Resize(w):
    # the line a player types in the Ctrl+Space console (the window is 800x600)
    import Console
    Console.Exec('GetView("GC", 0).SetSize(%%d, 600)' %% w)
# (MoveViewPoint x, tag to log after it ran); ExecuteString only queues the action on the area, which
# runs it on its next script tick, so each step waits
# ("size", w) resizes the GameControl; "grow" is logged without a move: the resize itself must clamp the view
STEPS = [(0, "west"), (30000, "east-full"), (("size", 600), "shrink"), (0, "west-shrunk"), (30000, "east-shrunk"),
         (("size", 800), "grow")]
if ZOOM:
    STEPS.insert(0, ("SetZoomViewport([%%d.0])" %% ZOOM, "zoom"))
if ZOOMOUT:  # zoom out while the view sits at the east edge, logged without a move (EE only)
    # only these steps: BG:EE's AR2600 stops running them after about seven (about 20 s into the game)
    STEPS[:] = [STEPS[0], (30000, "east-full"), ("ZoomLock(TRUE)", "zoomout")]
def Next():
    if st.get("pending"):
        Log(st.pop("pending"))
    if not STEPS:
        GemRB.Quit()
        return
    GemRB.GamePause(0, 3)  # some games pause again after the new game starts (IWD2)
    x, tag = STEPS.pop(0)
    if isinstance(x, tuple):
        Resize(x[1])
        st["pending"] = tag
    elif isinstance(x, str):  # a raw action (VP_ZOOM, VP_ZOOMOUT; EE only)
        GemRB.SetVar("Zoom Lock", 0)  # SetZoomViewport does nothing while it is set
        GemRB.ExecuteString(x, 0)
        st["pending"] = tag
    else:
        GemRB.ExecuteString("MoveViewPoint([%%d.300],INSTANT)" %% x, 0)
        st["pending"] = tag
    print("VPTEST queued %%s paused=%%s" %% (tag, GemRB.GamePause(3, 1)))
    GemRB.SetTimer(Next, 3000 if tag == "west" else 1500, 0)  # the first move runs late
def Step2():
    Next()
def Step1():
    try:
        import TextScreen  # a new game's chapter screen pauses the game; close it
        TextScreen.EndTextScreen()
    except Exception as e:
        print("VPTEST no text screen: %%s" %% e)
    GemRB.GamePause(0, 1)
    if AREA:  # a quiet outdoor area wider than the screen
        GemRB.ExecuteString('LeaveAreaLUA("%%s","",[1000.1000],0)' %% AREA, 1)
    GemRB.SetTimer(Step2, 5000 if AREA else 1000, 0)
def OnLoad():
    %s
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''


def main(install, name, game, cre=None):
    gtype, gpath, sub, dcre = GAMES[game]
    d = os.path.join(CHECKOUT, 'build', 'vptest', f'{name}-{game}')
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('VpSetup.py', SETUP % (cre or dcre, AREA.get(game), int(os.environ.get('VP_ZOOM', 0)), int(os.environ.get('VP_ZOOMOUT', 0)), CREATE.get(game, 'GemRB.CreatePlayer(CRE, 1 | 0x8000)')))):
        with open(os.path.join(gs, sub, fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'test.cfg')
    lang = 'GameLanguagePath=lang\\en_US\n' if game == 'bgee' else ''
    if game in STOCK_OVERRIDE:
        lang += f'GameOverridePath={STOCK_OVERRIDE[game]}\n'
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={gtype}\nGamePath={gpath}\n{lang}GemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsvptest')
        deadline = time.time() + int(os.environ.get('VP_WAIT', '40'))
        while time.time() < deadline and p.poll() is None:
            time.sleep(1)
        print(f'VPTEST exit={p.poll()} after {time.time() - deadline + int(os.environ.get("VP_WAIT", "40")):.0f} s')
        if p.poll() is None:
            p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)],
                                                                capture_output=True)
    for line in open(logp, errors='replace'):
        if 'VPTEST' in line or 'Traceback' in line or 'Error' in line:
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
