"""Run a GemRB build on the stock BG2:EE install with the shipped creature UDPRINCE (Kuo-toa Prince,
class CLERIC_THIEF, CRE flags 0x1f8: every MC_WAS_* bit set) in the party, then open its record
sheet and its inventory as the Records and Inventory buttons do. GUICommon.IsDualClassedDetailed finds
no classes.2da row whose MC_WAS_ID is 0x1f8; upstream (before upstream-dualclass-lookup-guards) passes
the None on to GetRowName and the window raises, the fix logs "Invalid dualclass combination".

usage: gemrb_dualclass_bg2ee_test.py <gemrb install dir> <out name> [<GUICommon.py to use>] [<BG2:EE dir>]
The game folder is only read. Output: build/dualbg2ee/<name>/run.log
"""
import os
import shutil
import subprocess
import sys
import time

import harness as H
from paths import CHECKOUT

BG2EE = r"E:\SteamLibrary\steamapps\common\Baldur's Gate II Enhanced Edition"

START = '''import GemRB
def OnLoad():
    GemRB.LoadGame(None)
    GemRB.SetNextScript("DualSetup")
'''

SETUP = '''import GemRB
def Log(msg):
    print("DUALTEST " + msg)
def Step3():
    import GUIINV
    GUIINV.OpenInventoryWindow()
    Log("inventory opened")
def Step2():
    import GUIREC
    GUIREC.OpenRecordsWindow()
    Log("records opened")
    GemRB.SetTimer(Step3, 3000, 0)
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    GemRB.GameSelectPC(1, 1)
    Log("flags %#x" % GemRB.GetPlayerStat(1, 215))  # IE_MC_FLAGS
    GemRB.SetTimer(Step2, 2000, 0)
def OnLoad():
    GemRB.CreatePlayer("UDPRINCE", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('DUALTEST', 'Traceback', 'Error', 'rror:', 'Invalid dualclass', 'IsDualClassed', 'line ')


def main(install, name, guicommon=None, game=BG2EE):
    d = os.path.join(CHECKOUT, 'build', 'dualbg2ee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    if guicommon:
        shutil.copy(guicommon, os.path.join(gs, 'GUICommon.py'))
    for fn, text in (('Start.py', START), ('DualSetup.py', SETUP)):
        with open(os.path.join(gs, 'bg2', fn), 'w', newline='\n') as f:
            f.write(text)
    os.makedirs(os.path.join(d, 'cache'))
    cfg = os.path.join(d, 'bg2ee.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=bg2ee\nGamePath={game}\nGameLanguagePath=lang\\en_US\nGemRBPath={install}\n'
                f'PluginsPath={install}\\plugins\nGUIScriptsPath={d}\nCachePath={d}\\cache\nSavePath={d}\n'
                f'Width=800\nHeight=600\nBpp=32\nFullscreen=0\nSkipIntroVideos=1\nAudioDriver=none\n')
    logp = os.path.join(d, 'run.log')
    with open(logp, 'w') as log:
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsdualbg2ee')
        time.sleep(int(os.environ.get('DUAL_WAIT', '25')))
        p.kill() if hasattr(p, 'kill') else subprocess.run(['taskkill', '/F', '/PID', str(p.pid)], capture_output=True)
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS):
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
