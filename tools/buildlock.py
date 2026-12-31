"""One build at a time per work folder (main-rebuild-race, 2026-12-01).

Stage A edits some files in place after writing them (bafbuild.write_usewith_dialogs inserts a state into a
dialog it wrote earlier), so two builds sharing one WORK interleave and double that state ("duplicate state
label usewith1202" in Stage B). build_game.py's stages hold an exclusive, waiting lock on WORK/.build.lock
for their whole run; a second build in the same checkout (a manual run, finish's rebuild of main, a session
with DS_WORK pointing elsewhere) waits for the first. Reentrant within a process (main() runs both stages).
Windows: msvcrt; WSL/Linux: fcntl. The OS drops the lock when the process dies, so no stale lock files.
"""
import contextlib, os, sys, threading, time

_held = {}            # lock path -> [open file, depth]
_building = threading.local()


def current_build():
    """The outer build lock, shared by nested stages and held across pool waits."""
    return getattr(_building, 'path', None)


def busy(path):
    """Probe a recorded build lock without waiting for its owner."""
    if path in _held:
        return True
    try:
        with open(path, 'r+b') as f:
            try:
                _try_lock(f)
            except OSError:
                return True
            _unlock(f)
    except FileNotFoundError:
        pass
    return False


BUILD = '.build.lock'
GATE_GAME = 'DSPORT_GATE_GAME'      # session.py gate sets it on its builds while it holds BUILD for them
GAMES = ('ds1', 'ds2')


def game_lock(game):
    return f'.build-{game}.lock'


def _game_build_running(folder):
    """Whether a gate's build of either game holds its game_lock in `folder` (each is probed for an instant)."""
    for game in GAMES:
        path = os.path.join(folder, game_lock(game))
        if os.path.exists(path):
            with open(path, 'a+') as g:
                try:
                    _try_lock(g)
                except OSError:
                    return True
                _unlock(g)
    return False


def _try_lock(f):
    if sys.platform == 'win32':
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(f):
    if sys.platform == 'win32':
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)


@contextlib.contextmanager
def held(folder, what='build', poll=2.0, out=sys.stdout, timeout=None, name='.build.lock'):
    """Hold `folder`/`name` exclusively for the block, waiting (with one notice) while another process holds it.
    timeout: seconds to wait at most (0: don't wait), then raise TimeoutError; None waits as long as it takes.
    name: the lock file, .build.lock (a whole build) or STAGE_A (publishing Stage A output, see stage_a).
    Under a gate that builds both games at once (gate-parallel-builds) the gate holds .build.lock itself and its
    builds, told their game by GATE_GAME, take that game's lock instead. Whoever takes .build.lock waits those out
    too: a build can outlive the gate that started it."""
    os.makedirs(folder, exist_ok=True)
    whole = name == BUILD
    if whole and os.environ.get(GATE_GAME):
        name, whole = game_lock(os.environ[GATE_GAME]), False
    path = os.path.normcase(os.path.abspath(os.path.join(folder, name)))
    if path in _held:
        _held[path][1] += 1
        try:
            yield
        finally:
            _held[path][1] -= 1
        return
    f = open(path, 'a+')
    waited = locked = False
    t0 = time.time()
    while True:
        try:
            if not locked:
                _try_lock(f)
                locked = True
            if not (whole and _game_build_running(folder)):
                break
        except OSError:
            pass
        if timeout is not None and time.time() - t0 >= timeout:
            if locked:
                _unlock(f)
            f.close()
            raise TimeoutError(f'another process holds {path}')
        if not waited:
            print(f'waiting for another {what} using {folder} ...', file=out, flush=True)
            waited = True
        time.sleep(poll)
    _held[path] = [f, 1]
    previous = current_build()
    if whole or name in (game_lock(g) for g in GAMES):
        _building.path = path
    try:
        yield
    finally:
        _building.path = previous
        del _held[path]
        try:
            _unlock(f)
        finally:
            f.close()


STAGE_A = '.stage-a.lock'


def stage_a(folder, what='Stage A swap', timeout=None, out=sys.stdout):
    """Hold `folder`/.stage-a.lock (stage-a-last-good-seed, 2026-12-12): taken only while a build swaps its finished
    Stage A output and stamp into WORK/<game> (or refresh_rules rewrites them in place), and by stageseed.seed_work
    while it copies them. A seed then never copies a half-swapped Stage A, yet no longer waits out the whole build
    (.build.lock), which held it off in 135 of 351 worker sessions."""
    return held(folder, what, out=out, timeout=timeout, name=STAGE_A)


_slot_tls = threading.local()   # the slot this thread holds: a nested run (start.save_by) reuses it


@contextlib.contextmanager
def slot(folder, n, poll=0.5, stop=None):
    """Hold one of `n` machine-wide slots (`folder`/slot<k>.lock, k < n) for the block, waiting while all are
    held (harness-instance-cap: caps the GemRB instances all sessions run at once). Each slot is one OS lock,
    so threads of one process and other processes exclude each other alike and a dead process frees its slot.
    Reentrant per thread. Yields the seconds spent waiting, or None (no slot held) once stop() is true."""
    if getattr(_slot_tls, 'depth', 0):
        _slot_tls.depth += 1
        try:
            yield 0.0
        finally:
            _slot_tls.depth -= 1
        return
    os.makedirs(folder, exist_ok=True)
    t0 = time.time()
    f = None
    while f is None:
        for k in range(max(1, n)):
            g = open(os.path.join(folder, f'slot{k}.lock'), 'a+')
            try:
                _try_lock(g)
                f = g
                break
            except OSError:
                g.close()
        else:
            if stop and stop():
                yield None
                return
            time.sleep(poll)
    _slot_tls.depth = 1
    try:
        yield time.time() - t0
    finally:
        _slot_tls.depth = 0
        try:
            _unlock(f)
        finally:
            f.close()


def slots_held(folder, n):
    """How many of slot()'s `n` locks are held now. Each is probed for an instant, so a taker at that very moment
    tries the next one or polls again."""
    held = 0
    for k in range(max(1, n)):
        path = os.path.join(folder, f'slot{k}.lock')
        if not os.path.exists(path):
            continue
        with open(path, 'a+') as g:
            try:
                _try_lock(g)
                _unlock(g)
            except OSError:
                held += 1
    return held


if __name__ == '__main__':
    # tools/buildlock.py <folder> <seconds>: hold the lock that long (to test that builds wait)
    with held(sys.argv[1], 'holder'):
        print('holding', flush=True)
        time.sleep(float(sys.argv[2]))
