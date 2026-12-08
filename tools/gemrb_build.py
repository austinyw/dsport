"""Configure, build and install GemRB from a source tree, with debug symbols (.pdb next to each binary).

Usage: gemrb_build.py <source> <name> [--config RelWithDebInfo] [--only configure|build|install|test] [-D...]
  <source>  a GemRB source tree, normally a worktree of the clone: D:\\Downloads\\gemrb\\gemrb-wt\\<name>
  <name>    build dir ROOT\\gemrb-build\\<name>, install dir ROOT\\gemrb-build\\<name>-install
  -D...     extra CMake cache entries for configure (e.g. -DUSE_TRACY=ON)
--only test runs the unit tests of a build configured with -DUSE_TESTS=ON (not ctest, see run_tests),
  including the live-game suites (MapTest, GameTest, ...) that upstream compiles out on Windows
  (gemrb_live_tests.cmake; builds configured before 2026-12-03 need --only configure and build again).
Full output goes to ROOT\\gemrb-build\\<name>.log; the console gets one line per step plus errors.
Recipe and pitfalls: .okf/reference/gemrb-source-build.md. Never installs over the shipped GemRB.
"""
import argparse, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

CMAKE = r'C:\Program Files\CMake\bin\cmake.exe'  # 3.25; VS's bundled 3.31 breaks on a 3.25-configured tree
VCPKG_TOOLCHAIN = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\vcpkg\scripts\buildsystems\vcpkg.cmake'
BUILD_ROOT = os.path.join(paths.ROOT, 'gemrb-build')
VCPKG_INSTALLED = os.path.join(BUILD_ROOT, 'vcpkg_installed')
RUNTIME = os.path.join(BUILD_ROOT, 'runtime')   # DLLs taken from the shipped binary (use_shipped_runtime)
# The main checkout's copy, not this file's: CMake keeps the path in the build's cache, and a worktree's copy
# vanishes with the worktree, after which every later build of that GemRB fails to configure.
LIVE_TESTS_CMAKE = os.path.join(paths.MAIN, 'tools', 'gemrb_live_tests.cmake')
# Suites of the guarded files: all but SaveGameTest load the demo game through ../../tester.cfg; SaveGameTest
# skips unless tests/resources/saves/saveTesting.ini names real game folders.
LIVE_SUITES = ('MapTest', 'MovementTest', 'BumpTest', 'TraversabilityLiveTest', 'GameTest', 'SaveGameTest')


def run(cmd, log, step):
    t = time.time()
    with open(log, 'a', encoding='utf-8', errors='replace') as f:
        f.write(f'\n===== {step}: {subprocess.list2cmdline(cmd)}\n')
        f.flush()
        p = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    if p.returncode:
        errs = []
        with open(log, encoding='utf-8', errors='replace') as f:
            for line in f:
                if re.search(r'\berror\b|CMake Error|FAILED', line, re.I) and line.strip() not in errs:
                    errs.append(line.strip())
        print(f'{step} FAILED (exit {p.returncode}, {time.time() - t:.0f}s); log: {log}')
        for e in errs[-15:]:
            print('  ' + e[:300])
        sys.exit(1)
    print(f'{step} ok ({time.time() - t:.0f}s)')


def copy_pdbs(build, install):
    """Copy each linker .pdb from the build tree next to the installed .exe/.dll of the same name."""
    binaries = {}
    for root, _, files in os.walk(install):
        for fn in files:
            stem, ext = os.path.splitext(fn)
            if ext.lower() in ('.exe', '.dll'):
                binaries.setdefault(stem.lower(), []).append(root)
    pdbs = {}
    for root, _, files in os.walk(build):
        if '.dir' in root or 'CMakeFiles' in root:  # compiler pdbs (vc143.pdb, obj dirs), not linker ones
            continue
        for fn in files:
            stem, ext = os.path.splitext(fn)
            if ext.lower() == '.pdb' and stem.lower() in binaries:
                pdbs[stem.lower()] = os.path.join(root, fn)
    n = 0
    for stem, src in pdbs.items():
        for dest in binaries[stem]:
            shutil.copy2(src, dest)
            n += 1
    missing = sorted(s for s in binaries if s not in pdbs and os.path.isdir(os.path.join(install, 'plugins'))
                     and os.path.exists(os.path.join(install, 'plugins', s + '.dll')))
    print(f'pdbs ok ({n} copied' + (f'; plugins without a pdb: {", ".join(missing)}' if missing else '') + ')')


def use_shipped_runtime(install):
    """Replace vcpkg's SDL2.dll with the shipped binary's (kept in RUNTIME). Both are SDL 2.0.22, but with
    vcpkg's the harness's posted clicks miss: SDL's mouse stays at the window's top left on the hidden
    desktop, and 13 click scenarios fail. Cause: GetCursorPos fails off the input desktop and SDL's
    WM_MOUSELEAVE handler then reads an uninitialised POINT, whose garbage differs per build (real play on
    the input desktop is unaffected). vcpkg's copy stays next to it as SDL2.dll.vcpkg."""
    src = os.path.join(RUNTIME, 'SDL2.dll')
    if not os.path.isfile(src):
        shipped = os.path.join(paths.ROOT, 'SDL2.dll')   # the downloaded binary's, gone once it is deleted
        if not os.path.isfile(shipped):
            sys.exit(f'missing {src}: restore the shipped SDL2.dll (2.0.22) there, see '
                     '.okf/reference/gemrb-source-build.md')
        os.makedirs(RUNTIME, exist_ok=True)
        shutil.copy2(shipped, src)
    dest = os.path.join(install, 'SDL2.dll')
    if open(dest, 'rb').read() != open(src, 'rb').read():
        shutil.copy2(dest, dest + '.vcpkg')
        shutil.copy2(src, dest)
    print(f'SDL2.dll ok (shipped build from {RUNTIME})')


# Failures that unmodified master has on Windows; a run with only these passes. Test name -> reason.
KNOWN_FAILURES = {
    'VFSTest.MakeDirectories': 'MakeDirectories mkdirs the drive part "C:" first, which gives EACCES on the '
                               'system drive (D: gives EEXIST); %TEMP% is on C:',
    'VFSTest.RemoveDirectoryW': "same MakeDirectories bug (the name gets windows.h's W suffix)",
}


def fix_tester_cfg(build, config):
    """The live-game suites read ../../tester.cfg from the working folder, i.e. <build>/tester.cfg when run
    from <build>/gemrb/<config>. CMake writes PluginsPath = <build>/gemrb/plugins there, but a VS build puts
    the plugins in plugins/<config>, so the suites throw "Plugin Loading Failed". Point it at the config
    folder (configure rewrites the file, so this runs before every test run)."""
    cfg = os.path.join(build, 'tester.cfg')
    if not os.path.isfile(cfg):
        return
    plugins = os.path.join(build, 'gemrb', 'plugins', config).replace('\\', '/')
    text = open(cfg, encoding='utf-8').read()
    new = re.sub(r'^PluginsPath\s*=.*$', lambda _: f'PluginsPath = {plugins}', text, flags=re.M)
    if new != text:
        open(cfg, 'w', encoding='utf-8').write(new)


def run_tests(build, config, log):
    """Run every Test_*.exe as ctest would, but by full path. ctest cannot start Test_gemrb_core on a
    multi-config (VS) build: upstream registers it as `cmake -E env PATH=<build>/gemrb Test_gemrb_core`,
    a bare name that is only on PATH for single-config generators. The tests read tests/resources
    relative to the working folder, so they run from gemrb_core's folder."""
    bindir = os.path.join(build, 'gemrb', config)
    exes = sorted(f for f in os.listdir(bindir) if f.startswith('Test_') and f.endswith('.exe'))         if os.path.isdir(bindir) else []
    if not exes:
        sys.exit(f'no Test_*.exe in {bindir}: configure with -DUSE_TESTS=ON and build')
    fix_tester_cfg(build, config)
    live = {}
    env = dict(os.environ, PATH=os.pathsep.join([os.path.join(build, 'gemrb'), bindir, os.environ['PATH']]))
    t, passed, failed, bad = time.time(), 0, [], []
    for exe in exes:
        with open(log, 'a', encoding='utf-8', errors='replace') as f:
            f.write(f'\n===== test: {exe}\n')
            f.flush()
            p = subprocess.run([os.path.join(bindir, exe)], cwd=bindir, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            out = p.stdout.decode('utf-8', 'replace')
            f.write(out)
        m = re.search(r'^\[  PASSED  \] (\d+) test', out, re.M)
        passed += int(m.group(1)) if m else 0
        for n, suite in re.findall(r'^\[----------\] (\d+) tests? from ([\w/]+) \(', out, re.M):
            if suite.split('/')[-1] in LIVE_SUITES:
                live[suite] = int(n)
        names = re.findall(r'^\[  FAILED  \] (\S+)\s*$', out, re.M)   # summary lines (no timing)
        failed += names
        if p.returncode and not names or not m:
            bad.append(f'{exe} exit {p.returncode}')
    unknown = [n for n in failed if n not in KNOWN_FAILURES]
    for n in failed:
        print(f'  {"known" if n in KNOWN_FAILURES else "NEW"} failure {n}' +
              (f': {KNOWN_FAILURES[n]}' if n in KNOWN_FAILURES else ''))
    for b in bad:
        print(f'  CRASHED or no summary: {b}')
    print('  live suites: ' + (', '.join(f'{k} {v}' for k, v in sorted(live.items())) if live else
          'none (compiled out: reconfigure with this script, then build)'))
    ok = not unknown and not bad
    print(f'test {"ok" if ok else "FAILED"} ({len(exes)} exes, {passed} passed, {len(failed) - len(unknown)} '
          f'known failures, {len(unknown)} new, {time.time() - t:.0f}s); log: {log}')
    if not ok:
        sys.exit(1)


SOURCE_STAMP = 'SOURCE.txt'


def write_source_stamp(src, install, extra=()):
    """<install>/SOURCE.txt: the source commit (+ '-dirty' with local changes) and the extra -D options, so two
    installs of one tree can be checked to match (harness-dummy-video: ship-install and ship-nogl-install)."""
    head = subprocess.run(['git', '-C', src, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', src, 'status', '--porcelain', '--untracked-files=no'],
                           capture_output=True, text=True).stdout.strip()
    with open(os.path.join(install, SOURCE_STAMP), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'{head}{"-dirty" if dirty else ""}\n{" ".join(extra)}\n')


def source_commit(install):
    """The source commit an install was built from (SOURCE.txt), or None."""
    try:
        return open(os.path.join(install, SOURCE_STAMP), encoding='utf-8').readline().strip() or None
    except OSError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('source')
    ap.add_argument('name')
    ap.add_argument('--config', default='RelWithDebInfo')
    ap.add_argument('--only', choices=['configure', 'build', 'install', 'test'])
    args, extra = ap.parse_known_args()
    bad = [e for e in extra if not e.startswith('-D')]
    if bad:
        ap.error(f'unknown arguments: {bad}')
    src = os.path.abspath(args.source)
    if not os.path.isfile(os.path.join(src, 'CMakeLists.txt')):
        sys.exit(f'not a GemRB source tree (no CMakeLists.txt): {src}')
    build = os.path.join(BUILD_ROOT, args.name)
    install = os.path.join(BUILD_ROOT, args.name + '-install')
    if os.path.normcase(install) == os.path.normcase(os.path.abspath(paths.ROOT)):
        sys.exit(f'refusing to install over the shipped GemRB: {install}')
    os.makedirs(BUILD_ROOT, exist_ok=True)
    log = os.path.join(BUILD_ROOT, args.name + '.log')
    if args.only in (None, 'configure'):
        open(log, 'w').close()
    steps = [args.only] if args.only else ['configure', 'build', 'install']
    for step in steps:
        if step == 'configure':
            run([CMAKE, '-S', src, '-B', build, '-G', 'Visual Studio 17 2022', '-A', 'x64',
                 '-DSDL_BACKEND=SDL2', '-DOPENGL_BACKEND=OpenGL',   # as the shipped binary (renderer: opengl)
                 f'-DCMAKE_TOOLCHAIN_FILE={VCPKG_TOOLCHAIN}', '-DVCPKG_TARGET_TRIPLET=x64-windows',
                 f'-DVCPKG_INSTALLED_DIR={VCPKG_INSTALLED}', f'-DCMAKE_INSTALL_PREFIX={install}',
                 f'-DCMAKE_PROJECT_INCLUDE={LIVE_TESTS_CMAKE}',   # live-game tests on Windows too
                 *extra], log, step)
        elif step == 'build':
            run([CMAKE, '--build', build, '--config', args.config, '--', '/m', '/v:minimal', '/nologo'], log, step)
        elif step == 'test':
            run_tests(build, args.config, log)
        else:
            run([CMAKE, '--install', build, '--config', args.config], log, step)
            copy_pdbs(build, install)
            use_shipped_runtime(install)
            write_source_stamp(src, install, extra)
    if step != 'test':
        print(f'installed {install}' if 'install' in steps else f'build dir {build}')


if __name__ == '__main__':
    main()
