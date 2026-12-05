"""Run a GemRB build on the stock BG:EE install up to Kryll meeting Dorn; print the lines that show
whether DORNJ.dlg state 10 is chosen. That state's trigger list (shipped, compiled from text by
DLGImporter) is
  Exists("KRYLL") AreaCheck("AR5500") !Dead("KRYLL") Allegiance("KRYLL",NEUTRAL)
  NextTriggerObject("KRYLL") Detect([PC])
(WeiDU's TriggerOverride compiles to this.)

usage: gemrb_nto_bgee_test.py <gemrb install dir> <out name> [<BG:EE dir>]
The game folder is only read. A GUIScripts copy with its own bg2/Start.py (bgee uses the bg2
scripts) skips the menus: a new game with IMOEN (Player1) and DORN (Player2), both EA PC as party
members are, moved to AR5500, where Player1 creates KRYLL. From there it is the shipped game:
KRYLL.bcs sees the party, starts a cutscene, and Dorn starts DORNJ with StartDialogOverride.
Without NextTriggerObject in dialog triggers: "Unhandled trigger code ... nexttriggerobject" and
"Could not find a proper state". With it: Detect runs with Sender KRYLL, the dialog window
(GUIW10) opens and plays DN51, the sound of state 10's text (strref 28416).
Output: build/ntobgee/<name>/run.log
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

BGEE = r"C:\Steam\steamapps\common\Baldur's Gate Enhanced Edition"

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("NtoSetup")
'''

SETUP = '''import GemRB
def Log(msg):
    print("NTOTEST " + msg)
def Step2():
    GemRB.GameSelectPC(0, 1)
    GemRB.MoveToArea("AR5500")  # make it the current area too
    GemRB.ExecuteString('CreateCreature("KRYLL",[3100.2200],0)', 1)
    Log("kryll created")
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    for slot in (1, 2):
        # party members are EA PC in a real game, which [PC] matches; CreatePlayer keeps the CRE's
        GemRB.ExecuteString('ChangeEnemyAlly(Myself,PC)', slot)
        GemRB.ExecuteString('LeaveAreaLUA("AR5500","",[30%d0.2250],0)' % slot, slot)
    Log("moved")
    GemRB.SetTimer(Step2, 4000, 0)
def OnLoad():
    GemRB.CreatePlayer("IMOEN", 1 | 0x8000)
    GemRB.CreatePlayer("DORN", 2 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('NTOTEST', 'Unhandled trigger', 'detect(o:object*) (Sender: KRYLL', 'proper state', 'GUIW10',
        "'DN51", 'Action: 120 ', 'Action: 293 ')


def main(install, name, game=BGEE):
    d = os.path.join(CHECKOUT, 'build', 'ntobgee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('NtoSetup.py', SETUP)):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'bgee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=bgee\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n'
                f'DebugMode=24\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsntobgee')
        time.sleep(int(os.environ.get('NTO_WAIT', '30')))
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS) and 'synonym' not in line:
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
