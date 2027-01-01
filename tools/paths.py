r"""Where dsport reads and writes, in one place, so two checkouts (git worktrees) can build and test side by side.

CHECKOUT  this checkout: the main dsport folder, or a worktree (default dsport/.claude/worktrees/<name>,
          or $DS_WORKTREES/<name>)
MAIN      the main checkout (= CHECKOUT outside a worktree)
VENV      the main checkout's Windows Python venv (.venv/Scripts/python.exe)
ROOT      the workspace root, the folder above MAIN (D:\Downloads\gemrb): games\, gemrb\ (the GemRB clone),
          gemrb-wt\ (its worktrees), gemrb-build\ (GemRB builds), profiles\ (layout: .okf/reference/repository-layout.md)
GEMRB     the GemRB install (read only: gemrb.exe, plugins, demo/, GUIScripts/; or a Linux prefix or macOS
          gemrb.app, split by gemrb_layout into GEMRB_BIN, GEMRB_PLUGINS, GEMRB_DATA, each overridable by
          $DS_GEMRB_BIN / $DS_GEMRB_PLUGINS / $DS_GEMRB_DATA)
          $DS_GEMRB, default: ROOT\gemrb-build\ship-096-install (our build of the ship-0.9.6 branch: the v0.9.6
          tag plus our pending fixes; end users run a released GemRB instead)
OUT       everything a build or a test run writes: $DS_OUT, default CHECKOUT/build
          OUT/ds1 game (GemRB.log lands here), cache, saves, playlogs, harness, gui/GUIScripts, both cfg files
          OUT/ds2 the DS2 game, with cache-ds2, saves-ds2, gui-ds2 and darksun-ds2[-test].cfg (Layout below)
WORK      intermediate sources (work/ds1/src): $DS_WORK, default CHECKOUT/work
SPRITE3D  3D-rendered creature BAMs (sprite3d.py bam) the build adds per gemrb/sprite3d.json: $DS_SPRITE3D,
          default CHECKOUT/art/sprite3d (committed: the figures the user called final)
DS1_DATA, DS2_DATA  the original games: $DS_DS1 / $DS_DS2, default ROOT/games/Dark Sun, ROOT/games/Dark Sun 2
EXTRACT   extracted SSI data, REF reference clones: $DS_EXTRACT / $DS_REF, default this checkout's folder
          if it exists, else the main checkout's (both are gitignored, so a new worktree has neither)
FLUIDSYNTH  FluidSynth (bin/) and the fallback GM soundfont, downloaded by tools/fetch_fluidsynth.py, shared by
          all checkouts: $DS_FLUIDSYNTH_DIR, default ROOT/fluidsynth (never committed); in a release (no
          .git) user_data_dir()/fluidsynth
user_data_dir()  the player's per-user folder (install.py; a fetched GemRB lands in its gemrb/<version>)
"""
import os, sys

# One OpenBLAS thread: numpy here is image and array work, and OpenBLAS commits a ~24 MB buffer per thread at
# import (~0.75 GB on 32 threads) in every process, pool workers included (build-worker-memory-shrink). Set
# before numpy's first import; spawned children inherit it. An explicit OPENBLAS_NUM_THREADS still wins.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKOUT = os.path.dirname(HERE)


def local_path(p):
    """Translate a Windows drive path (D:\\foo or D:/foo) to WSL /mnt/d/foo when running on POSIX under WSL."""
    if os.name == 'posix' and len(p) >= 3 and p[1] == ':' and p[2] in ('\\', '/') and p[0].isalpha():
        drive = p[0].lower()
        if os.path.exists(f'/mnt/{drive}'):
            return os.path.normpath(f'/mnt/{drive}/' + p[3:].replace('\\', '/'))
    return p


def _main_checkout(path):
    """A worktree's .git is a file 'gitdir: <main>/.git/worktrees/<name>'; the main checkout's is a folder."""
    g = os.path.join(path, '.git')
    if os.path.isfile(g):
        with open(g, encoding='utf-8') as git_file:
            line = git_file.read().strip()
        if line.startswith('gitdir:'):
            gitdir = os.path.normpath(os.path.join(path, local_path(line[7:].strip())))
            parts = gitdir.replace('\\', '/').split('/')
            if 'worktrees' in parts:
                return os.path.dirname(os.path.normpath(os.sep.join(parts[:len(parts) - parts[::-1].index('worktrees') - 1])))
    return path


def _first(env, name):
    if os.environ.get(env):
        return os.path.abspath(os.environ[env])
    own = os.path.join(CHECKOUT, name)
    return own if os.path.isdir(own) else os.path.join(MAIN, name)


MAIN = _main_checkout(CHECKOUT)
VENV = os.path.join(MAIN, '.venv', 'Scripts', 'python.exe')
IS_WORKTREE = os.path.normcase(MAIN) != os.path.normcase(CHECKOUT)
ROOT = os.path.dirname(MAIN)
GEMRB = os.path.abspath(os.environ.get('DS_GEMRB') or os.path.join(ROOT, 'gemrb-build', 'ship-096-install'))


def _ci(d, name):
    """d/name as cased on disk (the joined name when there is none)."""
    try:
        return next((os.path.join(d, f) for f in os.listdir(d) if f.lower() == name.lower()), os.path.join(d, name))
    except OSError:
        return os.path.join(d, name)


def gemrb_layout(root):
    """(binary, plugins, data) of the GemRB install at root, by GemRB's CMake LAYOUT (cmake/Helpers.cmake):
    'bundle' (macOS): root is gemrb.app (or holds it): Contents/MacOS/gemrb, Contents/PlugIns, Contents/Resources;
    'fhs' (Linux default): a prefix: bin/gemrb, lib[64]/gemrb/plugins, share/gemrb;
    'opt': a prefix: bin/gemrb, lib[64]/plugins, share (GUIScripts right in it);
    'home' (Windows default, the release zip): all in root: gemrb.exe (gemrb elsewhere), plugins;
    an extracted AppImage (root holds AppRun and usr/, a static build): AppRun (it sets PYTHONHOME, then runs
    usr/bin/gemrb), usr/share/gemrb; PluginsPath is unused there (Interface.cpp: #ifndef STATIC_LINK), so plugins
    names usr/lib/gemrb/plugins when present, else usr/lib (present, so install.py's check passes).
    Debian/Ubuntu put the fhs binary in games/gemrb (/usr/games) instead of bin/gemrb.
    Data holds GUIScripts, demo, override, unhardcoded."""
    usr = os.path.join(root, 'usr')
    if os.path.isfile(os.path.join(root, 'AppRun')) and os.path.isdir(os.path.join(usr, 'share', 'gemrb', 'GUIScripts')):
        plugins = os.path.join(usr, 'lib', 'gemrb', 'plugins')
        return (os.path.join(root, 'AppRun'), plugins if os.path.isdir(plugins) else os.path.join(usr, 'lib'),
                os.path.join(usr, 'share', 'gemrb'))
    apps = [root] + [os.path.join(root, f) for f in sorted(os.listdir(root)) if f.lower().endswith('.app')]         if os.path.isdir(root) else []
    app = next((a for a in apps if os.path.isdir(os.path.join(a, 'Contents', 'MacOS'))), None)
    if app:
        c = os.path.join(app, 'Contents')
        return _ci(os.path.join(c, 'MacOS'), 'gemrb'), os.path.join(c, 'PlugIns'), os.path.join(c, 'Resources')
    if not os.path.isdir(os.path.join(root, 'GUIScripts')):
        for data, sub in ((os.path.join(root, 'share', 'gemrb'), 'gemrb'), (os.path.join(root, 'share'), '')):
            if os.path.isdir(os.path.join(data, 'GUIScripts')):
                libs = [os.path.join(root, lib, sub, 'plugins') for lib in ('lib64', 'lib', 'lib32')]
                plugins = next((p for p in libs if os.path.isdir(p)), libs[1])
                binary = os.path.join(root, 'bin', 'gemrb')
                games = os.path.join(root, 'games', 'gemrb')
                return games if os.path.isfile(games) and not os.path.isfile(binary) else binary, plugins, data
    exe = os.path.join(root, 'gemrb.exe')
    return (exe if os.name == 'nt' or os.path.exists(exe) else os.path.join(root, 'gemrb'),
            os.path.join(root, 'plugins'), root)


def user_data_dir():
    """The player's per-user folder for the installer (installer-player-defaults): Windows
    %LOCALAPPDATA%\\Dark Sun for GemRB, macOS ~/Library/Application Support/dsport, else $XDG_DATA_HOME/dsport.
    Override: DS_USER_DIR. A GemRB the installer fetches goes to <it>/gemrb/<version> (gemrb_fetch.py)."""
    if os.environ.get('DS_USER_DIR'):
        return os.path.abspath(os.environ['DS_USER_DIR'])
    home = os.path.expanduser('~')
    if os.name == 'nt':
        return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(home, 'AppData', 'Local'),
                            'Dark Sun for GemRB')
    if sys.platform == 'darwin':
        return os.path.join(home, 'Library', 'Application Support', 'dsport')
    return os.path.join(os.environ.get('XDG_DATA_HOME') or os.path.join(home, '.local', 'share'), 'dsport')


def flatpak_app(root):
    """The app-id when root is the files/ folder of an installed Flatpak deployment (its sibling metadata file
    names it: [Application] name=org.gemrb.gemrb), else ''. Inside the sandbox that folder is /app."""
    meta = os.path.join(os.path.dirname(os.path.abspath(root)), 'metadata')
    if os.path.basename(os.path.normpath(root)) != 'files' or not os.path.isfile(meta):
        return ''
    import configparser
    kf = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        kf.read(meta, encoding='utf-8')
    except (OSError, configparser.Error):
        return ''
    return kf.get('Application', 'name', fallback='').strip()


def sandbox_path(p, root):
    """p as a Flatpak whose files/ folder is root sees it: /app/<p relative to root>; p itself if outside root."""
    rel = os.path.relpath(os.path.abspath(p), os.path.abspath(root))
    if rel == os.curdir:
        return '/app'
    if rel.startswith(os.pardir) or os.path.isabs(rel):
        return p
    return '/app/' + rel.replace(os.sep, '/')


_bin, _plugins, _data = gemrb_layout(GEMRB)
GEMRB_BIN = os.path.abspath(os.environ.get('DS_GEMRB_BIN') or _bin)          # the gemrb executable
GEMRB_PLUGINS = os.path.abspath(os.environ.get('DS_GEMRB_PLUGINS') or _plugins)   # cfg PluginsPath
GEMRB_DATA = os.path.abspath(os.environ.get('DS_GEMRB_DATA') or _data)       # cfg GemRBPath: GUIScripts, demo, ...
# a Flatpak GemRB (installer-gemrb-flatpak): the build reads its files on the host, the cfg names them as the
# sandbox sees them, and the game runs through `flatpak run` (install.launch_command)
GEMRB_FLATPAK = flatpak_app(GEMRB)
GEMRB_CFG_DATA = sandbox_path(GEMRB_DATA, GEMRB) if GEMRB_FLATPAK else GEMRB_DATA
GEMRB_CFG_PLUGINS = sandbox_path(GEMRB_PLUGINS, GEMRB) if GEMRB_FLATPAK else GEMRB_PLUGINS
# the same GemRB source built without OpenGL (-DOPENGL_BACKEND=None): harness.py runs window-free scenarios on it
# with SDL's dummy video driver, no window and no GPU (harness-dummy-video). Used only while its SOURCE.txt names
# the same commit as GEMRB's (gemrb_build.source_commit). Override: DS_GEMRB_NOGL ("" turns the mode off)
GEMRB_NOGL = os.environ.get('DS_GEMRB_NOGL', os.path.join(ROOT, 'gemrb-build', 'ship-096-nogl-install'))
GEMRB_NOGL = os.path.abspath(GEMRB_NOGL) if GEMRB_NOGL else ''
# a CPython 3.10 DLLs folder (_ctypes.pyd + libffi): GemRB's embedded python310 ships no _ctypes, and DSHarness
# needs ctypes to push SDL input events itself on a window-free run (harness-input-in-game). Test-only, never
# shipped. Override: DS_PY310_DLLS ("" turns in-game input off)
PY310_DLLS = os.environ.get('DS_PY310_DLLS', os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Python',
                                                          'Python310', 'DLLs'))
DEMO = os.path.join(GEMRB_DATA, 'demo')
GAMES = os.path.join(ROOT, 'games')
DS1_DATA = os.path.abspath(os.environ.get('DS_DS1') or os.path.join(GAMES, 'Dark Sun'))   # the original games (read only)
DS2_DATA = os.path.abspath(os.environ.get('DS_DS2') or os.path.join(GAMES, 'Dark Sun 2'))
SRC = os.path.join(CHECKOUT, 'gemrb')                  # our hand-written port content
OUT = os.path.abspath(os.environ.get('DS_OUT') or os.path.join(CHECKOUT, 'build'))
GAME = os.path.join(OUT, 'ds1')
OVR = os.path.join(GAME, 'override')
LOG = os.path.join(GAME, 'GemRB.log')                  # Logging.cpp writes it to GamePath
CACHE = os.path.join(OUT, 'cache')
SAVES = os.path.join(OUT, 'saves')
PLAYLOGS = os.path.join(OUT, 'playlogs')
HARNESS = os.path.join(OUT, 'harness')                 # current/ (DSHarness.py finds it as ../../../harness)
GUI = os.path.join(OUT, 'gui')                         # GUIScriptsPath: GUI/GUIScripts/{*.py, darksun/}
CFG = os.path.join(OUT, 'darksun-ds1.cfg')
TEST_CFG = os.path.join(OUT, 'darksun-ds1-test.cfg')
WORK = os.path.abspath(os.environ.get('DS_WORK') or os.path.join(CHECKOUT, 'work'))
SPRITE3D = os.path.abspath(os.environ.get('DS_SPRITE3D') or os.path.join(CHECKOUT, 'art', 'sprite3d'))
EXTRACT = _first('DS_EXTRACT', 'extract')
REF = _first('DS_REF', 'ref')
RECORDS = os.path.join(EXTRACT, 'ds1', 'records')
DS2_RECORDS = os.path.join(EXTRACT, 'ds2', 'records')  # dump_records.py over DS2_DATA
DS2_SRCDIR = os.path.join(WORK, 'ds2', 'src')          # DS2 Stage A output (tools/build_ds2.py)


class Layout:
    """One game's Stage B paths: build_game.compile_game(layout) reads src + patches and writes game + cfgs."""
    def __init__(self, name, cache, saves, gui):
        self.name = name                                   # 'ds1' or 'ds2'
        self.src = os.path.join(WORK, name, 'src')         # Stage A output
        self.merged = os.path.join(WORK, name, 'merged')   # Stage B input: src + patches
        self.patches = os.path.join(CHECKOUT, 'patches', name)
        self.game = os.path.join(OUT, name)
        self.ovr = os.path.join(self.game, 'override')
        self.log = os.path.join(self.game, 'GemRB.log')
        self.cache, self.saves, self.gui = cache, saves, gui
        self.cfg = os.path.join(OUT, f'darksun-{name}.cfg')
        self.test_cfg = os.path.join(OUT, f'darksun-{name}-test.cfg')
        # build stamps (buildstamp.py): Stage A beside its output, Stage B in OUT (DS1's keeps its old name)
        self.stamp_a = os.path.join(WORK, name, 'buildstamp-a.json')
        self.stamp_b = os.path.join(OUT, 'BUILD_STAMP.json' if name == 'ds1' else f'BUILD_STAMP-{name}.json')


# DS1 keeps the names above; DS2 gets its own cache, saves and GUIScripts so the two games never mix
DS1 = Layout('ds1', CACHE, SAVES, GUI)
DS2 = Layout('ds2', os.path.join(OUT, 'cache-ds2'), os.path.join(OUT, 'saves-ds2'), os.path.join(OUT, 'gui-ds2'))
assert (DS1.game, DS1.ovr, DS1.log, DS1.cfg, DS1.test_cfg, DS1.src) == (GAME, OVR, LOG, CFG, TEST_CFG,
                                                                         os.path.join(WORK, 'ds1', 'src'))
assert DS2.src == DS2_SRCDIR
assert DS1.stamp_b != DS2.stamp_b and DS1.stamp_a != DS2.stamp_a
IS_RELEASE = not os.path.exists(os.path.join(CHECKOUT, '.git'))   # an unpacked release (install.is_dev_checkout)
# a checkout shares ROOT/fluidsynth; a release keeps it in the per-user folder, never beside the unpacked release
# (installer-fluidsynth-user-dir: ROOT is then e.g. the player's Downloads)
FLUIDSYNTH = os.path.abspath(os.environ.get('DS_FLUIDSYNTH_DIR')
                             or os.path.join(user_data_dir() if IS_RELEASE else ROOT, 'fluidsynth'))
# machine-wide cap on GemRB instances harness.py runs at once, across all sessions and worktrees
# (harness-instance-cap; calibration in .okf/testing/harness-instance-cap.md). Override: DS_GEMRB_SLOTS
GEMRB_SLOTS_DIR = os.path.join(MAIN, 'work', 'gemrb-slots')
GEMRB_SLOTS = int(os.environ.get('DS_GEMRB_SLOTS') or 16)   # 16 since the 30 fps cap (harness-slots-recalibrate-fps)
# machine-wide cap on the sessions of all running workers.py together (worker-resource-scheduler, tools/resources.py;
# 10 = the most workers ever started at once). Override: DS_SESSION_SLOTS
SESSION_SLOTS_DIR = os.path.join(MAIN, 'work', 'session-slots')
SESSION_SLOTS = int(os.environ.get('DS_SESSION_SLOTS') or 10)


if __name__ == '__main__':
    for k in ('CHECKOUT', 'MAIN', 'IS_WORKTREE', 'ROOT', 'GEMRB', 'GEMRB_BIN', 'GEMRB_PLUGINS', 'GEMRB_DATA', 'DS1_DATA', 'DS2_DATA', 'OUT', 'GUI', 'CFG', 'WORK', 'EXTRACT', 'REF', 'FLUIDSYNTH'):
        print(f'{k:13} {globals()[k]}')
