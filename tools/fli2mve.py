"""DS2's FLI cinematics -> Interplay MVE movies that a released GemRB plays (task ds2-area-transition-cinematics).

DS2 plays n.FLI (320x200, 8-bit, palette per frame) with CD track n + 36 (/engine/ds2-cd-audio.md): 1.FLI at
startup (Start.PlayIntro), GPL REQUEST(6, who, n) asks for 2-5 in play. GemRB has no FLI reader, but its MVEPlayer (8-bit Interplay MVE) is
in every release, so each FLI is re-encoded as MVE, video only:
  - 2x size (640x400: GemRB centres a movie without scaling) with opcode 0xC (one byte per 2x2 pixel square,
    16 bytes per 8x8 block), 0xE for a one-colour block and 0x0 for a block unchanged since the last frame
    (copied from the other back buffer: every frame sets the delta flag, so the buffers swap as in any MVE).
    At most 4000 x 16 + 14 bytes per frame, inside MVEPlayer's 65000-byte segment limit.
  - palette segments when the FLI's palette changes (6-bit, entries 0-254: MVEPlayer refuses 255, which it
    keeps for subtitles; pixels of colour 255 take the nearest of the other 255).
  - DSUN.EXE's pacing (ds2-fli-frame-timing; /engine/ds2-cd-audio.md, "FLI pacing"): after starting the CD
    track it waits DELAY_MS on a black screen (mode 13h was just set), then shows one frame every FRAME_MS
    ([ds:13F4] = 107, a 1000 Hz timer; the FLI header's speed is ignored). The delay becomes black frames.
The track plays beside the movie through mvesnd.2da's sound_override column (Interface::PlayMovie), from a copy
of the OGG in override (D2FLS<n>.ogg; music/ is not a sound source).

Written by build_ds2.extract: movies to bin/movies (Stage B copies them to the game's movies/, where GemRB
looks), sounds and mvesnd.2da to bin/override. Standalone: fli2mve.py <in.FLI> <out.mve> [<frame ms> [<delay ms>]].
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedirs

MOVIES = (1, 2, 3, 4, 5)               # 1: the opening cinematic at startup (Start.PlayIntro; CD track 37 is its
                                       # voice; ds2-new-game-movies-only-intro); 2-5: REQUEST(6, ..) in DS2's GPL
                                       # (5: the ending, GPL 126@0x0642)
SIG = b'Interplay MVE File\x1a\x00\x1a\x00\x00\x01\x11\x33'
SCALE = 2
FRAME_MS = 107                         # DSUN.EXE [ds:13F4] (default; only a debug switch changes it)
DELAY_MS = {3: 1000, 5: 4000}          # wait before frame 0 (overlay 18, file 0x725A3); others [ds:13F2] = 2800
DEFAULT_DELAY_MS = 2800


def movie_name(n: int) -> str:
    return f'D2FLI{n}'


def sound_name(n: int) -> str:
    return f'D2FLS{n}'


def stills_name(n: int) -> str:
    """The captioned stills shown in place of n.FLI when the player's DS2 lacks it (cinematics.DS2_STORY)."""
    return f'D2STL{n}'


def fli_file(ds2_dir: str, n: int):
    return gamedirs.find(ds2_dir, f'{n}.FLI') or gamedirs.cd_file(ds2_dir, f'{n}.FLI')


def installed(ds2_dir: str) -> tuple:
    """The cinematics whose FLI this DS2 has: the build writes a movie for these only."""
    return tuple(n for n in MOVIES if fli_file(ds2_dir, n))


def _seg(kind: int, payload: bytes = b'', version: int = 0) -> bytes:
    return struct.pack('<HBB', len(payload), kind, version) + payload


def _chunk(kind: int, *segs: bytes) -> bytes:
    body = b''.join(segs)
    assert len(body) <= 0xFFFF, len(body)
    return struct.pack('<HH', len(body), kind) + body


def _decode(fli_path):
    """Yield (pixels HxW uint8, 256x3 int palette 0-255) per FLI frame. Our own decoder, not PIL's: PIL reads the
    palette only once (2.FLI changes colours 48+ at frame 80, 3.FLI too) and rejects 5.FLI's first BRUN frame
    ("buffer overrun"). Chunks: 4/11 COLOR_256/COLOR_64, 12 LC, 13 BLACK, 15 BRUN, 16 COPY (FLI format, 0xAF11)."""
    import numpy as np
    d = open(fli_path, 'rb').read()
    n, w, h = struct.unpack_from('<HHH', d, 6)
    px, pal, o = np.zeros((h, w), np.uint8), np.zeros((256, 3), np.int32), 128
    for _ in range(n):
        size, magic, nchunks = struct.unpack_from('<IHH', d, o)
        c = o + 16
        for _ in range(nchunks if magic == 0xF1FA else 0):
            csize, ctype = struct.unpack_from('<IH', d, c)
            p = c + 6
            if ctype in (4, 11):
                i, (packets,) = 0, struct.unpack_from('<H', d, p)
                p += 2
                for _ in range(packets):
                    i, m = i + d[p], d[p + 1] or 256
                    p += 2
                    pal[i:i + m] = np.frombuffer(d, np.uint8, 3 * m, p).reshape(m, 3) * (4 if ctype == 11 else 1)
                    p, i = p + 3 * m, i + m
            elif ctype == 13:
                px[:] = 0
            elif ctype == 16:
                px[:] = np.frombuffer(d, np.uint8, w * h, p).reshape(h, w)
            elif ctype == 15:                   # per line: a packet count (ignored), runs until the line is full
                for y in range(h):
                    p, x = p + 1, 0
                    while x < w:
                        k = struct.unpack_from('<b', d, p)[0]
                        if k > 0:
                            px[y, x:x + k] = d[p + 1]
                            p, x = p + 2, x + k
                        else:
                            px[y, x:x - k] = np.frombuffer(d, np.uint8, -k, p + 1)
                            p, x = p + 1 - k, x - k
            elif ctype == 12:                   # first line, line count; per line packets of (skip, count)
                y0, lines = struct.unpack_from('<HH', d, p)
                p += 4
                for y in range(y0, y0 + lines):
                    packets, p, x = d[p], p + 1, 0
                    for _ in range(packets):
                        x, k = x + d[p], struct.unpack_from('<b', d, p + 1)[0]
                        if k > 0:
                            px[y, x:x + k] = np.frombuffer(d, np.uint8, k, p + 2)
                            p, x = p + 2 + k, x + k
                        else:
                            px[y, x:x - k] = d[p + 2]
                            p, x = p + 3, x - k
            c += csize
        o += size
        yield px.copy(), pal.copy()


def _frames(fli_path):
    """Yield (pixels HxW uint8 with no 255, 255x3 palette bytes) per FLI frame."""
    import numpy as np
    for px, pal in _decode(fli_path):
        yield without_255(px, pal), bytes((pal[:255] >> 2).astype(np.uint8).ravel())


def without_255(px, pal):
    """px with colour 255, which MVEPlayer keeps for itself, replaced by the nearest other entry of pal (256x3)."""
    import numpy as np
    if not (px == 255).any():
        return px
    d = ((pal[:255].astype(int) - pal[255]) ** 2).sum(axis=1)
    return np.where(px == 255, np.uint8(int(d.argmin())), px)


def encode(fli_path: str, out_path: str, frame_ms: int = FRAME_MS, delay_ms: int = 0) -> dict:
    """Write out_path; return dict(frames (FLI's), lead (black frames for delay_ms), us (per frame), size)."""
    import numpy as np
    from PIL import Image
    im = Image.open(fli_path)
    nfr, (w, h) = im.n_frames, im.size
    im.close()
    lead = int(round(delay_ms / frame_ms))   # MVE has one frame time: the delay as whole black frames
    def frames():
        if lead:
            black = (np.zeros((h, w), np.uint8), bytes(255 * 3))
            for _ in range(lead):
                yield black
        yield from _frames(fli_path)
    size = write_mve(frames(), w, h, frame_ms * 1000, out_path)
    return dict(frames=nfr, lead=lead, us=frame_ms * 1000, size=size, w=w * SCALE, h=h * SCALE)


def write_mve(frames, w: int, h: int, us: int, out_path: str) -> int:
    """Write frames, (pixels HxW uint8 with no 255, 255x3 6-bit palette bytes) each, as an MVE at SCALE times their
    size with us microseconds a frame; return the file's size. Also used by acf2mve.py (DS1's CINE.GFF)."""
    import numpy as np
    W, H = w * SCALE, h * SCALE
    bw, bh = W // 8, H // 8
    out = [SIG]
    # video init first (ffmpeg's ipmovie demuxer insists; GemRB's Import takes the first two chunks in any order),
    # then an empty audio init (no 0x03 opcode: a silent movie), else Import would decode frame 1 and the
    # first DecodeFrame frame 2 over it
    out.append(_chunk(2, _seg(0x02, struct.pack('<IH', us, 1)),                                # timer
                      _seg(0x05, struct.pack('<HHHH', bw, bh, 1, 0), 2),                       # 8-bit buffers
                      _seg(0x0A, struct.pack('<HHH', W, H, 0), 2), _seg(0x01)))                  # video mode
    out.append(_chunk(0, _seg(0x01)))
    prev_px, prev_pal = None, None
    for px, pal in frames:
        q = px.reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).reshape(bh * bw, 16)            # 4x4 source per block
        if prev_px is None:
            changed = np.ones(len(q), bool)
        else:
            changed = (q != prev_px).any(axis=1)
        solid = (q == q[:, :1]).all(axis=1)
        ops = np.where(~changed, 0x0, np.where(solid, 0xE, 0xC)).astype(np.uint8)
        data = b''.join(bytes(q[k, :1]) if ops[k] == 0xE else bytes(q[k]) for k in np.nonzero(changed)[0])
        cmap = bytes((ops[0::2] | (ops[1::2] << 4)).astype(np.uint8))
        segs = [_seg(0x0C, struct.pack('<HH', 0, 255) + pal)] if pal != prev_pal else []
        segs += [_seg(0x0F, cmap), _seg(0x11, bytes(12) + struct.pack('<H', 1) + data),
                 _seg(0x07, struct.pack('<H', 0)), _seg(0x01)]
        # one chunk per frame when it fits (a chunk's size is 16-bit); else the palette, then the map, alone
        while sum(map(len, segs)) > 0xFFFF:
            out.append(_chunk(3, segs.pop(0)))
        out.append(_chunk(3, *segs))
        prev_px, prev_pal = q, pal
    out.append(_chunk(5, _seg(0x00)))
    blob = b''.join(out)
    open(out_path, 'wb').write(blob)
    return len(blob)


def ds2(ds2_dir: str, movies_dir: str, ovr: str) -> list:
    """Write D2FLI<n>.mve (movies_dir), D2FLS<n>.ogg and mvesnd.2da (ovr) for MOVIES; return the names."""
    import shutil
    os.makedirs(movies_dir, exist_ok=True)
    rows, done = [], []
    for n in MOVIES:
        fli = fli_file(ds2_dir, n)
        ogg = gamedirs.cd_file(ds2_dir, f'MUSIC/Track{n + 36:02d}.ogg')
        if not fli:
            print(f'  fli2mve: no {n}.FLI in {ds2_dir}, its stills {stills_name(n)} stand in')
            continue
        info = encode(fli, os.path.join(movies_dir, movie_name(n) + '.mve'), FRAME_MS,
                      DELAY_MS.get(n, DEFAULT_DELAY_MS))
        snd = '*'
        if ogg:
            shutil.copyfile(ogg, os.path.join(ovr, sound_name(n) + '.ogg'))
            snd = sound_name(n)
        rows.append(f'{movie_name(n):<10}{movie_name(n):<10}{snd}')
        done.append(movie_name(n))
        print(f"  {movie_name(n)}.mve: {info['lead']} black + {info['frames']} frames x {info['us'] / 1000:.0f} ms, "
              f"{info['size']} bytes"
              f"{', track ' + str(n + 36) if ogg else ', no CD track'}")
    with open(os.path.join(ovr, 'mvesnd.2da'), 'w', encoding='ascii', newline='\n') as f:
        f.write('2DA V1.0\n*\n          override  sound_override\n' + ''.join(r + '\n' for r in rows))
    return done


if __name__ == '__main__':
    a = sys.argv[1:]
    print(encode(a[0], a[1], *map(int, a[2:4])))
