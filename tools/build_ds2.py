"""DS2 Stage A: the user's Dark Sun 2 install -> WORK/ds2/src (paths.DS2_SRCDIR), beside the DS1 build.

First piece of the DS2 build (.okf/tasks/ds2-build-stage-a.md): every DS2 region becomes an area source
(<src>/areas/D2RG<id>.yaml + .png, _mini/_sr/_doors.png, the same layout as DS1's, which Stage B turns into
TIS, MOS and SR/HT/LM.BMP), and game.yaml names the start area. 19 areas on a GOG install (2026-12-03).
Items: the DS2 item records (DS2_RECORDS/item_records.json, dump_records.py) over the base types of OBJEX.GFF
'ALL ' 4 (items.base_types) -> bin/override/DI<rdff>.ITM + DIB<bmp>.BAM, the items with MAS PICKUP handlers as
ground piles, their strings in bin/dialog.tlk. Actors: the DS2 creature records (DS2_RECORDS/monsters.json,
ds1_parsers.parse_ds2_monsters) through actors.ActorBuilder -> bin/override CREs + BAMs, the areas' actor lists,
bin/avatars-ds.rows, creatures/names.yaml with text/strings.tra (no spells yet: ds2-creature-spells). Not yet: the
translator's dialogs and scripts (ds2-build-translator) and a DS2 GameType (ds2-start-new-game). The DS1 build
(build_game.py) reads nothing written here.
Stage B is build_game.compile_game(paths.DS2): WORK/ds2/src + patches/ds2 -> OUT/ds2, with OUT/darksun-ds2.cfg and
-test.cfg (their own cache-ds2, saves-ds2 and gui-ds2, so nothing mixes with the DS1 game). Stamps:
WORK/ds2/buildstamp-a.json and OUT/BUILD_STAMP-ds2.json (`buildstamp.py --ds2`); `harness.py --ds2` runs a scenario
on this game.

Usage: build_ds2.py [a|b|ab] [region ids, hex]   (default: ab, every region; the region list is Stage A's)
"""
import json, os, shutil, sys

from region import Game, Region
import rgn2area
from plain import areasrc, dsrc
import paths
from paths import DEMO, DS1_DATA, DS2_DATA, DS2_RECORDS, DS2_SRCDIR, WORK
import actors, buildlock, items
import dialogui, fonts, loadui, mapflags, music, portraits, rules, startui, storeui
import buildstamp
from build_game import AVATAR_ROWS, SOURCES, Tlk, compile_game, swap_dir

START_REGION = 0x01      # DS2's first region; the exact start position is ds2-start-new-game's (the entry for now)
SKIP = (0xFF,)           # the scratch region, as in DS1


def extract(regions=None):
    """Write DS2_SRCDIR.next, then swap it in (as build_game.extract does for DS1)."""
    src = DS2_SRCDIR + '.next'
    if os.path.isdir(src):
        shutil.rmtree(src)
    bino = os.path.join(src, 'bin', 'override')
    os.makedirs(bino)
    # UI art (as build_game.extract), all from DS2's own RESOURCE.GFF but the portraits (both sets, as DS1): DS2 has
    # no BMP 3007 or CINE.GFF, so the panel, button and title card are other ids (dialogui.PANELS/BUTTONS,
    # startui.DS2_TITLE; ds2-ui-art-rules). Not here yet: cinematics (ds2-cinematics) and music (ds2-music-area-wiring).
    portraits.main(bino, DS1_DATA, DS2_DATA)
    fonts.main(DS2_DATA, bino)
    for write in (dialogui.main, storeui.art, startui.art):
        write(DS2_DATA, bino)
    print(f'  audio: {len(music.sound_effects(DS2_DATA, bino, "D2S"))} sounds (D2S<nnn>.WAV)')
    mapflags.main(bino)
    loadui.main(DS2_DATA, bino)
    g = Game(DS2_DATA)
    if not g.ds2:
        sys.exit(f'{DS2_DATA} has no OBJEX.GFF: not a Dark Sun 2 install (set DS_DS2)')
    if regions is None:                                    # start region first, as build_game does
        regions = [START_REGION] + [r for r in sorted(g.region_files()) if r not in (START_REGION,) + SKIP]
    strref = Tlk(os.path.join(DEMO, 'dialog.tlk'))         # as build_game.extract: demo strings + ours
    recs = json.load(open(os.path.join(DS2_RECORDS, 'item_records.json')))
    itm_ids = items.converted_ids(items.base_types(g), recs)
    charges = {r['rdff']: r['charges'] for r in recs}
    avatars = []                                           # our avatars.2da rows (AVATAR_ROWS, as build_game)
    ab = actors.ActorBuilder(g, DS2_RECORDS, bino, strref, avatars)
    conv, placed = [], 0
    for r in regions:
        reg = Region(g, r)
        ids = ab.candidates(reg)
        # items with PICKUP handlers lie on the ground as piles (as build_game.extract)
        piles = {o: (items.itm_name(o), charges.get(o, 0)) for o in rgn2area.pickup_ids(g.gpldata, r)
                 if o in itm_ids and o not in ids}
        name, entry, area = rgn2area.convert(g, r, bino, tag='D2', actor_ids=ids, write_are=False, piles=piles)
        area.songs = [0, 0, 0, 0, 0]                       # DS2 music: ds2-music-area-wiring
        ab.add_to_area(area, reg.pal)                       # sprites take the region's palette
        placed += len(area.actors)
        areasrc.dump(area, os.path.join(src, 'areas', area.name + '.yaml'))
        conv.append((name, entry))
    # CRE names -> @ids; the translator (ds2-build-translator) will share this table with its dialogs
    tra = dsrc.TraTable()
    ab.name_source(tra, os.path.join(src, 'creatures', 'names.yaml'))
    os.makedirs(os.path.join(src, 'text'), exist_ok=True)
    tra.write(os.path.join(src, 'text', 'strings.tra'))
    open(os.path.join(src, AVATAR_ROWS), 'w').write('\n'.join(avatars) + '\n')
    print(f'  {len(ab.done)} actor types, {placed} actors placed')
    start, (ex, ey) = conv[0]
    with open(os.path.join(src, 'game.yaml'), 'w', encoding='utf-8') as f:
        f.write(f'# new game start (DS2 Stage A)\nstart_area: "{start}"\nstart_pos: [{int(ex)}, {int(ey)}]\n')
    itms, nicons = items.convert(g, recs, bino, strref)
    print(f'  {len(itms)} items ({nicons} icons)')
    # Rule tables from DS2's DSUN.EXE + RESOURCE.GFF DATA 1001 (rules.read_grid): the same as DS1's, level cap
    # included (DS2's own cap is ds2-level-cap's)
    print(f"  {len(rules.write(bino, strref, os.path.join(DS2_DATA, 'DSUN.EXE')))} rule tables")
    strref.write(os.path.join(src, 'bin', 'dialog.tlk'))
    buildstamp.clear(paths.DS2.stamp_a)                   # a failed swap leaves no stamp
    swap_dir(src, DS2_SRCDIR)
    buildstamp.write_a(SOURCES, paths.DS2)
    print(f'  {len(conv)} areas; extracted {DS2_SRCDIR}')


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)
    args = sys.argv[1:]
    stage = args.pop(0) if args and args[0] in ('a', 'b', 'ab') else 'ab'
    with buildlock.held(WORK, 'build'):                   # A and B as one, as build_game.py
        if 'a' in stage:
            extract([int(a, 16) for a in args] or None)
        elif args:
            sys.exit('region ids are for Stage A only')
        if 'b' in stage:
            compile_game(paths.DS2)
