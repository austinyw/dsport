r"""Machine-wide build-pool slots (build-pool-machine-semaphore, build-pool-wait-log; 2026-12-11).

Pools that opened together once all counted the same free commit and ran the machine out (since 2026-12-17
resources.reserve_pool also books each pool's memory). A Stage A pool (any WORK) first takes one of SLOTS named
mutexes `Local\dsport-build-pool-<i>` (build_game.build_pool). Mutexes, not one counted semaphore: a build killed
mid-pool would leak a semaphore count, while its mutex goes to the next waiter (WAIT_ABANDONED). After WAIT_MIN a
waiting build runs serial instead of blocking. Stage B takes no slot (stage-b-no-pool-slot, 2026-12-18): its small
fixed pool (build_game.STAGE_B_WORKERS) only books its memory, so it never queues behind Stage A pools.

Every slot event is appended to LOG (main's work/build-pool.log, shared by all worktrees), one tab-separated line:
ISO time, pid, pool name, event, slot, minutes waited. Events: wait (all slots in use), take, release, serial (no slot
after WAIT_MIN), cap (slot handed back: the commit cap left one worker). tools/pool_waits.py summarises it.
busy() lets session.py start see whether every slot is held without taking one.

Stage timings (build-stage-timing-breakdown): stage_start / phase / stage_done time the subphases of one Stage A or B
and append one JSON line per completed stage to TIMES (main's work/build-times.jsonl, also shared by all worktrees);
tools/build_times.py reports them per game.

progress() and the repeated lines of a slot wait keep a build that works from being silent: workers.gate_work kills a gate
that printed nothing for GATE_SILENT_MIN (gate-limit-serial-builds, 2026-12-24). In a player's install the same calls
feed the percentage (installprogress.event).

Remote slots (remote-build-slots, 2026-12-19): remote_stage_a() runs a full or large Stage A on a LAN host
(tools/remote_build.py) instead of here. A host of tools/remote_hosts.json takes part by its `pool` key: "first"
(tried before the local slots: faster than this PC), "last" (only while every local slot is held) or "off" (the
default). An optional `games` list (remote-host-games-filter, 2026-12-20) limits which game's Stage A a host is
sent (default both: linuxbox takes ds1 only). DS_REMOTE_SLOTS=0 turns remote slots off; DS_REMOTE_SLOTS=host[,host] uses only those hosts, "off" ones
too (as "first"). One remote slot per host lane: a lock file REMOTE_DIR/<host>-<lane>.lock held by the build process
(the OS drops it when the process dies; the host frees its lane when the ssh connection drops). A host that is
unreachable, short of disk or without its venv, or whose build failed where the local one then passed, is marked
down (REMOTE_DIR/<host>.down) for DOWN_MIN (one minute for MacBook SSH failures) and skipped. Events go to LOG as `remote-take` / `remote-release`
(slot = host-lane, minutes = the build's), `remote-busy`, `remote-down` (slot = host, minutes = 0, the reason in
REMOTE_DIR/<host>.down, and every reason in REMOTE_DIR/down.log); a remote Stage A's timing goes to TIMES with stage
`A@<host>`, each copy-back's details to remote_build.COPYBACK_LOG. stage_a() is what the build scripts call: a remote
slot, else the local build, which keeps trying the remote slots while it waits for a local one.
"""
import contextlib, ctypes, json, os, time
from ctypes import wintypes

import installprogress, paths

# Four local Stage A pools (build-slot-candidates). resources.reserve_pool still limits workers by memory.
SLOTS = max(0, int(os.environ.get('DS_POOL_SLOTS', '4')))
WAIT_MIN = 30
PROGRESS_S = 300          # a slot wait and the long translation loops print a line this often
LOG = os.path.join(paths.MAIN, 'work', 'build-pool.log')
TIMES = os.path.join(paths.MAIN, 'work', 'build-times.jsonl')
_WAIT_TIMEOUT, _ABANDONED = 0x102, 0x80


def log(what, event, slot='', waited=''):
    """Append one event line to LOG."""
    append(LOG, f'{time.strftime("%Y-%m-%dT%H:%M:%S")}\t{os.getpid()}\t{what}\t{event}\t{slot}\t{waited}\n')


def append(path, line):
    """Append one line to path (a log every worktree shares); a failed write never stops a build. On Windows through
    a FILE_APPEND_DATA-only handle: each WriteFile lands whole at the end. Python's 'a' mode seeks then writes, so lines from builds
    logging at the same moment overwrote each other (scratch test of 6 pools, 2026-12-11: 3 of 14 lines lost)."""
    line = line.encode()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.name != 'nt':
            with open(path, 'ab') as f:
                f.write(line)
            return
        k32 = _k32()
        h = k32.CreateFileW(path, 0x4, 0x7, None, 4, 0x80, None)   # FILE_APPEND_DATA, share all, OPEN_ALWAYS
        if h in (None, wintypes.HANDLE(-1).value):
            return
        try:
            k32.WriteFile(h, line, len(line), ctypes.byref(wintypes.DWORD()), None)
        finally:
            k32.CloseHandle(h)
    except OSError:
        pass


class StageTimer:
    """Wall time of one stage split into named phases: phase(name) ends the running phase and starts (or resumes)
    name, so the phases add up to the total. Time waiting for a pool slot goes to `pool-wait`, not to the phase."""

    def __init__(self, game, stage, clock=time.perf_counter):
        self.game, self.stage, self.clock = game, stage, clock
        self.phases, self.workers, self.name, self.extra = {}, 1, None, {}
        self.items = {}                                    # kind -> how many progress() saw
        self.t = clock()

    def phase(self, name):
        now = self.clock()
        if self.name is not None:
            self.phases[self.name] = self.phases.get(self.name, 0.0) + now - self.t
        self.name, self.t = name, now

    def waited(self, seconds):
        """Book the last `seconds` of the running phase as pool-wait."""
        self.phases['pool-wait'] = self.phases.get('pool-wait', 0.0) + seconds
        self.t += seconds

    def record(self):
        self.phase(None)
        return {'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'pid': os.getpid(),
                'tree': os.path.basename(paths.CHECKOUT), 'game': self.game, 'stage': self.stage,
                'workers': self.workers, 'total': round(sum(self.phases.values()), 2),
                'phases': {k: round(v, 2) for k, v in self.phases.items()},
                **({'items': self.items} if self.items else {}), **self.extra}


_timer = None            # the stage this process is building; None outside a build (phase() is then a no-op)


def stage_start(game, stage, name, **extra):
    """Start timing a stage with its first phase. A stage that never reaches stage_done logs nothing. `extra` goes
    into the record as is (Stage A: `reason`, partialstage.reason, and a partial one's `regions`)."""
    global _timer
    _timer = StageTimer(game, stage)
    _timer.extra = {k: v for k, v in extra.items() if v is not None}
    installprogress.event('stage', stage)
    phase(name)


def phase(name):
    if _timer:
        _timer.phase(name)
        installprogress.event('phase', name)


_progress_at = 0.0       # when progress() last printed
_item_at = 0.0           # when it last sent a count to a player's install


def progress(what, kind=None):
    """Print where the running stage is, at most every PROGRESS_S: called per item of the loops that can run for an hour
    without output (serial dialogs and scripts). Per item done, never from a timer: a hung loop must stay silent.
    kind: what is counted (default: the phase's name), a key of installprogress.ITEMS."""
    global _progress_at, _item_at
    if _timer:
        kind = kind or _timer.name
        _timer.items[kind] = _timer.items.get(kind, 0) + 1
        if installprogress.on() and time.time() - _item_at >= 1:
            _item_at = time.time()
            for k, n in _timer.items.items():
                installprogress.event('item', k, n)
    if _timer and time.time() - _progress_at >= PROGRESS_S:
        _progress_at = time.time()
        print(f'  {time.strftime("%H:%M")} {_timer.name}: {what}', flush=True)


def pool_opened(workers, waited):
    """build_game.build_pool: the pool's worker count (1 = serial) and the seconds it waited for a slot."""
    if _timer:
        _timer.waited(waited)
        _timer.workers = workers
        installprogress.event('pool', workers)


def stage_workers():
    """The worker count of the running stage's pool (1: serial, or no stage runs)."""
    return _timer.workers if _timer and _timer.workers else 1


def stage_done():
    """Log the finished stage to TIMES and print its phases, slowest first."""
    global _timer
    if not _timer:
        return
    rec, _timer = _timer.record(), None
    append(TIMES, json.dumps(rec) + '\n')
    slow = sorted(rec['phases'].items(), key=lambda kv: -kv[1])
    print(f"timing: {rec['game']} Stage {rec['stage']} {rec['total']:.1f} s ({rec['workers']} workers): "
          + ', '.join(f'{k} {v:.1f}' for k, v in slow), flush=True)


def _k32():
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
    k32.WaitForMultipleObjects.restype = wintypes.DWORD
    k32.WaitForMultipleObjects.argtypes = (wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE), wintypes.BOOL,
                                           wintypes.DWORD)
    k32.WaitForSingleObject.restype = wintypes.DWORD
    k32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    k32.ReleaseMutex.argtypes = (wintypes.HANDLE,)
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                wintypes.DWORD, wintypes.HANDLE)
    k32.WriteFile.argtypes = (wintypes.HANDLE, ctypes.c_char_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                              ctypes.c_void_p)
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    return k32


def _open(k32):
    hs = [k32.CreateMutexW(None, False, f'Local\\dsport-build-pool-{i}') for i in range(SLOTS)]
    if all(hs):
        return hs
    close(hs)
    return None


def close(hs):
    k32 = _k32()
    for h in hs:
        if h:
            k32.CloseHandle(h)


class BuiltRemotely(BaseException):
    """Raised by take(): a remote slot opened while this Stage A waited for a local one, and its output is in place
    (stage_a). A BaseException, so no `except Exception` in the abandoned local Stage A swallows it."""


_remote_retry = None     # stage_a sets it: called every second of a wait in take(); True = built remotely


def take(what):
    """Take a free slot: (handles, index); (handles, None) after WAIT_MIN; ([], -1) when slots are off here. Inside
    stage_a the wait also tries the remote slots, and raises BuiltRemotely once one built this Stage A."""
    if os.name != 'nt' or SLOTS == 0:
        return [], -1
    k32 = _k32()
    hs = _open(k32)
    if hs is None:
        print(f'build pool ({what}): no slot mutex (error {ctypes.get_last_error()}), not gated', flush=True)
        return [], -1
    arr = (wintypes.HANDLE * len(hs))(*hs)
    t0, said, told = time.time(), False, time.time()
    while True:            # 1 s waits so Ctrl+C still stops a waiting build
        r = k32.WaitForMultipleObjects(len(hs), arr, False, 1000)
        if r < len(hs) or _ABANDONED <= r < _ABANDONED + len(hs):     # WAIT_OBJECT_0 + i, WAIT_ABANDONED_0 + i
            i, waited = r & 0x7F, (time.time() - t0) / 60
            print(f'build pool ({what}): slot {i} of {len(hs)} taken'
                  + (f' after {waited:.1f} min' if said else '')
                  + (' (left by a killed build)' if r >= _ABANDONED else ''), flush=True)
            log(what, 'take', i, f'{waited:.1f}')
            return hs, i
        if r != _WAIT_TIMEOUT:                                     # WAIT_FAILED
            print(f'build pool ({what}): slot wait failed ({ctypes.get_last_error()}), not gated', flush=True)
            close(hs)
            return [], -1
        if not said:
            print(f'build pool ({what}): all {len(hs)} slots in use machine-wide, waiting up to '
                  f'{WAIT_MIN} min', flush=True)
            log(what, 'wait')
            said = True
        elif time.time() - told >= PROGRESS_S:
            told = time.time()
            print(f'build pool ({what}): still waiting for a slot, {(told - t0) / 60:.0f} min', flush=True)
        if _remote_retry:
            t1 = time.time()
            if _remote_retry():
                close(hs)
                raise BuiltRemotely(what)
            t0 += time.time() - t1                                 # a failed remote build is no wait for a slot
        if time.time() - t0 > WAIT_MIN * 60:
            print(f'build pool ({what}): no slot after {WAIT_MIN} min, running serial', flush=True)
            log(what, 'serial', '', f'{(time.time() - t0) / 60:.1f}')
            return hs, None


def give(hs, i, what, event='release'):
    """Release slot i (if held) and close the handles."""
    if i is not None and i >= 0:
        _k32().ReleaseMutex(hs[i])
        print(f'build pool ({what}): slot {i} released', flush=True)
        log(what, event, i)
    close(hs)


REMOTE_DIR = os.path.join(paths.MAIN, 'work', 'remote-slots')
DOWN_MIN = 15             # a host marked down is skipped this long
MIN_FREE_GB = 15          # a Stage A lane needs ~10 GB (work/<game>/src, .next and the kept full one)
POOL_TIERS = ('first', 'last')


def remote_hosts(env=None, hosts=None, now=None):
    """[(name, config, tier)] buildslots may hand out, in tier order ("first" hosts, then "last" ones), each tier in
    remote_hosts.json's order. Empty off Windows (remote_build.py needs Windows OpenSSH; on a build host this keeps
    its own Stage A local) or with DS_REMOTE_SLOTS=0. A host outside its `hours` (in_hours) is left out, unless
    DS_REMOTE_SLOTS names it (a test)."""
    env = os.environ.get('DS_REMOTE_SLOTS', '') if env is None else env
    if (os.name != 'nt' and hosts is None) or env.strip() == '0':
        return []
    if hosts is None:
        if not os.path.isfile(os.path.join(os.path.dirname(__file__), 'remote_build.py')):
            return []  # public source and installer have only the local build slot
        try:
            import remote_build
            hosts = remote_build.load_hosts()
        except (OSError, ValueError, SystemExit) as e:
            print(f'remote slots: no host config ({e})', flush=True)
            return []
    names = [n.strip() for n in env.split(',') if n.strip()]
    out = []
    for tier in POOL_TIERS:
        for name, h in hosts.items():
            pool = h.get('pool', 'off')
            if names:
                if name in names and (pool if pool in POOL_TIERS else 'first') == tier:
                    out.append((name, h, tier))
            elif pool == tier and in_hours(h, now):
                out.append((name, h, tier))
    return out


def in_hours(h, now=None):
    """Whether host config h may take a build now: its `hours` ("23:00-05:00", local time, may wrap past midnight;
    the end is exclusive) or always (offhours-hosts, 2026-12-20: the user's other machines are free only at night).
    A build started inside the hours runs to its end; remote_build.py offhours then shuts the host down."""
    if not h.get('hours'):
        return True
    t = time.localtime(now if now is not None else time.time())
    m = t.tm_hour * 60 + t.tm_min
    a, b = (int(x[:2]) * 60 + int(x[3:]) for x in h['hours'].split('-'))
    return a <= m < b if a < b else (m >= a or m < b)


def _down_file(name):
    return os.path.join(REMOTE_DIR, f'{name}.down')


def remote_down(name, now=None):
    """Why host `name` is marked down, or '' (never marked, or cooldown expired)."""
    try:
        with open(_down_file(name), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return ''
    return d.get('why', '?') if (now or time.time()) < d.get('until', 0) else ''


def mark_down(name, why, what=''):
    """Record the host cooldown. REMOTE_DIR/<name>.down holds the latest reason, REMOTE_DIR/down.log keeps
    every one (remote-copy-back-truncated: the .down file alone lost all but the last)."""
    os.makedirs(REMOTE_DIR, exist_ok=True)
    # A brief Wi-Fi outage should not sideline all four MacBook lanes for 15 minutes.
    # Copy-back exceptions also map to rc 255, so check the original SSH error.
    ssh_failure = ('exit 255' in why or 'SystemExit: 255)' in why or 'unreachable' in why)
    minutes = 1 if name == 'macbook' and ssh_failure else DOWN_MIN
    rec = {'until': time.time() + minutes * 60, 'why': why, 'at': time.strftime('%Y-%m-%dT%H:%M:%S')}
    with open(_down_file(name), 'w', encoding='utf-8') as f:
        json.dump(rec, f)
    append(os.path.join(REMOTE_DIR, 'down.log'), json.dumps(dict(rec, host=name, what=what, pid=os.getpid())) + '\n')
    print(f'remote slots: {name} marked down for {minutes} min: {why}', flush=True)
    log(what or 'remote', 'remote-down', name, '0')


def take_remote(name, lanes):
    """Hold a free remote slot of host `name`: (lane, context to exit) or (None, None) when all are held."""
    import buildlock
    os.makedirs(REMOTE_DIR, exist_ok=True)
    for lane in range(1, lanes + 1):
        cm = buildlock.held(REMOTE_DIR, f'remote slot {name}-{lane}', timeout=0, name=f'{name}-{lane}.lock')
        try:
            cm.__enter__()
        except TimeoutError:
            continue
        return lane, cm
    return None, None


def remote_held(name, lanes):
    """Remote slots of host `name` held by builds now (probes each lock without keeping it)."""
    import buildlock
    held = 0
    for lane in range(1, lanes + 1):
        try:
            with buildlock.held(REMOTE_DIR, '', timeout=0, name=f'{name}-{lane}.lock'):
                pass
        except TimeoutError:
            held += 1
        except OSError:
            pass
    return held


_suspect = None           # (host, why): its Stage A failed; marked down if the local one then passes


RETRY_S = 15              # a Stage A waiting for a local slot looks for a free remote one this often


def stage_a(game, regions, local, reason=None, remote=True, attempt=None, clock=time.time):
    """Run one Stage A: on a free remote slot, else local() (the game's extract). While local() waits for a pool slot
    (take), the remote slots are tried again every RETRY_S (pool-wait-retries-remote, 2026-12-22: queued builds never
    saw a lane that opened after their first look). A lane that frees then builds it, and the local Stage A, which has
    only done its short steps before the pool, is dropped (diskspace.stage_a clears its src.next). A failed attempt
    keeps the build waiting here: the next one comes after 4 times what it took, and none after a build error, which
    the local build judges (remote_local_ok). remote=False: local only (a small partial Stage A).
    attempt/clock: for the selftest."""
    global _remote_retry, _timer
    if remote and attempt is None:
        import diskspace
        # Reserve the local copy-back before a remote lane can take the job.
        diskspace.before_build(paths.DS1 if game == 'ds1' else paths.DS2, 'a')
    attempt = attempt or (lambda quiet: remote_stage_a(game, regions, reason=reason, quiet=quiet))
    if remote and attempt(False):
        return
    due = clock() + RETRY_S

    def retry():
        nonlocal due
        t0 = clock()
        if _suspect or t0 < due:
            return False
        if attempt(True):
            return True
        due = clock() + max(RETRY_S, 4 * (clock() - t0))
        return False
    _remote_retry = retry if remote else None
    try:
        local()
    except BuiltRemotely:
        _timer = None                             # the dropped local stage; the remote one logged its own time
        print(f'remote slots: {game} Stage A was built remotely while it waited for a slot here', flush=True)
        return
    finally:
        _remote_retry = None
    remote_local_ok(f'{game} Stage A')


def remote_stage_a(game, regions, run=None, check=None, local_busy=None, hosts=None, *, reason=None, quiet=False):
    """Stage A of `game` (regions as partialstage.plan gave them: None = full) on a free remote slot. True when its
    output and stamp are in place here; False: build it locally (no host, all busy or down, or the remote build
    failed). The caller keeps a small partial Stage A (build_game.SERIAL_REGIONS or fewer) local. run/check/
    local_busy/hosts: for the selftest (remote_build.run, a host status check, busy())."""
    global _suspect
    hosts = remote_hosts() if hosts is None else hosts
    if not hosts:
        return False
    import remote_build
    run = run or remote_build.run
    check = check or _check_host
    local_busy = local_busy or busy
    what = f'{game} Stage A'
    for name, h, tier in hosts:
        if game not in h.get('games', (game,)):  # remote-host-games-filter: a host may take one game only
            continue
        if tier == 'last':
            held = local_busy()
            if held is not None and held < SLOTS:
                return False                      # a local slot is free: "last" hosts only take the overflow
        why = remote_down(name)
        if why:
            if not quiet:                         # a waiting build's retries (stage_a) say it once, not every RETRY_S
                print(f'remote slots: {name} skipped, down: {why}', flush=True)
            continue
        lane, cm = take_remote(name, h['lanes'])
        if lane is None:
            continue
        slot = f'{name}-{lane}'
        try:
            why = check(name, h)
            if why:
                mark_down(name, why, what)
                continue
            print(f'remote slots: {what} on {name}, this PC\'s slot {slot} ({lane} of {h["lanes"]}; the host picks '
                  'its own lane, named at copy-back)', flush=True)
            log(what, 'remote-take', slot, '0.0')
            t0, times = time.time(), {}
            try:
                rc = run(name, game, [], regions=regions, times=times)
            except KeyboardInterrupt:
                raise
            except BaseException as e:             # SystemExit from remote_build (copy-back, ssh): host trouble
                rc, err = 255, f'{type(e).__name__}: {e}'
            else:
                err = f'exit {rc}'
            mins = f'{(time.time() - t0) / 60:.1f}'
            log(what, 'remote-release', slot, mins)
            if rc == 0:
                _time_remote(game, regions, name, h, time.time() - t0, times, reason)
                return True
            if rc == remote_build.BUSY:            # a lane taken outside the pool (a manual remote_build.py run)
                log(what, 'remote-busy', slot, mins)
                continue
            if rc == 255:
                mark_down(name, f'ssh or copy-back failed ({err})', what)
                continue
            print(f'remote slots: {what} on {slot} failed ({err}); building it here (a pass here marks {name} '
                  'down)', flush=True)
            _suspect = (name, f'its Stage A failed ({err}) where this PC\'s passed')
            return False
        finally:
            cm.__exit__(None, None, None)
    return False


def remote_local_ok(what=''):
    """The local Stage A passed: a host whose Stage A of the same sources failed has a problem of its own."""
    global _suspect
    if _suspect:
        mark_down(*_suspect, what)
        _suspect = None


def _check_host(name, h):
    """'' if host `name` can take a Stage A now, else why not (one ssh call: remote_build.py status)."""
    import remote_build
    try:
        s = remote_build.call(name, h, 'status', {'maintain': True, 'min_free_gb': MIN_FREE_GB})
    except SystemExit as e:
        return f'status or Git maintenance failed ({str(e)[-200:]})'
    if not s.get('venv') or not s.get('extract'):
        return 'not set up (no venv or extract inputs: remote_build.py setup ' + name + ')'
    if s.get('free_gb', 0) < MIN_FREE_GB:
        return f'{s.get("free_gb")} GB free, under {MIN_FREE_GB}'
    return ''


def _time_remote(game, regions, name, h, total, times, reason):
    rec = {'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'pid': os.getpid(), 'tree': os.path.basename(paths.CHECKOUT),
           'game': game, 'stage': ('A' if regions is None else 'A-partial') + '@' + name, 'workers': h['jobs'],
           'reason': reason or ('direct' if regions is None else 'partial'),
           'regions': None if regions is None else [f'{r:02X}' for r in regions],
           'host': name, 'total': round(total, 2), 'phases': {k: round(v, 2) for k, v in times.items()}}
    append(TIMES, json.dumps(rec) + '\n')
    print(f"timing: {game} Stage {rec['stage']} {total:.1f} s: "
          + ', '.join(f'{k} {v:.1f}' for k, v in rec['phases'].items()), flush=True)


def remote_state(hosts=None):
    """[(host, tier, held, lanes, down reason)] of every pooled host, for worker_status."""
    return [(name, tier, remote_held(name, h['lanes']), h['lanes'], remote_down(name))
            for name, h, tier in (remote_hosts() if hosts is None else hosts)]


def busy():
    """Slots held by other processes now (0..SLOTS), or None when slots are off here. Probes each mutex with a
    zero wait and lets go at once, so a build that asks at the same moment waits at most that long."""
    if os.name != 'nt' or SLOTS == 0:
        return None
    k32 = _k32()
    hs = _open(k32)
    if hs is None:
        return None
    held = 0
    try:
        for h in hs:
            r = k32.WaitForSingleObject(h, 0)
            if r == _WAIT_TIMEOUT:
                held += 1
            elif r in (0, _ABANDONED):
                k32.ReleaseMutex(h)
    finally:
        close(hs)
    return held


def _stage_a_checks():
    """stage_a and take()'s wait (pool-wait-retries-remote), on one real mutex of its own name held by another
    process, so the machine's pool is not touched. LOG is the selftest's. Returns the problems."""
    global SLOTS, RETRY_S, _open, _suspect
    import subprocess, sys
    if os.name != 'nt':
        return []
    old, bad = (SLOTS, RETRY_S, _open), []
    name = f'Local\\dsport-build-pool-selftest-{os.getpid()}'
    SLOTS, RETRY_S = 1, 0
    _open = lambda k32: [k32.CreateMutexW(None, False, name)]
    seen, ends, holder = [], [], None

    def local():
        try:
            hs, i = take('selftest')
            ends.append(i)
            give(hs, i, 'selftest')
        except BaseException as e:
            ends.append(type(e).__name__)
            raise

    def attempts(*results, then=None):
        """attempt() giving results in turn, then False; then() runs with the last of them."""
        seen.clear(); ends.clear()
        def attempt(quiet):
            seen.append(quiet)
            if len(seen) == len(results) and then:
                then()
            return results[len(seen) - 1] if len(seen) <= len(results) else False
        return attempt

    def hold():
        p = subprocess.Popen([sys.executable, '-c', 'import ctypes, sys, time\nk = ctypes.WinDLL("kernel32")\n'
                              'k.CreateMutexW.restype = ctypes.c_void_p\n'
                              'h = k.CreateMutexW(None, True, ctypes.c_wchar_p(sys.argv[1]))\n'
                              'print("held", flush=True); time.sleep(60)', name], stdout=subprocess.PIPE, text=True)
        p.stdout.readline()
        return p

    def free():
        holder.kill(); holder.wait()

    try:
        # a free remote slot at once: no local build
        stage_a('ds1', None, local, attempt=attempts(True))
        if seen != [False] or ends:
            bad.append(f'stage_a, remote at once: {seen} {ends}')
        holder = hold()
        # none at first, one opens during the wait: the local stage is dropped
        stage_a('ds1', None, local, attempt=attempts(False, False, True))
        if seen != [False, True, True] or ends != ['BuiltRemotely'] or _remote_retry:
            bad.append(f'stage_a, remote during the wait: {seen} {ends}')
        # a remote build error during the wait: no more attempts, the local build goes on once a slot frees
        def broken():
            global _suspect
            _suspect = ('mac', 'its Stage A failed')
            free()
        stage_a('ds1', None, local, attempt=attempts(False, False, then=broken))
        if seen != [False, True] or ends != [0] or not remote_down('mac') or _suspect:
            bad.append(f'stage_a, remote error during the wait: {seen} {ends}')
        os.remove(_down_file('mac'))
        # remote=False: never tried, also not while waiting
        holder = hold()
        import threading
        threading.Timer(2.5, free).start()
        stage_a('ds1', None, local, remote=False, attempt=attempts(True))
        if seen or ends != [0]:
            bad.append(f'stage_a, local only: {seen} {ends}')
        # the pause after a failed attempt: 4 times what it took, at least RETRY_S
        RETRY_S, now, calls = 15, [0.0], []

        def slow(quiet):
            calls.append(now[0])
            now[0] += 10
            return False

        def waiting():
            while now[0] < 130:
                _remote_retry()
                now[0] += 1
        stage_a('ds1', None, waiting, attempt=slow, clock=lambda: now[0])
        if calls != [0, 25, 75, 125]:
            bad.append(f'stage_a, retry times: {calls}')
    finally:
        SLOTS, RETRY_S, _open = old
        if holder:
            free()
    return bad


def _progress_checks():
    """progress(): nothing outside a build, then one line per PROGRESS_S, however many items are done."""
    import io
    from unittest.mock import patch
    out, now = io.StringIO(), [1000.0]
    with patch.dict(globals(), _timer=None, _progress_at=0.0), patch('time.time', lambda: now[0]), \
            contextlib.redirect_stdout(out):
        progress('outside a build')
        globals()['_timer'] = StageTimer('ds2', 'A')
        _timer.phase('scripts')
        for n in range(4):                                  # 0, 200, 400 and 600 s
            progress(f'item {n}')
            now[0] += 200
    got = [l.split(' ', 3)[-1] for l in out.getvalue().splitlines()]
    return [] if got == ['scripts: item 0', 'scripts: item 2'] else [f'progress lines {got}']


def selftest():
    """Offline checks of the remote slot logic: fake hosts, runs and host checks, REMOTE_DIR/LOG/TIMES in a temp dir."""
    import subprocess, sys, tempfile
    global REMOTE_DIR, LOG, TIMES, _suspect
    old = REMOTE_DIR, LOG, TIMES
    bad = []
    cfg = {'mac': {'pool': 'first', 'lanes': 2, 'jobs': 4}, 'lin': {'pool': 'last', 'lanes': 1, 'jobs': 2},
           'off': {'lanes': 1, 'jobs': 1}}
    with tempfile.TemporaryDirectory() as tmp:
        REMOTE_DIR, LOG, TIMES = os.path.join(tmp, 'rs'), os.path.join(tmp, 'pool.log'), os.path.join(tmp, 't.jsonl')
        try:
            from unittest.mock import patch
            timeout = 'status or Git maintenance failed (macbook status: exit 255: Connection timed out)'
            for host, failure, seconds in [('macbook', timeout, 60), ('lin', timeout, 900),
                                           ('macbook', 'ssh or copy-back failed (exit 255)', 60),
                                           ('macbook', 'ssh or copy-back failed (OSError: disk full)', 900),
                                           ('macbook', '14 GB free, under 15', 900)]:
                with patch('time.time', return_value=1000):
                    mark_down(host, failure)
                if remote_down(host, 999 + seconds) != failure or remote_down(host, 1000 + seconds):
                    bad.append(f'{host} cooldown for {failure}')
            order = lambda env: [(n, t) for n, _, t in remote_hosts(env, cfg)]
            if order('') != [('mac', 'first'), ('lin', 'last')]:
                bad.append(f'tiers {order("")}')
            if order('0') != [] or order('off,lin') != [('off', 'first'), ('lin', 'last')]:
                bad.append(f'DS_REMOTE_SLOTS: {order("0")} {order("off,lin")}')
            hosts = remote_hosts('', cfg)
            ran = []

            def fake(rcs):
                def run(name, game, rest, regions=None, times=None):
                    ran.append(name)
                    times['remote'] = 1.0
                    rc = rcs.get(name, 0)
                    if isinstance(rc, BaseException):
                        raise rc
                    return rc
                return run
            ok = lambda n, h: ''
            full = lambda: SLOTS
            # the first-tier host builds it; its time is logged as A@mac
            if not remote_stage_a('ds1', None, fake({}), ok, full, hosts, reason='gate') or ran != ['mac']:
                bad.append(f'first host: ran {ran}')
            rec = json.loads(open(TIMES).read().splitlines()[-1])
            if rec.get('reason') != 'gate':
                bad.append(f'remote reason {rec}')
            if rec['stage'] != 'A@mac' or rec['host'] != 'mac' or rec['workers'] != 4:
                bad.append(f'times {rec}')
            # "last" hosts only when every local slot is held
            ran.clear()
            if remote_stage_a('ds1', None, fake({'mac': 75}), ok, lambda: 0, hosts) or ran != ['mac']:
                bad.append(f'last tier taken with local slots free: ran {ran}')
            ran.clear()
            if not remote_stage_a('ds1', None, fake({'mac': 75}), ok, full, hosts) or ran != ['mac', 'lin']:
                bad.append(f'busy host not passed over: ran {ran}')
            # ssh failure: marked down, the next host takes it, and the next build skips it
            ran.clear()
            if not remote_stage_a('ds1', None, fake({'mac': 255}), ok, full, hosts) or not remote_down('mac'):
                bad.append('ssh failure not marked down')
            ran.clear()
            remote_stage_a('ds1', None, fake({}), ok, full, hosts)
            if ran != ['lin']:
                bad.append(f'down host not skipped: ran {ran}')
            os.remove(_down_file('mac'))
            # a SystemExit from the copy-back counts as host trouble
            ran.clear()
            remote_stage_a('ds1', None, fake({'mac': SystemExit('damaged'), 'lin': 255}), ok, full, hosts)
            if not remote_down('mac') or not remote_down('lin'):
                bad.append('copy-back error not marked down')
            for n in ('mac', 'lin'):
                os.remove(_down_file(n))
            # a failed host check marks down without a run
            ran.clear()
            remote_stage_a('ds1', None, fake({}), lambda n, h: 'unreachable' if n == 'mac' else '', full, hosts)
            if ran != ['lin'] or remote_down('mac') != 'unreachable':
                bad.append(f'host check: ran {ran}, down {remote_down("mac")!r}')
            os.remove(_down_file('mac'))
            # a build error: local build; the host is marked down only if the local one passes
            ran.clear()
            if remote_stage_a('ds1', None, fake({'mac': 1}), ok, full, hosts) or ran != ['mac'] or remote_down('mac'):
                bad.append(f'build error: ran {ran}')
            remote_local_ok()
            if not remote_down('mac') or _suspect:
                bad.append('local pass after a remote build error did not mark the host down')
            os.remove(_down_file('mac'))
            # offhours-hosts: a host with `hours` is handed out only inside them (wrapping past midnight); a named one
            # (DS_REMOTE_SLOTS) always
            night = dict(cfg, lin=dict(cfg['lin'], hours='23:00-05:00'))
            at = lambda hh, mm: time.mktime((2026, 12, 20, hh, mm, 0, 0, 0, -1))
            for hh, mm, want in ((23, 0, True), (2, 30, True), (4, 59, True), (5, 0, False), (12, 0, False),
                                 (22, 59, False)):
                got = [n for n, _, _ in remote_hosts('', night, at(hh, mm))]
                if ('lin' in got) != want or 'mac' not in got:
                    bad.append(f'hours at {hh:02}:{mm:02}: {got}')
            if [n for n, _, _ in remote_hosts('lin', night, at(12, 0))] != ['lin']:
                bad.append('hours: a host named in DS_REMOTE_SLOTS left out')
            if not in_hours({'hours': '09:00-17:00'}, at(9, 0)) or in_hours({'hours': '09:00-17:00'}, at(17, 0)):
                bad.append('hours: a window inside one day')
            # remote-host-games-filter: a host whose `games` leaves a game out is never sent it
            ran.clear()
            one = [(n, dict(h, games=['ds1']) if n == 'lin' else h, t) for n, h, t in hosts]
            if not remote_stage_a('ds1', None, fake({'mac': 75}), ok, full, one) or ran != ['mac', 'lin']:
                bad.append(f'games: ds1 not sent to a ds1 host: ran {ran}')
            ran.clear()
            if remote_stage_a('ds2', None, fake({'mac': 75}), ok, full, one) or ran != ['mac']:
                bad.append(f'games: ds2 sent to a ds1-only host: ran {ran}')
            # a lane held by another process is not handed out
            os.makedirs(REMOTE_DIR, exist_ok=True)
            holder = subprocess.Popen([sys.executable, '-c', 'import sys, time; sys.path.insert(0, sys.argv[1]); '
                                       'import buildlock\nwith buildlock.held(sys.argv[2], "", name="lin-1.lock"):\n'
                                       '    print("held", flush=True); time.sleep(60)',
                                       os.path.dirname(os.path.abspath(__file__)), REMOTE_DIR],
                                      stdout=subprocess.PIPE, text=True)
            try:
                holder.stdout.readline()
                if take_remote('lin', 1) != (None, None) or remote_held('lin', 1) != 1:
                    bad.append('a held lane handed out')
                lane, cm = take_remote('mac', 2)
                if lane != 1:
                    bad.append(f'free lane: {lane}')
                cm.__exit__(None, None, None)
            finally:
                holder.kill(); holder.wait()
            bad += _stage_a_checks()
            bad += _progress_checks()
            events = [l.split('\t')[3] for l in open(LOG).read().splitlines()]
            for e in ('remote-take', 'remote-release', 'remote-busy', 'remote-down'):
                if e not in events:
                    bad.append(f'no {e} in the pool log')
        finally:
            REMOTE_DIR, LOG, TIMES = old
            _suspect = None
    print('buildslots selftest:', 'ok' if not bad else 'FAILED: ' + '; '.join(bad))
    return 1 if bad else 0


if __name__ == '__main__':
    import sys
    sys.exit(selftest() if sys.argv[1:] == ['--selftest'] else print('buildslots.py --selftest') or 2)
