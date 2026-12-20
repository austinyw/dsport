"""Dark Sun bitmap chunk decoding (BMP/PORT/ICON/TILE/WALL/CBMP...) and palettes.

Ported from OpenDS image-extract (MIT, VirInvictus/opends), itself from
dsoageofheroes/libgff and dsun_music (both MIT).
"""
import struct


def palette(chunk: bytes):
    """768-byte 6-bit VGA palette -> list of 256 (r,g,b) 8-bit tuples."""
    return [(min(255, chunk[i*3]*4), min(255, chunk[i*3+1]*4), min(255, chunk[i*3+2]*4)) for i in range(256)]


class Frame:
    __slots__ = ('w', 'h', 'kind', 'px')

    def __init__(self, w, h, kind, px):
        self.w, self.h, self.kind, self.px = w, h, kind, px

    def to_image(self, pal, transparent=0):
        from PIL import Image
        im = Image.frombytes('P', (self.w, self.h), bytes(self.px))
        flat = [c for rgb in pal for c in rgb]
        im.putpalette(flat)
        if transparent is not None:
            im.info['transparency'] = transparent
        return im


def frame_count(chunk: bytes) -> int:
    return struct.unpack_from('<H', chunk, 4)[0]


def decode(chunk: bytes, idx: int = 0) -> Frame:
    n = frame_count(chunk)
    if idx >= n:
        raise IndexError(f'frame {idx} >= {n}')
    off, = struct.unpack_from('<I', chunk, 6 + 4*idx)
    w, h = struct.unpack_from('<HH', chunk, off)
    tag = chunk[off+5:off+9]
    if tag == b'PLNR':
        return Frame(w, h, 'PLNR', _plnr(chunk, off, w, h))
    if tag == b'PLAN':
        return Frame(w, h, 'PLAN', _plan(chunk, off, w, h))
    return Frame(w, h, 'RLE', _rle(chunk, off + 4, w, h))


def flipped(f: Frame) -> Frame:
    """The frame with its rows in reverse order."""
    if isinstance(f, Exception):
        return f
    rows = [f.px[r*f.w:(r+1)*f.w] for r in range(f.h)]
    return Frame(f.w, f.h, f.kind, bytearray(b''.join(bytes(r) for r in reversed(rows))))


# Orientation (ds-rle-rows-top-down, 2026-12-20): every encoding decodes upright. An RLE row carries its
# row number and row 0 is the top row in every chunk type (TILE, WALL, BMP, CBMP, ICON, PORT, CMAT), as
# DSUN.EXE's region draw (0x22FD2) uses it; PLNR and PLAN are stored top-down. Proven on DOSBox captures:
# DS1 regions 2A/0B/0A/07 match a fresh render 94-99.8% (43% when `_rle` wrote rows bottom-up and TILE and
# some WALL frames were left that way), and DS2 region 0x32 matches outside the UI.
# `upright`, `decode_upright` and `decode_object` are kept as names for the converters that call them.


def upright(f: Frame, tag: str = 'BMP ') -> Frame:
    """f as decoded: every frame decodes the right way up (the `tag` argument is kept for callers)."""
    return f


def decode_upright(chunk: bytes, idx: int = 0, tag: str = 'BMP ') -> Frame:
    """Frame idx of a chunk, the right way up (the same as `decode`)."""
    return decode(chunk, idx)


def decode_all_upright(chunk: bytes, tag: str = 'BMP '):
    return decode_all(chunk)


def decode_object(chunk: bytes, idx: int = 0) -> Frame:
    """A frame of an object BMP/CBMP (scenery, NPCs, creatures, doors, items' ground sprites, effects),
    upright (the same as `decode`)."""
    return decode(chunk, idx)


def decode_all_objects(chunk: bytes):
    return decode_all(chunk)


def decode_all(chunk: bytes):
    out = []
    for i in range(frame_count(chunk)):
        try:
            out.append(decode(chunk, i))
        except Exception as e:  # one known-bad frame in DS1 corpus
            out.append(e)
    return out


def _rle(b, p, w, h):
    img = bytearray(w*h)
    rows = 0
    while rows < h:
        row = b[p]; p += 1
        if row == 0xFF:
            break
        if row >= h:
            raise ValueError('rle row out of range')
        base = row * w             # row 0 is the top row (see the orientation note above)
        rows += 1
        while True:
            x = b[p]; flags = b[p+1]; clen = b[p+3]; p += 4
            if flags & 1:
                x += 256
            end = p + clen
            i = p
            while i < end:
                code = b[i]; i += 1
                run = code // 2 + 1
                if code & 1 == 0:
                    for _ in range(run):
                        if x < w:
                            img[base + x] = b[i]
                        i += 1; x += 1
                else:
                    v = b[i]; i += 1
                    for _ in range(run):
                        if x < w:
                            img[base + x] = v
                        x += 1
            p = end
            if flags & 0x80:
                break
    return img


class _Bits:
    def __init__(self, data, start):
        self.d = data; self.pos = start * 8

    def get(self, n):
        v = 0
        for _ in range(n):
            byte = self.pos >> 3
            if byte >= len(self.d):
                raise ValueError('bitstream exhausted')
            v = (v << 1) | ((self.d[byte] >> (7 - (self.pos & 7))) & 1)
            self.pos += 1
        return v


def _plnr(b, off, w, h):
    bps = b[off+9]
    if not 1 <= bps <= 8:
        raise ValueError(f'PLNR bps={bps}')
    dsz = 1 << bps
    dic = b[off+10:off+10+dsz]
    bits = _Bits(b, off+10+dsz)
    out = bytearray(w*h)
    last = rem = 0
    for i in range(w*h):
        if rem == 0:
            first = bits.get(bps)
            if first == 0:
                second = bits.get(bps)
                if second == 0:
                    last, rem = 0, 1
                else:
                    rem = second + 2   # run of `last`
            else:
                last, rem = first, 1
        rem -= 1
        out[i] = dic[last] if last < len(dic) else 0
    return out


def _plan(b, off, w, h):
    bps = b[off+9]
    if bps == 0:
        return bytearray(w*h)
    dsz = 1 << bps
    dic = b[off+10:off+10+dsz]
    bits = _Bits(b, off+10+dsz)
    out = bytearray(w*h)
    for i in range(w*h):
        out[i] = dic[bits.get(bps)]
    return out
