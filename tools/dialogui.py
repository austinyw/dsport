"""Dark Sun dialog window art -> GemRB message window backgrounds (task dialog-window-look).

Dark Sun draws its dialog in WIND 3007 over BMP 3007 (RESOURCE.GFF, palette PAL 1000): a 320x58
stone panel with a dark bevelled rim and rounded corners at rows 142-199 of a 320x200 frame
(index 0 = transparent). The original shows two such panels: the speaker's portrait and words at the
top of the screen, "WHAT DO YOU SAY?" and the replies at the bottom.

GemRB writes the speaker's words, the portrait and the replies into one TextArea (MsgSys), so we use
one panel at the bottom of the screen: the panel is scaled by SCALE (nearest neighbour, like the font)
and nine-sliced to each size the message window takes (DSDialogUI.py): corners and rim come from the
art, edges and centre are tiled. GemRB reads PNG for MOS.

Called by build_game.extract (Stage A); standalone: dialogui.py <game dir> <out dir>
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF
import dsimg

BMP, TOP, ROWS = 3007, 142, 58      # the panel inside BMP 3007
SCALE = 3                           # 320x200 -> 960 px, the font uses 2 (fonts.SCALE)
RIM = 8                             # unscaled corner/rim size kept as is by the nine-slice
# The message window's heights (closed, dialog open), see DSDialogUI.SIZES. GemRB blits a window
# background unscaled, so there is one panel per screen width: DSP<w> and DSPD<w> (task widescreen);
# DSDialogUI takes the widest that fits the screen and centres it.
HEIGHTS = {'DSP': 156, 'DSPD': 300}
WIDTHS = (1024, 1280, 1366, 1600, 1920, 2560)
SIZES = {f'{p}{w}': (w, h) for p, h in HEIGHTS.items() for w in WIDTHS}


def panel_art(game_dir):
    """-> RGBA PIL image of the 320x58 panel."""
    res = GFF(os.path.join(game_dir, 'RESOURCE.GFF'))
    pal = dsimg.palette(res.get('PAL ', 1000))
    im = dsimg.decode(res.get('BMP ', BMP)).to_image(pal).convert('RGBA')
    return im.crop((0, TOP, im.width, TOP + ROWS))


def nine_slice(art, w, h, scale=SCALE, rim=RIM):
    from PIL import Image
    a = art.resize((art.width * scale, art.height * scale), Image.NEAREST)
    b = rim * scale
    aw, ah = a.size
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))

    def tile(src, x0, y0, x1, y1):
        """Fill out[x0:x1, y0:y1] with src repeated."""
        sw, sh = src.size
        for y in range(y0, y1, sh):
            for x in range(x0, x1, sw):
                piece = src.crop((0, 0, min(sw, x1 - x), min(sh, y1 - y)))
                out.paste(piece, (x, y))

    cx0, cy0, cx1, cy1 = b, b, aw - b, ah - b           # centre of the art
    tile(a.crop((cx0, cy0, cx1, cy1)), b, b, w - b, h - b)
    tile(a.crop((cx0, 0, cx1, b)), b, 0, w - b, b)                 # top rim
    tile(a.crop((cx0, cy1, cx1, ah)), b, h - b, w - b, h)          # bottom rim
    tile(a.crop((0, cy0, b, cy1)), 0, b, b, h - b)                 # left rim
    tile(a.crop((cx1, cy0, aw, cy1)), w - b, b, w, h - b)          # right rim
    for sx, sy, dx, dy in ((0, 0, 0, 0), (cx1, 0, w - b, 0), (0, cy1, 0, h - b), (cx1, cy1, w - b, h - b)):
        out.paste(a.crop((sx, sy, sx + b, sy + b)), (dx, dy))
    return out


def main(game_dir, out_dir):
    art = panel_art(game_dir)
    for ref, (w, h) in SIZES.items():
        nine_slice(art, w, h).save(os.path.join(out_dir, ref.lower() + '.png'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
