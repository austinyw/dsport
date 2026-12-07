"""Time FadeFromColor on a GemRB build running the stock BG:EE install, and check
whether a fade that starts in the same frame as an area load ever ends.

usage: gemrb_fade_bgee_test.py <gemrb install dir> <out name> <mode> [<BG:EE dir>]
  mode pace           FadeFromColor([60.0],0) (60 ticks = 4.0 s at 15 ticks/s), timed until the
                      next action of the same queue (a SetGlobal) runs: scripts are paused while
                      a fade lasts.
  mode load:AREA:N    Player1's queue gets LeaveAreaLUA("AREA","",[500.500],0),
                      FadeFromColor([N.0],0), SetGlobal(...): the area is loaded inside the action,
                      so the frame that starts the fade is as long as the load. The script times the
                      longest frame and whether the SetGlobal ever runs (10 s limit).
Only shipped actions on shipped resources; nothing is slowed down or patched. The game folder is
only read. A GUIScripts copy with its own bg2/Start.py (bgee uses the bg2 scripts) starts a new game
with IMOEN as Player1.
Output: build/fadebgee/<name>/run.log, the FADETEST lines are printed.
"""
import os
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT

BGEE = r"C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition"

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("FadeSetup")
'''

SETUP = '''import GemRB
import time
MODE = %r
st = {}
def Log(msg):
    print("FADETEST " + msg)
def Watch():
    # one repeating timer for the whole run: a timer set from inside a timer callback is lost
    if not st.get("active"):
        return
    t = time.perf_counter()
    gap = t - st["last"]
    st["last"] = t
    st["maxgap"] = max(st["maxgap"], gap)
    if GemRB.GetGameVar(st["var"]):
        Log("%%s ended after %%.3f s, longest frame %%.3f s, area %%s" %% (st["name"], t - st["t0"], st["maxgap"], GemRB.GetCurrentArea()))
        st["active"] = False
        st["next"]()
        return
    if t - st["t0"] > 10:
        Log("%%s FROZE: the next action did not run in %%.1f s, longest frame %%.3f s" %% (st["name"], t - st["t0"], st["maxgap"]))
        st["active"] = False
        Log("DONE")
def Run(name, actions, nxt):
    # ExecuteString puts each action in front of Player1's queue: queue them last first
    var = "FT_" + name.upper().replace(":", "_")
    for a in reversed(actions + ['SetGlobal("%%s","GLOBAL",1)' %% var]):
        GemRB.ExecuteString(a, 1)
    st.update(name=name, var=var, t0=time.perf_counter(), last=time.perf_counter(), maxgap=0.0, next=nxt, active=True)
    Log("%%s started: %%s" %% (name, " ".join(actions)))
def Done():
    Log("DONE")
def Pace():
    Run("fade60", ["FadeFromColor([60.0],0)"], Done)
def Load():
    _, area, n = MODE.split(":")
    Run(MODE, ['LeaveAreaLUA("%%s","",[500.500],0)' %% area, "FadeFromColor([%%s.0],0)" %% n], Done)
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    GemRB.ExecuteString("ChangeEnemyAlly(Myself,PC)", 1)
    Log("area %%s" %% GemRB.GetCurrentArea())
    GemRB.SetTimer(Pace if MODE == "pace" else Load, 2000, 0)
def OnLoad():
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
    GemRB.SetTimer(Watch, 1)
'''


def main(install, name, mode, game=BGEE):
    d = os.path.join(CHECKOUT, 'build', 'fadebgee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('FadeSetup.py', SETUP % mode)):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'bgee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=bgee\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], d, log, 'dsfadebgee')
        try:
            end = time.time() + 60
            while time.time() < end and p.poll() is None:
                if 'FADETEST DONE' in open(logp, errors='replace').read():
                    break
                time.sleep(0.5)
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if 'FADETEST' in line or 'Traceback' in line or 'Error' in line and 'Python' in line:
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), *sys.argv[2:])
