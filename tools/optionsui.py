"""Dark Sun options panel: writes gemrb/override/dsopts.chu (committed) and, in Stage A, its background
DSOPTWIN.png (task options-menu-ds-panel).

DS1's options panel (captures 020/021, ds1-captures) is a grey stone plate with one row per setting: a
small icon, a bar or value in a dark slot, and a caption strip at the bottom ("GAME DIFFICULTY"). The port
builds the same plate from the game's own stone (the dialog panel, dialogui.panel_art, nine-sliced at
dialogui.SCALE) and draws a dark slot per row and the caption strip into it. One CHU window:
  window 0, W x H, background DSOPTWIN:
    LBL+0  title ("OPTIONS")                LBL+1  caption strip (hints)
    per row i (ROWS of them, top to bottom): LBL+0x10+i the setting's name, button i its value
    BACK_ID  Back (DSDLGBTN, the dialog's stone button, dialogui.CONT_BAM / CONT_BTN)
DSOptionsPanel.py fills the rows; rows it has no setting for stay hidden, their empty slots in the plate
(the planned settings: sound, music, difficulty, walk/jog).

Run: .venv/Scripts/python.exe tools/optionsui.py   (writes the CHU; rerun after layout changes)
Stage A (build_game / build_ds2): optionsui.art(game_dir, out_dir) writes the background.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(__file__))
from chargenui import ALIGN_CENTER, ALIGN_LEFT, LBL, OUT, button, label, resref

W, H = 600, 520
ROWS = 6
ROW_Y, ROW_STEP, ROW_H = 76, 54, 44      # first row's top, distance between rows, row height
NAME_X, NAME_W = 48, 262                  # the setting's name (left of the value button)
BTN_W, BTN_H = 196, 44                    # dialogui.CONT_BTN: the value buttons and Back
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


def _slot(d, box, fill=(40, 38, 44, 255)):
    """A dark inset slot (DS1's bar slots): fill, dark top/left and light bottom/right bevel."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=fill)
    d.line([(x0, y1), (x0, y0), (x1, y0)], fill=(8, 8, 8, 255), width=2)
    d.line([(x0 + 1, y1), (x1, y1), (x1, y0 + 1)], fill=(150, 146, 140, 255), width=2)


def background(stone):
    """-> the W x H plate: `stone` (dialogui.panel_art) nine-sliced, a slot per row, the caption strip."""
    from PIL import ImageDraw
    import dialogui
    img = dialogui.nine_slice(stone, W, H)
    d = ImageDraw.Draw(img)
    for i in range(ROWS):
        y = row_y(i)
        _slot(d, (NAME_X - 10, y - 2, BTN_X + BTN_W + 4, y + ROW_H + 1))
    x, y, w, h = CAPTION
    _slot(d, (x, y, x + w - 1, y + h - 1), fill=(24, 22, 22, 255))
    return img


def art(game_dir, out_dir):
    import dialogui
    background(dialogui.panel_art(game_dir)).save(os.path.join(out_dir, BG.lower() + '.png'))


if __name__ == '__main__':
    n = write_chu(os.path.join(OUT, 'dsopts.chu'))
    print(f'dsopts.chu: 1 window, {n} controls, {W}x{H}, background {BG} (Stage A)')
