r"""Which sources a build was made from, so a stale build says so instead of crashing in the user's hands.

A stamp maps each build input file (tools/, gemrb/, patches/, working-tree content, untracked files included,
ignored ones not) to its git blob id. build_game.py writes one per stage, from a snapshot
taken when it starts (before its imports), so the stamp names what the build read, not what is on disk at its end:
  WORK/ds1/buildstamp-a.json      Stage A (the extracted sources: depend on tools/ only)
  OUT/BUILD_STAMP.json            Stage B (the game: all inputs now, plus Stage A's stamp under "a")
stale() compares them with this checkout; harness.py refuses a stale build and session.py finish rebuilds main.

usage: buildstamp.py [--quiet]   prints "build fresh" or "STALE: ..." (exit 1) for this checkout's build
"""
import json, os, shutil, subprocess, sys, tempfile

import paths

INPUTS = ('tools', 'gemrb', 'patches')
# not read by a build: changing them must not mark a build stale (or trigger a rebuild in session.py finish)
NOT_BUILD = ('tools/harness.py', 'tools/session.py', 'tools/mainbuild.py', 'tools/okf_tasks.py', 'tools/buildstamp.py',
             'tools/pdf_index.py', 'tools/run_capture.ps1', 'tools/clean_build.py', 'tools/portrait_gaps.py',
             'tools/gemrb_fullscreen_probe.py', 'tools/visible_watch.py', 'tools/play2scenario.py', 'tools/tracy/')
GUI_PREFIX = 'gemrb/GUIScripts/'   # the harness syncs these into a build itself
STAMP_A = os.path.join(paths.WORK, 'ds1', 'buildstamp-a.json')
STAMP_B = os.path.join(paths.OUT, 'BUILD_STAMP.json')


def _git(*args, env=None):
    r = subprocess.run(['git', *args], cwd=paths.CHECKOUT, capture_output=True, text=True, env=env)
    if r.returncode:
        raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def current():
    """{path: blob id} of the build inputs as they are on disk (a scratch index, so the real one is untouched)."""
    real = _git('rev-parse', '--path-format=absolute', '--git-path', 'index').strip()
    fd, idx = tempfile.mkstemp(prefix='dsstamp-', suffix='.idx')
    os.close(fd)
    try:
        if os.path.isfile(real):
            shutil.copyfile(real, idx)          # starts from the real index: only changed files get hashed
        else:
            os.remove(idx)
        env = dict(os.environ, GIT_INDEX_FILE=idx)
        dirs = [d for d in INPUTS if os.path.isdir(os.path.join(paths.CHECKOUT, d))]
        _git('add', '-A', '--', *dirs, env=env)
        tree = _git('write-tree', env=env).strip()
        out = _git('ls-tree', '-r', tree, '--', *dirs)
    finally:
        if os.path.exists(idx):
            os.remove(idx)
    files = {}
    for line in out.splitlines():
        meta, path = line.split('\t', 1)
        if not path.startswith(NOT_BUILD):
            files[path] = meta.split()[2]
    return files


def head():
    return _git('rev-parse', '--short', 'HEAD').strip()


def _read(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _write(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=0, sort_keys=True)


def clear(p):
    if os.path.exists(p):
        os.remove(p)


def snapshot():
    """The sources as they are now. build_game.py takes one before it imports the translator and stamps each stage
    with it: a file changed while the build runs (a merge into main mid-build) then leaves the build STALE."""
    return {'commit': head(), 'files': current()}


def write_a(snap=None):
    _write(STAMP_A, dict(snap or snapshot()))


def write_b(snap=None):
    _write(STAMP_B, dict(snap or snapshot(), a=_read(STAMP_A)))


def _diff(old, new, prefix=''):
    keys = {k for k in set(old) | set(new) if k.startswith(prefix)}
    return sorted(k for k in keys if old.get(k) != new.get(k))


def stale(ignore_gui=False):
    """None if this checkout's build matches its sources, else {'stage': 'ab' | 'b', 'why': text}.
    stage = what a rebuild needs. ignore_gui: GUIScripts changes alone do not count (the harness syncs them)."""
    if not os.path.isfile(os.path.join(paths.WORK, 'ds1', 'src', 'game.yaml')):
        return {'stage': 'ab', 'why': f'no Stage A output in {paths.WORK}'}
    cur = current()
    a = _read(STAMP_A)
    if not a:
        return {'stage': 'ab', 'why': 'Stage A output has no stamp (built before buildstamp.py)'}
    da = _diff(a['files'], cur, 'tools/')
    if da:
        return {'stage': 'ab', 'why': f'tools changed since Stage A ({a["commit"]}): {_few(da)}'}
    b = _read(STAMP_B)
    if not b:
        return {'stage': 'b', 'why': f'no game stamp {STAMP_B} (built before buildstamp.py, or never built)'}
    if (b.get('a') or {}).get('files') != a['files']:
        return {'stage': 'b', 'why': 'Stage A was rerun after the game was compiled'}
    db = [p for p in _diff(b['files'], cur) if not (ignore_gui and p.startswith(GUI_PREFIX))]
    if db:
        return {'stage': 'b', 'why': f'sources changed since the game was built ({b["commit"]}): {_few(db)}'}
    cfg = _cfg_game()
    if cfg and os.path.normcase(os.path.abspath(cfg)) != os.path.normcase(paths.GAME):
        return {'stage': 'b', 'why': f'{paths.CFG} points at another folder ({cfg})'}
    return None


def _cfg_game():
    try:
        for line in open(paths.CFG, encoding='utf-8', errors='replace'):
            if line.startswith('GamePath='):
                return line[9:].strip()
    except OSError:
        pass
    return None


def _few(files, n=4):
    return ', '.join(files[:n]) + (f' (+{len(files) - n} more)' if len(files) > n else '')


if __name__ == '__main__':
    s = stale()
    if s:
        print(f'STALE: {s["why"]} -> rebuild: build_game.py {s["stage"]}')
        sys.exit(1)
    if '--quiet' not in sys.argv:
        print(f'build fresh ({paths.GAME})')
