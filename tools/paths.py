r"""Where dsport reads and writes, in one place, so two checkouts (git worktrees) can build and test side by side.

CHECKOUT  this checkout: the main dsport folder, or a worktree (default dsport/.claude/worktrees/<name>,
          or $DS_WORKTREES/<name>)
MAIN      the main checkout (= CHECKOUT outside a worktree)
VENV      the main checkout's Windows Python venv (.venv/Scripts/python.exe)
ROOT      the workspace root, the folder above MAIN (D:\Downloads\gemrb): games\, gemrb\ (the GemRB clone),
          gemrb-wt\ (its worktrees), gemrb-build\ (GemRB builds), profiles\ (layout: .okf/reference/repository-layout.md)
GEMRB     the GemRB install (read only: gemrb.exe, plugins, demo/, GUIScripts/)
          $DS_GEMRB, default: ROOT\gemrb-build\ship-install (our build of the ship branch: the shipped
          commit plus our pending fixes; end users run a released GemRB instead)
OUT       everything a build or a test run writes: $DS_OUT, default CHECKOUT/build
          OUT/ds1 game (GemRB.log lands here), cache, saves, playlogs, harness, gui/GUIScripts, both cfg files
WORK      intermediate sources (work/ds1/src): $DS_WORK, default CHECKOUT/work
DS1_DATA, DS2_DATA  the original games: $DS_DS1 / $DS_DS2, default ROOT/games/Dark Sun, ROOT/games/Dark Sun 2
EXTRACT   extracted SSI data, REF reference clones: $DS_EXTRACT / $DS_REF, default this checkout's folder
          if it exists, else the main checkout's (both are gitignored, so a new worktree has neither)
FLUIDSYNTH  FluidSynth (bin/) and the fallback GM soundfont, downloaded by tools/fetch_fluidsynth.py, shared by
          all checkouts: $DS_FLUIDSYNTH_DIR, default ROOT/fluidsynth (never committed)
"""
import os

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
        line = open(g, encoding='utf-8').read().strip()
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
GEMRB = os.path.abspath(os.environ.get('DS_GEMRB') or os.path.join(ROOT, 'gemrb-build', 'ship-install'))
DEMO = os.path.join(GEMRB, 'demo')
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
EXTRACT = _first('DS_EXTRACT', 'extract')
REF = _first('DS_REF', 'ref')
RECORDS = os.path.join(EXTRACT, 'ds1', 'records')
DS2_RECORDS = os.path.join(EXTRACT, 'ds2', 'records')  # dump_records.py over DS2_DATA
DS2_SRCDIR = os.path.join(WORK, 'ds2', 'src')          # DS2 Stage A output (tools/build_ds2.py)
FLUIDSYNTH = os.path.abspath(os.environ.get('DS_FLUIDSYNTH_DIR') or os.path.join(ROOT, 'fluidsynth'))


if __name__ == '__main__':
    for k in ('CHECKOUT', 'MAIN', 'IS_WORKTREE', 'ROOT', 'GEMRB', 'DS1_DATA', 'DS2_DATA', 'OUT', 'GUI', 'CFG', 'WORK', 'EXTRACT', 'REF', 'FLUIDSYNTH'):
        print(f'{k:11} {globals()[k]}')
