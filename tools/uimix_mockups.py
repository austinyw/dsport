"""In-game screen mockups mixing DS1 and BG2 (task ui-mix-layout): three full-screen layouts at 1920x1080,
built from DS1's own art (RESOURCE.GFF panels, icons and font, GPLDATA.GFF portraits) with Pillow.

  A  BG2 columns: menu column left, portrait column right, message log + action bar along the bottom.
  B  DS1 open screen: the play area fills the screen, as in DS1; DS1's menu button top left, floating
     portraits, a floating action bar, a small message log and DS1's combat status box.
  C  Bottom console: one stone console holds menu buttons, log, action bar and portraits (BG1/IWD style).

The play area is the user's DOSBox capture of the arena (ref/captures/ds1-gog-2026-12-04/dsun_022.png,
not committed) at 3x, the scale the port draws areas at, with DS1's own menu button and the PC painted
out and the PC put back once. Art is scaled 3x like the dialog panel (dialogui.SCALE), icons sit in
DS1's 34x34 slot box at 2x, text uses DS1's font at 2x (fonts.SCALE).

Usage: uimix_mockups.py [out dir]   (default build/ui-mix/; DS1 from paths.DS1_DATA)
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dialogui, dsimg, fonts, paths

W, H = 1920, 1080
K = 3                                   # art scale (dialogui.SCALE)
CAPTURE = os.path.join(paths.REF, 'captures', 'ds1-gog-2026-12-04', 'dsun_022.png')
SLOT, MENU_BTN = 11100, 10108           # ICON: the 34x34 slot box; the DS1 menu button (top left in play)
FRAMED = 10000                          # ICONs from here on carry their own stone button frame (16x16)
PORT_FRAME = 12000                      # BMP 48x47 portrait frame (DS1 inventory)
# ICON ids, read off the art (6002/6004/6006/6008/6009 are red-crossed "cannot" variants, not used):
# action bar: 6001 select/move, 10111 look/talk, 6003 melee, 6005 missile, 3044-3047 the four elemental
# sphere icons as quick-spell slots, 10112 combat, 6010 wait (hourglass)
ACTIONS = (6001, 10111, 6003, 6005, 3044, 3045, 3046, 3047, 10112, 6010)
# menu (BG2's left column, in its order): 10105 map, 11105 journal (book), 11102 inventory (bag),
# 10100 character record, 11103 spells, 11104 psionics, 10103 options (sliders), 10102 save (disk)
MENUS = (10105, 11105, 11102, 10100, 11103, 11104, 10103, 10102)
PARTY = ((2, 'Gerakis', '54/54'), (9, "K'Ratchek", '15/19'), (14, 'Cermak', '45/45'), (21, 'Cilla', '15/15'))
LOG = ('Welcome to the arena of Draj.',
       'Gerakis hits the rampager for 8 points of damage.',
       "K'Ratchek casts a psionic power: Ego Whip.",
       'The rampager misses Cermak.')
ORANGE, YELLOW, WHITE = (255, 166, 0), (231, 235, 24), (240, 240, 240)


class Art:
    """DS1 pieces, decoded once."""

    def __init__(self, game_dir):
        from PIL import Image
        self.Image = Image
        self.res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
        self.gpl = GFF(game_file(game_dir, 'GPLDATA.GFF'))
        self.pal = dsimg.palette(self.res.get('PAL ', 1000))
        self.face_pal = dsimg.palette(self.gpl.get('PAL ', 1))
        self.panel = dialogui.panel_art(game_dir)
        self.font_h, self.glyphs = fonts.glyphs(self.res.get('FONT', 100))

    def up(self, im, k=K):
        return im.resize((im.width * k, im.height * k), self.Image.NEAREST)

    def chunk(self, kind, n, gff=None, pal=None):
        """-> RGBA image of chunk `kind` `n`; RLE frames are stored bottom-up, so they are flipped."""
        f = dsimg.decode((gff or self.res).get(kind, n))
        if f.kind == 'RLE':
            f = dsimg.flipped(f)
        return f.to_image(pal or self.pal).convert('RGBA')

    def stone(self, w, h):
        """A w x h DS stone panel with its rim (the dialog panel, nine-sliced)."""
        return dialogui.nine_slice(self.panel, w, h)

    def slot(self, icon, size=68):
        """A size x size button: a FRAMED icon scaled to fill it, else DS1's slot box with `icon` at 3x
        (2x below size 60) in its middle."""
        if icon >= FRAMED:
            return self.chunk('ICON', icon).resize((size, size), self.Image.NEAREST)
        out = self.chunk('ICON', SLOT).resize((size, size), self.Image.NEAREST)
        ic = self.up(self.chunk('ICON', icon), K if size >= 60 else 2)
        out.alpha_composite(ic, ((size - ic.width) // 2, (size - ic.height) // 2))
        return out

    def text(self, s, colour, k=2):
        """-> RGBA image of `s` in DS1's font, ink `colour`, at k x."""
        import numpy as np
        gs = [self.glyphs.get(ord(c)) for c in s]
        gs = [g for g in gs if g is not None]
        w = sum(g.shape[1] for g in gs) or 1
        px = np.zeros((self.font_h, w, 4), np.uint8)
        x = 0
        for g in gs:
            gw = g.shape[1]
            px[:, x:x + gw][g == 1] = (*colour, 255)
            px[:, x:x + gw][g == 2] = (56, 56, 84, 255)
            x += gw
        return self.up(self.Image.fromarray(px, 'RGBA'), k)

    def portrait(self, face, hp):
        """Portrait frame at 2x with the GPLDATA PORT face at 2x and the HP line under it."""
        fr = self.up(self.chunk('BMP ', PORT_FRAME), 2)
        f = dsimg.flipped(dsimg.decode(self.gpl.get('PORT', face)))
        fi = self.up(f.to_image(self.face_pal, transparent=None).convert('RGBA'), 2)
        fr.alpha_composite(fi, ((fr.width - fi.width) // 2, (fr.height - fi.height) // 2))
        t = self.text(f'{hp} Okay', YELLOW)
        out = self.Image.new('RGBA', (max(fr.width, t.width), fr.height + t.height + 4), (0, 0, 0, 0))
        out.alpha_composite(fr, ((out.width - fr.width) // 2, 0))
        out.alpha_composite(t, ((out.width - t.width) // 2, fr.height + 4))
        return out


def backdrop(art):
    """The play area from the arena capture at 3x: a clean sand patch tiled over the screen, the bone
    fence band laid across twice (the mouse pointer painted out), the PC once above it. Capture boxes
    are in its 320x200 pixels; DS1's menu button, the top strip and the right-hand fence are left out."""
    Image = art.Image
    if not os.path.exists(CAPTURE):
        sys.exit(f'uimix_mockups: no capture {CAPTURE} (see .okf/reference/ds1-captures.md)')
    cap = Image.open(CAPTURE).convert('RGBA')
    sand = art.up(cap.crop((40, 30, 150, 100)))
    fence = cap.crop((0, 105, 296, 172))
    fence.paste(cap.crop((145, 116, 155, 132)), (130, 11))      # the mouse pointer
    fence.paste(cap.crop((115, 105, 155, 119)), (158, 0))       # the PC's legs
    fence = art.up(fence)
    out = Image.new('RGBA', (W, H))
    for y in range(0, H, sand.height):
        for x in range(0, W, sand.width):
            out.paste(sand, (x, y))
    for x in (0, fence.width):
        out.paste(fence, (x, 520))
    out.alpha_composite(art.up(cap.crop((160, 76, 190, 118))), (W // 2 + 40, 400))
    return out


def column(art, w, h, items, gap=10, top=16):
    """A stone column w x h with `items` (images) stacked and centred from `top`."""
    out = art.stone(w, h)
    y = top
    for im in items:
        out.alpha_composite(im, ((w - im.width) // 2, y))
        y += im.height + gap
    return out


def row(art, items, gap=8):
    """`items` side by side on a transparent strip."""
    w = sum(i.width for i in items) + gap * (len(items) - 1)
    out = art.Image.new('RGBA', (w, max(i.height for i in items)), (0, 0, 0, 0))
    x = 0
    for im in items:
        out.alpha_composite(im, (x, 0))
        x += im.width + gap
    return out


def log(art, w, h, lines=LOG):
    out = art.stone(w, h)
    y = 30
    for s in lines:
        if y + 2 * art.font_h > h - 24:
            break
        out.alpha_composite(art.text(s, ORANGE), (36, y))
        y += 2 * art.font_h + 10
    return out


def mockup_a(art):
    """BG2 columns: menu column left, portraits right, log + action bar along the bottom."""
    scr = backdrop(art)
    bot = 230
    scr.alpha_composite(column(art, 120, H - bot, [art.slot(m) for m in MENUS]), (0, 0))
    scr.alpha_composite(column(art, 150, H - bot, [art.portrait(f, hp) for f, _, hp in PARTY], gap=18), (W - 150, 0))
    panel = art.stone(W, bot)
    panel.alpha_composite(log(art, 1180, bot - 24), (12, 12))
    bar = [row(art, [art.slot(a) for a in ACTIONS[:5]]), row(art, [art.slot(a) for a in ACTIONS[5:]])]
    x = 1180 + 12 + (W - 1192 - bar[0].width) // 2
    panel.alpha_composite(bar[0], (x, 34))
    panel.alpha_composite(bar[1], (x, 34 + 68 + 16))
    scr.alpha_composite(panel, (0, H - bot))
    return scr


def mockup_b(art):
    """DS1 open screen: full play area; menu button, floating portraits, action bar, log and status box."""
    scr = backdrop(art)
    scr.alpha_composite(art.up(art.chunk('ICON', MENU_BTN)), (12, 12))
    y = 80
    for f, _, hp in PARTY:
        p = art.portrait(f, hp)
        bg = art.stone(p.width + 24, p.height + 24)
        bg.alpha_composite(p, (12, 12))
        scr.alpha_composite(bg, (12, y))
        y += bg.height + 8
    bar = row(art, [art.slot(a) for a in ACTIONS])
    bp = art.stone(bar.width + 48, bar.height + 40)
    bp.alpha_composite(bar, (24, 20))
    scr.alpha_composite(log(art, 560, 160, LOG[1:]), (12, H - 172))
    scr.alpha_composite(bp, (max((W - bp.width) // 2, 12 + 560 + 24), H - bp.height - 12))
    status = art.stone(250, 130)
    for k, (s, c) in enumerate((('Gerakis', WHITE), ('Gladiator', WHITE), ('Okay', WHITE), ('Move: 9', YELLOW))):
        t = art.text(s, c)
        status.alpha_composite(t, ((250 - t.width) // 2, 14 + k * (t.height + 6)))
    scr.alpha_composite(status, (W - 262, 12))
    return scr


def mockup_c(art):
    """Bottom console: menu buttons, log, action bar and portraits in one stone console."""
    scr = backdrop(art)
    bot = 250
    panel = art.stone(W, bot)
    menus = [row(art, [art.slot(m, 52) for m in MENUS[:4]], 6), row(art, [art.slot(m, 52) for m in MENUS[4:]], 6)]
    panel.alpha_composite(menus[0], (24, 52))
    panel.alpha_composite(menus[1], (24, 52 + 52 + 12))
    lx = 24 + menus[0].width + 18
    panel.alpha_composite(log(art, 720, bot - 24), (lx, 12))
    bar = [row(art, [art.slot(a) for a in ACTIONS[:5]]), row(art, [art.slot(a) for a in ACTIONS[5:]])]
    bx = lx + 720 + 24
    panel.alpha_composite(bar[0], (bx, 40))
    panel.alpha_composite(bar[1], (bx, 40 + 68 + 16))
    ports = row(art, [art.portrait(f, hp) for f, _, hp in PARTY], 10)
    panel.alpha_composite(ports, (W - ports.width - 28, (bot - ports.height) // 2))
    scr.alpha_composite(panel, (0, H - bot))
    return scr


MOCKUPS = (('ui-mix-a-bg2-columns', mockup_a), ('ui-mix-b-ds1-open', mockup_b), ('ui-mix-c-bottom-console', mockup_c))


def main(out_dir, game_dir=paths.DS1_DATA):
    os.makedirs(out_dir, exist_ok=True)
    art = Art(game_dir)
    for name, make in MOCKUPS:
        path = os.path.join(out_dir, name + '.png')
        make(art).convert('RGB').save(path)
        print(path)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(paths.OUT, 'ui-mix'))
