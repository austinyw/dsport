"""Dark Sun object sprites -> GemRB creature animations.

Creatures and the party figures: avatars.2da TYPE 21 = IE_ANI_TWO_FILES_5, files <PREFIX>G1 and <PREFIX>G2
(creature_bam: 9 orientations per stance, GemRB mirrors the east half). Static objects: TYPE 3 =
IE_ANI_TWO_FILES (CharAnimations::AddTwoFileSuffix), files <PREFIX>G1 and <PREFIX>G1E holding the same
48 cycles = 6 groups x 8 directions (cycle = group*8 + orient/2).
IE direction d = orient/2: 0 S, 1 SW, 2 W, 3 NW, 4 N, 5 NE, 6 E, 7 SE.

Dark Sun SCMD-2 creatures (15 frames): 0 S-stand, 1 N-stand, 2 E-stand, 3-6 S-walk, 7-10 N-walk,
11-14 E-walk; west = mirrored east; diagonals use the E/W frames (dsun-exe-reference SCMD notes).
Like every SEGOBJEX object BMP their rows are stored top-down, so all converters here decode them with
dsimg.decode_object (sprite-orientation-audit, 2026-12-02).
DS1 has no die or sleep frames (a dead combatant becomes a corpse scatter), so die is the stand frame then
a lying one (the stand frame turned 90 degrees, head away from the facing), sleep/twitch the lying one;
GemRB plays get-up as the die cycle reversed.
Attacks: an SCMD record with flag 0x20 draws its frame from the combat BMP, BMP number + 1 (combat_chunk);
creature_bam builds the attack cycles from the SCMD's action 4 (melee) and 5 (ranged) slots.

The party figures: OJFF 300-313, the 14 race and sex figures in the portraits' order (human M, F, dwarf M,
F, elf, half-elf (= the humans' BMPs), half-giant, halfling, mul M, thri-kreen F), SCMD 174 = the same
15-frame layout (dsun-exe-reference "The map icon"). Each is a fixed animation rules.PC_ANIM_BASE + figure.
DS2 keeps its own figures at the same OJFF 300-313 in the same order (half-elves have their own BMPs), but
with 11-15 frames in another order: its SCMD (keyed by the BMP number, not the OJFF's +14, which is 0)
gives stand and walk, and its CBMP (same number) is the combat BMP (ds2-party-figures, 2026-12-03).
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


# GemRB cycle c (0-8: S, SSW, SW, WSW, W, WNW, NW, NNW, N; TYPE 21 mirrors 9-15) -> IE direction in _DIRS
_NINE = [0, 0, 1, 2, 2, 2, 3, 4, 4]
# IE direction -> the DS1 SCMD facing whose slot it plays (stand table DS:118C: NE/SE -> E, SW/NW -> W)
_FACING = {0: 'S', 1: 'W', 2: 'W', 3: 'W', 4: 'N', 5: 'E', 6: 'E', 7: 'E'}
MELEE, RANGED = 4, 5                  # SCMD actions (dsun-exe-reference "The combat screen")
COMBAT_FRAMES = (9, 14)               # a combat BMP (BMP + 1) has 9 (melee), 11-12 (+ ranged) or 14 frames


def combat_chunk(objex, bmp):
    """The object's combat BMP, which SCMD records with flag 0x20 draw from, or None. DS2: the CBMP chunk with
    the BMP's number (ds2-party-figures). DS1: BMP number + 1 (the melee frames S 0-2, N 3-5, E 6-8, ranged
    9-11; checked on all 85 SCMD 2/174 sprites, 2026-12-03)."""
    if bmp in objex.types.get('CBMP', {}):
        return objex.get('CBMP', bmp)
    if bmp + 1 not in objex.types['BMP ']:
        return None
    chunk = objex.get('BMP ', bmp + 1)
    lo, hi = COMBAT_FRAMES
    return chunk if lo <= dsimg.frame_count(chunk) <= hi else None


def unused_combat_frames(slots, ncombat):
    """The combat-sheet frames (flag 0x20) that no slot of the parsed SCMD `slots` draws, ascending."""
    import scmd
    starts, recs = slots
    used = set()
    for st in starts:
        if st != 0xFFFF:
            used |= {fr for fr, _d, _m, _x, _y, fl in scmd.sequence(recs, st) if fl & 0x20}
    return sorted(set(range(ncombat)) - used)


def creature_bam(bmp_chunk: bytes, pal, combat=None, scmd_chunk=None, poses=False, fall=False, hot_y=False,
                 party=False, cycles=()):
    """SCMD-2 style 15-frame creature -> (G1, G2) BAMs of avatars.2da TYPE 21 (IE_ANI_TWO_FILES_5,
    CharAnimations::AddTwoFiles5Suffix): 9 cycles per stance group, orientations 9-15 mirrored by GemRB.
    G1: 0 walk, 9 ready, 18 stand/head-turn, 27 damage, 36 (unused), 45 sleep/twitch, 54 die, 63 get-up
    (played reversed). G2: 0 attack/slash, 9 backslash, 18 jab, 27 shoot, 36 (unused), 45 cast, 54 conjure
    (GemRB 0.9.6; 0.9.5 had die at 36 and G2 in another order, true-up-gemrb-0-9-6).
    combat: the combat BMP chunk (combat_chunk) and scmd_chunk the object's SCMD: attack and shoot follow the
    SCMD's action 4 / 5 slot of each facing; without them (or a slot) they show the stand frame.
    poses: the combat BMP is a DS1 party figure's 14-frame sheet, whose frame 12 (crouched) and 13 (a body
    lying, seen from above; one frame for every facing) become damage, die, sleep and get-up. No SCMD slot of
    SCMD 174 uses them and the exe reference names no code that draws them (combat-bmp-hit-die-frames);
    without them die and sleep show the stand frame rotated (lying()).
    fall: the combat BMP is a DS2 party figure's CBMP sheet. It has no crouched or lying frame, but 8 of the 14
    sheets have one frame no SCMD slot draws, the figure toppling backwards (ds2-cbmp-hit-die-frames): die
    plays stand, that frame, then the rotated stand frame (get-up the reverse).
    hot_y: DS2. An SCMD record with flag 0x40 anchors its frame at the record's hy instead of the frame's
    bottom row (x stays the frame's centre; ds2-scmd-hot-spots): the tall stride frames reach below the
    standing figure's feet, and the bottom anchor bobs the body 3-4 px per step.
    party: a party figure (jog-ds-figure-cadence). Its feet step about twice as far per frame as the ground
    moves, so the walk shows every frame twice, and cycles 18-26 hold the jog (stance 15): every second frame
    twice. build_game.FIGURE_STANCES sends the other stances that use 18-26 to a stand. Not for creatures
    without a moverate.2da row: their speed is the walk cycle's frame count."""
    import scmd
    src = dsimg.decode_all_objects(bmp_chunk)
    csrc = dsimg.decode_all_objects(combat) if combat else []
    frames, index = [], {}

    def fid(n, mirror, sheet=None, hy=None):
        sheet = src if sheet is None else sheet
        k = (id(sheet), n, mirror) if hy is None else (id(sheet), n, mirror, hy)
        if k not in index:
            f = sheet[n] if n < len(sheet) and not isinstance(sheet[n], Exception) else src[0]
            index[k] = len(frames)
            frames.append(_frame(f, None if hy is None else (f.w // 2, hy), mirror=mirror))
        return index[k]

    def hot(hy, fl):
        """The record's anchor row for fid, or None (bottom row)."""
        return hy if hot_y and fl & 0x40 else None

    def lying(n, mirror):
        k = (n, mirror, 'lying')
        if k not in index:
            f = src[n] if n < len(src) and not isinstance(src[n], Exception) else src[0]
            big, _ax, _ay = _frame(f, mirror=mirror)
            # feet toward the viewer's facing side: rotate so the head points away (left when facing east)
            rot = np.ascontiguousarray(np.rot90(big, 1 if not mirror else -1))
            index[k] = len(frames)
            frames.append((rot, rot.shape[1] // 2, rot.shape[0] - SCALE))
        return index[k]

    slots = scmd.parse(scmd_chunk) if scmd_chunk else None

    def plain(d, act):
        """The SCMD's stand (0) or walk (1) sequence for IE direction d as BAM frames, or None (no slot)."""
        if slots is None:
            return None
        starts, recs = slots
        st = starts[scmd.FACINGS.index(_FACING[d]) * 8 + act]
        seq = scmd.sequence(recs, st) if st != 0xFFFF else []
        if not seq or any(fl & 0x20 for *_x, fl in seq):
            return None
        return [fid(fr, mir, hy=hot(hy, fl)) for fr, _dl, mir, _hx, hy, fl in seq]

    def action(d, act):
        """The SCMD sequence of `act` for IE direction d, as BAM frame indexes (flag 0x20: the combat BMP)."""
        if slots is None:
            return None
        starts, recs = slots
        st = starts[scmd.FACINGS.index(_FACING[d]) * 8 + act]
        seq = scmd.sequence(recs, st) if st else []
        out = []
        for fr, _dl, mir, _hx, hy, fl in seq:
            if fl & 0x20 and fr >= len(csrc):
                return None                   # e.g. a ranged step on a melee-only combat BMP
            out.append(fid(fr, mir, csrc if fl & 0x20 else src, hot(hy, fl)))
        return out if any(fl & 0x20 for *_x, fl in seq) else None

    # stand and walk: the SCMD's action 0 / 1 slots (DS2 figures have their own frame order, e.g. SCMD 25's
    # N walk 6 1 7 1), else the SCMD-2 layout _DIRS; for DS1's SCMD 2 and 174 both give the same frames
    walk8 = [plain(d, 1) or [fid(n, m) for n in w] for d, (_, w, m) in enumerate(_DIRS)]
    stand8 = [(plain(d, 0) or [fid(s, m)])[:1] for d, (s, _, m) in enumerate(_DIRS)]
    # N/S figures lie along the facing's side view (the E frame), mirrored for the west half
    if poses and len(csrc) >= 14 and not any(isinstance(f, Exception) for f in csrc[12:14]):
        hit, body = fid(12, False, csrc), fid(13, False, csrc)
        damage8 = [[hit] * 4] * 8                    # ~0.27 s at GemRB's 15 frames/s, then back to stand
        die8 = [[hit, body]] * 8
        sleep8 = [[body]] * 8
    else:
        flat8 = [lying(2, d in (1, 2, 3)) for d in range(8)]
        damage8 = stand8
        spare = unused_combat_frames(slots, len(csrc)) if fall and slots else []
        if len(spare) == 1 and not isinstance(csrc[spare[0]], Exception):
            falling = fid(spare[0], False, csrc)
            die8 = [[s[0], falling, lf] for s, lf in zip(stand8, flat8)]
        else:
            die8 = [[s[0], lf] for s, lf in zip(stand8, flat8)]
        sleep8 = [[lf] for lf in flat8]
    melee8 = [action(d, MELEE) or stand8[d] for d in range(8)]
    shoot8 = [action(d, RANGED) or melee8[d] for d in range(8)]

    def nine(per_dir):
        return [per_dir[_NINE[c]] for c in range(9)]

    stand = nine(stand8)
    jog = stand
    if party:
        jog = nine([[f for i, f in enumerate(w) for _ in range(1 + i % 2)] for w in walk8])
        walk8 = [[f for f in w for _ in range(2)] for w in walk8]
    g1 = nine(walk8) + stand + jog + nine(damage8) + nine(die8) + nine(sleep8) + nine(die8) + nine(die8)
    melee = nine(melee8)
    g2 = melee + melee + melee + nine(shoot8) + melee + melee + stand
    if cycles:
        g1, g2 = _cycle_creature(frames, g1, g2, cycles)
    return F.write_bam(frames, g1, pal), F.write_bam(frames, g2, pal)


def _cycle_creature(frames, g1, g2, ranges):
    """Expand G1 ready/stand only. Walk length sets NPC speed and one-shot lengths time actions.
    Sample those at their existing frame times, restarting the palette phase on each sequence."""
    phases = [palette_cycle(img, ranges) for img, _, _ in frames]
    variants = {}

    def sample(i, k):
        phase = k % len(phases[i])
        if not phase:
            return i
        if (i, phase) not in variants:
            _, x, y = frames[i]
            variants[i, phase] = len(frames)
            frames.append((phases[i][phase], x, y))
        return variants[i, phase]

    for slot in range(9, 27):
        i, = g1[slot]
        g1[slot] = [i] * len(phases[i])

    def timed(sequences):
        return [[sample(i, k) for k, i in enumerate(seq)] for seq in sequences]

    return timed(g1), timed(g2)


PC_FIGURE_OJFF = 300            # OJFF 300-313: the party figures (see the module docstring)
PC_FIGURES = 14                 # animation IDs rules.PC_ANIM_BASE + figure (rules.pc_figure)


# DS1 colour cycling (DSUN.EXE pump VGAColorCycle and StartCycle(slot, first, count, delay), opends
# dsun-exe-re.md 4.5.5-4.5.6): each armed range rotates toward higher indexes (colour[first] gets the old
# colour[last]) once every `delay` ticks of the PC's 18.2 Hz timer (StartCycle loads delay into the counter
# and its reload; the pump fires when `dec counter` reaches 0, so delay 0 wraps and turns once an hour:
# never, for us). Boot arms slots 0-3 (BOOT_CYCLES; file 0x1cecf..0x1cf0b: 11-15 has delay 1, not 2).
# The far calls at DS1 file 0x623c2/0x6240a (StopCycle 0x623ce/0x62416) arm slots 4 and 5 from the bytes
# at 0x348:0x25d..0x262, which match RESOURCE.GFF RDAT <region id> bytes 0-5: two (first, count, delay*10)
# records, count 0 = slot stopped (region_cycles; region 07: 224-231 and 232-239, delay 2). GemRB BAMs have
# no palette cycling, so the pixels of a range get one frame per ramp step, played at GemRB's 15 fps
# (cycle_steps). DS2 (same StartCycle, file 0x2cee7) arms its own ranges: DS2_BOOT_CYCLES (file 0x69cf5, slots
# 0-4, all delay 1; no 240-248 fire cycle) and one slot-5 range per region from the switch at file 0x68bee (keys
# at cs:0x553, segment base file 0x68850; DS2_REGION_CYCLES): every other region calls StopCycle(5).
TICK_HZ, ANIM_FPS = 18.2, 15
BOOT_CYCLES = ((1, 5, 2), (6, 5, 2), (11, 5, 1), (240, 9, 2))
FIRE_FIRST, FIRE_COUNT, FIRE_DELAY = 240, 9, 2
DS2_BOOT_CYCLES = ((1, 5, 1), (6, 5, 1), (11, 5, 1), (16, 8, 1), (24, 8, 1))
DS2_REGION_CYCLES = {55: (48, 5, 2), 58: (56, 8, 2), 60: (32, 5, 2), 61: (40, 8, 2), 62: (40, 8, 2), 63: (40, 8, 2)}


def ds2_cycles(rid: int) -> list:
    """The (first, count, delay) ranges a DS2 region runs: the boot slots 0-4 and its slot-5 range, if any."""
    return list(DS2_BOOT_CYCLES) + ([DS2_REGION_CYCLES[rid]] if rid in DS2_REGION_CYCLES else [])


def region_cycles(resource, rid: int) -> list:
    """The two (first, count, delay) ranges a DS1 region arms (RDAT <rid> bytes 0-5), [] when stopped."""
    if rid not in resource.types.get('RDAT', {}):
        return []
    d = resource.get('RDAT', rid)
    return [(d[i], d[i + 1], d[i + 2] // 10) for i in (0, 3) if d[i + 1]]


def cycle_steps(count: int, delay: int) -> list:
    """Ramp step shown at each 15 fps frame of one full turn of a range of `count` colours that moves one
    step every `delay` ticks: round(count*delay*15/18.2) frames (fire 240-248, delay 2: 15 frames, one turn
    a second), frame k at step round(k*count/frames). [] when the range never turns (delay 0, count < 2)."""
    if delay <= 0 or count < 2:
        return []
    n = max(1, round(count * delay * ANIM_FPS / TICK_HZ))
    return [(2 * k * count + n) // (2 * n) % count for k in range(n)]


def cycle_image(img: np.ndarray, first: int, count: int, step: int) -> np.ndarray:
    """img at ramp step `step`: the screen colour of index i is the stored colour of i - step, so pixel p in
    the range becomes first + (p - first - step) mod count over the same palette."""
    lut = np.arange(256, dtype=np.uint8)
    lut[first:first + count] = first + (np.arange(count) - step) % count
    return lut[img]


def fire_cycle(img: np.ndarray) -> list:
    """The cycle of index images for one frame of a static sprite: [img] when it has no fire-ramp pixel,
    else one image per cycle_steps(FIRE_COUNT, FIRE_DELAY) frame."""
    return palette_cycle(img, [(FIRE_FIRST, FIRE_COUNT, FIRE_DELAY)])


MAX_CYCLE_FRAMES, CYCLE_TOLERANCE = 60, 0.03    # frames in one static sprite loop; speed error allowed


def common_timeline(ranges, max_frames: int = MAX_CYCLE_FRAMES) -> tuple:
    """One loop of n frames for several (first, count, delay) ranges, each making a whole number of turns
    in it (a BAM cycle plays every range at once). A range's own turn is count*delay*15/18.2 frames; n is
    the shortest loop whose worst speed error is within CYCLE_TOLERANCE, else the loop of at most max_frames
    with the least worst error. Returns (n, [turns per range]); a lone range keeps cycle_steps' own length."""
    periods = [count * delay * ANIM_FPS / TICK_HZ for _f, count, delay in ranges]
    if len(periods) == 1:
        return max(1, round(periods[0])), [1]
    best = None
    for n in range(1, max_frames + 1):
        turns = [max(1, round(n / p)) for p in periods]
        err = max(abs(n / (t * p) - 1) for t, p in zip(turns, periods))
        if err <= CYCLE_TOLERANCE:
            return n, turns
        if best is None or err < best[0] - 1e-9:
            best = (err, n, turns)
    return best[1], best[2]


def palette_cycle(img: np.ndarray, ranges) -> list:
    """The index images of one static sprite frame under DS1 palette cycling: one per frame of the common
    timeline (common_timeline) of the (first, count, delay) ranges that turn and have a pixel in img;
    [img] when none does. Frame k shows each range at step round(k*turns*count/n) mod count."""
    live = [(f, c, d) for f, c, d in ranges if cycle_steps(c, d) and ((img >= f) & (img < f + c)).any()]
    if not live:
        return [img]
    n, turns = common_timeline(live)
    out = []
    for k in range(n):
        lut = np.arange(256, dtype=np.uint8)
        for (f, c, _d), t in zip(live, turns):
            step = (2 * k * t * c + n) // (2 * n) % c
            lut[f:f + c] = f + (np.arange(c) - step) % c
        out.append(lut[img])
    return out


def static_bam(bmp_chunk: bytes, pal, anchor, frame=0, cycle=False) -> bytes:
    """Single-image object (most DS1 NPCs): every cycle shows the same frame. cycle: True animates the fire
    ramp, a list of (first, count, delay) ranges animates those (DS1: the placing region's area.cycles;
    palette_cycle); every cycle then loops through the same frames."""
    f = dsimg.decode_object(bmp_chunk, frame)
    img, ax, ay = _frame(f, anchor=anchor)
    if cycle is True:
        cycle = [(FIRE_FIRST, FIRE_COUNT, FIRE_DELAY)]
    frames = [(im, ax, ay) for im in (palette_cycle(img, cycle) if cycle else [img])]
    return F.write_bam(frames, [list(range(len(frames)))] * 48, pal)


def crack_bam(objex, pal) -> bytes:
    """DS2 Crack 5505. As in effect_bam, one BAM frame per undelayed record."""
    import scmd
    data = objex.get('SCMD', 3659)
    seq = scmd.sequence(scmd.parse(data)[1], data[0x44])
    chunk = objex.get('BMP ', 3659)
    frames = [_frame(dsimg.decode_object(chunk, fr), anchor=(hx, hy), mirror=mir)
              for fr, _dl, mir, hx, hy, _fl in seq]
    # Actor cycles loop. Hold the stop frame through the next idle poll.
    return F.write_bam(frames, [list(range(len(frames))) + [len(frames) - 1] * 15] * 48, pal)


def effect_bam(objex, oid: int, pal, min_frames: int = 1) -> bytes:
    """One-shot visual effect (REQUEST 17 PLACE_OBJECT, e.g. the teleport flash 8304): one cycle that follows
    the object's SCMD slot-0 sequence (each record's frame at its hot spot) to its stop; GemRB's
    CreateVisualEffect plays a BAM without a VVC once. The shipped effects all have delay 0: one BAM frame
    (1/15 s) per record. `min_frames` repeats a shorter sequence's last frame (a spell's one-image area FX)."""
    import scmd
    oj = objex.get('OJFF', oid)
    xo, yo = struct.unpack_from('<hh', oj, 2)        # OJFF +2/+4 anchor (+0 is the flags word)
    bmp, sc = struct.unpack_from('<HH', oj, 12)
    chunk = objex.get('BMP ', bmp)
    seq = []
    if sc:
        starts, recs = scmd.parse(objex.get('SCMD', sc))
        seq = scmd.sequence(recs, starts[0])
    if not seq:
        seq = [(0, 0, False, xo, yo, 0)]
    frames = [_frame(dsimg.decode_object(chunk, fr), anchor=(hx, hy), mirror=mir) for fr, _dl, mir, hx, hy, _fl in seq]
    frames += frames[-1:] * (min_frames - len(frames))
    return F.write_bam(frames, [list(range(len(frames)))], pal)


def spell_flight_bam(objex, oid, pal):
    """DS1 directional spells have nine groups of frames from north through east to south.
    PRO Aim 9 wants south through west to north, then GemRB mirrors those cycles for east."""
    chunk = objex.get('BMP ', struct.unpack_from('<H', objex.get('OJFF', oid), 12)[0])
    if oid == 8111:
        return missile_bam(objex, oid, pal)
    count, remainder = divmod(dsimg.frame_count(chunk), 9)
    assert count and not remainder
    frames, cycles = [], []
    for direction in reversed(range(9)):
        cycles.append(list(range(len(frames), len(frames) + count)))
        for i in range(count):
            f = dsimg.decode_object(chunk, direction * count + i)
            frames.append(_frame(f, anchor=(f.w // 2, f.h // 2), mirror=True))
    return F.write_bam(frames, cycles, pal)


def missile_bam(objex, oid: int, pal) -> bytes:
    """REQUEST 46. BMP groups run N, NE, E, SE, S (the broad head leads). GemRB Aim 16 starts
    south and turns west. Mirror the eastern frames and reuse cycles for intermediate angles."""
    chunk = objex.get('BMP ', struct.unpack_from('<H', objex.get('OJFF', oid), 12)[0])
    images = [dsimg.decode_object(chunk, k) for k in range(dsimg.frame_count(chunk))]
    if oid == 8111:  # expanding boulder, no direction
        return F.write_bam([_frame(f, (f.w // 2, f.h // 2)) for f in images], [list(range(len(images)))], pal)
    # Lightning has four axes (no distinct south). Disintegrate has a spare vertical frame at 15.
    count = {8105: 2, 8106: 4, 8108: 4, 8109: 4, 8115: 3}[oid]
    frames = []
    cycles = []
    for face in (4, 3, 2, 1, 0, 1, 2, 3):
        start = (0 if oid == 8108 and face == 4 else face) * count
        cycles.append(list(range(len(frames), len(frames) + count)))
        for f in images[start:start + count]:
            frames.append(_frame(f, (f.w // 2, f.h // 2), mirror=len(cycles) in (2, 3, 4)))
    return F.write_bam(frames, [cycles[i] for i in (0, 0, 1, 2, 2, 2, 3, 4, 4, 4, 5, 6, 6, 6, 7, 0)], pal)


def brain_bam(objex, bmp_chunk, pal, ticks) -> bytes:
    """DS2's REQUEST 53 (DESTROY_SCENE): the Elder Brain's jar bursts, RESOURCE.GFF BMP 11016, each frame `ticks` BAM
    frames long. DSUN.EXE draws the frames with their bottom left corner in one place. Frame 0 shows the object's
    own picture (1339) at 7,1 (best match of the two, 2264 of 2365 pixels), which gives the anchor."""
    ax, ay = struct.unpack_from('<hh', objex.get('OJFF', 1339), 2)
    images = [dsimg.decode(bmp_chunk, k) for k in range(dsimg.frame_count(bmp_chunk))]
    below = images[0].h - (ay + 1)
    frames = [_frame(f, anchor=(ax + 7, f.h - below)) for f in images]
    return F.write_bam(frames, [[k for k in range(len(frames)) for _ in range(ticks)]], pal)


def is_creature_sprite(bmp_chunk: bytes, scmd_id: int) -> bool:
    # The rampager (BMP 2426) uses its own walk and melee sequences.
    return scmd_id in (2, 175) and dsimg.frame_count(bmp_chunk) >= 15


def creature_scmd(objex, oid: int, ds2: bool):
    """The SCMD id a creature object animates with (creature_bam), or None (a static or effect object).
    DS1: SCMD 2 or 175 on a 15+ frame BMP. DS2: OJFF +14 is 0 on every record and SCMD n belongs to BMP n
    (ds2-party-figures); a creature has a walk (action 1) slot in all four facings (131 BMPs; the rest are
    effects and props with 0-2 walking facings, ds2-creature-animation)."""
    import scmd
    bmp, sc = struct.unpack_from('<HH', objex.get('OJFF', oid), 12)
    if not ds2:
        return sc if is_creature_sprite(objex.get('BMP ', bmp), sc) else None
    sc = sc or bmp
    if sc not in objex.types.get('SCMD', {}):
        return None
    starts, recs = scmd.parse(objex.get('SCMD', sc))
    walks = [starts[f * 8 + 1] for f in range(len(scmd.FACINGS))]
    return sc if all(st not in (0, 0xFFFF) and scmd.sequence(recs, st) for st in walks) else None
