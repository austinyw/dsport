"""Export a classic Infinity Engine game's area backgrounds as PNGs (reference only).

usage: ie_area_export.py GAMEDIR OUTDIR [--only WED,WED] [--no-extras | --metadata-only]

Read-only on GAMEDIR (chitin.key + BIFs + override/). Writes into OUTDIR:
  areas/<WED>.png        overlay 0 of every WED, primary tile frame 0, stitched
                         from its TIS (64x64 palette tiles), doors/animations
                         left in their base state
  areas/<WED>N.png       the night WED of the same area, when the game has one
  areas/<AREA>_mini.png  the MOS of the area's name (the minimap), if any
  areas/<AREA>LM/HT/SR.png  the light, height and search BMPs, if any
  areas/<WED>.json       geometry and all matching ARE records (also with --metadata-only)
  contact_NN.png         labelled thumbnail sheets of the day backgrounds
  index.json             per WED: areas using it, area names, size, night, missing
Handles BIFFV1, BIFCV1.0 (block zlib, .cbf) and "BIF V1.0" (whole-file zlib),
and finds BIFs by file name anywhere under GAMEDIR (cd folders).
Written for ie-area-art-reference (2026-12-12): the painted IE areas are a
quality reference for the area3d renders, never used or shipped in the port.
"""
import io
import json
import os
import struct
import sys
import zlib

from PIL import Image, ImageDraw, ImageFont

T_BMP, T_MOS, T_TIS, T_WED, T_TLK, T_ARE, T_WMP = 0x001, 0x3EC, 0x3EB, 0x3E9, 0x407, 0x3F2, 0x3F7
EXT = {T_BMP: "bmp", T_MOS: "mos", T_TIS: "tis", T_WED: "wed", T_ARE: "are", T_WMP: "wmp"}


class Game:
    def __init__(self, gamedir):
        self.dir = gamedir
        files = {}
        for root, _dirs, names in os.walk(gamedir):
            for n in names:
                files.setdefault(n.lower(), os.path.join(root, n))
        self.files = files
        key = open(files["chitin.key"], "rb").read()
        nbif, nres, boff, roff = struct.unpack_from("<4I", key, 8)
        self.bifs = []
        for i in range(nbif):
            _size, noff, nlen, _loc = struct.unpack_from("<IIHH", key, boff + 12 * i)
            self.bifs.append(key[noff:noff + nlen].rstrip(b"\0").decode(errors="replace"))
        self.res = {}
        for i in range(nres):
            name, typ, loc = struct.unpack_from("<8sHI", key, roff + 14 * i)
            self.res[(name.rstrip(b"\0").decode(errors="replace").upper(), typ)] = loc
        self.override = {}
        ov = next((os.path.join(gamedir, d) for d in os.listdir(gamedir) if d.lower() == "override"), None)
        if ov:
            rev = {v: k for k, v in EXT.items()}
            for n in os.listdir(ov):
                base, _, ext = n.rpartition(".")
                if ext.lower() in rev:
                    self.override[(base.upper(), rev[ext.lower()])] = os.path.join(ov, n)
        self.cache = {}
        self.missing_bifs = set()

    def names(self, typ):
        return sorted({n for (n, t) in list(self.res) + list(self.override) if t == typ})

    def bif(self, b):
        if b in self.cache:
            return self.cache[b]
        if len(self.cache) > 6:
            self.cache.clear()
        path = self.bifs[b].replace("\\", "/")
        base = path.rsplit("/", 1)[-1].lower()
        p = self.files.get(base) or self.files.get(base.rsplit(".", 1)[0] + ".cbf")
        data = None
        if p:
            data = open(p, "rb").read()
            if data[:8] == b"BIF V1.0":
                nlen = struct.unpack_from("<I", data, 8)[0]
                data = zlib.decompress(data[12 + nlen + 8:])
            elif data[:8] == b"BIFCV1.0":
                out, pos = [], 12
                while pos < len(data):
                    _dl, cl = struct.unpack_from("<II", data, pos)
                    out.append(zlib.decompress(data[pos + 8:pos + 8 + cl]))
                    pos += 8 + cl
                data = b"".join(out)
            if data[:8] != b"BIFFV1  ":
                data = None
        if data is None:
            self.missing_bifs.add(self.bifs[b])
        self.cache[b] = data
        return data

    def get(self, name, typ):
        """Resource bytes; TIS comes back as raw tiles without the file header."""
        name = name.upper()
        if (name, typ) in self.override:
            data = open(self.override[(name, typ)], "rb").read()
            if typ == T_TIS and data[:8] == b"TIS V1  ":
                hdr = struct.unpack_from("<I", data, 16)[0]
                data = data[hdr:]
            return data
        loc = self.res.get((name, typ))
        if loc is None:
            return None
        data = self.bif(loc >> 20)
        if data is None:
            return None
        nf, nt, eoff = struct.unpack_from("<3I", data, 8)
        if typ == T_TIS:
            idx = (loc >> 14) & 0x3F
            for j in range(nt):
                l, off, cnt, size, _t = struct.unpack_from("<IIIIH", data, eoff + 16 * nf + 20 * j)
                if ((l >> 14) & 0x3F) == idx:
                    return data[off:off + cnt * size]
            return None
        idx = loc & 0x3FFF
        for j in range(nf):
            l, off, size, _t, _u = struct.unpack_from("<IIIHH", data, eoff + 16 * j)
            if (l & 0x3FFF) == idx:
                return data[off:off + size]
        return None


def tile_image(tis, i):
    """One 64x64 palette tile (1024-byte BGRA palette + 4096 indices) as RGB."""
    base = i * 5120
    if base + 5120 > len(tis):
        return None
    pal = tis[base:base + 1024]
    rgb = bytearray(768)
    rgb[0::3], rgb[1::3], rgb[2::3] = pal[2::4], pal[1::4], pal[0::4]
    im = Image.frombytes("P", (64, 64), tis[base + 1024:base + 5120])
    im.putpalette(bytes(rgb))
    return im.convert("RGB")


def render_wed(game, wed_name):
    """(image, info) of overlay 0, or (None, reason)."""
    wed = game.get(wed_name, T_WED)
    if not wed or wed[:8] != b"WED V1.3":
        return None, "no WED"
    ooff = struct.unpack_from("<I", wed, 0x10)[0]
    w, h, tis_name, _u, _m, tmoff, lkoff = struct.unpack_from("<HH8sHHII", wed, ooff)
    tis_name = tis_name.rstrip(b"\0").decode(errors="replace")
    tis = game.get(tis_name, T_TIS)
    if not tis:
        return None, f"no TIS {tis_name}"
    if len(tis) % 5120:
        return None, f"TIS {tis_name} not palette tiles"
    img = Image.new("RGB", (w * 64, h * 64))
    novl = struct.unpack_from("<I", wed, 0x08)[0]
    under = {}  # overlay n (water, lava) shown where a base tile is colour-keyed green
    for n in range(1, min(novl, 8)):
        ow, oh, otn, _u2, _m2, otm, olk = struct.unpack_from("<HH8sHHII", wed, ooff + 0x18 * n)
        otis = game.get(otn.rstrip(b"\0").decode(errors="replace"), T_TIS) if ow and oh else None
        if otis and len(otis) % 5120 == 0:
            under[n] = (ow, oh, otm, olk, otis, {})
    tiles = {}
    for y in range(h):
        for x in range(w):
            ent = tmoff + 10 * (y * w + x)
            start = struct.unpack_from("<H", wed, ent)[0]
            mask = wed[ent + 6]
            t = struct.unpack_from("<H", wed, lkoff + 2 * start)[0]
            if t not in tiles:
                tiles[t] = tile_image(tis, t)
            tile = tiles[t]
            if tile is None:
                continue
            ovl = [n for n in under if mask & (1 << n)]
            if ovl:
                ow, oh, otm, olk, otis, ocache = under[ovl[0]]
                ostart = struct.unpack_from("<H", wed, otm + 10 * ((y % oh) * ow + x % ow))[0]
                ot = struct.unpack_from("<H", wed, olk + 2 * ostart)[0]
                if ot not in ocache:
                    ocache[ot] = tile_image(otis, ot)
                if ocache[ot] is not None:
                    keyed = Image.new("L", (64, 64), 0)
                    keyed.putdata([0 if p == (0, 255, 0) else 255 for p in tile.getdata()])
                    under_tile = ocache[ot].copy()
                    under_tile.paste(tile, (0, 0), keyed)
                    tile = under_tile
            img.paste(tile, (x * 64, y * 64))
    return img, tis_name


def decode_mos(data):
    if data[:4] == b"MOSC":
        data = zlib.decompress(data[12:])
    if data[:8] != b"MOS V1  ":
        return None
    w, h, cols, rows, bs, poff = struct.unpack_from("<HHHHII", data, 8)
    img = Image.new("RGB", (w, h))
    n = cols * rows
    toff = poff + 1024 * n
    doff = toff + 4 * n
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            tw = min(bs, w - c * bs)
            th = min(bs, h - r * bs)
            pal = data[poff + 1024 * i:poff + 1024 * (i + 1)]
            rgb = bytearray(768)
            rgb[0::3], rgb[1::3], rgb[2::3] = pal[2::4], pal[1::4], pal[0::4]
            o = doff + struct.unpack_from("<I", data, toff + 4 * i)[0]
            t = Image.frombytes("P", (tw, th), data[o:o + tw * th])
            t.putpalette(bytes(rgb))
            img.paste(t.convert("RGB"), (c * bs, r * bs))
    return img


def area_names(game):
    """{area: name} from the worldmap captions and dialog.tlk, best effort."""
    out = {}
    if "torment.exe" in game.files:  # PST's worldmap captions are not area names
        return out
    try:
        tlk = open(game.files["dialog.tlk"], "rb").read()
        cnt, soff = struct.unpack_from("<II", tlk, 10)  # after "TLK V1  " + language u16

        def s(ref):
            if ref < 0 or ref >= cnt:
                return ""
            o, ln = struct.unpack_from("<II", tlk, 18 + 26 * ref + 18)
            return tlk[soff + o:soff + o + ln].decode("cp1252", errors="replace").strip()
        for wm in game.names(T_WMP):
            d = game.get(wm, T_WMP)
            if not d:
                continue
            if d[:4] == b"WMPC":
                d = zlib.decompress(d[12:])
            if d[:8] != b"WMAPV1.0":
                continue
            nmaps, moff = struct.unpack_from("<II", d, 8)
            for m in range(nmaps):
                base = moff + 0xB8 * m
                na, aoff = struct.unpack_from("<II", d, base + 0x20)
                for a in range(na):
                    e = aoff + 0xF0 * a
                    code = d[e:e + 8].rstrip(b"\0").decode(errors="replace").upper()
                    cap, tip = struct.unpack_from("<ii", d, e + 0x40)
                    name = s(cap) or s(tip)
                    if code and name and code not in out:
                        out[code] = name
    except Exception as e:  # noqa: BLE001 - names are optional
        print("area names:", e)
    return out


def contact_sheets(outdir, rows, thumb=256, cols=8, per=64):
    font = ImageFont.load_default()
    sheets = []
    for k in range(0, len(rows), per):
        chunk = rows[k:k + per]
        cell_h = thumb + 28
        sheet = Image.new("RGB", (cols * thumb, ((len(chunk) + cols - 1) // cols) * cell_h), (24, 24, 24))
        dr = ImageDraw.Draw(sheet)
        for i, r in enumerate(chunk):
            im = Image.open(os.path.join(outdir, "areas", r["wed"] + ".png"))
            im.thumbnail((thumb - 4, thumb - 4))
            x, y = (i % cols) * thumb, (i // cols) * cell_h
            sheet.paste(im, (x + 2, y + 2))
            label = ",".join(r["areas"][:2]) or r["wed"]
            dr.text((x + 3, y + thumb), label, fill=(255, 255, 200), font=font)
            if r["names"]:
                dr.text((x + 3, y + thumb + 12), r["names"][0][:40], fill=(180, 180, 180), font=font)
        p = os.path.join(outdir, f"contact_{k // per + 1:02}.png")
        sheet.save(p)
        sheets.append(p)
    return sheets


def label(data, offset, size=32):
    return data[offset:offset + size].split(b"\0")[0].decode("latin1")


def area_geometry(data):
    # IWD2's V9.1 inserts 16 bytes before the section directory.
    gap = 16 if data.startswith(b"AREAV9.1") else 0
    vertices, = struct.unpack_from("<I", data, 0x7c + gap)

    def points(first, count):
        return [struct.unpack_from("<hh", data, vertices + 4*i) for i in range(first, first + count)]

    ent, count = struct.unpack_from("<II", data, 0x68 + gap)
    entries = [dict(name=label(data, p), point=struct.unpack_from("<HH", data, p+32))
               for p in range(ent, ent + 104*count, 104)]
    count, start = struct.unpack_from("<HI", data, 0x5a + gap)
    travel = []
    for p in range(start, start + 196*count, 196):
        kind, *box, n, first = struct.unpack_from("<H4hHI", data, p+32)
        if kind == 2:
            travel.append(dict(name=label(data, p), bounds=box, points=points(first, n),
                               destination=label(data, p+56, 8), entrance=label(data, p+64),
                               flags=struct.unpack_from("<I", data, p+96)[0]))
    count, start = struct.unpack_from("<II", data, 0xa4 + gap)
    doors = []
    for p in range(start, start + 200*count, 200):
        op, no, nc, cl = struct.unpack_from("<IHHI", data, p+44)
        oi, nio, nic, ci = struct.unpack_from("<IHHI", data, p+72)
        doors.append(dict(name=label(data, p), wed=label(data, p+32, 8),
                          open=points(op, no), closed=points(cl, nc),
                          open_cells=points(oi, nio), closed_cells=points(ci, nic)))
    return dict(outdoor=bool(data[0x48] & 1), entrances=entries, travel=travel,
                exits=[t for t in travel if t["destination"]], doors=doors)


def geometry(game, wed, areas):
    data = game.get(wed, T_WED)
    count, _, secondary, doors = struct.unpack_from("<4I", data, 12)
    nwalls, walls, vertices = struct.unpack_from("<III", data, secondary)

    def polygons(offset, number):
        result = []
        for p in range(offset, offset + 18*number, 18):
            first, n, flags = struct.unpack_from("<IIB", data, p)
            pts = [struct.unpack_from("<hh", data, vertices + 4*i) for i in range(first, first+n)]
            result.append(dict(flags=flags, baseline=pts[:2] if flags & 5 else [],
                               points=pts[2:] if flags & 4 else pts))
        return result

    leaves = []
    for p in range(doors, doors + 26*count, 26):
        no, nc, op, cl = struct.unpack_from("<HHII", data, p+14)
        leaves.append(dict(name=label(data, p, 8), open=polygons(op, no), closed=polygons(cl, nc)))
    return dict(walls=polygons(walls, nwalls), doors=leaves,
                areas={a: area_geometry(game.get(a, T_ARE)) for a in sorted(areas)})


def main():
    args = sys.argv[1:]
    only = None
    extras = "--no-extras" not in args
    if "--only" in args:
        only = set(args[args.index("--only") + 1].upper().split(","))
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--only")]
    gamedir, outdir = pos[0], pos[1]
    game = Game(gamedir)
    adir = os.path.join(outdir, "areas")
    os.makedirs(adir, exist_ok=True)
    names = area_names(game)
    wed_areas = {}
    for a in game.names(T_ARE):
        d = game.get(a, T_ARE)
        if d and d[:4] == b"AREA":
            wed_areas.setdefault(d[8:16].rstrip(b"\0").decode(errors="replace").upper(), []).append(a)
    weds = game.names(T_WED)
    wedset = set(weds)
    day = [w for w in weds if not (w.endswith("N") and w[:-1] in wedset)]
    if only:
        day = [w for w in day if w in only]
    rows, missing = [], []
    for w in day:
        if extras and game.get(w, T_WED):
            meta = geometry(game, w, wed_areas.get(w, []))
            with open(os.path.join(adir, w + ".json"), "w", encoding="utf8") as out:
                json.dump(meta, out)
        if "--metadata-only" in args:
            continue
        img, info = render_wed(game, w)
        if img is None:
            missing.append({"wed": w, "why": info})
            print("skip", w, info)
            continue
        img.save(os.path.join(adir, w + ".png"), compress_level=3)
        row = {"wed": w, "tis": info, "areas": wed_areas.get(w, []),
               "names": [names[a] for a in wed_areas.get(w, []) if a in names],
               "width": img.width, "height": img.height, "night": False, "extras": []}
        if w + "N" in wedset:
            nimg, ninfo = render_wed(game, w + "N")
            if nimg is not None:
                nimg.save(os.path.join(adir, w + "N.png"), compress_level=3)
                row["night"] = True
            else:
                missing.append({"wed": w + "N", "why": ninfo})
        if extras:
            for a in row["areas"] or [w]:
                d = game.get(a, T_MOS)
                if d:
                    m = decode_mos(d)
                    if m:
                        m.save(os.path.join(adir, a + "_mini.png"))
                        row["extras"].append(a + "_mini")
                for suf in ("LM", "HT", "SR"):
                    d = game.get(a + suf, T_BMP)
                    if d:
                        try:
                            Image.open(io.BytesIO(d)).save(os.path.join(adir, a + suf + ".png"))
                            row["extras"].append(a + suf)
                        except Exception as e:  # noqa: BLE001
                            print("bmp", a + suf, e)
        rows.append(row)
    if "--metadata-only" in args:
        return
    sheets = contact_sheets(outdir, rows)
    nights = sum(1 for w in weds if w.endswith("N") and w[:-1] in wedset)
    summary = {"game": gamedir, "wed_total": len(weds), "wed_day": len(day), "wed_night": nights,
               "exported_day": len(rows), "exported_night": sum(r["night"] for r in rows),
               "missing": missing, "missing_bifs": sorted(game.missing_bifs), "contact_sheets": len(sheets)}
    json.dump({"summary": summary, "areas": rows}, open(os.path.join(outdir, "index.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
