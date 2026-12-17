"""Store window resources: gemrb/override/guistore.chu (committed) and the DS art (built) (task store-window).

GemRB opens a store with GUISTORE.OpenStoreWindow; darksun's DSStore.py (registered as GUISTORE by
Game.py) loads window 0 of GUISTORE.chu. The demo data has no store window, so the layout is written
here: a CHU V1 (layout as CHUImporter.cpp reads it) with BG2-style shopping controls (store stock on
the left, the selected character's items on the right, prices, buy/sell/done) and, under it, BG2's row of
service buttons (buy/sell, identify, healing, drinks, rooms...; DSStore shows those the STO offers).

Dark Sun look (task store-window-look): DS1 trades in its inventory screen (RESOURCE.GFF WIND 13500,
title "SELL", BUTN 13300-13304 DROP/SPLIT/MORE/SELL) drawn over BMP 13001, a 320x200 stone backdrop
with a ragged rim. `art()` (run by build_game.extract, Stage A; the art is the game's, so it is built,
not committed) writes into the build's override:
  storewin.png  the window background (GemRB reads PNG for MOS): BMP 13001 nine-sliced at scale 2, the
                list panes from the dialog panel stone (BMP 3007, as tools/dialogui.py), the title bar
                from BMP 10001 (stretched); BMP 13001's outermost ragged band is dark red (index 16) in PAL 1000
  dsstbtn.bam   the Buy/Sell/Done button: BMP 5016 (a 98x32 stone button) nine-sliced to the button
                size; frames: 0 up, 1 pressed (darker, shifted 1 px), 2 disabled (dimmed)
  dsslot.bam    the item slot (task store-window-ds-slots): BMP 13007, DS1's 18x18 inventory slot (the
                cells of the 13008 grid), nine-sliced at scale 2 to 42x42; frame 1 (selected) adds a
                gold rim (DS2's carry outline)
  dsscrl.bam    the scrollbar: DS1 has none (its inventory pages with MORE), so the arrows and slider are
                BMP 5016's stone with an orange triangle, the trough the 13007 slot's middle rows, tiled
The DS2 build reads DS2's RESOURCE.GFF: the same ids except the panel stone (BMP 12003) and the button
(BMP 19003), see dialogui.PANELS and BUTTONS (ds2-ui-art-rules).
Every BMP here goes through ui3d.swap: the 3D render (art/ui3d/<game>/<id>.png, 3x) when there is one, brought
down to each piece's own scale with Lanczos (ui3d-panels: 13001, the button; ui3d-raw-pieces: 13007, 10001).
Text uses the DS colours of the dialog window: orange (255,166,0), yellow (231,235,24) for the title;
cost, value and party gold use DS2's gold (251,211,69), the colour of its prices and money.

Run: .venv/Scripts/python.exe tools/storeui.py              (rewrites guistore.chu; rerun after layout changes)
     .venv/Scripts/python.exe tools/storeui.py <game> <out>  (the art only, as the build does)
"""
import os
from gff import game_file
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

OUT = os.path.join(os.path.dirname(HERE), 'gemrb', 'override')

W, H = 640, 480
ROWS = 6                       # item rows per list (DSStore.ROWS)
ROW_Y, ROW_H = 70, 48
LEFT_X, RIGHT_X = 20, 330
LBL = 0x10000000               # label ids (GemRB's convention: high bit set for labels)
BUTTONS = ((503, 404), (193, 366), (503, 366))      # Done, Buy, Sell (x, y)
TITLE_BOX = (20, 12, 600, 26)  # store name label (x, y, w, h), drawn over the title bar
SERVICES = 7                   # service buttons (GemRB's STORE_BUTTON_COUNT; DSStore.SERVICE)
SERVICE_ID, SERVICE_Y = 40, 442    # first service button id; their row, under Done (task store-service-screens)
SERVICE_GAP = 4                # 5 buttons of BTN_W fill the row; DSStore narrows them for 6-7 services
PANEL = (LEFT_X, ROW_Y, 600, ROWS * ROW_H - 6)   # the text of a service without its own screen yet (DSStore)

TEXT = (255, 166, 0, 0xFF)          # DS orange (dialog text, dialog-window-look)
TITLE = (231, 235, 24, 0xFF)        # DS yellow ("WHAT DO YOU SAY?")
GOLD = (251, 211, 69, 0xFF)         # DS2's gold: prices, money and the carry outline (ref/captures, task store-window-ds1-capture)
BTN = 'DSSTBTN'
BTN_W, BTN_H = 117, 25
SLOT, SLOT_W = 'DSSLOT', 42          # item slot BAM (frames: 0 normal, 1 selected)
SCRL, SCRL_W = 'DSSCRL', 20          # scrollbar BAM (SCRLBAR1's frame order)
ALIGN_LEFT, ALIGN_CENTER, ALIGN_RIGHT = 0x49, 0x45, 0x51   # RGB flag | h-align | middle


def resref(s):
    return s.encode('ascii')[:8].ljust(8, b'\0')


def button(cid, x, y, w, h, bam, frames=(0, 0, 0, 0)):
    up, down, sel, dis = frames
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 0, 0) + resref(bam) + bytes(
        [0, 0, up, 0, down, 0, sel, 0, dis, 0])


def label(cid, x, y, w, h, align, font='NORMAL', color=TEXT):
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 6, 0) + struct.pack('<I', 0xFFFFFFFF) + resref(font) \
        + bytes(color) + bytes(4) + struct.pack('<H', align)


def scrollbar(cid, x, y, w, h):
    # cycle 0; up, up pressed, down, down pressed, trough, slider (the demo inventory's frame order)
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 7, 0) + resref(SCRL) \
        + struct.pack('<8H', 0, 0, 1, 2, 3, 5, 4, 0xFFFF) + bytes(2)


def controls():
    text_btn = (0, 1, 0, 2)                                 # DSSTBTN: up 0, pressed 1, disabled 2
    c = [button(0, *BUTTONS[0], BTN_W, BTN_H, BTN, text_btn),   # Done
         button(1, *BUTTONS[1], BTN_W, BTN_H, BTN, text_btn),   # Buy
         button(2, *BUTTONS[2], BTN_W, BTN_H, BTN, text_btn),   # Sell
         label(LBL + 0, *TITLE_BOX, ALIGN_CENTER, color=TITLE),  # store name
         label(LBL + 1, LEFT_X, 42, 290, 22, ALIGN_LEFT),   # "Store"
         label(LBL + 2, RIGHT_X, 42, 290, 22, ALIGN_LEFT),  # character name
         label(LBL + 0x30, LEFT_X, 366, 168, 25, ALIGN_LEFT, color=GOLD),    # cost of the selected stock
         label(LBL + 0x31, RIGHT_X, 366, 168, 25, ALIGN_LEFT, color=GOLD),   # value of the selected items
         label(LBL + 0x40, LEFT_X, 404, 300, 25, ALIGN_LEFT, color=GOLD),    # party gold
         label(LBL + 0x50, *PANEL, ALIGN_CENTER)]                            # a service's panel text
    for i in range(SERVICES):   # BG2's service row: DSStore shows one per service the STO offers
        c.append(button(SERVICE_ID + i, LEFT_X + i % 5 * (BTN_W + SERVICE_GAP), SERVICE_Y, BTN_W, BTN_H,
                        BTN, (0, 1, 1, 2)))   # selected (the current service): the pressed frame
    for side, x in ((10, LEFT_X), (20, RIGHT_X)):
        for i in range(ROWS):
            y = ROW_Y + i * ROW_H
            c.append(button(side + i, x, y, SLOT_W, SLOT_W, SLOT, (0, 1, 1, 0)))   # selected: frame 1
            c.append(label(LBL + side + i, x + 48, y, 222, 42, ALIGN_LEFT))
        c.append(scrollbar(30 + side // 10 - 1, x + 276, ROW_Y, 20, ROWS * ROW_H - 6))
    return c


def write_chu(path):
    ctrls = controls()
    win_off = 0x14
    ct_off = win_off + 0x1c
    data_off = ct_off + 8 * len(ctrls)
    head = b'CHUIV1  ' + struct.pack('<III', 1, ct_off, win_off)
    win = struct.pack('<HHHHHHHH', 0, 0, (800 - W) // 2, (600 - H) // 2, W, H, 1, len(ctrls)) \
        + resref('STOREWIN') + struct.pack('<HH', 0, 0)
    table, body = b'', b''
    for c in ctrls:
        table += struct.pack('<II', data_off + len(body), len(c))
        body += c
    open(path, 'wb').write(head + win + table + body)
    return len(ctrls)


def pane_boxes():
    """(x0, y0, x1, y1) of the two list panes."""
    return [(x - 6, ROW_Y - 6, x + 300, ROW_Y + ROWS * ROW_H) for x in (LEFT_X, RIGHT_X)]


def _bmp(res, pal, n):
    import dsimg
    return dsimg.decode_upright(res.get('BMP ', n)).to_image(pal).convert('RGBA')


def stretch_bar(bar, w, h, cap=8):
    """A bar picture -> w x h: its end caps kept, the middle stretched (its highlight line is not tileable).
    A 3D render (ui3d.swap, info['prescale']) is first brought to its DS width (Lanczos)."""
    from PIL import Image
    p = bar.info.get('prescale')
    bar = bar.resize((bar.width // p if p else bar.width, h), Image.LANCZOS if p else Image.NEAREST)
    out = Image.new('RGBA', (w, h))
    out.paste(bar.crop((0, 0, cap, h)), (0, 0))
    out.paste(bar.crop((cap, 0, bar.width - cap, h)).resize((w - 2 * cap, h), Image.NEAREST), (cap, 0))
    out.paste(bar.crop((bar.width - cap, 0, bar.width, h)), (w - cap, 0))
    return out


def art(game_dir, out_dir):
    """Build storewin.png, dsstbtn.bam, dsslot.bam and dsscrl.bam from the game's (DS1 or DS2) bitmaps into out_dir."""
    from PIL import Image, ImageEnhance
    import dsimg
    from dialogui import button_bmp, nine_slice, panel_art
    import ui3d
    from gff import GFF
    res = GFF(game_file(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    button = _bmp(res, pal, button_bmp(res))                  # BMP 5016 (DS2: 19003)

    bg = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    bg.alpha_composite(nine_slice(ui3d.swap(res, 13001, _bmp(res, pal, 13001)), W, H, scale=2, rim=12))
    stone = panel_art(game_dir)                               # the dialog panel, BMP 3007 (DS2: 12003)
    for x0, y0, x1, y1 in pane_boxes():
        bg.alpha_composite(ImageEnhance.Brightness(nine_slice(stone, x1 - x0, y1 - y0, scale=2)).enhance(0.55),
                           (x0, y0))
    tx, ty, tw, th = TITLE_BOX
    bar = ui3d.swap(res, 10001, _bmp(res, pal, 10001).crop((0, 10, 188, 28)))   # ui3d.ITEMS cuts it the same
    bg.alpha_composite(stretch_bar(bar, tw, th), (tx, ty))
    bg.convert('RGB').save(os.path.join(out_dir, 'storewin.png'))

    up = nine_slice(ui3d.swap(res, button_bmp(res), button), BTN_W, BTN_H, scale=1, rim=8)   # 3D render if any
    _write_bam(os.path.join(out_dir, BTN.lower() + '.bam'), [up, _pressed(up), _disabled(up)])
    slot = ui3d.swap(res, 13007, _bmp(res, pal, 13007))
    _write_bam(os.path.join(out_dir, SLOT.lower() + '.bam'), slot_frames(slot))
    _write_bam(os.path.join(out_dir, SCRL.lower() + '.bam'),
               scroll_frames(ui3d.swap(res, button_bmp(res), button), slot))


def _pressed(im):
    """Darker and shifted 1 px down-right, as a pressed button."""
    from PIL import Image, ImageEnhance
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste(ImageEnhance.Brightness(im).enhance(0.7), (1, 1))
    return out


def _disabled(im):
    from PIL import ImageEnhance
    return ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.3)).enhance(0.6)


def slot_frames(slot):
    """BMP 13007 (DS1's 18x18 inventory slot) -> SLOT x SLOT: 0 normal, 1 selected (DS gold rim, as DS2
    outlines the backpack grid while an item is carried)."""
    from PIL import ImageDraw
    from dialogui import nine_slice
    up = nine_slice(slot, SLOT_W, SLOT_W, scale=2, rim=2)
    sel = up.copy()
    d = ImageDraw.Draw(sel)
    for i in range(2):
        d.rectangle((i, i, SLOT_W - 1 - i, SLOT_W - 1 - i), outline=GOLD)
    return [up, sel]


def scroll_frames(stone, slot):
    """The scrollbar frames in SCRLBAR1's order (0 up, 1 up pressed, 2 down, 3 down pressed, 4 slider,
    5 trough). DS1 has no scrollbar (it pages with MORE): the arrows and slider are BMP 5016's stone,
    the arrows carved with a DS orange triangle; the trough is the middle of the 13007 slot, tiled."""
    from PIL import Image, ImageDraw, ImageEnhance
    from dialogui import nine_slice
    w = SCRL_W
    arrow = nine_slice(stone, w, w, scale=1, rim=4)
    up = arrow.copy()
    ImageDraw.Draw(up).polygon([(w // 2, 5), (w - 6, w - 7), (5, w - 7)], fill=TEXT, outline=(90, 40, 0, 255))
    down = up.transpose(Image.FLIP_TOP_BOTTOM)
    slider = ImageEnhance.Brightness(nine_slice(stone, w - 4, w, scale=1, rim=4)).enhance(1.15)
    p = slot.info.get('prescale')        # a 3D render (ui3d.swap): its rows 6-12 at 3x, Lanczos to w x 6
    trough = (slot.crop((0, 6 * p, slot.width, 12 * p)).resize((w, 6), Image.LANCZOS) if p
              else slot.resize((w, slot.height), Image.NEAREST).crop((0, 6, w, 12)))
    return [up, _pressed(up), down, _pressed(down), slider, trough]


def _write_bam(path, ims, cycles=None):
    """RGBA pictures -> a BAM (index 0 transparent, one shared 255-colour palette); one cycle of all
    frames unless `cycles` (lists of frame indices) is given."""
    import numpy as np
    from PIL import Image
    from ie import formats as F
    sheet = Image.new('RGBA', (max(i.width for i in ims), sum(i.height for i in ims)))
    y = 0
    for im in ims:
        sheet.paste(im, (0, y))
        y += im.height
    alpha = np.array(sheet)[:, :, 3] < 128
    q = sheet.convert('RGB').quantize(255, dither=Image.Dither.NONE)
    idx = np.array(q, dtype=np.uint8) + 1                      # index 0 = transparent
    idx[alpha] = 0
    qp = q.getpalette()[:255 * 3]
    bampal = [(0, 255, 0)] + [tuple(qp[i:i + 3]) for i in range(0, len(qp), 3)]
    bampal += [(0, 0, 0)] * (256 - len(bampal))
    frames, y = [], 0
    for im in ims:
        frames.append((np.ascontiguousarray(idx[y:y + im.height, :im.width]), 0, 0))
        y += im.height
    open(path, 'wb').write(F.write_bam(frames, cycles or [list(range(len(ims)))], bampal))

if __name__ == '__main__':
    if len(sys.argv) == 3:
        art(sys.argv[1], sys.argv[2])
        print(f'storewin.png {W}x{H}, {BTN.lower()}.bam, {SLOT.lower()}.bam, {SCRL.lower()}.bam -> {sys.argv[2]}')
    else:
        n = write_chu(os.path.join(OUT, 'guistore.chu'))
        print(f'guistore.chu: 1 window, {n} controls')
