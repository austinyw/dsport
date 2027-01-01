"""DS1's CINE.GFF cinematics (ACF scripts + BMA/BMP pictures) -> Interplay MVE movies (task ds1-intro-playback).

An ACF is a list of records (length byte including itself, opcode byte, operands); each drives the BMA of its own
id. Four movies, one per stretch of music (opcode 100 starts a track, 102 fades it out):
  DSINTRO   ACF 1-8 (track 26): SSI, AD&D and title cards, stars, sword, the world drying out, the story scroll.
            The GOG recording shows exactly this before the first menu (Start.py).
  DSDECREE  ACF 9-10 (track 27): King Tectuktitlay's decree, which burns away, and the gate to the arena. The
            recording shows the decree after START GAME; its player pressed a key there, so that ACF 10 follows
            is read from the music (102 fades track 27 at the end of ACF 10), not seen.
  DSENDING  ACF 11-12 (track 28): landscape pan and victory cards.
  DSCREDIT  ACF 13 (track 29): credits.

Opcodes, as matched frame by frame against the recording (/reference/ds1-captures.md, "CINE.GFF playback"):
   1 bank directory (the BMA holds the same sizes)    3 clear the back buffer
   5 next BMA frame over the canvas, 1 tick           6 hold n ticks
   8 fill the screen with a colour index              20/21 set one palette entry / apply them
  22 load a PAL                                       25/26 start / stop cycling entries a..b
  40/42/41 load a BMP into a slot, place it, draw it on the back buffer         43 show the back buffer
  60 show it by a random dissolve, 91 by a wipe from the right
  63 fade entries a..b to one colour, one 6-bit level per step                  64 fade to a PAL (7 is black)
 100/101/102 music: start a track / fade in / fade out over ms

Called by build_game.extract (Stage A). Standalone: acf2mve.py <DS1 dir> <movies dir> <override dir>.
"""
import os, struct, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gff import GFF, game_file
import fli2mve

W, H = 320, 200
TICK_MS = 104          # measured: 3.12 recording frames (30/s) per opcode-5 frame and per unit of opcode 6
STEPS = 2              # movie frames per tick, so fades and cycling move between ticks
FRAME_MS = TICK_MS // STEPS
LOAD_TICKS = 6         # opcode 40: the screen stands still 18-25 recording frames while a BMP loads
DISSOLVE_TICKS = 35    # opcode 60: 110 recording frames, linear (operands 1 and 2 alike)
WIPE_TICKS = 3         # opcode 91: 10 recording frames
FADE_FRAMES, FADE_KEEP = 12, 0.8   # opcode 64: 18 recording frames, exponential, whatever its second operand
FADE_LEVELS = 64       # opcode 63: always 64 steps of operand / 120 s (operand 14: 224 recording frames)
CYCLE_MS = 58.2        # opcode 25 with operand 4: 32 entries pass in 55.9 recording frames
FADE_WAIT_TICKS = 31   # opcode 102 in ACF 8: the scroll stands another 3.2 s before it fades to black
INTRO, DECREE = 'DSINTRO', 'DSDECREE'
MOVIES = ((INTRO, range(1, 9), 'DSINTROS'), (DECREE, (9, 10), 'DSDECRES'),
          ('DSENDING', (11, 12), 'DSENDS'), ('DSCREDIT', (13,), 'DSCREDS'))


def records(acf: bytes):
    """Yield (opcode, operands): words, or the raw bytes of opcode 20 (red, index, blue, green)."""
    o = 0
    while o < len(acf):
        n, op = acf[o], acf[o + 1]
        a = acf[o + 2:o + n]
        yield op, a if op == 20 else struct.unpack(f'<{len(a) // 2}H', a)
        o += n


def bma_frames(bma: bytes):
    """Yield (bank chunk, frame index) over the concatenated banks of a BMA."""
    o = 0
    while o < len(bma):
        size, count = struct.unpack_from('<IH', bma, o)
        for k in range(count):
            yield bma[o:o + size], k
        o += size


def draw(canvas: bytearray, chunk: bytes, idx: int):
    """Draw RLE frame idx over the 320x200 canvas (top row first). Unlike dsimg._rle it leaves the pixels a frame
    skips alone: BMA frames hold only what changed, and index 0 is a colour they paint with."""
    p, = struct.unpack_from('<I', chunk, 6 + 4 * idx)
    assert struct.unpack_from('<HH', chunk, p) == (W, H) and chunk[p + 5:p + 9] not in (b'PLNR', b'PLAN')
    p += 4
    for _ in range(H):
        row = chunk[p]
        p += 1
        if row == 0xFF:
            return
        last = False
        while not last:
            x, flags, size = row * W + chunk[p] + 256 * (chunk[p + 1] & 1), chunk[p + 1], chunk[p + 3]
            i = p + 4
            p = end = i + size
            while i < end:
                run = chunk[i] // 2 + 1
                if chunk[i] & 1:
                    canvas[x:x + run] = chunk[i + 1:i + 2] * run
                    i += 2
                else:
                    canvas[x:x + run] = chunk[i + 1:i + 1 + run]
                    i += 1 + run
                x += run
            last = bool(flags & 0x80)


class Player:
    """Plays ACFs of one CINE.GFF; frames() yields (indices HxW, 256x3 6-bit palette) every FRAME_MS."""

    def __init__(self, cine: GFF):
        import numpy as np
        self.np, self.cine = np, cine
        self.back = bytearray(W * H)               # what the opcodes draw on
        self.screen = np.zeros((H, W), np.uint8)   # what is shown
        self.pal = np.zeros((256, 3), np.float64)
        self.cycle = None                          # [first, last, ms since its last step]
        self.count = 0
        self.music = []                            # (opcode 100/101/102, operand, ms)

    def _pal(self, pid):
        return self.np.frombuffer(self.cine.get('PAL ', pid)[:768], self.np.uint8).reshape(256, 3).astype(float)

    def _back(self):
        return self.np.frombuffer(bytes(self.back), self.np.uint8).reshape(H, W)

    def _hold(self, frames):
        for _ in range(frames):
            yield self.screen, self.np.rint(self.pal).astype(self.np.uint8)
            self.count += 1
            if self.cycle:
                first, last, ms = self.cycle
                ms += FRAME_MS
                if ms >= CYCLE_MS:
                    ms -= CYCLE_MS
                    self.pal[first:last + 1] = self.np.roll(self.pal[first:last + 1], 1, axis=0)
                self.cycle[2] = ms

    def frames(self, acf_id):
        np = self.np
        bma = bma_frames(self.cine.get('BMA ', acf_id)) if acf_id in self.cine.types['BMA '] else iter(())
        slots, pending = {}, self.pal.copy()
        for op, a in records(self.cine.get('ACF ', acf_id)):
            if op == 3:
                self.back[:] = bytes(W * H)
            elif op == 5:
                draw(self.back, *next(bma))
                self.screen = self._back()
                yield from self._hold(STEPS)
            elif op == 6:
                yield from self._hold(a[0] * STEPS)
            elif op == 8:
                self.back[:] = bytes([a[0]]) * (W * H)
                self.screen = self._back()
            elif op == 20:
                pending[a[1]] = a[0], a[3], a[2]
            elif op == 21:
                self.pal = pending.copy()
            elif op == 22:
                self.pal = self._pal(a[0])
                pending = self.pal.copy()
            elif op == 25:
                self.cycle = [a[1], a[2], 0.0]
            elif op == 26:
                self.cycle = None
            elif op == 40:
                slots[a[0]] = a[1]
                yield from self._hold(LOAD_TICKS * STEPS)
            elif op == 42:
                assert a[1:] == (0, 0), a          # every BMP is a full 320x200 frame
            elif op == 41:
                draw(self.back, self.cine.get('BMP ', slots[a[0]]), 0)
            elif op == 43:
                self.screen = self._back()
            elif op == 127:
                # DSUN.EXE 0x94777, ACF 11. Fixed sky, foreground enters from the left.
                # The loop flips once per step. Approximate DOSBox draw time by one MVE frame.
                assert a[:2] == (7, 7) and a[4:] == (0, 0, W - 1, H - 1, 160, 0, 2, 1), a
                sky = self._back()
                layers = []
                for bmp in (a[3], a[2]):
                    # Keep explicit colour zero distinct from skipped pixels.
                    canvas = bytearray([255]) * (W * H)
                    draw(canvas, self.cine.get('BMP ', bmp), 0)
                    layers.append(np.frombuffer(canvas, np.uint8).reshape(H, W))
                strip = np.hstack(layers)
                for step in range(1, a[8] + 1):
                    x = W - step * a[10]
                    fg = strip[:, x:x + W]
                    self.screen = np.where(fg == 255, sky, fg)
                    yield from self._hold(1)
            elif op in (60, 91):
                old, new = self.screen, self._back()
                n = STEPS * (DISSOLVE_TICKS if op == 60 else WIPE_TICKS)
                if op == 60:                       # each pixel turns at its own random moment
                    when = np.random.default_rng(acf_id).permutation(W * H).reshape(H, W) / (W * H)
                else:                              # the old picture is cut off from the right
                    when = np.broadcast_to(1 - (np.arange(W) + 1) / W, (H, W))
                for k in range(n):
                    self.screen = np.where(when < (k + 1) / n, new, old)
                    yield from self._hold(1)
                self.screen = new
            elif op == 63:
                first, last, target, speed = a[0], a[1], np.array(a[2:5]) // 4, a[5]
                span = self.pal[first:last + 1]
                # Zero still executes the per-entry delay loop (file 0x916b3).
                # Approximate its cost for the ending fade. Credits already start black.
                if not speed and np.any(span != target):
                    speed = 3
                start, n = span.copy(), int(round(FADE_LEVELS * speed / 120 * 1000 / FRAME_MS))
                for k in range(n):
                    step = (k + 1) * FADE_LEVELS // n
                    span[:] = start + np.clip(target - start, -step, step)
                    yield from self._hold(1)
                span[:] = target
                pending = self.pal.copy()
            elif op == 64:
                target = self._pal(a[0])
                for _ in range(FADE_FRAMES):
                    self.pal = target + (self.pal - target) * FADE_KEEP
                    yield from self._hold(1)
                self.pal = target
                yield from self._hold(1)
                pending = self.pal.copy()
            elif op in (100, 101, 102):
                self.music.append((op, a[0], self.count * FRAME_MS))
                if op == 102 and acf_id == 8:
                    yield from self._hold(FADE_WAIT_TICKS * STEPS)
            elif op not in (0, 1):
                raise ValueError(f'ACF {acf_id}: opcode {op} {a}')


def soundtrack(cine: GFF, game_dir: str, cues, total_ms: int) -> bytes:
    """The movie's music as a WAV of total_ms: GSEQ of the one opcode-100 cue, looped if it is shorter, faded out
    over opcode 102's time. Rendered as the game's music is (music.build_audio: FluidSynth, else the OPL2 model)."""
    import numpy as np
    import music
    (_, track, start), = [c for c in cues if c[0] == 100]
    data = cine.get('GSEQ', track)
    parsed = music.parse_xmi(data)
    _, intro, loop = music._section_ranges(parsed)[0]
    fs, sf = music.find_fluidsynth(), music.find_soundfont()
    if fs and sf and os.environ.get('DS_MUSIC', '').lower() != 'opl':
        rate, events = music.GM_RATE, music.xmi_events(data)
        with tempfile.TemporaryDirectory(prefix='dscine-') as tmp:
            parts = [music.render_segment_gm(fs, sf, events, *r, r is loop, tmp, f'C{track}{k}')
                     for k, r in enumerate((intro, loop)) if r]
    else:
        rate, patches = music.SAMPLE_RATE, music.load_stdpatch(game_file(game_dir, 'STDPATCH.AD'))
        parts = [music.render_segment(parsed, patches, *r, wrap=r is loop) for r in (intro, loop) if r]
    n, at = total_ms * rate // 1000, start * rate // 1000
    while sum(map(len, parts)) < n - at:
        parts.append(parts[-1])
    pcm = np.concatenate([np.zeros((at,) + parts[0].shape[1:], np.int16)] + parts)[:n].astype(np.float64)
    for op, ms, t in cues:
        if op in (101, 102):
            gain = np.clip((np.arange(n) / rate * 1000 - t) / ms, 0, 1)
            if op == 102:
                gain = 1 - gain
            pcm *= gain[:, None] if pcm.ndim == 2 else gain
    return music._pcm_to_wav(pcm.astype(np.int16), rate)


def ds1(game_dir: str, movies_dir: str, ovr: str) -> bool:
    """Write the MOVIES (movies_dir), their sounds and mvesnd.2da, which plays them beside the movies (ovr); False
    when the game has no CINE.GFF."""
    path = game_file(game_dir or '', 'CINE.GFF')
    if not os.path.exists(path):
        print(f'  acf2mve: no CINE.GFF in {game_dir}, skipped')
        return False
    cine = GFF(path)
    os.makedirs(movies_dir, exist_ok=True)
    rows = []
    for name, acfs, sound in MOVIES:
        player = Player(cine)
        shown = (f for i in acfs for f in player.frames(i))
        size = fli2mve.write_mve(((fli2mve.without_255(px, pal), pal[:255].tobytes()) for px, pal in shown),
                                 W, H, FRAME_MS * 1000, os.path.join(movies_dir, name + '.mve'))
        total = player.count * FRAME_MS
        with open(os.path.join(ovr, sound + '.wav'), 'wb') as f:
            f.write(soundtrack(cine, game_dir, player.music, total))
        rows.append(f'{name:<10}{name:<10}{sound}\n')
        print(f'  {name}.mve: ACF {acfs[0]}-{acfs[-1]}, {player.count} frames x {FRAME_MS} ms = {total / 1000:.1f} s, {size} bytes')
    with open(os.path.join(ovr, 'mvesnd.2da'), 'w', encoding='ascii', newline='\n') as f:
        f.write('2DA V1.0\n*\n          override  sound_override\n' + ''.join(rows))
    return True


if __name__ == '__main__':
    ds1(*sys.argv[1:4])
