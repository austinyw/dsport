"""Run a GemRB build on a stock classic game and check See(NearestEnemyOf(Myself)) for an invisible sender
(upstream-see-myself-invisible).

A blank creature (charbase) is spawned next to Player1, made hostile (EA 255) and given the BCS below as its
override script. The PC is its nearest enemy and stays visible; only the sender's own state changes.
  phase 1: See(NearestEnemyOf(Myself)) -> SMSEE1++, else SMNO1++        (visible sender)
  phase 2: ForceSpellRES("SPWI206",Myself) once                         (Invisibility, the real cast)
  phase 3: See(NearestEnemyOf(Myself)) -> SMSEE3++, else SMNO3++        (invisible sender)
  phase 4: Detect(NearestEnemyOf(Myself)) -> SMDET4++, else SMNO4++     (control: same object, no GA_NO_HIDDEN)
  phase 5: See(Player1) -> SMSEE5++, else SMNO5++                       (control: no Myself in the object)
Stock BG2 (and BG1, BGEE: same IDs) reach See() with GA_NO_HIDDEN; IWD2 (3ed) does not.

usage: gemrb_see_myself_test.py <gemrb install dir> <out name> [bg2|bg1|bgee]
The game folder is only read (the BCS goes to a ModPath). Output: build/seemyself/<name>/run.log
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

GAMES = {   # game: (GameType, GamePath, extra cfg lines)
    'bg2': ('bg2', r'E:\games\Baldurs Gate 2', ''),
    'bg1': ('bg1', r'E:\games\Baldurs Gate', ''),
    'bgee': ('bgee', r"C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition", 'GameLanguagePath=lang\\en_US\n'),
    'bg2ee': ('bg2ee', r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition", 'GameLanguagePath=lang\\en_US\n'),
    # GOG IWD's Override holds non-stock files: read the stock copy (pitfalls.md)
    'iwd': ('how', r'E:\games\Icewind Dale Complete', r'GameOverridePath=D:\Downloads\gemrb\gemrb-build\iwd-stock-override' + '\n'),
}
GUI_DIR = {'bg1': 'bg1', 'iwd': 'iwd'}
RECT_GAMES = ('iwd',)   # objects carry an area rectangle after the five identifiers

# BG2's AR0602 opens with the Irenicus cutscene and AR0015 with Belt's dialog, both hold every other script
START_AREA = {g: (os.environ.get('SEE_AREA', 'AR0700'), 2000, 1600) for g in ('bg2', 'bg2ee')}
START_AREA['iwd'] = ('AR1000', 1000, 1000)   # IWD's start area opens a dialog

NONE = '0 0 0 0 0 0 0 0 0 0 0 0 ""'
MYSELF = '0 0 0 0 0 0 0 1 0 0 0 0 ""'
NEM_MYSELF = '0 0 0 0 0 0 0 1 12 0 0 0 ""'   # filters run innermost first: Myself, then NearestEnemyOf
PLAYER1 = '0 0 0 0 0 0 0 21 0 0 0 0 ""'
GLOBAL, SEE, DETECT = 16399, 16412, 16500
SETGLOBAL, INCGLOBAL, FORCESPELLRES = 30, 109, 113


def tr(tid, obj=NONE, i0=0, s0=''):
    return f'TR\n{tid} {i0} 0 0 0 "{s0}" "" OB\n{obj}OB\nTR\n'


def ac(aid, target=NONE, i0=0, s0=''):
    return f'AC\n{aid}OB\n{NONE}OB\nOB\n{target}OB\nOB\n{NONE}OB\n{i0} 0 0 0 0"{s0}" "" AC\n'


def block(triggers, actions):
    return f'CR\nCO\n{"".join(triggers)}CO\nRS\nRE\n100{"".join(actions)}RE\nRS\nCR\n'


def phase(n):
    return tr(GLOBAL, i0=n, s0='GLOBALSMPH')


def counter(name):
    return ac(INCGLOBAL, i0=1, s0='GLOBAL' + name)


def script(game):
    text = 'SC\n' + ''.join((
        block([phase(1), tr(SEE, NEM_MYSELF)], [counter('SMSEE1')]),
        block([phase(1)], [counter('SMNO1')]),
        block([phase(2), tr(GLOBAL, i0=0, s0='GLOBALSMCAST')],
              [ac(SETGLOBAL, i0=1, s0='GLOBALSMCAST'), ac(FORCESPELLRES, MYSELF, s0='SPWI206')]),
        block([phase(3), tr(SEE, NEM_MYSELF)], [counter('SMSEE3')]),
        block([phase(3)], [counter('SMNO3')]),
        block([phase(4), tr(DETECT, NEM_MYSELF)], [counter('SMDET4')]),
        block([phase(4)], [counter('SMNO4')]),
        block([phase(5), tr(SEE, PLAYER1)], [counter('SMSEE5')]),
        block([phase(5)], [counter('SMNO5')]),
    )) + 'SC\n'
    return text.replace('0 ""OB', '0 [-1.-1.-1.-1] ""OB') if game in RECT_GAMES else text


START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("SeeSetup")
'''

SETUP = '''import GemRB
G = {}
VARS = ("SMPH", "SMSEE1", "SMNO1", "SMSEE3", "SMNO3", "SMDET4", "SMNO4", "SMSEE5", "SMNO5")
def Log(msg):
    print("SEETEST " + msg)
def SetPhase(n):
    GemRB.ExecuteString('SetGlobal("SMPH","GLOBAL",%%d)' %% n)
    Log("phase %%d" %% n)
def State():
    gid = G["enemy"]
    return "enemy state %%#x ea %%d vis %%d; pc ea %%d vis %%d hp %%d; " %% (GemRB.GetPlayerStat(gid, 206), GemRB.GetPlayerStat(gid, 234), GemRB.GetPlayerStat(gid, 147), GemRB.GetPlayerStat(1, 234), GemRB.GetPlayerStat(1, 147), GemRB.GetPlayerStat(1, 0)) + \\
        " ".join("%%s=%%d" %% (v, GemRB.GetGameVar(v)) for v in VARS)
def Step(n):
    def run():
        Log(State())
        if n <= 5:
            SetPhase(n)
            GemRB.SetTimer(Step(n + 1), 5000, 0)
        else:
            Log("done")
    return run
def Step0():
    try:
        import TextScreen  # the new game's chapter screen pauses the game; close it
        TextScreen.EndTextScreen()
    except Exception as e:
        Log("no text screen: %%s" %% e)
    GemRB.GamePause(0, 1)
    gid = GemRB.CreateCreature(1, "%(cre)s")
    G["enemy"] = gid
    GemRB.SetPlayerStat(gid, 234, 255)  # IE_EA: ENEMY
    GemRB.SetPlayerScript(gid, "SMSEE", 0)
    Log("enemy gid %%d" %% gid)
    GemRB.SetTimer(Step(1), 2000, 0)
def OnLoad():
    GemRB.CreatePlayer("%(cre)s", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step0, 3000, 0)
'''

KEYS = ('SEETEST', 'Traceback', 'rror', 'line ')


def main(install, name, game='bg2'):
    gtype, gpath, extra = GAMES[game]
    d = os.path.join(CHECKOUT, 'build', 'seemyself', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    sub = GUI_DIR.get(game, 'bg2')
    for fn, text in (('Start.py', START), ('SeeSetup.py', SETUP % {'cre': 'charbase'})):
        with open(os.path.join(gs, sub, fn), 'w', newline='\n') as f:
            f.write(text)
    mod = os.path.join(d, 'mod')
    os.makedirs(mod)
    with open(os.path.join(mod, 'smsee.bcs'), 'w', newline='\n') as f:
        f.write(script(game))
    if game in START_AREA:
        area, x, y = START_AREA[game]
        with open(os.path.join(mod, 'startare.2da'), 'w', newline='\n') as f:
            f.write(f'2DA V1.0\nBADVAL\n VALUE\nSTART_AREA {area}\nSTART_XPOS {x}\nSTART_YPOS {y}\n')
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'test.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType={gtype}\nGamePath={gpath}\n{extra}GemRBPath={install}\nModPath={mod}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n'
                f'DebugMode={os.environ.get("SEE_DEBUG", 0)}\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsseemyself')
        time.sleep(int(os.environ.get('SEE_WAIT', '45')))
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS):
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
