"""What a player sees while the installer works: the game, the step, percent done and the time left (task
installer-progress). A dev checkout never uses it: install.py and the build scripts print there as they always did.

Two processes. install.py starts one child install.py per game with DS_PROGRESS=1 and its output in a pipe
(run_game). The child and its build print all their usual lines, which go to the log file only, and event lines
(`event`, `say`, `fail`: a line starting with MARK) that this module reads: the build's phases (buildslots.stage_start,
phase, progress, pool_opened), a note for the player, or why it stopped.

The estimate: UNITS lists each game's phases with their seconds on the dev PC at 8 workers. Work done is the finished
units plus the running one's share; seconds left = the work left times the speed of this PC so far. The running
unit's share comes from its time, held near (SLACK) the share of items (dialogs, handlers) it finished; so a slow
unit keeps the number moving and a hung one lets it stop. Percent only goes up: each step closes the part of what is
left that was done since the one before (Progress._advance), also when the worker count changes the weights.
Renew the numbers from work/build-times.jsonl (tools/build_times.py; its records hold `items` too) after a change
that moves much time between the phases.

usage: installprogress.py --selftest
       installprogress.py --check <install.log>    of a finished install: the longest time without a change, whether
                                                   the percentage ever fell, the estimate at half time against the real one
"""
import os, re, subprocess, sys, threading, time

MARK = '@@install '
ENV = 'DS_PROGRESS'
LOG_NAME = 'install.log'
SLACK = 0.15             # a unit's share by time may differ this much from its share by items, 0.3 of the rest above it
                         # (the first dialogs come late: the pool builds all, the results are taken in order)
EVERY_S = 20             # a line this often (and at each new step)
LEARN_S = 45             # no time left before this much ran after the first step: the speed of this PC is unknown

PROBE_LOOPS, PROBE_S = 1_000_000, 0.024    # probe()'s loop and its seconds on the dev PC

STEPS = ('Reading the game files', 'Converting the maps and creatures', 'Translating the conversations',
         'Translating the scripts', 'Finishing the texts and pictures', 'Building the new game')
# (step, stage, phases, seconds DS1, seconds DS2, how it slows down with fewer than 8 workers: (8 / n) ** this)
# Stage A: build-times.jsonl 2026-12-25T00:13 (ds1) and T00:20 (ds2), but DS2's two translation units from the
# builds of T15:32 and T17:06 (with ds1-yes-no-assumed-yes, which made its dialogs slower), divided by 1.4
# for the load; Stage B: the quickest full builds from 2026-12-25 05:00 on.
UNITS = (
    (0, 'a', ('records',), 1, 1, 0),
    (0, 'a', ('ui-art', 'audio', 'movies', 'speech', 'setup'), 2, 6, 0),
    (1, 'a', ('region-art', 'actors', 'exits'), 8, 8, 0.4),
    (2, 'a', ('dialogs',), 30, 190, 0.45),
    (3, 'a', ('scripts', 'script-dialogs'), 42, 480, 0.45),
    (3, 'a', ('script-creatures', 'stores-journal'), 7, 14, 0),
    (3, 'a', ('instances',), 11, 15, 0.4),
    (4, 'a', ('portraits-narrators', 'effects-doors'), 12, 22, 0.3),
    (4, 'a', ('dialog-dedupe',), 9, 14, 0),
    (4, 'a', ('area-sources', 'items', 'rules', 'swap'), 10, 46, 0),
    (5, 'b', ('merge', 'assets'), 2, 3, 0),
    (5, 'b', ('b-dialogs',), 13, 46, 0.2),
    (5, 'b', ('b-scripts',), 6, 92, 0.2),
    (5, 'b', ('areas', 'area-art-pack'), 6, 4, 0.2),
    (5, 'b', ('stores-pregens-spells', 'start-gui-cfg'), 1, 13, 0),
    (5, 'b', ('check-anims',), 8, 39, 0),
)
# items a full build finishes in a unit: {phase: {kind: (count DS1, count DS2, share of the unit)}}
ITEMS = {'dialogs': {'dialogs': (166, 173, 1.0)},
         'scripts': {'regions': (32, 19, 0.35), 'script-dialogs': (1485, 2968, 0.4), 'handlers': (1469, 1589, 0.25)}}


# --- the child's side

def on():
    """True in the child of an install that shows progress."""
    return os.environ.get(ENV) == '1'


def event(*words):
    if on():
        print(MARK + ' '.join(map(str, words)).replace('\n', '\\n'), flush=True)


def say(text):
    """A line the player should see (a note, a warning, how to start the game); a plain print in a dev checkout."""
    event('say', text) if on() else print(text, flush=True)


def child(main, argv):
    """main(argv) in the child: an error that stops it is told to the parent, its traceback goes to the log."""
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    try:
        main(argv)
    except SystemExit as e:
        if isinstance(e.code, str):
            event('fail', e.code)
            sys.exit(1)
        raise
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.CalledProcessError as e:                  # its own error is in the log, above the traceback
        cmd = e.cmd if isinstance(e.cmd, (list, tuple)) else [str(e.cmd)]
        name = next((c for c in cmd if str(c).endswith('.py')), cmd[0])
        event('fail', f'{os.path.basename(str(name))} stopped with exit code {e.returncode}')
        raise
    except BaseException as e:
        event('fail', f'{type(e).__name__}: {e}')
        raise


# --- the parent's side

def probe():
    """Seconds this PC takes for one second of the dev PC, from a short loop: the speed until the build shows it."""
    best = 9.0
    for _ in range(3):
        t, n = time.perf_counter(), 0
        for i in range(PROBE_LOOPS):
            n += i & 3
        best = min(best, time.perf_counter() - t)
    return min(8.0, max(0.5, best / PROBE_S))


def creep(x):
    """The share of a unit done after x times its expected seconds: x, slower from 0.7 on, never quite 1."""
    return max(0.0, x) if x < 0.7 else 1 - 0.09 / (x - 0.4)


class Unit:
    def __init__(self, game, row):
        self.step, self.stage, self.phases, s1, s2, self.power = row
        self.seconds = s1 if game == 'ds1' else s2
        self.kinds = {k: (n1 if game == 'ds1' else n2, share)
                      for k, (n1, n2, share) in ITEMS.get(self.phases[0], {}).items()}
        self.items, self.share, self.began = {}, 0.0, None

    def weight(self, workers):
        return self.seconds * (8 / min(8, max(1, workers))) ** self.power

    def by_items(self):
        """The share of its items that are done, or None for a unit that counts none."""
        if not self.kinds:
            return None
        return sum(share * min(1.0, self.items.get(k, 0) / n) for k, (n, share) in self.kinds.items())

    def real_share(self):
        """The share the time left is worked out from: `share` leans on the expected time, which the items correct
        more and more as they come in."""
        items = self.by_items()
        if items is None or self.share == 1:
            return self.share
        return items + (self.share - items) * (1 - items) ** 3


class Progress:
    """The state of an install of `games` (slugs, in order). stage: 'all', 'a' or 'b' (install.py --stage); speed:
    probe()'s."""

    def __init__(self, games, stage='all', workers=8, clock=time.perf_counter, speed=1.0):
        self.guess, self.games, self.workers, self.clock = speed, list(games), workers, clock
        self.units = {g: [Unit(g, row) for row in UNITS if stage in ('all', row[1])] for g in games}
        self.steps = sorted({u.step for us in self.units.values() for u in us})
        self.percent, self.since = 0.0, None              # since: (when, the work done then) the first step ended
        self.game, self.at, self.letter, self.over = None, -1, 'a', set()
        self.left = self._left()

    def _left(self):
        return sum(u.weight(self.workers) * (1 - u.share) for g in self.games if g not in self.over
                   for u in self.units[g])

    def _speed(self):
        """Seconds this PC takes for one second of the dev PC, from what it did since the first step (its download of
        the music synthesizer says nothing about the PC)."""
        if self.since is None:
            return self.guess
        return (self.clock() - self.since[0] + 10 * self.guess) / (max(0.0, self._done() - self.since[1]) + 10)

    def _done(self):
        return sum(u.weight(self.workers) * u.real_share() for us in self.units.values() for u in us)

    def _advance(self):
        left = self._left()
        if self.left > 0:
            self.percent = 100 - (100 - self.percent) * min(1.0, left / self.left)
        self.left = left

    def start(self, game):
        self.game, self.at, self.letter = game, -1, 'a'

    def finish(self, game):
        """The child of `game` ended: whatever it left out (it failed) is not waited for."""
        self.tick()
        self.over.add(game)
        for u in self.units[game]:
            u.share = 1.0 if u.began is not None or u.share else u.share
        self._advance()
        self.game = None

    def event(self, words):
        kind, args = words[0], words[1:]
        if self.game is None:
            return
        if kind == 'stage' and args:
            self.letter = args[0].lower()[:1]
        elif kind == 'phase' and args:
            self._phase(args[0])
        elif kind == 'item' and len(args) == 2 and 0 <= self.at:
            self.units[self.game][self.at].items[args[0]] = int(args[1])
        elif kind == 'pool' and args and self.letter == 'a' and int(args[0]) != self.workers:
            self.tick()
            done, self.workers = self._done(), int(args[0])
            if self.since:
                self.since = self.since[0], self.since[1] * self._done() / done if done else 0.0
            self.left = self._left()                   # new weights: the percentage stays where it is

    def _phase(self, name):
        if self.letter == 'b' and name in ('dialogs', 'scripts'):
            name = 'b-' + name
        units = self.units[self.game]
        i = next((i for i, u in enumerate(units) if name in u.phases), -1)
        if i <= self.at:                               # unknown, the same unit, or an early phase that comes back
            return
        self.tick()
        for u in units[max(0, self.at):i]:
            u.share = 1.0
        self.at, units[i].began = i, self.clock()
        if self.since is None and units[i].step > 0:
            self.since = self.clock(), self._done()
        self._advance()

    def tick(self):
        """Bring the running unit's share up to now."""
        if self.game is None or self.at < 0:
            return
        u = self.units[self.game][self.at]
        w = u.weight(self.workers) * self._speed()
        share = creep((self.clock() - u.began) / w)
        items = u.by_items()
        if items is not None:
            ahead = share - items
            share = items + max(-SLACK, ahead if ahead < SLACK else SLACK + (ahead - SLACK) * 0.3)
        u.share = max(u.share, min(share, 0.995))
        self._advance()

    def seconds_left(self):
        return self._speed() * sum(u.weight(self.workers) * (1 - u.real_share())
                                   for g in self.games if g not in self.over for u in self.units[g])

    def step(self):
        """(number, count, name) of the running step."""
        s = self.units[self.game][max(self.at, 0)].step
        return self.steps.index(s) + 1, len(self.steps), STEPS[s]

    def line(self, titles):
        n, m, name = self.step()
        k = self.games.index(self.game)
        game = (f'Game {k + 1} of {len(self.games)} ({titles[self.game]})' if len(self.games) > 1
                else titles[self.game])
        known = self.since and self.clock() - self.since[0] >= LEARN_S
        return (f'{self.percent:5.1f}% done - {game}, step {n} of {m}: {name}'
                + (f' - {time_left(self.seconds_left())}' if known else ''))


def time_left(s):
    m = round(s / 60)
    if s < 45:
        return 'less than a minute left'
    if m < 90:
        return f'about {max(m, 1)} minute{"s" if m > 1 else ""} left'
    return f'about {m // 60} h {m % 60:02d} min left'


class Install:
    """One run of the installer for a player: the log file, the progress lines and the children."""

    def __init__(self, out, titles):
        """out: the folder the games go to; the log goes there too. titles: {slug: the game's name}."""
        self.titles, self.path, self.lock = titles, os.path.join(os.path.abspath(out), LOG_NAME), threading.Lock()
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            self.file = open(self.path, 'w', encoding='utf-8', errors='replace', newline='\n')
        except OSError as e:
            sys.exit(f'The installer cannot write to {os.path.dirname(self.path)}: {e}')
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='replace')
        self.log(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {subprocess.list2cmdline(sys.argv)}')
        self.progress, self.why, self.last = None, None, ''

    def log(self, line):
        with self.lock:
            try:
                self.file.write(f'{time.strftime("%H:%M:%S")} {line}\n')
                self.file.flush()
            except OSError:                            # a full disk: the build itself says so
                pass

    def tell(self, line):
        """A line for the player, in the log too."""
        print(line, flush=True)
        self.log('> ' + line)

    def begin(self, games, stage, workers):
        self.progress = Progress(games, stage, workers, speed=probe())
        self.tell('This takes a while: about a quarter of an hour on a fast PC, longer on an older one. '
                  'You can use the PC for other things meanwhile.')

    def _read(self, pipe):
        for raw in pipe:
            line = raw.decode('utf-8', 'replace').rstrip()
            i = line.find(MARK)                        # a worker's unfinished line may stand before it
            if i < 0:
                self.log(line)
                self.last = line.strip() or self.last
                continue
            kind, _, rest = line[i + len(MARK):].partition(' ')
            if kind == 'say':
                self.tell(rest.replace('\\n', '\n'))
            elif kind == 'fail':
                self.why = rest.replace('\\n', '\n')
                self.log('failed: ' + self.why)
            else:
                self.log(f'[{kind} {rest}]')
                with self.lock:
                    self.progress.event([kind, *rest.split()])

    def run_game(self, game, argv):
        """Run argv, the child that builds `game`, and show its progress. Returns its exit code."""
        env = {**os.environ, ENV: '1', 'PYTHONIOENCODING': 'utf-8:replace'}
        self.why, self.last = None, ''
        self.progress.start(game)
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        reader = threading.Thread(target=self._read, args=(p.stdout,), daemon=True)
        reader.start()
        shown, told = None, 0.0
        try:
            while True:
                with self.lock:
                    self.progress.tick()
                    step, line = self.progress.step(), self.progress.line(self.titles)
                if step != shown or time.monotonic() - told >= EVERY_S:
                    self.tell(line)
                    shown, told = step, time.monotonic()
                try:
                    code = p.wait(1)
                    break
                except subprocess.TimeoutExpired:
                    pass
        except KeyboardInterrupt:                      # Ctrl+C reaches the child too
            try:
                p.wait(20)
            except subprocess.TimeoutExpired:
                p.kill()
            self.tell(f'Stopped. The log of this run: {self.path}')
            sys.exit(130)
        reader.join(10)                                # a worker that outlives the child may hold the pipe open
        with self.lock:
            self.progress.finish(game)
        if code:
            self.failed(self.titles[game], self.why or self.last or f'exit code {code}')
        return code

    def end(self, built, failed):
        """The last lines of the install: the titles of the games built and failed."""
        if built and not failed:
            self.tell(f'100.0% done - ready to play: {", ".join(built)}')
        elif built:
            self.tell(f'Ready to play: {", ".join(built)}. Failed: {", ".join(failed)} (see {self.path})')

    def failed(self, what, why):
        self.tell(f'{what}: the install FAILED: {why}\nThe full log is in {self.path}')


# --- checks

LINE = re.compile(r'^(\d\d):(\d\d):(\d\d) > +([\d.]+)% done - .*?(?: - (less than a minute|about .*) left)?$')


def seconds_in(text):
    if text.startswith('less'):
        return 30
    h = re.search(r'(\d+) h (\d+) min', text)
    return (int(h[1]) * 60 + int(h[2])) * 60 if h else int(re.search(r'\d+', text)[0]) * 60


def check(lines):
    """Measure an install's progress lines (its log): a dict, see the module text."""
    rows, day = [], 0
    end = None
    for line in lines:
        t = re.match(r'^(\d\d):(\d\d):(\d\d) ', line)
        if not t:
            continue
        s = int(t[1]) * 3600 + int(t[2]) * 60 + int(t[3]) + day
        if end is not None and s < end - 43200:
            day += 86400
            s += 86400
        end = s
        m = LINE.match(line)
        if m:
            rows.append((s, float(m[4]), m[5] and seconds_in(m[5])))
    if len(rows) < 2:
        return None
    start, gap, last = rows[0][0], 0, rows[0]
    for r in rows[1:]:
        gap = max(gap, r[0] - last[0])
        if r[1] > last[1]:
            last = r
    gap = max(gap, end - last[0])
    half = min((r for r in rows if r[2]), key=lambda r: abs(r[0] - (start + end) / 2), default=None)
    return {'total': end - start, 'gap': gap, 'falls': sum(b[1] < a[1] for a, b in zip(rows, rows[1:])),
            'half': half and {'at': half[0] - start, 'percent': half[1], 'said': half[2], 'real': end - half[0],
                              'error': (half[2] - (end - half[0])) / max(1, end - half[0])}}


def simulate(games, workers, slow, stage='all', skew=None, items=True, told=8):
    """Drive a Progress through a made-up install: every unit takes its weight times slow (times skew[phase]).
    Returns (rows of (second, percent, seconds left), the total)."""
    now = [0.0]
    p, rows = Progress(games, stage, told, clock=lambda: now[0], speed=0.7 * slow), []       # probe() is only roughly right
    for g in games:
        p.start(g)
        for i, u in enumerate(p.units[g]):
            if i == 0 or u.stage != p.units[g][i - 1].stage:
                p.event(['stage', u.stage.upper()])
            p.event(['phase', u.phases[0].removeprefix('b-')])
            if u.phases[0] == 'dialogs':
                p.event(['pool', workers])
            n = max(1, round(u.weight(workers) * slow * (skew or {}).get(u.phases[0], 1)))
            for k in range(n):
                now[0] += 1
                if items:
                    for kind, (count, _share) in u.kinds.items():
                        p.event(['item', kind, int(count * (k + 1) / n)])
                p.tick()
                rows.append((now[0], p.percent, p.seconds_left()))
        p.finish(g)
    rows.append((now[0], p.percent, p.seconds_left()))
    return rows, now[0]


def selftest():
    bad = []

    def ok(name, good, note=''):
        print(f'{"ok  " if good else "FAIL"} {name} {note}')
        if not good:
            bad.append(name)
    for name, kw in {
            'dev PC': dict(games=['ds1', 'ds2'], workers=8, slow=1),
            'slow PC, 2 workers': dict(games=['ds1', 'ds2'], workers=2, slow=4),
            'one game': dict(games=['ds2'], workers=5, slow=2),
            'other shares': dict(games=['ds1', 'ds2'], workers=7, slow=2, skew={'scripts': 1.3, 'dialogs': 0.8}),
            'no item counts': dict(games=['ds1', 'ds2'], workers=7, slow=2, items=False),
            'stage b': dict(games=['ds1', 'ds2'], workers=4, slow=3, stage='b')}.items():
        rows, total = simulate(**kw)
        ok(f'{name}: never falls', all(b[1] >= a[1] for a, b in zip(rows, rows[1:])))
        ok(f'{name}: ends at 100', abs(rows[-1][1] - 100) < 1e-6 and rows[-1][2] < 1e-6)
        shown = [(t, round(pc, 1)) for t, pc, _ in rows]
        gap, at = 0, shown[0]
        for r in shown[1:]:
            if r[1] > at[1]:
                gap, at = max(gap, r[0] - at[0]), r
        ok(f'{name}: moves every minute', gap <= 60 - EVERY_S, f'(longest pause {gap:.0f} s)')
        half = rows[len(rows) // 2]
        err = half[2] / (total - half[0]) - 1
        ok(f'{name}: estimate at half time', abs(err) <= 0.3 or kw.get('items') is False, f'({half[2]:.0f} s for {total - half[0]:.0f}, {err:+.0%})')
    now = [0.0]                                        # a failed first game; a hung unit stops moving
    p = Progress(['ds1', 'ds2'], clock=lambda: now[0])
    p.start('ds1')
    p.event(['phase', 'records'])
    now[0] = 5
    before = p.percent
    p.finish('ds1')
    ok('failed game: goes up, the next one is left', before <= p.percent < 100 and p.left > 300)
    p.start('ds2')
    p.event(['stage', 'A'])
    p.event(['phase', 'dialogs'])
    p.event(['item', 'dialogs', 10])
    now[0] = 7200
    p.tick()
    was = p.percent
    now[0] = 10800
    p.tick()
    ok('hung unit: the number stops', p.percent - was < 1, f'({was:.2f}% after 2 h, {p.percent:.2f}% after 3)')
    p.event(['phase', 'audio'])
    ok('an early phase that comes back is ignored', p.step()[0] == 3)
    ok('time_left', [time_left(s) for s in (20, 60, 600, 6000)] == [
        'less than a minute left', 'about 1 minute left', 'about 10 minutes left', 'about 1 h 40 min left'])
    log = ['23:59:00 >   0.0% done - A, step 1 of 6: x', '23:59:30 >   9.0% done - A, step 1 of 6: x - about 1 minute left',
           '00:00:00 >  50.0% done - A, step 1 of 6: x - about 1 minute left', '00:01:00 the end']
    r = check(log)
    ok('check', r['total'] == 120 and r['gap'] == 60 and not r['falls'] and r['half']['error'] == 0, str(r))
    ok('check: 1 h 05 min', seconds_in('about 1 h 05 min') == 3900)
    # a real child: its own lines go to the log alone, its reason and the log's name to the player
    import contextlib, io, tempfile
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory() as d:
        script = os.path.join(d, 'child.py')
        for body, want in (("print('D1RG2B: 6144x4608px'); ip.say('a note'); sys.exit('disk full')", 'disk full'),
                           ("raise ValueError('bad region')", 'ValueError: bad region'),
                           ("raise ip.subprocess.CalledProcessError(2, ['py', '/x/dump.py'])", 'dump.py stopped with exit code 2'),
                           ("os._exit(3)", 'exit code 3')):
            with open(script, 'w') as f:
                f.write(f'import os, sys\nsys.path.insert(0, {here!r})\nimport installprogress as ip\n'
                        f'def main(argv):\n    {body}\nip.child(main, [])\n')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                run = Install(d, {'ds1': 'Game A'})
                run.begin(['ds1'], 'all', 8)
                code = run.run_game('ds1', [sys.executable, script])
                run.file.close()
            seen, log = out.getvalue(), open(run.path, encoding='utf-8').read()
            ok(f'child: {want}', code and f'FAILED: {want}\n' in seen and run.path in seen and want in log
               and '6144x' not in seen and MARK not in seen and ('6144x' in log) == ('6144x' in body)
               and ('a note' in seen) == ('a note' in body), '' if code else seen)
    sys.exit(f'{len(bad)} failed: {", ".join(bad)}' if bad else 0)


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == '--check':
        with open(sys.argv[2], encoding='utf-8') as f:
            print(check(f))
    else:
        sys.exit(__doc__)
