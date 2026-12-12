"""Put a rendered 3D area into the build as patch pngs (task area3d-pilot).

    python tools/area3d_apply.py <render.png> <work/ds1/src/areas/D1RG02.yaml> <patches/ds1/areas>

The area art pngs share one palette (tools/plain/areasrc.py). The render is quantized into the palette's free
entries; the entries the area's colour cycles animate (yaml `cycles`, plus 0..15 and 224..255 kept whole) stay
as DS had them, so no rendered pixel starts to cycle. Door tiles (yaml `wed_doors`) keep DS's own pixels in the
tilemap and in _doors.png, remapped to the new palette, so an opened and a closed door still match (a door
modelled in 3D is a later step). The minimap is the render scaled down. The search map is not touched.
Writes <AREA>.png, <AREA>_doors.png and <AREA>_mini.png into the patch folder.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plain import areasrc  # noqa: E402

KEEP = set(range(0, 16)) | set(range(224, 256))      # index 0 and the cycle ranges D1RG02-style areas use


def main():
    render, src_yaml, out = sys.argv[1:4]
    base = os.path.splitext(src_yaml)[0]
    name = os.path.basename(base)
    v = areasrc.parse(open(src_yaml, encoding='utf-8').read(), src_yaml)
    keep = set(KEEP)
    for first, count, _speed in v.get('cycles', []):
        keep |= set(range(first, first + count))
    free = [i for i in range(256) if i not in keep]
    tiles = Image.open(base + '.png')
    doors = Image.open(base + '_doors.png')
    mini = Image.open(base + '_mini.png')
    old_pal = np.array(tiles.getpalette()[:768], np.int32).reshape(256, 3)

    img = Image.open(render).convert('RGB')
    if img.size != tiles.size:
        raise SystemExit(f'{render}: {img.size}, the area is {tiles.size}')
    q = img.quantize(colors=len(free), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    qpal = np.array(q.getpalette()[:len(free) * 3], np.int32).reshape(-1, 3)
    new_pal = old_pal.copy()
    new_pal[free] = qpal
    lut = np.array(free, np.uint8)
    art = lut[np.asarray(q)]

    # Old index -> new: kept entries stay, the rest go to the nearest new colour.
    d = ((old_pal[:, None, :] - qpal[None, :, :]) ** 2).sum(-1)
    remap = lut[d.argmin(1)]
    remap[list(keep)] = list(keep)
    old = np.asarray(tiles)
    w_t = v['wed_tiles'][0]
    door_tiles = {t for _n, ts in v.get('wed_doors', []) for t in ts}
    for t in door_tiles:
        y, x = (t // w_t) * 64, (t % w_t) * 64
        art[y:y + 64, x:x + 64] = remap[old[y:y + 64, x:x + 64]]
    flat = [int(c) for c in new_pal.ravel()]

    def save(a, suffix):
        im = Image.fromarray(a.astype(np.uint8), 'P'); im.putpalette(flat)
        im.save(os.path.join(out, name + suffix + '.png'), optimize=True)

    os.makedirs(out, exist_ok=True)
    save(art, '')
    save(remap[np.asarray(doors)], '_doors')
    pal_img = Image.new('P', (1, 1))      # padded with the first colour so no pad entry is ever nearest
    pal_img.putpalette([int(c) for i in free + [free[0]] * (256 - len(free)) for c in new_pal[i]])
    small = img.resize(mini.size, Image.LANCZOS).quantize(palette=pal_img, dither=Image.Dither.NONE)
    save(lut[np.asarray(small)], '_mini')
    print(f'{name}: {len(free)} free palette entries, {len(door_tiles)} door tiles kept')


if __name__ == '__main__':
    main()
