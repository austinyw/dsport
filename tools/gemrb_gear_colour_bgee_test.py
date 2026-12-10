"""Run a GemRB build on the stock BG:EE install and screenshot a party member wearing gear overlays
(upstream-gear-palette-shift: CharAnimations::SetupColors coloured weapon, offhand and helmet parts
from the wrong stat byte).

usage: gemrb_gear_colour_bgee_test.py <gemrb install dir> <out name> [<BG:EE dir> [<gradient> [early]]]
The game folder is only read. A GUIScripts copy with its own bg2/Start.py (bgee uses the bg2 scripts)
skips the menus: a new game with KHALID (Player1, a recoloured 0x6xxx avatar, avatars.2da PALETTE 0),
who wears his own helmet (HELM01) and shield (SHLD03) and gets a long sword (SW1H01), wielded in slot 11;
the SHLD05 and HELM01 it also creates land in the backpack (slots 23, 24: the log's `slots` line), so
the drawn gear is SW1H01, SHLD03 and HELM01. Then the view centres on him. Two screenshots: with the CRE's colours, and after opcode 7
(Color:SetPalette) on the weapon, offhand and helmet bytes only (locations 0x10, 0x20, 0x30 + range,
gradient <grad>, decimal, default 13), as an item's equip effect sets them. With `early` the same
effects are also applied right after equipping, before the gear is first drawn (shot1 then shows them);
with `body` shot2 recolours the body bytes (location 0x00 + range) instead, as a control; with `base`
shot2 sets all four bytes of the base colour stats with GemRB.SetPlayerStat instead of opcode 7;
with `repoint` shot2 only nudges the base hair gradient (colour 6 byte 0) by one, which runs pcf_color
and rebuilds every part palette from the modified stats (shows which array shot1 was drawn from); with
`fxrepoint` the gear opcode 7 effects and then that nudge; with `fxplus` the gear effects and then
one more GemRB.ApplyEffect (`fxplusbody`: body bytes instead of gear) given as "<effect name>,<param1>,<param2>" in the 6th argument; with `spell` the actor casts the stock spell
<spell> (6th argument, default SPSD02: opcode 7 gradient 136 on body and gear bytes) on itself through
ReallyForceSpellRES (no helmet, so the hair shows); `spellrepoint` the same, then the nudge 1.5 s later. A spell written `<spell>@2` (e.g. SPWI105@2) is
cast at Khalid by a second party member, JAHEIR, as area spells skip their caster.
usage tail: ... <BG:EE dir> <gradient> <mode> [<spell>]
Output: build/gearbgee/<name>/run.log, shot1.png (CRE colours), shot2.png (gear colour effects).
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
    GemRB.SetNextScript("GearSetup")
'''

SETUP = '''import GemRB
def Log(msg):
    print("GEARTEST " + msg)
def Stats(tag):
    Log(tag + " colours " + " ".join("%08x" % (GemRB.GetPlayerStat(1, 208 + i) & 0xffffffff) for i in range(7)))
    Log(tag + " base colours " + " ".join("%08x" % (GemRB.GetPlayerStat(1, 208 + i, 1) & 0xffffffff) for i in range(7)))
def Shot2():
    Stats("recoloured")
    Log("shot2")
def ApplyGear():
    # opcode 7 on the gear bytes only: location 0x10 weapon, 0x20 offhand, 0x30 helmet, + colour range 0-6
    for loc in %%LOCS%%:
        for rng in range(7):
            GemRB.ApplyEffect(1, "Color:SetPalette", %%GRAD%%, loc + rng)
def Nudge():
    # change only the hair gradient (colour 6, byte 0) of the base stats: SetPlayerStat runs pcf_color,
    # which points the part palettes at the modified colour stats and rebuilds them all
    v = GemRB.GetPlayerStat(1, 214, 1) & 0xffffffff
    GemRB.SetPlayerStat(1, 214, (v & 0xffffff00) | ((v + 1) & 0xff))
def Recolour():
    mode = "%%MODE%%"
    if mode == "base":  # control: set the base colour stats (as the colour customisation does), all four bytes
        for i in range(7):
            GemRB.SetPlayerStat(1, 208 + i, %%GRAD%% * 0x01010101)
    elif mode == "repoint":  # no colour effect, only the hair nudge
        Nudge()
    elif mode.startswith("spell"):  # a stock spell with opcode 7, cast on itself through the action
        if %%BYOTHER%%:  # Player2 casts it at Player1 (area spells skip their caster)
            GemRB.ExecuteString('ReallyForceSpellRES("%%SPELL%%",Player1)', 2)
        else:
            GemRB.ExecuteString('ReallyForceSpellRES("%%SPELL%%",Myself)', 1)
        if mode == "spellrepoint":
            GemRB.SetTimer(Nudge, 1500, 0)
    else:
        ApplyGear()
        if mode == "fxrepoint":
            Nudge()
        elif mode.startswith("fxplus"):  # then one more effect, "<name>,<param1>,<param2>" in the spell argument
            name, p1, p2 = "%%SPELL%%".split(",")
            GemRB.ApplyEffect(1, name, int(p1, 0), int(p2, 0))
    GemRB.GamePause(0, 1)  # make sure the game runs, so the actor gets new frames
    GemRB.SetTimer(Shot2, 3000, 0)
def Shot1():
    Stats("cre")
    items = []
    for slot in range(40):
        it = GemRB.GetSlotItem(1, slot)
        if it:
            items.append("%d:%s%s" % (slot, it["ItemResRef"], "*" if it["Flags"] & 1 else ""))
    Log("slots " + " ".join(items) + " (* = identified flag, equipped weapon %d)" % GemRB.GetEquippedQuickSlot(1))
    Log("shot1")
    GemRB.SetTimer(Recolour, 4000, 0)
def Step1():
    import TextScreen  # the new game's chapter screen pauses the game; close it
    TextScreen.EndTextScreen()
    for res, typ in (("SW1H01", 256), ("SHLD05", 4), ("HELM01", 1))[:%%NGEAR%%]:
        slot = GemRB.GetSlots(1, typ, -1)[0]
        GemRB.CreateItem(1, res, slot, 1, 0, 0)
        Log("equipped %s in slot %d" % (res, slot))
    if %%EARLY%%:
        ApplyGear()  # before the first draw of the gear: the part palettes are made from these bytes
    GemRB.ExecuteString("MoveViewObject(Myself,INSTANT)", 1)
    GemRB.SetTimer(Shot1, 4000, 0)
def OnLoad():
    GemRB.CreatePlayer("KHALID", 1 | 0x8000)
    if %%BYOTHER%%:
        GemRB.CreatePlayer("JAHEIR", 2 | 0x8000)
    GemRB.EnterGame()
    GemRB.SetTimer(Step1, 3000, 0)
'''

KEYS = ('GEARTEST', 'Error', 'rror:')


def wait_for(logp, key, p, limit=90):
    end = time.time() + limit
    while time.time() < end and p.poll() is None:
        if key in open(logp, errors='replace').read():
            return True
        time.sleep(0.5)
    return False


def main(install, name, game=BGEE, grad='13', early='', spell='SPSD02'):
    d = os.path.join(CHECKOUT, 'build', 'gearbgee', name)
    shutil.rmtree(d, ignore_errors=True)
    gs = os.path.join(d, 'GUIScripts')
    shutil.copytree(os.path.join(install, 'GUIScripts'), gs)
    for fn, text in (('Start.py', START), ('GearSetup.py', SETUP.replace('%%GRAD%%', str(int(grad))).replace('%%EARLY%%', str(early == 'early'))
                                          .replace('%%MODE%%', early).replace('%%SPELL%%', spell.split('@')[0])
                                          .replace('%%BYOTHER%%', str(spell.endswith('@2')))
                                          .replace('%%NGEAR%%', '2' if early.startswith('spell') else '3')
                                          .replace('%%LOCS%%', '(0,)' if early in ('body', 'fxplusbody') else '(0x10, 0x20, 0x30)'))):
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
        p = H.HiddenProcess([os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg], install, log, 'dsgearbgee')
        try:
            for key, png in (('GEARTEST shot1', 'shot1.png'), ('GEARTEST shot2', 'shot2.png')):
                if not wait_for(logp, key, p):
                    print('timed out waiting for', key)
                    break
                time.sleep(0.5)
                hwnd = H.find_window(p.pid, p.desktop)
                print(png, H.screenshot(hwnd, os.path.join(d, png))[:2] if hwnd else 'no window')
        finally:
            p.kill()
            p.close()
    for line in open(logp, errors='replace'):
        if any(k in line for k in KEYS):
            print(line.rstrip())


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2], *sys.argv[3:])
