"""Dark Sun chargen window resources: writes gemrb/override/guicg.chu and cgwin.png (task chargen-hub).

The GemRB demo data has no character-creation CHU, so this script generates a multi-window CHU V1
(layout as CHUImporter.cpp reads it) drawn with the demo's BTNHOR/BTNPLSMN/INVSLOTB/SCRLBAR1/CAROT
BAMs and a shared desert-parchment background (cgwin.png, read by GemRB as MOS 'CGWIN').

Windows in guicg.chu:
  0  Party Formation (4 slots: portrait, summary, Create/Edit, Clear; Back, Quick Party, Begin)
  1  Character Hub (BG2-style: 8 step buttons + Quick Fill left; portrait, header, scrollable summary right)
  2  List Picker (reusable for Gender/Race, Class/Kit/Multi, Alignment, Psionics: up to 4 filters, 10 rows + scrollbar, description)
  3  Points Allocator (reusable for Abilities, Proficiencies, Thief Skills: 8 rows with -/+ BTNPLSMN + scrollbar, description, 3 actions)
  4  Portrait & Name Picker (All/DS1/DS2 filter, Prev/Next, large portrait preview, CAROT TextEdit for name,
     voice set button + Play sample)

Run: .venv/Scripts/python.exe tools/chargenui.py   (outputs are committed; rerun after layout changes)
"""
import os
import struct

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'gemrb', 'override')

W, H = 720, 520
WX, WY = (800 - W) // 2, (600 - H) // 2
LBL = 0x10000000

TEXT = (0xE8, 0xD8, 0xB0, 0xFF)
TEXT_INIT = (0xF8, 0xE8, 0xB8, 0xFF)
TEXT_BG = (0x22, 0x18, 0x10, 0xFF)

# CHU label alignment bits: 0x01 = use RGB color, 0x04 = center, 0x08 = left, 0x10 = right, 0x20 = top, 0x40 = middle
ALIGN_LEFT = 0x49
ALIGN_CENTER = 0x45
ALIGN_RIGHT = 0x51
ALIGN_TOP_LEFT = 0x29

TEXT_BTN = (1, 2, 0, 3)         # BTNHOR: unpressed 1, pressed 2, selected 0, disabled 3
PLSMN_FRAMES = (0, 1, 1, 0)     # BTNPLSMN: cycle 0 = left/minus, cycle 1 = right/plus
PORT_FRAMES = (0, 0, 0, 0)      # INVSLOTB placeholder frame when slot is empty

PARTY_SLOTS = 4
HUB_STEPS = 8
LIST_ROWS = 10
ALLOC_ROWS = 8


def resref(s):
    return s.encode('ascii')[:8].ljust(8, b'\0')


def button(cid, x, y, w, h, bam='BTNHOR', frames=TEXT_BTN, cycle=0, flags=0):
    up, down, sel, dis = frames
    return (struct.pack('<IHHHHBB', cid, x, y, w, h, 0, 0) + resref(bam)
            + bytes([cycle, flags, up, 0, down, 0, sel, 0, dis, 0]))


def label(cid, x, y, w, h, align=ALIGN_LEFT, font='NORMAL'):
    return (struct.pack('<IHHHHBB', cid, x, y, w, h, 6, 0)
            + struct.pack('<I', 0xFFFFFFFF) + resref(font)
            + bytes(TEXT) + bytes(4) + struct.pack('<H', align))


def textarea(cid, x, y, w, h, font='NORMAL', sb_id=0xFFFF):
    return (struct.pack('<IHHHHBB', cid, x, y, w, h, 5, 0)
            + resref(font) + resref(font)
            + bytes(TEXT) + bytes(TEXT_INIT) + bytes(TEXT_BG)
            + struct.pack('<H', sb_id))


def textedit(cid, x, y, w, h, font='NORMAL', cursor='CAROT', max_len=32):
    return (struct.pack('<IHHHHBB', cid, x, y, w, h, 3, 0)
            + resref('') + resref('') + resref('')
            + resref(cursor) + struct.pack('<HH', 0, 0)
            + struct.pack('<HH', 4, 4) + struct.pack('<HH', 0, 0)
            + resref(font) + struct.pack('<H', 0)
            + bytes(32) + struct.pack('<HHH', max_len, 0, 0))


def scrollbar(cid, x, y, w, h, ta_id=0xFFFF):
    # cycle 0; up, up pressed, down, down pressed, trough, slider (demo SCRLBAR1 frame order)
    return (struct.pack('<IHHHHBB', cid, x, y, w, h, 7, 0) + resref('SCRLBAR1')
            + struct.pack('<8H', 0, 0, 1, 2, 3, 5, 4, ta_id) + bytes(2))


def win_party():
    """Window 0: 4-slot Party Formation."""
    c = [
        label(LBL + 0, 20, 10, 680, 28, ALIGN_CENTER),
        label(LBL + 1, 20, 48, 680, 22, ALIGN_CENTER),
        button(0, 24, 474, 130, 34),          # Back
        button(2, 260, 474, 200, 34),         # Quick Party
        button(1, 566, 474, 130, 34),         # Begin
    ]
    for i in range(PARTY_SLOTS):
        y = 82 + i * 90
        c.append(button(10 + i, 24, y + 4, 54, 74, 'INVSLOTB', PORT_FRAMES))
        c.append(label(LBL + 10 + i, 86, y, 372, 82, ALIGN_TOP_LEFT))
        c.append(button(20 + i, 466, y + 22, 110, 34))   # Create / Edit
        c.append(button(30 + i, 586, y + 22, 110, 34))   # Clear
    return c


def win_hub():
    """Window 1: BG2-style Character Hub."""
    c = [
        label(LBL + 0, 20, 10, 680, 28, ALIGN_CENTER),
        button(0, 24, 474, 140, 34),          # Back
        button(2, 282, 474, 156, 34),         # Start Over
        button(1, 556, 474, 140, 34),         # Accept
        button(3, 24, 418, 224, 34),          # Quick Fill
    ]
    for i in range(HUB_STEPS):
        c.append(button(10 + i, 24, 58 + i * 44, 224, 34))
    c.append(button(20, 264, 58, 110, 146, 'INVSLOTB', PORT_FRAMES))
    c.append(label(LBL + 20, 386, 58, 310, 146, ALIGN_TOP_LEFT))
    c.append(textarea(30, 264, 216, 408, 236))
    c.append(scrollbar(31, 676, 216, 20, 236, ta_id=30))
    return c


def win_list():
    """Window 2: Reusable scrollable List Picker (Gender/Race, Class, Alignment, Psionics)."""
    c = [
        label(LBL + 0, 20, 10, 680, 28, ALIGN_CENTER),
        label(LBL + 1, 330, 94, 366, 26, ALIGN_LEFT),
        button(0, 24, 474, 130, 34),          # Back
        button(1, 566, 474, 130, 34),         # Done
        button(40, 24, 52, 160, 32),          # Filter 0
        button(41, 192, 52, 160, 32),         # Filter 1
        button(42, 360, 52, 160, 32),         # Filter 2
        button(43, 528, 52, 168, 32),         # Filter 3
    ]
    for i in range(LIST_ROWS):
        c.append(button(10 + i, 24, 94 + i * 36, 270, 32))
    c.append(scrollbar(30, 298, 94, 20, 356, ta_id=0xFFFF))
    c.append(textarea(20, 330, 126, 342, 324))
    c.append(scrollbar(21, 676, 126, 20, 324, ta_id=20))
    return c


def win_alloc():
    """Window 3: Reusable Points Allocator (Abilities, Proficiencies, Thief Skills)."""
    c = [
        label(LBL + 0, 20, 10, 680, 28, ALIGN_CENTER),
        label(LBL + 1, 24, 52, 330, 28, ALIGN_LEFT),
        label(LBL + 2, 360, 52, 336, 28, ALIGN_RIGHT),
        button(0, 24, 474, 130, 34),          # Back
        button(2, 166, 474, 118, 34),         # Action 1 (Reroll)
        button(3, 292, 474, 118, 34),         # Action 2 (Store)
        button(4, 418, 474, 118, 34),         # Action 3 (Recall)
        button(1, 566, 474, 130, 34),         # Done
    ]
    for i in range(ALLOC_ROWS):
        y = 88 + i * 44
        # 204 wide: BTNHOR's plank (x 25-254 of its art) then holds "BLUNT WEAPONS" (task ds-menu-option-text-fit)
        c.append(button(10 + i, 24, y, 204, 34))
        c.append(label(LBL + 10 + i, 234, y, 54, 34, ALIGN_CENTER))
        c.append(button(20 + i, 292, y + 5, 22, 23, 'BTNPLSMN', PLSMN_FRAMES, cycle=0))
        c.append(button(30 + i, 318, y + 5, 22, 23, 'BTNPLSMN', PLSMN_FRAMES, cycle=1))
    c.append(scrollbar(40, 346, 88, 20, 344, ta_id=0xFFFF))
    c.append(textarea(50, 378, 88, 294, 344))
    c.append(scrollbar(51, 676, 88, 20, 344, ta_id=50))
    return c


def win_portrait():
    """Window 4: Portrait & Name Picker (DS1 / DS2 sets)."""
    return [
        label(LBL + 0, 20, 10, 680, 28, ALIGN_CENTER),
        button(10, 130, 54, 150, 32),         # All (n): 150 wide so "DS2 (178)" fits the plank
        button(11, 290, 54, 150, 32),         # DS1 (n)
        button(12, 450, 54, 150, 32),         # DS2 (n)
        button(13, 150, 180, 100, 34),        # Prev
        button(20, 285, 106, 150, 200, 'INVSLOTB', PORT_FRAMES),
        button(14, 470, 180, 100, 34),        # Next
        label(LBL + 1, 20, 316, 680, 26, ALIGN_CENTER),
        label(LBL + 2, 170, 368, 100, 30, ALIGN_RIGHT),
        textedit(30, 280, 368, 260, 30),
        label(LBL + 3, 170, 414, 100, 30, ALIGN_RIGHT),
        button(15, 280, 412, 160, 34),        # Voice set (press = next set)
        button(16, 450, 412, 90, 34),         # Play sample
        button(0, 24, 474, 130, 34),          # Back
        button(1, 566, 474, 130, 34),         # Done
    ]


def write_chu(path):
    windows = [win_party(), win_hub(), win_list(), win_alloc(), win_portrait()]
    win_off = 0x14
    ct_off = win_off + 0x1c * len(windows)
    total_ctrls = sum(len(w) for w in windows)
    data_off = ct_off + 8 * total_ctrls

    head = b'CHUIV1  ' + struct.pack('<III', len(windows), ct_off, win_off)
    win_entries, table, body = b'', b'', b''
    first = 0
    for wid, ctrls in enumerate(windows):
        win_entries += (struct.pack('<HHHHHHHH', wid, 0, WX, WY, W, H, 1, len(ctrls))
                        + resref('CGWIN') + struct.pack('<HH', first, 0))
        first += len(ctrls)
        for c in ctrls:
            table += struct.pack('<II', data_off + len(body), len(c))
            body += c
    with open(path, 'wb') as f:
        f.write(head + win_entries + table + body)
    return len(windows), total_ctrls


def write_background(path):
    img = Image.new('RGB', (W, H), (58, 40, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(150, 108, 58), width=3)
    d.rectangle([6, 6, W - 7, H - 7], outline=(96, 66, 38), width=1)
    d.line([20, 44, W - 20, 44], fill=(110, 78, 44), width=1)
    d.line([20, 464, W - 20, 464], fill=(110, 78, 44), width=1)
    img.save(path)


if __name__ == '__main__':
    nw, nc = write_chu(os.path.join(OUT, 'guicg.chu'))
    write_background(os.path.join(OUT, 'cgwin.png'))
    print(f'guicg.chu: {nw} windows, {nc} controls; cgwin.png {W}x{H}')
