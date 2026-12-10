"""Play real cutscenes of a stock IE game on a GemRB build and time every FadeToColor, FadeFromColor
and ScreenShake in them (for gemrb/gemrb PR #2653, lynx's request for cutscene tests).

usage: gemrb_cutscene_fade_test.py <gemrb install dir> <out name> <case> [<seconds>]
       gemrb_cutscene_fade_test.py --report <out name>...
Cases (CASES below): the game, the CRE made Player1 of a new game, and the shipped actions Player1
runs once the game is up (none: the new game's own area script plays its opening cutscene).
Only shipped scripts and actions run on the stock install, which is only read. A GUIScripts copy with
its own <game>/Start.py starts a new game; DebugMode=8 makes GemRB log every action it runs with its
Sender, and a GUI timer logs a timestamp every frame, both through GemRB's logger, so they stay in
order. Scripts do not run while a fade or a shake lasts, so a Fade*/ScreenShake action lasts from its
own line to the next action of the same Sender; its nominal length is its ticks / 15 s.
Output: build/cutscenefade/<name>/run.log; prints one line per timed action and the run's frame rate.
"""
import os
import re
import shutil
import sys
import time

import harness as H
from paths import CHECKOUT

GAMES = {
    'bg2ee': r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition",
    'iwd2': r'D:\GOG Galaxy\Games\Icewind Dale 2',
}
# GUIScripts folder per GameType
GUI = {'bg2ee': 'bg2', 'iwd2': 'iwd2'}

# steps: (seconds after the first frame with an area, op, arg). op 'vars': [(name, scope, value)] set
# with GemRB.SetGlobal (area variables exist only once their area is loaded); 'text': close the chapter
# text screen a new game opens (it pauses the game); 'do': actions Player1 runs, in order.
CASES = {
    # BG2:EE's own opening, untouched: AR0602's OnCreation and new-game blocks (FadeToColor,
    # FadeFromColor([30.0]), StartCutScene("NewGame"), then the cutscenes it chains)
    'bg2ee-newgame': dict(game='bg2ee', pc='CHARBASE', limit=40, steps=[]),
    # CUT204A: FadeToColor([30.0]), FadeFromColor([30.0]), ScreenShake([20.20],20), in cutscene mode
    # (its creature script ITHEADS starts it); the opening is skipped by setting the two area variables
    # AR0602's new-game blocks check
    'bg2ee-cut204a': dict(game='bg2ee', pc='CHARBASE', limit=30, steps=[
        (0, 'vars', [('NewGame', 'AR0602', 1), ('TakeImportItems', 'AR0602', 1)]),
        (3, 'text', None),
        (5, 'do', ['StartCutSceneMode()', 'StartCutScene("CUT204A")'])]),
    # IWD2 AR6104: 61cEfSum, the cutscene Lothar's script (61LOTHAR) starts on day 3: he throws a potion
    # of explosions (00Potn53, a projectile that shakes the screen) at the east wall, whose trigger
    # KillEastWall shakes it again (61PKEWAL), and summons the efreeti (#2109). Started directly as
    # 61LOTHAR does (StartCutSceneMode, StartCutScene); CHAPTER 1 skips Hedron's opening cutscene in AR1000.
    'iwd2-lothar': dict(game='iwd2', pc='CHARBASE', limit=60, steps=[
        (0, 'vars', [('CHAPTER', 'GLOBAL', 1), ('61CurrentDay', 'GLOBAL', 3)]),
        (2, 'text', None),
        (3, 'do', ['LeaveAreaLUA("AR6104","",[3300.1600],0)']),
        (8, 'do', ['StartCutSceneMode()', 'StartCutScene("61cEfSum")'])]),
}

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("CutFadeSetup")
'''

SETUP = '''import GemRB
import time
PC, STEPS, LIMIT = %r, %r, %r
st = {"t0": time.perf_counter(), "frames": 0, "area": None, "next": 0, "done": False}
def Log(msg):
    print("CUTFADE " + msg)
def Step(op, arg):
    if op == "vars":
        for name, scope, value in arg:
            GemRB.SetGlobal(name, scope, value)
    elif op == "text":
        try:
            import TextScreen
            TextScreen.EndTextScreen()
        except Exception as e:
            Log("no text screen: %%r" %% e)
        GemRB.ExecuteString("ChangeEnemyAlly(Myself,PC)", 1)
    elif op == "do":
        for a in reversed(arg):  # ExecuteString puts each action in front of the queue
            GemRB.ExecuteString(a, 1)
    Log("step %%s %%r in %%s, pause %%d" %% (op, arg, GemRB.GetCurrentArea(), GemRB.GamePause(3, 1)))
def Tick():
    t = time.perf_counter() - st["t0"]
    st["frames"] += 1
    Log("T %%.4f" %% t)
    if st["area"] is None and GemRB.GetCurrentArea():
        st["area"] = t
    while st["area"] is not None and st["next"] < len(STEPS) and t >= st["area"] + STEPS[st["next"]][0]:
        Step(*STEPS[st["next"]][1:])
        st["next"] += 1
    if t > LIMIT and not st["done"]:
        st["done"] = True
        Log("area %%s, pause %%d, %%d frames in %%.1f s" %% (GemRB.GetCurrentArea(), GemRB.GamePause(3, 1), st["frames"], t))
        Log("DONE")
def OnLoad():
    GemRB.CreatePlayer(PC, 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Tick, 1)
'''

TIMED = ('fadetocolor', 'fadefromcolor', 'screenshake')


def out_dir(name):
    return os.path.join(CHECKOUT, 'build', 'cutscenefade', name)


def run(install, name, case, limit=None):
    c = CASES[case]
    limit = float(limit or c['limit'])
    d = out_dir(name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('CutFadeSetup.py', SETUP % (c['pc'], c['steps'], limit))):
        with open(os.path.join(gs, GUI[c['game']], fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'game.cfg')
    lang = 'GameLanguagePath=lang\\en_US\n' if c['game'].endswith('ee') else ''
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={c["game"]}\nGamePath={GAMES[c["game"]]}\n{lang}GemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\nDebugMode=8\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], d, log, 'dscutfade')
        try:
            end = time.time() + limit + 60
            while time.time() < end and p.poll() is None:
                if 'CUTFADE DONE' in open(logp, errors='replace').read():
                    break
                time.sleep(0.5)
        finally:
            p.kill()
            p.close()
    report(name)


def parse(logp):
    """Yield (time, kind, text): kind 'T' frame stamp, 'A' action (name, sender), 'M' message."""
    t = 0.0
    pending = None
    for line in open(logp, errors='replace'):
        line = line.rstrip()
        m = re.search(r'CUTFADE T ([\d.]+)', line)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r'CUTFADE (.*)', line)
        if m:
            yield t, 'M', m.group(1)
            continue
        m = re.search(r'Sender: (.*)', line)
        if m and pending:
            yield t, 'A', (pending, m.group(1).strip())
            pending = None
            continue
        m = re.search(r'Action: \d+ (\w+)\(', line)   # [GameScript/WARN]: Action: 203 fadefromcolor(p:point*,i:blue*)
        if m:
            pending = (m.group(1).lower(), line)


def report(name):
    logp = os.path.join(out_dir(name), 'run.log')
    print(f'== {name}')
    events = list(parse(logp))
    for i, (t, kind, x) in enumerate(events):
        if kind == 'M':
            print(f'  {t:7.3f}  {x}')
            continue
        (act, line), sender = x
        if act not in TIMED:
            continue
        # the next three actions of the same Sender (an action that blocks, like Wait, logs again every
        # pass: only its first pass counts); a ScreenShake's next actions in the same response may run
        # in the same pass, so look at the first one in a later frame
        nxt, last = [], act
        for t2, k2, x2 in events[i + 1:]:
            if k2 == 'A' and x2[1] == sender and x2[0][0] != last:
                nxt.append(f'{x2[0][0]} +{t2 - t:.3f}')
                if len(nxt) == 3:
                    break
            if k2 == 'A' and x2[1] == sender:
                last = x2[0][0]
        print(f'  {t:7.3f}  {act:<13} by {sender:<10} then ' + (', '.join(nxt) or 'nothing'))


if __name__ == '__main__':
    if sys.argv[1] == '--report':
        for n in sys.argv[2:]:
            report(n)
    else:
        run(os.path.abspath(sys.argv[1]), *sys.argv[2:])
