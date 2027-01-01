"""Dark Sun region (RGN*.GFF) loading and rendering.

Region = 128x98 grid of 16x16 tiles (2048x1568 px).
  RMAP/MAP : tile id per cell
  GMAP     : bits0-4 wall index (DS1), 0x40 BLOCK, 0x80 blocks LOS
  ETAB     : 8-byte placements {s16 x, s16 y, s8 z, u8 flags, s16 objid}
See ref/opends/docs/reference/region-formats.md.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
import dsimg

W, H, T = 128, 98, 16
GM_WALLMASK, GM_BLOCK, GM_LOS = 0x1F, 0x40, 0x80
# DS2 cells whose sight block the region's master script takes off each time the region loads, before any test
# (UNBLOCK_SIGHT: MAS 56@0x03f9-0x0414, MAS 67@0x0031), and that no script gives back (every REQUEST 12 of DS2 names
# other cells): bars and windows to look through, some of them (43: door 2505) closed doors. region -> cells
SEE_THROUGH = {0x38: {(122, 74), (122, 75), (122, 76), (122, 77)}, 0x43: {(35, 49)}}


class Game:
    """Shared GFFs of one game install."""

    def __init__(self, root):
        self.root = root
        self.ds2 = os.path.exists(game_file(root, 'OBJEX.GFF'))
        self.resource = GFF(game_file(root, 'RESOURCE.GFF'))
        self.gpldata = GFF(game_file(root, 'GPLDATA.GFF'))
        self.objex = GFF(game_file(root, 'OBJEX.GFF' if self.ds2 else 'SEGOBJEX.GFF'))
        self.default_pal = dsimg.palette(self.resource.get('PAL ', 1000))   # UI palette (icons, screens)
        # world palette: DS1 GPLDATA PAL 1 (the desert regions 2-5 use it unchanged); sprites drawn outside
        # a known region (PCs, script-created creatures, spell effects) use it. PAL 1000 differs at 80-127
        # and 224-239, the region-tinted entries, so it drew sprites in UI colours there.
        gp = self.gpldata.types.get('PAL ', {})
        self.world_pal = dsimg.palette(self.gpldata.get('PAL ', 1)) if 1 in gp else self.default_pal

    def region_files(self):
        out = {}
        for f in sorted(os.listdir(self.root)):
            u = f.upper()
            if u.startswith('RGN') and u.endswith('.GFF'):
                out[int(u[3:-4], 16)] = os.path.join(self.root, f)
        return out

    def inline_palette(self, rid):
        """Read a DS2 donor region's PAL without loading its maps or objects."""
        return _inline_palette(GFF(self.region_files()[rid]))


def _inline_palette(gff):
    return dsimg.palette(gff.get('PAL ', next(iter(gff.types['PAL ']))))


class Region:
    def __init__(self, game: Game, rid: int):
        self.game, self.id = game, rid
        self.gff = GFF(game.region_files()[rid])
        t = self.gff.types
        maptag = 'RMAP' if 'RMAP' in t else 'MAP '
        rmid = next(iter(t[maptag]))
        self.map = self.gff.get(maptag, rmid)
        self.gmap = self.gff.get('GMAP', next(iter(t['GMAP'])))
        if game.ds2 and rid in SEE_THROUGH:
            gm = bytearray(self.gmap)
            for x, y in SEE_THROUGH[rid]:
                gm[y * W + x] &= ~GM_LOS & 0xFF
            self.gmap = bytes(gm)
        et = self.gff.get('ETAB', next(iter(t['ETAB']))) if 'ETAB' in t else b''
        self.etab = [struct.unpack_from('<hhbBh', et, i) for i in range(0, len(et) - 7, 8)]
        if 'PAL ' in t:            # DS2: inline palette
            self.pal = _inline_palette(self.gff)
        else:                      # DS1: GPLDATA PAL <region id>; test region 255 uses PAL 1
            gp = game.gpldata.types['PAL ']
            self.pal = dsimg.palette(game.gpldata.get('PAL ', rid if rid in gp else 1))
        self.name = self.gff.get('RNME', next(iter(t['RNME']))).rstrip(b'\0').decode('latin1') if 'RNME' in t else None
        self._tiles = {}

    def tile(self, tid):
        if tid not in self._tiles:
            try:
                self._tiles[tid] = dsimg.decode(self.gff.get('TILE', tid)).px
            except KeyError:
                self._tiles[tid] = None
        return self._tiles[tid]

    def render_indexed(self, walls=True, objects=False, skip=()):
        """Return a bytearray (2048x1568 palette indices) of the background."""
        PW, PH = W*T, H*T
        img = bytearray(PW*PH)
        for cy in range(H):
            for cx in range(W):
                px = self.tile(self.map[cy*W + cx])
                if px is None:
                    continue
                for r in range(T):
                    o = (cy*T + r)*PW + cx*T
                    img[o:o+T] = px[r*T:(r+1)*T]
        if walls and not self.game.ds2:
            for cy in range(H):
                for cx in range(W):
                    w = self.gmap[cy*W + cx] & GM_WALLMASK
                    if w:
                        self._blit_wall(img, PW, PH, cx, cy, w)
        if objects:
            for x, y, z, fl, oid in sorted(self.etab, key=lambda e: e[1]):
                if abs(oid) in skip:
                    continue
                self._blit_obj(img, PW, PH, x, y, z, fl, abs(oid))
        return img

    def wall_frame(self, w):
        try:
            return dsimg.decode_upright(self.game.gpldata.get('WALL', self.id*100 + w - 1), 0, 'WALL')
        except KeyError:
            return None

    def _blit_wall(self, img, PW, PH, cx, cy, w):
        f = self.wall_frame(w)
        if f is None:
            return
        _blit(img, PW, PH, f, wall_x(cx, f), (cy+1)*T - f.h)

    def object_frame(self, oid):
        o = self.game.objex
        try:
            oj = o.get('OJFF', oid)
        except KeyError:
            return None, None
        xo, yo = struct.unpack_from('<hh', oj, 2)    # OJFF +2/+4 anchor (+0 is the flags word)
        bmp, = struct.unpack_from('<H', oj, 12)
        try:
            f = dsimg.decode_object(o.get('BMP ', bmp))
        except Exception:
            return None, None
        return f, (xo, yo)

    def _blit_obj(self, img, PW, PH, x, y, z, fl, oid):
        f, offs = self.object_frame(oid)
        if f is None:
            return
        _blit(img, PW, PH, f, x - offs[0], y - offs[1] - z, mirror=bool(fl & 0x80))


def wall_x(cx, f):
    """Left edge of a DS1 wall frame on cell column cx: DSUN.EXE (0x22FD2) centres it on the cell and
    stands it on the cell's bottom edge (ds-rle-rows-top-down; 9 of 664 walls are 15 wide)."""
    return cx*T + 8 - f.w // 2


def _blit(img, PW, PH, f, x0, y0, mirror=False):
    for r in range(f.h):
        yy = y0 + r
        if not 0 <= yy < PH:
            continue
        row = f.px[r*f.w:(r+1)*f.w]
        if mirror:
            row = row[::-1]
        base = yy*PW
        for c, v in enumerate(row):
            if v and 0 <= x0 + c < PW:
                img[base + x0 + c] = v


def to_png(indices, pal, path, w=W*T, h=H*T, scale=1):
    from PIL import Image
    im = Image.frombytes('P', (w, h), bytes(indices))
    im.putpalette([c for rgb in pal for c in rgb])
    im = im.convert('RGB')
    if scale != 1:
        im = im.resize((w*scale, h*scale), Image.NEAREST)
    im.save(path)
    return im


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('game'); ap.add_argument('region', help='hex id or "all"')
    ap.add_argument('-o', default='.'); ap.add_argument('--objects', action='store_true')
    a = ap.parse_args()
    g = Game(a.game)
    ids = sorted(g.region_files()) if a.region == 'all' else [int(a.region, 16)]
    os.makedirs(a.o, exist_ok=True)
    for rid in ids:
        r = Region(g, rid)
        p = os.path.join(a.o, f'rgn{rid:02x}{"_obj" if a.objects else ""}.png')
        to_png(r.render_indexed(objects=a.objects), r.pal, p)
        print(p, r.name or '', len(r.etab), 'placements')
