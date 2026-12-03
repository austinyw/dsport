"""Dark Sun pause menu save-name window: writes gemrb/override/dssave.chu and dssavwin.png (task pause-menu-save-name).

GemRB's GUIScripts cannot create a TextEdit (GemRB.CreateView has no edit control), so the pause menu's
"Save game" opens this one-window CHU V1 (same control records as tools/chargenui.py):
  window 0, 400x200, background DSSAVWIN (the PNG, read by GemRB as a MOS):
    LBL+0  title            LBL+1  hint (new save / overwrites)
    30     name TextEdit (CAROT cursor) over a dark field drawn into the background
    0      Cancel (BTNHOR)  1      Save (BTNHOR)

Run: .venv/Scripts/python.exe tools/savenameui.py   (outputs are committed; rerun after layout changes)
"""
import os
import struct

from PIL import Image, ImageDraw

from chargenui import ALIGN_CENTER, LBL, OUT, button, label, resref, textedit

W, H = 400, 200
FIELD = (30, 62, 340, 32)   # x, y, w, h of the name TextEdit


def controls():
    x, y, w, h = FIELD
    return [
        label(LBL + 0, 20, 12, 360, 28, ALIGN_CENTER),
        textedit(30, x + 6, y + 1, w - 12, h - 2, max_len=40),
        label(LBL + 1, 20, 102, 360, 24, ALIGN_CENTER),
        button(0, 24, 146, 156, 34),          # Cancel
        button(1, 220, 146, 156, 34),         # Save
    ]


def write_chu(path):
    ctrls = controls()
    win_off = 0x14
    ct_off = win_off + 0x1c
    data_off = ct_off + 8 * len(ctrls)
    head = b'CHUIV1  ' + struct.pack('<III', 1, ct_off, win_off)
    win = (struct.pack('<HHHHHHHH', 0, 0, (800 - W) // 2, (600 - H) // 2, W, H, 1, len(ctrls))
           + resref('DSSAVWIN') + struct.pack('<HH', 0, 0))
    table, body = b'', b''
    for c in ctrls:
        table += struct.pack('<II', data_off + len(body), len(c))
        body += c
    with open(path, 'wb') as f:
        f.write(head + win + table + body)
    return len(ctrls)


def write_background(path):
    img = Image.new('RGB', (W, H), (58, 40, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(150, 108, 58), width=3)
    d.rectangle([6, 6, W - 7, H - 7], outline=(96, 66, 38), width=1)
    x, y, w, h = FIELD
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(28, 18, 10), outline=(130, 92, 50), width=1)
    img.save(path)


if __name__ == '__main__':
    n = write_chu(os.path.join(OUT, 'dssave.chu'))
    write_background(os.path.join(OUT, 'dssavwin.png'))
    print(f'dssave.chu: 1 window, {n} controls; dssavwin.png {W}x{H}')
