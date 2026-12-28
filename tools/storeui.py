"""Store window resources: gemrb/override/guistore.chu (committed) and the DS art (built) (task store-window).

GemRB opens a store with GUISTORE.OpenStoreWindow; darksun's DSStore.py (registered as GUISTORE by
Game.py) loads window 0 of GUISTORE.chu. The demo data has no store window, so the layout is written
here: a CHU V1 (layout as CHUImporter.cpp reads it) with BG2-style shopping controls (store stock on
the left, the selected character's items on the right, prices, buy/sell/done) and, under it, BG2's row of
service buttons (buy/sell, identify, healing, drinks, rooms...; DSStore shows those the STO offers).

The art is ui_kit.py's: STOREWIN (this module's boxes as wells), DSSTBTN (Buy/Sell/Done), DSSLOT (the item slot),
DSSCRL (the scroll bar). _write_bam, _pressed and _disabled serve every module that draws buttons.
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


def _pressed(im):
    """Darker and shifted 1 px down-right, as a pressed button."""
    from PIL import Image, ImageEnhance
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste(ImageEnhance.Brightness(im).enhance(0.7), (1, 1))
    return out


def _disabled(im):
    from PIL import ImageEnhance
    return ImageEnhance.Brightness(ImageEnhance.Color(im).enhance(0.3)).enhance(0.6)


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
