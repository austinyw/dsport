"""Assemble the playable 'darksun' GemRB game for DS1, in two stages (normally run through tools/install.py).

Stage A, extract(): the user's game files (DS1_DATA, DS2_DATA for the extra portraits, RECORDS from dump_records.py)
  -> WORK/ds1/src/: dlg/*.d, baf/*.baf, text/strings.tra, areas/<AREA>.yaml + png, creatures/names.yaml, game.yaml
     (start area and position), and bin/: what has no plaintext source yet (bin/override: CREs, ITMs, item icons,
     portraits, rule tables, avatars.2da; bin/dialog.tlk: the demo TLK plus the strings those binaries use).
Stage B, compile_game(): no game files; WORK/ds1/src overlaid with dsport/patches/ds1/ (hand edits, same relative paths,
  win by name) -> WORK/ds1/merged -> the game:
  (OUT = dsport/build by default, $DS_OUT to move it; see tools/paths.py; never redistribute it: converted SSI data)
  OUT/ds1/                     game dir: chitin.key + data/<AREA>.cbf (area art, BIFC) + override/ (demo UI placeholders + compiled game) + dialog.tlk
  OUT/gui/GUIScripts/          GemRB's common modules + darksun/ (demo scripts as base, dsport/gemrb/GUIScripts on top)
  OUT/darksun-ds1.cfg          launch with:  gemrb.exe -c dsport/build/darksun-ds1.cfg
  OUT/darksun-ds1-test.cfg     same + DSAutoTest=1 (scripted smoke test, see run_capture.ps1)

UI/placeholder assets come from GemRB's demo (CC-BY-SA-4 / OFL, see demo/copyright).
Usage: build_game.py [a|b|ab|r|rb]   (default: ab). See .okf/pipeline/plaintext-sources-pipeline.md.
  a, ab: then region ids (hex), or --full for every region. With neither, a worktree builds its task's regions
  (partialstage.py) and the main checkout every region.
  r: Stage A's rule tables only (refresh_rules), after a change to tools/rules.py's table output alone.
  --selftest: check feedback strrefs across reserved TLK entries without building a game.
  Another GemRB ($DS_GEMRB) needs only b unless the demo files Stage A reads differ (buildstamp.DEMO_A_INPUTS);
  `buildstamp.py` (or the harness's STALE BUILD line) names the stage to rerun.
"""
import contextlib, json, multiprocessing, os, re, shutil, struct, sys, time, types
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
if __name__ == '__main__':   # before the slow imports: --help or a wrong argument ends here, nothing written
    import partialstage
    stage, rest = partialstage.arguments(sys.argv[1:], __doc__, ('a', 'b', 'ab', 'r', 'rb', '--selftest'))
import buildstamp
from gff import game_file
SOURCES = (buildstamp.snapshot() if multiprocessing.current_process().name == 'MainProcess' else None)     # before the imports below: the stamps name the sources this build read
from region import Game, Region
import acf2mve, actors, btnfit, cinematics, daynight, defcode, dialogui, difficulty, dsdeath, exits, fonts, items, loadui, mapflags, missilerange, music, objid, portraits, pregens, rearattack, rules, sight, spells, sprites, startui, traps, ui_kit, uimixui, walkers
from translate import actions, dialogcache, driver, bafbuild, dlgdedupe, dlgportraits, hunters, instances, journal, lostpass, scriptcache, stores
from translate.core import cre_name, effect_name, item_res, missile_name, renamed_copies, write_counts
from plain import dsrc, baf, areasrc, storesrc
import timed_encounters
from ie import formats as F
import rgn2area, submap_rooms, cellmap, areaproj, resolution, check_anims, sprite3d, crossregion, spawnpal

from paths import CHECKOUT as DSPORT, GEMRB, GEMRB_DATA, DEMO, SRC, GAME, OVR, DS1_DATA, DS2_DATA, RECORDS, WORK
import paths, buildlock, buildslots, diskspace, installprogress, lostdialogs, phasecache, resources, sidejob

# 'rabb' (rabbit.cre and its RABB BAMs) and 'riddler' (.cre/.dlg): demo creatures no port area, script or
# dialog uses, whose animations lack most stance BAMs (the build's anims: check); CHMB1's BAMs stay (avatars.2da).
# 'dplayer' (the demo's dplayer3.bcs): gemrb/baf ships its own DPLAYER2/DPLAYER3 party AI, and the demo's lowercase
# copy beside our DPLAYER3.BCS failed the case check (ds1-arena-combat-stalls gate, 2026-12-20)
DEMO_SKIP = ('ar0100', 'ar0110', 'dplayer', 'gem-demo', 'mastarea', 'rabb', 'riddler', 'startare', 'startpos',
             'terrain')
START_REGION = 0x2A                                     # DS1 opens in the arena
START_PX = (488, 152)                                   # ... in its holding pen (original pixels)
DS2_START_GOLD = 5000                                   # DS2's new-game party gold: DSUN.EXE file 0x812FF (ds2-start-hp-gold-source)
# Development builds trace dialog paths: every transition sets DT<dialog>, and the play cfg's DebugMode=4 logs it
# to build/ds1/GemRB.log; read it with tools/plain/dlgtrace.py. Set DS_TRACE=0 for a clean build.
# The test cfg sets no DebugMode: the harness reads DT<dialog> in-engine (DSHarness), and bits 4/8/16 only grow
# run.log (see .okf/testing/debugmode-flags.md).
TRACE = os.environ.get('DS_TRACE', '1') != '0'
# Area art (TIS, MOS, SR/HT/LM.BMP) goes into one compressed BIFC per area, listed in chitin.key
# (GemRB decompresses it into CachePath on first access). DS_BIFC=0 leaves it loose in override/.
BIFC = os.environ.get('DS_BIFC', '1') != '0'
# Per-build worker cap: several builds can run at once (workers.py), so cap at min(8, cpu_count // 4).
# Set DS_JOBS=1 for a serial build. PLAYER: a player's install (install.py outside a checkout), the only build on its
# PC, sizes each pool with resources.player_workers instead (installer-player-workers).
PLAYER = os.environ.get('DS_PLAYER') == '1' and 'DS_JOBS' not in os.environ
BUILD_WORKERS = (max(1, int(os.environ['DS_JOBS'])) if 'DS_JOBS' in os.environ
                 else resources.player_workers(os.cpu_count(), None, None) if PLAYER
                 else max(1, min(8, (os.cpu_count() or 4) // 4)))
SERIAL_REGIONS = 4        # a partial Stage A of this many regions or fewer takes no pool slot: DS1 translates serial,
                          # DS2 on a pool of at most STAGE_B_WORKERS (translate_game small_pool; ds2-partial-scripts-phase)


def pool_workers(free_gb, reserve_gb=None):
    """Workers for a pool with free_gb of commit memory available (None: unknown): BUILD_WORKERS, lowered so that
    the workers' peak commit plus the reserve for harness runs (reserve_gb, default COMMIT_RESERVE_GB) fits
    (build-pool-commit-cap, tools/resources.py)."""
    if free_gb is None:
        return BUILD_WORKERS
    reserve_gb = resources.COMMIT_RESERVE_GB if reserve_gb is None else reserve_gb
    return max(1, min(BUILD_WORKERS, int((free_gb - reserve_gb) // resources.WORKER_PEAK_GB)))


def player_pool(what, cap):
    """Workers for a pool of a player's install (at most cap), printed with the free memory they were sized by."""
    (ram, commit), threads = resources.player_free_gb(), os.cpu_count()
    n = min(cap, resources.player_workers(threads, ram, commit))
    print(f'build pool ({what}): {n} workers ({threads} CPU threads, '
          + ('free memory unknown' if ram is None else f'{ram:.1f} GB memory free')
          + ('' if commit is None else f', {commit:.1f} GB with the page file') + ')', flush=True)
    if n < min(cap, 4):
        installprogress.say('Memory is short, so this will be slow: closing other programs speeds it up.')
    return n


# Stage B's pool (stage-b-no-pool-slot, 2026-12-18): a small fixed pool that takes no buildslots slot, so it never
# queues behind Stage A pools (it waited a median 209 s of DS1's 253 s for a slot). Uncontended DS_JOBS timings of
# the whole Stage B: DS1 1 worker 67-89 s, 2 47 s, 4 38 s, 8 34 s; DS2 1 100 s, 2 43 s, 4 30 s, 8 25 s.
STAGE_B_WORKERS = 4


@contextlib.contextmanager
def build_pool(what, make, slot=True, max_workers=None, serial=False):
    """A process pool (make(workers)) for `what`, or None to run serial. Holds a machine-wide slot
    (buildslots.py: at most SLOTS (3) pools open, events in main's work/build-pool.log) and a memory reservation
    (resources.reserve_pool, which sizes the pool) while the pool is open; a serial run (one worker after the
    commit cap, or no slot in time) holds neither. slot=False (Stage B) takes no slot and does not wait for memory
    held by other pools: it books what is free now, capped at max_workers, or runs serial. DS_JOBS skips both.
    PLAYER: neither slot nor reservation (no other build runs there), only the free memory limits the pool.
    serial: run serial at once, taking no slot (a partial Stage A of a few regions: waiting for a slot and starting
    the pool cost more than it saves)."""
    if serial:
        print(f'build pool ({what}): serial, no pool slot (partial Stage A of {SERIAL_REGIONS} regions or fewer)',
              flush=True)
        buildslots.pool_opened(1, 0.0)
        yield None
        return
    gated = 'DS_JOBS' not in os.environ and BUILD_WORKERS > 1 and not PLAYER
    cap = min(BUILD_WORKERS, max_workers or BUILD_WORKERS)
    t0 = time.perf_counter()
    hs, i = buildslots.take(what) if gated and slot else ([], -1)
    try:
        workers = (1 if i is None else
                   resources.reserve_pool(what, lambda gb: min(cap, pool_workers(
                       gb, None if slot else resources.STAGE_B_RESERVE_GB)), None if slot else 0)
                   if gated else player_pool(what, cap) if PLAYER else BUILD_WORKERS)
        if gated and i is not None and workers < cap:
            print(f'build pool ({what}): {workers} workers, not {cap}: commit memory is short '
                  '(tools/resources.py)', flush=True)
        buildslots.pool_opened(workers, time.perf_counter() - t0)
        if workers <= 1 and i not in (None, -1):
            buildslots.give(hs, i, what, 'cap')        # serial: leave the slot to a build that can use it
            hs, i = [], -1
        with (make(workers) if workers > 1 else contextlib.nullcontext()) as pool:
            yield pool
    finally:
        resources.release_pool()
        if hs:
            buildslots.give(hs, i, what)


class LazyPool:
    """build_pool(*args, **kw), entered at the first get() (dialog-cache-warm-no-slot): a Stage A whose dialogs all
    come from the dialog cache takes no slot and so never queues behind other builds' pools. `pool`: the open
    pool (None before get(), or when build_pool ran serial). A context manager: leaving it closes the pool."""

    def __init__(self, *args, **kw):
        self._args, self._kw = args, kw
        self._stack = contextlib.ExitStack()
        self.opened, self.pool = False, None

    def get(self):
        if not self.opened:
            self.opened = True
            self.pool = self._stack.enter_context(build_pool(*self._args, **self._kw))
        return self.pool

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.pool = None
        return self._stack.__exit__(*exc)



AREA_ART = (('.TIS', F.TYPE_TIS), ('.MOS', F.TYPE_MOS), ('SR.BMP', F.TYPE_BMP), ('HT.BMP', F.TYPE_BMP),
            ('LM.BMP', F.TYPE_BMP))
SRCDIR = os.path.join(WORK, 'ds1', 'src')              # Stage A output
MERGED = os.path.join(WORK, 'ds1', 'merged')           # Stage B input: src + patches
PATCHES = os.path.join(DSPORT, 'patches', 'ds1')
# Stage A's avatars.2da rows (no header): Stage B appends them to the GemRB demo's table, so Stage A's output does
# not depend on which GemRB install built it (a master install's demo adds test rows; buildstamp.DEMO_A_INPUTS)
AVATAR_ROWS = os.path.join('bin', 'avatars-ds.rows')
WALK_STANCE, RUN_STANCE = 10, 15   # CharAnimations.h IE_ANI_WALK, IE_ANI_RUN (stances.2da, compile_game)
# stances.2da rows of the DS party figures, whose G1 cycles 18-26 are the jog (sprites.creature_bam party):
# TYPE 21 also sends AWAKE (1) and HEAD_TURN (6) there, so they go to the same stand frame elsewhere: READY (7),
# and CONJURE (3) for the head turn, which must play once (GemRB leaves stance 6 only when its animation ends)
FIGURE_STANCES = ((1, 7), (6, 3))


def exclusive(stage):
    """Run the stage holding WORK's build lock (buildlock.py): two builds sharing one WORK wait for each other."""
    def wrap(*a, **k):
        with buildlock.held(WORK, 'build'):
            return stage(*a, **k)
    wrap.__name__, wrap.__doc__ = stage.__name__, stage.__doc__
    return wrap


def empty_key():
    return b'KEY V1  ' + struct.pack('<IIII', 0, 0, 0x18, 0x18)


# The Rest button's refusal per game (strings.2da MAYNOTREST, stage B). DS1 rests only at fire rings and inns
# (manual p5: "Safe places to rest are depicted by a fire ring"); DS2's areas still allow resting.
MAY_NOT_REST = {'ds1': 'You cannot rest here. Safe places to rest are marked by a fire ring.',
                'ds2': 'You cannot rest here.'}
# GemRB's own message lines (strings.2da rows, read by position: HCStrings, includes/strrefs.h). Here: the rows the
# port reaches that print a broken line without a text (': 600', 'Grub -  (2)', a blank line, or for a refused rest a
# strref past our TLK), plus selected named events. Keep DEATH silent (scripts can kill hidden actors). Other rows
# print nothing when empty or are never
# reached (reputation, LOSTXP, BACKSTAB_DAMAGE); gemrb-facts "Message window" (feedback-lines-empty-text).
FEEDBACK = {
    # '<name> - <text>'. XP enables the level-up button before the player takes the level.
    'LEVELUP': 'Can level up.',
    'CRITICAL_HIT': 'Critical hit!',
    'LOCKPICK_DONE': 'Lock picked.',
    'LOCKPICK_FAILED': 'Failed to pick the lock.',
    # '<text>: <number>'. Athas counts in ceramic (store-ceramic-not-gold)
    'GOTGOLD': 'Ceramic gained',
    'LOSTGOLD': 'Ceramic lost',
    'GOTXP': 'Experience gained',
    # '<name> - <text> ...': '(<damage>)', '<target>', '<spell> : <target>', '<roll>'
    'DAMAGE_STR1': 'Damage taken',
    'ACTION_ATTACK': 'attacks',
    'ACTION_CAST': 'casts',
    'SAVE_SPELL': 'Saves against spells:',
    'SAVE_BREATH': 'Saves against breath weapons:',
    'SAVE_DEATH': 'Saves against death:',
    'SAVE_WANDS': 'Saves against wands:',
    'SAVE_POLY': 'Saves against polymorph:',
    # whole lines
    'BACKSTAB_BAD': 'This weapon cannot be used to backstab.',
    'BACKSTAB_FAIL': 'The backstab fails.',
    'SPELLDISRUPTED': 'Spell disrupted.',
    'SUMMONINGLIMIT': 'You cannot summon more creatures now.',
    'GOTITEM': 'Item gained.',
    'LOSTITEM': 'Item lost.',
    'INVFULL_ITEMDROP': 'No room in the inventory: the item was dropped.',
    'INVFULL': 'The inventory is full.',
    'TOOFARAWAY': 'Too far away.',
    'CURSED': 'This item is cursed and cannot be removed.',
    'CANT_DROP_ITEM': 'This item cannot be dropped.',
    'NEEDS_IDENTIFY': 'This item must be identified first.',
    'HAS_NO_ABILITY': 'This item cannot be used that way.',
    'HAS_ITEMEXCL': 'This item cannot be worn with another one that is already worn.',
    'WRONG_ITEMTYPE': 'This item does not go there.',
    'CANNOT_USE_ITEM': 'This character cannot use that item.',
    'MAGICWEAPON': 'A magical weapon is in use.',
    'OFFHAND_USED': 'The off hand is not free.',
    'TWOHANDED_USED': 'A two-handed weapon needs both hands.',
    'NOT_IN_OFFHAND': 'This item cannot be used in the off hand.',
    'NO_RANGED_OFFHAND': 'A ranged weapon cannot be used with a weapon in the off hand.',
    'DOORLOCKED': 'Locked.',
    'CONTLOCKED': 'Locked.',
    'TARGETBUSY': 'That one is busy.',
    'WHOLEPARTY': 'The whole party must gather here before it can leave.',
    'DIALOGNOAREAMOVE': 'You cannot leave during a conversation.',
    'SCATTERED': 'The party is too scattered to rest.',
    'CANTRESTMONS': 'You cannot rest with enemies nearby.',
    'CANTTRESTNOCONTROL': 'You cannot rest: a party member is out of control.',
    'CANTSAVE': 'You cannot save now.',
    'CANTSAVEMONS': 'You cannot save with enemies nearby.',
    'CANTSAVECOMBAT': 'You cannot save during combat.',
    'CANTSAVEDIALOG': 'You cannot save during a conversation.',
    'CANTSAVEDIALOG2': 'You cannot save: a conversation is about to start.',
    'CANTSAVENOCTRL': 'You cannot save: a party member is out of control.',
    'CANTSAVESTORE': 'You cannot save while trading.',
    'SAVESUCCEED': 'Game saved.',
    'QSAVESUCCEED': 'Game saved.',
}
# STR_BACKSTAB_DOUBLE is the first of four strrefs in a row: GemRB adds (multiplier - 2), and the port's cap is x5.
# Without a text a x3 backstab printed strref 0, x4 strref 1, ...
BACKSTABS = ['Backstab: double damage', 'Backstab: triple damage', 'Backstab: quadruple damage',
             'Backstab: quintuple damage']


def feedback_refs(strref, game):
    """strings.2da placeholder (row name) -> strref, for the texts above."""
    refs = {row: strref(text) for row, text in FEEDBACK.items()}
    refs['MAYNOTREST'] = strref(MAY_NOT_REST[game])
    strref.make_room(len(BACKSTABS))
    stabs = [strref(text) for text in BACKSTABS]
    assert stabs == list(range(stabs[0], stabs[0] + len(stabs))), f'backstab strrefs not in a row: {stabs}'
    refs['STR_BACKSTAB_DOUBLE'] = stabs[0]
    return refs


class Tlk:
    """A TLK being built: text -> strref, appending each new string once."""

    def __init__(self, path):
        self.strings = F.read_tlk(open(path, 'rb').read())
        self.ref = {s: i for i, s in enumerate(self.strings) if s}
        self.reserved = {}              # strref -> fixed text, skipped when appending (compile_game: 9371/9372)

    def __call__(self, text):
        if text not in self.ref:
            while len(self.strings) in self.reserved:
                self.strings.append(self.reserved[len(self.strings)])
            self.strings.append(text); self.ref[text] = len(self.strings) - 1
        return self.ref[text]

    def make_room(self, count):
        """Leave the next count slots free of reserved strrefs, padding only a split run."""
        for i in sorted(self.reserved):
            start = len(self.strings)
            if start <= i < start + count:
                self.strings.extend([''] * (i - start))
                self.strings.append(self.reserved[i])

    def pad_reserved(self, end):
        """Pad with empty entries to `end` strings, then give each reserved strref its text."""
        self.strings += [''] * max(0, end - len(self.strings))
        for i, s in self.reserved.items():
            assert self.strings[i] in ('', s), f'strref {i} holds {self.strings[i]!r}, reserved for {s!r}'
            self.strings[i] = s

    def write(self, path):
        open(path, 'wb').write(F.write_tlk(self.strings))


def selftest():
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'dialog.tlk'
        for game in ('ds1', 'ds2'):
            # Preload ordinary feedback so its allocation cannot skip a reserved slot first.
            before = [*FEEDBACK.values(), MAY_NOT_REST[game]]
            for start in range(9367, 9375):
                strings = before + [''] * (start - len(before))
                for i, text in ((9371, 'first'), (9372, 'second')):
                    if i < start:
                        strings[i] = text
                path.write_bytes(F.write_tlk(strings))
                tlk = Tlk(path)
                tlk.reserved = {9371: 'first', 9372: 'second'}
                base = feedback_refs(tlk, game)['STR_BACKSTAB_DOUBLE']
                assert base == (9373 if 9368 <= start <= 9372 else start), (game, start, base)
                tlk.pad_reserved(9400)
                assert tlk.strings[9371:9373] == ['first', 'second']
                assert tlk.strings[base:base + 4] == BACKSTABS
    print('feedback strrefs OK')


def read_kv(path):
    """key: <JSON> lines (the areasrc YAML subset, scalars only)."""
    out = {}
    for line in open(path, encoding='utf-8'):
        if line.strip() and not line.lstrip().startswith('#'):
            k, v = line.split(':', 1)
            out[k.strip()] = json.loads(v)
    return out


def art_files(src):
    """Phase ui-art: the UI art, portraits and movies -> src/bin; True if the new-game decree movie was made.
    Kept apart, with all it reads named in its own code, for phasecache."""
    bino = os.path.join(src, 'bin', 'override')
    # portraits: DS1 and DS2 sets, both offered even in the DS1 game (art-sets decision)
    portraits.main(bino, DS1_DATA, DS2_DATA)
    fonts.main(DS1_DATA, bino)                             # DSFONT.bam (mapped in override/fonts.2da)
    dialogui.main(DS1_DATA, bino)                          # DSPAP*, DSBON*, DSLOOT ... .png: the loot, item and note windows
    startui.art(DS1_DATA, bino)                            # dstitle.png, dsstart.bam: the start menu (Start.py)
    uimixui.art(DS1_DATA, bino)                            # DSI<id>.bam: the game's icons as buttons (DSUIMix.py)
    ui_kit.write(bino)                                     # the hide and clay panels, buttons and sockets; after dialogui (DSLOOT)
    mapflags.main(bino)                                    # flag1.bam: map-note markers every IE_GUI_MAP loads
    cinematics.main(DS1_DATA, bino)                        # DSCIN200/300.png (+ 2x DSC*S.png) for TextScreen.py
    # DSINTRO/DSDECREE.mve (bin/movies; Stage B: the game's movies/), their music and mvesnd.2da: CINE.GFF's movies
    decree = acf2mve.ds1(DS1_DATA, os.path.join(src, 'bin', 'movies'), bino)
    loadui.main(DS2_DATA, bino)                            # DSLD<k>[S].png: the area load screen (LoadScreen.py)
    return decree


def audio_files(src):
    """Phase audio: sounds and rendered music playlists (.mus + .wav) -> src/bin; music.build_audio's tables."""
    return music.build_audio(DS1_DATA, os.path.join(src, 'bin', 'override'), os.path.join(src, 'bin', 'music'))


@exclusive
@diskspace.stage_a(paths.DS1)
def extract(regions=None, reason=None):
    """Stage A: game files -> SRCDIR. Written into SRCDIR.next and swapped in at the end, so readers that take no
    build lock (the harness, reach.py, dlgtrace.py) see the previous output until then, never a half-written one."""
    buildslots.stage_start('ds1', 'A' if regions is None else 'A-partial', 'ui-art',   # reason: partialstage.reason
                           reason=reason or ('direct' if regions is None else 'partial'),
                           regions=None if regions is None else [f'{r:02X}' for r in regions])
    src = SRCDIR + '.next'                                 # diskspace.stage_a cleared a dead build's
    bino = os.path.join(src, 'bin', 'override')           # binaries without a plaintext source yet
    os.makedirs(bino)
    # neither phase depends on the regions, so a partial Stage A replays an earlier run's files (phasecache)
    reuse = {'partial': regions is not None, 'folders': (DS1_DATA, DS2_DATA),
             'programs': (music.find_fluidsynth(), music.find_soundfont())}
    # (a full one makes them while it goes on, each waited for where it is needed: sidejob)
    if regions is None:
        art, audio = (sidejob.start('build_game', f, src) for f in ('art_files', 'audio_files'))
    else:
        decree = phasecache.run('ds1', 'ui-art', art_files, src, **reuse)
        buildslots.phase('audio')
        tables = phasecache.run('ds1', 'audio', audio_files, src, **reuse)
        art, audio = lambda: decree, lambda: tables
    buildslots.phase('setup')
    g = Game(DS1_DATA)
    strref = Tlk(os.path.join(DEMO, 'dialog.tlk'))         # strings of the binaries -> bin/dialog.tlk
    avatars = []                                           # our avatars.2da rows; Stage B adds the demo's (AVATAR_ROWS)
    # areas, actors, exits
    ab = actors.ActorBuilder(g, RECORDS, bino, strref, avatars)
    partial = sorted(regions) if regions is not None else None   # the stamp names them: the gate refuses a partial
    every = [START_REGION] + [r for r in sorted(g.region_files()) if r not in (START_REGION, 0xFF)]
    if regions is None:                                    # all real regions, start region first
        regions = every
    else:                                                  # in the full build's order (translation order)
        regions = [r for r in every if r in regions] + [r for r in regions if r not in every]
    conv, areas = [], {}
    recs = json.load(open(os.path.join(RECORDS, 'item_records.json'), encoding='utf-8'))
    itm_ids = items.converted_ids(g.gpldata, recs)
    charges = {r['rdff']: r['charges'] for r in recs}
    jobs, hidden = [], []                                  # rgn2area.convert's; the invisible objects candidates() finds
    for r in regions:
        reg = Region(g, r)
        seen, ab.invisible = ab.invisible, set()
        ids = ab.candidates(reg)
        hidden.append((reg.pal, ab.invisible)); ab.invisible = seen
        # items with PICKUP handlers lie on the ground as piles (the handler fires when one is taken)
        piles = {o: (f'DI{o:05d}', charges.get(o, 0)) for o in rgn2area.pickup_ids(g.gpldata, r)
                 if o in itm_ids and o not in ids}
        jobs.append(((r, bino), dict(actor_ids=ids, write_are=False, piles=piles)))
    buildslots.phase('region-art')
    arts = rgn2area.convert_all(DS1_DATA, jobs, 1 if partial is not None and len(partial) <= SERIAL_REGIONS else BUILD_WORKERS)
    for r, (pal, invisible), (name, entry, area) in zip(regions, hidden, arts):
        ab.invisible |= invisible                          # as found region by region
        # DS1 rests only at fire rings (bafbuild.rest_ring_block) and inns (DSStore rooms), so no area may be
        # rested in from the Rest button: GemRB's area check then says "You may not rest here" (rest-fire-rings-healing)
        area.area_type &= ~F.AT_CAN_REST_INDOORS
        buildslots.phase('actors')
        ab.add_to_area(area, pal)                       # sprites take the region's palette
        areas[r] = area
        conv.append((name, entry))
    to_area = rgn2area.to_area
    if START_REGION in areas:                               # no walk-in exit region at the start slots (bafbuild)
        sa = areas[START_REGION]
        sa.arrivals = start_slots(sa.sr, *to_area(sa, *START_PX))
    buildslots.phase('audio')
    sound_ids, song_idx, region_tracks, region_songs = audio()
    print(f'  audio: {len(sound_ids)} sounds, {len(song_idx)} music sections')
    for r, area in areas.items():
        area.songs = region_songs.get(r, [0, 0, 0, 0, 0])
    ctx, n_exits = translate_game(g, areas, ab, src, bino, recs, (sound_ids, song_idx, region_tracks),
                                  serial=partial is not None and len(partial) <= SERIAL_REGIONS,
                                  every=every, prior=SRCDIR, art=art)
    if art() and START_REGION in areas:                     # the decree movie was made
        new_game_decree(src, areas[START_REGION])
    buildslots.phase('area-sources')
    subs = rgn2area.split_parts(areas)                      # separate places on one map (submaps.PARTS)
    print(f'  {len(subs)} area parts, {submap_rooms.write_rooms(subs, areas, src, "ds1")} scripts of theirs')
    print(f'  neutral hunters whose attack is repeated: {hunters.repeat_hunts(list(areas.values()) + subs, src, ab.monsters)}')
    print(f'  {daynight.door_sight(list(areas.values()) + subs, src)} doors of outdoor areas block sight again')
    print(f'  {lostpass.write(list(areas.values()) + subs, src, ctx.made)}')
    submap_rooms.guard_areas(list(areas.values()) + subs, src)
    bafbuild.leave_range_counts(ctx, src)
    timed_encounters.scripts(src, 'ds1')
    # area sources: <src>/areas/<AREA>.yaml + png
    for a in list(areas.values()) + subs:
        rgn2area.placeholder_regions(a)                     # iso areas: regions on the placeholder art
        a.sr = rgn2area.fog_faces(a)                        # last: scripts and cell doors read the plain map
        timed_encounters.populate(a)
        areasrc.dump(a, os.path.join(src, 'areas', a.name + '.yaml'))
    print(f'  {cellmap.write(areas, subs, bino)} cell tables (s_<area>.2da)')
    print(f'  {actors.door_hosts(areas, subs, bino)} doors with leaves to attack (d_hosts.2da)')
    buildslots.phase('items')
    # items: DS item records -> DI<rdff>.ITM + DIB<bmp>.BAM icons (+ dsitems.2da)
    itms, nicons = items.convert(g, recs, bino, strref, report=os.path.join(src, 'todo', 'item_icons.json'))
    print(f'  {len(itms)} items ({len(recs) - len(itms)} scenery records skipped), {nicons} icons')
    buildslots.phase('rules')
    # DS1 races, classes and ability rules as BG2-style chargen tables
    print(f"  {len(rules.write(bino, strref, game_file(DS1_DATA, 'DSUN.EXE')))} rule tables")
    strref.write(os.path.join(src, 'bin', 'dialog.tlk'))
    open(os.path.join(src, AVATAR_ROWS), 'w', encoding='utf-8', newline='\n').write('\n'.join(avatars) + '\n')
    # start: DS1 new game is region 42 at (488, 152) original px (yuan-ti dsun-exe-reference: DS:117E/1180), in the pen
    start, (ex, ey) = conv[0]
    if regions[0] == START_REGION:
        ex, ey = to_area(areas[START_REGION], *START_PX)
    with open(os.path.join(src, 'game.yaml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# new game start (Stage A)\nstart_area: {json.dumps(start)}\nstart_pos: {json.dumps([int(ex), int(ey)])}\n')
    print(f'  {len(areas)} areas, {len(ab.done)} actor types, {n_exits} exits')
    buildslots.phase('swap')
    with buildlock.stage_a(WORK):                         # a worktree seed never copies a half-swapped Stage A
        buildstamp.clear(buildstamp.STAMP_A)              # a failed swap leaves no stamp
        swap_dir(src, SRCDIR)
        buildstamp.write_a(SOURCES, translation=dialogcache.label(), partial=partial)
    buildslots.stage_done()
    print('extracted', SRCDIR)


NEW_GAME_DECREE = 'DS1DECREE'                           # global: the new-game decree has been shown
NEW_GAME_MUSIC = 'DS1STARTMUS'                          # global: the area's song restarted after the decree


def new_game_decree(src, area):
    """Prepend to the start area's script: King Tectuktitlay's decree (TextScreen DSDECREE: the movie
    acf2mve.ds1 writes, played by TextScreen.py, which minds SkipIntroVideos; ds1-intro-playback), once. The original
    shows it after START GAME, before the arena. TextScreen pauses the game, so the block stops the script (no
    Continue); the rest of the script runs once the movie has ended.
    Then the area's day song once (ds2-new-game-start-music): GemRB 0.9.5's movie player ends the music
    (MUSImporter::HardEnd clears PLName) and restarts it with Start(), which then looks for '<file>' under an empty
    PLName, finds nothing and stays silent, so the arena was silent after the decree."""
    path = os.path.join(src, 'baf', area.name + '.baf')
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    block = (f'// DS1 new game: the decree once (ds1-decree-scroll)\nIF\n'
             f'  Global("{NEW_GAME_DECREE}","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
             f'    SetGlobal("{NEW_GAME_DECREE}","GLOBAL",1)\n    TextScreen("{acf2mve.DECREE}")\nEND\n\n')
    if area.songs and area.songs[0]:
        block += (f'// DS1 new game: the area\'s song again after the decree movie (ds2-new-game-start-music)\nIF\n'
                  f'  Global("{NEW_GAME_MUSIC}","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
                  f'    SetGlobal("{NEW_GAME_MUSIC}","GLOBAL",1)\n    PlaySong({area.songs[0]})\n    Continue()\nEND\n\n')
    open(path, 'w', encoding='utf-8', newline='\n').write(block + old)
    area.script = area.name


def unplaced_talk_dialogs(ctx, areas):
    """{oid: dialog} for objects a region's MAS gives a talk handler (CREATE_TALKTO_TRIGGER) but no region places:
    a script creates them (CLONE/TRANSFORM -> CreateCreature D1C<oid>), so no ARE actor carries the dialog and the
    CRE's dialog field does (actors.ActorBuilder.build; GemRB keeps it, an empty ARE/creation dialog does not
    clear it). Left out: objects placed in some region (their placed copies there would get a talk DS does not
    give) and objects whose handlers name more than one dialog (task gap-talk-trigger-unplaced); their
    copies' own scripts set those (bafbuild.copy_talks)."""
    placed = {act['oid'] for a in areas.values() for act in a.actors if 'oid' in act}
    placed |= getattr(ctx, 'outside_actors', frozenset())      # a partial Stage A: placed in regions not built
    found = {}
    for rid in areas:
        for oid, ch, off in driver.talk_triggers(ctx.g, rid):
            if oid not in placed:
                found.setdefault(oid, set()).add(ctx.request_dialog(ch, off))   # built by translate_regions
    return {oid: next(iter(ds)) for oid, ds in found.items() if len(ds) == 1}


def translate_game(g, areas, ab, src, bino, recs, audio, records=RECORDS, item_types=None, sound_prefix='D1S',
                   pic_prefix='D1P', journal_entries=journal.ENTRIES, game='ds1', serial=False, small_pool=False,
                   every=None, prior=None, art=None):
    """Stage A for both games (build_ds2.extract too): exits, the translator's dialogs, scripts, stores, journal and
    strings.tra, and what they add to the areas and binaries, up to the hidden cell doors. audio: (sound ids, music
    sections, region tracks); records: the game's RECORDS folder; item_types: items.base_types (DS1: GPLDATA);
    sound_prefix: the BVOC WAV names (music.sound_effects); pic_prefix: the portrait BMPs; journal_entries: in
    journal.ENTRIES' form; game: 'ds1' or 'ds2' (enums that differ, e.g. actions.allegiance_ea).
    serial: no pool (a DS1 partial); small_pool: a pool capped at STAGE_B_WORKERS that still takes a Stage A slot
    and COMMIT_RESERVE_GB (a DS2 partial takes 6-17 min, so running unslotted piled onto the 3 local Stage A slots
    and starved commit memory under 18 concurrent workers).
    every: all regions of a full Stage A, in its order (default: `areas`, a full build); a partial one (areas is
    fewer) still gets what the others add to its areas: their exits' entrances here, and the facts in `prior`'s
    crossregion file (the Stage A it replaces): creatures, actors, info-point hosts, cell doors and strings.tra ids.
    art: waits for the UI art (sidejob), whose portraits the last phases look for.
    -> (ctx, number of exits)"""
    buildslots.phase('exits')
    # exits: travel regions + destination entrances (approximation, see exits.py)
    S = rgn2area.SCALE

    to_area = rgn2area.to_area
    every = list(areas) if every is None else every
    partial = set(areas) != set(every)
    facts = crossregion.load(prior) if partial and prior else None
    if partial:
        print(f'  partial Stage A: cross-region facts from {prior}' if facts else
              f'  partial Stage A: no {crossregion.NAME} in {prior} (no full Stage A behind it): other regions\' '
              f'creatures, handlers, cell doors and strings.tra ids are left out (build `--full` for them)')
    n_exits = 0
    tag = next(iter(areas.values())).name[:2]                  # D1 / D2 (rgn2area.area_name)
    for r in every:                                            # the full build's order, so entrances keep theirs
        a = areas.get(r)
        for i, ((bx, by, bw, bh), dr, tx, ty, handler) in enumerate(exits.region_exits(g.gpldata, r)):
            if dr not in every or (a is None and dr not in areas):
                continue
            d = areas.get(dr)                                  # None: a region this partial build leaves out
            ent = f'E{tx:03d}_{ty:03d}'
            if d is not None and ent not in [e[0] for e in d.entrances]:
                d.entrances.append((ent,) + to_area(d, tx * 16 + 8, ty * 16 + 8) + (0,))
            if a is None:
                continue
            # clamped into the crop (original px); a box outside it clamps to a line on its edge, and GemRB
            # asserts on an empty bounding box (Polygon.cpp), so keep at least one DS cell of it inside the area
            lo, hi = list(a.crop[:2]), list(a.crop[2:])
            p0 = [min(max(v, lo[k]), hi[k] - 1) for k, v in enumerate((bx * 16, by * 16))]
            p1 = [min(max(v, lo[k]), hi[k] - 1) for k, v in enumerate(((bx + bw) * 16, (by + bh) * 16))]
            for k in (0, 1):
                if p1[k] - p0[k] < 16:
                    if p0[k] + 16 <= hi[k]:
                        p1[k] = p0[k] + 16
                    else:
                        p0[k] = max(lo[k], p1[k] - 16)
            a.regions.append({'name': f'Exit{i}', 'type': 2, 'cursor': 30,
                              'poly': areaproj.of(a).rect_to_poly(p0[0], p0[1], p1[0], p1[1]),
                              'dest_area': rgn2area.area_name(tag, dr), 'dest_entrance': ent,
                              'handler': handler, 'cells': (bx, by, bw, bh)})   # bafbuild scripts it (and pops both)
            n_exits += 1
    buildslots.phase('dialogs')
    # dialogs: GPL talk handlers -> <src>/dlg/*.d, text/strings.tra, todo/
    sys.setrecursionlimit(20000)
    actor_facts = crossregion.collect_actors(areas) if not partial else None
    tra = dsrc.TraTable.read(os.path.join(prior, 'text', 'strings.tra')) if facts else None   # main's @ids first
    ctx = driver.Ctx(g.gpldata, areas, S, tra=tra, audio=audio, records=records, item_types=item_types,
                     sound_prefix=sound_prefix, game=game)
    ctx.scenery_actors = frozenset(ab.invisible)           # doors and toggled scenery: only the party attacks them
    if facts:
        crossregion.preload(ctx, facts, set(areas))
        driver.C.MULTI_COPY |= {int(o) for o in facts.get('instances', {})}   # as in the full build
        ctx.multi_copy = frozenset(driver.C.MULTI_COPY)        # a Ctx field, so in the script cache's key (scriptcache)
    if prior and game == 'ds2' and os.environ.get('DS_DLG_CACHE') != '0':
        ctx.partial_stage = partial
    wargs = None if serial else driver._worker_args(ctx)   # the workers' start state, as when the pool opened here
    with LazyPool(f'{game} Stage A' + (' (partial)' if small_pool else ''),
                  lambda n: driver.open_pool(ctx, n, wargs),
                  serial=serial, slot=True, max_workers=STAGE_B_WORKERS if small_pool else None) as pool:
        ctx._pool = pool
        try:
            assign, tstats, reasons = driver.translate_regions(ctx, list(areas), src)
            print(f'  dialogs: {dict(tstats)}')
            ctx.talk_cre = ab.dialogs = unplaced_talk_dialogs(ctx, areas)
            print(f'  {len(ab.dialogs)} script-created creatures get their talk dialog in the CRE: '
                  f'{dict(sorted(ab.dialogs.items()))}')
            buildslots.phase('scripts')
            # scripts: MAS region init -> <src>/baf/<AREA>.baf, move-trigger handlers -> <AREA><nn>.baf (+ ARE regions)
            # {oid: creature script}; a partial Stage A replays an earlier run on the same input (scriptcache). DS2's
            # DS_DLG_CACHE=0 turns that off too (partial_stage unset); DS1 never sets partial_stage: its dialogs are
            # translated, not reused.
            replay = partial and (game == 'ds1' or getattr(ctx, 'partial_stage', None) is True)
            obj_scripts = scriptcache.translate_inits(ctx, list(areas), src, partial=replay)
            if ctx.dialog_cache:
                print(f'  {ctx.dialog_cache.summary()}')
            nch, nw, in_cre = bafbuild.write_usewith_dialogs(ctx, src, assign)        # USEWITH -> item replies
            twice = bafbuild.replace_usewith(ctx, src)
            if twice:
                print(f'  USEWITH: pairs with several handlers, the last one registered counts: {twice}')
            ab.dialogs = {**ab.dialogs, **in_cre}                 # objects only scripts create: no ARE actor has it
            print(f'  USEWITH: item root added to {nch} creature dialogs, {nw} item dialogs written, '
                  f'{len(in_cre)} in the CRE of a script-created object: {in_cre}')
            print(f'  inventory use: {bafbuild.write_item_uses(ctx, bino)} items get a [Use] button (itemdial.2da)')
            buildslots.phase('script-creatures')
            # creatures that scripts create (CLONE/TRANSFORM) but no region places
            missing = []
            # trap helpers (REQUEST 7): invisible, with their trap script and damage SPL
            trap_ids = getattr(ctx, 'traps', set())
            ab.invisible.update(trap_ids)
            obj_scripts.update(traps.write(trap_ids, recs, bino, os.path.join(src, 'baf')))
            difficulty.write(bino, os.path.join(src, 'baf'))      # to-hit SPLs, DSDIFF.baf (monster race script), difflvls.2da
            sight.write(bino)                                      # DSSIGHT0.SPL: normal sight again (DSDIFF)
            dsdeath.write(bino)                                    # DSKOW/DSKOH<n>.SPL: hits on an unconscious PC
            rearattack.write(bino)                                 # DSREAR/DSREAR0.SPL: rear-attack stand-in (DSDIFF)
            print(f'  {len(trap_ids)} trap objects: {sorted(trap_ids)}')
            print(f'  ids that scripts give to creatures (DSI<id>.SPL): '
                  f'{objid.write(bino, *(os.path.join(src, d) for d in ("baf", "dlg")))}')
            if game == 'ds2':
                print(f'  special-defense codes that scripts give: '
                      f'{defcode.write(bino, *(os.path.join(src, d) for d in ("baf", "dlg")))}')
            made_items = sorted(o for o in ctx.creatures if item_res(o) and o not in ctx.no_ojff)
            pals = spawnpal.Palettes(g, every)
            homes = pals.homes()
            hosts = {} if game == 'ds1' else None
            ctx.spawn_regions = spawnpal.spawn_regions(src, homes, hosts)
            for o, rids in (facts or {}).get('spawn_regions', {}).items():     # regions a partial leaves out
                ctx.spawn_regions.setdefault(int(o), set()).update(rids)
            for oid in sorted((ctx.creatures | timed_encounters.templates(areas)).difference(made_items)):
                try:
                    ab.build(oid, *pals.pick(oid, ctx.spawn_regions.get(oid) or homes.get(oid, ())))
                except KeyError:                   # DS2: 10 ids with no OJFF, BMP link or placement (ds2-missing-ojff)
                    missing.append(oid)
            if game == 'ds1':   # creatures the summoning scroll spells bring (spells.SUMMONED, opcode 67)
                spawnpal.ds1_tints(ctx, ab, pals, homes, hosts, obj_scripts, src)
                for oid in sorted({o for oids in spells.SUMMONED.values() for o in oids}):
                    ab.build(oid)
            else:              # DS2 summons, including charged items outside the creatures' home regions
                for oid in (spells.DS2_DUST_DEVIL, *spells.DS2_SUMMONS.values(),
                            spells.DS2_DEFAULT_SUMMON, *spells.DS2_GREATER_ELEMENTALS):
                    ab.build(oid)
            n, marks = actors.write_item_drops(ab, bino, os.path.join(src, 'baf'), made_items)
            print(f'  {n} helpers that lay a script-created item on the ground; kept as place marks: {marks}')
            print(f'  helpers that lay a random item on the ground: {actors.write_item_rolls(ab, bino, os.path.join(src, "baf"), ctx.tra.text.values())}')
            print(f'  {len(ctx.creatures) - n} script-created creatures' + (f' (no OJFF: {missing})' if missing else ''))
            # actors that GPL REQUEST 5 toggles: their toggled picture (actions.py ChangeStat)
            tog = sorted(getattr(ctx, 'toggle_actors', ()))
            print(f'  {sum(ab.build_toggled(o) for o in tog)} of {len(tog)} toggled actors with a second animation')
            if ab.pal_clash:
                print(f'  {len(ab.pal_clash)} sprites placed in regions with different palettes or cycling ranges keep the first region\'s')
            print(f'  {ab.pc_figures()} party figures (pregens.py and chargen pick one by race and sex)')
            buildslots.phase('stores-journal')
            # stuck doors (written locked): DS says THE DOOR WON'T OPEN when used (6BB8:0B56), not GemRB's "locked"
            for a in areas.values():
                for d in a.doors:
                    if d['flags'] & F.DOOR_LOCKED:
                        d['flags'] |= F.DOOR_LOCKEDINFOTEXT
                        d['locked_str'] = ctx.string_ref("The door won't open.")     # '@id' in the area source
            stores.add_carried(ctx, {o: [items.itm_name(i['rdff_id']) for i in ab.monsters.get(o, {}).get('carried', [])
                                         if i['rdff_id'] in ab.items] for o in ctx.stores})
            print(f'  {stores.write_sources(ctx, ab.names, src)} merchant stores')
            ab.name_source(ctx.tra, os.path.join(src, 'creatures', 'names.yaml'))   # CRE names -> @ids
            # global script: a rest moves the DS clock timers on by 8 DS hours, not GemRB's 1; quest flags add
            # the hits on unconscious PCs (dsdeath.down_blocks) and journal entries (translate/journal.py; its texts go into strings.tra, so before the write)
            if game == 'ds2':
                import dscombat
                shell = ''.join(dscombat.shell_blocks(f'Player{n}') for n in range(1, 7))
            shifts = bafbuild.rest_baf(ctx, src, '\n'.join(
                [dsdeath.down_blocks(), missilerange.blocks(), journal.blocks(ctx, journal_entries), bafbuild.attack_dialog_block(),
                 actions.award_blocks()] + ([shell] if game == 'ds2' else [])))
            print(f'  {bafbuild.REST_SCRIPT}.baf: rest shifts {shifts} DS clock timers, {len(journal_entries)} journal entries')
            ctx.tra.write(os.path.join(src, 'text', 'strings.tra'))      # after every Stage A translator
            buildslots.phase('instances')
            # name-wide actions: repeat actions on DS<oid> for each placement of a multiply placed object
            counts = actors.instance_counts(areas.values())
            if facts:                   # a partial Stage A: the name-wide count spans the regions it leaves out
                for o, k in facts.get('instances', {}).items():
                    counts[int(o)] = max(counts.get(int(o), 0), k)
            for new, old in renamed_copies().items():     # the copies of `old` answer to `new` later on
                if old in counts:
                    counts[new] = counts[old]
            ctx.instance_counts, ctx.made = counts, set()
            print(f'  {len(counts)} objects placed more than once; '
                  f'{instances.expand_sources(src, counts, pool=pool.pool, areas=areas.values(), made=ctx.made)} action lines added for their other instances')
        finally:
            if ctx._ahead:                      # else leaving the pool waits for its queued jobs
                ctx._ahead.close()
            ctx._pool = None
    if art:
        buildslots.phase('ui-art')
        art()
    buildslots.phase('portraits-narrators')
    for r, a in areas.items():
        for act in a.actors:
            if act['oid'] in assign.get(r, {}):
                act['dialog'] = assign[r][act['oid']]
    # speaker portraits: the PORT id each talk dialog shows (SHOW_PIC) -> its speaker's CRE
    chosen, seen = actors.speaker_portraits(ctx.speakers, ctx.pics, ctx.root_pics)
    multi = {o: list(d) for o, d in sorted(seen.items()) if len(d) > 1}
    print(f'  {actors.set_portraits(bino, chosen, pic_prefix)} speakers got a portrait '
          f'({len(set().union(*ctx.speakers.values()))} speakers); several ids: {multi}')
    # script dialogs: a helper owner shows their DS portrait (or none: narration) instead of Player1's face
    have = {p for p in range(1, 1000) if os.path.exists(os.path.join(bino, f'{pic_prefix}{p:03d}L.bmp'))}
    starts, by_id, wrapped = bafbuild.narrator_dialogs(ctx, src, have)
    actors.write_portrait_report(os.path.join(src, 'todo', 'portraits.json'), ctx, chosen, starts)   # portrait_gaps.py
    actors.write_narrators(ab, bino, os.path.join(src, 'baf'), by_id, pic_prefix)
    print(f'  {ab.write_psi_scripts(os.path.join(src, "baf"))} psionic pool init scripts (DSPI<set><psp>)')
    print(f'  script dialogs: {len(starts)} on helper owners '
          f'({sum(0 in p for p in starts.values())} narration, {len(by_id) - (0 in by_id)} portraits); '
          f'{wrapped} owner actions kept on Player1')
    # pages with another portrait than the owner's: the transition into them switches it
    owners = {d: {o: chosen[o] if chosen.get(o) in have else 0 for o in oids} for d, oids in ctx.speakers.items()}
    owners.update({d: {('start', p): p for p in pids} for d, pids in starts.items()})
    # ... and the name printed before its text: that face's creature's, or none (task dialog-second-speaker-name)
    names = {o: ab.cre_names.get(cre_name(o)) for oids in ctx.speakers.values() for o in oids}
    faces = dlgportraits.face_names({o: p for o, p in chosen.items() if p in have}, names)
    switched, lost, pids = dlgportraits.apply(src, ctx.tra, ctx.pics, owners, set(ctx.speakers), have, names, faces)
    ctx.tra.write(os.path.join(src, 'text', 'strings.tra'))      # a page written as literal text gets its @id
    dlgportraits.write_spells(bino, pids, pic_prefix)
    print(f'  {sum(switched.values())} portrait changes in {len(switched)} dialogs, {len(pids)} portraits'
          + (f'; ends that keep the last one (owners with different portraits): {lost}' if lost else ''))
    # every .baf compiles in Stage B (baf.compile_dir raises otherwise): <AREA>.baf is the area script
    scripts = {os.path.splitext(f)[0].upper() for f in os.listdir(os.path.join(src, 'baf')) if f.lower().endswith('.baf')}
    for a in areas.values():
        if a.name.upper() in scripts:
            a.script = a.name
    buildslots.phase('effects-doors')
    # one-shot visual effects that scripts place (REQUEST 17 PLACE_OBJECT)
    effects = sorted(getattr(ctx, 'effects', ()))
    no_art = [o for o in effects if o not in g.objex.types.get('OJFF', {})]   # DS2 3454, 6748, 8009 (ds2-missing-ojff)
    for oid in effects:
        if oid not in no_art:
            with open(os.path.join(bino, effect_name(oid) + '.BAM'), 'wb') as f:
                f.write(sprites.effect_bam(g.objex, oid, g.world_pal))
    print(f'  {len(effects) - len(no_art)} placed effects' + (f' (no OJFF: {no_art})' if no_art else ''))
    # DS2 scripted missiles (REQUEST 46: actions.ds2_missile)
    missiles = sorted(o for o in getattr(ctx, 'missiles', ()) if o in g.objex.types.get('OJFF', {}))
    for oid in missiles:
        with open(os.path.join(bino, missile_name(oid) + '.BAM'), 'wb') as f:
            f.write(sprites.missile_bam(g.objex, oid, g.world_pal))
    if missiles:
        print(f'  {len(missiles)} scripted missiles')
    if game == 'ds2':          # who casts the area spells among them
        bafbuild.write_sensor_cre(bino, spells.MISSILE_CASTER_CRE, spells.MISSILE_CASTER, spells.MISSILE_CASTER, ds2=True)
        with open(os.path.join(src, 'baf', spells.MISSILE_CASTER + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(spells.MISSILE_CASTER_BAF)
    if game == 'ds1':   # DS1 spell hit visuals (spells.HIT_FX; the SPLs play them with opcode 215)
        for name, oid, _ in spells.DS1_FLIGHT.values():
            with open(os.path.join(bino, name + '.BAM'), 'wb') as f:
                f.write(sprites.spell_flight_bam(g.objex, oid, g.world_pal))
        for oid, _ in spells.DS1_CAST.values():
            with open(os.path.join(bino, spells.hit_fx_name(oid) + '.BAM'), 'wb') as f:
                f.write(sprites.effect_bam(g.objex, oid, g.world_pal))
        for oid in sorted({o for o, _ in spells.HIT_FX.values() if o is not None}):
            with open(os.path.join(bino, spells.hit_fx_name(oid) + '.BAM'), 'wb') as f:
                f.write(sprites.effect_bam(g.objex, oid, g.world_pal, min_frames=spells.FX_FRAMES))
    # object-trigger dispatch scripts -> the CRE's override script slot (0x248)
    nset = nfar = nround = 0
    for oid, sname in obj_scripts.items():
        if sname.upper() not in scripts:
            continue
        p = os.path.join(bino, cre_name(oid) + '.CRE')
        if os.path.exists(p):
            b = bytearray(open(p, 'rb').read())
            b[0x248:0x250] = sname.upper().encode('ascii').ljust(8, b'\0')
            with open(os.path.join(src, 'baf', sname + '.baf'), encoding='utf-8') as f:
                script = f.read().splitlines()
            far = sight.visual_range(script)
            if far:                            # its script looks further than a GemRB creature sees
                b = sight.widen(b, far); nfar += 1
            if walkers.walks_round(script, oid) or walkers.walks_schedule(script, oid) or \
                    walkers.walks_after_talk(getattr(ctx, 'dialog_walks', {}).get(oid, ())):
                b = walkers.let_bump(b); nround += 1
            open(p, 'wb').write(b); nset += 1
    print(f'  {nset}/{len(obj_scripts)} creatures got their trigger-dispatch script, {nfar} of them a longer sight, '
          f'{nround} walk a round, a schedule or after a talk and may push past others; '
          f'script dialogs: {dict(getattr(ctx, "script_dialog_stats", {}))}')
    if ctx.no_pics:
        print(f'  {len(ctx.no_pics)} dialogs too big with portrait actions, built without them (DS shows '
              f'one face throughout): {" ".join(sorted(ctx.no_pics))}')
    # hidden cell doors for BLOCK/UNBLOCK_CELL (and paired SIGHT) the scripts use (edits WED and SR map)
    if partial:
        if facts:
            crossregion.add_cells(ctx, facts, set(areas))
            crossregion.write(src, facts)                      # carried forward: the next partial build reads it
    else:
        crossregion.write(src, crossregion.collect(ctx, actor_facts))
    cell_doors = getattr(ctx, 'cell_doors', {})
    cell_sights = getattr(ctx, 'cell_sights', {})
    for r in sorted(set(cell_doors) | set(cell_sights)):       # a cell in cell_sights alone: doors.SIGHT_ONLY
        rgn2area.add_cell_doors(areas[r], r, cell_doors.get(r, set()) | cell_sights.get(r, set()),
                                cell_sights.get(r, ()))
    print(f'  {sum(len(c) for c in cell_doors.values())} cell doors in {len(cell_doors)} areas')
    buildslots.phase('dialog-dedupe')
    # last: every .d and .baf is final, so identical script dialogs collapse to one file (dlgdedupe)
    print(f'  {dlgdedupe.apply(ctx, src)}')
    print(f'  {lostdialogs.report(src, ctx)}')                 # a start without its dialog does nothing in the game
    return ctx, n_exits


def _rules_data(mod):
    """rules.py's module-level data (not its functions) that another tools/ module reads as rules.<NAME>."""
    used = set()
    for root, _, files in os.walk(os.path.dirname(os.path.abspath(__file__))):
        for f in files:
            if f.endswith('.py') and f != 'rules.py':
                used.update(re.findall(r'\brules\.([A-Za-z_]\w*)', open(os.path.join(root, f), encoding='utf-8').read()))
    return {k: v for k, v in vars(mod).items()
            if k in used and not callable(v) and not isinstance(v, types.ModuleType)}


@exclusive
def refresh_rules():
    """`build_game.py rb`: _refresh_rules under the Stage A swap lock. Returns why a full Stage A is needed instead
    (the caller then runs it: adjust-not-refuse), or None when the rule tables were refreshed."""
    with buildlock.stage_a(WORK, 'rule table refresh'):  # rewrites SRCDIR in place: no worktree seed copies it now
        return _refresh_rules()


def _refresh_rules():
    """Stage A, rule tables only (`build_game.py rb`): rerun rules.write() into SRCDIR's bin/override and
    dialog.tlk, a few seconds instead of a full Stage A. Returns why not (main then runs Stage A) unless tools/rules.py is the only
    Stage A input (buildstamp.dependencies) changed since Stage A and the rules.<NAME> data other modules read (RACES, PC_ANIM_BASE, ...) is unchanged:
    then nothing else Stage A wrote can differ. New strings are appended to the TLK, so strrefs differ from a full
    Stage A's (old ones stay, unused); the game behaves the same. Writes Stage A's stamp, so the harness sees it fresh."""
    stamp = buildstamp._read(buildstamp.STAMP_A)
    if not stamp or not os.path.isfile(os.path.join(SRCDIR, 'game.yaml')):
        return f'no stamped Stage A output in {SRCDIR}'
    changed = buildstamp.changed(stamp['files'], SOURCES['files'], paths.DS1, 'a')
    other = [p for p in changed if p != 'tools/rules.py']
    if other:
        return f'Stage A inputs changed besides rules.py: {", ".join(other)}'
    if stamp.get('demo') is not None and stamp['demo'] != SOURCES['demo']:
        return f'the GemRB demo files Stage A read differ in {GEMRB}'
    bino = os.path.join(SRCDIR, 'bin', 'override')
    exe = game_file(DS1_DATA, 'DSUN.EXE')
    if changed:
        blob = stamp['files'].get('tools/rules.py')
        old = types.ModuleType('rules_at_stage_a')
        exec(compile(buildstamp._git('cat-file', '-p', blob), 'rules.py (Stage A)', 'exec'), old.__dict__)
        was, now = _rules_data(old), _rules_data(rules)
        diff = sorted(k for k in set(was) | set(now) if was.get(k) != now.get(k))
        if diff:
            return f'rules.py changed data other modules read ({", ".join(diff)})'
        fake = {}
        gone = set(old.tables(old.read_grid(exe), lambda t: fake.setdefault(t, len(fake)))) | set(old.str_tables(exe))
        for name in gone:                                  # a table the new rules.py no longer writes
            p = os.path.join(bino, name.lower())
            if os.path.isfile(p):
                os.remove(p)
    strref = Tlk(os.path.join(SRCDIR, 'bin', 'dialog.tlk'))
    print(f"  {len(rules.write(bino, strref, exe))} rule tables")
    buildstamp.clear(buildstamp.STAMP_A)
    strref.write(os.path.join(SRCDIR, 'bin', 'dialog.tlk'))
    buildstamp.write_a(SOURCES, translation=stamp.get('translation'), partial=stamp.get('partial'))
    print('refreshed rule tables in', SRCDIR)
    return None


def swap_dir(new, dest, tries=20):
    """Replace the folder dest by new with two renames. Windows refuses to rename a folder while a file in it is
    open, so a reader that holds one for a moment gets retried; dest's previous content is removed afterwards."""
    old = dest + '.old'
    if os.path.isdir(old):
        shutil.rmtree(old, ignore_errors=True)
    for i in range(tries):
        try:
            if os.path.isdir(dest):
                os.replace(dest, old)
            break
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.5)
    os.replace(new, dest)
    shutil.rmtree(old, ignore_errors=True)


def merge_patches(lay):
    """lay.src + lay.patches (files at the same relative path replace, new files add) -> lay.merged. Returns the count.
    merged hard-links src (diskspace.link_or_copy; as a copy it took 2.8 GB per worktree for both games): Stage B only
    reads it, and a file edited there changes src too, so hand edits belong in lay.patches."""
    if os.path.isdir(lay.merged):
        shutil.rmtree(lay.merged)
    shutil.copytree(lay.src, lay.merged, copy_function=diskspace.link_or_copy)
    n = 0
    if os.path.isdir(lay.patches):
        for root, _, files in os.walk(lay.patches):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), lay.patches)
                dst = os.path.join(lay.merged, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if os.path.exists(dst):
                    os.remove(dst)                        # the link: copying over it would write into src
                shutil.copy2(os.path.join(root, f), dst); n += 1
    return n


def clear_dir(path):
    """rmtree(path), but a file another process holds open is emptied in place instead: Windows cannot delete it,
    while GemRB opens its files shared for writing, so the build can still overwrite them (a game left over from a
    killed harness.py failed the ds2-gpl245-guard-ranges gate, 2026-12-22). Returns the files kept; each must be
    rewritten by the build, or it stays empty."""
    kept = []

    def failed(func, name, err):
        if func is os.rmdir and any(k.startswith(os.path.join(name, '')) for k in kept):
            return                                        # not empty: it keeps such a file
        if not isinstance(err, PermissionError) or not os.path.isfile(name) or os.stat(name).st_nlink > 1:
            raise err                                     # a hard link's data belongs to another folder too
        open(name, 'wb').close()
        kept.append(name)
    shutil.rmtree(path, onexc=failed)
    return kept


@exclusive
def compile_game(lay=paths.DS1):
    """Stage B: lay.src + lay.patches + port content -> the game in OUT (no game files read)."""
    if not os.path.isfile(os.path.join(lay.src, 'game.yaml')):
        sys.exit(f'{lay.src} has no game.yaml: run Stage A (install.py, or build_game.py a) first')
    diskspace.before_build(lay, 'b')                      # before anything of the previous game goes
    buildslots.stage_start(lay.name, 'B', 'merge')
    buildstamp.clear(lay.stamp_b)                         # a failed Stage B leaves no stamp
    print(f'  {merge_patches(lay)} patch files from {lay.patches}')
    buildslots.phase('assets')
    src = lay.merged
    held = []
    if os.path.isdir(lay.game):
        for d in ('override', 'music', 'movies', 'sounds', 'data'):
            if os.path.isdir(os.path.join(lay.game, d)):
                held += clear_dir(os.path.join(lay.game, d))
    if held:
        print(f'  note: held open by another process, rewritten in place: {", ".join(map(os.path.basename, held))}')
    os.makedirs(lay.ovr, exist_ok=True)
    # DS_CASE_CHECK=1: count every file name cased otherwise than on disk (fails on Linux only; casecheck.py)
    import casecheck                                      # here, not at the top: a Stage B module only
    written = [os.path.join(WORK, lay.name), lay.game, lay.gui]
    check = (casecheck.ENABLED and (written + [GEMRB_DATA, SRC], os.path.join(paths.OUT, f'case-check-{lay.name}.log')))
    pool_init = {}
    if check:
        if os.path.isfile(check[1]):
            os.remove(check[1])
        casecheck.install(*check)
        pool_init = dict(initializer=casecheck.install, initargs=check)
    open(os.path.join(lay.game, 'chitin.key'), 'wb').write(empty_key())
    # 1. demo placeholder assets, then the Stage A binaries
    for f in os.listdir(os.path.join(DEMO, 'override')):
        if f.lower().startswith(DEMO_SKIP) or os.path.isdir(os.path.join(DEMO, 'override', f)):
            continue
        shutil.copy2(os.path.join(DEMO, 'override', f), os.path.join(lay.ovr, f))
    if lay.name in ('ds1', 'ds2'):
        # Match shared/sndchann.2da for GPL PlaySound (CHARACT0), opcode 174
        # and DS1 projectile sounds. Missing rows stay silent even at SFX 100.
        channel_path = os.path.join(lay.ovr, 'sndchann.2da')
        with open(channel_path, encoding='ascii') as channels:
            rows = channels.read().split('#', 1)[0].rstrip()
        with open(channel_path, 'w', encoding='ascii', newline='\r\n') as channels:
            channels.write(rows + '\nCHARACT0    100\nHITS        100\n')
            if lay.name == 'ds1':
                channels.write('MISSILE     100\n')
    # sounds only: the demo's music is its own (released GemRB ships demo/music/theme/themea.ogg, which GemRB
    # plays ahead of our THEME/THEMEA.wav: the main menu got the demo's theme, user report 2026-12-10); the
    # port writes every playlist it uses (audio stage)
    if os.path.isdir(os.path.join(DEMO, 'sounds')):
        shutil.copytree(os.path.join(DEMO, 'sounds'), os.path.join(lay.game, 'sounds'), dirs_exist_ok=True)
    # GemRB's shared defaults.ini sets Difficulty Level = 3 (slider 0-4 -> difflvls.2da EASY..INSANE), which the
    # port maps to DS Hard (tools/difficulty.py). A new game starts at slider 2 = CORE = DS Balanced (user,
    # difficulty-default-level); DSCharGenRules.PatchSetupHP keeps the PC HP rolls that SetupHP gives only at >= 3.
    # Suppress Extra Difficulty Damage stays off, so the port's DMG row (+25 % Hard, +50 % Hideous) applies.
    # GemRB looks the key up in its defaults.ini section, [Game Options].
    ini = open(os.path.join(DEMO, 'gem-demo.ini'), encoding='utf-8').read()
    assert '[Game Options]\n' in ini, 'gem-demo.ini has no [Game Options] section'
    # Infravision (group infravision, the options panel's row): defaults.ini says 1, the port starts with 0, so the
    # red night view needs every selected character to have it (user, options-group-infravision).
    ini = ini.replace('[Game Options]\n', '[Game Options]\nDifficulty Level = 2\nInfravision = 0\n', 1)
    # The GUIEnhancements game variable (the GUIScripts' and DialogHandler's) comes from this ini, else from
    # defaults.ini's [Program Options] 63; the cfg key of that name only sets the engine's own copy, which
    # SDL20Video reads for bit 8 (write_cfgs). 63 plus 128: dialog replies already picked are dimmed by
    # colors.2da's TA_LB_SPOKEN tint (gemrb/gemrb#2675; a GemRB without it ignores the bit).
    assert '[Program Options]\n' in ini, 'gem-demo.ini has no [Program Options] section'
    ini = ini.replace('[Program Options]\n', '[Program Options]\nGUIEnhancements = 191\n', 1)
    open(os.path.join(lay.game, 'darksun.ini'), 'w', encoding='utf-8', newline='\r\n').write(ini)
    bino = os.path.join(src, 'bin', 'override')
    for f in os.listdir(bino):
        shutil.copy2(os.path.join(bino, f), os.path.join(lay.ovr, f))
    # without '#' comment lines, which GemRB skips too (master's avatars.2da has one): rows are parsed and counted
    demo_rows = lambda f: [r for r in open(os.path.join(DEMO, 'override', f), encoding='utf-8').read().rstrip('\n').split('\n')
                           if not r.startswith('#')]
    open(os.path.join(lay.ovr, 'avatars.2da'), 'w', encoding='utf-8', newline='\r\n').write(
        '\n'.join(demo_rows('avatars.2da') + open(os.path.join(src, AVATAR_ROWS), encoding='utf-8').read().split('\n')).rstrip('\n') + '\n')
    rendered = sprite3d.add_to_game(lay.ovr)              # rendered animations whose BAMs exist (gemrb/sprite3d.json)
    # a rendered figure with a "pc" race replaces that race's DS party figure (chargen tables, pregens below)
    pc_figures = sprite3d.apply_pc_figures(lay.ovr, rendered)
    # moverate.2da: an animation it does not list moves at its walk cycle's frame count (Actor::SetAnimationID),
    # 4 for the DS figures; the PCs keep the demo PC animation's 9 (CHMB1 walks 9 frames). The rendered figures
    # walk at the PCs' rate too, whatever their walk's frame count (render_sprites.py seq_walk is keyed to it)
    moverate = demo_rows('moverate.2da')
    n = len(moverate) - 3
    rows = [(rules.PC_ANIM_BASE + k, f'pc_figure_{k}') for k in range(sprites.PC_FIGURES)]
    rows += [(e['anim'], f"sprite3d_{e['prefix'].lower()}") for e in rendered]
    moverate += [f'{n + k + 1:<4}0x{anim:04x}    {actors.PC_SPEED:<13}{name}' for k, (anim, name) in enumerate(rows)]
    open(os.path.join(lay.ovr, 'moverate.2da'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(moverate) + '\n')
    # stances.2da: jog (Always Run, RunToPoint) gives the RUN stance (15 = IE_ANI_HIDE), which none of our animation
    # types has a cycle for: TYPE 21 (AddTwoFiles5Suffix) falls to the 1-frame head-turn cycles 18-26, TYPE 6
    # (AddMHRSuffix) to the bare-prefix stand BAM, so a jogging figure glided. Running is no faster than walking in
    # 0.9.5 (only the ini-based games have a RunScale), so every animation we add shows its walk cycle for RUN
    # (CharAnimations::MaybeOverrideStance; task walk-animation-glides). The DS party figures have jog cycles of
    # their own (FIGURE_STANCES; task jog-ds-figure-cadence), the rendered figures a run (sprite3d.STANCE_ROWS;
    # task sprite3d-run-cycle)
    ours = sorted({int(r.split()[0], 16) for r in open(os.path.join(lay.ovr, 'avatars.2da'), encoding='utf-8').read().split('\n')[3:]
                   if r.strip()} - {int(r.split()[0], 16) for r in demo_rows('avatars.2da')[3:] if r.strip()})
    stances = demo_rows('stances.2da')
    figures = range(rules.PC_ANIM_BASE, rules.PC_ANIM_BASE + sprites.PC_FIGURES)
    own = {**dict.fromkeys(figures, FIGURE_STANCES), **{e['anim']: sprite3d.STANCE_ROWS for e in rendered}}
    stances += [f'0x{anim:04x}     {a:<10} {b}' for anim in ours
                for a, b in own.get(anim, ((RUN_STANCE, WALK_STANCE),))]
    open(os.path.join(lay.ovr, 'stances.2da'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(stances) + '\n')
    for d in ('music', 'movies'):                         # playlists (.mus + audio); DS2's FLI cinematics (.mve)
        if os.path.isdir(os.path.join(src, 'bin', d)):
            shutil.copytree(os.path.join(src, 'bin', d), os.path.join(lay.game, d), dirs_exist_ok=True)
    strref = Tlk(os.path.join(src, 'bin', 'dialog.tlk'))
    # GUIWORLD labels the dialog end/continue button with 9371/9372 (66/67 only in the GemRB demo): those two
    # strrefs are reserved for the demo's texts and every string Stage B adds skips them (Tlk.reserved). DS2's
    # TLK passes 9372; copying the labels in after the strings were added overwrote two DS2 dialog strings
    # (G3300001 showed "Continue" and "End dialog"; found by tools/roundtrip.py, 2026-12-08).
    assert len(strref.strings) <= 9371, f'{len(strref.strings)} strings in bin/dialog.tlk reach 9371/9372'
    strref.reserved = {9371: strref.strings[67], 9372: strref.strings[66]}
    buildslots.phase('dialogs')
    with build_pool(f'{lay.name} Stage B', lambda n: ProcessPoolExecutor(max_workers=n, **pool_init),
                    slot=False, max_workers=STAGE_B_WORKERS) as pool:
        # 2. dialogs: .d -> DLG (+ strings appended to the TLK)
        names = (dsrc.compile_dir(src, lay.ovr, strref, F.write_dlg, trace=TRACE, pool=pool)
                 if os.path.isdir(os.path.join(src, 'dlg')) else [])   # DS2: no dialogs until ds2-build-translator
        print(f'  compiled {len(names)} dialogs from {src}' + (' (with path tracing)' if TRACE else ''))
        buildslots.phase('scripts')
        # BAF -> BCS (@ids -> strrefs through strings.tra); <AREA>.BCS is the area script
        tra = dsrc.TraTable.read(os.path.join(src, 'text', 'strings.tra'))

        def tra_ref(i):                                        # @id -> TLK strref
            return strref(tra.text[i])
        known = {i: strref.ref[t] for i, t in tra.text.items() if t in strref.ref}
        scripts = set(baf.compile_dir(os.path.join(src, 'baf'), lay.ovr, strref=tra_ref, pool=pool, known_strrefs=known)
                      if os.path.isdir(os.path.join(src, 'baf')) else [])
        print(f'  compiled {len(scripts)} scripts (area + region) from {os.path.join(src, "baf")}')
        print(f"  {actors.set_names(os.path.join(src, 'creatures', 'names.yaml'), lay.ovr, tra_ref)} CRE names")
        # hand-written scripts (generic creature AI: DSCOMBAT, generated by tools/dscombat.py)
        # DS2 compiles gemrb/baf_ds2 over it (its own DSCOMBAT: DS2 spell ids and weights; ds2-dscombat)
        import dscombat
        sgame = 'ds2' if lay.name == 'ds2' else 'ds1'
        timed_encounters.copies(sgame, lay.ovr, strref)
        if sgame == 'ds1':
            # REQUEST 14 only. Copy after script and name resolution so the fighters
            # keep their AI, inventory and death variables, including both sligs.
            for oid, ref in actions.BOUT_CRE.items():
                source = os.path.join(lay.ovr, cre_name(oid) + '.CRE')
                if os.path.exists(source):  # partial builds can omit the arena
                    with open(source, 'rb') as f:
                        fighter = bytearray(f.read())
                    fighter[0x10] |= 0x02  # MC_REMOVE_CORPSE
                    with open(os.path.join(lay.ovr, ref + '.CRE'), 'wb') as f:
                        f.write(fighter)
        assert open(dscombat.out_path(sgame), encoding='utf-8').read() == dscombat.baf(sgame), \
            'DSCOMBAT.baf is stale: run tools/dscombat.py'
        baf.compile_dir(os.path.join(SRC, 'baf'), lay.ovr)
        if sgame == 'ds2':
            baf.compile_dir(os.path.dirname(dscombat.OUT_DS2), lay.ovr)
        buildslots.phase('areas')
        asrc = os.path.join(src, 'areas')
        anames = areasrc.compile_dir(asrc, lay.ovr, tra_ref, pool=pool)
        iso_areas = sorted(a for a in anames if areaproj.is_iso(a))
        if iso_areas:
            blocks = baf.Compiler().compile(dscombat.baf(sgame, iso_areas), 'DSCOMBAT')
            text = baf.write_bcs(blocks)
            assert baf.same(blocks, baf.read_bcs(text))
            with open(os.path.join(lay.ovr, 'DSCOMBAT.BCS'), 'w', encoding='latin-1', newline='\n') as f:
                f.write(text)
        print(f'  compiled {len(anames)} areas from {asrc}')
        if BIFC:
            buildslots.phase('area-art-pack')
            print(f'  packed area art into {pack_area_art(anames, lay, pool=pool)} BIFC archives')
    buildslots.phase('stores-pregens-spells')
    print(f"  compiled {len(storesrc.compile_dir(os.path.join(src, 'stores'), lay.ovr, tra_ref))} stores")
    # pre-generated parties, checked against the rule tables now in lay.ovr: DS1's (gemrb/pregens/parties.txt) or
    # DS2's roster from its shipped CHARSAVE.GFF at DS2's levels (parties_ds2.txt)
    protagon = open(os.path.join(DEMO, 'override', 'protagon.cre'), 'rb').read()
    pfile = 'parties_ds2.txt' if lay.name == 'ds2' else 'parties.txt'
    game = 'ds2' if lay.name == 'ds2' else 'ds1'   # the psionic SPLs use this game's projectl.ids
    print(f"  {pregens.compile(os.path.join(SRC, 'pregens', pfile), lay.ovr, protagon, strref, game, pc_figures)} pregens")
    # the spells the creature spell sets list (DSSP<SPIN id>.SPL; .okf/gameplay/creature-spell-sets.md), each game
    # its own: SPIN ids differ (DS1 Ice Storm 46 is DS2 44)
    print(f"  {spells.write(lay.ovr, strref, game)} {game.upper()} creature spells")
    actions.write_xplist(lay.ovr, game)
    if game == 'ds2':
        write_counts(lay.ovr)
    if game == 'ds2':   # the special-attack codes' powers (DSMN<id>.SPL; spells.MONS)
        print(f"  {spells.write_mons(lay.ovr, strref)} DS2 monster powers")
    print(f"  {spells.write_splspec(lay.ovr)} splspec.2da rows")   # after the last SPL
    # GemRB's message lines, and the Rest button's refusal (MAYNOTREST: without a row value GemRB falls back to BG's
    # strref 10309, past our TLK's end; rest-fire-rings-healing)
    feedback = feedback_refs(strref, 'ds2' if lay.name == 'ds2' else 'ds1')
    # the [Use] button label of items with a USE handler (bafbuild.write_item_uses, Stage A's itemdial.2da)
    p = os.path.join(lay.ovr, 'itemdial.2da')
    if os.path.isfile(p):
        text = open(p, encoding='utf-8').read().replace(bafbuild.ITEM_USE_LABEL, str(strref('Use')))
        open(p, 'w', encoding='utf-8', newline='\n').write(text)
    # GemRB does not bounds-check strrefs: the demo UI asks for 9371, which past the end reads string text as an
    # entry header ("Invalid seek position" errors). A TLK short of it (DS1) is padded with empty entries.
    strref.pad_reserved(9400)
    strref.write(os.path.join(lay.game, 'dialog.tlk'))         # after all strings were added
    print(f'  dialog.tlk: {len(strref.strings)} strings')
    buildslots.phase('start-gui-cfg')
    # 3. start position + base GAM (demo's, with the area fields pointed at the start area)
    game = read_kv(os.path.join(src, 'game.yaml'))
    start, (ex, ey) = game['start_area'], game['start_pos']
    slots = start_slots(os.path.join(asrc, start + '_sr.png'), ex, ey)
    rows = ['2DA V1.0', '0', ' ' * 20 + ''.join(f'{i:<8}' for i in range(1, 7)),
            'START_XPOS'.ljust(20) + ''.join(f'{x:<8}' for x, _ in slots),
            'START_YPOS'.ljust(20) + ''.join(f'{y:<8}' for _, y in slots),
            'START_ROT'.ljust(20) + ''.join(f'{0:<8}' for _ in slots)]
    open(os.path.join(lay.ovr, 'startpos.2da'), 'w', encoding='utf-8', newline='\r\n').write('\n'.join(rows) + '\n')
    gam = bytearray(open(os.path.join(DEMO, 'override', 'gem-demo.gam'), 'rb').read())
    for off in (0x40, 0x58):
        gam[off:off+8] = start.encode().ljust(8, b'\x00')
    if lay.name == 'ds2':                  # DS2's new game: party gold 5,000, set by DSUN.EXE's START GAME handler
        struct.pack_into('<I', gam, 0x18, DS2_START_GOLD)   # (file 0x812FF; data-formats "DS2 new-game state")
    open(os.path.join(lay.ovr, 'darksun.gam'), 'wb').write(gam)
    # 4. our hand-written override files (gemrb.ini, 2DAs, ids) win over demo copies
    so = os.path.join(SRC, 'override')
    for f in os.listdir(so):
        shutil.copy2(os.path.join(so, f), os.path.join(lay.ovr, f))
    # BTNHOR (ui_kit.py) cut to each button size, so no button loses its right and bottom edges (btnfit.py)
    print(f'  {btnfit.apply(lay.ovr)} BTNHOR sizes fitted')
    for f in ('startare.2da', 'mastarea.2da', 'strings.2da'):
        p = os.path.join(lay.ovr, f)
        text = open(p, encoding='utf-8').read().replace('@START@', start)
        if f == 'strings.2da':
            text = re.sub(r'@(\w+)@', lambda m: str(feedback[m[1]]), text)
        open(p, 'w', encoding='utf-8', newline='\r\n').write(text)
    # 5. GUIScripts, per build (GUIScriptsPath): GemRB's common modules, then darksun = demo scripts + ours.
    # Nothing is written into the GemRB folder, so two checkouts can build side by side.
    deploy_guiscripts(lay)
    # 6. launch configs
    write_cfgs(lay)
    buildslots.phase('check-anims')
    # every creature animation's stance BAMs (stock GemRB crashes on a scripted stance change without one)
    if check_anims.report(lay.game):
        sys.exit('build failed: a scripted stance change reaches a missing animation BAM (see anims: ERROR)')
    if check:
        casecheck.uninstall()
        if casecheck.report(check[1], written):
            sys.exit('build failed: a file name differs in case from the file on disk (see case:), as on Linux')
    stale = [f for f in held if os.path.isfile(f) and not os.path.getsize(f)]
    if stale:
        sys.exit(f'build failed: another process holds files this build no longer writes: {", ".join(stale)}')
    buildstamp.write_b(SOURCES, lay)                     # which sources this game was built from
    buildslots.stage_done()
    print('built', lay.game, '| start area', start, '| cfg', lay.cfg)


START_OFFS = [(0, 0), (40, 0), (-40, 0), (0, 36), (40, 36), (-40, 36)]   # party formation around the start point
START_GAP = 32                                          # min px between two start slots (actors don't overlap)
START_ROOM = (2, 1)         # walkable cells each side (x, y) that give a slot room (a size-2 actor walks out freely)
START_CRAMPED = 96          # px a slot without that room counts as further away than it is


def start_slots(sr_png, ex, ey):
    """STARTPOS slots 1-6: each formation point (START_OFFS around ex, ey) moved to the nearest walkable search-map
    cell (SR 1 or 3, rgn2area) at least START_GAP from the slots before it. DS1 places its one party icon at
    (488, 152), which lands on blocked cells (SR 2, the pen's tunnel mouth): GemRB keeps an actor put there and it
    never moves, so stage 1 of the arena (waits until nobody is left in the pen) never advanced
    (party-member-vanishes). A cell without START_ROOM walkable cells around it counts START_CRAMPED px further:
    the walkable cells nearest DS1's point are the pen's tunnel mouth, three cells wide, where Players 2 and 3
    stood side by side under Player1 and plugged it, so Player1's first walk order found no path and often
    halted in the pen (pen-first-move-stops-short). `sr_png`: the area's _sr.png, or its search map as an
    array (area.sr, Stage A)."""
    from PIL import Image
    import numpy as np
    sr = np.array(Image.open(sr_png)) if isinstance(sr_png, str) else np.asarray(sr_png)
    walk = (sr == 1) | (sr == 3)
    rx, ry = START_ROOM
    pad = np.pad(walk, ((ry, ry), (rx, rx)))
    room = np.ones_like(walk)
    for oy in range(2 * ry + 1):
        for ox in range(2 * rx + 1):
            room &= pad[oy:oy + walk.shape[0], ox:ox + walk.shape[1]]
    cys, cxs = np.where(walk)
    cramped = np.where(room[cys, cxs], 0, START_CRAMPED)
    px, py = cxs * 16 + 8, cys * 12 + 6                 # cell centres in area px
    slots = []
    for dx, dy in START_OFFS:
        d = np.hypot(px - (ex + dx), py - (ey + dy)) + cramped
        for k in np.argsort(d, kind='stable'):
            x, y = int(px[k]), int(py[k])
            if all((x - sx) ** 2 + (y - sy) ** 2 >= START_GAP ** 2 for sx, sy in slots):
                slots.append((x, y))
                break
    return slots


def pack_area_art(names, lay, pool=None):
    """Move each area's art out of override/ into lay.game/data/<AREA>.cbf and list it in chitin.key."""
    data = os.path.join(lay.game, 'data')
    os.makedirs(data, exist_ok=True)
    jobs = [(name, lay.ovr, data, AREA_ART) for name in sorted(names)]
    results = list(pool.map(areasrc._pack_area_bifc, jobs)) if pool is not None and len(jobs) > 1 else [
        areasrc._pack_area_bifc(j) for j in jobs]
    bifs, res = [], []
    for fname, size, refs, locs in results:
        b = len(bifs)
        bifs.append(('data' + chr(92) + fname, size))   # chr(92): KEY paths use backslashes
        res += [(r, t, b, loc) for (r, t), loc in zip(refs, locs)]
    open(os.path.join(lay.game, 'chitin.key'), 'wb').write(F.write_key(bifs, res))
    return len(bifs)


@exclusive
def main(regions=None):
    diskspace.before_build(paths.DS1, 'ab')
    extract(regions)
    compile_game()


def deploy_guiscripts(lay):
    gs = os.path.join(lay.gui, 'GUIScripts')
    if os.path.isdir(gs):
        shutil.rmtree(gs)
    os.makedirs(gs)
    base = os.path.join(GEMRB_DATA, 'GUIScripts')
    for f in os.listdir(base):
        if os.path.isfile(os.path.join(base, f)):
            shutil.copy2(os.path.join(base, f), os.path.join(gs, f))
    shutil.copytree(os.path.join(base, 'demo'), os.path.join(gs, 'darksun'))
    shutil.copytree(os.path.join(SRC, 'GUIScripts', 'darksun'), os.path.join(gs, 'darksun'), dirs_exist_ok=True)


def write_cfgs(lay):
    text = ('GameType=darksun\n'
            f'GamePath={lay.game}\n'
            f'GemRBPath={paths.GEMRB_CFG_DATA}\n'      # GEMRB_DATA, or its /app path for a Flatpak GemRB
            f'GUIScriptsPath={lay.gui}\n'
            f'PluginsPath={paths.GEMRB_CFG_PLUGINS}\n'
            f'CachePath={lay.cache}\n'
            f'SavePath={lay.saves}\n'
            'Bpp=32\n'
            'MaxPartySize=4\n')   # Dark Sun's four party slots; darksun Game.py passes it to GameSetPartySize
    if lay.name == 'ds2':          # a DS2 new game can take a DS1 save's party (DSImportParty.py reads these)
        text += f'DS1GamePath={paths.DS1.game}\nDS1SavePath={paths.DS1.saves}\n'
    # Play cfg: the desktop's aspect at height 1080 (resolution.py; DS_RES=WxH overrides), started
    # fullscreen (user choice, resolution-default-user-check). The test cfg stays windowed 1280x720
    # so scenarios do not depend on the monitor and the hidden-desktop harness keeps working.
    w, h = resolution.default()
    # GUIEnhancements: GemRB's default 23 plus 8 (the area view ignores input, so stops edge
    # scrolling, while the pointer is outside the window). Not in the test cfg: the harness posts
    # clicks to the window while the real pointer may be elsewhere, and those would be ignored.
    open(lay.cfg, 'w', encoding='utf-8', newline='\r\n').write(text + f'Fullscreen=1\nWidth={w}\nHeight={h}\nGUIEnhancements=31\n'
                               + ('DebugMode=4\n' if TRACE else ''))   # 4: variable writes, for dlgtrace.py
    # SkipIntroVideos: Start.py starts a new game at once (no menu); harness scenarios without
    # menu_steps rely on it. The play cfg leaves it out so players get the start menu.
    open(lay.test_cfg, 'w', encoding='utf-8', newline='\r\n').write(text + 'Fullscreen=0\nWidth=1280\nHeight=720\nSkipIntroVideos=1\nDSAutoTest=1\n')
    os.makedirs(lay.cache, exist_ok=True)
    os.makedirs(lay.saves, exist_ok=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)   # redirected to a log: each line lands at once, so a watcher sees it
    if stage == '--selftest':
        sys.exit(selftest())
    with buildlock.held(WORK, 'build'):                   # A and B as one: no other build slips in between
        if 'a' not in stage:                              # a worktree's first b or r: main's Stage A (stageseed)
            import stageseed
            note = stageseed.ensure_seeded(paths.DS1)
            if note:
                print(note)
        if 'a' in stage and 'b' in stage:
            diskspace.before_build(paths.DS1, 'ab')       # not a Stage B refused after a long Stage A
        def stage_a():
            import partialstage                           # a worktree: the task's scenario regions, unless --full
            regions = partialstage.plan(rest, 'ds1', START_REGION)
            reason = partialstage.reason(rest, regions)
            # a free remote slot (remote-build-slots), else here
            buildslots.stage_a('ds1', regions, lambda: extract(regions, reason), reason,
                               remote=regions is None or len(regions) > SERIAL_REGIONS)
        if 'a' in stage:
            stage_a()
        if 'r' in stage:
            why = refresh_rules()
            if why:                                       # adjust-not-refuse: the full Stage A rb would have asked for
                print(f'rb: {why}: running Stage A instead', flush=True)
                stage_a()
        if 'b' in stage:
            compile_game()
