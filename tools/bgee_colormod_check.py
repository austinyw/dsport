"""Upstream gear colour modification check on the stock BG:EE install (upstream-gear-colormod-index:
CharAnimations read a gear location's colour modification from the wrong ColorMods block).

usage: bgee_colormod_check.py <gemrb install dir> <out name> [<item> [<BG:EE dir>]]
Same setup as tools/gemrb_gear_colour_bgee_test.py (new game, KHALID, shield HELM01/SHLD05 slots), but
the weapon is the stock <item> (default BLUN11, whose own equip effects are opcode 8 glow pulses on
locations 0x10, 0x14 and 0x15) and no extra effect is applied: shot1 and shot2 (0.7 s apart, another
pulse phase) show what the item's equip effects do to the drawn weapon. crop.png puts the 240x240
centre (the actor, MoveViewObject) of both shots side by side, 2x.
Output: build/gearbgee/<name>/run.log, shot1.png, shot2.png, crop.png.
"""
import os
import sys

import gemrb_gear_colour_bgee_test as G
from paths import CHECKOUT


def crop(d):
    from PIL import Image
    shots = [Image.open(os.path.join(d, n)) for n in ('shot1.png', 'shot2.png') if os.path.exists(os.path.join(d, n))]
    if not shots:
        return
    parts = []
    for im in shots:
        w, h = im.size
        parts.append(im.crop((w // 2 - 120, h // 2 - 150, w // 2 + 120, h // 2 + 90)).resize((480, 480), Image.NEAREST))
    out = Image.new('RGB', (480 * len(parts), 480))
    for i, p in enumerate(parts):
        out.paste(p, (480 * i, 0))
    out.save(os.path.join(d, 'crop.png'))


def main(install, name, item='BLUN11', game=G.BGEE):
    setup = G.SETUP.replace('("SW1H01", 256)', f'("{item}", 256)')
    # no recolour step: shot2 is only a second look, 0.7 s later
    setup = setup.replace('def Recolour():\n', 'def Recolour():\n    GemRB.SetTimer(Shot2, 700, 0)\n    return\n', 1)
    assert setup != G.SETUP
    G.SETUP = setup
    G.main(install, name, game)
    crop(os.path.join(CHECKOUT, 'build', 'gearbgee', name))


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), *sys.argv[2:])
