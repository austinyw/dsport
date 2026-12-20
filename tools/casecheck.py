"""Case-sensitive file name check for a Stage B run on Windows (DS_CASE_CHECK=1, case-sensitive-stage-b-check).

Windows' file system ignores case, Linux's does not: a tool that opens CLASSES.2DA where rules.write wrote
classes.2da passes every Windows build and stops a player's Linux install (linux-build-file-case). With
DS_CASE_CHECK=1, compile_game() wraps builtins.open, os.path.exists / isfile / isdir and os.listdir, in its own
process and in every Stage B pool worker, for paths under the given roots (work/<game>, build/<game>, the build's
GUIScripts and the GemRB data folder, gemrb/): a name whose case differs from the name in its folder's listing is
a hit (a read on Linux would miss the file, a write would add a second one). Hits are appended to a log file, so
the workers' reach the report; report() also lists any folder under the written roots holding two names that
differ only in case. Read a file another tool wrote through fsnames.ci_path, which looks the name up in the
listing, so it gives no hit.

    python tools/casecheck.py --selftest
"""
import builtins, os, sys

ENABLED = os.environ.get('DS_CASE_CHECK', '0') not in ('', '0')
_orig = {}
_state = {}                     # roots, log
_listing = {}                   # folder -> (its mtime, set of names); re-listed on a miss once the folder changed


def _names(d, fresh=False):
    """d's names (None: no folder). fresh: re-list if d changed since its listing (a name added since)."""
    old = _listing.get(d)
    if old is None or fresh or old[1] is None:
        try:
            m = os.stat(d).st_mtime_ns
        except OSError:
            _listing[d] = (None, None)
            return None
        if old is None or old[0] != m:
            try:
                _listing[d] = (m, set(_orig['listdir'](d)))
            except OSError:
                _listing[d] = (None, None)
    return _listing[d][1]


def _root_of(p):
    lp = os.path.normcase(p)
    for r in _state['roots']:
        lr = os.path.normcase(r)
        if lp == lr or lp.startswith(lr.rstrip(os.sep) + os.sep):
            return r
    return None


def mismatch(p):
    """The on-disk path if p (under a root) names an existing file or folder by another case, else None."""
    if not isinstance(p, (str, os.PathLike)):
        return None
    p = os.fspath(p)
    if isinstance(p, bytes):
        return None
    p = os.path.abspath(p)
    r = _root_of(p)
    if r is None:
        return None
    parts = os.path.relpath(p, r).split(os.sep)
    d, disk, bad = r, r, False
    for c in parts:
        if c in ('', '.'):
            continue
        names = _names(d)
        if names is None:
            return None                           # parent missing: nothing on disk to differ from
        if c not in names:
            names = _names(d, fresh=True) or set()
            if c not in names:
                hit = next((n for n in names if n.lower() == c.lower()), None)
                if hit is None:
                    return None                   # a new name: no file by any case
                c_disk, bad = hit, True
            else:
                c_disk = c
        else:
            c_disk = c
        d = os.path.join(d, c)
        disk = os.path.join(disk, c_disk)
    return disk if bad else None


def _record(what, p):
    try:
        disk = mismatch(p)
    except Exception:                             # the check never breaks the build
        return
    if disk is None:
        return
    f = sys._getframe(2)
    while f and f.f_code.co_filename == __file__:
        f = f.f_back
    where = []
    while f and len(where) < 2:                   # the call and its caller (Table's open, then who asked for it)
        where.append(f'{os.path.basename(f.f_code.co_filename)}:{f.f_lineno}')
        f = f.f_back
    where = ' < '.join(where) or '?'
    line = f'{what}\t{os.path.abspath(os.fspath(p))}\t{disk}\t{where}\n'
    with _orig['open'](_state['log'], 'a', encoding='utf-8') as fh:
        fh.write(line)


def install(roots, log):
    """Wrap the file calls in this process (also the ProcessPoolExecutor initializer of Stage B's workers)."""
    if _orig:
        return
    _state.update(roots=[os.path.abspath(r) for r in roots], log=log)
    _orig.update(open=builtins.open, exists=os.path.exists, isfile=os.path.isfile, isdir=os.path.isdir,
                 listdir=os.listdir)

    def open_(file, mode='r', *a, **k):
        _record(f'open:{mode}', file)
        return _orig['open'](file, mode, *a, **k)

    def wrap(name):
        def f(p, *a, **k):
            _record(name, p)
            return _orig[name](p, *a, **k)
        return f
    builtins.open = open_
    os.path.exists, os.path.isfile, os.path.isdir = wrap('exists'), wrap('isfile'), wrap('isdir')
    os.listdir = lambda p='.': (_record('listdir', p), _orig['listdir'](p))[1]


def uninstall():
    if not _orig:
        return
    builtins.open = _orig['open']
    os.path.exists, os.path.isfile, os.path.isdir = _orig['exists'], _orig['isfile'], _orig['isdir']
    os.listdir = _orig['listdir']
    _orig.clear()
    _listing.clear()


def duplicates(roots):
    """[(folder, [names])] for each folder under roots holding names that differ only in case."""
    out = []
    for r in roots:
        for d, dirs, files in os.walk(r):
            by = {}
            for n in dirs + files:
                by.setdefault(n.lower(), []).append(n)
            out += [(d, sorted(v)) for v in by.values() if len(v) > 1]
    return out


def report(log, written_roots):
    """Print the hits (one per requested path) and case-duplicate names; return their count."""
    hits = {}
    if os.path.isfile(log):
        for line in open(log, encoding='utf-8'):
            what, req, disk, where = line.rstrip('\n').split('\t')
            hits.setdefault((req, disk), (what, where))
    dups = duplicates([r for r in written_roots if os.path.isdir(r)])
    for (req, disk), (what, where) in sorted(hits.items()):
        print(f'  case: {what} {req} is {os.path.basename(disk)} on disk ({where})')
    for d, names in dups:
        print(f'  case: {d} holds {", ".join(names)}')
    print(f'  case check: {len(hits)} mismatched names, {len(dups)} case-duplicate names (log {log})')
    return len(hits) + len(dups)


def _probe(p):
    return os.path.isfile(p)


def selftest():
    import shutil, tempfile, paths
    os.makedirs(paths.OUT, exist_ok=True)
    t = tempfile.mkdtemp(prefix='casecheck-', dir=paths.OUT)
    try:
        return _selftest(t)
    finally:
        shutil.rmtree(t)


def _selftest(t):
    os.makedirs(os.path.join(t, 'Sub'))
    open(os.path.join(t, 'Sub', 'classes.2da'), 'w').write('x')
    log = os.path.join(t, 'hits.log')
    install([t], log)
    try:
        import fsnames
        ok = []
        ok.append(open(os.path.join(t, 'Sub', 'classes.2da')).read() == 'x')            # exact: no hit
        ok.append(os.path.isfile(fsnames.ci_path(os.path.join(t, 'Sub'), 'CLASSES.2DA')))  # ci_path: no hit
        os.path.exists(os.path.join(t, 'Sub', 'new.2da'))                                  # new name: no hit
        n0 = sum(1 for _ in _orig['open'](log)) if _orig['exists'](log) else 0
        open(os.path.join(t, 'sub', 'CLASSES.2DA')).read()                                 # two bad parts: hit
        os.path.isfile(os.path.join(t, 'Sub', 'Classes.2da'))                              # hit
        n1 = sum(1 for _ in _orig['open'](log))
    finally:
        uninstall()
    from concurrent.futures import ProcessPoolExecutor                                     # a Stage B worker
    with ProcessPoolExecutor(max_workers=1, initializer=install, initargs=([t], log)) as pool:
        pool.submit(_probe, os.path.join(t, 'SUB', 'classes.2da')).result()
    n2 = sum(1 for _ in open(log))
    ok += [n0 == 0, n1 == 2, n2 == 3]
    rows = open(log, encoding='utf-8').read().split('\n')
    ok.append(rows[0].split('\t')[2] == os.path.join(t, 'Sub', 'classes.2da'))
    print('selftest', 'ok' if all(ok) else f'FAILED {ok}')
    return all(ok)


if __name__ == '__main__':
    sys.exit(0 if selftest() else 1)
