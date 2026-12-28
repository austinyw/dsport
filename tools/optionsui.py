"""Dark Sun options panel: writes gemrb/override/dsopts.chu (committed; task options-menu-ds-panel).

DS1's options panel (captures 020/021, ds1-captures) is a plate with one row per setting: a small icon, a bar or value
in a dark slot, and a caption strip at the bottom ("GAME DIFFICULTY"). ui_kit.options_window draws the same plate in
hide (DSOPTWIN.png, Stage A), a well per row and one for the caption. One CHU window:
  window 0, W x H, background DSOPTWIN:
    LBL+0  title ("OPTIONS")                LBL+1  caption strip (hints)
    per row i (ROWS of them, top to bottom): LBL+0x10+i the setting's name, button i its value
    BACK_ID  Back (DSDLGBTN, the dialog's button, ui_kit.py)
DSOptionsPanel.py fills the rows; rows it has no setting for stay hidden, their empty slots in the plate
(the planned settings: sound, music, difficulty, walk/jog).

Run: .venv/Scripts/python.exe tools/optionsui.py   (writes the CHU; rerun after layout changes)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from chargenui import ALIGN_CENTER, ALIGN_LEFT, LBL, OUT, button, label, resref

W, H = 600, 574
ROWS = 7
ROW_Y, ROW_STEP, ROW_H = 76, 54, 44      # first row's top, distance between rows, row height
NAME_X, NAME_W = 48, 262                  # the setting's name (left of the value button)
BTN_W, BTN_H = 196, 44                    # DSDLGBTN: the value buttons and Back
BTN_X = W - 44 - BTN_W
CAPTION = (40, ROW_Y + ROW_STEP * ROWS + 2, W - 80, 30)   # x, y, w, h of the caption strip
BACK_ID = 20
BACK_Y = CAPTION[1] + CAPTION[3] + 10
BG = 'DSOPTWIN'
BTN_BAM, BTN_FRAMES = 'DSDLGBTN', (0, 1, 0, 2)          # up, pressed, selected, disabled


def row_y(i):
    return ROW_Y + ROW_STEP * i


def controls():
    out = [label(LBL + 0, 40, 24, W - 80, 40, ALIGN_CENTER),
           label(LBL + 1, CAPTION[0] + 6, CAPTION[1], CAPTION[2] - 12, CAPTION[3], ALIGN_CENTER)]
    for i in range(ROWS):
        y = row_y(i)
        out.append(label(LBL + 0x10 + i, NAME_X, y, NAME_W, ROW_H, ALIGN_LEFT))
        out.append(button(i, BTN_X, y, BTN_W, BTN_H, bam=BTN_BAM, frames=BTN_FRAMES))
    out.append(button(BACK_ID, (W - BTN_W) // 2, BACK_Y, BTN_W, BTN_H, bam=BTN_BAM, frames=BTN_FRAMES))
    return out


def write_chu(path):
    ctrls = controls()
    win_off = 0x14
    ct_off = win_off + 0x1c
    data_off = ct_off + 8 * len(ctrls)
    head = b'CHUIV1  ' + struct.pack('<III', 1, ct_off, win_off)
    win = (struct.pack('<HHHHHHHH', 0, 0, (800 - W) // 2, (600 - H) // 2, W, H, 1, len(ctrls))
           + resref(BG) + struct.pack('<HH', 0, 0))
    table, body = b'', b''
    for c in ctrls:
        table += struct.pack('<II', data_off + len(body), len(c))
        body += c
    with open(path, 'wb') as f:
        f.write(head + win + table + body)
    return len(ctrls)


if __name__ == '__main__':
    n = write_chu(os.path.join(OUT, 'dsopts.chu'))
    print(f'dsopts.chu: 1 window, {n} controls, {W}x{H}, background {BG} (ui_kit.py)')
