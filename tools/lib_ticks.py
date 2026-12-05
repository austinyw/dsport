"""Build and run tools/lib_ticks/logic_poc.cpp: GemRB's core as a library, stepping DS1 game ticks headless.

Usage: lib_ticks.py [--build-only] [area] [ticks] [action ...]
  e.g. lib_ticks.py D1RG03 15000 'SetGlobal("DS_AREA","GLOBAL",1042)' 'SetGlobalTimer("T","GLOBAL",30)'
Builds against the ship tree (gemrb-wt\\ship, its build gemrb-build\\ship) into build\\lib_ticks, writes
build\\lib_ticks\\poc.cfg (UseAsLibrary=1, the DS1 game of paths.GAME) and runs the driver with
paths.GEMRB on PATH for gemrb_core.dll. Prints the driver's "POC ..." lines; the full log is
build\\lib_ticks\\poc.log. Findings: task gemrb-library-logic-runner.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

CMAKE = r'C:\Program Files\CMake\bin\cmake.exe'
SHIP_SRC = os.path.join(paths.ROOT, 'gemrb-wt', 'ship')
SHIP_BUILD = os.path.join(paths.ROOT, 'gemrb-build', 'ship')
VCPKG_INC = os.path.join(paths.ROOT, 'gemrb-build', 'vcpkg_installed', 'x64-windows', 'include')
SRC = os.path.join(paths.HERE, 'lib_ticks')
OUT = os.path.join(paths.CHECKOUT, 'build', 'lib_ticks')   # this checkout's, even when DS_OUT names another game
EXE = os.path.join(OUT, 'RelWithDebInfo', 'logic_poc.exe')


def build():
    log = os.path.join(OUT, 'build.log')
    with open(log, 'w') as f:
        for cmd in ([CMAKE, '-S', SRC, '-B', OUT, '-G', 'Visual Studio 17 2022', '-A', 'x64',
                     f'-DGEMRB_SRC={SHIP_SRC}', f'-DGEMRB_BUILD={SHIP_BUILD}', f'-DVCPKG_INC={VCPKG_INC}'],
                    [CMAKE, '--build', OUT, '--config', 'RelWithDebInfo', '--', '/m', '/v:minimal', '/nologo']):
            if subprocess.call(cmd, stdout=f, stderr=subprocess.STDOUT):
                sys.exit(f'build failed, see {log}')


def write_cfg():
    cfg = os.path.join(OUT, 'poc.cfg')
    with open(cfg, 'w') as f:
        f.write('\n'.join([
            'GameType=darksun', f'GamePath={paths.GAME}', f'GemRBPath={paths.GEMRB}',
            f'PluginsPath={os.path.join(paths.GEMRB, "plugins")}',
            f'CachePath={os.path.join(OUT, "cache")}', f'SavePath={os.path.join(OUT, "saves")}',
            'UseAsLibrary=1', 'AudioDriver=none', 'MaxPartySize=4', '']))
    return cfg


def main():
    args = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    build()
    if args[:1] == ['--build-only']:
        return
    if not os.path.isdir(paths.GAME):
        sys.exit(f'no DS1 build at {paths.GAME}: run tools/build_game.py first (or set DS_OUT)')
    env = dict(os.environ, PATH=paths.GEMRB + os.pathsep + os.environ['PATH'])
    log = os.path.join(OUT, 'poc.log')
    with open(log, 'w') as f:
        rc = subprocess.call([EXE, write_cfg(), *args], stdout=f, stderr=subprocess.STDOUT, env=env)
    with open(log, errors='replace') as f:
        for line in f:
            if line.startswith('POC'):
                print(line.rstrip())
    if rc:
        sys.exit(f'logic_poc exited {rc:#x}, see {log}')


if __name__ == '__main__':
    main()
