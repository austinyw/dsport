"""SCMD object animation scripts (see ref/yuan-ti/.github/instructions/dsun-exe-reference.md §3).
Header: 32 u16 start indexes, slot = facing*8 + action (facings N,E,S,W; actions 0 stand,1 walk,7 walk-diag,
4 melee attack, 5 ranged...), then 8 bytes. Records (8 bytes): frame, delay(96Hz), flags, dx, dy, hx, hy, sound.
Flags: 1 jump(byte0=target), 2 stop, 4 mirror, 0x10 moved, 0x40 use hot spot."""
import struct
FACINGS = 'NESW'


def parse(b: bytes):
    starts = list(struct.unpack_from('<32H', b, 0))
    recs = [struct.unpack_from('<BBBbbbbB', b, 0x48 + 8*i) for i in range((len(b) - 0x48) // 8)]
    return starts, recs


def sequence(recs, start, limit=64):
    """Follow records from `start` until stop/loop; returns list of (frame, delay, mirror, hx, hy, flags)."""
    out, i, seen = [], start, set()
    while 0 <= i < len(recs) and len(out) < limit:
        fr, dl, fl, dx, dy, hx, hy, snd = recs[i]
        if fl & 1:                      # jump
            if fr in seen:
                break
            i = fr; continue
        seen.add(i)
        out.append((fr, dl if dl <= 99 else dl*10, bool(fl & 4), hx, hy, fl))
        if fl & 2:
            break
        i += 1
    return out
