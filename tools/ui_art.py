"""Reads a BAM V1 into frames, cycles and palette."""
import os
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ie import formats as F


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
