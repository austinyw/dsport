"""Find the Dark Sun game data in a GOG or Steam ("Dungeons & Dragons Dark Sun Series") install.

GOG keeps the data (DSUN.EXE, *.GFF) in the game folder, with DS2's CD image (game.gog) and MUSIC\\ beside it.
Steam nests it: <series>\\games\\Dark Sun-ENG\\GAME\\DARKSUN (DS1), <series>\\games\\Dark Sun 2\\GAME\\RAVAGER (DS2),
with DS2's game.bin + game.cue and MUSIC\\ two levels above the data. Lookups are case-insensitive (DOS installs
vary in case: GOG MUSIC\\Track02.ogg, Steam MUSIC\\TRACK02.OGG), which matters off Windows.
(.okf/reference/reference-games.md, "Steam release")

usage: gamedirs.py ds1|ds2 <folder>    prints the data folder, the CD image and track 2 it finds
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


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in SUBDIRS:
        sys.exit(__doc__.rsplit('usage: ', 1)[1])
    data = data_dir(sys.argv[1], sys.argv[2])
    print('data    ', data)
    if data and sys.argv[1] == 'ds2':
        print('cd image', cd_image(data))
        print('track 2 ', cd_file(data, 'MUSIC/Track02.ogg'))
    sys.exit(0 if data else 1)
