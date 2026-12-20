"""BTNHOR fitted to each button size (task ds-menu-option-box-borders, Stage B).

The GemRB demo's BTNHOR.bam (the text button of the pause menu, character creation, the save-name window and
the journal) is one 279x50 blade: a gold frame round a wooden face, a curl at the left end, a cap at the right.
GemRB draws a button's BAM frame from the control's top-left corner and clips it to the control, so every
smaller button (24-34 px high, 90-270 wide) lost the frame's right and bottom edges (user report 2026-12-19:
"the option boxes don't have bottom or right borders").

apply(ovr) gives each such size its own BAM, BH<www><hh> (e.g. BH15624), cut from BTNHOR's frames without
scaling: the top-left part as before, then the face's right edge (shade, gold line, dark rim; its rows above
the cap, the lower ones repeated down) and the frame's bottom rows (dark line, gold line, dark rim). A button
wider than the plain face repeats face columns. It then points every CHU button that uses BTNHOR at its size's
BAM, in the build's override (the demo's GUIINV.CHU as much as ours). Scripts that make BTNHOR buttons at run time
call DSButtonFit.SetSprites, which takes the fitted BAM of the button's size when the build made one
(RUNTIME_SIZES) and BTNHOR otherwise.

It runs after ui_art.trim_btnhor (task ds-menu-option-triangle), so its source is the trimmed face, 231x50:
the demo blade's columns 25-255 without the curls. The column constants below are the blade's, shifted by
ui_art.BTNHOR_FACE[0]. A BTNHOR of any other size is left alone (the install builds with the player's GemRB).
"""
import os
import struct
import zlib

import numpy as np

from ie import formats as F
import ui_art

SRC = 'btnhor.bam'
_X0 = ui_art.BTNHOR_FACE[0]                          # blade column of the trimmed face's column 0
SRC_W, SRC_H = ui_art.BTNHOR_FACE[1] - _X0, 50       # 231x50
RIGHT = (250 - _X0, 256 - _X0)   # the face's right edge (blade columns 250-255): shade, gold line, dark rim
RIGHT_TOP = 6             # its rows 0-5 (the top corner) are kept ...
RIGHT_TILE = (5, 6)       # ... and row 5 repeats down to the bottom rows (from row 6 the cap's notch starts)
BOTTOM = 6                # source rows 44-49: dark line, gold line (46-47), dark rim
FACE = (120 - _X0, 236 - _X0)    # plain face columns (blade 120-235), repeated past the end (where the cap's notch starts)
RUNTIME_SIZES = ((156, 24),)   # DSPauseMenu's fourth button, DSJournal's Close (and its tabs at full width)


def name(w, h):
    return 'BH%03d%02d' % (w, h)


def read_bam(path):
    """-> (frames [(HxW uint8, cx, cy)], cycles [[frame index]], palette [(r, g, b)], transparent index)."""
    d = open(path, 'rb').read()
    if d[:4] == b'BAMC':
        d = zlib.decompress(d[12:])
    assert d[:8] == b'BAM V1  ', path
    nf, nc, tr, fe, po, lo = struct.unpack_from('<HBBIII', d, 8)
    pal = [(d[po + 4 * i + 2], d[po + 4 * i + 1], d[po + 4 * i]) for i in range(256)]
    frames = []
    for i in range(nf):
        w, h, cx, cy, off = struct.unpack_from('<HHhhI', d, fe + 12 * i)
        pos, n = off & 0x7fffffff, w * h
        if off & 0x80000000:
            px = np.frombuffer(d, np.uint8, n, pos)
        else:                                   # RLE: the transparent index, then a count of more of it
            out = bytearray()
            while len(out) < n:
                v = d[pos]
                pos += 1
                if v == tr:
                    out += bytes([tr]) * (d[pos] + 1)
                    pos += 1
                else:
                    out.append(v)
            px = np.frombuffer(bytes(out[:n]), np.uint8)
        frames.append((px.reshape(h, w).copy(), cx, cy))
    cycles = []
    for c in range(nc):
        cnt, first = struct.unpack_from('<HH', d, fe + 12 * nf + 4 * c)
        cycles.append(list(struct.unpack_from(f'<{cnt}H', d, lo + 2 * first)))
    return frames, cycles, pal, tr


def fit(src, w, h):
    """One BTNHOR frame (SRC_H x SRC_W) -> h x w with the frame's right and bottom edges."""
    rw = RIGHT[1] - RIGHT[0]
    mw, mh = w - rw, h - BOTTOM
    tile = FACE[1] - FACE[0]
    cols = [x if x < FACE[1] else FACE[0] + (x - FACE[1]) % tile for x in range(mw)]
    rtile = RIGHT_TILE[1] - RIGHT_TILE[0]
    rows = [y if y < RIGHT_TOP else RIGHT_TILE[0] + (y - RIGHT_TOP) % rtile for y in range(mh)]
    out = np.empty((h, w), src.dtype)
    out[:mh, :mw] = src[:mh][:, cols]
    out[mh:, :mw] = src[SRC_H - BOTTOM:][:, cols]
    out[:mh, mw:] = src[rows][:, RIGHT[0]:RIGHT[1]]
    out[mh:, mw:] = src[SRC_H - BOTTOM:, RIGHT[0]:RIGHT[1]]
    return out


def fits(w, h):
    """A size to fit: smaller than the source, big enough for the edges (not GUIINV's 2x2 placeholder)."""
    return (w, h) != (SRC_W, SRC_H) and 2 * (RIGHT[1] - RIGHT[0]) < w <= 279 and BOTTOM + RIGHT_TOP < h <= SRC_H


def chu_buttons(data):
    """-> [(offset of the BAM resref, w, h)] of the CHU's buttons."""
    nwin, ct, wo = struct.unpack_from('<III', data, 8)
    total = sum(struct.unpack_from('<H', data, wo + 28 * k + 14)[0] for k in range(nwin))
    out = []
    for i in range(total):
        co, cl = struct.unpack_from('<II', data, ct + 8 * i)
        _cid, _x, _y, w, h, typ = struct.unpack_from('<IHHHHB', data, co)
        if typ == 0 and cl >= 22:
            out.append((co + 14, w, h))
    return out


def apply(ovr):
    """Write the fitted BAMs into the override `ovr` and point its CHU buttons at them. -> number of BAMs."""
    path = os.path.join(ovr, SRC)
    if not os.path.exists(path):
        return 0
    frames, cycles, pal, tr = read_bam(path)
    if any(f.shape != (SRC_H, SRC_W) for f, _cx, _cy in frames):
        return 0
    sizes = set(RUNTIME_SIZES)
    for f in sorted(os.listdir(ovr)):
        if not f.lower().endswith('.chu'):
            continue
        p = os.path.join(ovr, f)
        data = bytearray(open(p, 'rb').read())
        changed = False
        for off, w, h in chu_buttons(data):
            ref = bytes(data[off:off + 8]).rstrip(b'\0').decode('latin-1').upper()
            if ref == 'BTNHOR' and fits(w, h):
                data[off:off + 8] = name(w, h).encode().ljust(8, b'\0')
                sizes.add((w, h))
                changed = True
        if changed:
            open(p, 'wb').write(bytes(data))
    for w, h in sorted(sizes):
        fitted = [(fit(f, w, h), cx, cy) for f, cx, cy in frames]
        open(os.path.join(ovr, name(w, h).lower() + '.bam'), 'wb').write(F.write_bam(fitted, cycles, pal, tr))
    return len(sizes)
