"""FLAG1.bam: the map-note markers GemRB's area map draws (task map-note-flags).

Every IE_GUI_MAP control loads FLAG1.bam (GUIScript.cpp, CreateView, IE_GUI_MAP). MapControl draws a note
with GetFrame(0, mn.color), i.e. frame 0 of cycle `mn.color` (GetFrame takes index, cycle), centred on
the note (the BAM anchor is ignored), and takes half the width of frame 0 of cycle 0 as the click radius
for notes; a missing frame falls back to a 12x10 ellipse. DS1 has no map notes, so the frames are drawn
here: a small pennant on a pole, one cycle per MapNote::GetColor entry (0 black .. 8 dark green; the GUIScript
docs say 0-7, the engine table has 9).

Usage: mapflags.py <out dir>   (writes flag1.bam)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

RESREF = 'FLAG1'
W, H = 13, 15
# Core/Map.cpp MapNote::GetColor order; ColorBlack is lifted so the flag stays visible on dark maps
COLOURS = [(40, 40, 40), (160, 160, 160), (160, 60, 200), (40, 190, 40), (230, 130, 20),
           (210, 30, 30), (50, 90, 230), (20, 30, 120), (20, 100, 30)]
POLE = (70, 45, 20, 255)
OUTLINE = (0, 0, 0, 255)


def frame(rgb):
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 0, 2, H - 1), fill=POLE)                              # the pole
    d.polygon([(3, 0), (W - 1, 3), (3, 7)], fill=rgb + (255,), outline=OUTLINE)   # the pennant
    d.rectangle((0, H - 2, 4, H - 1), fill=POLE)                          # the foot
    return im


def main(out_dir):
    from storeui import _write_bam
    path = os.path.join(out_dir, RESREF.lower() + '.bam')
    _write_bam(path, [frame(c) for c in COLOURS], [[i] for i in range(len(COLOURS))])
    return path


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(main(sys.argv[1]))
