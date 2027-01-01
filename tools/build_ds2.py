"""DS2 Stage A: the user's Dark Sun 2 install -> WORK/ds2/src (paths.DS2_SRCDIR), beside the DS1 build.

First piece of the DS2 build (.okf/tasks/ds2-build-stage-a.md): every DS2 region becomes an area source
(<src>/areas/D2RG<id>.yaml + .png, _mini/_sr/_doors.png, the same layout as DS1's, which Stage B turns into
TIS, MOS and SR/HT/LM.BMP), and game.yaml names the start area. 19 areas on a GOG install (2026-12-03).
Items: the DS2 item records (DS2_RECORDS/item_records.json, dump_records.py) over the base types of OBJEX.GFF
'ALL ' 4 (items.base_types) -> bin/override/DI<rdff>.ITM + DIB<bmp>.BAM, the items with MAS PICKUP handlers as
ground piles, their strings in bin/dialog.tlk. Actors: the DS2 creature records (DS2_RECORDS/monsters.json,
ds1_parsers.parse_ds2_monsters) through actors.ActorBuilder -> bin/override CREs + BAMs, the areas' actor lists,
bin/avatars-ds.rows, creatures/names.yaml with text/strings.tra (no spells yet: ds2-creature-spells). Not yet: the
translator's dialogs and scripts (ds2-build-translator). The start (START_REGION/START_PX) is DS2 DSUN.EXE's. The DS1 build
(build_game.py) reads nothing written here.
Stage B is build_game.compile_game(paths.DS2): WORK/ds2/src + patches/ds2 -> OUT/ds2, with OUT/darksun-ds2.cfg and
-test.cfg (their own cache-ds2, saves-ds2 and gui-ds2, so nothing mixes with the DS1 game). Stamps:
WORK/ds2/buildstamp-a.json and OUT/BUILD_STAMP-ds2.json (`buildstamp.py --ds2`); `harness.py --ds2` runs a scenario
on this game.

Usage: build_ds2.py [a|b|ab]   (default: ab)
  a, ab: then region ids (hex), or --full for every region. With neither, a worktree builds its task's regions
  (partialstage.py) and the main checkout every region.
"""
import json, os, shutil, sys
if __name__ == '__main__':                    # before the slow imports: --help or a wrong argument ends here, nothing written
    import partialstage
    stage, args = partialstage.arguments(sys.argv[1:], __doc__, ('a', 'b', 'ab'))
import paths                                  # first: sets OPENBLAS_NUM_THREADS before numpy loads
from gff import GFF, game_file

from region import Game, Region
import rgn2area, submap_rooms, cellmap
from plain import areasrc
import paths
from paths import DEMO, DS1_DATA, DS2_DATA, DS2_RECORDS, DS2_SRCDIR, WORK
import actors, buildlock, buildslots, cdimage_intr, cinematics, diskspace, ds1import, items, notes, sprites
import daynight, dialogui, ds2music, fli2mve, fonts, loadui, mapflags, music, phasecache, portraits, rules, spawnpal, sidejob, startui, ui_kit, uimixui
import buildstamp
from translate import bafbuild, dialogcache, ds2req, hunters, journal, lostpass
from build_game import AVATAR_ROWS, BUILD_WORKERS, SERIAL_REGIONS, SOURCES, Tlk, compile_game, start_slots, swap_dir, translate_game

START_REGION = 0x32      # DS2 opens in region 50 (RGN032.GFF) ...
START_PX = (1192, 1496)  # ... at these original pixels: DS2 DSUN.EXE file offset 0x1CD71 sets DS:140C/140E/1410
                         # to 50/1192/1496 on a new game, the same code as DS1's DS:117C/117E/1180 (0x2A/488/152)
SKIP = (0xFF,)           # the scratch region, as in DS1
# DS2's automap (ds2-submap-minimaps): REQUEST 34 shows BMP region*25 + n + 20100 (PAL 1000 + the region's colours, index 0 clear) on
# the stone of BMP 20120 (a 265x178 frame; STONE is a box inside its border)
MAP_BMP, MAP_FRAME, STONE = 20100, 20120, (44, 24, 220, 146)
# the automap pictures 21625/21626 (region 61) and 21650/21651 (region 62) use slots 48..55, which both regions'
# PALs (and PAL 1000) leave magenta, so DS2 draws magenta blotches there (ds2-automap-magenta-slots). The port
# repaints them with region 63's red-brown ramp, the nearer of 58's and 63's to the pictures' surrounding colours
# (user decision, ds2-automap-magenta-repaint, 2026-12-12: mean RGB distance per picture 63 vs 58: 31.8/17.9,
# 25.2/37.0, 20.4/29.4, 29.6/41.5; pixel-weighted sum 43029 vs 55573)
RAMP_FROM, RAMP = {0x3D: 0x3F, 0x3E: 0x3F}, range(48, 56)


def submap_picture(sub, rid, pics, resource, ramp=None):
    """Give sub-area sub (rgn2area.split_submaps) DS2's automap pictures pics ([(rect, bmps)], submaps.pictures) as its minimap.

    The canvas is the sub-area's minimap scaled to fit the map window (areasrc.MAP_CONTROL; GemRB places the
    markers by the MOS/area ratio per axis, so any size lines up), filled with DS2's stone; each picture
    is stretched (nearest) onto its rect per axis, so the markers sit as in DS2. Quantized to the region palette.
    DS2 itself draws the picture unscaled, centred in a 186x139 box at (40, 20) of its 265x178 frame, and
    stretches the camera border rect onto the picture per axis to place the party markers (file 0x89939..0x89a9b).
    ramp (a palette) fills the region's magenta RAMP slots for the picture (RAMP_FROM); quantizing then maps them
    to the nearest region colour, so the area's own palette (its TIS) stays as stored.
    Returns the first BMP id, or None (no picture: the sub-area keeps the map drawn from its tiles)."""
    import numpy as np
    from PIL import Image
    import dsimg
    from region import T
    have = resource.types.get('BMP ', {})               # the first picture the scripts show (D2RG3C's 21603 is missing)
    shown = [(rect, next((MAP_BMP + rid * 25 + b for b in bmps if b != 255 and MAP_BMP + rid * 25 + b in have), None))
             for rect, bmps in pics]
    shown = [(rect, bmp) for rect, bmp in shown if bmp is not None]
    if not shown:
        return None
    pal1000 = dsimg.palette(resource.get('PAL ', 1000))
    # DS2's automap (DSUN.EXE file 0x89835) loads no palette: the picture draws with the live one, which is the
    # region's PAL in slots 32..254 (the DOSBox captures' palettes); the pictures use 32..95 and 96..255. The
    # region's magenta (unfilled) slots fall back to PAL 1000 (D2RG3D's 48..55 stay magenta in both)
    pal = [c if r == (252, 0, 252) else r for c, r in zip(pal1000, sub.art['pal'])]
    if ramp is not None:
        pal = [ramp[i] if i in RAMP and c == (252, 0, 252) else c for i, c in enumerate(pal)]
    stone = dsimg.decode_upright(resource.get('BMP ', MAP_FRAME)).to_image(pal1000, transparent=None) \
        .convert('RGB').crop(STONE)
    h, w = sub.art['mini'].shape
    k = min(areasrc.MAP_CONTROL[0] / w, areasrc.MAP_CONTROL[1] / h)
    cw, ch = int(w * k), int(h * k)
    boxes = []
    for (rx, ry, rw, rh), bmp in shown:                       # the picture's rect in this canvas's pixels
        pic = dsimg.decode_upright(resource.get('BMP ', bmp))
        boxes.append((pic, (rx * T - sub.crop[0]) * k, (ry * T - sub.crop[1]) * k, rw * T * k, rh * T * k))
    f = max(1, int(min(min(bw / pic.w, bh / pic.h) for pic, _, _, bw, bh in boxes)))   # the stone's whole-pixel scale
    canvas = Image.new('RGB', (cw, ch))
    tile = stone.resize((stone.width * f, stone.height * f), Image.NEAREST)
    for ty in range(0, ch, tile.height):
        for tx in range(0, cw, tile.width):
            canvas.paste(tile, (tx, ty))
    # stretched onto the rect per axis, as DS2 maps the rect onto the picture: the party markers land where DS2
    # puts them (the art distorts, up to ~1.8x on one axis: D2RG42's 70x181 picture on a 25x36-cell room)
    for pic, bx0, by0, bw, bh in boxes:
        big = pic.to_image(pal, transparent=0).convert('RGBA').resize((max(1, round(bw)), max(1, round(bh))), Image.NEAREST)
        canvas.paste(big, (round(bx0), round(by0)), big)
    ref = Image.new('P', (1, 1))
    ref.putpalette([c for rgb in sub.art['pal'] for c in rgb])
    sub.art['mini'] = np.array(canvas.quantize(palette=ref, dither=Image.Dither.NONE), np.uint8)
    return shown[0][1]


def region_picture(area, rid, bmps, resource, ramp=None, rect=None):
    """Give region area `area` the DS2 automap picture bmps (sub-map bmp indexes) on the canvas of submap_picture,
    on `rect` (its main room's) or the whole region. Prints and returns the BMP id, or None (the map drawn from the tiles stays)."""
    if not bmps or resource is None:
        return None
    from region import T
    x0, y0, x1, y1 = area.crop
    bmp = submap_picture(area, rid, [(rect or (x0 // T, y0 // T, (x1 - x0) // T, (y1 - y0) // T), bmps)], resource, ramp)
    if bmp is not None:
        print(f'  {area.name}: region map picture BMP {bmp}')
    return bmp


def split_submaps(areas, game=None):
    """A sub-area for each DS2 sub-map the party travels to as its own area (submaps.OPEN_ROOMS; the table is
    submaps.table, .okf/reference/ds2-sub-maps.md).

    room_scripts then takes its objects, picture and ground out of the region area (ds2-main-rooms-own-crop). Every
    other room, and what stands in no sub-map, stays in the region area, where the party walks it: no area is built
    for a room no script leads to (ds2-submap-region-remainder). With game supplied a sub-map's automap picture becomes its
    minimap (submap_picture), and the region area shows its main room's on that room. Returns the sub-areas."""
    from translate import submaps
    table = submaps.table('ds2')
    resource = game.resource if game is not None else None
    ramps = {}
    out = []
    for r, area in areas.items():
        x0, y0, x1, y1 = area.crop
        whole = (x0 // 16, y0 // 16, x1 // 16, y1 // 16)
        idx = submaps.rooms(r)
        rects = [submaps.own(table[r][i]) for i in idx]
        covers = lambda x, y, w, h: x <= whole[0] and y <= whole[1] and x + w >= whole[2] and y + h >= whole[3]
        # the region area's own picture: submaps.REGION_BMPS, else a border that is the whole region (D2RG32)
        donor = RAMP_FROM.get(r)
        if donor is not None and donor not in ramps and game is not None:
            # Partial builds can omit the donor area. Read its PAL without converting it.
            ramps[donor] = areas[donor].art['pal'] if donor in areas else game.inline_palette(donor)
        ramp = ramps.get(donor)
        bmps = submaps.REGION_BMPS.get(r) or next((table[r][i].bmps for i in idx if covers(*table[r][i].rect)), None)
        if all(covers(*table[r][i].rect) for i in idx):
            region_picture(area, r, bmps, resource, ramp)
            continue                                       # no rect, or one that is the whole region (D2RG32)
        subs = rgn2area.split_submaps(area, rects, [rgn2area.submap_name('D2', r, i) for i in idx],
                                      {rgn2area.submap_name('D2', *room) for room in submaps.OPEN_ROOMS},
                                      claims=[(rect, idx.index(i)) for rect, i in submaps.CLAIMS.get(r, ())])
        out += subs
        pics = []
        if resource is not None:
            by_name = {rgn2area.submap_name('D2', r, i): submaps.pictures(r, i) for i in idx}
            pics = [s.name for s in subs if submap_picture(s, r, by_name[s.name], resource, ramp)]
        rect = None if bmps else table[r][submaps.main_room(r)].rect
        bmps = bmps or submaps.pictures(r, submaps.main_room(r))[0][1]
        region_picture(area, r, bmps, resource, ramp, rect)    # after the split: the sub-areas cut the tile map
        if subs:
            print(f'  {area.name}: {len(subs)} of {len(idx)} rooms are sub-areas ({len(pics)} with a DS2 map picture)')
    return out


def room_scripts(subs, areas, src, partial=False):
    """The rooms of submaps.OPEN_ROOMS as areas of their own (submap_rooms.write_rooms). Returns the count of scripts."""
    return submap_rooms.write_rooms(subs, areas, src, by='build_ds2.room_scripts', partial=partial)


NEW_GAME_LINE = 'DS2INTR49'                                # the global that plays INTR49 once per new game


def intr_lines(bino):
    """Dregoth's transition lines (INTR<n>.VOC, only on the CD image) -> bino/intr<n>.wav; none without the image."""
    try:
        ids = cdimage_intr.extract_intr(DS2_DATA, bino)
    except FileNotFoundError as e:
        print(f'  transition lines: none ({e})')
        return []
    print(f'  transition lines: {len(ids)} (intr<n>.wav from the CD image)')
    return ids


def speech_lines(bino):
    """The voiced dialog lines (loose SPCH<n>.VOC in the game folder) -> bino/spch<n>.wav, which DS2 REQUEST 44
    plays (translate/actions.py); returns the ids written."""
    ids = []
    for f in sorted(os.listdir(DS2_DATA)):
        base = f.upper()
        if base.startswith('SPCH') and base.endswith('.VOC') and base[4:-4].isdigit():
            data = open(os.path.join(DS2_DATA, f), 'rb').read()
            open(os.path.join(bino, base[:-4].lower() + '.wav'), 'wb').write(cdimage_intr.voc_to_wav(data))
            ids.append(int(base[4:-4]))
    print(f'  speech lines: {len(ids)} (spch<n>.wav)')
    return ids


def new_game_line(src, area, line=True):
    """Prepend to the start area's script INTR49, DS2's new-game line (area-transition-screens; only with the CD
    image), once. No intro here: DSUN.EXE plays its voiced opening cinematic (1.FLI, CD track 37) at startup, which
    Start.PlayIntro does (D2FLI1), and a new game shows no cinematic. The captioned story stills
    (cinematics.ds2, D2STL<n>) only stand in for a cinematic whose FLI is missing (ds2-intro-stills-use)."""
    path = os.path.join(src, 'baf', area.name + '.baf')
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    block = ''
    if line:
        block += (f'// DS2 new game: Dregoth\'s line INTR49 once (ds2-build-intr-speech)\nIF\n'
                  f'  Global("{NEW_GAME_LINE}","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
                  f'    SetGlobal("{NEW_GAME_LINE}","GLOBAL",1)\n    PlaySoundNotRanged("INTR49")\n    Continue()\nEND\n\n')
    open(path, 'w', encoding='utf-8', newline='\n').write(block + old)
    area.script = area.name


def art_files(src):
    """Phase ui-art: UI art (as build_game.art_files), all from DS2's own RESOURCE.GFF but the portraits (both sets,
    as DS1): DS2 has no BMP 3007 or CINE.GFF, so the panel, button and title card are other ids (dialogui.PANELS/
    BUTTONS, startui.DS2_TITLE; ds2-ui-art-rules); the story stills, credits and text pages are BMPs too
    (cinematics.ds2)."""
    bino = os.path.join(src, 'bin', 'override')
    portraits.main(bino, DS1_DATA, DS2_DATA)
    fonts.main(DS2_DATA, bino)
    for write in (dialogui.main, startui.art, uimixui.art, cinematics.ds2):
        write(DS2_DATA, bino)
    ui_kit.write(bino)                                     # after dialogui: it recolours DSLOOT
    mapflags.main(bino)
    loadui.main(DS2_DATA, bino)


@diskspace.stage_a(paths.DS2)
def extract(regions=None, reason=None):
    """Write DS2_SRCDIR.next, then swap it in (as build_game.extract does for DS1)."""
    buildslots.stage_start('ds2', 'A' if regions is None else 'A-partial', 'ui-art',   # reason: partialstage.reason
                           reason=reason or ('direct' if regions is None else 'partial'),
                           regions=None if regions is None else [f'{r:02X}' for r in regions])
    src = DS2_SRCDIR + '.next'                             # diskspace.stage_a cleared a dead build's
    bino = os.path.join(src, 'bin', 'override')
    os.makedirs(bino)
    # no region changes it, so a partial Stage A replays an earlier run's files (phasecache)
    # (a full one makes them while it goes on: sidejob)
    if regions is None:
        art = sidejob.start('build_ds2', 'art_files', src)
    else:
        art = phasecache.run('ds2', 'ui-art', art_files, src, partial=True, folders=(DS1_DATA, DS2_DATA))
    buildslots.phase('audio')
    sounds = music.sound_effects(DS2_DATA, bino, 'D2S')
    # music: DS2's CD tracks as ds2*.mus playlists (tools/ds2music.py) in bin/music (Stage B copies it to the
    # game's music/), songlist.2da over them; each area gets its region's playlist (ds2-music-area-wiring)
    playlists = ds2music.write(DS2_DATA, os.path.join(src, 'bin', 'music'))
    rows, song_idx = ds2music.songlist(playlists)
    open(os.path.join(bino, 'songlist.2da'), 'w', encoding='ascii', newline='\n').write(rows)
    print(f'  audio: {len(sounds)} sounds (D2S<nnn>.WAV), {len(playlists)} music playlists')
    buildslots.phase('movies')
    # REQUEST 6 cinematics 2.FLI-4.FLI as MVE movies in bin/movies (Stage B: the game's movies/), each with its
    # CD track through mvesnd.2da (tools/fli2mve.py; ds2-area-transition-cinematics)
    fli2mve.ds2(DS2_DATA, os.path.join(src, 'bin', 'movies'), bino)
    buildslots.phase('speech')
    speech_lines(bino)
    buildslots.phase('setup')
    g = Game(DS2_DATA)
    if not g.ds2:
        sys.exit(f'{DS2_DATA} has no OBJEX.GFF: not a Dark Sun 2 install (set DS_DS2)')
    import spells
    for oid in sorted({o for o, _ in spells.DS2_HIT_FX.values() if o is not None}):
        with open(os.path.join(bino, f'D2E{oid:05d}.BAM'), 'wb') as f:
            f.write(sprites.effect_bam(g.objex, oid, g.world_pal, min_frames=spells.FX_FRAMES))
    with open(os.path.join(bino, ds2req.BRAIN_BAM + '.BAM'), 'wb') as f:
        f.write(sprites.brain_bam(g.objex, GFF(game_file(DS2_DATA, "RESOURCE.GFF")).get('BMP ', ds2req.BRAIN_BMP),
                                  g.world_pal, ds2req.BRAIN_TICKS))
    partial = sorted(regions) if regions is not None else None   # the stamp names them: the gate refuses a partial
    every = [START_REGION] + [r for r in sorted(g.region_files()) if r not in (START_REGION,) + SKIP]
    if regions is None:                                    # start region first, as build_game does
        regions = every
    else:                                                  # in the full build's order (translation order)
        regions = [r for r in every if r in regions] + [r for r in regions if r not in every]
    strref = Tlk(os.path.join(DEMO, 'dialog.tlk'))         # as build_game.extract: demo strings + ours
    recs = items.load_records(os.path.join(DS2_RECORDS, 'item_records.json'), g)
    item_types = items.base_types(g)
    itm_ids = items.converted_ids(item_types, recs)
    charges = {r['rdff']: r['charges'] for r in recs}
    avatars = []                                           # our avatars.2da rows (AVATAR_ROWS, as build_game)
    ab = actors.ActorBuilder(g, DS2_RECORDS, bino, strref, avatars, ea_from_records=True)
    conv, areas, placed = [], {}, 0
    jobs, hidden = [], []                                  # as build_game.extract
    for r in regions:
        reg = Region(g, r)
        seen, ab.invisible = ab.invisible, set()
        ids = ab.candidates(reg)
        hidden.append((reg.pal, ab.invisible)); ab.invisible = seen
        # items with PICKUP handlers lie on the ground as piles (as build_game.extract)
        piles = {o: (items.itm_name(o), charges.get(o, 0)) for o in rgn2area.pickup_ids(g.gpldata, r)
                 if o in itm_ids and o not in ids}
        jobs.append(((r, bino), dict(tag='D2', actor_ids=ids, write_are=False, piles=piles)))
    buildslots.phase('region-art')
    arts = rgn2area.convert_all(DS2_DATA, jobs, 1 if partial is not None and len(partial) <= SERIAL_REGIONS else BUILD_WORKERS)
    for r, (pal, invisible), (name, entry, area) in zip(regions, hidden, arts):
        ab.invisible |= invisible                          # as found region by region
        area.songs = ds2music.area_songs(song_idx, playlists, r)   # region playlist day/night, ds2b1 battle
        area.combat_rows = [song_idx[b] for b in ds2music.BUCKETS]     # translate.ds2req: REQUEST 52 picks one
        buildslots.phase('actors')
        ab.add_to_area(area, pal)                       # sprites take the region's palette
        placed += len(area.actors)
        areas[r] = area
        conv.append((name, entry))
    # exits, dialogs, scripts, stores, journal, strings.tra (CRE names included), cell doors: as build_game.extract;
    # journal.DS2_ENTRIES (DS2's main quest); DS2's sounds and portraits
    # the party figures: DS2's own OJFF 300-313 (ds2-party-figures)
    if START_REGION in areas:                               # no walk-in exit region at the start slots (bafbuild)
        sa = areas[START_REGION]
        sa.arrivals = start_slots(sa.sr, *rgn2area.to_area(sa, *START_PX))
    ctx, n_exits = translate_game(g, areas, ab, src, bino, recs, (sounds, {}, {}), records=DS2_RECORDS,
                                  item_types=item_types, sound_prefix='D2S', pic_prefix='D2P',
                                  journal_entries=journal.DS2_ENTRIES, game='ds2',
                                  small_pool=partial is not None and len(partial) <= SERIAL_REGIONS,
                                  every=every, prior=DS2_SRCDIR, art=art)
    buildslots.phase('speech')
    intr = intr_lines(bino)
    if START_REGION in areas:
        new_game_line(src, areas[START_REGION], line=49 in intr)
    buildslots.phase('area-sources')
    subs = split_submaps(areas, game=g)
    n_scripts = room_scripts(subs, areas, src, partial=partial is not None)
    print(f'  {len(subs)} sub-map areas, {n_scripts} scripts of the open ones')
    print(f'  neutral hunters whose attack is repeated: {hunters.repeat_hunts(list(areas.values()) + subs, src, ab.monsters)}')
    print(f'  {daynight.door_sight(list(areas.values()) + subs, src)} doors of outdoor areas block sight again')
    print(f'  {lostpass.write(list(areas.values()) + subs, src, ctx.made)}')
    submap_rooms.guard_areas(list(areas.values()) + subs, src)
    bafbuild.leave_range_counts(ctx, src)
    import timed_encounters
    timed_encounters.scripts(src, 'ds2')
    for a in list(areas.values()) + subs:
        a.sr = rgn2area.fog_faces(a)                        # last: scripts, cell doors and sub-maps read the plain map
        timed_encounters.populate(a)
        areasrc.dump(a, os.path.join(src, 'areas', a.name + '.yaml'))
    print(f'  {cellmap.write(areas, subs, bino)} cell tables (s_<area>.2da)')
    open(os.path.join(src, AVATAR_ROWS), 'w', encoding='utf-8', newline='\n').write('\n'.join(avatars) + '\n')
    print(f'  {len(ab.done)} actor types, {placed} actors placed, {n_exits} exits')
    start, (ex, ey) = conv[0]
    if regions[0] == START_REGION:                         # a partial build without it starts at its entry
        ex, ey = rgn2area.to_area(areas[START_REGION], *START_PX)
    with open(os.path.join(src, 'game.yaml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# new game start (DS2 Stage A)\nstart_area: "{start}"\nstart_pos: [{int(ex)}, {int(ey)}]\n')
    buildslots.phase('items')
    itms, nicons = items.convert(g, recs, bino, strref, report=os.path.join(src, 'todo', 'item_icons.json'),
                                pals=spawnpal.Palettes(g, every))
    print(f'  {len(itms)} items ({nicons} icons)')
    # the notes an item shows on the paper sheet when used (notes.py, DSNote.py; note-window-paper-frame)
    print(f'  {notes.write(bino, notes.notes(g.gpldata), itms, strref)} notes ({notes.TABLE})')
    n_items, n_spells = ds1import.write(bino, DS2_DATA, itms)   # a DS1 party's items and spells (CHARTRAN's maps)
    print(f'  {n_items} DS1 items, {n_spells} DS1 spells for the party import')
    buildslots.phase('rules')
    # Rule tables from DS2's DSUN.EXE + RESOURCE.GFF DATA 1001 (rules.read_grid): the same as DS1's, level cap
    # included (DS2's own cap is ds2-level-cap's)
    print(f"  {len(rules.write(bino, strref, game_file(DS2_DATA, 'DSUN.EXE')))} rule tables")
    strref.write(os.path.join(src, 'bin', 'dialog.tlk'))
    buildslots.phase('swap')
    with buildlock.stage_a(WORK):                         # as build_game.extract: seeds never copy half a swap
        buildstamp.clear(paths.DS2.stamp_a)               # a failed swap leaves no stamp
        swap_dir(src, DS2_SRCDIR)
        buildstamp.write_a(SOURCES, paths.DS2, dialogcache.label(), partial=partial)
    buildslots.stage_done()
    print(f'  {len(conv)} areas; extracted {DS2_SRCDIR}')


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)
    with buildlock.held(WORK, 'build'):                   # A and B as one, as build_game.py
        if 'a' not in stage:                              # a worktree's first b: main's Stage A (stageseed)
            import stageseed
            note = stageseed.ensure_seeded(paths.DS2)
            if note:
                print(note)
        if stage == 'ab':
            diskspace.before_build(paths.DS2, 'ab')       # not a Stage B refused after a long Stage A
        if 'a' in stage:
            import partialstage                           # a worktree: the task's scenario regions, unless --full
            regions = partialstage.plan(args, 'ds2', START_REGION)
            reason = partialstage.reason(args, regions)
            # a free remote slot (remote-build-slots), else here
            buildslots.stage_a('ds2', regions, lambda: extract(regions, reason), reason,
                               remote=regions is None or len(regions) > SERIAL_REGIONS)
        if 'b' in stage:
            compile_game(paths.DS2)
