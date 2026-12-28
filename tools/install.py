r"""Install Dark Sun for GemRB from the user's own copy of the game: verify -> Stage A (extract) -> Stage B (compile).

usage: install.py [--game ds1|ds2 | --skip ds1|ds2] [--source "<game dir>"] [--gemrb "<GemRB dir>"] [--no-fetch] [--gemrb-archive FILE]
                  [--ds2 "<DS2 dir>" | --ds1 "<DS1 dir>"] [--work <dir>] [--out <dir>] [--stage all|a|b] [--res WxH]
                  [--no-verify] [--fluidsynth <fluidsynth.exe>] [--opl-music] [--[no-]shortcut]

A player runs it with no path options: the games are found (gamedirs.detect: GOG registry and default folders, then
every Steam library), GemRB is found (or fetched, once a release is new enough), the game goes to the per-user
folder (paths.user_data_dir()) and a desktop / Start-menu shortcut is made (shortcut.py). Running it again updates
the game in place; the saves (<out>/saves, saves-ds2) are kept. In a git checkout (dev) --out / --work keep their dsport/build, dsport/work
defaults and no shortcut is made unless --shortcut.
A player's install translates on every CPU thread but one, fewer when free memory is short (resources.player_workers);
$DS_JOBS sets the number of worker processes by hand.
A player sees the step, percent done and time left (installprogress.py); the build's own lines go to <out>/install.log,
which a failed install names. A git checkout prints them as they come.

(no --game) every game of GAMES that is found (gamedirs.detect, or given as --ds1 / --ds2) is built in turn, each
           into its own game folder with its own cfg, saves and shortcut; a game not found is skipped with a note,
           --skip <game> leaves a found one out, and a game that fails does not stop the next (exit 1 if any failed)
--game     build only this game. ds1: Shattered Lands, launched with <out>/darksun-ds1.cfg; ds2: Wake of the Ravager
           (build_ds2.py's Stage A, then Stage B into <out>/ds2), launched with <out>/darksun-ds2.cfg, its own
           cache-ds2, saves-ds2 and gui-ds2. Both can go into the same --work and --out.
--source   the --game install (GOG: the folder with DSUN.EXE, GPLDATA.GFF, RGN*.GFF; Steam: games\Dark Sun-ENG /
           games\Dark Sun 2 or the "Dungeons & Dragons Dark Sun Series" folder, whose GAME\DARKSUN / GAME\RAVAGER
           is used). Default: detected (gamedirs.detect); --ds2 / --ds1 too
--gemrb    a GemRB install, at least gemrb_fetch.MIN_GEMRB or a newer source build (gemrb_fetch.new_enough); nothing
           is written into it. The Windows zip folder (gemrb.exe, plugins/, GUIScripts/, demo/), a Linux prefix
           (/usr, /usr/local: bin/gemrb, lib/gemrb/plugins, share/gemrb), an unpacked Linux AppImage (the squashfs-root folder: AppRun, usr/) or the macOS
           gemrb.app (or the folder holding it); paths.gemrb_layout tells them apart.
           Default: one found by gemrb_fetch.find (an earlier fetch, Program Files, the user's folders, PATH,
           /Applications, a GemRB AppImage in ~/Applications or ~/Downloads, unpacked once), else the official release
           gemrb_fetch.RELEASE downloaded, checked against its pinned SHA-256 and unpacked into the per-user folder
           (paths.user_data_dir()/gemrb/<version>). Without a download for the platform (Intel Macs) the install
           stops and says to pass --gemrb
--no-fetch never download GemRB: without one found, say where to get it
--gemrb-archive  an already downloaded GemRB release file to unpack instead of the network (pinned hash still checked)
--ds2      with --game ds1: optional DS2 install (GOG folder, Steam games\Dark Sun 2 or the series folder): its
           portraits are offered too
--ds1      with --game ds2: optional DS1 install: its portraits are offered too (the psionic power costs are read
           from DS2's own DSUN.EXE: ds2-psionic-costs)
--work     intermediate files (default dsport/work; a release: <per-user folder>/work): <work>/extract/<game>/records (item/monster records),
           <work>/<game>/src (the plaintext sources, Stage A), <work>/<game>/merged (src + patches, Stage B)
DS2 has no music yet (ds2-music-area-wiring): --fluidsynth and --opl-music only matter for ds1.
--out      the playable game and its cfg (default dsport/build; a release: the per-user folder); launch: <gemrb binary> -c <out>/darksun-ds1.cfg
--res      play resolution (default: the desktop's aspect at height 1080, fullscreen, see tools/resolution.py)
--fluidsynth  FluidSynth to render the music with (default: on PATH, or fetched by tools/fetch_fluidsynth.py
           on Windows); its instruments are Windows' gm.dls, else the free GeneralUser GS soundfont (fetched)
--opl-music  render the music with the built-in OPL2 (AdLib) model instead (also the fallback without FluidSynth)
--stage    a: extract only; b: compile only, from the sources of an earlier Stage A in <work>/<game>/src; default both.
           Each needs the game folder (--source or detected): Stage B reads the psionic power costs from DSUN.EXE
Hand edits go in dsport/patches/ds1/ at the path of the src file they replace (e.g. dlg/G0010001.d); they
survive re-extraction and win over src by name.
Verification checks the files the converter reads and compares their SHA-256 with the GOG release this port is
developed on; a different release only warns (it may still work).
"""
import argparse, hashlib, os, subprocess, sys

import installprogress                                     # beside this file, as every tool

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = {'ds1': {                                          # GOG Dark Sun: Shattered Lands
    'DSUN.EXE': '7bbd84f105b1ebe538a4abdfccdb2bacbf5b4fa763b45fa3a84499780f1d8c96',
    'GPLDATA.GFF': '405fdadcf703b9ac15d05735e0a74cb41419e9178c6aced9f02538314dd6eb04',
    'RESOURCE.GFF': '85d0afe53d40f6f1fa0285041531aeee153f170088826a87d1d3b976b5716179',
    'SEGOBJEX.GFF': '8e9fd18debaa6389621dc72586c63465b88f40234637fd461a3ac84f911397ce',
}, 'ds2': {                                                # GOG Dark Sun: Wake of the Ravager
    'DSUN.EXE': 'ce02ee1f31c2339fc3e16926e370639af782a5ecd6c8a6081140fa23445fc92c',
    'GPLDATA.GFF': 'be5efb2b76a5f77b9858b9583bd34c452ea86869f0c866436cf8e298ad96fbb8',
    'RESOURCE.GFF': '828455c0627998ef1101c6ee4ee66f270a1a8de6d862bba78c7b0e723352730d',
    'OBJEX.GFF': '8e1e2db24df80dd605bb1d55df709cc550cc8b379dc4d2c2c23becaa5975b9a6',
}}
# Every game the installer knows, in build order. A run with no --game detects each one with a data source
# (gamedirs.detect(source)) and builds it into its own game folder (paths.Layout: <out>/<slug>, darksun-<slug>.cfg,
# its own cache, saves and gui) with its own shortcut (shortcut.TITLES). Games 3-8 (2e pdfs/adventure-series.md)
# are new designs: whether they read a DS1/DS2 copy (source) is decided when they exist; until then they are
# listed with build=False and never built.
GAMES = (
    {'slug': 'ds1', 'title': 'Dark Sun: Shattered Lands', 'source': 'ds1', 'build': True},
    {'slug': 'ds2', 'title': 'Dark Sun: Wake of the Ravager', 'source': 'ds2', 'build': True},
    # games 3-8: {'slug': 'ds3', 'title': ..., 'source': None or 'ds1'/'ds2', 'build': False}, one row each
)
GEMRB_DATA_NEEDS = ('GUIScripts', os.path.join('GUIScripts', 'demo'), 'demo',   # below paths.GEMRB_DATA
                    os.path.join('demo', 'dialog.tlk'), os.path.join('demo', 'override'))


def is_dev_checkout():
    """True in a git checkout of dsport (main or worktree: .git folder or file), False in an unpacked release."""
    return os.path.exists(os.path.join(os.path.dirname(HERE), '.git'))


def find(d, name):
    """Case-insensitive file lookup in d (DOS installs vary in case)."""
    for f in os.listdir(d):
        if f.upper() == name.upper():
            return os.path.join(d, f)
    return None


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def resolve_source(game, src, opt):
    """The data folder under src: src itself (GOG) or GAME\\DARKSUN / GAME\\RAVAGER below a Steam game folder or
    the Steam series root (gamedirs.py). Unchanged when none holds DSUN.EXE: verify_source then says what is missing."""
    import gamedirs
    d = gamedirs.data_dir(game, src) if os.path.isdir(src) else None
    if d and os.path.normcase(os.path.abspath(d)) != os.path.normcase(os.path.abspath(src)):
        print(f'{opt}: using {d}')
        return d
    return src


def verify_source(game, src):
    if not os.path.isdir(src):
        sys.exit(f'--source {src}: no such folder')
    bad = []
    for name, want in KNOWN[game].items():
        p = find(src, name)
        if not p:
            sys.exit(f'--source {src}: {name} missing (is this the {game.upper()} install folder?)')
        if sha256(p) != want:
            bad.append(name)
    rgns = [f for f in os.listdir(src) if f.upper().startswith('RGN') and f.upper().endswith('.GFF')]
    if not rgns:
        sys.exit(f'--source {src}: no RGN*.GFF region files')
    print(f'source: {src}: {len(KNOWN[game])} files, {len(rgns)} regions'
          + (f'; WARNING: not the known release: {", ".join(bad)}' if bad else '; known release'))
    if bad and installprogress.on():
        installprogress.say(f'Warning: {src} is another release than the one this was made for; it may still work.')


def verify_gemrb(paths):
    """The binary, plugins and data folders paths.gemrb_layout found under --gemrb all exist."""
    need = [paths.GEMRB_BIN, paths.GEMRB_PLUGINS] + [os.path.join(paths.GEMRB_DATA, n) for n in GEMRB_DATA_NEEDS]
    missing = [n for n in need if not os.path.exists(n)]
    if missing:
        sys.exit(f'--gemrb {paths.GEMRB}: missing {", ".join(missing)}')
    print(f'gemrb: {paths.GEMRB_BIN}, plugins {paths.GEMRB_PLUGINS}, data {paths.GEMRB_DATA}')


def flatpak_shares(lay):
    """The folders a sandboxed (Flatpak) GemRB must reach for lay: the game, GUIScripts, cache, saves and the
    cfg's folder, minus any inside another (one --filesystem each; the default install has them all in OUT)."""
    dirs = sorted({os.path.abspath(d) for d in (lay.game, lay.gui, lay.cache, lay.saves, os.path.dirname(lay.cfg))})
    return [d for d in dirs if not any(o != d and d.startswith(o.rstrip(os.sep) + os.sep) for o in dirs)]


def launch_argv(binary, cfg, flatpak='', shares=()):
    """The argv that starts the game (also the launchers' command, shortcut.make). flatpak: the app-id of a Flatpak
    GemRB, run as `flatpak run --filesystem=<each share> --command=gemrb <app-id> -c <cfg>` (its own wrapper script
    would pass its own cfg, and the sandbox sees no host folder it is not given)."""
    if flatpak:
        return ['flatpak', 'run', *(f'--filesystem={d}' for d in shares), '--command=gemrb', flatpak, '-c', cfg]
    return [binary, '-c', cfg]


def launch_command(binary, cfg, flatpak='', shares=()):
    """launch_argv quoted for this OS's shell."""
    argv = launch_argv(binary, cfg, flatpak, shares)
    if os.name == 'nt':
        return subprocess.list2cmdline(argv)
    import shlex
    return shlex.join(argv)


def get_music_synth():
    """Fetch FluidSynth (Windows) and, without Windows' gm.dls, the GeneralUser GS soundfont, unless found.
    A failed download only warns: the build then renders the music with the OPL2 model."""
    import music, fetch_fluidsynth
    if music.find_fluidsynth() and music.find_soundfont():
        return
    try:
        fetch_fluidsynth.main([] if not music.find_soundfont() else ['--no-sf2'])
    except (OSError, SystemExit) as e:
        installprogress.say(
              f'warning: could not get FluidSynth, which makes the better music: {e}\n'
              '  Dark Sun still installs and plays, but its music will sound like an old AdLib sound card.\n'
              '  For the better music, check the internet connection and run the installer again.')


def ensure_gemrb(a, run=None):
    """a.gemrb = the GemRB to use (gemrb_fetch.ensure). run: the player's installprogress.Install, whose log a failure
    here is written to and names."""
    import gemrb_fetch
    try:
        a.gemrb = gemrb_fetch.ensure(a.gemrb, allow_fetch=not a.no_fetch, archive=a.gemrb_archive)
    except (OSError, SystemExit) as e:
        if not run:
            raise
        run.failed('GemRB', e)
        sys.exit(1)


def child_args(a, game, source, other_opt, other_src):
    """install.py arguments that build one game with the options of an all-games run."""
    args = ['--game', game]
    if source:
        args += ['--source', source]
    if other_src:
        args += [other_opt, other_src]
    for opt in ('gemrb', 'gemrb_archive', 'work', 'out', 'res', 'fluidsynth'):
        if getattr(a, opt):
            args += ['--' + opt.replace('_', '-'), getattr(a, opt)]
    for opt in ('no_fetch', 'no_verify', 'opl_music'):
        if getattr(a, opt):
            args.append('--' + opt.replace('_', '-'))
    args += ['--stage', a.stage, '--shortcut' if a.shortcut else '--no-shortcut']
    return args


def install_workers(a):
    """The worker processes a player's install will probably get (build_game.player_pool): weighs its steps."""
    import resources
    if os.environ.get('DS_JOBS', '').isdigit():
        return int(os.environ['DS_JOBS'])
    return resources.player_workers(os.cpu_count(), *resources.player_free_gb())


def install_all(a, ap, player):
    """No --game: find every buildable game of GAMES and build each found one in its own install.py process (each
    game sets paths' environment at import; a failure in one does not stop the next). Returns the exit code."""
    import gamedirs
    if a.source:
        ap.error('--source needs --game; without --game give each game\'s folder as --ds1 / --ds2')
    if a.shortcut is None:
        a.shortcut = player
    found = {}
    for g in GAMES:
        if not g['build']:
            continue
        if g['slug'] in (a.skip or ()):
            print(f'{g["title"]}: skipped (--skip {g["slug"]})')
            continue
        src = getattr(a, g['source'], None) or gamedirs.detect(g['source'])
        if src:
            found[g['slug']] = src
            print(f'{g["title"]}: found at {src}')
        else:
            print(f'{g["title"]}: not found (GOG or Steam); not built (give --{g["source"]} "<its folder>")')
    if not found:
        ap.error('no Dark Sun game found (GOG or Steam): give --ds1 and/or --ds2 "<its folder>"')
    run = installprogress.Install(a.out, {g['slug']: g['title'] for g in GAMES}) if player else None
    ensure_gemrb(a, run)        # once for all games: the children are given the result
    if run:
        run.begin(found, a.stage, install_workers(a))
    script = os.path.abspath(__file__)
    failed = []
    for slug, src in found.items():
        g = next(g for g in GAMES if g['slug'] == slug)
        other = next((o for o in found if o != slug), None)     # the other game: its portraits are offered too
        argv = [sys.executable, script] + child_args(a, slug, src, f'--{other}' if other else None, found.get(other))
        if run:
            if run.run_game(slug, argv):
                failed.append(slug)
            continue
        print(f'=== {g["title"]} ({slug}) ===', flush=True)
        r = subprocess.run(argv)
        if r.returncode:
            print(f'{g["title"]}: FAILED (exit {r.returncode}); going on with the next game', flush=True)
            failed.append(slug)
    built = [s for s in found if s not in failed]
    if run:
        run.end([g['title'] for g in GAMES if g['slug'] in built], [g['title'] for g in GAMES if g['slug'] in failed])
        return 1 if failed else 0
    print(f'built: {", ".join(built) or "none"}' + (f'; failed: {", ".join(failed)}' if failed else ''))
    return 1 if failed else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--game', choices=sorted(KNOWN))
    ap.add_argument('--skip', action='append', choices=sorted(KNOWN), help='without --game: do not build this game')
    ap.add_argument('--source')
    ap.add_argument('--gemrb')
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--gemrb-archive')
    ap.add_argument('--ds2')
    ap.add_argument('--ds1')
    ap.add_argument('--work')
    ap.add_argument('--out')
    ap.add_argument('--stage', default='all', choices=('all', 'a', 'b'))
    ap.add_argument('--res', help='WxH for the play cfg (default: picked from the desktop)')
    ap.add_argument('--no-verify', action='store_true')
    ap.add_argument('--fluidsynth')
    ap.add_argument('--opl-music', action='store_true')
    ap.add_argument('--shortcut', action=argparse.BooleanOptionalAction, default=None)
    a = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    import gamedirs, paths
    player = not is_dev_checkout()
    if player:                     # a release: the game and its sources go to the per-user folder, not the release's
        a.out = a.out or paths.user_data_dir()
        a.work = a.work or os.path.join(paths.user_data_dir(), 'work')
        os.environ['DS_PLAYER'] = '1'      # the only build on this PC: nearly all CPU threads (build_game.PLAYER)
    if a.game is None:
        sys.exit(install_all(a, ap, player))
    if player and not installprogress.on():               # this process shows the progress of a child that builds
        run = installprogress.Install(a.out, {g['slug']: g['title'] for g in GAMES})
        ensure_gemrb(a, run)                              # here: its download prints its own progress
        run.begin([a.game], a.stage, install_workers(a))
        code = run.run_game(a.game, [sys.executable, os.path.abspath(__file__), *argv, '--gemrb', a.gemrb])
        run.end([] if code else [run.titles[a.game]], [run.titles[a.game]] if code else [])
        sys.exit(code)
    if a.skip:
        ap.error('--skip is for a run without --game')
    if a.shortcut is None:
        a.shortcut = player
    other = 'ds2' if a.game == 'ds1' else 'ds1'          # the other game: only its portraits are used
    for opt, game in (('source', a.game), (other, other)):      # Stage B too: pregens.py reads DSUN.EXE
        if not getattr(a, opt):
            found = gamedirs.detect(game)
            if found:
                print(f'--{opt}: found {game.upper()} at {found}')
                setattr(a, opt, found)
    if not a.source:
        ap.error(f'no {a.game.upper()} install found (GOG or Steam): give --source "<its folder>"')
    if a.res and not (len(a.res.lower().split('x')) == 2 and all(p.isdigit() for p in a.res.lower().split('x'))):
        ap.error('--res must look like 1366x768')
    if getattr(a, other) and os.path.normcase(os.path.abspath(getattr(a, other))) == \
            os.path.normcase(os.path.abspath(a.source)):
        ap.error(f'--{other} is the other game\'s folder; --source is the {a.game.upper()} one')
    a.source = resolve_source(a.game, a.source, '--source')
    if getattr(a, other):
        setattr(a, other, resolve_source(other, getattr(a, other), f'--{other}'))
        if a.game == 'ds2' and not (os.path.isdir(a.ds1) and find(a.ds1, 'DSUN.EXE')):
            ap.error(f'--ds1 {a.ds1}: no DSUN.EXE (is this the DS1 install folder?)')
    import gemrb_fetch
    a.gemrb = gemrb_fetch.ensure(a.gemrb, allow_fetch=not a.no_fetch, archive=a.gemrb_archive)
    # paths.py reads these at import (gemrb_fetch imported it already: reloaded below), so set them first.
    # A missing other game points at a folder that does not exist, so its portraits are skipped (portraits.main).
    games = {a.game: a.source, other: getattr(a, other) or os.path.join(a.gemrb, f'-no-{other}-')}
    env = {'DS_GEMRB': a.gemrb, 'DS_DS1': games['ds1'], 'DS_DS2': games['ds2'],
           'DS_WORK': a.work, 'DS_OUT': a.out, 'DS_FLUIDSYNTH': a.fluidsynth}
    os.environ['DS_DIALOG_CACHE'] = 'off'   # an install always builds clean, also from a worker's shell (`auto`)
    if a.opl_music:
        os.environ['DS_MUSIC'] = 'opl'      # music.build_audio reads it
    if a.res:
        os.environ['DS_RES'] = a.res          # resolution.default() reads it
    for k, v in env.items():
        if v:
            os.environ[k] = os.path.abspath(v)
    work = os.environ.get('DS_WORK') or os.path.join(os.path.dirname(HERE), 'work')
    os.environ['DS_EXTRACT'] = os.path.join(work, 'extract')
    import importlib, paths
    importlib.reload(paths)
    data = paths.DS1_DATA if a.game == 'ds1' else paths.DS2_DATA
    if not a.no_verify:
        verify_gemrb(paths)
        verify_source(a.game, data)
    if a.stage != 'b':
        records = paths.RECORDS if a.game == 'ds1' else paths.DS2_RECORDS
        print('records ->', records)
        installprogress.event('phase', 'records')
        subprocess.run([sys.executable, os.path.join(HERE, 'dump_records.py'), data, records], check=True)
    if a.stage != 'b' and a.game == 'ds1' and not a.opl_music:   # DS2 has no music yet (ds2-music-area-wiring)
        get_music_synth()
    import build_game
    lay = paths.DS1 if a.game == 'ds1' else paths.DS2
    if a.stage != 'b':
        if a.game == 'ds1':
            build_game.extract(reason='install')
        else:
            import build_ds2
            build_ds2.extract(reason='install')
    if a.stage != 'a':
        build_game.compile_game(lay)
        if gemrb_fetch.fonts_without_ttf(paths.GEMRB_PLUGINS, lay.ovr):
            print('gemrb: this GemRB was built without TrueType fonts; the game uses its own font throughout')
        if sys.platform == 'darwin':                      # GemRB ignores -c there (shortcut.mac_settings)
            import shortcut
            installprogress.say('done: ' + shortcut.mac_command_line(paths.GEMRB_BIN, lay.cfg))
        else:
            installprogress.say(f'done: {launch_command(paths.GEMRB_BIN, lay.cfg, paths.GEMRB_FLATPAK, flatpak_shares(lay))}')
        # Linux: warns, never fails. A Flatpak's libraries come from its runtime, not the host: no check
        hint = not paths.GEMRB_FLATPAK and gemrb_fetch.host_libs_hint(gemrb_fetch.missing_host_libs(a.gemrb))
        if hint:
            installprogress.say(hint)
        if os.name == 'nt':
            import shortcut
            note = shortcut.ensure_vc_runtime(paths.GEMRB_BIN, os.path.dirname(os.path.abspath(lay.cfg)))
            if note:
                installprogress.say(note)
        if a.shortcut:
            import shortcut
            argv = launch_argv(paths.GEMRB_BIN, lay.cfg, paths.GEMRB_FLATPAK, flatpak_shares(lay))
            icon = shortcut.copy_icon(gamedirs.icon(a.game, data), lay.cfg)
            for p in shortcut.make(a.game, argv, icon=icon):
                installprogress.say(f'shortcut: {p}')


if __name__ == '__main__':
    installprogress.child(main, sys.argv[1:]) if installprogress.on() else main(sys.argv[1:])
