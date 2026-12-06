"""Scan the stock CRE V1.0 files of IE game installs (chitin.key BIFFs + override) for MC_WAS flags with
more than one bit set. usage: scan_mc_was_cre.py <game dir>..."""
import os, struct, sys, collections

MC_WAS_ANY = 0x1F8

def cres(game):
    key = open(os.path.join(game, "chitin.key"), "rb").read()
    nbif, nres, obif, ores = struct.unpack_from("<4I", key, 8)
    bifs = []
    for i in range(nbif):
        ln, on, nl, loc = struct.unpack_from("<IIHH", key, obif + 12 * i)
        bifs.append(key[on:on + nl].rstrip(b"\0").decode().replace("\\", "/"))
    want = collections.defaultdict(dict)
    for i in range(nres):
        name, typ, loc = struct.unpack_from("<8sHI", key, ores + 14 * i)
        if typ == 0x3F1:
            want[loc >> 20][loc & 0x3FFF] = name.rstrip(b"\0").decode()
    seen = set()
    ov = os.path.join(game, "override")
    if os.path.isdir(ov):
        for f in os.listdir(ov):
            if f.lower().endswith(".cre"):
                seen.add(f[:-4].upper())
                yield f[:-4], open(os.path.join(ov, f), "rb").read()
    for bi, files in want.items():
        p = os.path.join(game, bifs[bi])
        if not os.path.exists(p):
            continue
        b = open(p, "rb").read()
        if b[:8] != b"BIFFV1  ":
            continue
        nf, nt, off = struct.unpack_from("<3I", b, 8)
        for j in range(nf):
            loc, o, sz, t, _ = struct.unpack_from("<IIIHH", b, off + 16 * j)
            n = files.get(loc & 0x3FFF)
            if n and n.upper() not in seen:
                yield n, b[o:o + sz]

for game in sys.argv[1:]:
    total = hits = 0
    for name, d in cres(game):
        if d[:8] != b"CRE V1.0":
            continue
        total += 1
        flags = struct.unpack_from("<I", d, 0x10)[0]
        was = flags & MC_WAS_ANY
        cls = d[0x273]
        if was and (was & (was - 1)):
            hits += 1
            print(f"  {name}: MC_FLAGS {flags:#x} MC_WAS {was:#x} class {cls}")
    print(f"{os.path.basename(game)}: {total} CRE V1.0, {hits} with several MC_WAS bits")
