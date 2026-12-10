r"""Install Dark Sun for GemRB from the user's own copy of the game: verify -> Stage A (extract) -> Stage B (compile).

usage: install.py --game ds1 --source "<DS1 dir>" [--gemrb "<GemRB dir>"] [--no-fetch] [--gemrb-archive FILE]
                  [--ds2 "<DS2 dir>"] [--work <dir>] [--out <dir>] [--stage all|a|b] [--res WxH] [--no-verify]
                  [--fluidsynth <fluidsynth.exe>] [--opl-music]

--source   the DS1 install (GOG: the folder with DSUN.EXE, GPLDATA.GFF, RGN*.GFF; Steam: games\Dark Sun-ENG or the
           "Dungeons & Dragons Dark Sun Series" folder, whose GAME\DARKSUN is used)
--gemrb    a stock GemRB install, at least gemrb_fetch.MIN_GEMRB; nothing is written into it. The Windows zip folder
           (gemrb.exe, plugins/, GUIScripts/, demo/), a Linux prefix (/usr, /usr/local: bin/gemrb, lib/gemrb/plugins,
           share/gemrb) or the macOS gemrb.app (or the folder holding it); paths.gemrb_layout tells them apart.
           Default: one found by gemrb_fetch.find (an earlier fetch, Program Files, the user's folders, PATH,
           /Applications), else the official GemRB release downloaded, checked against its pinned SHA-256 and
           unpacked into the per-user folder (paths.user_data_dir()/gemrb/<version>)
--no-fetch never download GemRB: without one found, say where to get it
--gemrb-archive  an already downloaded GemRB release file to unpack instead of the network (pinned hash still checked)
--ds2      optional DS2 install (GOG folder, Steam games\Dark Sun 2 or the series folder): its portraits are offered too
--work     intermediate files (default dsport/work): <work>/extract/ds1/records (item/monster records),
           <work>/ds1/src (the plaintext sources, Stage A), <work>/ds1/merged (src + patches, Stage B)
--out      the playable game and its cfg (default dsport/build); launch: <gemrb binary> -c <out>/darksun-ds1.cfg
--res      play resolution (default: the desktop's aspect at height 1080, fullscreen, see tools/resolution.py)
--fluidsynth  FluidSynth to render the music with (default: on PATH, or fetched by tools/fetch_fluidsynth.py
           on Windows); its instruments are Windows' gm.dls, else the free GeneralUser GS soundfont (fetched)
--opl-music  render the music with the built-in OPL2 (AdLib) model instead (also the fallback without FluidSynth)
--stage    a: extract only (needs --source); b: compile only (needs only <work>/ds1/src); default both
Hand edits go in dsport/patches/ds1/ at the path of the src file they replace (e.g. dlg/G0010001.d); they
survive re-extraction and win over src by name.
Verification checks the files the converter reads and compares their SHA-256 with the GOG release this port is
developed on; a different release only warns (it may still work).
"""
import argparse, hashlib, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = {'ds1': {                                          # GOG Dark Sun: Shattered Lands
    'DSUN.EXE': '7bbd84f105b1ebe538a4abdfccdb2bacbf5b4fa763b45fa3a84499780f1d8c96',
    'GPLDATA.GFF': '405fdadcf703b9ac15d05735e0a74cb41419e9178c6aced9f02538314dd6eb04',
    'RESOURCE.GFF': '85d0afe53d40f6f1fa0285041531aeee153f170088826a87d1d3b976b5716179',
    'SEGOBJEX.GFF': '8e9fd18debaa6389621dc72586c63465b88f40234637fd461a3ac84f911397ce',
}}
GEMRB_DATA_NEEDS = ('GUIScripts', os.path.join('GUIScripts', 'demo'), 'demo',   # below paths.GEMRB_DATA
                    os.path.join('demo', 'dialog.tlk'), os.path.join('demo', 'override'))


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


def verify_gemrb(paths):
    """The binary, plugins and data folders paths.gemrb_layout found under --gemrb all exist."""
    need = [paths.GEMRB_BIN, paths.GEMRB_PLUGINS] + [os.path.join(paths.GEMRB_DATA, n) for n in GEMRB_DATA_NEEDS]
    missing = [n for n in need if not os.path.exists(n)]
    if missing:
        sys.exit(f'--gemrb {paths.GEMRB}: missing {", ".join(missing)}')
    print(f'gemrb: {paths.GEMRB_BIN}, plugins {paths.GEMRB_PLUGINS}, data {paths.GEMRB_DATA}')


def launch_command(binary, cfg):
    """The command that starts the game, quoted for this OS's shell."""
    if os.name == 'nt':
        return subprocess.list2cmdline([binary, '-c', cfg])
    import shlex
    return shlex.join([binary, '-c', cfg])


def get_music_synth():
    """Fetch FluidSynth (Windows) and, without Windows' gm.dls, the GeneralUser GS soundfont, unless found.
    A failed download only warns: the build then renders the music with the OPL2 model."""
    import music, fetch_fluidsynth
    if music.find_fluidsynth() and music.find_soundfont():
        return
    try:
        fetch_fluidsynth.main([] if not music.find_soundfont() else ['--no-sf2'])
    except (OSError, SystemExit) as e:
        print(f'warning: could not get FluidSynth or a GM soundfont ({e}); the music will use the OPL2 model')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--game', default='ds1', choices=sorted(KNOWN))
    ap.add_argument('--source')
    ap.add_argument('--gemrb')
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--gemrb-archive')
    ap.add_argument('--ds2')
    ap.add_argument('--work')
    ap.add_argument('--out')
    ap.add_argument('--stage', default='all', choices=('all', 'a', 'b'))
    ap.add_argument('--res', help='WxH for the play cfg (default: picked from the desktop)')
    ap.add_argument('--no-verify', action='store_true')
    ap.add_argument('--fluidsynth')
    ap.add_argument('--opl-music', action='store_true')
    a = ap.parse_args(argv)
    if a.stage != 'b' and not a.source:
        ap.error('--source is needed for Stage A')
    if a.res and not (len(a.res.lower().split('x')) == 2 and all(p.isdigit() for p in a.res.lower().split('x'))):
        ap.error('--res must look like 1366x768')
    if a.stage != 'b':
        a.source = resolve_source(a.game, a.source, '--source')
    if a.ds2:
        a.ds2 = resolve_source('ds2', a.ds2, '--ds2')
    sys.path.insert(0, HERE)
    import gemrb_fetch
    a.gemrb = gemrb_fetch.ensure(a.gemrb, allow_fetch=not a.no_fetch, archive=a.gemrb_archive)
    # paths.py reads these at import (gemrb_fetch imported it already: reloaded below), so set them first
    env = {'DS_GEMRB': a.gemrb, 'DS_DS1': a.source, 'DS_DS2': a.ds2 or os.path.join(a.gemrb, '-no-ds2-'),
           'DS_WORK': a.work, 'DS_OUT': a.out, 'DS_FLUIDSYNTH': a.fluidsynth}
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
    if not a.no_verify:
        verify_gemrb(paths)
        if a.stage != 'b':
            verify_source(a.game, paths.DS1_DATA)
    if a.stage != 'b':
        records = os.path.join(os.environ['DS_EXTRACT'], 'ds1', 'records')
        print('records ->', records)
        subprocess.run([sys.executable, os.path.join(HERE, 'dump_records.py'), paths.DS1_DATA, records], check=True)
    if a.stage != 'b' and not a.opl_music:
        get_music_synth()
    import build_game
    if a.stage != 'b':
        build_game.extract()
    if a.stage != 'a':
        build_game.compile_game()
        print(f'done: {launch_command(paths.GEMRB_BIN, paths.CFG)}')


if __name__ == '__main__':
    main(sys.argv[1:])
