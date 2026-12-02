"""Dark Sun object sprites -> GemRB creature animations (avatars.2da TYPE 3 = IE_ANI_TWO_FILES).

TYPE 3 layout (CharAnimations::AddTwoFileSuffix): files <PREFIX>G1 (orient 0-9) and <PREFIX>G1E (10-15),
both holding the same 48 cycles = 6 groups x 8 directions (cycle = group*8 + orient/2):
  group 0 walk, 1 stand/attack/default, 2 head-turn, 3 damage, 4 die/get-up, 5 sleep/twitch.
IE direction d = orient/2: 0 S, 1 SW, 2 W, 3 NW, 4 N, 5 NE, 6 E, 7 SE.

Dark Sun SCMD-2 creatures (15 frames): 0 S-stand, 1 N-stand, 2 E-stand, 3-6 S-walk, 7-10 N-walk,
11-14 E-walk; west = mirrored east; diagonals use the E/W frames (dsun-exe-reference SCMD notes).
Their frames decode head-down with dsimg (the RLE row order that is right for scenery and single-image
objects; pc-animation, 2026-12-02: the walk frames' striding legs are at the top), so creature_bam flips them.
DS1 has no die or sleep frames (a dead combatant becomes a corpse scatter), so die is the stand frame then
a lying one (the stand frame turned 90 degrees, head away from the facing), sleep/twitch the lying one;
GemRB plays get-up as the die cycle reversed.

The party figures: OJFF 300-313, the 14 race and sex figures in the portraits' order (human M, F, dwarf M,
F, elf, half-elf (= the humans' BMPs), half-giant, halfling, mul M, thri-kreen F), SCMD 174 = the same
15-frame layout (dsun-exe-reference "The map icon"). Each is a fixed animation rules.PC_ANIM_BASE + figure.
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


def _frame(f, anchor=None, mirror=False, flip=False):
    img = np.frombuffer(bytes(f.px), np.uint8).reshape(f.h, f.w)
    ax, ay = anchor if anchor else (f.w // 2, f.h)
    if flip:
        img = img[::-1, :]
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
            frames.append(_frame(f, mirror=mirror, flip=True))
        return index[k]

    def lying(n, mirror):
        k = (n, mirror, 'lying')
        if k not in index:
            f = src[n] if n < len(src) and not isinstance(src[n], Exception) else src[0]
            big, _ax, _ay = _frame(f, mirror=mirror, flip=True)
            # feet toward the viewer's facing side: rotate so the head points away (left when facing east)
            rot = np.ascontiguousarray(np.rot90(big, 1 if not mirror else -1))
            index[k] = len(frames)
            frames.append((rot, rot.shape[1] // 2, rot.shape[0] - SCALE))
        return index[k]

    walk = [[fid(n, m) for n in w] for _, w, m in _DIRS]
    stand = [[fid(s, m)] for s, _, m in _DIRS]
    # N/S figures lie along the facing's side view (the E frame), mirrored for the west half
    flat = [lying(2, d in (1, 2, 3)) for d in range(8)]
    die = [[s[0], lf] for s, lf in zip(stand, flat)]
    sleep = [[lf] for lf in flat]
    cycles = walk + stand + stand + stand + die + sleep
    return F.write_bam(frames, cycles, pal)


PC_FIGURE_OJFF = 300            # OJFF 300-313: the party figures (see the module docstring)
PC_FIGURES = 14                 # animation IDs rules.PC_ANIM_BASE + figure (rules.pc_figure)


def static_bam(bmp_chunk: bytes, pal, anchor, frame=0) -> bytes:
    """Single-image object (most DS1 NPCs): every cycle shows the same frame."""
    f = dsimg.decode(bmp_chunk, frame)
    frames = [_frame(f, anchor=anchor)]
    return F.write_bam(frames, [[0]] * 48, pal)


def effect_bam(objex, oid: int, pal) -> bytes:
    """One-shot visual effect (REQUEST 17 PLACE_OBJECT, e.g. the teleport flash 8304): one cycle that follows
    the object's SCMD slot-0 sequence (each record's frame at its hot spot) to its stop; GemRB's
    CreateVisualEffect plays a BAM without a VVC once. The shipped effects all have delay 0: one BAM frame
    (1/15 s) per record."""
    import scmd
    oj = objex.get('OJFF', oid)
    xo, yo = struct.unpack_from('<hh', oj, 0)
    bmp, sc = struct.unpack_from('<HH', oj, 12)
    chunk = objex.get('BMP ', bmp)
    seq = []
    if sc:
        starts, recs = scmd.parse(objex.get('SCMD', sc))
        seq = scmd.sequence(recs, starts[0])
    if not seq:
        seq = [(0, 0, False, xo, yo, 0)]
    frames = [_frame(dsimg.decode(chunk, fr), anchor=(hx, hy), mirror=mir) for fr, _dl, mir, hx, hy, _fl in seq]
    return F.write_bam(frames, [list(range(len(frames)))], pal)


def is_creature_sprite(bmp_chunk: bytes, scmd_id: int) -> bool:
    return scmd_id == 2 and dsimg.frame_count(bmp_chunk) >= 15
