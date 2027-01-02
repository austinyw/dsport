"""Free disk space: refuse a build or a new worktree that cannot fit, and delete finished leftovers
(build-disk-space-preflight, 2026-12-17: D: ran full with 16 worktrees open and a DS2 Stage B failed on it after a
77 min Stage A).

  refuse()          exits with the free and needed GB and the size of every worktree, code REFUSED (4), which
                    session.py gate names. Never deletes anything.
  stage_a(lay)      decorator of both extract()s: clears a dead Stage A's src.next, checks, and deletes its own
                    src.next when it fails. Stage B can reclaim a stale merged tree before refusal.
  link_or_copy()    merge_patches hard-links src where possible. After a src swap these can be the last links.
  clear_prove()     session.py gate, once passed: the --prove copy of main's game.

usage: diskspace.py             free space and the size of every worktree (session.py worktrees adds their claims)
       diskspace.py --selftest
"""
import functools, glob, json, os, shutil, subprocess, sys, threading

import buildlock, paths, worker_run

GB = 1024 ** 3
RESERVE_CAP = 20.0  # GiB per drive across all other reservations
# what a stage writes, in GB (measured 2026-12-17)
SRC = {'ds1': 1.7, 'ds2': 1.1}
GAME = {'ds1': 1.6, 'ds2': 1.6}
WORKTREE = sum(SRC.values()) + sum(GAME.values())     # a new worktree: both Stage A seeds, then both games
MARGIN = 1.0                                          # caches, logs, saves and what other sessions write meanwhile
REFUSED = 4        # exit code of a refusal (gate-disk-refusal-message): rc 1 reads as a build killed from outside
GAME_DIRS = ('override', 'music', 'movies', 'sounds', 'data')     # what Stage B clears before it writes
CHECKOUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESERVATIONS = os.path.join(paths.MAIN, 'work', 'disk-reservations')
_mutex = threading.Lock()


def _parent(path):
    """The nearest existing folder at or above path."""
    path = os.path.abspath(path)
    while not os.path.isdir(path) and os.path.dirname(path) != path:
        path = os.path.dirname(path)
    return path


def free(path):
    """Free GB on the drive that holds path (which need not exist yet)."""
    return shutil.disk_usage(_parent(path)).free / GB


def size(path, links=True):
    """GB of the files under path; junctions and symlinks are not followed. links=False leaves out hard-linked files
    (it needs a slower os.stat each)."""
    total, todo = 0, [path]
    while todo:
        try:
            with os.scandir(todo.pop()) as it:
                for e in it:
                    try:
                        if e.is_symlink() or getattr(e, 'is_junction', bool)():
                            continue
                        if e.is_dir():
                            todo.append(e.path)
                        elif links:
                            total += e.stat().st_size
                        else:
                            st = os.stat(e.path)
                            total += st.st_size if st.st_nlink < 2 else 0
                    except OSError:         # deleted meanwhile
                        pass
        except OSError:
            pass
    return total / GB


def worktree_size(wt):
    """GB a worktree takes; its work/<game>/merged counts only where it is not hard-linked to src."""
    merged = glob.glob(os.path.join(glob.escape(wt), 'work', '*', 'merged'))
    return size(wt) - sum(size(m) - size(m, links=False) for m in merged)


def worktrees():
    """Paths of this repo's worktrees, without the main checkout (git lists it first); [] outside a git checkout."""
    if not os.path.exists(os.path.join(CHECKOUT, '.git')):
        return []                                         # an unpacked release
    try:
        r = subprocess.run(['git', '-C', CHECKOUT, 'worktree', 'list', '--porcelain'], capture_output=True, text=True)
    except OSError:
        return []
    found = [line[9:].strip() for line in r.stdout.splitlines() if line.startswith('worktree ')]
    return [os.path.normpath(w) for w in found[1:] if os.path.isdir(w)]


def worktree_lines():
    """One line per worktree, the largest first."""
    sizes = sorted(((worktree_size(w), w) for w in worktrees()), reverse=True)
    return [f'  {gb:5.1f} GB  {w}' for gb, w in sizes]


def _drive(path):
    return os.stat(_parent(path)).st_dev


def shortage(needs, reserved=None):
    """needs: [(path, GB)]. '' when every drive has its sum plus MARGIN free, else what is free and what is needed."""
    drives = {}
    for path, gb in needs:
        p = _parent(path)
        drive = _drive(p)
        first, total = drives.get(drive, (p, 0))
        drives[drive] = (first, total + gb)
    errors = []
    for drive, (p, gb) in drives.items():
        held = min(RESERVE_CAP, (reserved or {}).get(drive, 0))
        total = held + gb + MARGIN
        have = free(p)
        if have < total:
            errors.append(f'{have:.1f} GB free, {total:.1f} GB needed on the drive of {p} '
                          f'({held:.1f} reserved + {gb:.1f} requested + {MARGIN:.1f} margin)')
    return '; '.join(errors)


def _live(row):
    if 'lock' in row:
        return not worker_run.dead(row['pid']) and buildlock.busy(row['lock'])
    run = row['run']
    if not os.path.isfile(run) or worker_run.gone(run):
        return False
    # A supervisor can die between start and spawning its first session.
    rec = worker_run._read(run)
    return 'session' in rec or not worker_run.dead(rec.get('supervisor', (0, None)))


def _remaining(row):
    """Credit only stamped worker outputs already reflected in free space.

    Keep the original needs for older processes. claim() records the work root
    first and the build root second for each game, including in existing ledgers.
    Cache measurements by build stamp so admissions don't repeatedly walk every
    worker's files. A partial build earns only the bytes it actually wrote.
    """
    seen = set()
    for game, root, gb in row['needs']:
        if not game or 'lock' in row:
            yield game, root, gb
            continue
        lay = paths.DS1 if game == 'ds1' else paths.DS2
        folder = os.path.join(root, game)
        if game not in seen:
            seen.add(game)
            stamp = os.path.join(folder, os.path.basename(lay.stamp_a))
            dirs = [os.path.join(folder, 'src')]
        else:
            stamp = os.path.join(root, os.path.basename(lay.stamp_b))
            dirs = [os.path.join(folder, d) for d in GAME_DIRS]
        cache = row.setdefault('measured', {})
        try:
            modified = os.stat(stamp).st_mtime_ns
        except OSError:
            cache.pop(stamp, None)
        else:
            present = [d for d in dirs if os.path.isdir(d)]
            version = [modified, present]
            if stamp not in cache or cache[stamp][0] != version:
                cache[stamp] = [version, sum(size(d) for d in present)]
            gb = max(0, gb - cache[stamp][1])
        yield game, root, gb


def _reserved(rows):
    """A worker already budgeted for its builds. Count the larger of queued and
    active bytes per checkout, game and drive. Independent builds add up."""
    groups = {}
    for row in rows:
        for game, path, gb in _remaining(row):
            key = row['wt'], game, _drive(path)
            pair = groups.setdefault(key, [0, 0])
            pair['lock' in row] += gb
    totals = {}
    for (_, _, drive), pair in groups.items():
        totals[drive] = totals.get(drive, 0) + max(pair)
    return totals


def admit(wt, needs, *, run=None, lock=None, stages=None):
    """Check and publish together. Only live worker runs and held build locks
    reserve space. A repeated stage replaces its own estimate under the lock."""
    wt = os.path.normcase(os.path.abspath(wt))
    ledger = os.path.join(RESERVATIONS, 'live.json')
    with _mutex, buildlock.held(RESERVATIONS, 'disk admission', poll=.05, name='.admit.lock'):
        rows = []
        if os.path.exists(ledger):
            with open(ledger, encoding='utf-8') as f:
                rows = [r for r in json.load(f) if _live(r)]
        if lock:
            if stages == 'a' and any(r.get('lock') == lock and r.get('stages') == 'ab'
                                     and r['needs'][0][0] == needs[0][0] for r in rows):
                return ''  # the outer check already reserved the entire A+B peak
            rows = [r for r in rows if r.get('lock') != lock]
        if run:
            rows = [r for r in rows if r.get('run') != run]
        row = dict(wt=wt, needs=needs)
        if lock:
            row.update(lock=lock, stages=stages, pid=[os.getpid(), worker_run.created(os.getpid())])
        elif run:
            row.update(run=run)
        # A build spends its checkout's allowance. Its sibling gate build still
        # counts, but seeds and completed stages are already in the free reading.
        reserved = _reserved(r for r in rows if r['wt'] != wt or 'lock' in r)
        short = shortage([(p, gb) for _, p, gb in _remaining(row)], reserved)
        if not short and (lock or run):
            with open(ledger + '.tmp', 'w', encoding='utf-8') as f:
                json.dump(rows + [row], f)
            os.replace(ledger + '.tmp', ledger)
        return short


def claim(wt, run=None):
    # Claims and run records stay on main even with redirected worktrees and outputs.
    needs = [('', wt, 0), ('', RESERVATIONS, 0)]
    for env, folder, sizes in [('DS_WORK', 'work', SRC), ('DS_OUT', 'build', GAME)]:
        root = os.environ.get(env) or os.path.join(wt, folder)
        needs.extend((game, os.path.abspath(root), gb) for game, gb in sizes.items())
    return admit(wt, needs, run=run)


def refuse(what, short):
    print(f'NO DISK SPACE for {what}: {short}. Nothing was changed.', flush=True)    # sizing takes a while
    lines = worktree_lines()
    text = f'{what} refused: {short}' + ('\nworktrees (session.py finish or drop removes one):\n' + '\n'.join(lines)
                                         if lines else '')
    print(text, file=sys.stderr, flush=True)     # an int exit code prints nothing, unlike sys.exit(text)
    raise Refused(text)


class Refused(SystemExit):
    """sys.exit(text) with exit code REFUSED instead of 1: str() is the text (refuse() prints it first)."""
    def __init__(self, text):
        super().__init__(text)
        self.code = REFUSED

    def __str__(self):
        return self.args[0]


def build_needs(lay, stages):
    """[(path, GB)] that Stage 'a', 'b' or 'ab' of lay adds at its peak. Stage A writes src.next beside the old src,
    which goes at the swap; Stage B clears the old game first. `ab` is judged as a whole before Stage A starts."""
    src = (lay.src, SRC[lay.name])
    if 'b' not in stages:
        return [src]
    game = max(0, GAME[lay.name] - sum(size(os.path.join(lay.game, d)) for d in GAME_DIRS))
    if 'a' not in stages:
        return [(lay.game, game)]
    if os.stat(_parent(lay.src)).st_dev == os.stat(_parent(lay.game)).st_dev:
        return [(lay.src, max(src[1], max(0, src[1] - size(lay.src)) + game))]
    return [src, (lay.game, game)]


def clear_next(lay):
    """Delete a Stage A output that was never swapped in. The caller holds WORK's build lock, so no build writes it."""
    shutil.rmtree(lay.src + '.next', ignore_errors=True)


def before_build(lay, stages):
    clear_next(lay)
    needs = [(lay.name, p, gb) for p, gb in build_needs(lay, stages)]
    lock = buildlock.current_build()
    short = admit(CHECKOUT, needs, lock=lock, stages=stages)
    if short and 'b' in stages and os.path.isdir(lay.merged):
        # merge_patches would discard this tree anyway. Recheck actual free
        # space and reservations since links still in src release no data.
        shutil.rmtree(lay.merged)
        short = admit(CHECKOUT, needs, lock=lock, stages=stages)
    if short:
        refuse(f'{lay.name} Stage {" + ".join(stages.upper())}', short)


def stage_a(lay):
    def wrap(extract):
        @functools.wraps(extract)
        def run(*a, **k):
            before_build(lay, 'a')
            try:
                return extract(*a, **k)
            except BaseException:
                clear_next(lay)
                raise
        return run
    return wrap


def link_or_copy(src, dst):
    """shutil.copytree's copy_function: a hard link, or a copy where the file system has none."""
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def clear_prove(out):
    """Delete out/prove-base, harness.py --prove's copy of main's game. Its junctions into main's build are removed as
    links first, its stamps before the rest: a half-deleted copy is made again. Returns the GB it held."""
    base = os.path.join(out, 'prove-base')
    if not os.path.isdir(base):
        return 0
    held = size(base)
    for stamp in glob.glob(os.path.join(glob.escape(base), 'BUILD_STAMP*.json')):
        os.remove(stamp)
    for root, dirs, _ in os.walk(base):
        for d in list(dirs):
            p = os.path.join(root, d)
            if os.path.isjunction(p):
                os.rmdir(p)
                dirs.remove(d)
    shutil.rmtree(base, ignore_errors=True)
    return held - size(base)


def _reservation_checks(tmp, ok):
    from unittest.mock import patch
    from concurrent.futures import ThreadPoolExecutor
    me = sys.modules[__name__]
    a, b = [os.path.join(tmp, name) for name in ('one', 'two')]
    runs = [p + '.run' for p in (a, b)]
    held = {_drive(tmp): 76.0}
    with patch.object(me, 'free', return_value=80.5):
        ok('busy workers share a capped reserve', not shortage([(tmp, 5.1)], held))
    with patch.object(me, 'free', return_value=26.0):
        ok('cap preserves request and margin', not shortage([(tmp, 5)], held)
           and '20.0 reserved + 5.1 requested + 1.0 margin' in shortage([(tmp, 5.1)], held))
    for run in runs:
        worker_run.begin(run)
    with patch.object(me, 'free', lambda p: WORKTREE + MARGIN):
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(claim, (a, b), runs))
        ok('only one competing worker fits', sorted(map(bool, results)) == [False, True])
        winner = results.index('')
        wt, run = (a, b)[winner], runs[winner]
        with buildlock.held(wt):
            lock = buildlock.current_build()
            ok('build spends its own queued budget', not admit(wt, [('ds1', wt, 3.3)], lock=lock, stages='ab'))
            worker_run.end(run, True)
            admit(wt, [('ds1', wt, 1.7)], lock=lock, stages='a')
            ok('cancelled worker leaves active A+B covered during A',
               bool(admit(tmp, [('ds2', tmp, 3)])))
        ok('unlock and cancellation reclaim both', not claim(a))
        worker_run.begin(run)
        claim(wt, run)
        worker_run.discard(run)
        ok('discarded worker releases capacity', not claim(tmp))
        # Reproduce a live worker with a seed and a partial game. Its files
        # already reduced free space, and only the remaining growth competes.
        worker_run.begin(run)
        claim(wt, run)
        src = os.path.join(wt, 'work', 'ds1')
        out = os.path.join(wt, 'build')
        os.makedirs(os.path.join(src, 'src'))
        os.makedirs(os.path.join(out, 'ds1', 'override'))
        seed = os.path.join(src, os.path.basename(paths.DS1.stamp_a))
        built = os.path.join(out, os.path.basename(paths.DS1.stamp_b))
        for stamp in (seed, built):
            with open(stamp, 'w') as f:
                f.write('{}')
        with patch.object(me, 'size', lambda p: 1.7 if p.endswith('src') else 0.8), \
                patch.object(me, 'free', lambda p: 10.5):
            ok('credit seed and partial output on admission', not claim(tmp))
            with patch.object(me, 'free', lambda p: 4.5):
                ok('resume uses remaining growth', not claim(wt, run))
            with buildlock.held(wt):
                admit(wt, [('ds1', wt, 1.7)], lock=buildlock.current_build(), stages='a')
                with patch.object(me, 'size', side_effect=AssertionError('rescanned unchanged outputs')):
                    ok('active rebuild peak still counts', '4.4 reserved' in claim(tmp))
            os.remove(built)
            ok('removed stamp restores game allowance', '4.3 reserved' in claim(tmp))
        worker_run.discard(run)
        worker_run.begin(run)
        claim(wt, run)
        with patch.object(worker_run, 'dead', return_value=True):
            ok('supervisor died before spawning a session', not claim(tmp))
        worker_run.discard(run)
        with patch.object(me, '_drive', lambda p: int(p == a)):
            ok('split drives each keep state margin', not admit(tmp, [('ds1', a, 6), ('ds2', b, 6)])
               and bool(admit(tmp, [('ds1', a, 6.1), ('ds2', b, 1)])))
        # A killed builder cannot execute Python cleanup. Its lock file remains.
        code = ('import buildlock, diskspace as d, sys\n'
                'd.RESERVATIONS, wt = sys.argv[1:]\n'
                'd.free = lambda p: 7\n'
                'with buildlock.held(wt):\n'
                '    assert not d.admit(wt, [("ds1", wt, 3)], lock=buildlock.current_build())\n'
                '    print("ready", flush=True)\n'
                '    input()')
        with subprocess.Popen([sys.executable, '-c', code, RESERVATIONS, a], cwd=os.path.dirname(__file__),
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                ok('live builder blocks another process', child.stdout.readline().strip() == b'ready'
                   and bool(claim(b)))
            finally:
                child.kill()
        ok('crashed builder releases capacity', not claim(b))


def selftest():
    """The real build entry points on throwaway folders with a faked free space."""
    import contextlib, io, tempfile
    from unittest.mock import patch
    import buildstamp
    with patch.object(buildstamp, 'snapshot', return_value={}):
        import build_ds2, build_game
    fails, codes = [], []

    def ok(name, good, said=''):
        print(('ok   ' if good else 'FAIL ') + name + ('' if good else f': {said}'))
        if not good:
            fails.append(name)

    def put(path, text='x'):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as f:
            f.write(text)

    def run(fn, *a):
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                fn(*a)
        except (SystemExit, RuntimeError) as e:
            codes.append(getattr(e, 'code', None))
            return str(e)
        return ''

    def boom(*_a, **_k):
        put(left)  # simulate output synchronously, before any art jobs are started
        raise RuntimeError('boom')

    me = sys.modules[__name__]
    with tempfile.TemporaryDirectory() as tmp, patch.object(me, 'RESERVATIONS', os.path.join(tmp, 'ledger')):
        _reservation_checks(tmp, ok)
        for lay, mod, srcdir in ((paths.DS1, build_game, 'SRCDIR'), (paths.DS2, build_ds2, 'DS2_SRCDIR')):
            n, work = lay.name, os.path.join(tmp, lay.name, 'work')
            at = {'src': os.path.join(work, n, 'src'), 'merged': os.path.join(work, n, 'merged'),
                  'patches': os.path.join(tmp, n, 'patches'), 'game': os.path.join(tmp, n, 'build', n),
                  'stamp_b': os.path.join(tmp, n, 'build', 'stamp.json')}
            put(os.path.join(at['src'], 'game.yaml'), 'old'); put(os.path.join(at['src'], 'a', 'b.txt'), 'src')
            put(os.path.join(at['patches'], 'a', 'b.txt'), 'patch')
            old = [os.path.join(at['game'], 'override', 'x.cre'), at['stamp_b']]
            for p in old:
                put(p)
            kept = lambda: all(os.path.isfile(p) for p in old) and open(os.path.join(at['src'], 'game.yaml')).read() == 'old'
            left = os.path.join(at['src'] + '.next', 'dead')
            with patch.multiple(lay, **at), patch.object(build_game, 'WORK', work), patch.object(mod, srcdir, at['src']), \
                    patch.object(me, 'worktrees', lambda: [os.path.join(tmp, n)]), \
                    patch.object(build_game.buildslots, 'stage_start', boom):
                stale = os.path.join(lay.merged, 'm')
                put(stale)
                with patch.object(me, 'free', lambda p: 0.3 if os.path.exists(stale) else 3.0):
                    said = run(before_build, lay, 'b')
                    ok(f'{n} Stage B fits after clearing a stale copy', not said and kept()
                       and not os.path.exists(lay.merged), said)
                os.makedirs(lay.merged)
                os.link(os.path.join(lay.src, 'game.yaml'), stale)
                # One byte short. Counting even the three linked bytes would admit this build.
                almost = build_needs(lay, 'b')[0][1] + MARGIN - 1 / GB
                with patch.object(me, 'free', lambda p: almost):
                    said = run(before_build, lay, 'b')
                    ok(f'{n} shared link earns no space credit', 'refused' in said and kept()
                       and not os.path.exists(lay.merged), said)
                put(stale)
                with patch.object(me, 'free', lambda p: 0.3):
                    said = run(build_game.compile_game, lay)
                    ok(f'{n} Stage B refused with the sizes, previous game kept', kept() and '0.3 GB free, 2.6 GB needed'
                       in said and f'GB  {os.path.join(tmp, n)}' in said, said)
                    said = run(mod.extract)
                    ok(f'{n} Stage A refused, previous output kept', kept()
                       and f'0.3 GB free, {SRC[n] + MARGIN:.1f} GB needed' in said, said)
                with patch.object(me, 'free', lambda p: SRC[n] + MARGIN + 0.1):
                    said = run(before_build, lay, 'ab')
                    ok(f'{n} A + B refused up front when only A fits', kept() and 'refused' in said, said)
                    put(left)
                    said = run(mod.extract)
                    ok(f'{n} failed Stage A deletes src.next, keeps src', said == 'boom' and kept()
                       and not os.path.exists(at['src'] + '.next'), said)
                count = build_game.merge_patches(lay)
                read = lambda d: open(os.path.join(at[d], 'a', 'b.txt')).read()
                ok(f'{n} merged links src and a patch leaves src alone', count == 1 and read('merged') == 'patch'
                   and read('src') == 'src' and os.path.samefile(*(os.path.join(at[d], 'game.yaml')
                                                                   for d in ('src', 'merged'))))
                ok(f'{n} worktree size counts linked files once', round(worktree_size(os.path.join(tmp, n, '')) * GB)
                   == round(size(os.path.join(tmp, n)) * GB) - len('old'))
        ok('every refusal exits with REFUSED, not 1', codes.count(REFUSED) == 8, codes)
        r = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import diskspace; '
                            'diskspace.worktrees = list; diskspace.refuse("x", "0.1 GB free")',
                            os.path.dirname(os.path.abspath(__file__))], capture_output=True, text=True)
        ok('a refused process exits 4 and prints the refusal', r.returncode == REFUSED == 4
           and 'x refused: 0.1 GB free' in r.stderr, (r.returncode, r.stderr))
        # a rebuild over a whole game needs no new space for it
        with patch.object(me, 'size', lambda p, **k: 1.0):
            ok('the game Stage B clears counts as free', build_needs(paths.DS1, 'b')[0][1] == 0)
        out, main_data = os.path.join(tmp, 'out'), os.path.join(tmp, 'main', 'data')
        put(os.path.join(main_data, 'x.cbf')); put(os.path.join(out, 'prove-base', 'ds1', 'override', 'y'))
        put(os.path.join(out, 'prove-base', 'BUILD_STAMP.json')); put(os.path.join(out, 'prove.json'))
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(main_data, os.path.join(out, 'prove-base', 'ds1', 'data'))
        clear_prove(out)
        ok('clear_prove deletes the copy only', not os.path.exists(os.path.join(out, 'prove-base'))
           and os.path.isfile(os.path.join(main_data, 'x.cbf')) and os.path.isfile(os.path.join(out, 'prove.json')))
    sys.exit(f'{len(fails)} selftest failure(s): {", ".join(fails)}' if fails else 0)


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import diskspace                              # the module the builds import, not __main__
        diskspace.selftest()
    print(f'{free(CHECKOUT):.1f} GB free on the drive of {CHECKOUT}')
    print('\n'.join(worktree_lines()))
