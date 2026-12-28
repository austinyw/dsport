"""The "Hide & Clay" interface art of both games (task ui-hide-and-clay): stitched-hide panels and buttons, smoked-clay
wells, and the icons of the menu and the action bar. Made for Game 3 (game-plans tools/ui_kit.py, Direction B).

write() is a Stage A step of both games, after the UI writers: it takes the place of the DS stone panels. Files:

  DSUS<k>, DSUSRR, DSUSRB, DSUSCBR .png   the window panel of any size (DSUIMix.Frame), RIM px of edge
  DSCONL, DSCONC, DSCONR .png             the bottom console: portraits | log | menu and actions (CONSOLE wide, 156 high)
  DSCLOCK.png, DSDLGWIN.png, DSUPFRM.png  the time strip, the dialog window, the portrait frame
  DSMN<key>.bam, DSACT<n>.bam             the console's menu and action buttons, each with its key written on it
  DSBTNS, DSBTNM, DSDLGBTN, DSSTBTN, BTNHOR .bam   text buttons (tools/btnfit.py cuts BTNHOR to the other sizes)
  DSSLOT, DSSCRL, INVSLOTB .bam           item slots and the scroll bar
  STOREWIN, DSOPTWIN, CGWIN, COLORWIN, DSPAUWIN (Esc menu), DSSAVWIN, AMNTWIN (split a stack), INVENWIN .png   whole windows
  DSLOOT.png                              the bone loot window with its stone recoloured to hide

Button BAMs have the frames up, pressed, selected, disabled, but DSDLGBTN and DSSTBTN (up, pressed, disabled).

The textures are art/ui-kit/darksun-b/hide.jpg and chronicle.jpg (a build input, buildstamp.INPUTS; shipped to players,
release/shipped_art.py). A checkout without them (the public source) gets plain grained leather and clay instead.
The keys on the buttons are Pillow's own font (Aileron, CC0), so every system draws the same.

usage: ui_kit.py <out dir>        the pieces that need no game file
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'art', 'ui-kit', 'darksun-b')
PLAIN = {'hide': (66, 45, 32), 'chronicle': (34, 24, 18)}      # the textures' mean colours, for a checkout without them

RIM = 24                      # DSUIMix.RIM: the edge pieces' width
BG_SIZES = ((400, 400), (1024, 768), (1600, 1200))             # DSUIMix.BG_SIZES
CONSOLE, CON_H = 1280, 156    # the bottom console; its parts' x ranges (DSPortraitColumn, DSDialogUI, DSMenuButtons)
CON_PARTS = (('dsconl', 0, 400), ('dsconc', 400, 886), ('dsconr', 886, 1280))
CLOCK = (200, 34)             # DSClock.W, H
DIALOG = (1072, 386)          # DSDialogUI.DLG_W, DLG_H
FRAME = 72                    # the portrait frame, opening 64 (DS1's faces at 2x; DS2's 72 px faces run under it)

GOLD = (248, 198, 92, 255)
BEVEL_HI = (188, 150, 104, 230)
BEVEL_LO = (16, 10, 7, 255)
STITCH_COL = (168, 134, 92, 185)
BONE_COL = (214, 194, 156, 245)

MENU_SIZE, ACTION_SIZE = (48, 48), (38, 62)
MENU = (('map', 'M'), ('journal', 'J'), ('inventory', 'I'), ('record', 'C'), ('spells', 'W'), ('psionics', 'S'),
        ('options', 'O'))     # DSMenuButtons.BUTTONS, their keys as in keymap.ini
MENU_BAM = {'map': 'DSMNMAP', 'journal': 'DSMNJRN', 'inventory': 'DSMNINV', 'record': 'DSMNREC', 'spells': 'DSMNSPL',
            'psionics': 'DSMNPSI', 'options': 'DSMNOPT'}
ACTIONS = ('talk', 'melee', 'missile', 'guard', 'psionics', 'sp1', 'sp2', 'sp3', 'stop')    # DSActionBar.BUTTONS 0-8

_textures = {}


def texture(name):
    """'hide' or 'chronicle' (the clay) as RGBA; plain grain in its mean colour when the file is missing."""
    if name not in _textures:
        path = os.path.join(KIT, name + '.jpg')
        if os.path.isfile(path):
            _textures[name] = Image.open(path).convert('RGBA')
        else:
            import numpy as np
            print(f'ui_kit: no {path}: plain {name}')
            grain = np.random.default_rng(1).integers(-6, 7, (512, 512, 1))
            _textures[name] = Image.fromarray(np.clip(np.array(PLAIN[name]) + grain, 0, 255).astype('uint8'),
                                              'RGB').convert('RGBA')
    return _textures[name]


def tiled(tex, w, h, bright=1.0):
    out = Image.new('RGBA', (w, h))
    for y in range(0, h, tex.height):
        for x in range(0, w, tex.width):
            out.paste(tex, (x, y))
    return out if bright == 1.0 else ImageEnhance.Brightness(out).enhance(bright)


def panel(canvas, box, bright=0.94, top=True, bottom=True, left=True, right=True,
          stitches=True, clasps=True):
    """Draw a hide panel into `box`: bevelled edge, sinew stitches along it, a bone clasp in each corner."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    canvas.paste(tiled(texture('hide'), w, h, bright), (x1, y1))
    lines = Image.new('RGBA', canvas.size)    # laid over at the end: drawn on the canvas, their alpha would be a hole in it
    d = ImageDraw.Draw(lines)
    if top:
        d.line([(x1, y1), (x2 - 1, y1)], fill=(12, 8, 6, 255), width=1)
        d.line([(x1 + (1 if left else 0), y1 + 1), (x2 - (2 if right else 1), y1 + 1)], fill=BEVEL_HI, width=2)
    if left:
        d.line([(x1, y1), (x1, y2 - 1)], fill=(12, 8, 6, 255), width=1)
        d.line([(x1 + 1, y1 + (1 if top else 0)), (x1 + 1, y2 - (2 if bottom else 1))], fill=BEVEL_HI, width=2)
    if bottom:
        d.line([(x1, y2 - 1), (x2 - 1, y2 - 1)], fill=(12, 8, 6, 255), width=1)
        d.line([(x1 + (1 if left else 0), y2 - 2), (x2 - (2 if right else 1), y2 - 2)], fill=BEVEL_LO, width=2)
    if right:
        d.line([(x2 - 1, y1), (x2 - 1, y2 - 1)], fill=(12, 8, 6, 255), width=1)
        d.line([(x2 - 2, y1 + (1 if top else 0)), (x2 - 2, y2 - (2 if bottom else 1))], fill=BEVEL_LO, width=2)
    if stitches and w > 24 and h > 24:
        if top:
            for sx in range(x1 + 12, x2 - 12, 14):
                d.line([(sx, y1 + 5), (sx + 6, y1 + 5)], fill=STITCH_COL, width=1)
        if bottom:
            for sx in range(x1 + 12, x2 - 12, 14):
                d.line([(sx, y2 - 6), (sx + 6, y2 - 6)], fill=STITCH_COL, width=1)
        if left:
            for sy in range(y1 + 12, y2 - 12, 14):
                d.line([(x1 + 5, sy), (x1 + 5, sy + 6)], fill=STITCH_COL, width=1)
        if right:
            for sy in range(y1 + 12, y2 - 12, 14):
                d.line([(x2 - 6, sy), (x2 - 6, sy + 6)], fill=STITCH_COL, width=1)
    if clasps and w > 30 and h > 30:
        pts = []
        if top and left:
            pts.append((x1 + 6, y1 + 6))
        if top and right:
            pts.append((x2 - 7, y1 + 6))
        if bottom and left:
            pts.append((x1 + 6, y2 - 7))
        if bottom and right:
            pts.append((x2 - 7, y2 - 7))
        for rx, ry in pts:
            d.rectangle([rx - 3, ry - 3, rx + 3, ry + 3], fill=BONE_COL, outline=(40, 24, 15, 255))
    canvas.alpha_composite(lines)


def well(canvas, box, bright=0.88, rim=(146, 112, 76, 210)):
    """Draw a sunken clay well into `box`."""
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    canvas.paste(tiled(texture('chronicle'), w, h, bright), (x1, y1))
    lines = Image.new('RGBA', canvas.size)
    d = ImageDraw.Draw(lines)
    d.line([(x1, y1), (x2 - 1, y1)], fill=(8, 6, 5, 255), width=2)
    d.line([(x1, y1), (x1, y2 - 1)], fill=(8, 6, 5, 255), width=2)
    d.line([(x1 + 1, y2 - 1), (x2 - 1, y2 - 1)], fill=rim, width=1)
    d.line([(x2 - 1, y1 + 1), (x2 - 1, y2 - 1)], fill=rim, width=1)
    d.rectangle([x1 + 2, y1 + 2, x2 - 3, y2 - 3], outline=(10, 8, 6, 120), width=1)
    canvas.alpha_composite(lines)


def glyph(canvas, cx, cy, kind, color=(234, 208, 168, 255), size=12):
    """Draw the icon `kind`, 2 x `size` px, centred on (cx, cy)."""
    s = 4
    dim = size * s * 2
    img = Image.new('RGBA', (dim, dim), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, 'RGBA')
    m = dim // 2
    r = int(size * s * 0.72)
    w = max(2, int(s * 1.4))
    sh = (12, 8, 6, 180)

    def shape(ox, oy, col):
        x, y = m + ox, m + oy
        if kind == 'map':
            d.rectangle([x - r, y - int(r * 0.7), x + r, y + int(r * 0.7)], outline=col, width=w)
            d.line([(x - int(r * 0.35), y - int(r * 0.7)), (x - int(r * 0.35), y + int(r * 0.7))], fill=col, width=w)
            d.line([(x + int(r * 0.35), y - int(r * 0.7)), (x + int(r * 0.35), y + int(r * 0.7))], fill=col, width=w)
            d.ellipse([x - int(r * 0.2), y - int(r * 0.2), x + int(r * 0.2), y + int(r * 0.2)], fill=col)
        elif kind == 'journal':
            d.rectangle([x - int(r * 0.75), y - r, x + int(r * 0.8), y + r], outline=col, width=w)
            d.line([(x - int(r * 0.4), y - r), (x - int(r * 0.4), y + r)], fill=col, width=w)
            for ly in (-int(r * 0.4), 0, int(r * 0.4)):
                d.line([(x - int(r * 0.15), y + ly), (x + int(r * 0.55), y + ly)], fill=col, width=w)
        elif kind == 'inventory':
            d.rounded_rectangle([x - int(r * 0.85), y - int(r * 0.45), x + int(r * 0.85), y + r], radius=s * 3, outline=col, width=w)
            d.arc([x - int(r * 0.55), y - r, x + int(r * 0.55), y - int(r * 0.1)], 180, 360, fill=col, width=w)
            d.rectangle([x - int(r * 0.22), y - int(r * 0.05), x + int(r * 0.22), y + int(r * 0.35)], fill=col)
        elif kind == 'record':
            d.ellipse([x - int(r * 0.42), y - r, x + int(r * 0.42), y - int(r * 0.15)], outline=col, width=w)
            d.arc([x - int(r * 0.85), y - int(r * 0.05), x + int(r * 0.85), y + int(r * 1.25)], 180, 360, fill=col, width=w)
            d.line([(x - int(r * 0.85), y + int(r * 0.6)), (x + int(r * 0.85), y + int(r * 0.6))], fill=col, width=w)
        elif kind == 'spells':
            d.ellipse([x - int(r * 0.42), y - int(r * 0.42), x + int(r * 0.42), y + int(r * 0.42)], outline=col, width=w)
            for a in range(0, 360, 45):
                rad = math.radians(a)
                d.line([(x + math.cos(rad) * r * 0.55, y + math.sin(rad) * r * 0.55),
                        (x + math.cos(rad) * r * 1.05, y + math.sin(rad) * r * 1.05)], fill=col, width=w)
        elif kind == 'psionics':
            pts = [(x - r, y), (x, y - int(r * 0.62)), (x + r, y), (x, y + int(r * 0.62))]
            d.polygon(pts, outline=col, width=w)
            d.ellipse([x - int(r * 0.32), y - int(r * 0.32), x + int(r * 0.32), y + int(r * 0.32)], fill=col)
        elif kind == 'options':
            d.ellipse([x - int(r * 0.55), y - int(r * 0.55), x + int(r * 0.55), y + int(r * 0.55)], outline=col, width=w)
            for a in range(0, 360, 60):
                rad = math.radians(a)
                d.line([(x + math.cos(rad) * r * 0.55, y + math.sin(rad) * r * 0.55),
                        (x + math.cos(rad) * r * 0.98, y + math.sin(rad) * r * 0.98)], fill=col, width=w + 2)
        elif kind == 'talk':
            d.rounded_rectangle([x - int(r * 0.85), y - int(r * 0.75), x + int(r * 0.85), y + int(r * 0.35)], radius=s * 3, outline=col, width=w)
            d.polygon([(x - int(r * 0.3), y + int(r * 0.35)), (x - int(r * 0.6), y + int(r * 0.85)), (x + int(r * 0.1), y + int(r * 0.35))], fill=col)
        elif kind == 'melee':
            d.line([(x - int(r * 0.75), y + int(r * 0.75)), (x + int(r * 0.8), y - int(r * 0.8))], fill=col, width=w + 2)
            d.line([(x - int(r * 0.65), y + int(r * 0.15)), (x - int(r * 0.15), y + int(r * 0.65))], fill=col, width=w + 1)
        elif kind == 'missile':
            d.arc([x - int(r * 0.8), y - int(r * 0.9), x + int(r * 0.5), y + int(r * 0.9)], -75, 75, fill=col, width=w)
            d.line([(x - int(r * 0.75), y), (x + int(r * 0.9), y)], fill=col, width=w)
            d.polygon([(x + r, y), (x + int(r * 0.55), y - int(r * 0.28)), (x + int(r * 0.55), y + int(r * 0.28))], fill=col)
        elif kind == 'guard':
            pts = [(x, y - r), (x + int(r * 0.8), y - int(r * 0.55)), (x + int(r * 0.68), y + int(r * 0.35)),
                   (x, y + r), (x - int(r * 0.68), y + int(r * 0.35)), (x - int(r * 0.8), y - int(r * 0.55))]
            d.polygon(pts, outline=col, width=w)
            d.line([(x, y - r), (x, y + r)], fill=col, width=w)
        elif kind == 'stop':
            pts = [(x - int(r * 0.4), y - r), (x + int(r * 0.4), y - r), (x + r, y - int(r * 0.4)), (x + r, y + int(r * 0.4)),
                   (x + int(r * 0.4), y + r), (x - int(r * 0.4), y + r), (x - r, y + int(r * 0.4)), (x - r, y - int(r * 0.4))]
            d.polygon(pts, outline=col, width=w)
            d.line([(x - int(r * 0.45), y - int(r * 0.45)), (x + int(r * 0.45), y + int(r * 0.45))], fill=col, width=w)
            d.line([(x + int(r * 0.45), y - int(r * 0.45)), (x - int(r * 0.45), y + int(r * 0.45))], fill=col, width=w)
        elif kind == 'sp1':
            d.polygon([(x, y - r), (x + int(r * 0.7), y + int(r * 0.75)), (x - int(r * 0.7), y + int(r * 0.75))], outline=col, width=w)
            d.ellipse([x - int(r * 0.2), y + int(r * 0.05), x + int(r * 0.2), y + int(r * 0.45)], fill=col)
        elif kind == 'sp2':
            d.ellipse([x - int(r * 0.75), y - int(r * 0.75), x + int(r * 0.75), y + int(r * 0.75)], outline=col, width=w)
            d.polygon([(x, y - int(r * 0.5)), (x + int(r * 0.45), y), (x, y + int(r * 0.5)), (x - int(r * 0.45), y)], fill=col)
        elif kind == 'sp3':
            d.line([(x + int(r * 0.35), y - r), (x - int(r * 0.35), y), (x + int(r * 0.25), y), (x - int(r * 0.35), y + r)], fill=col, width=w + 1)

    shape(s, s, sh)
    shape(0, 0, color)
    small = img.resize((size * 2, size * 2), Image.LANCZOS)
    canvas.alpha_composite(small, (cx - size, cy - size))


def window(w, h, bright=0.92, stitches=True):
    im = Image.new('RGBA', (w, h))
    panel(im, (0, 0, w, h), bright=bright, stitches=stitches)
    return im


def button_face(w, h):
    im = Image.new('RGBA', (w, h))
    panel(im, (0, 0, w, h), bright=0.98, stitches=False, clasps=False)
    return im


def button_frames(w, h):
    """-> [up, pressed, selected, disabled] of a hide text button."""
    from storeui import _disabled, _pressed
    up, sel = button_face(w, h), Image.new('RGBA', (w, h))
    panel(sel, (0, 0, w, h), bright=1.22, stitches=False, clasps=False)
    ImageDraw.Draw(sel).rectangle([0, 0, w - 1, h - 1], outline=GOLD, width=2)
    return [up, _pressed(up), sel, _disabled(up)]


def socket(w, h, bright=0.90, rim=(148, 114, 76, 220)):
    """A clay socket for an icon or an item; a GOLD rim is two pixels wide."""
    im = Image.new('RGBA', (w, h))
    well(im, (0, 0, w, h), bright=bright, rim=rim)
    if rim == GOLD:
        ImageDraw.Draw(im).rectangle([0, 0, w - 1, h - 1], outline=GOLD, width=2)
    return im


def icon_frames(w, h, kind, key):
    """-> [up, pressed, selected, disabled] of a console button: the icon `kind` with its key below."""
    from storeui import _disabled, _pressed
    font = ImageFont.load_default(10)

    def make(im, color):
        glyph(im, w // 2, int(h * 0.40), kind, color=color, size=12 if h < 54 else 13)
        ImageDraw.Draw(im).text((w // 2, h - 4), key, font=font, fill=(206, 176, 136, 255), anchor='mb')
        return im

    up = make(socket(w, h), (234, 208, 168, 245))
    sel = make(socket(w, h, 1.22, GOLD), (255, 226, 136, 255))
    return [up, _pressed(up), sel, _disabled(up)]


def scroll_frames(w):
    """The scroll bar in SCRLBAR1's order: up, up pressed, down, down pressed, slider, trough."""
    from storeui import _pressed
    up = button_face(w, w)
    ImageDraw.Draw(up).polygon([(w // 2, 6), (w - 6, w - 7), (5, w - 7)], fill=GOLD, outline=(60, 36, 16, 255))
    down = up.transpose(Image.FLIP_TOP_BOTTOM)
    slider = ImageEnhance.Brightness(button_face(w - 4, w)).enhance(1.5)
    trough = tiled(texture('chronicle'), w, 6, 0.8)
    d = ImageDraw.Draw(trough)
    d.line([(0, 0), (0, 5)], fill=(8, 6, 5, 255))
    d.line([(w - 1, 0), (w - 1, 5)], fill=(110, 84, 58, 255))
    return [up, _pressed(up), down, _pressed(down), slider, trough]


STONE_BLUE = 0.85       # stone has at least this share of its plate's own blue / red (DS1 1.0, DS2 0.9; bones 0.4-0.75)


def hide_for_stone(im):
    """`im` (the loot window: two bone frames side by side, each round a stone plate) with the plates in the
    hide's colours. A plate is the stone-coloured area round its frame's middle, with the specks inside it."""
    import numpy as np
    im = im.convert('RGBA')
    a = np.array(im).astype(float)
    r, g, b, alpha = (a[..., i] for i in range(4))
    w, h = im.size
    ratio = b / np.maximum(r, 1)
    blue = STONE_BLUE * np.median(ratio[h // 4:h * 3 // 4, w // 8:w * 3 // 8])      # the middle of the left plate
    mask = Image.new('L', (w + 2, h + 2), 0)              # one empty pixel all round, for the fill from outside
    mask.paste(Image.fromarray(np.where((alpha > 0) & (ratio >= blue), 1, 0).astype('uint8')), (1, 1))
    for x in (w // 4, w * 3 // 4):
        ImageDraw.floodfill(mask, (x, h // 2), 2)
    plate = mask.point(lambda v: 255 if v == 2 else 0)
    ImageDraw.floodfill(plate, (0, 0), 128)               # the bones and the outside; what stays 0 is a speck
    stone = np.array(plate)[1:-1, 1:-1] != 128
    light = (r + g + b) / 3
    for i, k in enumerate((0.56, 0.41, 0.30)):
        a[..., i] = np.where(stone, np.clip(light * k, 0, 255), a[..., i])
    return Image.fromarray(a.astype('uint8'), 'RGBA')


def store_window():
    import storeui
    im = window(storeui.W, storeui.H)
    for box in storeui.pane_boxes():
        well(im, box)
    x, y, w, h = storeui.TITLE_BOX
    well(im, (x, y, x + w, y + h))
    return im


def options_window():
    import optionsui as o
    im = window(o.W, o.H)
    for i in range(o.ROWS):
        y = o.row_y(i)
        well(im, (o.NAME_X - 10, y - 2, o.BTN_X + o.BTN_W + 5, y + o.ROW_H + 2))
    x, y, w, h = o.CAPTION
    well(im, (x, y, x + w, y + h), bright=0.7)
    return im


def inventory_window():
    """GUIINV.chu's window (the demo's, 800x600), a well under each group of its controls."""
    im = window(800, 600)
    for box in ((12, 12, 236, 62), (12, 68, 236, 428), (242, 12, 558, 428), (564, 12, 788, 280), (598, 286, 788, 428),
                (12, 434, 788, 588)):                     # name; pack; figure and worn items; AC, HP; portrait; ground
        well(im, box, bright=0.85)
    glyph(im, 738, 184, 'guard', color=(228, 196, 134, 235), size=14)                 # the armour class
    d = ImageDraw.Draw(im)                                                            # hit points: a drop of blood
    d.polygon([(738, 226), (750, 244), (738, 260), (726, 244)], fill=(196, 64, 48, 255))
    d.ellipse([726, 238, 750, 260], fill=(196, 64, 48, 255))
    return im


def pieces():
    """-> ({name: picture}, {name: BAM frames}) of everything that needs no game file."""
    import savenameui, storeui
    from chargenui import H as CG_H, W as CG_W
    png, bam = {}, {}
    # one panel, cut so that DSUIMix.Frame's parts line up at any window size
    bw, bh = BG_SIZES[-1]
    big = window(bw + RIM, bh + RIM)
    for k, (w, h) in enumerate(BG_SIZES):
        png[f'dsus{k}'] = big.crop((0, 0, w, h))
    png['dsusrr'] = big.crop((bw, 0, bw + RIM, bh))
    png['dsusrb'] = big.crop((0, bh, bw, bh + RIM))
    png['dsuscbr'] = big.crop((bw, bh, bw + RIM, bh + RIM))

    console = window(CONSOLE, CON_H, bright=0.94)
    well(console, (404, 36, 878, 144), bright=0.90)       # the log
    for name, x0, x1 in CON_PARTS:
        png[name] = console.crop((x0, 0, x1, CON_H))
    png['dsclock'] = Image.new('RGBA', CLOCK)
    panel(png['dsclock'], (0, 0) + CLOCK, bright=0.92, stitches=False, clasps=False)
    png['dsdlgwin'] = window(*DIALOG, bright=0.94)
    well(png['dsdlgwin'], (22, 20, 1050, 364), bright=0.92, rim=(158, 120, 80, 210))
    f = FRAME
    png['dsupfrm'] = Image.new('RGBA', (f, f), (0, 0, 0, 0))
    d = ImageDraw.Draw(png['dsupfrm'])
    d.rectangle([0, 0, f - 1, f - 1], outline=(18, 12, 8, 255))
    d.rectangle([1, 1, f - 2, f - 2], outline=(168, 130, 88, 255), width=2)
    d.rectangle([3, 3, f - 4, f - 4], outline=(24, 16, 11, 255))

    for name, size in (('dsbtns', (86, 24)), ('dsbtnm', (128, 30)), ('btnhor', (231, 50))):
        bam[name] = button_frames(*size)
    for name, size in (('dsdlgbtn', (196, 44)), ('dsstbtn', (storeui.BTN_W, storeui.BTN_H))):
        up, down, _sel, dis = button_frames(*size)
        bam[name] = [up, down, dis]
    for kind, key in MENU:
        bam[MENU_BAM[kind].lower()] = icon_frames(*MENU_SIZE, kind, key)
    for i, kind in enumerate(ACTIONS):
        bam[f'dsact{i}'] = icon_frames(*ACTION_SIZE, kind, f'F{i + 1}')
    s = storeui.SLOT_W
    bam['dsslot'] = [socket(s, s), socket(s, s, 1.1, GOLD)]
    bam['invslotb'] = [socket(s, s, 0.6), socket(s, s), socket(s, s, 1.1, GOLD)]      # the demo's order, cycle below
    bam['dsscrl'] = scroll_frames(storeui.SCRL_W)

    png['storewin'] = store_window()
    png['dsoptwin'] = options_window()
    png['invenwin'] = inventory_window()
    png['cgwin'] = window(CG_W, CG_H)
    png['colorwin'] = window(203, 265, stitches=False)
    png['dspauwin'] = window(203, 238, stitches=False)      # DSPauseMenu: GUIINV window 9 is only 238 high
    png['amntwin'] = window(280, 140)
    png['dssavwin'] = window(savenameui.W, savenameui.H)
    x, y, w, h = savenameui.FIELD
    well(png['dssavwin'], (x, y, x + w, y + h), bright=0.7)
    return png, bam


CYCLES = {'invslotb': [[1, 2, 2, 0]]}


def write(out_dir):
    """Write the kit into out_dir, and recolour the loot window dialogui wrote there; -> the number of files."""
    from storeui import _write_bam
    png, bam = pieces()
    for name, im in png.items():
        im.save(os.path.join(out_dir, name + '.png'))
    for name, frames in bam.items():
        _write_bam(os.path.join(out_dir, name + '.bam'), frames, CYCLES.get(name))
    loot = os.path.join(out_dir, 'dsloot.png')
    if os.path.exists(loot):
        with Image.open(loot) as im:
            im = hide_for_stone(im)
        im.save(loot)
    return len(png) + len(bam)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    os.makedirs(sys.argv[1], exist_ok=True)
    print(write(sys.argv[1]), 'files ->', sys.argv[1])
