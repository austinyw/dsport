"""Run a GemRB build on the stock BG:EE install and screenshot a party member with a shield before and
after a ring is put on (upstream-equip-item-clears-shield: Inventory::EquipItem calls
UpdateShieldAnimation for every SLOT_EFFECT_ITEM item without an armour code, so a ring, amulet, belt,
boots, bracers or cloak with the blank code every stock one has clears the shield overlay).

usage: gemrb_ring_shield_bgee_test.py <gemrb install dir> <out name> [<BG:EE dir> [<item> [<slot type>]]]
The game folder is only read. A GUIScripts copy with its own bg2/Start.py (bgee uses the bg2 scripts)
skips the menus: a new game with KHALID (Player1), who gets a long sword (SW1H01) and a large shield
(SHLD05); shot1. Then <item> (default RING01) goes into the first slot of <slot type> (default 16,
ring); shot2. Each step logs the item's slot and the shield slot's item.
Output: build/ringshield/<name>/run.log, shot1.png (shield), shot2.png (shield + ring).
"""
import os
import shutil
import sys

import harness as H
from gemrb_gear_colour_bgee_test import BGEE, START, wait_for
from paths import CHECKOUT

SETUP = '''import GemRB
def Log(msg):
    print("RINGTEST " + msg)
def Give(res, typ):
    slot = GemRB.GetSlots(1, typ, -1)[0]
    GemRB.CreateItem(1, res, slot, 1, 0, 0)
    item = GemRB.GetSlotItem(1, slot)
    Log("put %s in slot %d: %s" % (res, slot, item and item["ItemResRef"]))
def Shot2():
    Log("shot2")
def Ring():
    Give("%%ITEM%%", %%TYPE%%)
    GemRB.SetTimer(Shot2, 2000, 0)
def Shot1():
    Log("shot1")
    GemRB.SetTimer(Ring, 3000, 0)
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    Give("SW1H01", 256)
    Give("SHLD05", 4)
    GemRB.ExecuteString("MoveViewObject(Myself,INSTANT)", 1)
    GemRB.SetTimer(Shot1, 4000, 0)
def OnLoad():
    GemRB.CreatePlayer("KHALID", 1 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''


def main(install, name, game=BGEE, item='RING01', typ='16'):
    d = os.path.join(CHECKOUT, 'build', 'ringshield', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    setup = SETUP.replace('%%ITEM%%', item).replace('%%TYPE%%', typ)
    for fn, text in (('Start.py', START.replace('GearSetup', 'RingSetup')), ('RingSetup.py', setup)):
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
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsringbgee')
        try:
            for key, png in (('RINGTEST shot1', 'shot1.png'), ('RINGTEST shot2', 'shot2.png')):
                if not wait_for(logp, key, p):
                    print('timed out waiting for', key)
                    break
                hwnd = H.find_window(p.pid, p.desktop)
                print(png, H.screenshot(hwnd, os.path.join(d, png))[:2] if hwnd else 'no window')
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if 'RINGTEST' in line or 'rror' in line:
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
