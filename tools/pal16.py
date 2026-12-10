"""Write gemrb/override/pal16.png: GemRB's demo pal16 (the clown-colour gradients, 12 colours a row, lightest
first) with Dark Sun rows appended after its 88.

usage: pal16.py [demo pal16.png]   (default: the GemRB install's demo/override/pal16.png)

The demo's natural ramps are rows 0-7 only (pale, grey, olive, tan, dark brown, light blue, blue, green); rows
8-87 are test gradients. GemRB sizes its palette table by the image height (Interface::LoadPalette), so rows
past 87 are usable colour-stat values. Ours (DS_ROWS):
  88 sandy orange: thri-kreen chitin (skin role)            (sprite3d-thrikreen-arms-colour)
  89 rust orange-brown: thri-kreen carapace and joints (minor role)
build_game.py copies gemrb/override after the demo's files, so this file replaces the demo's.
"""
import os, sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gemrb', 'override', 'pal16.png')
# row: (lightest, middle, darkest) RGB; the 12 shades run lightest -> middle -> darkest
DS_ROWS = {
    88: ((252, 210, 138), (206, 122, 46), (62, 28, 8)),
    89: ((224, 146, 76), (150, 72, 26), (38, 15, 5)),
}


def ramp(light, mid, dark, n=12):
    out = []
    for i in range(n):
        t = i / (n - 1) * 2
        a, b, u = (light, mid, t) if t <= 1 else (mid, dark, t - 1)
        out.append(tuple(round(x + (y - x) * u) for x, y in zip(a, b)) + (255,))
    return out


def main(demo):
    src = Image.open(demo).convert('RGBA')
    rows = max(src.height, max(DS_ROWS) + 1)
    img = Image.new('RGBA', (src.width, rows), (0, 0, 0, 255))
    img.paste(src, (0, 0))
    for r, stops in DS_ROWS.items():
        for x, c in enumerate(ramp(*stops, n=src.width)):
            img.putpixel((x, r), c)
    img.save(OUT)
    print(f'{OUT}: {img.width}x{img.height}, DS rows {sorted(DS_ROWS)}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(paths.GEMRB_DATA, 'demo', 'override', 'pal16.png'))
