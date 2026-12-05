"""Dark Sun's font -> a GemRB BAM font.

The games ship one font: RESOURCE.GFF FONT 100 (DS1 and DS2 identical, 8299 bytes).
Layout (opends file-formats.md, from DarkSunTools FontResourceCodec): 264-byte header, +2 = glyph height (9),
+8..263 an identity byte map; 256 u16 LE glyph offsets at 264; each glyph = u16 width + width*height bytes.
Pixel values: 0 clear, 254 ink (the engine recolours it: white, yellow, orange text), 20 shadow
(PAL 1000: 56,56,84). Codes 128+ are CP437 (accented letters); the game's own text is 7-bit.

GemRB BAM font (BAMFontManager): cycle c holds the glyph of character c+1 (frame 0); the frame heights of
cycles 0 and 1 give the baseline and line height; glyph top = baseline - frame cy. Text colour is a COLOR_MOD
multiply, so ink is white and the shadow keeps its colour (darkened by the text colour, as close as GemRB gets).
GemRB cannot scale BAM fonts: glyphs are scaled by SCALE (nearest neighbour) here.

Usage: fonts.py <game dir> <out dir>   (writes DSFONT.bam)
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
from ie import formats as F

RESREF = 'DSFONT'
SCALE = 2            # 320x200 original vs. GemRB's 1024x768 window and demo-sized controls; 3 overflows them
INK, SHADOW = 254, 20
PAL = [(0, 255, 0)] * 256
PAL[1] = (255, 255, 255)                               # ink
PAL[2] = (56, 56, 84)                                  # shadow, PAL 1000 index 20


def glyphs(chunk: bytes):
    """-> (height, {code: HxW uint8 of 0 clear / 1 ink / 2 shadow}) for every glyph with a width."""
    h = chunk[2]
    offs = struct.unpack_from('<256H', chunk, 264)
    out = {}
    for code, o in enumerate(offs):
        w = struct.unpack_from('<H', chunk, o)[0]
        if not w:
            continue
        raw = np.frombuffer(chunk, np.uint8, w * h, o + 2).reshape(h, w)
        g = np.zeros_like(raw)
        g[raw == INK] = 1
        g[raw == SHADOW] = 2
        out[code] = g
    return h, out


def unicode_map(codes):
    """Game code -> the character GemRB asks for: ASCII as is, CP437 128+ to its Latin-1 code point (others dropped)."""
    m = {}
    for c in codes:
        u = c if c < 128 else ord(bytes([c]).decode('cp437'))
        if 1 < u < 256 and not (c >= 128 and u < 160):
            m[u] = c
    return m


def font_bam(chunk: bytes, scale=SCALE) -> bytes:
    h, gl = glyphs(chunk)
    H = h * scale
    frames = [(np.zeros((H, 1), np.uint8), 0, H)]      # frame 0: empty; its height = baseline = line height
    index = {}
    for u, c in sorted(unicode_map(gl).items()):
        g = gl[c].repeat(scale, 0).repeat(scale, 1)
        index[u] = len(frames)
        frames.append((g, 0, H))
    # GemRB draws a tab as the font's glyph for 9 (TTF fonts have a wide one): four blank spaces
    index[9] = len(frames)
    frames.append((np.zeros((H, 4 * gl[32].shape[1] * scale), np.uint8), 0, H))
    cycles = [[index.get(code, 0)] for code in range(1, 256)]   # cycle k = character k+1; 0, 1 (chars 1, 2) = metrics
    cycles[0] = cycles[1] = [0]
    return F.write_bam(frames, cycles, PAL)


def main(game_dir, out_dir, scale=SCALE):
    chunk = GFF(game_file(game_dir, 'RESOURCE.GFF')).get('FONT', 100)
    path = os.path.join(out_dir, RESREF + '.bam')
    open(path, 'wb').write(font_bam(chunk, scale))
    return path


if __name__ == '__main__':
    print(main(sys.argv[1], sys.argv[2]))
