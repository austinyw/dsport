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
"""
import ctypes, json, os, time
from ctypes import wintypes

import paths

# 3 since build-pool-third-slot (2026-12-19): with workers at 1.3 GB, a pool opening beside two others got 5-8
# workers in every sample (a trial DS2 Stage A on slot 3: 8 workers, 1887 s, no wait); with three open, a fourth
# would get 1 in 18 of 26 samples, so 4 would only add serial builds.
SLOTS = max(0, int(os.environ.get('DS_POOL_SLOTS', '3')))
WAIT_MIN = 30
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
                'phases': {k: round(v, 2) for k, v in self.phases.items()}, **self.extra}


_timer = None            # the stage this process is building; None outside a build (phase() is then a no-op)


def stage_start(game, stage, name, **extra):
    """Start timing a stage with its first phase. A stage that never reaches stage_done logs nothing. `extra` goes
    into the record as is (Stage A: `reason`, partialstage.reason, and a partial one's `regions`)."""
    global _timer
    _timer = StageTimer(game, stage)
    _timer.extra = {k: v for k, v in extra.items() if v is not None}
    _timer.phase(name)


def phase(name):
    if _timer:
        _timer.phase(name)


def pool_opened(workers, waited):
    """build_game.build_pool: the pool's worker count (1 = serial) and the seconds it waited for a slot."""
    if _timer:
        _timer.waited(waited)
        _timer.workers = workers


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


def take(what):
    """Take a free slot: (handles, index); (handles, None) after WAIT_MIN; ([], -1) when slots are off here."""
    if os.name != 'nt' or SLOTS == 0:
        return [], -1
    k32 = _k32()
    hs = _open(k32)
    if hs is None:
        print(f'build pool ({what}): no slot mutex (error {ctypes.get_last_error()}), not gated', flush=True)
        return [], -1
    arr = (wintypes.HANDLE * len(hs))(*hs)
    t0, said = time.time(), False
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
