r"""Keep main's game built from main's sources without making `session.py finish` wait (concurrent-main-rebuilds).

finish calls request(): it sets OUT/.rebuild.pending and starts a detached `mainbuild.py serve`, then returns.
One serve at a time holds OUT/.rebuild.lock (msvcrt/fcntl via buildlock.py; the OS drops it if the process dies):
  loop: take the pending flag; stale()? -> build_game.py <stage> into the staging OUT/.next (DS_OUT), then swap
  .next's ds1/ + gui/ + cfgs + BUILD_STAMP.json into OUT. Merges that land during a build set the flag again and
  get one more build at the end, not one each; a serve started while another runs exits at once (the running one
  rechecks the flag after it lets go of the lock, so no request is lost).
The game in OUT changes only by the swap: a failed build leaves main's previous game intact and playable. While
GemRB runs from OUT the swap waits (polls every 15 s, up to 24 h), and a newer merge meanwhile rebuilds .next first.
Stage A still writes main's work/ (WORK/.build.lock keeps other builds out); a failed Stage A leaves no Stage A stamp,
so the next serve reruns it.

Baseline (scoped-baseline): once main's game is up to date, serve also runs `harness.py --all` on it when the game
or the scenarios (tests/, tools/harness.py) changed since the last run, and saves the result in OUT/baseline.json
(full output OUT/baseline.txt). session.py start prints it, so a session need not run the suite before its first
change. A merge during the run is built first, then the baseline is run for the newer game. DS_NO_BASELINE=1 skips it.

State: OUT/.rebuild.json ({"state": queued|running|built|failed|waiting-for-game|swap-failed|up-to-date, ...}),
build log OUT/build_last.txt (the latest build), serve's own log OUT/rebuild.log.

usage: mainbuild.py [queue]   request a rebuild of this checkout's game, start a serve if none runs, print the state
       mainbuild.py serve     run the rebuild loop here (what queue starts in the background)
       mainbuild.py status    the state, whether a serve is running, and main's baseline
Acts on this checkout's OUT/WORK (paths.py): finish runs it from the main checkout; running it in a worktree tests it
on the worktree's own build.
"""
import json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, buildlock

NEXT = os.path.join(paths.OUT, '.next')            # staging OUT for the rebuild
OLD = os.path.join(paths.OUT, '.old')              # the replaced game, removed after a swap
LOCK = os.path.join(paths.OUT, '.rebuild.lock')
PENDING = os.path.join(paths.OUT, '.rebuild.pending')
STATE = os.path.join(paths.OUT, '.rebuild.json')
BUILD_LOG = os.path.join(paths.OUT, 'build_last.txt')
SERVE_LOG = os.path.join(paths.OUT, 'rebuild.log')
SWAPPED = ('ds1', 'gui')                           # what Stage B writes into OUT (besides the cfgs and the stamp)
CFGS = (os.path.basename(paths.CFG), os.path.basename(paths.TEST_CFG))
BASELINE = os.path.join(paths.OUT, 'baseline.json')    # main's last harness.py --all (scoped-baseline)
BASELINE_LOG = os.path.join(paths.OUT, 'baseline.txt')
BASELINE_ON = os.environ.get('DS_NO_BASELINE') != '1'
GAME_POLL, GAME_WAIT = 15, 24 * 3600


def log(msg):
    print(time.strftime('%Y-%m-%d %H:%M:%S ') + msg, flush=True)


def read_state():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def set_state(state, **kw):
    os.makedirs(paths.OUT, exist_ok=True)
    data = dict(kw, state=state, at=time.strftime('%Y-%m-%d %H:%M:%S'))
    tmp = STATE + f'.{os.getpid()}'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f)
    for _ in range(20):                       # a reader may hold it open for a moment (Windows)
        try:
            os.replace(tmp, STATE)
            return
        except PermissionError:
            time.sleep(0.1)
    os.remove(tmp)


class Lock:
    """Non-blocking hold of OUT/.rebuild.lock: `with Lock() as got:`. tries > 1: retry every 0.2 s, so a probe
    (serving() of a status or request, held for milliseconds) is not mistaken for a running serve."""
    def __init__(self, tries=1):
        self.tries = tries

    def __enter__(self):
        os.makedirs(paths.OUT, exist_ok=True)
        self.f = open(LOCK, 'a+')
        self.got = False
        for i in range(self.tries):
            try:
                buildlock._try_lock(self.f)
                self.got = True
                break
            except OSError:
                if i + 1 < self.tries:
                    time.sleep(0.2)
        return self.got

    def __exit__(self, *a):
        try:
            if self.got:
                buildlock._unlock(self.f)
        finally:
            self.f.close()


def serving():
    """A serve holds the lock right now (False also while nobody does)."""
    with Lock() as got:
        return not got


def _take_pending():
    try:
        os.remove(PENDING)
        return True
    except FileNotFoundError:
        return False
    except PermissionError:                   # being rewritten by a request(): it stays pending, next round
        return True


def game_running():
    """A GemRB launched with one of OUT's cfgs: renaming its folders would fail on open files."""
    if sys.platform != 'win32':
        return False
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"name='gemrb.exe'\" | % CommandLine"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    out = os.path.normcase(paths.OUT) + os.sep
    return any(out in os.path.normcase(line) for line in r.stdout.splitlines())


def _next_stamp():
    try:
        return json.load(open(os.path.join(NEXT, 'BUILD_STAMP.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None


def next_ready():
    """.next holds a finished game (its stamp is written last) built from the sources as they are now."""
    import buildstamp
    st = _next_stamp()
    if not st or not all(os.path.isdir(os.path.join(NEXT, d)) for d in SWAPPED):
        return False
    return st['files'] == buildstamp.current() and st.get('a') == buildstamp._read(buildstamp.STAMP_A)


def build(s):
    """build_game.py <stage> into NEXT. True if it ended `built`."""
    import buildstamp
    head = buildstamp.head()
    set_state('running', stage=s['stage'], why=s['why'], head=head, pid=os.getpid())
    log(f'building {head} (build_game.py {s["stage"]}): {s["why"]}')
    env = dict(os.environ, DS_OUT=NEXT, DS_WORK=paths.WORK, PYTHONUNBUFFERED='1')   # a live log
    t = time.time()
    with open(BUILD_LOG, 'w', encoding='utf-8') as lf:
        r = subprocess.run([sys.executable, os.path.join(paths.HERE, 'build_game.py'), s['stage']], cwd=paths.CHECKOUT,
                           env=env, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    secs = round(time.time() - t)
    if r.returncode or not _next_stamp():
        tail = open(BUILD_LOG, encoding='utf-8', errors='replace').read().splitlines()[-3:]
        set_state('failed', stage=s['stage'], head=head, exit=r.returncode, secs=secs, log=BUILD_LOG, tail=tail)
        log(f'build FAILED (exit {r.returncode}, {secs} s, log {BUILD_LOG})')
        return False
    log(f'built {head} in {secs} s')
    return True


def swap():
    """Move NEXT's game into OUT. Returns '' or an error; on error OUT's previous game is back in place."""
    import buildstamp
    stamp_b = os.path.join(paths.OUT, 'BUILD_STAMP.json')
    old_stamp = open(stamp_b, 'rb').read() if os.path.isfile(stamp_b) else None
    if os.path.isdir(OLD):
        shutil.rmtree(OLD, ignore_errors=True)
    os.makedirs(OLD, exist_ok=True)
    buildstamp.clear(stamp_b)                 # a half-done swap reads as stale, never as fresh
    moved = []
    try:
        for d in SWAPPED:
            if os.path.isdir(os.path.join(paths.OUT, d)):
                os.replace(os.path.join(paths.OUT, d), os.path.join(OLD, d))
                moved.append(d)
    except OSError as e:
        for d in moved:
            os.replace(os.path.join(OLD, d), os.path.join(paths.OUT, d))
        if old_stamp is not None:
            open(stamp_b, 'wb').write(old_stamp)
        return f'{e.__class__.__name__}: {e}'
    for d in SWAPPED:
        os.replace(os.path.join(NEXT, d), os.path.join(paths.OUT, d))
    # the user's last GemRB.log stays with the game folder
    old_log = os.path.join(OLD, 'ds1', 'GemRB.log')
    if os.path.isfile(old_log) and not os.path.exists(paths.LOG):
        os.replace(old_log, paths.LOG)
    for c in CFGS:                            # NEXT's cfgs name NEXT's folders: point them at OUT (its saves, cache)
        src = os.path.join(NEXT, c)
        if os.path.isfile(src):
            text = open(src, encoding='utf-8').read().replace(NEXT, paths.OUT)
            open(os.path.join(paths.OUT, c), 'w', encoding='utf-8').write(text)
    for d in ('cache', 'saves'):
        os.makedirs(os.path.join(paths.OUT, d), exist_ok=True)
    os.replace(os.path.join(NEXT, 'BUILD_STAMP.json'), stamp_b)
    shutil.rmtree(OLD, ignore_errors=True)
    return ''


def swap_when_free():
    """'swapped' | 'pending' (a newer merge arrived while the game ran: rebuild first) | 'gave-up' | 'failed'."""
    head = (_next_stamp() or {}).get('commit')
    stage = read_state().get('stage')
    t0 = time.time()
    noted = False
    while game_running():
        if not noted:
            set_state('waiting-for-game', head=head, stage=stage, note='built, swaps in when the game from OUT is closed')
            log(f'built {head}; the game is running from {paths.OUT}: swap waits')
            noted = True
        if os.path.exists(PENDING):
            return 'pending'
        if time.time() - t0 > GAME_WAIT:
            return 'gave-up'
        time.sleep(GAME_POLL)
    err = swap()
    if err:
        set_state('swap-failed', head=head, error=err, note='the previous game is still in place')
        log(f'swap FAILED, previous game kept: {err}')
        return 'failed'
    set_state('built', head=head, stage=stage)
    log(f'swapped in {head}')
    return 'swapped'


def baseline_key():
    """What a baseline result holds for: the game in OUT (its stamp's commit and Stage A commit) and the scenario
    side, which is no build input (tests/ and tools/harness.py at HEAD). None if OUT has no stamped game."""
    import buildstamp
    b = buildstamp._read(buildstamp.STAMP_B)
    if not b:
        return None
    r = subprocess.run(['git', 'rev-parse', 'HEAD:tests', 'HEAD:tools/harness.py'], cwd=paths.CHECKOUT,
                       capture_output=True, text=True)
    return {'build': b.get('commit'), 'a': (b.get('a') or {}).get('commit'), 'tests': r.stdout.split()}


def read_baseline():
    try:
        return json.load(open(BASELINE, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def baseline_current():
    """The saved baseline if it was run on the game (GUIScripts included) and scenarios this checkout has now,
    else None."""
    import buildstamp
    bl = read_baseline()
    if not bl or bl.get('key') != baseline_key() or buildstamp.stale():
        return None
    return bl


def run_baseline():
    """`harness.py --all` on main's game, once per build + scenario state (scoped-baseline): sessions read the
    result (session.py start prints it) instead of each running the suite before their first change."""
    key = baseline_key()
    log(f'baseline: harness.py --all on {key["build"]}')
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(paths.HERE, 'harness.py'), '--all'], cwd=paths.CHECKOUT,
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, errors='replace')
    out = r.stdout.splitlines()
    first = {}
    for line in out:                          # 'PASS name 12s' / 'FAIL name ...' / 'FAIL (rerun 1) name ...'
        if ' passed in ' in line:
            break                             # the failure details below repeat 'FAIL name:'
        w = line.split()
        if len(w) >= 2 and w[0] in ('PASS', 'FAIL') and not line.startswith(('PASS (', 'FAIL (')):
            first.setdefault(w[1], w[0])
    flaky = next((l.split(': ', 1)[1].split(', ') for l in out if l.startswith('flaky (')), [])
    failed = [n for n, v in sorted(first.items()) if v == 'FAIL' and n not in flaky]
    summary = next((l for l in out if ' passed in ' in l), (out or [f'exit {r.returncode}, no output'])[-1])
    data = {'key': key, 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'secs': round(time.time() - t),
            'exit': r.returncode, 'summary': summary.strip(), 'failed': failed, 'flaky': flaky,
            'count': len(first)}
    with open(BASELINE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    with open(BASELINE_LOG, 'w', encoding='utf-8') as f:
        f.write(r.stdout + r.stderr)
    log(f'baseline: {data["summary"]}' + (f'; failing: {", ".join(failed)}' if failed else ''))


def describe_baseline():
    """One line for session.py start: main's baseline result, or why there is none to rely on."""
    bl = baseline_current()
    if bl:
        bits = [f'{bl["summary"]} [{bl["at"]}, game {bl["key"]["build"]}]']
        if bl['failed']:
            bits.append('failing on main: ' + ', '.join(bl['failed']))
        if bl['flaky']:
            bits.append('flaky: ' + ', '.join(bl['flaky']))
        return '; '.join(bits)
    st = read_state().get('state')
    why = 'being made' if st in ('queued', 'running') or serving() else 'none for this commit'
    return f'{why}: run tools/harness.py --all in the worktree after its build if the task needs a baseline'


def serve_locked():
    import importlib
    import buildstamp
    failed = False
    while True:
        # serve can run for hours while merges land: judge staleness with buildstamp as main has it now, not as it
        # was when serve started (a stale input rule kept forcing Stage A+B: build-queue-slow, 2026-12-03)
        buildstamp = importlib.reload(buildstamp)
        pending = _take_pending()
        if failed and not pending:
            return                            # do not retry a failed build until something new is merged
        if next_ready():
            r = swap_when_free()
            if r in ('gave-up', 'failed'):
                return
            continue
        s = buildstamp.stale()
        if not s:
            if read_state().get('state') not in ('built',):
                set_state('up-to-date', head=buildstamp.head())
            if BASELINE_ON and not os.path.exists(PENDING) and baseline_key() and not baseline_current():
                try:
                    run_baseline()
                except Exception as e:            # the game stays built; sessions then run their own baseline
                    log(f'baseline error: {e!r}')
                    return
                continue                          # a merge during the run: build that first
            return
        failed = not build(s)


def serve():
    """Rebuild until up to date. Exits at once if another serve holds the lock; after letting go, takes over again
    if a request came in meanwhile (that request's own serve may have found the lock still held)."""
    while True:
        with Lock(tries=10) as got:
            if not got:
                return False
            log(f'serve {os.getpid()} started')
            try:
                serve_locked()
            except Exception as e:
                set_state('failed', error=f'{e.__class__.__name__}: {e}')
                log(f'serve error: {e!r}')
                raise
        if not os.path.exists(PENDING):
            return True


def spawn():
    """Start `mainbuild.py serve` detached: it outlives the finish (and the agent's shell) that started it."""
    os.makedirs(paths.OUT, exist_ok=True)
    args = [sys.executable, os.path.abspath(__file__), 'serve']
    out = open(SERVE_LOG, 'a', encoding='utf-8')
    kw = dict(cwd=paths.CHECKOUT, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, close_fds=True)
    try:
        if sys.platform == 'win32':
            # a hidden console, not none (DETACHED_PROCESS): the console programs serve starts (build_game.py,
            # powershell) share it instead of each opening an empty console window on the user's desktop
            flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
            try:
                return subprocess.Popen(args, creationflags=flags | 0x01000000, **kw)   # CREATE_BREAKAWAY_FROM_JOB
            except OSError:                   # the job forbids breakaway
                return subprocess.Popen(args, creationflags=flags, **kw)
        return subprocess.Popen(args, start_new_session=True, **kw)
    finally:
        out.close()


def request():
    """Flag that main's sources changed and make sure a serve will handle it. Returns at once."""
    prev = read_state()
    os.makedirs(paths.OUT, exist_ok=True)
    with open(PENDING, 'w') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S\n'))
    if not serving():
        spawn()
    if prev.get('state') not in ('running', 'waiting-for-game'):
        set_state('queued', previous=prev.get('state'))
    return prev


def describe(st=None):
    st = read_state() if st is None else st
    if not st:
        return 'no rebuild recorded'
    s = st.get('state', '?')
    bits = [s]
    if st.get('head'):
        bits.append(f'at {st["head"]}')
    if st.get('stage'):
        bits.append(f'stage {st["stage"]}')
    if s == 'failed':
        bits.append(f'(log {st.get("log", BUILD_LOG)}; main\'s previous game kept)' + (f': {st["error"]}' if st.get('error') else ''))
    elif st.get('note'):
        bits.append(f'({st["note"]})')
    if st.get('error') and s != 'failed':
        bits.append(st['error'])
    bits.append(f'[{st.get("at", "?")}]')
    if s in ('running', 'queued', 'waiting-for-game') and sys.platform == 'win32' and not serving():
        bits.append('(no rebuilder running: run `session.py rebuild` or the next finish restarts it)')
    return ' '.join(bits)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'queue'
    if cmd == 'serve':
        serve()
    elif cmd == 'queue':
        prev = request()
        print(f'main rebuild queued (last: {describe(prev)}); log {SERVE_LOG}')
    elif cmd == 'status':
        print(describe())
        print(f'baseline: {describe_baseline()}')
    else:
        sys.exit(__doc__)
