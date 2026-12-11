"""Crop style-reference images from installed Infinity Engine games for the art pipeline (art-style-spec).

    python tools/art_refs.py [--out DIR] [--list]

Reads each area's WED and TIS straight from the game's CHITIN.KEY and BIFs (BIFF V1, BIF V1.0 and BIFC V1.0)
and writes one PNG crop per entry of `art/style.json`'s `style_refs` to DIR (default the spec's
`style_ref_dir`, outside the repo). The crops are references for IP-Adapter at run time only: they are never
committed, shipped or used as training data (art-painted-comfyui-install, 2026-12-08).
"""
import json
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TYPE_WED, TYPE_TIS = 0x3e9, 0x3eb


def find_ci(root, rel):
    """ROOT/REL matched case-insensitively, also under the CD folders the game's ini names: CD2, CD3... (IWD)
    or data/ (BG2 and PST, whose CDn:= entries all point there)."""
    parts = rel.replace(':', '').replace('\\', '/').split('/')
    subs = [d for d in sorted(os.listdir(root)) if d.lower().startswith('cd') or d.lower() == 'data']
    for base in [root] + [os.path.join(root, d) for d in subs]:
        cur = base
        for p in parts:
            hit = next((e for e in os.listdir(cur) if e.lower() == p.lower()), None) if os.path.isdir(cur) else None
            if hit is None:
                break
            cur = os.path.join(cur, hit)
        else:
            return cur
    return None


class Game:
    def __init__(self, root):
        self.root = root
        key = open(find_ci(root, 'chitin.key'), 'rb').read()
        assert key[:8] == b'KEY V1  ', key[:8]
        nbif, nres, obif, ores = struct.unpack_from('<IIII', key, 8)
        self.bifs = []
        for i in range(nbif):
            _, noff, nlen, _ = struct.unpack_from('<IIHH', key, obif + 12 * i)
            self.bifs.append(key[noff:noff + nlen].rstrip(b'\0').decode('latin-1'))
        self.res = {}
        for i in range(nres):
            name, typ, loc = struct.unpack_from('<8sHI', key, ores + 14 * i)
            self.res[(name.rstrip(b'\0').decode('latin-1').upper(), typ)] = loc
        self._cache = {}

    def bif(self, idx):
        if idx not in self._cache:
            path = find_ci(self.root, self.bifs[idx])
            if path is None:
                raise FileNotFoundError(f'{self.bifs[idx]} not under {self.root}')
            b = open(path, 'rb').read()
            if b[:8] == b'BIF V1.0':          # one zlib stream
                nlen, = struct.unpack_from('<I', b, 8)
                b = zlib.decompress(b[12 + nlen + 8:])
            elif b[:8] == b'BIFCV1.0':        # zlib blocks
                out, pos = [], 12
                while pos < len(b):
                    _, clen = struct.unpack_from('<II', b, pos)
                    out.append(zlib.decompress(b[pos + 8:pos + 8 + clen]))
                    pos += 8 + clen
                b = b''.join(out)
            assert b[:8] == b'BIFFV1  ', (path, b[:8])
            self._cache[idx] = b
        return self._cache[idx]

    def get(self, name, typ):
        loc = self.res[(name.upper(), typ)]
        b = self.bif(loc >> 20)
        nfiles, nts, off = struct.unpack_from('<III', b, 8)
        if typ == TYPE_TIS:
            want = (loc >> 14) & 0x3f
            for i in range(nts):
                tloc, toff, cnt, size, _ = struct.unpack_from('<IIIIH', b, off + 16 * nfiles + 20 * i)
                if (tloc >> 14) & 0x3f == want:
                    return b[toff:toff + cnt * size], cnt, size
        else:
            want = loc & 0x3fff
            for i in range(nfiles):
                floc, foff, size, _ = struct.unpack_from('<IIIH', b, off + 16 * i)
                if floc & 0x3fff == want:
                    return b[foff:foff + size]
        raise KeyError(name)


def area_image(game, area, x0, y0, w, h):
    """RGB array of AREA's base overlay, tiles x0..x0+w-1, y0..y0+h-1 (64 px tiles)."""
    wed = game.get(area, TYPE_WED)
    assert wed[:8] == b'WED V1.3', wed[:8]
    ooff, = struct.unpack_from('<I', wed, 16)
    tw, th, tis, _, _, tmap, tlook = struct.unpack_from('<HH8sHHII', wed, ooff)
    data, cnt, size = game.get(tis.rstrip(b'\0').decode('latin-1'), TYPE_TIS)
    assert size == 5120, f'{area}: tile size {size} (only paletted TIS V1 is read)'
    w, h = min(w, tw - x0), min(h, th - y0)
    img = np.zeros((h * 64, w * 64, 3), np.uint8)
    for ty in range(h):
        for tx in range(w):
            start, = struct.unpack_from('<H', wed, tmap + 10 * ((y0 + ty) * tw + x0 + tx))
            tile, = struct.unpack_from('<H', wed, tlook + 2 * start)
            t = data[tile * size:(tile + 1) * size]
            pal = np.frombuffer(t[:1024], np.uint8).reshape(256, 4)[:, 2::-1]   # BGRA -> RGB
            img[ty * 64:(ty + 1) * 64, tx * 64:(tx + 1) * 64] = pal[np.frombuffer(t[1024:], np.uint8)].reshape(64, 64, 3)
    return img


def main(argv):
    spec = json.load(open(os.path.join(HERE, '..', 'art', 'style.json'), encoding='utf-8'))
    out = argv[argv.index('--out') + 1] if '--out' in argv else spec['style_ref_dir']
    os.makedirs(out, exist_ok=True)
    games = {}
    for r in spec['style_refs']:
        path = os.path.join(out, r['file'])
        if '--list' in argv:
            print(path, 'ok' if os.path.exists(path) else 'missing')
            continue
        g = games.setdefault(r['game'], Game(r['game']))
        x, y, w, h = r['tiles']
        img = area_image(g, r['area'], x, y, w, h)
        Image.fromarray(img).save(path)
        key = int(np.all(img == (0, 255, 0), axis=2).sum())    # the engine's transparency green (animation holes)
        print(f"{path}  {img.shape[1]}x{img.shape[0]}  ({r['area']} of {os.path.basename(r['game'])})"
              + (f'  WARNING: {key} px of key green, pick other tiles' if key else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
