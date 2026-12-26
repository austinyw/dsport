r"""Shared machine limits for workers, verifiers, builds and harness runs (worker-resource-scheduler, 2026-12-17).

Counts, each a set of OS locks a dead process gives back:
  sessions  paths.SESSION_SLOTS   worker + verifier sessions of every workers.py (DS_SESSION_SLOTS). A worker holds its
                                  slot from before it looks for a task until that task's verifier is done, so a
                                  verifier never queues behind new work.
  pools     buildslots.SLOTS      Stage A build process pools (DS_POOL_SLOTS); Stage B pools take no slot, only memory
  gemrb     paths.GEMRB_SLOTS     hidden GemRB instances (DS_GEMRB_SLOTS)

Commit memory is what they all share. available_gb() is the free commit minus what open build pools have reserved but
not used yet (workers start at ~0.03 GB and grow to WORKER_PEAK_GB over minutes), so whoever asks next does not count
the same memory again:
  a pool     leaves COMMIT_RESERVE_GB; with room for one worker only it waits up to POOL_WAIT_MIN for another open
             pool to end (a serial DS2 Stage A takes about 48 min, one with 8 workers about 8), then runs serial;
             a Stage B pool (at most 4 workers) leaves only STAGE_B_RESERVE_GB and does not wait: with room for one
             worker it runs serial at once (about 1.5 min)
             a player's install (install.py sets DS_PLAYER=1) is the only build on its PC: no slot, no reservation,
             player_workers() instead of the two reserves above
  a GemRB    waits up to GEMRB_WAIT_S while under GEMRB_FLOOR_GB (commit exhaustion kills it with 0xC0000409)
  a worker   starts no new task while under SESSION_FLOOR_GB, up to SESSION_WAIT_MIN
Every memory wait has an end: a wrong reading slows work down but never stops it.

Usage: tools/resources.py            what is in use now
       tools/resources.py --selftest
"""
import ctypes, glob, json, os, re, subprocess, sys, time
from ctypes import wintypes

import buildlock, paths

WORKER_PEAK_GB = 1.0        # a pool's peak commit / its workers, measured 2026-12-25 (worker-peak-gb-remeasure): full
                            # builds DS2 6.4 GB / 8, DS1 4.3 / 8; partial pools up to 0.92 a worker. One worker alone
                            # reaches 1.3-2.2. Without try hints (DS_TRY_HINTS=off, or stale ones) 1.2-2.1 a worker
COMMIT_RESERVE_GB = 16      # a pool leaves this much for harness GemRB runs and build parents
STAGE_B_RESERVE_GB = 8      # a Stage B pool (at most 4 workers, ~1 min) leaves this much: with two 8-worker Stage A
                            # pools open, 10.7-12.2 GB was left after their reservations while free commit never fell
                            # under 25.7 GB, so 16 kept 2/3 of Stage B builds serial (stage-b-times-after-a-day)
GEMRB_FLOOR_GB, GEMRB_WAIT_S = 4, 300
SESSION_FLOOR_GB, SESSION_WAIT_MIN = 8, 30
# A player's install (player_workers), measured 2026-12-26 on the regions with the heaviest dialogs, caches off
# (player-worker-memory-remeasure). From the moment the pool opens, workers and main process together grew by
#   DS2: 2 workers 3.0 GB of commit, 2.6 of RAM; 3 workers 4.0 and 3.4; 7 workers 6.5 and 5.7
#   DS1: 3 workers 2.8 and 2.8; 7 workers 4.4 and 4.4
# One worker reached 1.3 GB, on 2026-12-25 once 2.2. After the pool the main process grows on alone, by up to 2.8 GB.
PLAYER_WORKER_COMMIT_GB = 1.5   # booked above every pool's share: running out of commit ends the install
PLAYER_WORKER_RAM_GB = 1.0      # booked lower: past the RAM a few idle pages are swapped out
PLAYER_RESERVE_GB = 1.5         # ... and leaves this much for the desktop and its own main process
POOL_WAIT_MIN = 20
POLL_S = 5
DIR = os.path.join(paths.MAIN, 'work', 'resources')      # pool-<pid>.json: one open pool's reservation


def _memory_status():
    """GlobalMemoryStatusEx's MEMORYSTATUSEX, or None off Windows."""
    if os.name != 'nt':
        return None

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ('ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile',
                                              'ullAvailPageFile', 'ullTotalVirtual', 'ullAvailVirtual',
                                              'ullAvailExtendedVirtual')]
    st = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
    return st if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)) else None


def free_commit_gb():
    """Free commit memory (ullAvailPageFile) in GB, or None off Windows."""
    st = _memory_status()
    return st and st.ullAvailPageFile / 2**30


def player_free_gb():
    """(free RAM, free commit) in GB on a player's PC, None for what is unknown. Commit is RAM plus page file or swap:
    past the first an install swaps, past the second it dies. macOS grows its swap files as needed: no limit read."""
    try:
        if os.name == 'nt':
            st = _memory_status()
            return (st.ullAvailPhys / 2**30, st.ullAvailPageFile / 2**30) if st else (None, None)
        if sys.platform == 'darwin':
            out = subprocess.run(['/usr/bin/vm_stat'], capture_output=True, text=True, check=True).stdout
            return vm_stat_gb(out), None
        with open('/proc/meminfo') as f:
            return meminfo_gb(f.read())
    except (OSError, subprocess.SubprocessError, TypeError, ValueError, KeyError):
        return None, None


def meminfo_gb(text):
    """(MemAvailable, MemAvailable + SwapFree) of Linux's /proc/meminfo in GB."""
    kb = {k: int(v) for k, v in re.findall(r'^(\w+):\s+(\d+) kB', text, re.M)}
    return kb['MemAvailable'] / 2**20, (kb['MemAvailable'] + kb.get('SwapFree', 0)) / 2**20


def vm_stat_gb(text):
    """macOS vm_stat's free, inactive, speculative and purgeable pages in GB."""
    size = int(re.search(r'page size of (\d+) bytes', text)[1])
    pages = re.findall(r'^Pages (?:free|inactive|speculative|purgeable):\s+(\d+)', text, re.M)
    return sum(map(int, pages)) * size / 2**30


def player_workers(threads, ram_gb, commit_gb):
    """Pool workers for a player's install, the only build on its PC (installer-player-workers): every CPU thread but
    one, lowered to what the free RAM and the free commit (player_free_gb; None: unknown) hold after
    PLAYER_RESERVE_GB. At most 61: Windows allows no more processes in one ProcessPoolExecutor."""
    n = min(61, (threads or 4) - 1)
    for free, each in ((ram_gb, PLAYER_WORKER_RAM_GB), (commit_gb, PLAYER_WORKER_COMMIT_GB)):
        if free is not None:
            n = min(n, int((free - PLAYER_RESERVE_GB) // each))
    return max(1, n)


class _Entry(ctypes.Structure):          # PROCESSENTRY32W
    _fields_ = [('dwSize', wintypes.DWORD), ('cntUsage', wintypes.DWORD), ('pid', wintypes.DWORD),
                ('heap', ctypes.c_void_p), ('module', wintypes.DWORD), ('threads', wintypes.DWORD),
                ('parent', wintypes.DWORD), ('pri', ctypes.c_long), ('flags', wintypes.DWORD),
                ('exe', ctypes.c_wchar * 260)]


class _Memory(ctypes.Structure):         # PROCESS_MEMORY_COUNTERS
    _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
        (n, ctypes.c_size_t) for n in ('peak_ws', 'ws', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged',
                                       'commit', 'peak_commit')]


def _k32():
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = wintypes.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(_Entry))
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    k.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(_Memory), wintypes.DWORD)
    k.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    return k


def process_info(pid):
    """(creation time, commit in GB) of a running process, or None. The creation time tells a reused pid apart."""
    if os.name != 'nt':
        return None
    k = _k32()
    h = k.OpenProcess(0x101000, False, pid)          # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        t, m = [wintypes.FILETIME() for _ in range(4)], _Memory(cb=ctypes.sizeof(_Memory))
        if k.WaitForSingleObject(h, 0) == 0 or not k.GetProcessTimes(h, *map(ctypes.byref, t)):
            return None                              # ended, only its handle is still open somewhere
        k.K32GetProcessMemoryInfo(h, ctypes.byref(m), m.cb)
        return (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime, m.commit / 2**30
    finally:
        k.CloseHandle(h)


def children(pid):
    """Pids of PID's direct child processes."""
    if os.name != 'nt':
        return []
    k = _k32()
    h = k.CreateToolhelp32Snapshot(2, 0)             # TH32CS_SNAPPROCESS
    if h in (None, wintypes.HANDLE(-1).value):
        return []
    out, e = [], _Entry(dwSize=ctypes.sizeof(_Entry))
    try:
        more = k.Process32FirstW(h, ctypes.byref(e))
        while more:
            if e.parent == pid and e.pid != pid:
                out.append(e.pid)
            more = k.Process32NextW(h, ctypes.byref(e))
    finally:
        k.CloseHandle(h)
    return out


def growth_gb(workers, commits):
    """What a pool may still take: WORKER_PEAK_GB per worker, less what its largest WORKERS children hold now."""
    used = sorted((min(c, WORKER_PEAK_GB) for c in commits), reverse=True)[:workers]
    return workers * WORKER_PEAK_GB - sum(used)


def pools():
    """The open pools' reservations, each with `growth` (GB still to come). One whose process is gone is skipped."""
    out = []
    for path in glob.glob(os.path.join(DIR, 'pool-*.json')):
        try:
            with open(path, encoding='utf-8') as f:
                r = json.load(f)
        except (OSError, ValueError):
            continue
        info = process_info(r['pid'])
        if not info or info[0] != r['born']:
            continue
        held = [i[1] for i in map(process_info, children(r['pid'])) if i]
        out.append(dict(r, growth=growth_gb(r['workers'], held)))
    return out


def available_gb(open_pools=None):
    """Free commit minus the growth still reserved by open pools, or None off Windows."""
    free = free_commit_gb()
    if free is None:
        return None
    return free - sum(p['growth'] for p in (pools() if open_pools is None else open_pools))


def _reservation():
    return os.path.join(DIR, f'pool-{os.getpid()}.json')


def reserve_pool(what, size, wait_min=None):
    """The worker count for a pool about to open: size(available GB), reserved until release_pool(). Sizing and
    reserving are one step under a machine-wide lock, so two pools never count the same memory."""
    end, said = time.time() + (POOL_WAIT_MIN if wait_min is None else wait_min) * 60, False
    while True:
        with buildlock.held(DIR, 'pool sizing', poll=0.2, name='.admission.lock'):
            others = [p for p in pools() if p['pid'] != os.getpid()]
            n = size(available_gb(others))
            if n > 1 or not others or time.time() >= end:
                info = process_info(os.getpid())
                if n > 1 and info:
                    with open(_reservation(), 'w', encoding='utf-8') as f:
                        json.dump(dict(pid=os.getpid(), born=info[0], what=what, workers=n,
                                       tree=os.path.basename(paths.CHECKOUT)), f)
                return n
        if not said:
            print(f'build pool ({what}): memory for one worker only, waiting up to '
                  f'{(end - time.time()) / 60:.0f} min for {", ".join(p["what"] for p in others)} to end', flush=True)
            said = True
        time.sleep(POLL_S)


def release_pool():
    try:
        os.remove(_reservation())
    except OSError:
        pass                                         # none taken; a leftover is ignored once this process ends


def wait_memory(floor_gb, wait_s, stop=lambda: False):
    """Wait while less than floor_gb is available, at most wait_s seconds or until stop(). Returns the seconds."""
    t0 = time.time()
    while not stop() and time.time() - t0 < wait_s:
        free = available_gb()
        if free is None or free >= floor_gb:
            break
        time.sleep(min(POLL_S, wait_s))
    return time.time() - t0


def usage():
    """What is in use now, one line per resource."""
    import buildslots
    opened = pools()
    free, avail = free_commit_gb(), available_gb(opened)
    import worker_scaler
    cap, scale = worker_scaler.session_slots(), worker_scaler.read()
    out = [f'sessions {buildlock.slots_held(paths.SESSION_SLOTS_DIR, cap)} of {cap}, '
           f'build pools {buildslots.busy() or 0} of {buildslots.SLOTS}, '
           f'GemRB {buildlock.slots_held(paths.GEMRB_SLOTS_DIR, paths.GEMRB_SLOTS)} of {paths.GEMRB_SLOTS}']
    if scale:
        out.append(f'scale    {", ".join(f"{b} {n}" for b, n in scale["workers"].items())} workers, session cap '
                   f'{scale["session_slots"]}, capacity {scale["capacity"]} slots (worker_scaler, {scale["at"][11:16]})')
    if free is not None:
        out.append(f'commit   {free:.1f} GB free, {avail:.1f} GB after what open pools still reserve')
    out += [f'pool     {p["what"]} in {p["tree"]} (pid {p["pid"]}): {p["workers"]} workers, {p["growth"]:.1f} GB to come'
            for p in opened]
    return out


def selftest():
    """Reservations, waits and slots on a throwaway folder; no build, GemRB or agent is started."""
    import tempfile, threading
    from unittest.mock import patch
    # a player PC: threads, free RAM, free commit -> workers. Assumed: an idle desktop uses 3.5 GB of RAM, and the
    # page file adds 2 GB of commit; so 4.5 / 6.5 GB on an 8 GB PC, 12.5 / 14.5 GB on a 16 GB one
    for threads, ram, commit, want in (
            (4, 4.5, 6.5, 3), (8, 4.5, 6.5, 3), (16, 4.5, 6.5, 3), (8, 4.5, 4.5, 2),       # 8 GB; the last: no page file
            (4, 12.5, 14.5, 3), (8, 12.5, 14.5, 7), (16, 12.5, 14.5, 8),                   # 16 GB
            (8, 28, 32, 7), (16, 28, 32, 15), (16, 60, 64, 15), (1, 28, 32, 1), (8, 0.5, 0.5, 1),
            (8, None, None, 7), (8, 4.5, None, 3), (None, 28, 32, 3), (128, 500, 500, 61)):
        got = player_workers(threads, ram, commit)
        assert got == want, (threads, ram, commit, got, want)
        assert got == 1 or commit is None or got * PLAYER_WORKER_COMMIT_GB + PLAYER_RESERVE_GB <= commit
    for n, commit, ram in ((2, 3.0, 2.6), (3, 4.0, 3.4), (7, 6.5, 5.7)):   # measured on DS2: what is booked covers it
        assert n * PLAYER_WORKER_COMMIT_GB + PLAYER_RESERVE_GB >= 1.4 * commit, (n, commit)
        assert n * PLAYER_WORKER_RAM_GB + PLAYER_RESERVE_GB >= 1.3 * ram, (n, ram)
    ram, commit = player_free_gb()
    assert (ram is None or 0 < ram < 4096) and (commit is None or 0 < commit < 8192), (ram, commit)
    assert meminfo_gb('MemTotal: 9 kB\nMemAvailable:  4194304 kB\nSwapFree: 1048576 kB\n') == (4, 5)
    assert vm_stat_gb('Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:   65536.\n'
                      'Pages active: 9.\nPages inactive: 131072.\n') == 3
    size = lambda gb: max(1, min(8, int((gb - COMMIT_RESERVE_GB) // WORKER_PEAK_GB)))
    for free, want in ((59, [8, 8, 8]), (40, [8, 8, 8]), (32, [8, 8, 1]), (22, [6, 1, 1])):   # three pools in a row
        got = []
        for _ in want:
            got.append(size(free))
            free -= got[-1] * WORKER_PEAK_GB if got[-1] > 1 else 0                     # serial reserves nothing
        assert got == want, (got, want)
    me = sys.modules[__name__]
    with tempfile.TemporaryDirectory() as tmp, patch.multiple(me, DIR=tmp, POLL_S=0.05, WORKER_PEAK_GB=2.0):
        assert growth_gb(4, []) == 8 and growth_gb(2, [0.5, 3.0, 0.1]) == 1.5     # numbers below: 2 GB a worker
        if os.name == 'nt':
            born, commit = process_info(os.getpid())
            assert born and 0 < commit < 8
            other = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
            try:
                assert other.pid in children(os.getpid())
                path = os.path.join(tmp, f'pool-{other.pid}.json')

                def reserve(**kw):
                    with open(path, 'w') as f:
                        json.dump(dict(dict(pid=other.pid, born=process_info(other.pid)[0], what='other', workers=8,
                                            tree='t'), **kw), f)
                reserve()
                with patch.object(me, 'free_commit_gb', lambda: 40.0):
                    assert 23.5 < available_gb() < 26, available_gb()      # 8 x 2 GB to come, little used so far
                    assert reserve_pool('mine', size, 0) in (3, 4)         # 8 if the other's growth were not counted
                    assert len(pools()) == 2
                    release_pool()
                    assert len(pools()) == 1
                with patch.object(me, 'free_commit_gb', lambda: 34.0):
                    assert reserve_pool('mine', size, 0) == 1 and len(pools()) == 1     # serial reserves nothing
                    t = threading.Timer(0.5, os.remove, (path,))
                    t.start()
                    assert reserve_pool('mine', size, 1) == 8              # waited for the other pool, then full width
                    release_pool()
                reserve(born=1)
                assert not pools()                                         # a reused pid
                reserve()
            finally:
                other.kill()
                other.wait()
            assert not pools()                                             # a killed build
        with patch.object(me, 'available_gb', lambda: 1.0):
            assert 0.2 <= wait_memory(4, 0.2) < 2 and wait_memory(4, 60, lambda: True) < 1
        with patch.object(me, 'available_gb', lambda: None):
            assert wait_memory(4, 60) < 1
        slots = os.path.join(tmp, 'slots')
        with buildlock.slot(slots, 1) as waited:
            assert waited is not None and buildlock.slots_held(slots, 1) == 1
            got = []
            t = threading.Thread(target=lambda: got.append(_try_slot(slots)))
            t.start()
            t.join()
            assert got == [None]                                           # stopped while waiting: no slot
        assert buildlock.slots_held(slots, 1) == 0
    print('resources.py selftest passed')


def _try_slot(folder):
    end = time.time() + 0.3
    with buildlock.slot(folder, 1, 0.05, stop=lambda: time.time() > end) as waited:
        return waited


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    elif sys.argv[1:]:
        sys.exit(__doc__)
    else:
        print('\n'.join(usage()))
