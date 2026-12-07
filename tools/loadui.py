"""Dark Sun area load screen art (task area-load-picture) -> PNGs for GUIScripts/darksun/LoadScreen.py.

DS2's region-change picture (confirmed by the user, 2026-12-01): RESOURCE.GFF BMP 11004, a clawed hand
holding a glowing orb (320x200), with PAL 1002. (BMP 11015 is a variant without the background, framed
differently; not used.) In DS2 the orb does not move: a progress bar runs left to right along the bottom
and fills the orb as it advances. DS1 shows nothing on a region change; the port shows the DS2 art in the
DS1 game too (art-sets decision, like the DS2 portraits).

GemRB reports load progress only through a control's value (Interface::LoadProgress -> "LOAD_PROG"), and
GUIScript cannot create a Progressbar or clip a picture, so the screen is a set of whole frames, one per
STEPS-th of progress: frame k has the bar k/STEPS full and the orb lit from the bottom up to k/STEPS
(the unlit part dimmed). LoadScreen.py swaps the window background to the frame for the current progress.
  DSLD<k>.png   3x, 960x600 (720p+ screens)
  DSLD<k>S.png  2x, 640x400 (smaller screens)
Without a DS2 install nothing is written and LoadScreen.py shows nothing (as DS1 did).

Called by build_game.extract (Stage A); standalone: loadui.py <DS2 dir> <out override dir>
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import game_file

PIC, PAL = 11004, 1002
STEPS = 10
SCALES = (('DSLD{}', 3), ('DSLD{}S', 2))
ORB = (138, 144, 48)                     # centre x, y and radius of the orb in BMP 11004 (upright)
DIM = 0.35                                # brightness of the part of the orb not filled yet
BAR = (16, 191, 304, 196)                 # x0, y0, x1, y1 of the bar track (in the dark bottom margin)
TRACK, EDGE, FILL = (28, 16, 12), (90, 52, 34), (236, 124, 44)


def decode(game_dir):
    """BMP 11004 with PAL 1002 as an RGB PIL image (320x200), or None without a DS2 RESOURCE.GFF."""
    from gff import GFF
    import dsimg
    path = game_file(game_dir or '', 'RESOURCE.GFF')
    if not os.path.exists(path):
        return None
    res = GFF(path)
    # 11004 stores its RLE rows top-down like the object BMPs: plain decode() draws it upside down
    # (ds1-loadscreen-upside-down; upright = DS2 capture 004, the dragon's head above the hand and orb)
    return dsimg.flipped(dsimg.decode(res.get('BMP ', PIC))).to_image(dsimg.palette(res.get('PAL ', PAL)),
                                                       transparent=None).convert('RGB')


def frame(pic, k):
    """Frame k of STEPS: the bar and the orb fill at k/STEPS."""
    import numpy as np
    from PIL import Image
    a = np.asarray(pic).astype(np.float32)
    h, w = a.shape[:2]
    cx, cy, r = ORB
    ys, xs = np.mgrid[0:h, 0:w]
    # the orb's glowing (red-dominant) pixels inside its circle; the claws over it stay as they are
    orb = ((xs - cx) ** 2 + (ys - cy) ** 2 <= r * r) & (a[..., 0] > a[..., 1] + 30)
    lit_from = cy + r - (2 * r) * k / STEPS               # rows at or below this are filled
    a[orb & (ys < lit_from)] *= DIM
    x0, y0, x1, y1 = BAR
    a[y0:y1, x0:x1] = EDGE
    a[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = TRACK
    fx = x0 + 1 + round((x1 - x0 - 2) * k / STEPS)
    a[y0 + 1:y1 - 1, x0 + 1:fx] = FILL
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGB')


def main(game_dir, out):
    """Write DSLD<k>[S].png for k = 0..STEPS into out; return the number of frames (0 without DS2)."""
    from PIL import Image
    pic = decode(game_dir)
    if pic is None:
        print(f'loadui: skipped, no RESOURCE.GFF in {game_dir}')
        return 0
    os.makedirs(out, exist_ok=True)
    for k in range(STEPS + 1):
        im = frame(pic, k)
        for fmt, s in SCALES:
            im.resize((im.width * s, im.height * s), Image.NEAREST).save(os.path.join(out, fmt.format(k) + '.png'))
    print(f'loadui: {STEPS + 1} load screen frames (BMP {PIC}, PAL {PAL}) from {game_dir}')
    return STEPS + 1


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
