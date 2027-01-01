"""Who runs a claimed task: the run record workers.py keeps for each worker, so session.py start can resume a claim
as soon as its worker is gone, not after ORPHAN_H idle hours (worker-interrupted-claim-recovery).

workers.py writes one JSON file per run (begin), names it to the session in DS_WORKER_RUN, adds the process of every
session it launches (session: worker, then verifier) and marks the end (end). session.py start stores the file's path
in the claim (take). gone() says nobody works on the claim any more: the supervisor ended the run, or the supervisor
and the session are both dead and no child process of the session is left. Anything unclear (no record, no access, not
Windows) is not gone: the idle rule then applies, as for an interactive session.
"""
import ctypes, json, os, time

ENV = 'DS_WORKER_RUN'
QUICK_RESUMES = 3       # a claim whose worker died this often without the user stepping in waits for the idle rule


def processes():
    """{pid: (parent pid, lower-case image name)} of every process (Windows), {} when the snapshot fails."""
    class PE32(ctypes.Structure):
        _fields_ = [
            ('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong),
            ('th32ProcessID', ctypes.c_ulong), ('th32DefaultHeapID', ctypes.c_void_p),
            ('th32ModuleID', ctypes.c_ulong), ('cntThreads', ctypes.c_ulong),
            ('th32ParentProcessID', ctypes.c_ulong), ('pcPriClassBase', ctypes.c_long),
            ('dwFlags', ctypes.c_ulong), ('szExeFile', ctypes.c_char * 260),
        ]
    k = ctypes.WinDLL('kernel32')
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k.Process32First.argtypes = k.Process32Next.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    snap = k.CreateToolhelp32Snapshot(2, 0)
    if snap == ctypes.c_void_p(-1).value:
        return {}
    procs = {}
    try:
        e = PE32()
        e.dwSize = ctypes.sizeof(PE32)
        more = k.Process32First(snap, ctypes.byref(e))
        while more:
            procs[e.th32ProcessID] = (e.th32ParentProcessID, e.szExeFile.decode(errors='replace').lower())
            more = k.Process32Next(snap, ctypes.byref(e))
    finally:
        k.CloseHandle(snap)
    return procs


def created(pid):
    """Creation time of the running process PID, 0 when there is none, None when that cannot be told."""
    if os.name != 'nt':
        return None
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, pid)           # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return 0 if ctypes.get_last_error() == 87 else None     # ERROR_INVALID_PARAMETER: no such process
    h = ctypes.c_void_p(h)
    try:
        code, t = ctypes.c_ulong(), [ctypes.c_ulonglong() for _ in range(4)]
        if not k.GetExitCodeProcess(h, ctypes.byref(code)) or not k.GetProcessTimes(h, *map(ctypes.byref, t)):
            return None
        return t[0].value if code.value == 259 else 0           # STILL_ACTIVE; else only a handle keeps it
    finally:
        k.CloseHandle(h)


def dead(ident):
    """The process [pid, creation time] is certainly gone (its pid may belong to a new process by now)."""
    pid, born = ident
    now = created(pid)
    return bool(born) and now is not None and now != born


def _read(path):
    try:
        with open(path, encoding='utf-8') as f:
            rec = json.load(f)
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path, rec):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(rec, f)
    for left in range(9, -1, -1):                   # Windows refuses the replace while a start reads the file
        try:
            return os.replace(path + '.tmp', path)
        except PermissionError:
            if not left:
                raise
            time.sleep(0.05)


def begin(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _write(path, {'supervisor': [os.getpid(), created(os.getpid())]})


def session(path, pid):
    """The run's current session is process PID."""
    _write(path, dict(_read(path), session=[pid, created(pid)]))


def end(path, held, limited=False):
    """The run is over. HELD: a claim still names it, so the record stays for start to read; else it is removed.
    LIMITED: the usage limit ended it, which says nothing about the task (not counted in `interrupts`)."""
    if held:
        _write(path, dict(_read(path), ended=time.time(), limited=limited))
    else:
        discard(path)


def discard(path):
    try:
        os.remove(path)
    except OSError:
        pass


def gone(path, *, setup=False):
    """During checkout the supervisor may have died before launching a session."""
    rec = _read(path)
    if rec.get('ended'):
        return True
    try:
        if not dead(rec['supervisor']):
            return False
        if setup and 'session' not in rec:
            return True
        if not dead(rec['session']):
            return False
        pid, table = rec['session'][0], processes()
        return bool(table) and all(parent != pid for parent, _ in table.values())
    except (KeyError, TypeError, ValueError, OSError):
        return False


def take(claim, path=None):
    """CLAIM passes to run PATH (None: an interactive session). Counts a worker that died on it."""
    old = claim.pop('run', None)
    if old and not path:
        # Human intervention invalidates any earlier supervisor continuation.
        claim['epoch'] = time.time_ns()
    if old and old != path:
        if gone(old) and not _read(old).get('limited'):
            claim['interrupts'] = claim.get('interrupts', 0) + 1
        discard(old)
    if path:
        claim['run'] = path


def interrupted(claim):
    """CLAIM's worker is gone and it may be resumed without the idle wait."""
    return bool(claim.get('run')) and not claim.get('creating') \
        and claim.get('interrupts', 0) < QUICK_RESUMES and gone(claim['run'])
