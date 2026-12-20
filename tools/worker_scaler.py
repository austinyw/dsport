"""Scale the workers to the build capacity that is up now (worker-autoscale, user 2026-12-20).

Usage (the venv's python.exe):
  worker_scaler.py              compute the targets now, write them to SCALE (work/worker-scale.json), print why
  worker_scaler.py --dry-run    compute and print only
  worker_scaler.py --loop [M]   do it every M minutes (default 10) until Ctrl+C
  worker_scaler.py --selftest   offline checks with fake hosts, clock and build times

Why: workers mostly wait for Stage A slots (2026-12-19 noon to 2026-12-20 01:00: ~7 min a full Stage A, 10.5 h in
all). The slots change over the day: this PC's buildslots.SLOTS and the Mac always; ebonhawk, kidscompy and linuxbox
only from 23:00 to 05:00 (their `hours` in tools/remote_hosts.json, see buildslots.in_hours). So the number of
workers that can be kept busy changes too.

Capacity: this PC's SLOTS (weight 1) plus, for each remote host that is in the pool, inside its hours for at least
WIND_DOWN_MIN more minutes (a task started later would build after the host left), not marked down
(buildslots.remote_down) and answering `remote_build.py status`: lanes x speed x games. Speed: this PC's median full
DS1 Stage A (pool wait left out) over the host's median `A@host` DS1 one in work/build-times.jsonl (the last
SPEED_SAMPLES of each; 1.0 under MIN_SAMPLES; clamped to 0.2-2). Games: 0.5 for a host that takes one game only.
Workers = PER_SLOT x capacity (tonight's 10 workers kept ~6.3 effective slots busy with a short queue), split by
BACKENDS (share, then min/max); the session cap (paths.SESSION_SLOTS's machine-wide slots) = their sum.

Every workers.py supervisor recomputes SCALE when it is over 9 min old (workers.keep_scaled; a lock lets one do it),
so the targets follow the hours and the hosts while workers run, with no scheduled task.
workers.py reads SCALE before each new task (worker_scaler.target): a worker numbered above its backend's target
finishes its task, then pauses until the target rises (the soft stop; work/workers.stop still stops them all). A
supervisor's -n is the most it can run: start it with its backend's `max`. SCALE older than STALE_MIN (the scaler
stopped) is ignored: then -n and DS_SESSION_SLOTS rule as before.
"""
import json, os, statistics, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

SCALE = os.path.join(paths.MAIN, 'work', 'worker-scale.json')
LOG = os.path.join(paths.MAIN, 'work', 'worker-scale.log')
PER_SLOT = 1.5
WIND_DOWN_MIN = 60
STALE_MIN = 120
SPEED_SAMPLES, MIN_SAMPLES = 30, 3
# share of the workers, and the bounds of each backend's target (max: start its supervisor with -n max)
BACKENDS = {'claude': {'share': 0.2, 'min': 2, 'max': 4}, 'codex': {'share': 0.8, 'min': 6, 'max': 14}}


def read(path=None, now=None):
    """SCALE's content, or None when it is missing, unreadable or older than STALE_MIN."""
    try:
        with open(path or SCALE, encoding='utf-8') as f:
            s = json.load(f)
    except (OSError, ValueError):
        return None
    if (now if now is not None else time.time()) - s.get('epoch', 0) > STALE_MIN * 60:
        return None
    return s


def target(backend, path=None):
    """The scaled number of workers for `backend` ('claude', 'codex', ...), or None (no scaling: -n rules)."""
    s = read(path)
    return None if s is None else s.get('workers', {}).get(backend)


def session_slots(path=None):
    """The scaled machine-wide session cap, or paths.SESSION_SLOTS (DS_SESSION_SLOTS) without one."""
    s = read(path)
    return s['session_slots'] if s and s.get('session_slots') else paths.SESSION_SLOTS


def speeds(times_path=None, hosts=()):
    """{host: speed relative to this PC} from the build-times log (see the module docstring)."""
    import buildslots
    local, remote = [], {}
    try:
        with open(times_path or buildslots.TIMES, encoding='utf-8') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get('game') != 'ds1' or not r.get('total'):
                    continue
                if r.get('stage') == 'A':
                    local.append(r['total'] - (r.get('phases') or {}).get('pool-wait', 0))
                elif str(r.get('stage', '')).startswith('A@'):
                    remote.setdefault(r['stage'][2:], []).append(r['total'])
    except OSError:
        pass
    out = {}
    for h in hosts:
        got = remote.get(h, [])[-SPEED_SAMPLES:]
        if len(got) < MIN_SAMPLES or len(local) < MIN_SAMPLES:
            out[h] = 1.0
        else:
            out[h] = min(2.0, max(0.2, statistics.median(local[-SPEED_SAMPLES:]) / statistics.median(got)))
    return out


def compute(now=None, hosts=None, reachable=None, times_path=None, slots=None):
    """{'session_slots', 'workers': {backend: n}, 'capacity', 'hosts': {host: (weight or 0, why)}}.
    hosts/reachable/times_path/slots: for the selftest (default: remote_hosts.json, a `status` call, the log)."""
    import buildslots
    now = time.time() if now is None else now
    if hosts is None:
        import remote_build
        hosts = remote_build.load_hosts()
    if reachable is None:
        import remote_build

        def reachable(name, h):
            try:
                remote_build.call(name, h, 'status')
                return True
            except SystemExit:
                return False
    pooled = {n: h for n, h in hosts.items() if h.get('pool', 'off') in buildslots.POOL_TIERS}
    speed = speeds(times_path, pooled)
    cap, seen = float(buildslots.SLOTS if slots is None else slots), {}
    for n, h in pooled.items():
        if not buildslots.in_hours(h, now):
            seen[n] = (0, f'outside its hours {h["hours"]}')
        elif not buildslots.in_hours(h, now + WIND_DOWN_MIN * 60):
            seen[n] = (0, f'its hours {h["hours"]} end within {WIND_DOWN_MIN} min')
        elif buildslots.remote_down(n, now):
            seen[n] = (0, f'marked down: {buildslots.remote_down(n, now)}')
        elif not reachable(n, h):
            seen[n] = (0, 'unreachable')
        else:
            w = h['lanes'] * speed[n] * (0.5 if len(h.get('games', ('ds1', 'ds2'))) == 1 else 1.0)
            cap += w
            seen[n] = (round(w, 2), f'{h["lanes"]} lanes x speed {speed[n]:.2f}'
                                    + (' x 0.5 (one game)' if len(h.get('games', ('ds1', 'ds2'))) == 1 else ''))
    total = round(PER_SLOT * cap)
    workers = {}
    for b, c in BACKENDS.items():
        workers[b] = max(c['min'], min(c['max'], round(total * c['share'])))
    return {'session_slots': sum(workers.values()), 'workers': workers, 'capacity': round(cap, 2), 'hosts': seen}


def write(s, now=None, path=None, log=None):
    now = time.time() if now is None else now
    out = dict(s, epoch=now, at=time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(now)))
    path = path or SCALE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    os.replace(path + '.tmp', path)
    prev = None
    try:
        prev = json.load(open(path + '.prev', encoding='utf-8'))
    except (OSError, ValueError):
        pass
    if not prev or (prev.get('workers'), prev.get('session_slots')) != (s['workers'], s['session_slots']):
        with open(log or LOG, 'a', encoding='utf-8') as f:            # a line per change, not per run
            f.write(f'{out["at"]} {describe(s)}\n')
    with open(path + '.prev', 'w', encoding='utf-8') as f:
        json.dump({'workers': s['workers'], 'session_slots': s['session_slots']}, f)


def describe(s):
    hosts = ', '.join(f'{n} {w}' if w else f'{n} 0 ({why})' for n, (w, why) in s['hosts'].items())
    return (f'capacity {s["capacity"]} slots ({hosts}) -> workers '
            + ', '.join(f'{b} {n}' for b, n in s['workers'].items()) + f', session cap {s["session_slots"]}')


def selftest():
    import tempfile, buildslots
    bad = []
    hosts = {'mac': {'pool': 'first', 'lanes': 3},
             'eb': {'pool': 'first', 'lanes': 3, 'hours': '23:00-05:00'},
             'kid': {'pool': 'last', 'lanes': 1, 'games': ['ds1'], 'hours': '23:00-05:00'},
             'off': {'lanes': 4}}
    at = lambda hh, mm: time.mktime((2026, 12, 20, hh, mm, 0, 0, 0, -1))
    with tempfile.TemporaryDirectory() as tmp:
        old = buildslots.REMOTE_DIR
        buildslots.REMOTE_DIR = os.path.join(tmp, 'rs')
        try:
            times = os.path.join(tmp, 't.jsonl')
            with open(times, 'w') as f:
                for _ in range(5):
                    f.write(json.dumps({'game': 'ds1', 'stage': 'A', 'total': 1100, 'phases': {'pool-wait': 100}}) + '\n')
                    f.write(json.dumps({'game': 'ds1', 'stage': 'A@mac', 'total': 500}) + '\n')
                    f.write(json.dumps({'game': 'ds1', 'stage': 'A@kid', 'total': 4000}) + '\n')
            sp = speeds(times, ['mac', 'kid', 'eb'])
            if sp != {'mac': 2.0, 'kid': 0.25, 'eb': 1.0}:
                bad.append(f'speeds {sp}')
            up = lambda n, h: True
            day = compute(at(12, 0), hosts, up, times, slots=3)
            # 3 + 3 x 2.0 = 9 -> 13.5 -> 14 (round half to even) -> claude 3 (2.8), codex 11
            if day['capacity'] != 9.0 or day['workers'] != {'claude': 3, 'codex': 11} or day['session_slots'] != 14:
                bad.append(f'day {day}')
            night = compute(at(1, 0), hosts, up, times, slots=3)
            # + eb 3 x 1.0 + kid 1 x 0.25 x 0.5 = 12.125 -> 18 -> claude 4 (max), codex 14 (max)
            if night['capacity'] != 12.12 or night['workers'] != {'claude': 4, 'codex': 14}:
                bad.append(f'night {night}')
            late = compute(at(4, 30), hosts, up, times, slots=3)
            if late['hosts']['eb'][0] != 0 or 'end within' not in late['hosts']['eb'][1] or late['capacity'] != 9.0:
                bad.append(f'wind-down {late}')
            gone = compute(at(1, 0), hosts, lambda n, h: n != 'eb', times, slots=3)
            if gone['hosts']['eb'] != (0, 'unreachable') or 'off' in gone['hosts']:
                bad.append(f'unreachable {gone}')
            small = compute(at(12, 0), {}, up, times, slots=1)
            if small['workers'] != {'claude': 2, 'codex': 6}:
                bad.append(f'minimums {small}')
            # the file: written atomically, a log line only on a change, stale after STALE_MIN
            p, lg = os.path.join(tmp, 'scale.json'), os.path.join(tmp, 'scale.log')
            write(day, at(12, 0), p, lg)
            write(day, at(12, 10), p, lg)
            write(night, at(23, 0), p, lg)
            if len(open(lg).read().splitlines()) != 2:
                bad.append(f'log lines {open(lg).read()}')
            if (read(p, at(23, 30)) or {}).get('workers') != night['workers'] or read(p, at(23, 0) + 121 * 60):
                bad.append('read / stale')
            write(night, time.time() - 3 * 3600, p, lg)
            if target('codex', p) is not None or session_slots(p) != paths.SESSION_SLOTS:
                bad.append('a stale file still sets the target')
            write(night, None, p, lg)
            if target('codex', p) != 14 or session_slots(p) != 18:
                bad.append(f'fresh file: target {target("codex", p)}, slots {session_slots(p)}')
        finally:
            buildslots.REMOTE_DIR = old
    print('worker_scaler selftest:', 'ok' if not bad else 'FAILED: ' + '; '.join(bad))
    return 1 if bad else 0


def main(argv):
    if argv[:1] == ['--selftest']:
        return selftest()
    if argv[:1] == ['--loop']:
        every = float(argv[1]) if len(argv) > 1 else 10.0
        while True:
            s = compute()
            write(s)
            print(time.strftime('%H:%M'), describe(s), flush=True)
            time.sleep(every * 60)
    s = compute()
    print(describe(s))
    if argv[:1] != ['--dry-run']:
        write(s)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
