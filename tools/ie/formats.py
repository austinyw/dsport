"""Writers for the Infinity Engine formats GemRB 0.9.6 reads (check layouts against
D:/Downloads/gemrb/gemrb-wt/ship-096/gemrb/plugins/*Importer; IESDP for field meaning).

All images handled here are paletted numpy arrays (uint8 HxW) plus a 256-entry RGB palette.
"""
import re
import struct
import numpy as np


def resref(s: str) -> bytes:
    b = s.encode('ascii')[:8]
    return b + b'\0' * (8 - len(b))


def pal_bgra(pal):
    """256 (r,g,b) -> 1024-byte BGRA palette block (IE order)."""
    out = bytearray()
    for r, g, b in pal:
        out += bytes((b, g, r, 0))
    return bytes(out)


# ---------------------------------------------------------------- TIS V1 (paletted)
def tis_tiles(img: np.ndarray, extra=()):
    """Split img (HxW, multiples of 64) into 64x64 tiles, row-major, then the `extra` tiles (door
    secondary tiles); identical tiles are stored once (more than half of a region's tiles repeat).
    Returns (unique tile bytes, TIS index of each grid cell, TIS index of each extra tile).
    The grid indexes go into the WED tile lookup table, the extra ones are WED secondary tiles."""
    h, w = img.shape
    assert h % 64 == 0 and w % 64 == 0
    tiles, index = [], {}

    def add(t):
        b = np.ascontiguousarray(t, np.uint8).tobytes()
        if b not in index:
            index[b] = len(tiles); tiles.append(b)
        return index[b]
    grid = [add(img[y:y+64, x:x+64]) for y in range(0, h, 64) for x in range(0, w, 64)]
    return tiles, grid, [add(t) for t in extra]


def write_tis(tiles, pal) -> bytes:
    """tiles: 4096-byte paletted 64x64 tiles (tis_tiles); every tile shares `pal`."""
    p = pal_bgra(pal)
    hdr = b'TIS V1  ' + struct.pack('<IIII', len(tiles), 0x1400, 0x18, 0x40)
    return hdr + b''.join(p + t for t in tiles)


# ---------------------------------------------------------------- MOS V1 (uncompressed)
def write_mos(img: np.ndarray, pal) -> bytes:
    h, w = img.shape
    cols, rows = (w + 63) // 64, (h + 63) // 64
    p = pal_bgra(pal)
    blocks = []
    for by in range(rows):
        for bx in range(cols):
            blocks.append(img[by*64:min(h, by*64+64), bx*64:min(w, bx*64+64)].tobytes())
    hdr = b'MOS V1  ' + struct.pack('<HHHHII', w, h, cols, rows, 64, 0x18)
    pals = p * len(blocks)
    offs, o = [], 0
    for b in blocks:
        offs.append(o); o += len(b)
    return hdr + pals + struct.pack(f'<{len(offs)}I', *offs) + b''.join(blocks)


# ---------------------------------------------------------------- WED V1.3
WF_BASELINE, WF_DITHER, WF_HOVER, WF_COVERANIMS = 1, 2, 4, 8


def write_wed(tis_ref: str, w_tiles: int, h_tiles: int, polygons=(), secondary=None, doors=(),
              tile_ids=None) -> bytes:
    """One overlay. polygons: list of (points[(x,y)...], flags) wall polygons (optional).
    When WF_HOVER is set, points[:2] are the baseline (base0, base1) and points[2:] are the outline.
    Every polygon is placed in every wall group it overlaps (groups are 640x480 px cells).
    secondary: {tilemap index: TIS tile} shown while a door over it is closed.
    doors: list of (name, tilemap indexes); primary tiles are open, so each door is written 'closed'
    (GemRB: closedIndex = 1, the secondary tile). No door polygons (they only occlude actors).
    tile_ids: TIS tile of each tilemap cell (the tile lookup table; default: cell i -> tile i)."""
    n = w_tiles * h_tiles
    tile_ids = list(range(n)) if tile_ids is None else list(tile_ids)
    assert len(tile_ids) == n
    secondary = secondary or {}
    hdr_len, ovl_len, sec_len, door_len, poly_len = 0x20, 0x18, 0x14, 0x1A, 0x12
    ovl_off = hdr_len
    sec_off = ovl_off + ovl_len * 5          # original WEDs reserve 5 overlays
    tilemap_off = sec_off + sec_len
    tilemap = b''.join(struct.pack('<HHHBB2x', i, 1, secondary.get(i, 0xFFFF), 0, 0) for i in range(n))
    til_off = tilemap_off + len(tilemap)
    til = struct.pack(f'<{n}H', *tile_ids)
    doors_off = til_off + len(til)
    door_tiles_off = doors_off + door_len * len(doors)
    door_tiles = [c for _name, cells in doors for c in cells]
    door_tiles_b = struct.pack(f'<{len(door_tiles)}H', *door_tiles)
    # wall groups: ceil(w/10) x ceil(2h/15)  (WEDImporter::GetWallGroups)
    gw = -(-w_tiles // 10); gh = -(-(h_tiles * 2) // 15)
    groups = [[] for _ in range(gw * gh)]
    polys = list(polygons)
    for pi, (pts, fl) in enumerate(polys):
        outline = pts[2:] if fl & WF_HOVER else pts
        xs = [p[0] for p in outline]; ys = [p[1] for p in outline]
        for gy in range(max(0, min(ys) // 480), min(gh, max(ys) // 480 + 1)):
            for gx in range(max(0, min(xs) // 640), min(gw, max(xs) // 640 + 1)):
                groups[gy * gw + gx].append(pi)
    plt, wg = [], b''
    for g in groups:
        wg += struct.pack('<HH', len(plt), len(g)); plt += g
    wg_off = door_tiles_off + len(door_tiles_b)
    poly_off = wg_off + len(wg)
    verts, ph = [], b''
    for pts, fl in polys:
        outline = pts[2:] if fl & WF_HOVER else pts
        xs = [p[0] for p in outline]; ys = [p[1] for p in outline]
        # Gem_Polygon::Rasterize resizes rasterData to BBox.h - 1 and clips y_bot to BBox.h - 1,
        # so maxY + 1 keeps the bottom scanline rasterized.
        ph += struct.pack('<IIBBHHHH', len(verts), len(pts), fl, 0xFF, min(xs), max(xs), min(ys), max(ys) + 1)
        verts += pts
    plt_off = poly_off + len(ph)
    pltb = struct.pack(f'<{len(plt)}H', *plt)
    vert_off = plt_off + len(pltb)
    vb = b''.join(struct.pack('<hh', x, y) for x, y in verts)
    # door polygons: none; offset just past the wall polygons (WEDImporter::GetDoorPolygonCount)
    dpoly = poly_off + poly_len * len(polys)
    db, start = b'', 0
    for name, cells in doors:
        db += struct.pack('<8sHHHHHII', resref(name), 1, start, len(cells), 0, 0, dpoly, dpoly)
        start += len(cells)
    hdr = b'WED V1.3' + struct.pack('<IIIIII', 5, len(doors), ovl_off, sec_off, doors_off, door_tiles_off)
    ovl = struct.pack('<HH8sHHII', w_tiles, h_tiles, resref(tis_ref), 0, 0, tilemap_off, til_off)
    ovl += b'\0' * (ovl_len * 4)
    sec = struct.pack('<IIIII', len(polys), poly_off, vert_off, wg_off, plt_off)
    out = hdr + ovl + sec + tilemap + til + db + door_tiles_b + wg + ph + pltb + vb
    assert len(db) == door_len * len(doors) and len(ph) == poly_len * len(polys)
    assert len(hdr) == hdr_len
    return out


# ---------------------------------------------------------------- 8-bit BMP (SR/HT/LM maps)
def write_bmp8(img: np.ndarray, pal) -> bytes:
    h, w = img.shape
    stride = (w + 3) & ~3
    rows = b''.join(img[y].tobytes() + b'\0' * (stride - w) for y in range(h - 1, -1, -1))
    p = pal_bgra(pal)
    off = 14 + 40 + len(p)
    fh = b'BM' + struct.pack('<IHHI', off + len(rows), 0, 0, off)
    ih = struct.pack('<IiiHHIIiiII', 40, w, h, 1, 8, 0, len(rows), 0, 0, 256, 0)
    return fh + ih + p + rows


# ---------------------------------------------------------------- ARE V1.0
ARE_HDR = 0x11C
ACTOR_LEN, INFO_LEN, ENTR_LEN, AMBI_LEN, DOOR_LEN = 0x110, 0xC4, 0x68, 0xD4, 0xC8
DOOR_OPEN, DOOR_LOCKED, DOOR_TRANSPARENT, DOOR_HIDDEN, DOOR_LOCKEDINFOTEXT = 0x1, 0x2, 0x200, 0x2000, 0x8000
SONG_LEN, REST_LEN = 0x90, 0xE4
CONT_LEN, ITEM_LEN = 0xC0, 0x14
ANIM_LEN = 0x4C
# AreaAnimation::Flags: Active 1, NoShadow 4 (lightmap ignored), NoWall 0x40, Background 0x100 (under the actors),
# Combat 0x1000 (drawn in combat too)
ANIM_BACKGROUND = 0x1 | 0x4 | 0x40 | 0x100 | 0x1000
CONTAINER_PILE = 4


AT_OUTDOOR, AT_DAYNIGHT, AT_CITY, AT_CAN_REST_INDOORS = 0x1, 0x2, 0x8, 0x80     # ARE area type bits (GemRB Map.h)


class Area:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.flags = 0
        # city | can-rest-indoors; DS1 drops can-rest (build_game.py, rest-fire-rings-healing). Stage B adds
        # outdoor | day/night to the outdoor DS1/DS2 areas (daynight.py, day-night-cycle)
        self.area_type = AT_CITY | AT_CAN_REST_INDOORS
        self.script = ''
        self.actors = []    # dicts: oid, name, x, y, cre, orient, dialog
        self.spawns = []
        self.entrances = []  # (name, x, y, orient)
        self.regions = []   # dicts: name, type(0 trap,1 info,2 travel), poly[(x,y)], dest_area, dest_entrance, script, strref, cursor
        self.songs = [0] * 5          # day, night, win, battle, lose (songlist indices)
        self.doors = []     # dicts: name (script name), wed (WED door id), flags, open/closed (polygons),
                            # open_ib/closed_ib (search-map cells), use [(x,y),(x,y)], lock (difficulty), cursor
        self.containers = []  # dicts: name (script name), x, y, type, bbox (l,t,r,b), items [(ITM resref, charges)]
        self.animations = []  # dicts: name, x, y, bam, flags (AREImporter::GetAreaAnimation)

    def build(self) -> bytes:
        verts = []
        # ---- actors (AREImporter::GetActor)
        act = b''
        for a in self.actors:
            rec = bytearray(ACTOR_LEN)
            rec[0:32] = a['name'].encode('latin1')[:31].ljust(32, b'\0')
            struct.pack_into('<hhhh', rec, 0x20, a['x'], a['y'], a['x'], a['y'])
            sn = a.get('script_name')
            if sn:                                               # AF_NAME_OVERRIDE: the ARE name is the script name
                rec[0:32] = sn.encode('latin1')[:31].ljust(32, b'\0')
            struct.pack_into('<I', rec, 0x28, 1 | (8 if sn else 0))   # bit0: CRE not attached
            struct.pack_into('<H', rec, 0x34, a.get('orient', 0))
            struct.pack_into('<I', rec, 0x40, a.get('schedule', 0xFFFFFF))
            rec[0x48:0x50] = resref(a.get('dialog', ''))
            rec[0x80:0x88] = resref(a['cre'])
            act += rec
        # ---- info points / triggers / travel (AREImporter::GetInfoPoint)
        info = b''
        for r in self.regions:
            rec = bytearray(INFO_LEN)
            pts = r['poly']
            rec[0:32] = r['name'].encode('latin1')[:31].ljust(32, b'\0')
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            struct.pack_into('<HhhhhHI', rec, 0x20, r['type'], min(xs), min(ys), max(xs), max(ys), len(pts), len(verts))
            struct.pack_into('<I', rec, 0x30, 0)
            struct.pack_into('<I', rec, 0x34, r.get('cursor', 0))
            rec[0x38:0x40] = resref(r.get('dest_area', ''))
            rec[0x40:0x60] = r.get('dest_entrance', '').encode('latin1')[:31].ljust(32, b'\0')
            struct.pack_into('<I', rec, 0x60, r.get('flags', 0))
            struct.pack_into('<i', rec, 0x64, r.get('strref', -1))
            struct.pack_into('<H', rec, 0x6C, r.get('trapped', 0))   # proximity triggers fire only when set
            struct.pack_into('<hh', rec, 0x70, r.get('launch_x', 0), r.get('launch_y', 0))   # "at feet" of its script
            rec[0x7C:0x84] = resref(r.get('script', ''))
            struct.pack_into('<hh', rec, 0x84, r.get('use_x', (min(xs)+max(xs))//2), r.get('use_y', (min(ys)+max(ys))//2))
            verts += pts
            info += rec
        # ---- doors (AREImporter::GetDoor); polygons and impeded cells live in the vertex list
        drs = b''
        for d in self.doors:
            rec = bytearray(DOOR_LEN)
            rec[0:32] = d['name'].encode('latin1')[:31].ljust(32, b'\0')
            rec[0x20:0x28] = resref(d['wed'])
            struct.pack_into('<I', rec, 0x28, d.get('flags', 0))
            op, cp, oib, cib = d['open'], d['closed'], d.get('open_ib', []), d.get('closed_ib', [])
            bbox = lambda p: (min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p))
            o_first = len(verts); verts += op
            c_first = len(verts); verts += cp
            struct.pack_into('<IHHI', rec, 0x2C, o_first, len(op), len(cp), c_first)
            struct.pack_into('<4h', rec, 0x38, *bbox(op))
            struct.pack_into('<4h', rec, 0x40, *bbox(cp))
            oi_first = len(verts); verts += oib
            ci_first = len(verts); verts += cib
            struct.pack_into('<IHHI', rec, 0x48, oi_first, len(oib), len(cib), ci_first)
            struct.pack_into('<I', rec, 0x68, d.get('cursor', 30))
            rec[0x80:0x88] = resref(d.get('script', ''))   # door script (a door leaf's USE/LOOK: Clicked)
            struct.pack_into('<I', rec, 0x8C, d.get('lock', 0))
            (u0x, u0y), (u1x, u1y) = d['use']
            struct.pack_into('<hhhh', rec, 0x90, u0x, u0y, u1x, u1y)
            struct.pack_into('<i', rec, 0x98, d.get('locked_str', -1))  # shown when locked (DOOR_LOCKEDINFOTEXT)
            struct.pack_into('<i', rec, 0xBC, -1)                   # dialog speaker name
            drs += rec
        # ---- containers (AREImporter::GetContainer): a pile with no vertices keeps its bounding box
        cnt, itm = b'', b''
        n_items = 0
        for c in self.containers:
            rec = bytearray(CONT_LEN)
            rec[0:32] = c['name'].encode('latin1')[:31].ljust(32, b'\0')
            struct.pack_into('<hhH', rec, 0x20, c['x'], c['y'], c.get('type', CONTAINER_PILE))
            struct.pack_into('<4h', rec, 0x38, *c['bbox'])
            struct.pack_into('<II', rec, 0x40, n_items, len(c['items']))
            struct.pack_into('<i', rec, 0x84, -1)                    # no "won't open" text
            cnt += rec
            for res, charges in c['items']:
                r = bytearray(ITEM_LEN)
                r[0:8] = resref(res)
                struct.pack_into('<H', r, 0x0A, charges)
                itm += r
                n_items += 1
        # ---- area animations (AREImporter::GetAreaAnimation)
        anims = b''
        for an in self.animations:
            rec = bytearray(ANIM_LEN)
            rec[0:32] = an['name'].encode('latin1')[:31].ljust(32, b'\0')
            struct.pack_into('<hhI', rec, 0x20, an['x'], an['y'], 0x00FFFFFF)   # shown all 24 hours
            rec[0x28:0x30] = resref(an['bam'])
            struct.pack_into('<I', rec, 0x34, an.get('flags', ANIM_BACKGROUND))
            struct.pack_into('<h', rec, 0x38, an.get('height', 0))
            anims += rec
        # ---- entrances
        ent = b''
        for nm, x, y, o in self.entrances:
            rec = bytearray(ENTR_LEN)
            rec[0:32] = nm.encode('latin1')[:31].ljust(32, b'\0')
            struct.pack_into('<hhH', rec, 0x20, x, y, o)
            ent += rec
        vb = b''.join(struct.pack('<hh', x, y) for x, y in verts)
        song = bytearray(SONG_LEN)                       # song + rest headers are always read
        struct.pack_into('<5i', song, 0, *self.songs)
        rest = bytearray(REST_LEN)
        for i in range(10):
            struct.pack_into('<i', rest, 0x20 + 4*i, -1)       # rest strrefs
        o = ARE_HDR
        actor_off = o; o += len(act)
        info_off = o; o += len(info)
        ent_off = o; o += len(ent)
        door_off = o; o += len(drs)
        cont_off = o; o += len(cnt)
        item_off = o; o += len(itm)
        vert_off = o; o += len(vb)
        song_off = o; o += len(song)
        rest_off = o; o += len(rest)
        anim_off = o; o += len(anims)
        spawn_off = o
        spawns = bytearray()
        for sp in self.spawns:
            group = sp['creatures']
            if not 1 <= len(group) <= 10:
                raise ValueError(group)
            # AREImporter::GetSpawnPoint. High difficulty lets even a lone PC
            # meet the whole list once, regardless of the random starting index.
            rec = bytearray(0xC8)
            struct.pack_into('<32sHH', rec, 0, sp['name'].encode('ascii'), sp['x'], sp['y'])
            rec[36:36 + 8 * len(group)] = b''.join(map(resref, group))
            # count, difficulty, frequency, SPF_NOSPAWN, duration, wander,
            # follow, maximum, enabled, schedule, day/night chances
            struct.pack_into('<4HI4HIHH', rec, 116, len(group), 65535, 24, 1, 0,
                             12, 0, len(group), 1, sp['schedule'], 100, 100)
            spawns.extend(rec)
        o += len(spawns)
        end = o
        h = bytearray(ARE_HDR)
        h[0:8] = b'AREAV1.0'
        h[8:16] = resref(self.name)
        struct.pack_into('<II', h, 0x10, 0, self.flags)
        struct.pack_into('<H', h, 0x48, self.area_type)
        struct.pack_into('<IHHIII', h, 0x54, actor_off, len(self.actors), len(self.regions), info_off,
                         spawn_off, len(self.spawns))
        struct.pack_into('<II', h, 0x68, ent_off, len(self.entrances))
        struct.pack_into('<IHH', h, 0x70, cont_off, len(self.containers), n_items)
        struct.pack_into('<I', h, 0x78, item_off)
        struct.pack_into('<IHH', h, 0x7C, vert_off, len(verts), 0)
        struct.pack_into('<III', h, 0x84, end, end, 0)           # ambients off, variables off, var count
        struct.pack_into('<I', h, 0x90, 0)                       # tiled object flags
        h[0x94:0x9C] = resref(self.script)
        struct.pack_into('<II', h, 0x9C, 0, end)                 # explored bitmap size/offset
        struct.pack_into('<II', h, 0xA4, len(self.doors), door_off)  # doors
        struct.pack_into('<II', h, 0xAC, len(self.animations), anim_off)   # animations
        struct.pack_into('<II', h, 0xB4, 0, end)                 # tiled objects
        struct.pack_into('<II', h, 0xBC, song_off, rest_off)
        struct.pack_into('<II', h, 0xC4, end, 0)                 # automap notes
        struct.pack_into('<II', h, 0xCC, end, 0)                 # projectile traps
        return bytes(h) + act + info + ent + drs + cnt + itm + vb + bytes(song) + bytes(rest) + anims + spawns


# ---------------------------------------------------------------- BAM V1 (uncompressed frames)
def write_bam(frames, cycles, pal, transparent=0) -> bytes:
    """frames: list of (img HxW uint8, cx, cy) with (cx,cy) = anchor (feet) inside the frame.
    cycles: list of lists of frame indices. pal: 256 rgb; index `transparent` is drawn clear."""
    pal = list(pal)
    pal[transparent] = (0, 255, 0)                     # IE convention: green = transparent
    nf, nc = len(frames), len(cycles)
    hdr_len = 0x18
    fe_off = hdr_len
    cy_off = fe_off + 12 * nf
    pal_off = cy_off + 4 * nc
    lut = [i for c in cycles for i in c]
    lut_off = pal_off + 1024
    data_off = lut_off + 2 * len(lut)
    fe, data = b'', b''
    for img, cx, cyy in frames:
        h, w = img.shape
        fe += struct.pack('<HHhhI', w, h, cx, cyy, (data_off + len(data)) | 0x80000000)   # bit31: not RLE
        data += img.tobytes()
    ce, k = b'', 0
    for c in cycles:
        ce += struct.pack('<HH', len(c), k); k += len(c)
    hdr = b'BAM V1  ' + struct.pack('<HBBIII', nf, nc, transparent, fe_off, pal_off, lut_off)
    return hdr + fe + ce + pal_bgra(pal) + struct.pack(f'<{len(lut)}H', *lut) + data


# ---------------------------------------------------------------- TLK V1
TLK_TOKEN = re.compile(rb'<[A-Z0-9_]+>')


def write_tlk(strings) -> bytes:
    """strings: list of str (index = strref). An entry holding a <TOKEN> gets flag 4, so GemRB resolves its
    tokens wherever it is shown (dialog replies are fetched without RESOLVE_TAGS)."""
    enc = [s.encode('cp1252', 'replace') for s in strings]
    n = len(enc)
    off0 = 18 + 26 * n
    # DS2's runtime expressions add megabytes before the last dialog strings.
    # Grow in place instead of copying the whole prefix for each new entry.
    entries, blob = bytearray(), bytearray()
    for e in enc:
        fl = (1 | (4 if TLK_TOKEN.search(e) else 0)) if e else 0
        entries += struct.pack('<H8sIIII', fl, b'\0' * 8, 0, 0, len(blob), len(e))
        blob += e
    return b'TLK V1  ' + struct.pack('<HII', 0, n, off0) + entries + blob


def read_tlk(b: bytes):
    n, off0 = struct.unpack_from('<II', b, 10)
    out = []
    for i in range(n):
        fl, snd, vol, pitch, o, ln = struct.unpack_from('<H8sIIII', b, 18 + 26 * i)
        out.append(b[off0 + o:off0 + o + ln].decode('cp1252', 'replace'))
    return out


# ---------------------------------------------------------------- CRE V1.0 (patched from a template)
def make_cre(template: bytes, name_strref: int, anim_id: int, hp=10, xp=0, ea=0x80,
             dialog='', script_override='', level=1, ac=10, thac0=20, stats=None, script_name='',
             effects=(), items=(), slot_words=(), default_script='', attacks=1, saves=(), levels=(),
             alignment=0, weapon=None, worn=(), spells=(), race_script=None, specific=None, general_script='',
             resists=None, general=None) -> bytes:
    """effects: EFF v1 blocks (eff_v1) applied when the creature loads; the template must have none.
    items: [(ITM resref, charges)] put into the slot-table words `slot_words` (backpack, unequipped); the template
    must have no items and its slot table must be at its end-of-header offset (CREImporter::ReadInventory).
    attacks: the CRE 0x53 code (apr_code); saves: death, wand, polymorph, breath, spell; levels: up to 3;
    weapon: (ITM resref, slot word) put first and equipped (selected-weapon word 38 = weapon slot 0);
    worn: [(ITM resref, charges, slot word)] equipped in those words (word 9 is weapon slot 0, selected);
    spells: [(SPL resref, type 0 priest / 1 wizard, level 0-based, casts)] known, each memorised `casts` times
    (one memorisation entry per type and level, slots = its casts; CREImporter asserts no repeats)."""
    b = bytearray(template)
    struct.pack_into('<ii', b, 0x08, name_strref, name_strref)
    struct.pack_into('<I', b, 0x14, xp)
    struct.pack_into('<HH', b, 0x24, hp, hp)
    struct.pack_into('<I', b, 0x28, anim_id)
    struct.pack_into('<hh', b, 0x46, ac, ac)                 # natural / effective AC
    b[0x52] = max(1, min(25, thac0))
    b[0x53] = max(1, min(10, attacks))                      # attacks per round (0: never swings; 6-10 = n+1/2)
    for k, v in enumerate(saves[:5]):
        b[0x54 + k] = max(0, min(20, v))
    for off, v in (resists or {}).items():                 # {RES_* offset: 0-100 %}
        b[off] = max(0, min(100, v))
    b[0x6D] = 0     # luck: the demo's rabbit.cre has 3 = +3 on every attack roll and damage die (combat-pacing)
    for k, v in enumerate(levels[:3] or [level]):
        b[0x234 + k] = max(1, min(255, v))
    if alignment:
        b[0x27B] = alignment
    if stats:                                               # STR, INT, WIS, DEX, CON, CHA (STR% at 0x239 untouched)
        for off, v in zip((0x238, 0x23A, 0x23B, 0x23C, 0x23D, 0x23E), stats):
            b[off] = v
    b[0x248:0x250] = resref(script_override)
    b[0x268:0x270] = resref(default_script)                 # DEFAULT script slot (generic AI)
    if race_script is not None:
        b[0x258:0x260] = resref(race_script)                # RACE slot: runs before DEFAULT (difficulty.py)
    if general_script:
        b[0x260:0x268] = resref(general_script)             # GENERAL slot: DS1 psionic pool init (actors.psi_script)
    b[0x270] = ea
    if specific is not None:
        b[0x274] = specific                                 # SPECIFIC (object field 5; DS2 faction, dscombat.py)
    if general is not None:
        b[0x271] = general                                  # GENERAL (IDS 3): 4 UNDEAD for Hold Undead's match
    b[0x2CC:0x2D4] = resref(dialog)
    b[0x280:0x2A0] = script_name.encode('ascii')[:31].ljust(32, b'\x00')   # death variable = script name
    worn = ([(weapon[0], 1, weapon[1])] if weapon else []) + list(worn)
    items = [(r, n) for r, n, _w in worn] + list(items)[:len(slot_words)]
    slot_words = [w for _r, _n, w in worn] + list(slot_words)
    armed = any(w == 9 for _r, _n, w in worn)               # weapon slot 0 (slottype.2da row 10)
    if items:
        assert struct.unpack_from('<I', b, 0x2C0)[0] == 0, 'template already has items'
        slots_off, = struct.unpack_from('<I', b, 0x2B8)
        items = list(items)[:len(slot_words)]
        struct.pack_into('<II', b, 0x2BC, len(b), len(items))
        for k, (res, charges) in enumerate(items):
            struct.pack_into('<H', b, slots_off + 2 * slot_words[k], k)
            # flags 0: GemRB identifies items with LoreToID 0 on load (SanitizeItem); a magic item a creature carries
            # drops unidentified (task item-identification)
            b += resref(res) + struct.pack('<HHHHI', 0, max(0, min(charges, 0xFFFF)), 0, 0, 0)
        if armed:
            struct.pack_into('<hh', b, slots_off + 2 * 38, 0, 0)   # selected weapon: first weapon slot, header 0
    if effects:
        assert struct.unpack_from('<I', b, 0x2C8)[0] == 0, 'template already has effects'
        b[0x33] = 0                                          # EFF v1 (0x30-byte) effect blocks
        struct.pack_into('<II', b, 0x2C4, len(b), len(effects))
        b += b''.join(effects)
    if spells:
        # Ship's interrupted cast requests Verbal::SpellDisrupted even without a
        # soundset. A missing line (-1) seeks before dialog.tlk. Zero stays silent.
        disrupted = 0xA4 + 71 * 4
        if struct.unpack_from('<i', b, disrupted)[0] == -1:
            struct.pack_into('<i', b, disrupted, 0)
        assert not any(struct.unpack_from('<I', b, off)[0] for off in (0x2A4, 0x2AC, 0x2B4)), 'template has spells'
        known, info, mem = b'', b'', b''
        books = sorted({(kind, level) for _r, kind, level, _n in spells})
        for kind, level in books:
            first = len(mem) // 12
            for res, k, lv, n in spells:
                if (k, lv) == (kind, level):
                    known += resref(res) + struct.pack('<HH', lv, k)
                    mem += (resref(res) + struct.pack('<I', 1)) * n            # flags 1: memorised (castable)
            count = len(mem) // 12 - first
            info += struct.pack('<HHHHII', level, count, count, kind, first, count)
        struct.pack_into('<II', b, 0x2A0, len(b), len(known) // 12)
        b += known
        struct.pack_into('<II', b, 0x2A8, len(b), len(books))
        b += info
        struct.pack_into('<II', b, 0x2B0, len(b), len(mem) // 12)
        b += mem
    return bytes(b)


def eff_v1(opcode, p1=0, p2=0, timing=1, target=1, duration=0) -> bytes:
    """EFF v1 block (0x30 bytes); timing 1 = permanent."""
    return struct.pack('<HBBIIBBIBB8sIIII', opcode, target, 0, p1 & 0xFFFFFFFF, p2, timing, 0, duration,
                       100, 0, b'', 0, 0, 0, 0) + bytes(4)


def add_effect(cre, effect) -> bytes:
    """CRE bytes with one more EFF v1 block (eff_v1). The effect list moves to the end of the file, so no other
    offset changes."""
    b = bytearray(cre)
    off, n = struct.unpack_from('<II', b, 0x2C4)
    assert not n or b[0x33] == 0, 'EFF v1 effect blocks expected'
    old = bytes(b[off:off + 0x30 * n])
    b[0x33] = 0
    struct.pack_into('<II', b, 0x2C4, len(b), n + 1)
    return bytes(b + old + effect)


def apr_code(halves):
    """CRE 0x53 attacks-per-round code for DS attack halves: 2n -> n, 2n+1 -> 6+n (n+1/2); at most 5."""
    h = max(1, min(10, halves))
    return h // 2 if h % 2 == 0 else 6 + h // 2


FX_SET_STAT, IE_DONOTJUMP, DNJ_UNHINDERED = 0x13E, 75, 2         # GemRB Stat:SetStat; Actor.h DNJ_*
IE_NOCIRCLE = 169             # no feet circle, and clicks pass through (GameControl::PerformSelectedAction)
FX_PROFICIENCY = 0xE9                                             # param1 stars, param2 proficiency stat
FX_NO_BACKSTAB = 0x124        # Protection:Backstab; param2 1 sets IE_DISABLEBACKSTAB 175 (fx_no_backstab_modifier)
FX_REGENERATE = 0x62          # State:Regenerating; param2 3 (RPD_SECONDS): 1 hp every param1 seconds
FX_PROT_OPCODE = 0x65         # Protection:Opcode; param2 = the opcode it blocks
FX_PROT_WEAPONS = 0x78        # Protection:Weapons; param2 0: blocks weapons of enchantment <= param1
FX_PROT_SECTYPE = 0xCD        # Protection:SecondaryType; param2 = the SPL secondary type (header 0x27) it blocks
# CRE resist bytes (v1.0 header)
RES_FIRE, RES_COLD, RES_ELEC, RES_ACID, RES_MAGIC = 0x59, 0x5A, 0x5B, 0x5C, 0x5D
RES_MFIRE, RES_MCOLD, RES_SLASH, RES_CRUSH, RES_PIERCE, RES_MISSILE = 0x5E, 0x5F, 0x60, 0x61, 0x62, 0x63


# ---------------------------------------------------------------- STO V1.0 (BG2 layout, 0x9C header)
STO_BUY, STO_SELL = 0x01, 0x02                     # store flags: party may buy / may sell (IESDP sto_v1)
# the other service flags (GemRB Store.h StoreActionFlags; DONATE and RENT are GemRB extensions)
STO_ID, STO_STEAL, STO_DONATE, STO_CURE, STO_DRINK, STO_RENT = 0x04, 0x08, 0x10, 0x20, 0x40, 0x80
STO_TYPES = {'store': 0, 'tavern': 1, 'inn': 2, 'temple': 3}   # header 0x08 (GemRB StoreType)
STO_ITEM_IDENTIFIED = 0x01


def write_sto(name_ref, items, sell_markup=100, buy_markup=50, flags=STO_BUY | STO_SELL, purchased=(),
              depreciation=0, capacity=0, store_type=0, id_price=0, rooms=0, room_prices=(0, 0, 0, 0),
              drinks=(), rumours='', cures=()) -> bytes:
    """A store. items: [(ITM resref, amount in stock)]; purchased: item type ids
    the store buys from the party; store_type: STO_TYPES; rooms: available-room bits (1 peasant ..
    8 deluxe) with their room_prices; drinks: [(name strref, price, strength)] (task tavern-drinks-rumors);
    rumours: the tavern rumour DLG (GemRB.GetRumour picks one of its true root states); cures: [(SPL resref,
    price)] (task temple-services; set STO_CURE in flags). Layout: STOImporter.cpp (GetStoreV10) / IESDP sto_v1."""
    hdr = bytearray(0x9C)
    off_buy = len(hdr)
    off_items = off_buy + 4 * len(purchased)
    struct.pack_into('<4s4sIIIIIIHH', hdr, 0, b'STOR', b'V1.0', store_type, name_ref & 0xFFFFFFFF, flags,
                     sell_markup, buy_markup, depreciation, 0, capacity)
    struct.pack_into('<IIII', hdr, 0x2C, off_buy, len(purchased), off_items, len(items))
    struct.pack_into('<I', hdr, 0x40, id_price)
    hdr[0x44:0x4C] = resref(rumours)
    off_drinks = off_items + 0x1C * len(items)
    off_cures = off_drinks + 0x14 * len(drinks)
    struct.pack_into('<II', hdr, 0x4C, off_drinks, len(drinks))
    struct.pack_into('<5I', hdr, 0x5C, rooms, *room_prices)
    struct.pack_into('<II', hdr, 0x70, off_cures, len(cures))
    out = hdr + b''.join(struct.pack('<I', t) for t in purchased)
    for res, amount in items:
        out += resref(res) + struct.pack('<HHHHIII', 0, 0, 0, 0, STO_ITEM_IDENTIFIED, amount, 0)
    for name, price, strength in drinks:       # 8 bytes unused rumour resref, name, price, strength
        out += b'\x00' * 8 + struct.pack('<III', name & 0xFFFFFFFF, price, strength)
    for res, price in cures:                   # 12 bytes: spell resref, price (STOImporter GetCure)
        out += resref(res) + struct.pack('<I', price)
    return bytes(out)


# ---------------------------------------------------------------- DLG V1.0 (BG2 layout, 0x34 header)
TR_TEXT, TR_TRIGGER, TR_ACTION, TR_FINAL = 0x01, 0x02, 0x04, 0x08
TR_IMMEDIATE = 0x200      # GemRB IE_DLG_IMMEDIATE: no BreakInstants() before the actions (plain/dsrc.immediate)


def write_dlg(states, flags=0) -> bytes:
    """states: list of dicts {text: strref, trigger: str|None (root condition, in root order),
    trans: [ {text: strref|None, trigger: str|None, actions: str|None, next: int|None (None=end),
              dlg: resref|None (external)} ]}.
    Root states are those with a trigger; their order = list order."""
    st_trig, tr_trig, acts = [], [], []
    # Large dialogs have over 76,000 transitions. Avoid copying the whole table per record.
    trans_b, states_b = bytearray(), bytearray()
    ntrans = 0
    for s in states:
        ti = 0xFFFFFFFF
        if s.get('trigger'):
            ti = len(st_trig); st_trig.append(s['trigger'])
        states_b += struct.pack('<iIII', s['text'], ntrans, len(s['trans']), ti)
        for t in s['trans']:
            fl, tti, ai = 0, 0, 0
            if t.get('text') is not None:
                fl |= TR_TEXT
            if t.get('trigger'):
                fl |= TR_TRIGGER; tti = len(tr_trig); tr_trig.append(t['trigger'])
            if t.get('actions'):
                fl |= TR_ACTION; ai = len(acts); acts.append(t['actions'])
                if t.get('immediate'):
                    fl |= TR_IMMEDIATE
            if t.get('next') is None:
                fl |= TR_FINAL
            nxt = t.get('next')
            trans_b += struct.pack('<IiiII8sI', fl, t['text'] if t.get('text') is not None else -1, -1, tti, ai,
                                   resref(t.get('dlg') or '') if nxt is not None else b'\x00' * 8,
                                   nxt if nxt is not None else 0)
            ntrans += 1
    hdr_len = 0x34
    st_off = hdr_len
    tr_off = st_off + len(states_b)
    stt_off = tr_off + len(trans_b)
    trt_off = stt_off + 8 * len(st_trig)
    ac_off = trt_off + 8 * len(tr_trig)
    blob_off = ac_off + 8 * len(acts)
    # identical strings are stored once and share an offset (GemRB reads each entry by offset and length)
    blob, tables, seen, size = [], [], {}, 0
    for group in (st_trig, tr_trig, acts):
        tab = []
        for s in group:
            e = s.encode('ascii') if s.isascii() else s.encode('cp1252', 'replace')
            if e not in seen:
                seen[e] = blob_off + size; blob.append(e); size += len(e)
            tab.append(struct.pack('<II', seen[e], len(e)))
        tables.append(b''.join(tab))
    blob = b''.join(blob)
    hdr = b'DLG V1.0' + struct.pack('<IIIIIIIIIII', len(states), st_off, ntrans, tr_off, stt_off, len(st_trig),
                                    trt_off, len(tr_trig), ac_off, len(acts), flags)
    assert len(hdr) == hdr_len
    return b''.join((hdr, states_b, trans_b, *tables, blob))


# ---------------------------------------------------------------- BIF V1 / BIFC V1.0 / KEY V1
TYPE_BMP, TYPE_WED, TYPE_TIS, TYPE_MOS = 0x001, 0x3e9, 0x3eb, 0x3ec


def write_bif(files, tilesets):
    """files: [(type, data)] -> file locators 0..n-1; tilesets: [TIS data with its 24-byte header]
    -> tileset locators (i+1) << 14. A BIF tileset is stored headerless (TISImporter reads TIS data
    without a header; BIFImporter slices tile count * tile size from the data offset).
    Returns (BIF bytes, file locators, tileset locators)."""
    off = 0x14 + 16 * len(files) + 20 * len(tilesets)
    fent, tent, body = b'', b'', []
    floc, tloc = [], []
    for i, (typ, data) in enumerate(files):
        fent += struct.pack('<IIIHH', i, off, len(data), typ, 0)
        floc.append(i); body.append(data); off += len(data)
    for i, tis in enumerate(tilesets):
        n, tlen, hdr = struct.unpack_from('<III', tis, 8)
        data = tis[hdr:]
        assert len(data) == n * tlen
        loc = (i + 1) << 14
        tent += struct.pack('<IIIIHH', loc, off, n, tlen, TYPE_TIS, 0)
        tloc.append(loc); body.append(data); off += len(data)
    hdr = b'BIFFV1  ' + struct.pack('<III', len(files), len(tilesets), 0x14)
    return hdr + fent + tent + b''.join(body), floc, tloc


def write_bifc(bif: bytes, block=1 << 20, level=6) -> bytes:
    """BIF -> BIFC V1.0: uncompressed size, then blocks of (decompressed size, compressed size,
    zlib stream). GemRB decompresses it once into its cache directory (BIFImporter::DecompressBIFC)."""
    import zlib
    out = [b'BIFCV1.0', struct.pack('<I', len(bif))]
    for i in range(0, len(bif), block):
        part = bif[i:i + block]
        z = zlib.compress(part, level)
        out += [struct.pack('<II', len(part), len(z)), z]
    return b''.join(out)


def write_key(bifs, resources) -> bytes:
    """bifs: [(name as in the game dir, e.g. 'data\\\\X.cbf', file length)];
    resources: [(resref, type, bif index, locator inside that BIF)]."""
    bif_off = 0x18
    names_off = bif_off + 12 * len(bifs)
    names = [n.encode('ascii') + b'\0' for n, _ in bifs]
    res_off = names_off + sum(len(n) for n in names)
    ent, pos = b'', names_off
    for (_, size), n in zip(bifs, names):
        ent += struct.pack('<IIHH', size, pos, len(n), 1); pos += len(n)
    res = b''.join(resref(r) + struct.pack('<HI', t, (b << 20) | loc) for r, t, b, loc in resources)
    return b'KEY V1  ' + struct.pack('<IIII', len(bifs), len(resources), bif_off, res_off) \
        + ent + b''.join(names) + res
