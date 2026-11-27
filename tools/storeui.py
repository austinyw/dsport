"""Store window resources: writes gemrb/override/guistore.chu and storewin.png (task store-window).

GemRB opens a store with GUISTORE.OpenStoreWindow; darksun's DSStore.py (registered as GUISTORE by
Game.py) loads window 0 of GUISTORE.chu. The demo data has no store window, so the layout is written
here: a CHU V1 (layout as CHUImporter.cpp reads it) with BG2-style shopping controls (store stock on
the left, the selected character's items on the right, prices, buy/sell/done), drawn with the demo's
INVSLOTB/BTNHOR/SCRLBAR1 BAMs and a placeholder background (storewin.png, GemRB reads PNG for MOS).

Run: .venv/Scripts/python.exe tools/storeui.py   (outputs are committed; rerun after layout changes)
"""
import os
import struct

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'gemrb', 'override')

W, H = 640, 440
ROWS = 6                       # item rows per list (DSStore.ROWS)
ROW_Y, ROW_H = 70, 48
LEFT_X, RIGHT_X = 20, 330
LBL = 0x10000000               # label ids (GemRB's convention: high bit set for labels)

TEXT = (0xE8, 0xD8, 0xB0, 0xFF)
ALIGN_LEFT, ALIGN_CENTER, ALIGN_RIGHT = 0x49, 0x45, 0x51   # RGB flag | h-align | middle


def resref(s):
    return s.encode('ascii')[:8].ljust(8, b'\0')


def button(cid, x, y, w, h, bam, frames=(0, 0, 0, 0)):
    up, down, sel, dis = frames
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 0, 0) + resref(bam) + bytes(
        [0, 0, up, 0, down, 0, sel, 0, dis, 0])


def label(cid, x, y, w, h, align, font='NORMAL'):
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 6, 0) + struct.pack('<I', 0xFFFFFFFF) + resref(font) \
        + bytes(TEXT) + bytes(4) + struct.pack('<H', align)


def scrollbar(cid, x, y, w, h):
    # cycle 0; up, up pressed, down, down pressed, trough, slider (the demo inventory's frame order)
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 7, 0) + resref('SCRLBAR1') \
        + struct.pack('<8H', 0, 0, 1, 2, 3, 5, 4, 0xFFFF) + bytes(2)


def controls():
    text_btn = (1, 2, 0, 3)                                 # BTNHOR: unpressed 1, pressed 2, disabled 3
    c = [button(0, 503, 404, 117, 25, 'BTNHOR', text_btn),  # Done
         button(1, 193, 366, 117, 25, 'BTNHOR', text_btn),  # Buy
         button(2, 503, 366, 117, 25, 'BTNHOR', text_btn),  # Sell
         label(LBL + 0, 20, 12, 600, 26, ALIGN_CENTER),     # store name
         label(LBL + 1, LEFT_X, 42, 290, 22, ALIGN_LEFT),   # "Store"
         label(LBL + 2, RIGHT_X, 42, 290, 22, ALIGN_LEFT),  # character name
         label(LBL + 0x30, LEFT_X, 366, 168, 25, ALIGN_LEFT),    # cost of the selected stock
         label(LBL + 0x31, RIGHT_X, 366, 168, 25, ALIGN_LEFT),   # value of the selected items
         label(LBL + 0x40, LEFT_X, 404, 300, 25, ALIGN_LEFT)]    # party gold
    for side, x in ((10, LEFT_X), (20, RIGHT_X)):
        for i in range(ROWS):
            y = ROW_Y + i * ROW_H
            c.append(button(side + i, x, y, 42, 42, 'INVSLOTB', (0, 1, 1, 0)))   # selected: pressed frame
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


def write_background(path):
    img = Image.new('RGB', (W, H), (58, 40, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(150, 108, 58), width=3)
    d.rectangle([6, 6, W - 7, H - 7], outline=(96, 66, 38), width=1)
    for x in (LEFT_X - 6, RIGHT_X - 6):
        d.rectangle([x, ROW_Y - 6, x + 306, ROW_Y + ROWS * ROW_H], fill=(34, 24, 16), outline=(110, 78, 44))
    d.line([20, 36, W - 20, 36], fill=(110, 78, 44), width=1)
    img.save(path)


if __name__ == '__main__':
    n = write_chu(os.path.join(OUT, 'guistore.chu'))
    write_background(os.path.join(OUT, 'storewin.png'))
    print(f'guistore.chu: 1 window, {n} controls; storewin.png {W}x{H}')
