"""Count a game's areas whose WED name is missing from a GemRB reverbs.2da.

usage: ie_area_reverb_scan.py GAMEDIR REVERBS_2DA  (read-only; chitin.key + BIFs + override)
Prints the area counts, then each area GemRB finds no profile for (ARE header
reverb 0 and WED name not in the table) with its area type flags and the
area-type fallback it would get. A table with no rows lists every area whose
ARE header reverb is 0. Written for upstream-mapreverb-unlisted-maps (2026-12-05).
"""
import os
import struct
import sys

ARE, WED = 0x3F2, 0x3E9


def ci(path):
    """Case-insensitive path resolve."""
    parts = path.replace("\\", "/").split("/")
    cur = parts[0] + "/" if parts[0].endswith(":") else parts[0]
    for p in parts[1:]:
        if not p:
            continue
        try:
            names = os.listdir(cur)
        except OSError:
            return None
        m = [n for n in names if n.lower() == p.lower()]
        if not m:
            return None
        cur = os.path.join(cur, m[0])
    return cur


def main():
    game, table = sys.argv[1], sys.argv[2]
    key = open(ci(os.path.join(game, "chitin.key")), "rb").read()
    nbif, nres, boff, roff = struct.unpack_from("<4I", key, 8)
    bifs = []
    for i in range(nbif):
        size, noff, nlen, loc = struct.unpack_from("<IIHH", key, boff + 12 * i)
        bifs.append(key[noff:noff + nlen].rstrip(b"\0").decode())
    ares = {}
    for i in range(nres):
        name, typ, loc = struct.unpack_from("<8sHI", key, roff + 14 * i)
        if typ == ARE:
            ares[name.rstrip(b"\0").decode().upper()] = loc
    bifcache = {}

    def read_bif(loc):
        b = loc >> 20
        if b not in bifcache:
            p = ci(os.path.join(game, bifs[b]))
            bifcache[b] = open(p, "rb").read() if p else None
        data = bifcache[b]
        if data is None or data[:8] != b"BIFFV1  ":
            return None
        nf, nt, eoff = struct.unpack_from("<3I", data, 8)
        idx = loc & 0x3FFF
        for j in range(nf):
            l, off, size, typ, _ = struct.unpack_from("<IIIHH", data, eoff + 16 * j)
            if (l & 0x3FFF) == idx:
                return data[off:off + size]
        return None

    override = ci(os.path.join(game, "override"))
    over = {}
    if override:
        for n in os.listdir(override):
            if n.lower().endswith(".are"):
                over[n[:-4].upper()] = os.path.join(override, n)
    names = sorted(set(ares) | set(over))

    rows = {}
    for line in open(table).read().splitlines()[3:]:
        f = line.split()
        if len(f) >= 2 and f[1].isdigit():
            rows[f[0].upper()] = int(f[1])

    out = []
    for n in names:
        data = open(over[n], "rb").read() if n in over else read_bif(ares[n])
        if not data or data[:4] != b"AREA":
            continue
        wed = data[8:16].rstrip(b"\0").decode(errors="replace").upper()
        atype = struct.unpack_from("<H", data, 0x48)[0]
        big = 16 if data[4:8] == b"V9.1" else 0
        songs = struct.unpack_from("<I", data, 0xBC + big)[0]
        rev = struct.unpack_from("<I", data, songs + 0x50)[0] if len(data) >= songs + 0x54 else 0
        prof = rows.get(wed)
        out.append((n, wed, atype, rev, prof))
    unl = [o for o in out if o[4] is None and o[3] == 0]
    print(f"areas {len(out)}, listed {sum(1 for o in out if o[4] is not None)}, "
          f"unlisted with header 0: {len(unl)}")
    def fb(t):
        if t & (0x01 | 0x08 | 0x10):
            return "OUTSIDE"
        if t & 0x20:
            return "DUNGEON"
        return "DEFAULT"
    from collections import Counter
    print("fallback:", dict(Counter(fb(o[2]) for o in unl)))
    for o in unl:
        print(f"  {o[0]:8} wed={o[1]:8} type=0x{o[2]:04x} -> {fb(o[2])}")


main()
