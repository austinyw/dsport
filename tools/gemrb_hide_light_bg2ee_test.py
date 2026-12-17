"""Run a GemRB build on the stock BG2:EE install and count how often a thief's Hide() succeeds on a
dark and on a bright spot of AR2006 (indoor, no actors, no day/night tint).

Actor::TryToHide computed `light_diff` and `chance` in unsigned arithmetic, so a spot darker than
ref_lightness (43) wrapped them and every d100 roll but the critical 1 passed, whatever the skill
(task upstream-hide-light-unsigned-wrap). The spots come from the shipped AR2006LM.BMP (lightness
formula of Map::GetLightLevel over a 5x5 block of passable search-map cells): dark (216,486) is 23,
bright (552,390) 50-54.

usage: gemrb_hide_light_bg2ee_test.py <gemrb install dir> <out name> [<attempts>] [bg2ee|bg2]
The game folder is only read. A GUIScripts copy with its own bg2/Start.py skips the menus: a new
game with the shipped IMOEN15 (Hide in Shadows 25, Move Silently 25) as Player1, moved to AR2006
before the game starts (so AR0602's intro cutscene never runs). Each attempt clears the modal
state, runs the Hide() action and reads the modal state back (Stealth only on success); after a
failure it waits 7 s, since HideFailed disables the stealth button for one round.
Everything is driven by one repeating timer (chained SetTimer calls stall), and the results go to
build/hidebg2ee/<name>/hide.txt (GemRB's stdout is lost when the process is killed).
Measured 2026-12-12, 60 attempts each: upstream master dark 60/60, bright 10/60; the fix 18/60, 18/60.
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

GAMES = {   # game: (GameType, GamePath, extra cfg lines); both ship AR2006 and IMOEN15
    'bg2ee': ('bg2ee', r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition", 'GameLanguagePath=lang\\en_US\n'),
    'bg2': ('bg2', r'E:\games\Baldurs Gate 2', ''),
}

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("HideSetup")
'''

SETUP = '''import GemRB
ATTEMPTS = %d
OUT = %r
SPOTS = [("dark", "[216.486]"), ("bright", "[552.390]")]
state = {"spot": 0, "n": 0, "ok": 0}
def Log(msg):
    with open(OUT, "a") as f:
        f.write("HIDETEST " + msg + "\\n")
def Check():
    state["last"] = GemRB.GetModalState(1) == 3
    if state["last"]:
        state["ok"] += 1
    state["n"] += 1
    if state["n"] %% 20 == 0:
        Log("%%s progress %%d/%%d paused %%d" %% (SPOTS[state["spot"]][0], state["ok"], state["n"], GemRB.GamePause(3, 1)))
    if state["n"] < ATTEMPTS:
        return
    Log("%%s: %%d of %%d hides succeeded" %% (SPOTS[state["spot"]][0], state["ok"], state["n"]))
    state["spot"] += 1
    state["n"] = state["ok"] = 0
    state["phase"] = "move" if state["spot"] < len(SPOTS) else "done"
    if state["phase"] == "done":
        Log("done")
def Attempt():
    GemRB.GamePause(0, 1)  # the enemy-sighted auto-pause would stop the Hide() actions
    GemRB.SetModalState(1, 0)
    GemRB.ExecuteString("Hide()", 1)
def Move():
    GemRB.ExecuteString("JumpToPoint(%%s)" %% SPOTS[state["spot"]][1], 1)
    Log("move %%s" %% SPOTS[state["spot"]][0])
def Start():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    GemRB.ExecuteString("EndCutSceneMode()", 1)
    Log("area %%s; hide %%d stealth %%d" %% (GemRB.GetCurrentArea(), GemRB.GetPlayerStat(1, 135), GemRB.GetPlayerStat(1, 27)))
# one repeating timer: a timer set from inside a timer callback is not reliable
def Tick():
    state["tick"] += 1
    t, phase = state["tick"], state["phase"]
    if phase == "start" and t == 15:
        Start()
        state["phase"] = "move"
    elif phase == "move" and t >= 25:
        Move()
        state["phase"], state["wait"] = "attempt", t + 35
    elif phase == "attempt" and t >= state["wait"]:
        Attempt()
        state["phase"], state["wait"] = "check", t + 2
    elif phase == "check" and t >= state["wait"]:
        Check()
        if state["phase"] == "check":
            # a failed hide disables the stealth button for one round (6 s): wait it out
            state["phase"], state["wait"] = "attempt", t + (1 if state["last"] else 35)
        elif state["phase"] == "move":
            state["tick"] = 25
def OnLoad():
    state.update(tick=0, phase="start", wait=0)
    GemRB.CreatePlayer("IMOEN15", 1 | 0x8000)
    GemRB.GameSelectPC(1, 1)
    GemRB.MoveToArea("AR2006")
    GemRB.EnterGame()
    GemRB.SetTimer(Tick, 200, -1)
'''

def main(install, name, attempts='60', game='bg2ee'):
    gtype, gpath, extra = GAMES[game]
    d = os.path.join(CHECKOUT, 'build', 'hidebg2ee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('HideSetup.py', SETUP % (int(attempts), os.path.join(d, 'hide.txt')))):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'gemrb.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={gtype}\nGamePath={gpath}\n{extra}GemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dshidebg2ee')
        deadline = time.time() + int(os.environ.get('HIDE_WAIT', '180'))
        while time.time() < deadline:
            time.sleep(2)
            res = os.path.join(d, 'hide.txt')
            if os.path.exists(res) and 'HIDETEST done' in open(res).read():
                break
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    res = os.path.join(d, 'hide.txt')
    for line in open(res) if os.path.exists(res) else []:
        print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
