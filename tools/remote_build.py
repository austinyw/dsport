"""Run Stage A on a LAN build host over SSH (remote-build-host, 2026-12-19).

Usage (the venv's python.exe, from Claude Code, Codex, or Antigravity through WSL interop with `< /dev/null` and -u):
  remote_build.py setup HOST              make HOST ready (idempotent): bare repo, one checkout per lane, venv with this
                                          venv's numpy/pillow, the records and voices inputs; checks its game files,
                                          GemRB demo files and fluidsynth
  remote_build.py status [HOST]           reachable, free disk, venv, git objects, which lanes are busy; prunes
                                          when the git objects pass PRUNE_OVER_GB
  remote_build.py prune HOST              gc HOST's repo.git and its free lanes' clones (setup does too), with
                                          the bytes freed
  remote_build.py run HOST GAME [ids | --full]
                                          Stage A of this checkout (uncommitted changes included) on HOST, its output
                                          into WORK/<GAME>/src and its stamp: what build_game.py / build_ds2.py `a` would
                                          leave here (a worktree builds its task's regions unless --full, as there).
                                          Exit: the remote build's code; 75 when every lane of HOST is busy; 255 when
                                          ssh fails (host down or asleep). Stage B stays local: `build_game.py b`.
  remote_build.py --selftest              offline checks (host config, copy-back)
  remote_build.py --selftest-host HOST    on HOST: a dropped connection kills the remote build

Hosts: tools/remote_hosts.json (ssh alias = key; root under the remote home; python; lanes = builds at once; jobs =
DS_JOBS per build; env = the host's game files, GemRB and fluidsynth, `~` expanded there). Only Windows OpenSSH works
here (SSH below): its ssh-agent holds the key and it reads ~/.ssh/config; Git Bash's or WSL's ssh see neither.
A host is macOS or Linux, or native Windows with `"os": "windows"` (remote-build-windows-host, 2026-12-20; no
WSL): Windows' OpenSSH Server with this PC's key in administrators_authorized_keys (work/build-host-ssh.ps1), Git for
Windows with sshd's DefaultShell set to its bash.exe (so commands keep POSIX quoting, `git push` finds its repo, and
a command line may be 32,767 characters, not cmd.exe's 8,191), and a python.org Python. There REMOTE reads the
heartbeat with a thread (select() takes sockets only), kills a build's tree with taskkill /T, checks a lane holder
with OpenProcess (os.kill(pid, 0) would terminate it) and uses venv\\Scripts\\python.exe.

On the host: ROOT/repo.git (bare: each run pushes a snapshot commit of this checkout to refs/heads/snap/*),
ROOT/lane-<n> (one clone per lane, its own work/), ROOT/locks/lane-<n> (mkdir lock, the holder's pid), ROOT/venv,
ROOT/extract (records, voices). The remote side is REMOTE below, sent as an argument (stdin carries the heartbeat: the
local side writes '.' every BEAT_S seconds and 'D' once the output is copied back; EOF or BEAT_TIMEOUT_S of silence
kills the build's process group and frees the lane).
Copy back: the host sends a sha1 manifest of its src; only files that differ from the local src come over (tar on
stdout), into a hard-linked copy of the local src (os.replace, so a kept full Stage A sharing those links is never
written through), swapped in under WORK's Stage A lock with the host's stamp (commit = this checkout's HEAD). The
local side sends the names and a blank line and closes send's stdin only once it has read the whole tar; send waits
for that EOF before it exits. Windows OpenSSH's ssh.exe (8.1p1) drops the last KBs of output when the host closes the
channel while its reader is behind (remote-copy-back-truncated, 2026-12-20). Each copy-back is logged: one line in
COPYBACK_LOG here, and the host's ROOT/logs/send-*.log and run-*.log (kept 3 days).
"""
import base64, hashlib, io, json, os, secrets, shlex, shutil, subprocess, sys, tarfile, tempfile, threading, time, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

HOSTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'remote_hosts.json')
WIN_SSH = 'C:/Windows/System32/OpenSSH/ssh.exe'
SSH = WIN_SSH if os.name == 'nt' else 'ssh'
SSH_OPTS = ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15',
            '-o', 'ServerAliveCountMax=4']
BEAT_S = 15
BEAT_TIMEOUT_S = 90
BUSY = 75
GAMES = {'ds1': ('build_game.py', 0x2A), 'ds2': ('build_ds2.py', 0x32)}   # script, START_REGION (as in each script)
INPUTS = ('ds1/records', 'ds2/records', 'voices')                       # under EXTRACT: what Stage A reads there
REQUIRED = ('root', 'python', 'lanes', 'jobs', 'env')
UNTRACKED_FILE_MAX = 5 * 2**20       # an untracked file over this stays out of the snapshot (snapshot)
UNTRACKED_DIR_MAX = 20 * 2**20       # and a wholly untracked folder adding over this
PRUNE_OVER_GB = 1.0                  # `status` prunes the host's git objects when they pass this

# The host side. Runs under the host's python (stdlib only); argv: <b64 of this> <command> <json args>.
REMOTE = r'''
import hashlib, json, os, shutil, signal, subprocess, sys, tarfile, threading, time
cmd, a = sys.argv[2], json.loads(sys.argv[3])
root = os.path.expanduser('~/' + a['root'])
WIN = os.name == 'nt'                    # remote-build-windows-host: a native Windows host (sshd's shell: Git Bash)
VPY = os.path.join('Scripts', 'python.exe') if WIN else os.path.join('bin', 'python')   # the venv's python, under it
sys.stdout.reconfigure(newline='\n')     # Windows would write @@ lines with CRLF

def out(tag, obj):
    sys.stdout.write('@@' + tag + ' ' + json.dumps(obj) + '\n'); sys.stdout.flush()

class Log:
    """ROOT/logs/<kind>-<time>-<pid>.log, one line per event with a timestamp; logs older than LOG_DAYS go
    (remote-copy-back-truncated: what a copy-back's host side did when its stream ended early)."""
    def __init__(self, kind):
        d = os.path.join(root, 'logs')
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            try:
                if time.time() - os.path.getmtime(os.path.join(d, f)) > a.get('log_days', 3) * 86400:
                    os.remove(os.path.join(d, f))
            except OSError:
                pass
        self.path = os.path.join(d, '%s-%s-%d.log' % (kind, time.strftime('%Y%m%d-%H%M%S'), os.getpid()))
        self.f = open(self.path, 'a', buffering=1)
    def __call__(self, msg):
        t = time.time()
        try:
            self.f.write('%s.%03d %s\n' % (time.strftime('%H:%M:%S', time.localtime(t)), int(t * 1000) % 1000, msg))
        except (OSError, ValueError):
            pass

def log_signals(log, sigs=('SIGHUP', 'SIGTERM', 'SIGINT')):
    """Log a fatal signal (and the parent's pid: an ended sshd session shows as ppid 1), then die of it as before."""
    def h(sig, frame):
        log('signal %s (ppid %d)' % (signal.Signals(sig).name, os.getppid()))
        signal.signal(sig, signal.SIG_DFL)
        os.kill(os.getpid(), sig)
    for s in sigs:
        if hasattr(signal, s):           # Windows has no SIGHUP
            signal.signal(getattr(signal, s), h)

def manifest(top):
    m = {}
    for d, _, fs in os.walk(top):
        for f in fs:
            p, h = os.path.join(d, f), hashlib.sha1()
            with open(p, 'rb') as fh:
                for b in iter(lambda: fh.read(1 << 20), b''):
                    h.update(b)
            m[os.path.relpath(p, top).replace(os.sep, '/')] = h.hexdigest()
    return m

def alive(pid):
    if WIN:                              # os.kill(pid, 0) would terminate it there: ask for its exit code instead
        import ctypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.OpenProcess.restype = ctypes.c_void_p
        hp = k.OpenProcess(0x1000, False, pid)                  # PROCESS_QUERY_LIMITED_INFORMATION
        if not hp:
            return ctypes.get_last_error() == 5                 # access denied: it exists
        hp = ctypes.c_void_p(hp)
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(hp, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(hp)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True

def take_lane(n):
    os.makedirs(os.path.join(root, 'locks'), exist_ok=True)
    for i in range(1, n + 1):
        lock = os.path.join(root, 'locks', 'lane-%d' % i)
        try:
            os.mkdir(lock)
        except FileExistsError:
            try:
                pid = int(open(os.path.join(lock, 'pid')).read())
            except (OSError, ValueError):
                pid = None
            if (pid is None and time.time() - os.path.getmtime(lock) < 60) or (pid is not None and alive(pid)):
                continue
            shutil.rmtree(lock, ignore_errors=True)            # its holder died
            try:
                os.mkdir(lock)
            except FileExistsError:
                continue
        with open(os.path.join(lock, 'pid'), 'w') as f:
            f.write(str(os.getpid()))
        return i, lock
    return None, None

gone, done = threading.Event(), threading.Event()
wlog = lambda msg: None

def watch():
    fd, last = sys.stdin.fileno(), [time.time()]
    def got(data):
        if not data:
            wlog('heartbeat: stdin EOF, gone')
            gone.set(); return False
        last[0] = time.time()
        if b'D' in data:
            wlog('heartbeat: D, copied back')
            done.set()
        return True
    if WIN:                              # select() takes sockets only there: a reader thread, timed out from here
        def reader():
            while got(os.read(fd, 4096)):
                pass
        threading.Thread(target=reader, daemon=True).start()
        while not gone.wait(5):
            if time.time() - last[0] > a.get('beat_timeout', 90):
                wlog('heartbeat: none for %d s, gone' % (time.time() - last[0]))
                gone.set(); return
        return
    import select
    while True:
        r, _, _ = select.select([fd], [], [], 5)
        if r:
            if not got(os.read(fd, 4096)):
                return
        elif time.time() - last[0] > a.get('beat_timeout', 90):
            wlog('heartbeat: none for %d s, gone' % (time.time() - last[0]))
            gone.set(); return

def supervise(argv, cwd, env):
    """Run argv in its own process group, its output to ours; kill the group when the local side is gone."""
    group = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if WIN else {'start_new_session': True}
    p = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **group)
    def killer():
        gone.wait()
        if WIN:                          # the build and its pool workers: the whole tree
            if p.poll() is None:
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
            return
        for sig, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 0)):
            if p.poll() is None:
                try:
                    os.killpg(p.pid, sig)
                except ProcessLookupError:
                    return
                time.sleep(wait)
    threading.Thread(target=killer, daemon=True).start()
    out('PID', {'pid': p.pid})
    try:
        for line in p.stdout:
            sys.stdout.buffer.write(line); sys.stdout.flush()
    except BrokenPipeError:
        gone.set()
    return p.wait()

def git(d, *x):
    subprocess.run(['git', '-C', d, *x], check=True, stdout=subprocess.DEVNULL)

def gitsize():
    """{repo.git or lane-<n>: bytes of its git objects}"""
    s = {}
    for d in ['repo.git'] + ['lane-%d' % i for i in range(1, a['lanes'] + 1)]:
        g = os.path.join(root, d, 'objects' if d == 'repo.git' else '.git/objects')
        if os.path.isdir(g):
            s[d] = sum(os.path.getsize(os.path.join(x, f)) for x, _, fs in os.walk(g) for f in fs)
    return s

def lane_env():
    env = dict(os.environ, PYTHONUNBUFFERED='1', DS_EXTRACT=os.path.join(root, 'extract'), DS_JOBS=str(a['jobs']))
    env.update({k: os.path.expanduser(v) for k, v in a['env'].items()})
    return env

if cmd == 'init':
    os.makedirs(root, exist_ok=True)
    repo = os.path.join(root, 'repo.git')
    if not os.path.isdir(repo):
        subprocess.run(['git', 'init', '-q', '--bare', repo], check=True)
    du = shutil.disk_usage(root)
    out('OK', {'free_gb': round(du.free / 2**30, 1), 'python': sys.version.split()[0]})
elif cmd == 'lanes':
    repo = os.path.join(root, 'repo.git')
    for i in range(1, a['lanes'] + 1):
        d = os.path.join(root, 'lane-%d' % i)
        if not os.path.isdir(os.path.join(d, '.git')):
            subprocess.run(['git', 'clone', '-q', '--no-checkout', repo, d], check=True)
        if not os.path.exists(os.path.join(root, 'locks', 'lane-%d' % i)):    # a busy lane keeps its checkout
            git(d, 'fetch', '-q', 'origin', 'main')
            git(d, 'reset', '-q', '--hard', 'FETCH_HEAD')
    out('OK', {})
elif cmd == 'venv':
    v = os.path.join(root, 'venv')
    vpy = os.path.join(v, VPY)
    # a venv made by another python (the host's "python" changed: linuxbox's first setup ran its 3.10) is rebuilt
    if os.path.isfile(vpy) and subprocess.run([vpy, '-c', 'import sys; print(sys.version)'], capture_output=True,
                                              text=True).stdout.strip() != sys.version:
        shutil.rmtree(v)
    if not os.path.isfile(vpy):
        subprocess.run([sys.executable, '-m', 'venv', v], check=True)
    py = os.path.join(v, VPY)
    have = subprocess.run([py, '-m', 'pip', 'freeze'], capture_output=True, text=True).stdout.split()
    want = [p for p in a['packages'] if p.lower() not in [h.lower() for h in have]]
    if want:
        r = subprocess.run([py, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', *want],
                           capture_output=True, text=True)
        if r.returncode:
            out('ERR', {'pip': r.stdout[-2000:] + r.stderr[-2000:]}); sys.exit(1)
    out('OK', {'installed': want})
elif cmd == 'hash':
    out('OK', {d: manifest(os.path.join(root, d)) for d in a['dirs']})
elif cmd == 'untar':
    dest = os.path.join(root, a['dest'])
    with tarfile.open(fileobj=sys.stdin.buffer, mode='r|') as t:
        for m in t:
            if not m.isfile() or m.name.startswith('/') or '..' in m.name.split('/'):
                continue
            p = os.path.join(dest, m.name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + '.part', 'wb') as f:
                shutil.copyfileobj(t.extractfile(m), f)
            os.replace(p + '.part', p)
    out('OK', {})
elif cmd == 'check':
    code = ('import json, os, sys; sys.path.insert(0, "tools"); import paths, buildstamp, music; '
            'print(json.dumps({"ds1": os.path.isdir(paths.DS1_DATA), "ds2": os.path.isdir(paths.DS2_DATA), '
            '"gemrb": paths.GEMRB, "demo": buildstamp.demo_inputs(), "fluidsynth": music.find_fluidsynth(), '
            '"soundfont": music.find_soundfont()}))')
    r = subprocess.run([os.path.join(root, 'venv', VPY), '-c', code], cwd=os.path.join(root, 'lane-1'),
                       env=lane_env(), capture_output=True, text=True)
    out('OK' if r.returncode == 0 else 'ERR', json.loads(r.stdout) if r.returncode == 0 else {'err': r.stderr[-2000:]})
elif cmd == 'status':
    lanes = []
    for i in range(1, a['lanes'] + 1):
        d, lock = os.path.join(root, 'lane-%d' % i), os.path.join(root, 'locks', 'lane-%d' % i)
        try:
            pid = int(open(os.path.join(lock, 'pid')).read())
        except (OSError, ValueError):
            pid = None
        head = subprocess.run(['git', '-C', d, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True)
        lanes.append({'lane': i, 'busy': bool(pid and alive(pid)), 'head': head.stdout.strip() or None})
    v = os.path.join(root, 'venv', VPY)
    out('OK', {'free_gb': round(shutil.disk_usage(os.path.expanduser('~')).free / 2**30, 1), 'lanes': lanes,
               'git': gitsize(),
               'venv': os.path.isfile(v), 'extract': os.path.isdir(os.path.join(root, 'extract'))})
elif cmd == 'prune':
    # unreferenced objects: each run's snap/* ref is deleted after its lane fetched it, and lanes move on, so a
    # snapshot's objects stay until gc. 10 minutes of grace keep a push or fetch in flight; a snap ref left by a run
    # that never started (ssh failed after the push) goes after a day; a busy lane is left alone
    repo = os.path.join(root, 'repo.git')
    r = subprocess.run(['git', '-C', repo, 'for-each-ref', '--format=%(refname) %(committerdate:unix)',
                        'refs/heads/snap/'], capture_output=True, text=True)
    for line in r.stdout.split('\n'):
        if line and time.time() - int(line.split()[1]) > 86400:
            subprocess.run(['git', '-C', repo, 'update-ref', '-d', line.split()[0]])
    before, skipped = gitsize(), []
    os.makedirs(os.path.join(root, 'locks'), exist_ok=True)
    for d in before:
        p = os.path.join(root, d)
        if d == 'repo.git':
            subprocess.run(['git', '-C', p, 'gc', '-q', '--prune=10.minutes.ago'], check=True)
            continue
        lock = os.path.join(root, 'locks', d)                      # held while we gc: no run fetches meanwhile
        try:
            os.mkdir(lock)
        except FileExistsError:
            skipped.append(d); continue
        try:
            open(os.path.join(lock, 'pid'), 'w').write(str(os.getpid()))
            # runs before --refmap= kept each fetched snapshot as a remote-tracking ref
            r = subprocess.run(['git', '-C', p, 'for-each-ref', '--format=%(refname)', 'refs/remotes/origin/snap/'],
                               capture_output=True, text=True)
            for ref in r.stdout.split():
                subprocess.run(['git', '-C', p, 'update-ref', '-d', ref])
            subprocess.run(['git', '-C', p, 'reflog', 'expire', '--expire=now', '--all'], check=True)
            subprocess.run(['git', '-C', p, 'gc', '-q', '--prune=now'], check=True)
        finally:
            shutil.rmtree(lock, ignore_errors=True)
    out('OK', {'before': before, 'after': gitsize(), 'busy': skipped})
elif cmd == 'run':
    lane, lock = take_lane(a['lanes'])
    if not lane:
        out('BUSY', {}); sys.exit(75)
    wlog = Log('run')
    wlog('lane %d, %s %s %s, ppid %d' % (lane, a['game'], a['script'], ' '.join(a['args']), os.getppid()))
    log_signals(wlog)
    threading.Thread(target=watch, daemon=True).start()
    try:
        d = os.path.join(root, 'lane-%d' % lane)
        repo = os.path.join(root, 'repo.git')
        if not os.path.isdir(os.path.join(d, '.git')):
            subprocess.run(['git', 'clone', '-q', '--no-checkout', repo, d], check=True)
        git(d, 'fetch', '-q', '--refmap=', 'origin', a['ref'])     # no refs/remotes/origin/snap/* kept here
        subprocess.run(['git', '-C', repo, 'update-ref', '-d', a['ref']])
        git(d, 'reset', '-q', '--hard', a['sha'])
        git(d, 'clean', '-fdq')                                    # ignored work/ stays: the lane's own Stage A
        argv = [os.path.join(root, 'venv', VPY), '-u', os.path.join('tools', a['script']), 'a', *a['args']]
        if a.get('caffeinate') and shutil.which('caffeinate'):
            argv = ['caffeinate', '-i'] + argv
        out('LANE', {'lane': lane})
        wlog('build started')
        rc = supervise(argv, d, lane_env())
        wlog('build ended, exit %s%s' % (rc, ', gone' if gone.is_set() else ''))
        if gone.is_set():
            sys.exit(rc or 1)
        if rc:
            out('EXIT', {'rc': rc}); sys.exit(rc)
        w = os.path.join(d, 'work', a['game'])
        files = manifest(os.path.join(w, 'src'))
        wlog('DONE sent: %d files in %s' % (len(files), os.path.join(w, 'src')))
        out('DONE', {'lane': lane, 'src': os.path.join(w, 'src'), 'files': files,
                     'stamp': json.load(open(os.path.join(w, 'buildstamp-a.json')))})
        while not (gone.is_set() or done.is_set()):                # the lane stays ours until copied back
            time.sleep(0.5)
    except BaseException as e:
        wlog('error %s: %s' % (type(e).__name__, e))
        raise
    finally:
        shutil.rmtree(lock, ignore_errors=True)
        wlog('lane %d freed' % lane)
elif cmd == 'send':
    slog = Log('send')
    sys.stderr.write('@@SENDLOG %s\n' % slog.path); sys.stderr.flush()
    slog('src %s, ppid %d' % (a['src'], os.getppid()))
    log_signals(slog)
    names = []
    for line in iter(sys.stdin.readline, ''):                      # the names, then a blank line
        if line in ('\n', ''):
            break
        names.append(line.rstrip('\n'))
    slog('%d names read' % len(names))
    sent = 0
    try:
        with tarfile.open(fileobj=sys.stdout.buffer, mode='w|') as t:
            for n in names:
                p = os.path.join(a['src'], n)
                slog('add %s %d' % (n, os.path.getsize(p)) if os.path.exists(p) else 'add %s MISSING' % n)
                t.add(p, arcname=n, recursive=False)
                sent += 1
        sys.stdout.buffer.flush()
        slog('end: %d of %d sent' % (sent, len(names)))
        # stay until the local side has read the whole tar and closes stdin: Windows OpenSSH's ssh.exe (8.1p1) drops
        # the last KBs of output when the host closes the channel while its reader is behind (2026-12-20: 3 of 8
        # sends to a reader writing each file lost 18-25 KB; host log complete, ssh exit 0)
        sys.stdin.read()
        slog('local side closed')
    except BaseException as e:
        slog('error after %d of %d: %s: %s' % (sent, len(names), type(e).__name__, e))
        raise
elif cmd == 'sleeptest':
    threading.Thread(target=watch, daemon=True).start()
    sleeper = [sys.executable, '-c', 'import time; time.sleep(%d)' % a.get('secs', 600)] if WIN else \
        ['sleep', str(a.get('secs', 600))]
    sys.exit(supervise(sleeper, root, dict(os.environ)))
elif cmd == 'alive':
    out('OK', {'alive': alive(a['pid'])})
'''
# REMOTE goes zlib-compressed (remote-build-windows-host: ~6.6 KB instead of ~20 KB of command line; Windows caps
# one at 32,767 characters)
BOOT = 'import base64,sys,zlib;exec(zlib.decompress(base64.b64decode(sys.argv[1])))'


def load_hosts(path=HOSTS):
    """{alias: config} from remote_hosts.json; a config missing a REQUIRED key is an error."""
    hosts = json.load(open(path, encoding='utf-8'))
    for name, h in hosts.items():
        missing = [k for k in REQUIRED if k not in h]
        if missing:
            raise SystemExit(f'{path}: host {name} lacks {", ".join(missing)}')
        if not (isinstance(h['lanes'], int) and h['lanes'] > 0 and isinstance(h['jobs'], int) and h['jobs'] > 0):
            raise SystemExit(f'{path}: host {name}: lanes and jobs must be positive integers')
        games = h.get('games', list(GAMES))         # optional: the games the build pool sends it (default both)
        if not (isinstance(games, list) and games and set(games) <= set(GAMES)):
            raise SystemExit(f'{path}: host {name}: games must be a non-empty list of {", ".join(GAMES)}')
        if h.get('os', 'posix') not in ('posix', 'windows'):     # windows: sshd's DefaultShell is Git Bash
            raise SystemExit(f'{path}: host {name}: os must be posix (default) or windows')
    return hosts


def host(name):
    hosts = load_hosts()
    if name not in hosts:
        raise SystemExit(f'unknown host {name!r}: {", ".join(hosts) or "none"} in {HOSTS}')
    return hosts[name]


def remote_cmd(h, cmd, args):
    """The command line the host's shell runs: its python, REMOTE as base64, the command, its JSON arguments."""
    a = dict(args, root=h['root'], lanes=h['lanes'], jobs=h['jobs'], env=h['env'], beat_timeout=BEAT_TIMEOUT_S)
    b64 = base64.b64encode(zlib.compress(REMOTE.encode(), 9)).decode()
    # a Windows host's sshd runs Git Bash (its DefaultShell): keep MSYS from rewriting path-like arguments of the
    # native python.exe (the JSON holds paths and "a:b" strings)
    pre = ['MSYS_NO_PATHCONV=1', "MSYS2_ARG_CONV_EXCL='*'"] if h.get('os') == 'windows' else []
    return ' '.join(pre + [shlex.quote(h['python']), '-c', shlex.quote(BOOT), b64, cmd, shlex.quote(json.dumps(a))])


def ssh(name, h, cmd, args=None, **kw):
    return subprocess.Popen([SSH, *SSH_OPTS, name, remote_cmd(h, cmd, args or {})], **kw)


def call(name, h, cmd, args=None, data=None):
    """Run a REMOTE command to the end: its @@OK payload, or exit with what went wrong."""
    p = ssh(name, h, cmd, args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    o, e = p.communicate(data)
    for line in o.decode('utf-8', 'replace').splitlines():
        if line.startswith('@@OK '):
            return json.loads(line[5:])
        if line.startswith('@@ERR '):
            raise SystemExit(f'{name} {cmd}: {json.loads(line[6:])}')
    raise SystemExit(f'{name} {cmd}: exit {p.returncode}: {e.decode("utf-8", "replace").strip()[-1500:]}')


def _git(*args, env=None):
    r = subprocess.run(['git', '-C', paths.CHECKOUT, *args], capture_output=True, text=True, env=env)
    if r.returncode:
        raise SystemExit(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout.strip()


def _mb(n):
    return f'{n / 2**30:.1f} GB' if n >= 2**30 else f'{n / 2**20:.1f} MB'


def untracked_split(top, entries, files, file_max=UNTRACKED_FILE_MAX, dir_max=UNTRACKED_DIR_MAX):
    """(kept, skipped) untracked paths. entries: `git ls-files -o --directory` (a wholly untracked folder as one
    'dir/' entry), files: the same without --directory (every file). A file over file_max, or a whole untracked
    folder adding over dir_max (a copied work/ tree, a test install: build output, never a build input), is
    skipped; skipped = [(path, bytes, files)]."""
    size = lambda r: os.path.getsize(os.path.join(top, *r.split('/')))
    kept, skipped = [], []
    for e in entries:
        if e.endswith('/'):
            inside = {f: size(f) for f in files if f.startswith(e)}
            small = [f for f, n in inside.items() if n <= file_max]
            if sum(inside[f] for f in small) > dir_max:
                skipped.append((e, sum(inside.values()), len(inside)))
                continue
            skipped += [(f, n, 1) for f, n in inside.items() if n > file_max]
            kept += small
        elif size(e) > file_max:
            skipped.append((e, size(e), 1))
        else:
            kept.append(e)
    return kept, skipped


def snapshot(note=print):
    """A commit of this checkout as it is on disk (tracked files as they are, untracked files .gitignore misses
    unless untracked_split skips them: remote-snapshot-untracked-size, 2026-12-19, a stray 1.7 GB copy of Stage A
    took the push from 11 s to 153 s), made in a scratch index so the real one is untouched: HEAD itself when
    nothing differs."""
    real = _git('rev-parse', '--path-format=absolute', '--git-path', 'index')
    ls = lambda *x: [p for p in _git('ls-files', '-z', '--others', '--exclude-standard', *x).split('\0') if p]
    kept, skipped = untracked_split(paths.CHECKOUT, ls('--directory', '--no-empty-directory'), ls())
    for p, n, k in skipped:
        d = p.endswith('/')
        note(f'remote_build: snapshot skips untracked {p} ({_mb(n)}' + (f' in {k} files' if d else '') +
             f'): over the {_mb(UNTRACKED_DIR_MAX if d else UNTRACKED_FILE_MAX)} an untracked '
             + ('folder' if d else 'file') + ' may add; commit it, ignore it or remove it')
    fd, idx = tempfile.mkstemp(prefix='dsremote-', suffix='.idx')
    os.close(fd)
    lst = idx + '.list'
    try:
        shutil.copyfile(real, idx)
        env = dict(os.environ, GIT_INDEX_FILE=idx)
        _git('add', '-u', env=env)                                 # tracked: modified and deleted files always go
        if kept:
            with open(lst, 'wb') as f:
                f.write(b'\0'.join(p.encode() for p in kept))
            _git('add', '--pathspec-from-file=' + lst, '--pathspec-file-nul', env=env)
        tree = _git('write-tree', env=env)
    finally:
        os.remove(idx)
        if os.path.exists(lst):
            os.remove(lst)
    if tree == _git('rev-parse', 'HEAD^{tree}'):
        return _git('rev-parse', 'HEAD')
    return _git('commit-tree', tree, '-p', 'HEAD', '-m', 'remote_build.py snapshot')


def push(name, h, sha, ref):
    env = dict(os.environ, GIT_SSH_COMMAND=f'"{SSH}" -o BatchMode=yes -o ConnectTimeout=10')
    r = subprocess.run(['git', '-C', paths.CHECKOUT, 'push', '-q', '--force', f'{name}:{h["root"]}/repo.git',
                        f'{sha}:{ref}'], capture_output=True, text=True, env=env)
    if r.returncode:
        print(f'remote_build: push to {name} failed: {r.stderr.strip()}', file=sys.stderr)
        sys.exit(255)


def sha1_file(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def manifest(top):
    m = {}
    for d, _, fs in os.walk(top):
        for f in fs:
            p = os.path.join(d, f)
            m[os.path.relpath(p, top).replace(os.sep, '/')] = sha1_file(p)
    return m


def local_packages(skip=()):
    """name==version of this venv's packages (its site-packages dist-info), minus skip."""
    import importlib.metadata as md, re
    norm = lambda n: re.sub(r'[-_.]+', '-', n).lower()           # PEP 503: xbrz_py, xbrz.py and xbrz-py are one
    skip = {norm(s) for s in skip} | {'pip'}
    return sorted(f'{d.metadata["Name"]}=={d.version}' for d in md.distributions()
                  if d.metadata['Name'] and norm(d.metadata['Name']) not in skip)


def tar_of(top, rels):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w') as t:
        for r in rels:
            t.add(os.path.join(top, *r.split('/')), arcname=r, recursive=False)
    return buf.getvalue()


def setup(name):
    h = host(name)
    info = call(name, h, 'init')
    print(f'{name}: python {info["python"]}, {info["free_gb"]} GB free')
    push(name, h, _git('rev-parse', 'HEAD'), 'refs/heads/main')
    call(name, h, 'lanes')
    print(f'{name}: {h["lanes"]} lanes at this checkout\'s HEAD ({_git("rev-parse", "--short", "HEAD")})')
    prune(name, h)
    pk = local_packages(h.get('skip_packages', ()))
    got = call(name, h, 'venv', {'packages': pk})
    print(f'{name}: venv {", ".join(pk)}' + (f' (installed {", ".join(got["installed"])})' if got['installed'] else ''))
    have = call(name, h, 'hash', {'dirs': [f'extract/{d}' for d in INPUTS]})
    sent = 0
    for d in INPUTS:
        top = os.path.join(paths.EXTRACT, *d.split('/'))
        need = [r for r, s in manifest(top).items() if have[f'extract/{d}'].get(r) != s]
        if need:
            call(name, h, 'untar', {'dest': f'extract/{d}'}, tar_of(top, need))
            sent += len(need)
    print(f'{name}: extract inputs {", ".join(INPUTS)}: {sent} files sent')
    import buildstamp
    c = call(name, h, 'check')
    problems = [f'{k} game files missing ({h["env"].get("DS_" + k.upper())})' for k in ('ds1', 'ds2') if not c[k]]
    if c['demo'] != buildstamp.demo_inputs():
        problems.append(f'GemRB demo files differ from this checkout\'s ({c["gemrb"]}): Stage A output would differ')
    if not c['soundfont'] or not c['fluidsynth']:
        problems.append('no fluidsynth or GM soundfont: music falls back to the OPL2 model')
    print(f'{name}: fluidsynth {c["fluidsynth"]}, soundfont {c["soundfont"]}, GemRB {c["gemrb"]}')
    for p in problems:
        print(f'{name}: PROBLEM: {p}')
    print(f'{name}: ready' if not problems else f'{name}: not ready ({len(problems)} problems)')
    return 1 if problems else 0


def prune(name, h=None):
    """gc the host's repo.git and free lanes' clones (REMOTE 'prune'); prints what it freed."""
    r = call(name, h or host(name), 'prune')
    b, a = sum(r['before'].values()), sum(r['after'].values())
    print(f'{name}: git objects {_mb(b)} -> {_mb(a)}, freed {_mb(b - a)} ('
          + ', '.join(f'{d} {_mb(n)} -> {_mb(r["after"].get(d, 0))}' for d, n in r['before'].items()) + ')'
          + (f'; busy, left alone: {", ".join(r["busy"])}' if r['busy'] else ''))
    return 0


def status(names):
    hosts = load_hosts()
    rc = 0
    for name in names or hosts:
        h = hosts.get(name) or host(name)
        try:
            s = call(name, h, 'status')
        except SystemExit as e:
            print(f'{name}: unreachable ({e})')
            rc = 255
            continue
        lanes = ', '.join(f'{l["lane"]}: {"busy" if l["busy"] else "free"} at {l["head"]}' for l in s['lanes'])
        g = sum(s.get('git', {}).values())
        print(f'{name}: {s["free_gb"]} GB free, venv {"ok" if s["venv"] else "missing"}, '
              f'extract {"ok" if s["extract"] else "missing"}, git objects {_mb(g)}; lanes {lanes}')
        if g > PRUNE_OVER_GB * 2**30:
            prune(name, h)
    return rc


class Counted:
    """A read-only stream wrapper that counts bytes and notes when the first and last bytes came and when it hit EOF
    (remote-copy-back-truncated: how far a cut copy-back got)."""
    def __init__(self, f):
        self.f, self.n, self.first, self.last, self.eof = f, 0, None, None, None

    def read(self, size=-1):
        b = self.f.read(size)
        now = time.time()
        if b:
            self.n += len(b)
            self.first = self.first or now
            self.last = now
        elif self.eof is None:
            self.eof = now
        return b


def apply(lay, info, fetch, note=print, stats=None):
    """Put the host's Stage A output in place of lay.src: a hard-linked copy of the local src, files the host lacks
    removed, the differing ones from fetch(rels) (a tar stream), each os.replace'd in; then swapped in under WORK's
    Stage A lock with the host's stamp. Returns the number of files fetched. stats (a dict) gets need, got, last (the
    last member started) as it goes."""
    import buildstamp, partialstage, diskspace
    stats = {} if stats is None else stats
    want = info['files']
    base = lay.src if os.path.isdir(lay.src) else lay.src + '.base'      # no src: main's copy (base_from_main)
    have = manifest(base) if os.path.isdir(base) else {}
    need = sorted(r for r, s in want.items() if have.get(r) != s)
    new = lay.src + '.remote'
    shutil.rmtree(new, ignore_errors=True)
    if have:
        shutil.copytree(base, new, copy_function=diskspace.link_or_copy)
    os.makedirs(new, exist_ok=True)
    for r in set(have) - set(want):
        os.remove(os.path.join(new, *r.split('/')))
    got = 0
    stats.update(need=len(need), got=0, last=None)
    if need:
        with tarfile.open(fileobj=fetch(need), mode='r|') as t:
            for m in t:
                stats['last'] = f'{m.name} ({m.size} bytes)'
                if not m.isfile() or m.name not in want:
                    continue
                p = os.path.join(new, *m.name.split('/'))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p + '.part', 'wb') as f:
                    shutil.copyfileobj(t.extractfile(m), f)
                if sha1_file(p + '.part') != want[m.name]:
                    raise SystemExit(f'remote_build: {m.name} arrived damaged')
                os.replace(p + '.part', p)                  # a new file: a hard link shared with a keep stays as it was
                got += 1
                stats['got'] = got
    if got != len(need):
        raise SystemExit(f'remote_build: {len(need) - got} of {len(need)} files did not arrive')
    for d, dirs, fs in os.walk(new, topdown=False):         # folders the host's src no longer has
        if not dirs and not fs and d != new:
            os.rmdir(d)
    stamp = dict(info['stamp'], commit=buildstamp.head(), remote=info.get('host'))
    with _stage_a_lock():
        buildstamp.clear(lay.stamp_a)
        partialstage._swap(new, lay.src)
        buildstamp._write(lay.stamp_a, stamp)
    if base != lay.src:
        shutil.rmtree(base, ignore_errors=True)
    note(f'remote_build: {lay.name} Stage A from {info.get("host")} (host lane {info.get("lane")}) in {lay.src}: '
         f'{got} of {len(want)} files copied, {len(set(have) - set(want))} removed')
    return got


def base_from_main(lay, wait=120):
    """A worktree without Stage A output of `lay`: copy main's WORK/<game>/src to lay.src + '.base', the base the
    copy-back diffs against (apply), so only the files that differ come over the network (with no base all 6002 DS1
    files took 191 s, 8295 DS2 ones 136 s on Wi-Fi). Unlike stageseed's seed this is no build output (no stamp),
    so a branch that changed Stage A inputs may use it too. Copied, not linked: Stage A rewrites some files in place
    (refresh_rules). Returns the base folder, or None."""
    import buildlock
    if os.path.isdir(lay.src) or not paths.IS_WORKTREE:
        return None
    mwork = os.path.join(paths.MAIN, 'work')
    msrc, base = os.path.join(mwork, lay.name, 'src'), lay.src + '.base'
    if os.path.isdir(base):
        return base
    tmp = f'{base}-{os.getpid()}'
    t0 = time.time()
    try:
        with buildlock.stage_a(mwork, 'remote build base', timeout=wait):
            if not os.path.isfile(os.path.join(msrc, 'game.yaml')):
                return None
            shutil.copytree(msrc, tmp)
        os.rename(tmp, base)
    except (OSError, TimeoutError) as e:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f'remote_build: no base from main\'s {lay.name} Stage A ({e}): every file comes over', flush=True)
        return None
    print(f'remote_build: main\'s {lay.name} Stage A copied as the copy-back base in {time.time() - t0:.0f} s',
          flush=True)
    return base


def _stage_a_lock():
    import buildlock
    return buildlock.stage_a(paths.WORK, 'remote Stage A swap')


_PLAN = object()


COPYBACK_LOG = os.path.join(paths.MAIN, 'work', 'remote-slots', 'copyback.log')


def copyback_report(name, info, st, stream, cb, q, err, states):
    """One line on how a copy-back went (every one, ok or not, to COPYBACK_LOG; returned for a failure's message):
    files and bytes that arrived, the last member, seconds from the host's DONE to the names sent, the first and last
    byte and EOF, both ssh processes' state, the send's exit code and stderr (its @@SENDLOG names the host's log)."""
    import buildslots
    rel = lambda t: f'{t - cb["done"]:.1f}' if t else '-'
    text = b''.join(err).decode('utf-8', 'replace')
    hostlog = next((l.split(' ', 1)[1] for l in text.splitlines() if l.startswith('@@SENDLOG ')), '-')
    rest = ' | '.join(l for l in text.splitlines() if l.strip() and not l.startswith('@@SENDLOG '))[-600:]
    line = (f'{name} lane {info.get("lane")}: {st.get("got", 0)} of {st.get("need", "?")} files, {stream.n} bytes, '
            f'last {st.get("last")}; s after DONE: names {rel(cb.get("names"))}, first byte {rel(stream.first)}, '
            f'last byte {rel(stream.last)}, EOF {rel(stream.eof)}, failure {rel(cb.get("fail"))}; {states}; '
            f'send exit {q.returncode}, stderr {rest or "-"}; host log {hostlog}')
    buildslots.append(COPYBACK_LOG, f'{time.strftime("%Y-%m-%dT%H:%M:%S")}\t{os.getpid()}\t{line}\n')
    return line


def run(name, game, rest, regions=_PLAN, times=None):
    """regions: as partialstage.plan returned them for rest (buildslots.remote_stage_a has planned already); times:
    a dict that gets the seconds of each phase (push, remote, copy-back)."""
    import buildlock, buildstamp, partialstage
    h = host(name)
    if game not in GAMES:
        raise SystemExit(f'game {game!r}: ds1 or ds2')
    script, start = GAMES[game]
    lay = paths.DS1 if game == 'ds1' else paths.DS2
    t0 = time.time()
    times = {} if times is None else times
    with buildlock.held(paths.WORK, 'build'):                  # as build_game.py: no local build of this WORK meanwhile
        if regions is _PLAN:
            regions = partialstage.plan(rest, game, start)
        base_from_main(lay)
        args = ['--full'] if regions is None else [f'{r:02X}' for r in regions]
        sha = snapshot()
        ref = f'refs/heads/snap/{sha[:12]}-{secrets.token_hex(4)}'
        push(name, h, sha, ref)
        t1 = time.time()
        times['push'] = t1 - t0
        print(f'remote_build: {game} Stage A {" ".join(args)} of {sha[:10]} on {name}', flush=True)
        p = ssh(name, h, 'run', {'sha': sha, 'ref': ref, 'game': game, 'script': script, 'args': args,
                                 'caffeinate': h.get('caffeinate', False)},
                stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        stop = threading.Event()

        def beat():
            while not stop.wait(BEAT_S):
                try:
                    p.stdin.write(b'.'); p.stdin.flush()
                except OSError:
                    return
        threading.Thread(target=beat, daemon=True).start()
        info = None
        try:
            for line in p.stdout:
                if line.startswith(b'@@DONE '):
                    info = dict(json.loads(line[7:]), host=name)
                    break
                if line.startswith(b'@@BUSY'):
                    print(f'remote_build: every lane of {name} is busy', file=sys.stderr)
                    return BUSY
                if line.startswith((b'@@PID ', b'@@LANE ', b'@@EXIT ')):
                    continue
                sys.stdout.buffer.write(line); sys.stdout.flush()
            if info is None:
                return p.wait() or 255
            t2 = time.time()
            times['remote'] = t2 - t1
            q = ssh(name, h, 'send', {'src': info['src']}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE)
            err = []                               # q's stderr, drained so a chatty host cannot block it
            drain = threading.Thread(target=lambda: err.extend(q.stderr), daemon=True)
            drain.start()
            st, cb = {}, {'done': t2}
            stream = Counted(q.stdout)

            def fetch(rels):
                # names, a blank line; stdin stays open until the whole tar is read (send waits for its EOF), so
                # the host never closes the channel first: see send in REMOTE
                cb['names'] = time.time()
                q.stdin.write('\n'.join(rels).encode() + b'\n\n'); q.stdin.flush()
                return stream

            def hang_up():
                try:
                    q.stdin.close()
                except OSError:
                    pass
            try:
                apply(lay, info, fetch, stats=st)
                hang_up()
                q.stdout.read()                    # what is left (all of an empty tar when nothing was fetched)
            except BaseException as e:
                cb['fail'] = time.time()
                states = f'send ssh {q.poll()}, run ssh {p.poll()} at the failure'   # None = still running
                hang_up()
                try:
                    q.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    q.kill(); q.wait()
                drain.join(5)
                raise SystemExit(f'{type(e).__name__}: {e}; ' + copyback_report(name, info, st, stream, cb, q, err,
                                                                                 states)) from e
            else:
                try:
                    q.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    q.kill(); q.wait()
                drain.join(5)
                copyback_report(name, info, st, stream, cb, q, err, 'ok')
            times['copy-back'] = time.time() - t2
            p.stdin.write(b'D'); p.stdin.flush()
        finally:
            stop.set()
            try:
                p.stdin.close()
            except OSError:
                pass
            p.wait()
        why = buildstamp.a_stale(buildstamp._read(lay.stamp_a), lay)
        if why:
            print(f'remote_build: the Stage A just copied is already stale here: {why}', flush=True)
    print(f'remote_build: {game} Stage A on {name} in {time.time() - t0:.0f} s', flush=True)
    return 0


def selftest():
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        cfg = os.path.join(tmp, 'h.json')
        json.dump({'x': {'root': 'r', 'python': 'p', 'lanes': 2, 'jobs': 4, 'env': {}}}, open(cfg, 'w'))
        if load_hosts(cfg)['x']['lanes'] != 2:
            bad.append('host config not read')
        json.dump({'x': {'root': 'r', 'python': 'p', 'lanes': 0, 'jobs': 4, 'env': {}}}, open(cfg, 'w'))
        try:
            load_hosts(cfg); bad.append('lanes 0 accepted')
        except SystemExit:
            pass
        json.dump({'x': {'root': 'r'}}, open(cfg, 'w'))
        try:
            load_hosts(cfg); bad.append('missing keys accepted')
        except SystemExit:
            pass
        cmdline = remote_cmd({'root': 'r', 'python': '/p y', 'lanes': 1, 'jobs': 4, 'env': {'A': '~/a b'}}, 'status', {})
        words = shlex.split(cmdline)
        if (words[:3] != ['/p y', '-c', BOOT] or zlib.decompress(base64.b64decode(words[3])).decode() != REMOTE
                or json.loads(words[5])['env'] != {'A': '~/a b'}):
            bad.append('remote command line')
        # remote-build-windows-host: a Windows host's line turns MSYS path conversion off; a POSIX one has no prefix
        win = shlex.split(remote_cmd({'os': 'windows', 'root': 'r', 'python': 'C:/P y/python.exe', 'lanes': 1,
                                      'jobs': 4, 'env': {}}, 'status', {}))
        if win[:3] != ['MSYS_NO_PATHCONV=1', 'MSYS2_ARG_CONV_EXCL=*', 'C:/P y/python.exe'] or len(cmdline) > 16000:
            bad.append(f'windows command line: {win[:3]}, POSIX length {len(cmdline)}')
        try:
            json.dump({'x': {'root': 'r', 'python': 'p', 'lanes': 1, 'jobs': 1, 'env': {}, 'os': 'dos'}},
                      open(cfg, 'w'))
            load_hosts(cfg); bad.append('unknown os accepted')
        except SystemExit:
            pass
        # snapshot: a small file goes, a big one stays out; a folder of many small files over dir_max stays out
        # whole; a small folder goes, minus its one big file
        u = os.path.join(tmp, 'u')
        for r, n in (('a.txt', 10), ('big.bin', 300), ('copy/1', 60), ('copy/2', 60), ('new/x.py', 10),
                     ('new/huge', 300)):
            os.makedirs(os.path.dirname(os.path.join(u, r)), exist_ok=True)
            open(os.path.join(u, r), 'wb').write(b'x' * n)
        kept, skipped = untracked_split(u, ['a.txt', 'big.bin', 'copy/', 'new/'],
                                        ['a.txt', 'big.bin', 'copy/1', 'copy/2', 'new/x.py', 'new/huge'],
                                        file_max=100, dir_max=100)
        if kept != ['a.txt', 'new/x.py'] or skipped != [('big.bin', 300, 1), ('copy/', 120, 2), ('new/huge', 300, 1)]:
            bad.append(f'untracked split {kept} {skipped}')
        # copy-back: a changed, a removed, a new and an unchanged file; a kept full Stage A sharing hard links with
        # the old src must keep its content
        import diskspace, partialstage, buildstamp
        lay = type('L', (), {})()
        lay.name, lay.src, lay.stamp_a = 'ds9', os.path.join(tmp, 'src'), os.path.join(tmp, 'stamp-a.json')
        os.makedirs(os.path.join(lay.src, 'bin'))
        for r, t in (('same.txt', 'same'), ('bin/chg.txt', 'old'), ('gone.txt', 'gone')):
            open(os.path.join(lay.src, *r.split('/')), 'w').write(t)
        keep = os.path.join(tmp, 'keep')
        shutil.copytree(lay.src, keep, copy_function=diskspace.link_or_copy)
        remote = os.path.join(tmp, 'remote')
        os.makedirs(os.path.join(remote, 'bin'))
        for r, t in (('same.txt', 'same'), ('bin/chg.txt', 'new'), ('bin/add.txt', 'add')):
            open(os.path.join(remote, *r.split('/')), 'w').write(t)
        info = {'files': manifest(remote), 'stamp': {'files': {}, 'commit': 'abc'}, 'host': 'h', 'lane': 1}
        asked = []

        def fetch(rels):
            asked.extend(rels)
            return io.BytesIO(tar_of(remote, rels))
        import contextlib
        with mock_attr(sys.modules[__name__], '_stage_a_lock', contextlib.nullcontext):
            got = apply(lay, info, fetch, note=lambda s: None)
        if sorted(asked) != ['bin/add.txt', 'bin/chg.txt'] or got != 2:
            bad.append(f'copy-back fetched {asked}')
        if manifest(lay.src) != info['files']:
            bad.append('copy-back result differs from the host\'s src')
        if open(os.path.join(keep, 'bin', 'chg.txt')).read() != 'old':
            bad.append('copy-back wrote through a hard link into the kept Stage A')
        st = json.load(open(lay.stamp_a))
        if st.get('remote') != 'h' or st.get('commit') != buildstamp.head():
            bad.append(f'stamp {st}')
        if os.path.exists(lay.src + '.remote'):
            bad.append('scratch copy left behind')
        # no src yet: the copy-back diffs against main's copy in <src>.base, and removes it
        lay.src = os.path.join(tmp, 'src2')
        shutil.copytree(remote, lay.src + '.base')
        open(os.path.join(lay.src + '.base', 'same.txt'), 'w').write('stale')
        asked.clear()
        with mock_attr(sys.modules[__name__], '_stage_a_lock', contextlib.nullcontext):
            apply(lay, info, fetch, note=lambda s: None)
        if asked != ['same.txt'] or manifest(lay.src) != info['files'] or os.path.exists(lay.src + '.base'):
            bad.append(f'copy-back on a base fetched {asked}')
    print('remote_build selftest:', 'ok' if not bad else 'FAILED: ' + '; '.join(bad))
    return 1 if bad else 0


class mock_attr:
    def __init__(self, obj, name, value):
        self.obj, self.name, self.value = obj, name, value

    def __enter__(self):
        self.old = getattr(self.obj, self.name)
        setattr(self.obj, self.name, self.value)

    def __exit__(self, *exc):
        setattr(self.obj, self.name, self.old)


def selftest_host(name):
    """A dropped connection kills the remote process group: start `sleep` under the host side, kill our ssh, then
    ask whether the sleep is still alive."""
    h = host(name)
    p = ssh(name, h, 'sleeptest', {'secs': 600}, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    pid = None
    for line in p.stdout:
        if line.startswith(b'@@PID '):
            pid = json.loads(line[6:])['pid']
            break
    if pid is None:
        print('remote_build selftest-host: FAILED: no pid from', name)
        return 1
    if not call(name, h, 'alive', {'pid': pid})['alive']:
        print('remote_build selftest-host: FAILED: the test process died early')
        return 1
    p.kill(); p.wait()
    for _ in range(30):
        time.sleep(2)
        if not call(name, h, 'alive', {'pid': pid})['alive']:
            print(f'remote_build selftest-host: ok (remote pid {pid} killed after the connection dropped)')
            return 0
    print(f'remote_build selftest-host: FAILED: remote pid {pid} still alive 60 s after the connection dropped')
    return 1


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    if argv[0] == '--selftest':
        return selftest()
    if argv[0] == '--selftest-host' and len(argv) == 2:
        return selftest_host(argv[1])
    if argv[0] == 'setup' and len(argv) == 2:
        return setup(argv[1])
    if argv[0] == 'status':
        return status(argv[1:])
    if argv[0] == 'prune' and len(argv) == 2:
        return prune(argv[1])
    if argv[0] == 'run' and len(argv) >= 3:
        return run(argv[1], argv[2], argv[3:])
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)
    sys.exit(main(sys.argv[1:]))
