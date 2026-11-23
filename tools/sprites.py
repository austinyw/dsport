"""Dark Sun object sprites -> GemRB creature animations (avatars.2da TYPE 3 = IE_ANI_TWO_FILES).

TYPE 3 layout (CharAnimations::AddTwoFileSuffix): files <PREFIX>G1 (orient 0-9) and <PREFIX>G1E (10-15),
both holding the same 48 cycles = 6 groups x 8 directions (cycle = group*8 + orient/2):
  group 0 walk, 1 stand/attack/default, 2 head-turn, 3 damage, 4 die/get-up, 5 sleep/twitch.
IE direction d = orient/2: 0 S, 1 SW, 2 W, 3 NW, 4 N, 5 NE, 6 E, 7 SE.

Dark Sun SCMD-2 creatures (15 frames): 0 S-stand, 1 N-stand, 2 E-stand, 3-6 S-walk, 7-10 N-walk,
11-14 E-walk; west = mirrored east; diagonals use the E/W frames (dsun-exe-reference SCMD notes).
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import dsimg
from ie import formats as F

SCALE = 3
# per IE direction: (stand frame, walk frames, mirrored)
_DIRS = [(0, [3, 4, 5, 6], False),       # S
         (2, [11, 12, 13, 14], True),    # SW
         (2, [11, 12, 13, 14], True),    # W
         (2, [11, 12, 13, 14], True),    # NW
         (1, [7, 8, 9, 10], False),      # N
         (2, [11, 12, 13, 14], False),   # NE
         (2, [11, 12, 13, 14], False),   # E
         (2, [11, 12, 13, 14], False)]   # SE


def _frame(f, anchor=None, mirror=False):
    img = np.frombuffer(bytes(f.px), np.uint8).reshape(f.h, f.w)
    ax, ay = anchor if anchor else (f.w // 2, f.h)
    if mirror:
        img = img[:, ::-1]
        ax = f.w - ax
    big = np.kron(img, np.ones((SCALE, SCALE), np.uint8))
    return big, ax * SCALE, ay * SCALE


def creature_bam(bmp_chunk: bytes, pal) -> bytes:
    """SCMD-2 style 15-frame creature."""
    src = dsimg.decode_all(bmp_chunk)
    frames, index = [], {}

    def fid(n, mirror):
        k = (n, mirror)
        if k not in index:
            f = src[n] if n < len(src) and not isinstance(src[n], Exception) else src[0]
            index[k] = len(frames)
            frames.append(_frame(f, mirror=mirror))
        return index[k]

    walk = [[fid(n, m) for n in w] for _, w, m in _DIRS]
    stand = [[fid(s, m)] for s, _, m in _DIRS]
    cycles = walk + stand + stand + stand + stand + stand
    return F.write_bam(frames, cycles, pal)


def static_bam(bmp_chunk: bytes, pal, anchor, frame=0) -> bytes:
    """Single-image object (most DS1 NPCs): every cycle shows the same frame."""
    f = dsimg.decode(bmp_chunk, frame)
    frames = [_frame(f, anchor=anchor)]
    return F.write_bam(frames, [[0]] * 48, pal)


def is_creature_sprite(bmp_chunk: bytes, scmd_id: int) -> bool:
    return scmd_id == 2 and dsimg.frame_count(bmp_chunk) >= 15
