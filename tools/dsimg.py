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


# Orientation (image-orientation-by-encoding, 2026-12-08): it follows the frame's encoding, not the game.
# `_rle` writes rows bottom-up, which is right only for map TILE chunks and some DS1 WALL frames (wall_upright); every other RLE frame
# (BMP, CBMP, ICON, PORT, CMAT in all three games) comes out upside down and must be flipped. PLNR and PLAN
# frames (most of DS2's and DSO's art) are stored top-down and come out upright as decoded. Checked on
# unflipped sheets: DS2 RESOURCE BMP 11000-11174 (every RLE one upside down, every PLNR/PLAN one upright),
# DSO OBJEX BMP (PLNR throne/lamps upright, RLE figures upside down), DS1 everything RLE.
BOTTOM_UP_TAGS = frozenset({'TILE', 'WALL'})


def _opaque(f: Frame, row: int) -> int:
    return sum(1 for v in f.px[row*f.w:(row+1)*f.w] if v)


def wall_upright(f: Frame) -> Frame:
    """A DS1 WALL frame the right way up. WALL chunks mix both row orders (ds1-canyon-edges-upside-down,
    2026-12-11): most (529 of 664, e.g. D1RG02's canyon rims, whose stream starts with a 1-pixel tip) are
    stored top-down, some (D1RG03's brick wall 17, which only joins the tile bricks beside it as decoded)
    bottom-up, and no header or GMAP bit tells them apart. A wall stands on its cell's bottom edge, so its
    foot row is at least as wide as its top: flip when the decoded bottom row is narrower than the top row."""
    if isinstance(f, Exception) or f.kind != 'RLE' or _opaque(f, f.h - 1) >= _opaque(f, 0):
        return f
    return flipped(f)


def upright(f: Frame, tag: str = 'BMP ') -> Frame:
    """f the right way up: an RLE frame flipped unless `tag` is a bottom-up type (TILE; WALL by wall_upright)."""
    if isinstance(f, Exception) or f.kind != 'RLE':
        return f
    if tag.strip() == 'WALL':
        return wall_upright(f)
    if tag.strip() in BOTTOM_UP_TAGS:
        return f
    return flipped(f)


def decode_upright(chunk: bytes, idx: int = 0, tag: str = 'BMP ') -> Frame:
    """Frame idx of a chunk of type `tag`, the right way up (see BOTTOM_UP_TAGS)."""
    return upright(decode(chunk, idx), tag)


def decode_all_upright(chunk: bytes, tag: str = 'BMP '):
    return [upright(f, tag) for f in decode_all(chunk)]


def decode_object(chunk: bytes, idx: int = 0) -> Frame:
    """A frame of an object BMP/CBMP (scenery, NPCs, creatures, doors, items' ground sprites, effects),
    upright: DS1's RLE frames flipped, DS2/DSO's PLNR/PLAN frames as decoded (sprite-orientation-audit,
    2026-12-02, found the RLE flip on DS1, where every object is RLE; it was applied to every encoding
    until image-orientation-by-encoding)."""
    return decode_upright(chunk, idx)


def decode_all_objects(chunk: bytes):
    return decode_all_upright(chunk)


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
        base = (h - row - 1) * w   # bottom-up: right for TILE/WALL only, see upright()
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
