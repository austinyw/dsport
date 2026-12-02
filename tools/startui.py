"""Start menu resources: gemrb/override/start.chu (committed) and the DS1 art (built) (task startup-menu).

DS1's main menu is RESOURCE.GFF WIND 3000 (320x200): four text buttons BUTN 2048-2051 at (94,70), (50,87),
(64,104), (92,120), each drawn by the ICON of the same number, fiery letters stored upside down:
  2048 START GAME, 2049 CREATE CHARACTERS, 2050 LOAD SAVED GAME, 2051 EXIT TO DOS
plus a full-screen BUTN 2099 (its ICON 2099 is not in RESOURCE.GFF). The title card is CINE.GFF BMP 3
(palette CINE PAL 3, stored upside down): the stone tablet "DARK SUN / SHATTERED LANDS".

Our START window (800x600, centred by Start.py) keeps that look with BG-style buttons (idea startup-menu):
the title card at 2x on top, the four DS1 menu entries below as stone buttons (BMP 5016 nine-sliced, as the
store's DSSTBTN) carrying the original lettering at 2x. `art()` (build_game.extract, Stage A; the art is the
game's, so it is built, not committed) writes into the build's override:
  dstitle.png   the window background: black, the title card at 2x at (80, 0)
  dsstart.bam   the menu buttons: cycle k = menu entry k (START, CREATE, LOAD, EXIT); frames per cycle:
                0 up, 1 pressed (darker, shifted 1 px), 2 disabled (dimmed)
The party picker (START GAME) reuses the window: labels for the party below the title card and three
DSSTBTN text buttons (Next party, Begin, Back).

Control ids (Start.py): 0 START GAME, 5 CREATE CHARACTERS, 2 LOAD SAVED GAME (disabled: no load screen
yet), 1 EXIT TO DOS; picker 4 Next party, 6 Begin, 7 Back; labels 0x10000010 party name, 0x10000011-14
members.

Run: .venv/Scripts/python.exe tools/startui.py              (rewrites start.chu; rerun after layout changes)
     .venv/Scripts/python.exe tools/startui.py <game> <out>  (the art only, as the build does)
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from storeui import resref, label, ALIGN_CENTER, TEXT, TITLE   # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'gemrb', 'override')

W, H = 800, 600
LBL = 0x10000000
TITLE_POS = (80, 0)                 # the 2x title card (640x400)
MENU = ((0, 2048), (5, 2049), (2, 2050), (1, 2051))   # (control id, DS1 ICON) in screen order
MENU_X, MENU_Y, MENU_STEP = 165, 408, 47
MENU_W, MENU_H = 470, 40
BAM = 'DSSTART'
PICK_BTN = 'DSSTBTN'                # the store's 117x25 stone text button (storeui.art)
PICK_W, PICK_H = 117, 25
PICKER = ((4, 150), (6, 341), (7, 533))   # Next party, Begin, Back (x); y = PICK_Y
PICK_Y = 556


def button(cid, x, y, w, h, bam, cycle, frames):
    up, down, sel, dis = frames
    return struct.pack('<IHHHHBB', cid, x, y, w, h, 0, 0) + resref(bam) + bytes(
        [cycle, 0, up, 0, down, 0, sel, 0, dis, 0])


def controls():
    c = []
    for k, (cid, _icon) in enumerate(MENU):
        c.append(button(cid, MENU_X, MENU_Y + k * MENU_STEP, MENU_W, MENU_H, BAM, k, (0, 1, 0, 2)))
    for cid, x in PICKER:
        c.append(button(cid, x, PICK_Y, PICK_W, PICK_H, PICK_BTN, 0, (0, 1, 0, 2)))
    c.append(label(LBL + 0x10, 20, 408, 760, 30, ALIGN_CENTER, color=TITLE))   # party name
    for i in range(4):
        c.append(label(LBL + 0x11 + i, 20, 440 + 26 * i, 760, 26, ALIGN_CENTER, color=TEXT))
    return c


def write_chu(path):
    ctrls = controls()
    win_off = 0x14
    ct_off = win_off + 0x1c
    data_off = ct_off + 8 * len(ctrls)
    head = b'CHUIV1  ' + struct.pack('<III', 1, ct_off, win_off)
    win = struct.pack('<HHHHHHHH', 0, 0, 0, 0, W, H, 1, len(ctrls)) + resref('DSTITLE') + struct.pack('<HH', 0, 0)
    table, body = b'', b''
    for c in ctrls:
        table += struct.pack('<II', data_off + len(body), len(c))
        body += c
    open(path, 'wb').write(head + win + table + body)
    return len(ctrls)


def _flipped(res, tag, n, pal):
    from PIL import ImageOps
    import dsimg
    return ImageOps.flip(dsimg.decode(res.get(tag, n)).to_image(pal).convert('RGBA'))


def art(game_dir, out_dir):
    """Build dstitle.png and dsstart.bam from the DS1 resources into out_dir."""
    import numpy as np
    from PIL import Image, ImageEnhance
    import dsimg
    from dialogui import nine_slice
    from gff import GFF
    from ie import formats as F
    res = GFF(os.path.join(game_dir, 'RESOURCE.GFF'))
    cine = GFF(os.path.join(game_dir, 'CINE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))

    card = _flipped(cine, 'BMP ', 3, dsimg.palette(cine.get('PAL ', 3)))
    bg = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    bg.alpha_composite(card.resize((card.width * 2, card.height * 2), Image.NEAREST), TITLE_POS)
    bg.convert('RGB').save(os.path.join(out_dir, 'dstitle.png'))

    face = nine_slice(dsimg.decode(res.get('BMP ', 5016)).to_image(pal).convert('RGBA'), MENU_W, MENU_H,
                      scale=1, rim=8)
    sheet = Image.new('RGBA', (MENU_W, MENU_H * 3 * len(MENU)))
    for k, (_cid, icon) in enumerate(MENU):
        text = _flipped(res, 'ICON', icon, pal)
        text = text.resize((text.width * 2, text.height * 2), Image.NEAREST)
        up = face.copy()
        up.alpha_composite(text, ((MENU_W - text.width) // 2, (MENU_H - text.height) // 2))
        down = Image.new('RGBA', up.size, (0, 0, 0, 0))
        down.paste(ImageEnhance.Brightness(up).enhance(0.7), (1, 1))
        dis = ImageEnhance.Brightness(ImageEnhance.Color(up).enhance(0.3)).enhance(0.6)
        for i, im in enumerate((up, down, dis)):
            sheet.paste(im, (0, (3 * k + i) * MENU_H))
    alpha = np.array(sheet)[:, :, 3] < 128
    q = sheet.convert('RGB').quantize(255, dither=Image.Dither.NONE)
    idx = np.array(q, dtype=np.uint8) + 1                      # index 0 = transparent
    idx[alpha] = 0
    qp = q.getpalette()[:255 * 3]
    bampal = [(0, 255, 0)] + [tuple(qp[i:i + 3]) for i in range(0, len(qp), 3)]
    bampal += [(0, 0, 0)] * (256 - len(bampal))
    n = 3 * len(MENU)
    frames = [(np.ascontiguousarray(idx[i * MENU_H:(i + 1) * MENU_H]), 0, 0) for i in range(n)]
    cycles = [[3 * k, 3 * k + 1, 3 * k + 2] for k in range(len(MENU))]
    open(os.path.join(out_dir, BAM.lower() + '.bam'), 'wb').write(F.write_bam(frames, cycles, bampal))


if __name__ == '__main__':
    if len(sys.argv) == 3:
        art(sys.argv[1], sys.argv[2])
        print(f'dstitle.png {W}x{H}, {BAM.lower()}.bam -> {sys.argv[2]}')
    else:
        n = write_chu(os.path.join(OUT, 'start.chu'))
        print(f'start.chu: 1 window, {n} controls')
