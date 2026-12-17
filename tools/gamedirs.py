"""Find the Dark Sun game data in a GOG or Steam ("Dungeons & Dragons Dark Sun Series") install.

GOG keeps the data (DSUN.EXE, *.GFF) in the game folder, with DS2's CD image (game.gog) and MUSIC\\ beside it.
Steam nests it: <series>\\games\\Dark Sun-ENG\\GAME\\DARKSUN (DS1), <series>\\games\\Dark Sun 2\\GAME\\RAVAGER (DS2),
with DS2's game.bin + game.cue and MUSIC\\ two levels above the data. Lookups are case-insensitive (DOS installs
vary in case: GOG MUSIC\\Track02.ogg, Steam MUSIC\\TRACK02.OGG), which matters off Windows.
(.okf/reference/reference-games.md, "Steam release")

detect() finds an install without a folder: GOG (registry GOG.com\\Games\\<id>, GOG's default folders), then Steam
(every library in libraryfolders.vdf, steamapps/common/Dungeons & Dragons Dark Sun Series).

usage: gamedirs.py ds1|ds2 [<folder>]  prints the data folder, icon, CD image and track 2 it finds (no folder: detect)
"""
import os, sys

# below a folder the user may name: the GOG game folder itself, the Steam game folder, the Steam series root
SUBDIRS = {'ds1': ('', 'GAME/DARKSUN', 'games/Dark Sun-ENG/GAME/DARKSUN'),
           'ds2': ('', 'GAME/RAVAGER', 'games/Dark Sun 2/GAME/RAVAGER')}
CD_IMAGES = ('game.gog', 'game.bin')


def find(d, name):
    """Case-insensitive lookup of name (may hold '/') below d; the real path, or None."""
    for part in name.split('/'):
        if not os.path.isdir(d):
            return None
        hit = next((f for f in os.listdir(d) if f.upper() == part.upper()), None)
        if hit is None:
            return None
        d = os.path.join(d, hit)
    return d


def data_dir(game, folder):
    """The folder holding DSUN.EXE: folder itself or its Steam subfolder; None when there is none."""
    for sub in SUBDIRS[game]:
        d = find(folder, sub) if sub else folder
        if d and find(d, 'DSUN.EXE') and os.path.isfile(find(d, 'DSUN.EXE')):
            return d
    return None


def _up(d, n):
    for _ in range(n):
        d = os.path.dirname(d)
    return d


def cd_file(data, name):
    """name (e.g. 'MUSIC/Track02.ogg', 'game.gog') beside the data (GOG) or two levels up (Steam)."""
    for d in (data, _up(data, 2)):
        p = find(d, name)
        if p:
            return p
    return None


def cd_image(data):
    """DS2's CD image: GOG game.gog or Steam game.bin, beside the data or two levels up; None if missing."""
    for d in (data, _up(data, 2)):
        for n in CD_IMAGES:
            p = find(d, n)
            if p and os.path.isfile(p):
                return p
    return None


def icon(game, data):
    """The store's .ico of game (a Dark Sun picture, the same file in both stores): GOG goggame-<id>.ico, Steam
    game.ico; None if missing (an original CD copy)."""
    for n in (f'goggame-{GOG_IDS[game]}.ico', 'game.ico'):
        p = cd_file(data, n)
        if p and os.path.isfile(p):
            return p
    return None


# Auto-detection (installer-player-defaults): install.py without --source / --ds1 / --ds2 looks here.
GOG_IDS = {'ds1': '1432723859', 'ds2': '1432903719'}      # HKLM\SOFTWARE[\WOW6432Node]\GOG.com\Games\<id>, value path
GOG_NAMES = {'ds1': 'Dark Sun', 'ds2': 'Dark Sun 2'}       # GOG's default folder names
STEAM_APPID = '1904580'                                     # "Dungeons & Dragons: Dark Sun Series", both games
STEAM_DIR = 'Dungeons & Dragons Dark Sun Series'            # its steamapps/common folder


def _reg_values(key_paths, value):
    """value under each HKLM / HKCU key path that has it (Windows only; [] elsewhere)."""
    try:
        import winreg
    except ImportError:
        return []
    out = []
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for kp in key_paths:
            try:
                with winreg.OpenKey(hive, kp) as k:
                    out.append(str(winreg.QueryValueEx(k, value)[0]))
            except OSError:
                pass
    return out


def gog_candidates(game, home=None, drives=None):
    """Folders a GOG install of game may be in: the registry, then GOG's default folders."""
    home = home or os.path.expanduser('~')
    gid, name = GOG_IDS[game], GOG_NAMES[game]
    out = _reg_values([rf'SOFTWARE\WOW6432Node\GOG.com\Games\{gid}', rf'SOFTWARE\GOG.com\Games\{gid}'], 'path')
    if os.name == 'nt':
        for drv in drives or ('C:', 'D:', 'E:'):
            out += [os.path.join(drv + os.sep, 'GOG Games', name),
                    os.path.join(drv + os.sep, 'GOG Galaxy', 'Games', name),
                    os.path.join(drv + os.sep, 'Program Files (x86)', 'GOG Galaxy', 'Games', name),
                    os.path.join(drv + os.sep, 'Program Files (x86)', 'GOG.com', name)]
    else:                                                   # minigalaxy, Heroic, a hand-unpacked installer
        out += [os.path.join(home, 'GOG Games', name), os.path.join(home, 'Games', name),
                os.path.join(home, 'Games', 'Heroic', name)]
    return out


def parse_vdf_paths(text):
    """The "path" values of a Steam libraryfolders.vdf (KeyValues text: backslashes are escaped)."""
    import re
    return [m.replace('\\\\', '\\') for m in re.findall(r'"path"\s+"((?:[^"\\]|\\.)*)"', text)]


def steam_roots(home=None):
    """Steam client folders: the registry (Windows), else the usual places for this OS."""
    home = home or os.path.expanduser('~')
    out = _reg_values([r'Software\Valve\Steam'], 'SteamPath') + \
        _reg_values([r'SOFTWARE\WOW6432Node\Valve\Steam', r'SOFTWARE\Valve\Steam'], 'InstallPath')
    if os.name == 'nt':
        out += [os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'Steam')]
    elif sys.platform == 'darwin':
        out += [os.path.join(home, 'Library', 'Application Support', 'Steam')]
    else:
        out += [os.path.join(home, '.steam', 'steam'), os.path.join(home, '.local', 'share', 'Steam'),
                os.path.join(home, '.var', 'app', 'com.valvesoftware.Steam', '.local', 'share', 'Steam')]
    return out


def steam_candidates(home=None, roots=None):
    """The Dark Sun Series folder in every Steam library (libraryfolders.vdf of each Steam root)."""
    libs = []
    for r in roots if roots is not None else steam_roots(home):
        libs.append(r)
        vdf = find(r, 'steamapps/libraryfolders.vdf') or find(r, 'config/libraryfolders.vdf')
        if vdf and os.path.isfile(vdf):
            with open(vdf, encoding='utf-8', errors='replace') as f:
                libs += parse_vdf_paths(f.read())
    return [os.path.join(lib, 'steamapps', 'common', STEAM_DIR) for lib in libs]


def detect(game, home=None):
    """The data folder of the first GOG, then Steam, install of game found; None when there is none."""
    seen = set()
    for c in gog_candidates(game, home) + steam_candidates(home):
        key = os.path.normcase(os.path.abspath(c))
        if key in seen or not os.path.isdir(c):
            continue
        seen.add(key)
        d = data_dir(game, c)
        if d:
            return d
    return None


def selftest():
    """Offline: the vdf parser, a fake Steam library (second library listed in the vdf) found by steam_candidates."""
    import tempfile
    vdf = '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"D:\\\\Steam"\n\t}\n\t"1"\n\t{\n\t\t"path"\t\t"/x/y"\n\t}\n}\n'
    assert parse_vdf_paths(vdf) == ['D:\\Steam', '/x/y'], parse_vdf_paths(vdf)
    with tempfile.TemporaryDirectory() as tmp:
        root, lib = os.path.join(tmp, 'steam'), os.path.join(tmp, 'lib2')
        os.makedirs(os.path.join(root, 'steamapps'))
        with open(os.path.join(root, 'steamapps', 'libraryfolders.vdf'), 'w') as f:
            f.write('"libraryfolders" { "1" { "path" "%s" } }' % lib.replace('\\', '\\\\'))
        for game, sub in (('ds1', SUBDIRS['ds1'][2]), ('ds2', SUBDIRS['ds2'][2])):
            d = os.path.join(lib, 'steamapps', 'common', STEAM_DIR, *sub.split('/'))
            os.makedirs(d)
            open(os.path.join(d, 'dsun.exe'), 'wb').close()       # lower case: the lookup is case-insensitive
            hits = [data_dir(game, c) for c in steam_candidates(roots=[root]) if os.path.isdir(c)]
            assert hits == [d], (game, hits)
            assert icon(game, d) is None, icon(game, d)           # no .ico: an original CD copy
            ico = os.path.join(_up(d, 2), 'game.ico')             # Steam: in the game's folder, above GAME/<data>
            open(ico, 'wb').close()
            assert icon(game, d) == ico, (game, icon(game, d))
            gog = os.path.join(tmp, 'GOG Games', GOG_NAMES[game])
            os.makedirs(gog)
            for n in ('DSUN.EXE', 'gog.ico', 'support.ico'):      # GOG's own pictures are not used
                open(os.path.join(gog, n), 'wb').close()
            assert icon(game, data_dir(game, gog)) is None, game
            ico = os.path.join(gog, f'goggame-{GOG_IDS[game]}.ico')
            open(ico, 'wb').close()
            assert icon(game, data_dir(game, gog)) == ico, (game, icon(game, gog))
        assert all(os.path.basename(c) == GOG_NAMES['ds2'] for c in gog_candidates('ds2', tmp)[-3:])
    print('gamedirs selftest: ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    if len(sys.argv) == 2 and sys.argv[1] in SUBDIRS:
        sys.argv.append(detect(sys.argv[1]) or '')
        print('found   ', sys.argv[2] or None)
    if len(sys.argv) != 3 or sys.argv[1] not in SUBDIRS:
        sys.exit(__doc__.rsplit('usage: ', 1)[1])
    data = data_dir(sys.argv[1], sys.argv[2]) if sys.argv[2] else None
    print('data    ', data)
    if data:
        print('icon    ', icon(sys.argv[1], data))
    if data and sys.argv[1] == 'ds2':
        print('cd image', cd_image(data))
        print('track 2 ', cd_file(data, 'MUSIC/Track02.ogg'))
    sys.exit(0 if data else 1)
