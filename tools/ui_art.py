"""Fix-ups of the GemRB demo's placeholder UI art in a built game's override (Stage B, build_game.compile_game).

btnhor.bam  the demo's text button (pause menu, journal tabs, save-name window, character creation): 279x50
            frames whose stone face (x 25-255) has a pointed gold curl at each end. Dark Sun's buttons are plain
            rectangles, and our controls are narrower than 279, so GemRB drew the left curl as a small triangle
            beside every option box and clipped the right one away (user report, task ds-menu-option-triangle).
            trim_btnhor() cuts every frame to the face, 231x50; the palette and frame order stay the demo's.

python tools/ui_art.py IN.bam OUT.bam   trims one BAM (for a look at the result)
"""
import os
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import formats as F

BTNHOR_FACE = (25, 256)       # x range of BTNHOR's face (the gold rim included); the curls lie outside it


def read_bam(data):
    """BAM V1 or BAMC bytes -> (frames [(HxW uint8 indices, cx, cy)], cycles [[frame index]], palette [(r,g,b)],
    transparent index)."""
    if data[:4] == b'BAMC':
        data = zlib.decompress(data[12:])
    assert data[:8] == b'BAM V1  ', data[:8]
    nf, nc, key, fe_off, pal_off, lut_off = struct.unpack_from('<HBBIII', data, 8)
    pal = [struct.unpack_from('<BBB', data, pal_off + 4 * i)[::-1] for i in range(256)]
    cycles = []
    for c in range(nc):
        n, first = struct.unpack_from('<HH', data, fe_off + 12 * nf + 4 * c)
        cycles.append([struct.unpack_from('<H', data, lut_off + 2 * (first + k))[0] for k in range(n)])
    frames = []
    for i in range(nf):
        w, h, cx, cy, off = struct.unpack_from('<HHhhI', data, fe_off + 12 * i)
        rle, p, px = not off & 0x80000000, off & 0x7fffffff, bytearray()
        while len(px) < w * h:
            v = data[p]
            p += 1
            if rle and v == key:
                px += bytes([key]) * (data[p] + 1)
                p += 1
            else:
                px.append(v)
        frames.append((np.frombuffer(bytes(px[:w * h]), np.uint8).reshape(h, w), cx, cy))
    return frames, cycles, pal, key


def btnhor_face(data):
    """The demo's BTNHOR bytes -> BAM V1 bytes of its face only, 231x50. Where a curl joined the face (rows
    BTNHOR_JOIN) its gold blends into the rim, so those rows of the edge columns get row BTNHOR_RIM_ROW's
    (just under the top rim: light edge, gold rim, shadow), a straight rim from top to bottom. The anchor
    stays (0, 0): a button draws its frame at the control's corner, where the face now starts."""
    x0, x1 = BTNHOR_FACE
    frames, cycles, pal, key = read_bam(data)
    out = []
    for img, cx, cy in frames:
        img = img.copy()
        for cols in (slice(x0, x0 + BTNHOR_RIM_W), slice(x1 - BTNHOR_RIM_W - 2, x1)):
            img[BTNHOR_JOIN[0]:BTNHOR_JOIN[1], cols] = img[BTNHOR_RIM_ROW, cols]
        out.append((np.ascontiguousarray(img[:, x0:x1]), cx, cy))
    return F.write_bam(out, cycles, pal, transparent=key)


BTNHOR_JOIN = (8, 42)         # rows where a curl meets the face's side
BTNHOR_RIM_ROW = 4            # a row whose side columns show the plain rim
BTNHOR_RIM_W = 4              # columns of the side rim (left: light, gold, gold, shadow; right: 2 more of shadow)


def trim_btnhor(ovr):
    """Rewrite ovr/btnhor.bam (the demo's, copied in before) without its end curls."""
    path = os.path.join(ovr, 'btnhor.bam')
    data = open(path, 'rb').read()
    open(path, 'wb').write(btnhor_face(data))


if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(btnhor_face(open(sys.argv[1], 'rb').read()))
