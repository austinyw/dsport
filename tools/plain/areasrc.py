"""Plaintext sources for areas: <src>/areas/<AREA>.yaml (+ png art) -> <AREA>.ARE (+ TIS/WED/MOS/SR/HT/LM).

Stage A (extract) writes one file per area with everything the ARE holds (entrances, actors, trigger and
travel regions, doors, containers, script, songs); Stage B (compile) reads it back and builds the ARE.

The files are a small YAML subset that the standard library can read (no PyYAML dependency), and every
file is still valid YAML for other tools:
    # comment                     (whole lines only)
    key: <JSON value>             scalars, strings and short lists
    key:                          a list, one JSON item per line
      - <JSON value>
JSON strings and flow collections are YAML 1.2 flow scalars/collections, so a YAML reader agrees.
Lists come back as lists where Stage A had tuples; ie.formats.Area.build accepts both.
Text fields (door locked_str, region strref) hold "@id" strings of text/strings.tra, never TLK strrefs;
compile_dir resolves them through a strref callable.

Art (8-bit palette pngs next to the yaml, all with the region palette except the search map):
    <AREA>.png         tilemap canvas (64 px tiles, row-major) -> TIS primary tiles
    <AREA>_doors.png   same size; closed look of each door tile at its place (the rest is ignored)
                       -> TIS secondary tiles, in order of first appearance in wed_doors
    <AREA>_mini.png    minimap (1x DS pixels) -> MOS, shrunk to fit the map window (MAP_CONTROL)
    <AREA>_sr.png      search map (16x12 area px per cell, index = terrain.2da value) -> SR.BMP;
                       HT.BMP (flat 128) and LM.BMP (neutral) are made at its size
cycles: [[first, count, delay], ...] (DS1 areas: the boot ranges 1-15 and 240-248 plus the region's RDAT
ranges, sprites.BOOT_CYCLES / region_cycles) makes Stage B add an ARE animation over every 64 px tile and
range whose colours the canvas uses, so the background turns like DS1's palette cycling (cycle_animations).
The yaml's wed_tiles ([w, h] in tiles), wed_doors (["name", [tilemap indexes]] per WED door) and
wed_walls ([baseline_y, [[x, y], ...]] per wall occlusion polygon) give the WED. Paint over the pngs
in any editor that keeps the image paletted.
"""
import hashlib
import json
import os

import numpy as np
from PIL import Image

from ie import formats as F
import sprites

ART = {'tiles': '.png', 'doors': '_doors.png', 'mini': '_mini.png', 'sr': '_sr.png'}
# search map palette for viewing only (SR.BMP itself is written with an all-black palette, as before)
SR_PAL = [(0, 0, 0), (255, 255, 255), (128, 128, 128), (96, 160, 255)] + [(0, 0, 0)] * 4 + [
    (176, 64, 64)] + [(0, 0, 0)] * 247
# GemRB's MapControl blits the minimap MOS unscaled, centred and clipped in the area map control
# (GUIMAP.chu window 0, control 4: 672x582) and places markers by the MOS/area size ratio.
MAP_CONTROL = (672, 582)


def fit_minimap(img, pal, box=MAP_CONTROL):
    """Shrink a paletted minimap to fit box (aspect kept, area-averaged, back to pal without dither)."""
    h, w = img.shape
    s = min(1.0, box[0] / w, box[1] / h)
    if s >= 1.0:
        return img
    flat = [c for rgb in pal for c in rgb]
    im = Image.fromarray(np.ascontiguousarray(img, np.uint8))
    im.putpalette(flat)
    small = im.convert('RGB').resize((max(1, round(w * s)), max(1, round(h * s))), Image.BOX)
    ref = Image.new('P', (1, 1))
    ref.putpalette(flat)
    return np.array(small.quantize(palette=ref, dither=Image.Dither.NONE), np.uint8)

# fields that hold a string: "@id" in the source, a strref in the ARE
TEXT_FIELDS = {'doors': 'locked_str', 'regions': 'strref'}

# ARE fields, in file order; the rest of an Area object (region, crop, door groups, ...) is build state
SCALARS = ('name', 'size', 'crop', 'flags', 'area_type', 'script', 'songs', 'cycles')
LISTS = ('entrances', 'actors', 'regions', 'doors', 'containers', 'animations', 'spawns')


def _json(v):
    def plain(o):                                       # numpy integers from the converters
        if hasattr(o, 'item'):
            return o.item()
        raise TypeError(f'not serialisable in an area source: {type(o).__name__}')
    return json.dumps(v, default=plain, separators=(', ', ': '))


def dump(area, path):
    """Write the ARE fields of an ie.formats.Area as an area source."""
    vals = {'name': area.name, 'size': [area.w, area.h], 'crop': list(getattr(area, 'crop', ()) or ()),
            'flags': area.flags, 'area_type': area.area_type, 'script': area.script, 'songs': area.songs,
            'cycles': [list(c) for c in getattr(area, 'cycles', None) or ()]}
    out = [f'# {area.name}: area source (tools/plain/areasrc.py). Coordinates are area pixels;',
           '# crop is the original region box (DS pixels) the area was cut from.']
    out += [f'{k}: {_json(vals[k])}' for k in SCALARS]
    for k in LISTS:
        items = getattr(area, k)
        if not items:
            out.append(f'{k}: []')
            continue
        out.append(f'{k}:')
        out += [f'  - {_json(it)}' for it in items]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if getattr(area, 'art', None):
        w_t, h_t, wed_doors = area.wed_spec
        out += ['# WED: tilemap size in 64 px tiles, then one door per line: name, tilemap indexes it covers',
                f'wed_tiles: {_json([w_t, h_t])}']
        out += ['wed_doors:'] + [f'  - {_json([n, list(c)])}' for n, c in wed_doors] if wed_doors else ['wed_doors: []']
        wed_walls = getattr(area, 'wed_walls', ()) or ()
        out += ['wed_walls:'] + [f'  - {_json([y, [list(p) for p in pts]])}' for y, pts in wed_walls] if wed_walls else ['wed_walls: []']
        base = os.path.splitext(path)[0]
        for k, suffix in ART.items():
            img = area.sr if k == 'sr' else area.art[k]
            _write_png(base + suffix, img, SR_PAL if k == 'sr' else area.art['pal'])
    for name, img in getattr(area, 'slab_art', {}).items():        # pictures of the animations (picture_animations)
        _write_png(os.path.join(os.path.dirname(path), area.name + name), img, area.art['pal'])
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')


def _write_png(path, img, pal):
    im = Image.fromarray(np.ascontiguousarray(img, np.uint8))
    im.putpalette([c for rgb in pal for c in rgb])
    im.save(path, optimize=False)


def _read_png(path):
    """8-bit palette png -> (HxW uint8 index array, 256 (r,g,b))."""
    im = Image.open(path)
    if im.mode != 'P':
        raise ValueError(f'{path}: must stay an 8-bit palette image (mode P), not {im.mode}')
    pal = im.getpalette() or []
    pal += [0] * (768 - len(pal))
    return np.array(im, np.uint8), [tuple(pal[i*3:i*3+3]) for i in range(256)]


def load_art(path, area, vals):
    """Read the pngs next to an area source into area.art / .sr / .wed_spec (False if it has none)."""
    base = os.path.splitext(path)[0]
    if 'wed_tiles' not in vals or not os.path.exists(base + ART['tiles']):
        return False
    imgs = {k: _read_png(base + s) for k, s in ART.items()}
    w_t, h_t = vals['wed_tiles']
    tiles, pal = imgs['tiles']
    if tiles.shape != (h_t * 64, w_t * 64) or imgs['doors'][0].shape != tiles.shape:
        raise ValueError(f'{path}: {base}.png and _doors.png must be {w_t * 64}x{h_t * 64} px (wed_tiles)')
    area.art = {'pal': pal, 'tiles': tiles, 'doors': imgs['doors'][0], 'mini': imgs['mini'][0]}
    area.sr = imgs['sr'][0]
    area.wed_spec = (w_t, h_t, [(n, list(c)) for n, c in vals.get('wed_doors', [])])
    area.wed_walls = [(int(y), [tuple(p) for p in pts]) for y, pts in vals.get('wed_walls', [])]
    return True


def write_art(area, out_dir):
    """area.art + .sr + .wed_spec + .wed_walls -> <NAME>.TIS/.WED/.MOS/SR.BMP/HT.BMP/LM.BMP in out_dir."""
    art, sr, name = area.art, area.sr, area.name
    w_t, h_t, wed_doors = area.wed_spec
    wed_walls = getattr(area, 'wed_walls', ()) or ()
    polys = []
    for base_y, pts in wed_walls:
        xs = [p[0] for p in pts]
        polys.append(([(min(xs), base_y), (max(xs), base_y)] + list(pts), F.WF_HOVER))
    cells, extra = [], []
    for _n, dcells in wed_doors:                       # a tile shared by two doors belongs to the first
        for c in dcells:
            if c not in cells:
                cells.append(c)
                ty, tx = divmod(c, w_t)
                extra.append(art['doors'][ty*64:ty*64+64, tx*64:tx*64+64])
    tiles, grid, extra_ids = F.tis_tiles(art['tiles'], extra)   # identical tiles stored once
    secondary = dict(zip(cells, extra_ids))
    grey = [(i, i, i) for i in range(256)]
    sh, sw = sr.shape
    files = {'.TIS': F.write_tis(tiles, art['pal']),
             '.WED': F.write_wed(name, w_t, h_t, polygons=polys, secondary=secondary, doors=wed_doors, tile_ids=grid),
             '.MOS': F.write_mos(fit_minimap(art['mini'], art['pal']), art['pal']),
             'SR.BMP': F.write_bmp8(sr, [(0, 0, 0)] * 256),
             'HT.BMP': F.write_bmp8(np.full((sh, sw), 128, np.uint8), grey),
             'LM.BMP': F.write_bmp8(np.zeros((sh, sw), np.uint8), [(255, 255, 255)] + grey[1:])}
    for ext, data in files.items():
        open(os.path.join(out_dir, name + ext), 'wb').write(data)


def _base36(n: int) -> str:
    s = ''
    while n:
        n, r = divmod(n, 36)
        s += '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[r]
    return s or '0'


def picture_animations(area, path, out_dir):
    """The animations listed in the area source, whose `art` is a picture beside it (rgn2area.add_slabs): a BAM of
    one frame or a list of frames in playback order, named by content as in cycle_animations."""
    out = []
    for an in area.animations:
        art = an['art']
        frames = [(_read_png(os.path.join(os.path.dirname(path), p))[0], 0, 0)
                  for p in (art if isinstance(art, list) else [art])]
        bam = F.write_bam(frames, [list(range(len(frames)))], area.art['pal'])
        ref = 'D' + _base36(int(hashlib.sha1(bam).hexdigest(), 16))[:7]
        open(os.path.join(out_dir, ref + '.BAM'), 'wb').write(bam)
        out.append({**{k: v for k, v in an.items() if k != 'art'}, 'bam': ref})
    return out


def cycle_animations(area, out_dir, cycles):
    """DS1 palette cycling for the background: one ARE animation per 64 px tile of the tilemap canvas and
    cycling range (first, count, delay) whose colours the tile uses (wherever they come from: baked scenery,
    walls or tiles). Its BAM holds only those pixels, cropped, once per ramp step over the area palette, and
    one cycle that plays the steps at the range's speed (sprites.cycle_steps). The BAMs are named by content
    (D + 7 base-36 digits of the SHA-1: tens of thousands of BAMs, so 6 hex digits would collide), so
    identical braziers share one file. Door tiles are left out (their closed look is
    another tile). Returns the animation dicts for area.animations."""
    tiles, pal = area.art['tiles'], area.art['pal']
    w_t, h_t, wed_doors = area.wed_spec
    door_cells = {c for _n, cells in wed_doors for c in cells}
    ranges = []
    for first, count, delay in cycles:
        steps = sprites.cycle_steps(count, delay)
        if steps:
            uniq = sorted(set(steps))
            ranges.append((first, count, uniq, [uniq.index(s) for s in steps]))
    anims, written = [], set()
    for ty in range(h_t):
        for tx in range(w_t):
            if ty * w_t + tx in door_cells:
                continue
            t = tiles[ty*64:ty*64+64, tx*64:tx*64+64]
            for first, count, uniq, seq in ranges:
                m = (t >= first) & (t < first + count)
                if not m.any():
                    continue
                ys, xs = np.nonzero(m)
                y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                img = np.where(m, t, 0)[y0:y1, x0:x1].astype(np.uint8)
                frames = [(sprites.cycle_image(img, first, count, s), 0, 0) for s in uniq]
                bam = F.write_bam(frames, [seq], pal)
                ref = 'D' + _base36(int(hashlib.sha1(bam).hexdigest(), 16))[:7]
                if ref not in written:
                    open(os.path.join(out_dir, ref + '.BAM'), 'wb').write(bam)
                    written.add(ref)
                anims.append({'name': f'cycle {first} {tx},{ty}', 'x': int(tx * 64 + x0),
                              'y': int(ty * 64 + y0), 'bam': ref})
    return anims


def parse(text, path='<area>'):
    vals, key = {}, None
    for n, line in enumerate(text.split('\n'), 1):
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        try:
            if line.startswith((' ', '\t')):
                if key is None or not s.startswith('- '):
                    raise ValueError('expected "  - <item>" under a list key')
                vals[key].append(json.loads(s[2:]))
            else:
                k, sep, v = line.partition(':')
                if not sep:
                    raise ValueError('expected "key: value"')
                k, v = k.strip(), v.strip()
                if v:
                    vals[k], key = json.loads(v), None
                else:
                    vals[k], key = [], k
        except ValueError as e:
            raise ValueError(f'{path}:{n}: {e}') from None
    return vals


def load(path, strref=None):
    """Area source -> ie.formats.Area (with .crop set); strref: @id (int) -> TLK strref."""
    v = parse(open(path, encoding='utf-8').read(), path)
    w, h = v['size']
    a = F.Area(v['name'], w, h)
    a.crop = tuple(v.get('crop', ()))
    for k in ('flags', 'area_type', 'script', 'songs'):
        if k in v:
            setattr(a, k, v[k])
    for k in LISTS:
        setattr(a, k, v.get(k, []))
    a.entrances = [tuple(e) for e in a.entrances]
    load_art(path, a, v)
    for k, f in TEXT_FIELDS.items():
        for it in getattr(a, k):
            v = it.get(f)
            if isinstance(v, str):
                if not (v.startswith('@') and v[1:].isdigit() and strref):
                    raise ValueError(f'{path}: {k} {it.get("name")}: {f} must be "@id" (and needs a strref), not {v!r}')
                it[f] = strref(int(v[1:]))
            elif v is not None and v != -1:
                raise ValueError(f'{path}: {k} {it.get("name")}: {f} is a TLK strref ({v}); write "@id"')
    return a


def _build_area_from_vals(path, v, out_dir):
    """Top-level worker for compile_dir: resolved yaml dict + PNGs -> ARE + TIS/WED/MOS/BMPs."""
    w, h = v['size']
    a = F.Area(v['name'], w, h)
    a.crop = tuple(v.get('crop', ()))
    for k in ('flags', 'area_type', 'script', 'songs'):
        if k in v:
            setattr(a, k, v[k])
    import daynight
    a.area_type = daynight.area_type(a.name, a.area_type)   # outdoor DS1/DS2 areas darken at night (day-night-cycle)
    for k in LISTS:
        setattr(a, k, v.get(k, []))
    a.entrances = [tuple(e) for e in a.entrances]
    load_art(path, a, v)
    if v.get('cycles') and getattr(a, 'art', None):
        a.animations = picture_animations(a, path, out_dir) + cycle_animations(a, out_dir, v['cycles'])
    open(os.path.join(out_dir, a.name + '.ARE'), 'wb').write(a.build())
    if getattr(a, 'art', None):
        write_art(a, out_dir)
    return a.name


def _compile_area_job(args):
    return _build_area_from_vals(*args)


def _pack_area_bifc(args):
    """Top-level worker for build_game.pack_area_art: pack one area's loose art into data/<AREA>.cbf."""
    name, ovr_dir, data_dir, area_art = args
    files, tis, frefs, trefs = [], [], [], []
    for suf, typ in area_art:
        p = os.path.join(ovr_dir, name + suf)
        if not os.path.isfile(p):
            continue
        blob = open(p, 'rb').read()
        ref = (name + suf.split('.')[0], typ)
        if typ == F.TYPE_TIS:
            tis.append(blob); trefs.append(ref)
        else:
            files.append((typ, blob)); frefs.append(ref)
        os.remove(p)
    bif, floc, tloc = F.write_bif(files, tis)
    cbf = F.write_bifc(bif)
    fname = name + '.cbf'
    open(os.path.join(data_dir, fname), 'wb').write(cbf)
    return fname, len(cbf), frefs + trefs, floc + tloc


def compile_dir(src_dir, out_dir, strref=None, pool=None):
    """Stage B: <src_dir>/*.yaml -> <out_dir>/<NAME>.ARE (strref: @id -> TLK strref). Returns the area names."""
    files = [os.path.join(src_dir, fn) for fn in sorted(os.listdir(src_dir)) if fn.lower().endswith('.yaml')]
    jobs = []
    for path in files:
        v = parse(open(path, encoding='utf-8').read(), path)
        for k, f in TEXT_FIELDS.items():
            for it in v.get(k, []):
                val = it.get(f)
                if isinstance(val, str):
                    if not (val.startswith('@') and val[1:].isdigit() and strref):
                        raise ValueError(f'{path}: {k} {it.get("name")}: {f} must be "@id" (and needs a strref), not {val!r}')
                    it[f] = strref(int(val[1:]))
                elif val is not None and val != -1:
                    raise ValueError(f'{path}: {k} {it.get("name")}: {f} is a TLK strref ({val}); write "@id"')
        jobs.append((path, v, out_dir))
    # serial (one worker under the commit cap) runs the same job: the old load() path skipped the cycle
    # animations, so a low-memory build lost ~9k palette-cycle BAMs (task ds2-talk-locals-persist)
    if pool is None or len(jobs) < 2:
        return [_compile_area_job(j) for j in jobs]
    return list(pool.map(_compile_area_job, jobs))
