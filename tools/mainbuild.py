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
A baseline that fails a scenario the previous one passed (baseline-regression-task: merges that each passed their own
suite gate can break main together) files .okf/tasks/baseline-regression-<date>-<n>.md (P1, open) naming the
scenarios and the task slugs merged since the previous baseline (its `head`), and commits it with the board under
session.py's claims lock, never during a merge (if the commit fails the task file stays uncommitted; rebuild.log says).

DS2 (ds2-main-build-baseline): when the DS2 install and its records are present (ds2_present; DS_NO_DS2=1 turns it
off), serve keeps DS2 built the same way after DS1: `build_ds2.py <stage>` (every region) into .next, swap of ds2/ +
gui-ds2/ + its cfgs + BUILD_STAMP-ds2.json, then `harness.py --all --ds2` into OUT/baseline-ds2.json (.txt).
A failed build of one game does not stop the other's build or baseline. With both baselines missing, the game whose
last baseline ran longest ago goes first (oldest_first), so merges landing during every run cannot starve one game.

Dialog cache receipts (dialog-cache-receipt-refresh), off unless DS_AUTO_EQUIV=1: with every game built and
baselined, serve runs `cache_equiv.py <game> --main` for a game whose dialog builder code has no receipt yet, at low
priority, against main's own clean Stage A (output OUT/equiv-<game>.txt). A merge that asks for a build or baseline
stops it within seconds (EQUIV_POLL); the next idle time starts it over.

State: OUT/.rebuild.json ({"state": queued|running|built|failed|waiting-for-game|swap-failed|up-to-date, ...}),
build log OUT/build_last.txt (the latest build), serve's own log OUT/rebuild.log.

usage: mainbuild.py [queue]   request a rebuild of this checkout's game, start a serve if none runs, print the state
       mainbuild.py serve     run the rebuild loop here (what queue starts in the background)
       mainbuild.py status    the state, whether a serve is running, and main's baseline
       mainbuild.py --selftest   check request_reason, which finish uses to skip merges that change no build
                              input, scenario or harness (finish-rebuild-scope)
Acts on this checkout's OUT/WORK (paths.py): finish runs it from the main checkout; running it in a worktree tests it
on the worktree's own build.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, buildlock
from gff import game_file

NEXT = os.path.join(paths.OUT, '.next')            # staging OUT for the rebuild
OLD = os.path.join(paths.OUT, '.old')              # the replaced game, removed after a swap
LOCK = os.path.join(paths.OUT, '.rebuild.lock')
PENDING = os.path.join(paths.OUT, '.rebuild.pending')
STATE = os.path.join(paths.OUT, '.rebuild.json')
BUILD_LOG = os.path.join(paths.OUT, 'build_last.txt')
SERVE_LOG = os.path.join(paths.OUT, 'rebuild.log')
BASELINE_ON = os.environ.get('DS_NO_BASELINE') != '1'
DS2_ON = os.environ.get('DS_NO_DS2') != '1'
EQUIV_ON = os.environ.get('DS_AUTO_EQUIV') == '1'
EQUIV_POLL = 5
GAME_POLL, GAME_WAIT = 15, 24 * 3600


def swapped(lay):
    """The folders Stage B of game `lay` writes into OUT (besides its cfgs and its stamp)."""
    return (lay.name, os.path.basename(lay.gui))


def build_script(lay):
    return 'build_ds2.py' if lay is paths.DS2 else 'build_game.py'


def baseline_file(lay, ext='json'):
    """main's last harness.py --all [--ds2] of game `lay` (scoped-baseline): OUT/baseline.json for DS1 (its old
    name), OUT/baseline-ds2.json for DS2; the full output beside it as .txt."""
    return os.path.join(paths.OUT, f'baseline.{ext}' if lay is paths.DS1 else f'baseline-{lay.name}.{ext}')


BASELINE, BASELINE_LOG = baseline_file(paths.DS1), baseline_file(paths.DS1, 'txt')


def ds2_present():
    """The DS2 install and its dumped records are there (build_ds2.py needs both); DS_NO_DS2=1 turns DS2 off."""
    return DS2_ON and os.path.isfile(game_file(paths.DS2_DATA, 'OBJEX.GFF')) and os.path.isdir(paths.DS2_RECORDS)


def games():
    """The games main keeps built and baselined: DS1, then DS2 when its data is present (ds2-main-build-baseline)."""
    return (paths.DS1, paths.DS2) if ds2_present() else (paths.DS1,)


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
    """A GemRB launched with one of OUT's cfgs: renaming its folders would fail on open files. That includes a
    library runner (logic_runner.exe, cfg in OUT/lib_ticks), such as the one tools/gemrb_mcp.py keeps open until it
    has been idle for 15 minutes."""
    if sys.platform != 'win32':
        return False
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"name='gemrb.exe' or name='logic_runner.exe'\""
                        " | % CommandLine"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    out = os.path.normcase(paths.OUT) + os.sep
    return any(out in os.path.normcase(line) for line in r.stdout.splitlines())


def _next_stamp(lay=paths.DS1):
    try:
        return json.load(open(os.path.join(NEXT, os.path.basename(lay.stamp_b)), encoding='utf-8'))
    except (OSError, ValueError):
        return None


def next_ready(lay=paths.DS1):
    """.next holds a finished game `lay` (its stamp is written last) built from the sources of that game as they are now."""
    import buildstamp
    st = _next_stamp(lay)
    if not st or not all(os.path.isdir(os.path.join(NEXT, d)) for d in swapped(lay)):
        return False
    return not buildstamp.changed(st['files'], buildstamp.current(), lay) and st.get('a') == buildstamp._read(lay.stamp_a)


def build(s, lay=paths.DS1):
    """build_game.py / build_ds2.py <stage> into NEXT. True if it ended `built`."""
    import buildstamp
    head, script = buildstamp.head(), build_script(lay)
    set_state('running', game=lay.name, stage=s['stage'], why=s['why'], head=head, pid=os.getpid())
    log(f'building {lay.name} {head} ({script} {s["stage"]}): {s["why"]}')
    # a live log; main's own Stage A always here (remote-build-slots: nothing remote-built ships); main's build is
    # the clean reference (no reused dialogs)
    env = dict(os.environ, DS_OUT=NEXT, DS_WORK=paths.WORK, PYTHONUNBUFFERED='1', DS_REMOTE_SLOTS='0',
               DS_DIALOG_CACHE='off')
    t = time.time()
    with open(BUILD_LOG, 'w', encoding='utf-8') as lf:
        r = subprocess.run([sys.executable, os.path.join(paths.HERE, script), s['stage']], cwd=paths.CHECKOUT,
                           env=env, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    secs = round(time.time() - t)
    if r.returncode or not _next_stamp(lay):
        tail = open(BUILD_LOG, encoding='utf-8', errors='replace').read().splitlines()[-3:]
        set_state('failed', game=lay.name, stage=s['stage'], head=head, exit=r.returncode, secs=secs, log=BUILD_LOG,
                  tail=tail)
        log(f'{lay.name} build FAILED (exit {r.returncode}, {secs} s, log {BUILD_LOG})')
        return False
    log(f'built {lay.name} {head} in {secs} s')
    return True


def swap(lay=paths.DS1):
    """Move NEXT's game `lay` into OUT. Returns '' or an error; on error OUT's previous game is back in place."""
    import buildstamp
    stamp_b = lay.stamp_b
    old_stamp = open(stamp_b, 'rb').read() if os.path.isfile(stamp_b) else None
    if os.path.isdir(OLD):
        shutil.rmtree(OLD, ignore_errors=True)
    os.makedirs(OLD, exist_ok=True)
    buildstamp.clear(stamp_b)                 # a half-done swap reads as stale, never as fresh
    moved = []
    try:
        for d in swapped(lay):
            if os.path.isdir(os.path.join(paths.OUT, d)):
                os.replace(os.path.join(paths.OUT, d), os.path.join(OLD, d))
                moved.append(d)
    except OSError as e:
        for d in moved:
            os.replace(os.path.join(OLD, d), os.path.join(paths.OUT, d))
        if old_stamp is not None:
            open(stamp_b, 'wb').write(old_stamp)
        return f'{e.__class__.__name__}: {e}'
    for d in swapped(lay):
        os.replace(os.path.join(NEXT, d), os.path.join(paths.OUT, d))
    # the user's last GemRB.log stays with the game folder
    old_log = os.path.join(OLD, lay.name, 'GemRB.log')
    if os.path.isfile(old_log) and not os.path.exists(lay.log):
        os.replace(old_log, lay.log)
    for cfg in (lay.cfg, lay.test_cfg):       # NEXT's cfgs name NEXT's folders: point them at OUT (its saves, cache)
        src = os.path.join(NEXT, os.path.basename(cfg))
        if os.path.isfile(src):
            text = open(src, encoding='utf-8').read().replace(NEXT, paths.OUT)
            open(cfg, 'w', encoding='utf-8').write(text)
    for d in (lay.cache, lay.saves):
        os.makedirs(d, exist_ok=True)
    os.replace(os.path.join(NEXT, os.path.basename(stamp_b)), stamp_b)
    shutil.rmtree(OLD, ignore_errors=True)
    return ''


def swap_when_free(lay=paths.DS1):
    """'swapped' | 'pending' (a newer merge arrived while the game ran: rebuild first) | 'gave-up' | 'failed'."""
    head = (_next_stamp(lay) or {}).get('commit')
    stage = read_state().get('stage')
    t0 = time.time()
    noted = False
    while game_running():
        if not noted:
            set_state('waiting-for-game', game=lay.name, head=head, stage=stage,
                      note='built, swaps in when the game from OUT is closed')
            log(f'built {lay.name} {head}; the game is running from {paths.OUT}: swap waits')
            noted = True
        if os.path.exists(PENDING):
            return 'pending'
        if time.time() - t0 > GAME_WAIT:
            return 'gave-up'
        time.sleep(GAME_POLL)
    err = swap(lay)
    if err:
        set_state('swap-failed', game=lay.name, head=head, error=err, note='the previous game is still in place')
        log(f'{lay.name} swap FAILED, previous game kept: {err}')
        return 'failed'
    set_state('built', game=lay.name, head=head, stage=stage)
    log(f'swapped in {lay.name} {head}')
    return 'swapped'


def baseline_key(lay=paths.DS1):
    """What a baseline result holds for: game `lay` in OUT (its stamp's commit and Stage A commit) and the scenario
    side, which is no build input (tests/ and tools/harness.py at HEAD). None if OUT has no stamped game."""
    import buildstamp
    b = buildstamp._read(lay.stamp_b)
    if not b:
        return None
    r = subprocess.run(['git', 'rev-parse', 'HEAD:tests', 'HEAD:tools/harness.py'], cwd=paths.CHECKOUT,
                       capture_output=True, text=True)
    return {'build': b.get('commit'), 'a': (b.get('a') or {}).get('commit'), 'tests': r.stdout.split()}


def read_baseline(lay=paths.DS1, ext='json'):
    try:
        return json.load(open(baseline_file(lay, ext), encoding='utf-8'))
    except (OSError, ValueError):
        return None


def complete(bl):
    """True when baseline `bl` ran to the end: harness printed its 'N/M passed in' summary. A run killed partway
    (baseline-skip-incomplete-run) reports the scenarios it was running as failures."""
    return bool(bl) and ' passed in ' in (bl.get('summary') or '')


def comparison_base(prev, last_complete):
    """The baseline a new run is checked against: the previous one if it completed, else the last complete one
    (saved beside it as baseline[-ds2].complete.json), else None (no check)."""
    return prev if complete(prev) else last_complete if complete(last_complete) else None


def history_file(lay=paths.DS1):
    """Every baseline of game `lay`, one JSON line each (at, head, failed, flaky, summary), oldest first: the suite
    gate reads main's baseline as a branch last saw it (receipt.fork_baseline)."""
    return os.path.join(paths.OUT, f'baseline-history-{lay.name}.jsonl')


def read_history(lay=paths.DS1):
    """The baselines of `history_file` plus the current one if it is not the last line (older baselines, from before
    the history, are lost)."""
    hist = []
    try:
        with open(history_file(lay), encoding='utf-8') as f:
            hist = [json.loads(l) for l in f if l.strip()]
    except (OSError, ValueError):
        pass
    cur = read_baseline(lay)
    if cur and cur.get('head') and (not hist or hist[-1].get('at') != cur.get('at')):
        hist.append(cur)
    return hist


def baseline_current(lay=paths.DS1):
    """The saved baseline of game `lay` if it was run on the game (GUIScripts included) and scenarios this checkout
    has now, else None."""
    import buildstamp
    bl = read_baseline(lay)
    if not bl or bl.get('key') != baseline_key(lay) or buildstamp.stale(lay=lay, clean=True):
        return None
    return bl


def run_baseline(lay=paths.DS1):
    """`harness.py --all` (`--all --ds2`: the "game": "ds2" scenarios) on main's game `lay`, once per build +
    scenario state (scoped-baseline): sessions read the result (session.py start prints it) instead of each running
    the suite before their first change."""
    key = baseline_key(lay)
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=paths.CHECKOUT, capture_output=True,
                          text=True).stdout.strip() or None
    args =['--all'] + (['--ds2'] if lay is paths.DS2 else [])
    log(f'baseline: harness.py {" ".join(args)} on {lay.name} {key["build"]}')
    t = time.time()
    r = subprocess.run([sys.executable, os.path.join(paths.HERE, 'harness.py'), *args], cwd=paths.CHECKOUT,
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
    summary = next((l for l in out if ' passed in ' in l),
                   f'incomplete (killed?): exit {r.returncode}, {len(first)} scenarios reported, no summary line')
    data = {'key': key, 'at': time.strftime('%Y-%m-%d %H:%M:%S'), 'secs': round(time.time() - t),
            'exit': r.returncode, 'summary': summary.strip(), 'failed': failed, 'flaky': flaky,
            'passed': sorted(n for n, v in first.items() if v == 'PASS'),
            'count': len(first), 'game': lay.name, 'head': head}
    prev = comparison_base(read_baseline(lay), read_baseline(lay, 'complete.json'))
    with open(baseline_file(lay), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    if complete(data):
        with open(baseline_file(lay, 'complete.json'), 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=1)
    with open(history_file(lay), 'a', encoding='utf-8') as f:
        f.write(json.dumps({k: data[k] for k in ('at', 'head', 'failed', 'flaky', 'summary')}) + '\n')
    with open(baseline_file(lay, 'txt'), 'w', encoding='utf-8') as f:
        f.write(r.stdout + r.stderr)
    log(f'baseline {lay.name}: {data["summary"]}' + (f'; failing: {", ".join(failed)}' if failed else ''))
    try:
        report_regression(lay, prev, data)
    except Exception as e:                    # the baseline itself is saved; only the task is missing
        log(f'baseline {lay.name}: regression task error: {e!r}')


# baseline-regression-task: a merge that makes main's baseline lose a scenario files a P1 task naming the merges
TASKS_DIR = os.path.join(paths.CHECKOUT, '.okf', 'tasks')
MERGE_RE = re.compile(r"^Merge branch '(?:task/)?([^']+)'")


def lost_scenarios(prev, now, quarantined=None):
    """Scenarios failing in baseline `now` that passed in `prev` (same game). A scenario new since `prev`, or failing
    or flaky there, or flaky now, or quarantined (tests/quarantine.json), is not lost. A previous baseline without a
    `passed` list (older format) counts every scenario it did not list as failing or flaky as passed."""
    if not prev or prev.get('game', 'ds1') != now.get('game', 'ds1') or not prev.get('count'):
        return []
    if quarantined is None:
        import receipt
        quarantined = receipt.load_quarantine(cwd=paths.CHECKOUT)
    was_bad = set(prev.get('failed', [])) | set(prev.get('flaky', [])) | set(quarantined)
    passed = prev.get('passed')
    return sorted(n for n in now.get('failed', []) if n not in was_bad and (passed is None or n in passed))


def slugs_from_subjects(subjects):
    """The task slugs of `session.py finish` merge subjects ("Merge branch 'task/<slug>'"), oldest first."""
    out = []
    for s in subjects:
        m = MERGE_RE.match(s.strip())
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def merged_slugs(since, until):
    """Task slugs merged into main after commit `since` up to `until` (git log --merges --first-parent)."""
    if not since or not until:
        return []
    r = subprocess.run(['git', 'log', '--merges', '--first-parent', '--reverse', '--format=%s', f'{since}..{until}'],
                       cwd=paths.CHECKOUT, capture_output=True, text=True)
    return slugs_from_subjects(r.stdout.splitlines()) if not r.returncode else []


def write_regression_task(lay, lost, slugs, prev, now, tasks_dir=TASKS_DIR):
    """Write .okf/tasks/baseline-regression-<date>-<n>.md (P1, open) for scenarios `lost`; returns its path."""
    date = time.strftime('%Y-%m-%d')
    n = 1
    while os.path.exists(os.path.join(tasks_dir, f'baseline-regression-{date}-{n}.md')):
        n += 1
    slug = f'baseline-regression-{date}-{n}'
    game = lay.name.upper()
    run = 'tools/harness.py' + (' --ds2' if lay is paths.DS2 else '')
    who = ', '.join(slugs) if slugs else (f'unknown (no merge found between {prev.get("head") or "?"} and '
                                          f'{now.get("head") or "?"})')
    rel = lambda p: os.path.relpath(p, paths.CHECKOUT).replace('\\', '/')
    build_tool = 'tools/build_game.py' if lay is paths.DS1 else f'tools/build_{lay.name}.py'
    bisect_note = (
        f'2. More than one merge landed since the previous baseline ({who}). Bisect over those merge commits in a '
        f'worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `{build_tool}`, '
        f'and run `{run} <scenario>` on each build to isolate the breaking merge.'
        if len(slugs) > 1 else
        f'2. Find why `{who}` broke it (or revert it in the worktree and re-run `{run} <scenario>`).'
    )
    body = f"""---
type: task
title: '{game} baseline regression: {", ".join(lost)} now fail{"s" if len(lost) == 1 else ""} on main'
description: 'main''s {game} baseline lost {len(lost)} scenario(s) that passed before; merged since: {who}.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [{", ".join(lost)}]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
---

# {game} baseline regression on main ({date})

**Opened (mainbuild, {date}):** the baseline `harness.py --all{" --ds2" if lay is paths.DS2 else ""}` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: {", ".join(f"`{s}`" for s in lost)}
- Merged since the previous baseline: {who}
- Previous baseline: {prev.get("at", "?")} at main {prev.get("head") or (prev.get("key") or {}).get("build") or "?"} ({prev.get("summary", "?")})
- This baseline: {now.get("at", "?")} at main {now.get("head") or "?"} ({now.get("summary", "?")})
- Full output: `{rel(baseline_file(lay, "txt"))}`; result `{rel(baseline_file(lay))}` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`{run} <name>`) to rule out a flake.
{bisect_note}
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `{run} --all` on main passes every scenario listed above.
"""
    os.makedirs(tasks_dir, exist_ok=True)
    path = os.path.join(tasks_dir, slug + '.md')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(body)
    return path


def commit_task(path):
    """Regenerate the board and commit task `path` + the board in this checkout, under the claims lock `finish`
    merges under (session.Lock), never while a merge is in progress. Returns an error string, or None."""
    import session
    rel = os.path.relpath(path, paths.CHECKOUT).replace('\\', '/')
    g = lambda *a: subprocess.run(['git', *a], cwd=paths.CHECKOUT, capture_output=True, text=True)
    try:
        with session.Lock():
            if not g('rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode:
                return 'a merge is in progress in the checkout'
            subprocess.run([sys.executable, os.path.join(paths.HERE, 'okf_tasks.py')], cwd=paths.CHECKOUT,
                           capture_output=True)
            g('add', '--', rel)
            r = g('commit', '-q', '-m', f'docs(tasks): {os.path.basename(path)[:-3]}: main baseline lost a scenario',
                  '--', rel, '.okf/tasks/index.md')
            return ((r.stdout + r.stderr).strip() or 'git commit failed') if r.returncode else None
    except SystemExit as e:                   # session.Lock gives up with sys.exit when the lock stays busy
        return str(e)


def report_regression(lay, prev, now, commit=True):
    """File one P1 task when baseline `now` lost scenarios that passed in `prev`; returns its path or None. An
    incomplete `now` (killed run) files none: its failures are the scenarios the kill cut short."""
    if not complete(now):
        log(f'baseline {lay.name}: incomplete run, no regression check (the next complete run compares with the '
            f'last complete baseline)')
        return None
    lost = lost_scenarios(prev, now)
    if not lost:
        return None
    slugs = merged_slugs(prev.get('head') or (prev.get('key') or {}).get('build'), now.get('head'))
    path = write_regression_task(lay, lost, slugs, prev, now)
    log(f'baseline {lay.name}: lost {", ".join(lost)} (merged since: {", ".join(slugs) or "?"}): filed {path}')
    if commit:
        err = commit_task(path)
        if err:
            log(f'baseline {lay.name}: regression task left uncommitted: {err}')
    return path


def describe_baseline(lay=paths.DS1):
    """One line for session.py start: main's baseline result of game `lay`, or why there is none to rely on."""
    bl = baseline_current(lay)
    if bl:
        bits = [f'{bl["summary"]} [{bl["at"]}, game {bl["key"]["build"]}]']
        if bl['failed']:
            bits.append('failing on main: ' + ', '.join(bl['failed']))
        if bl['flaky']:
            bits.append('flaky: ' + ', '.join(bl['flaky']))
        return '; '.join(bits)
    st = read_state().get('state')
    why = 'being made' if st in ('queued', 'running') or serving() else 'none for this commit'
    run = 'tools/harness.py --all' + (' --ds2' if lay is paths.DS2 else '')
    return f'{why}: run {run} in the worktree after its build if the task needs a baseline'


def oldest_first(lays, last_at):
    """`lays` ordered for the next baseline run: the game whose last run (`last_at[name]`, 'YYYY-mm-dd HH:MM:SS',
    None for never) is oldest first, games() order on a tie (mainbuild-baseline-oldest-first: with DS1 always first,
    a merge landing during every ~35 min DS1 run kept DS2's baseline from running at all; 2026-12-20, 07:40 to 16:00
    with none). Sorting by the last attempt, complete or not, makes the games take turns."""
    return sorted(lays, key=lambda lay: last_at.get(lay.name) or '')


def _kill_tree(p):
    if sys.platform == 'win32':
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True, stdin=subprocess.DEVNULL)
    else:
        import signal
        os.killpg(p.pid, signal.SIGKILL)
    p.wait()


def run_equivalence(lay, cmd=None):
    """`cache_equiv.py <game> --main` (it returns at once when the code has a receipt), stopped with its builds when a
    request arrives: 'proven' | 'failed' | 'interrupted'. cmd: another command (selftest)."""
    root = os.path.join(paths.OUT, 'cache-equiv', lay.name)
    out = os.path.join(paths.OUT, f'equiv-{lay.name}.txt')
    cmd = cmd or [sys.executable, os.path.join(paths.HERE, 'cache_equiv.py'), lay.name, '--main', '--root', root]
    kw = ({'creationflags': subprocess.BELOW_NORMAL_PRIORITY_CLASS} if sys.platform == 'win32'   # its builds inherit it
          else {'start_new_session': True})
    os.makedirs(paths.OUT, exist_ok=True)
    t = time.time()
    with open(out, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(cmd, cwd=paths.CHECKOUT, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, **kw)
        while p.poll() is None:
            if os.path.exists(PENDING):
                _kill_tree(p)
                shutil.rmtree(root, ignore_errors=True)      # several GB of trees
                log(f'dialog cache receipt {lay.name}: stopped after {time.time() - t:.0f} s, a merge came in')
                return 'interrupted'
            try:
                p.wait(EQUIV_POLL)
            except subprocess.TimeoutExpired:
                pass
    last = open(out, encoding='utf-8', errors='replace').read().strip().splitlines()[-1:]
    log(f'dialog cache receipt {lay.name}: {"ok" if not p.returncode else "FAILED"} in {time.time() - t:.0f} s: '
        f'{"".join(last)} (log {out})')
    return 'failed' if p.returncode else 'proven'


def _step(failed):
    """One round of serve for every game in games() not in `failed` (names whose build failed): swap a finished
    build, else build a stale game, else run a missing baseline. Returns 'again' (state changed: look again),
    'stop' or 'idle' (all up to date)."""
    import buildstamp
    for lay in games():
        if lay.name in failed:
            continue
        if next_ready(lay):
            return 'again' if swap_when_free(lay) in ('swapped', 'pending') else 'stop'
        s = buildstamp.stale(lay=lay, clean=True)
        if s:
            if not build(s, lay):
                failed.add(lay.name)          # not retried until something new is merged
            return 'again'
    built = [lay for lay in games() if lay.name not in failed]
    if not failed and read_state().get('state') not in ('built',):
        set_state('up-to-date', head=buildstamp.head())
    for lay in oldest_first(built, {lay.name: (read_baseline(lay) or {}).get('at') for lay in built}):
        if BASELINE_ON and not os.path.exists(PENDING) and baseline_key(lay) and not baseline_current(lay):
            try:
                run_baseline(lay)
            except Exception as e:            # the game stays built; sessions then run their own baseline
                log(f'baseline {lay.name} error: {e!r}')
                return 'stop'
            return 'again'                    # a merge during the run: build that first
    for lay in built if EQUIV_ON else ():
        if os.path.exists(PENDING) or run_equivalence(lay) == 'interrupted':
            return 'again'
    return 'idle'


def serve_locked():
    import importlib
    import buildstamp
    failed = set()
    while True:
        # serve can run for hours while merges land: judge staleness with buildstamp as main has it now, not as it
        # was when serve started (a stale input rule kept forcing Stage A+B: build-queue-slow, 2026-12-03)
        importlib.reload(buildstamp)
        if _take_pending():
            failed.clear()                    # something new was merged: retry the failed builds
        if _step(failed) != 'again':
            return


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


SCENARIO_SIDE = ('tests/', 'tools/harness.py')    # what baseline_key covers besides the game


def request_reason(files):
    """What a merge that changed `files` (repo paths) asks of the rebuilder (finish-rebuild-scope): 'build' when
    one is a build input (buildstamp: a build, then a baseline), 'baseline' when one is a scenario or the harness
    (baseline_key: the suite reruns on the same game), else None. Workflow tools (session.py, kb.py, workers.py,
    hooks), other dev tools, .okf/ and docs change neither, so finish starts no serve for them."""
    import buildstamp
    files = [f.replace('\\', '/') for f in files if f]
    modules = None
    for f in files:
        if f.split('/')[0] in buildstamp.INPUTS:
            if modules is None:
                modules = buildstamp.build_modules()
            if buildstamp._is_input(f, modules):
                return 'build'
    return 'baseline' if any(f.startswith(SCENARIO_SIDE) for f in files) else None


def _selftest():
    cases = [(['.okf/tasks/x.md', 'AGENTS.md'], None), (['tools/session.py', 'tools/kb.py', 'tools/workers.py'], None),
             (['tools/hooks/claude_guard.py', 'tools/mainbuild.py', 'tools/buildstamp.py'], None),
             (['tools/harness.py'], 'baseline'), (['tests/scenarios/arena_opening.json'], 'baseline'),
             (['tools/translate/driver.py', 'tools/kb.py'], 'build'), (['gemrb/GUIScripts/x.py'], 'build'),
             (['tools/build_game.py', 'tests/x.json'], 'build'), ([], None)]
    bad = [(fs, want, request_reason(fs)) for fs, want in cases if request_reason(fs) != want]
    for fs, want, got in bad:
        print(f'FAIL request_reason({fs}) = {got}, want {want}')
    d1, d2 = paths.DS1, paths.DS2
    for at, want in (({'ds1': '2026-12-20 14:15:04', 'ds2': '2026-12-20 07:00:00'}, [d2, d1]),
                     ({'ds1': '2026-12-20 07:00:00', 'ds2': '2026-12-20 14:15:04'}, [d1, d2]),
                     ({'ds1': '2026-12-20 14:15:04', 'ds2': None}, [d2, d1]), ({}, [d1, d2]),
                     ({'ds1': 't', 'ds2': 't'}, [d1, d2])):
        if oldest_first([d1, d2], at) != want:
            bad.append(f'oldest_first({at}) = {[l.name for l in oldest_first([d1, d2], at)]}')
            print(f'FAIL {bad[-1]}')
    if oldest_first([d1], {'ds1': None}) != [d1]:
        bad.append('oldest_first with one game')
    bad += _selftest_regression()
    bad += _selftest_equivalence()
    print('selftest: ' + ('FAILED' if bad else 'ok'))
    return 1 if bad else 0


def _selftest_equivalence():
    """run_equivalence with fake commands: its result by exit code, and a request stops the run and its children."""
    global PENDING
    bad, real = [], (PENDING, paths.OUT)
    with tempfile.TemporaryDirectory() as d:
        paths.OUT, PENDING = d, os.path.join(d, 'pending')
        try:
            for code, want in ((0, 'proven'), (1, 'failed')):
                got = run_equivalence(paths.DS1, [sys.executable, '-c', f'raise SystemExit({code})'])
                if got != want:
                    bad.append(f'run_equivalence exit {code}: {got}')
            beat = os.path.join(d, 'beat')                    # a grandchild, as a Stage A under cache_equiv is
            child = ('import sys, time\\nopen(sys.argv[2], "w").close()\\n'
                     'while 1:\\n open(sys.argv[1], "a").write("x")\\n time.sleep(0.1)')
            parent = f'import subprocess, sys; subprocess.run([sys.executable, "-c", {child!r}, *sys.argv[1:]])'
            got = run_equivalence(paths.DS1, [sys.executable, '-c', parent, beat, PENDING])
            n = os.path.getsize(beat)
            time.sleep(1)
            if got != 'interrupted' or os.path.getsize(beat) != n:
                bad.append(f'run_equivalence with a request: {got}, child still running: {os.path.getsize(beat) != n}')
        finally:
            PENDING, paths.OUT = real
    for b in bad:
        print('FAIL ' + b)
    return bad


def _selftest_regression():
    """baseline-regression-task with a faked previous/now baseline pair: a lost scenario files exactly one task
    naming it and the merged slugs; an unchanged or improved baseline, a new failing scenario, a flake, or another
    game's baseline files none."""
    bad = []
    prev = {'game': 'ds1', 'count': 4, 'failed': ['a'], 'flaky': ['f'], 'passed': ['b', 'c'], 'head': 'h0',
            'at': 't0', 'summary': '2 passed'}
    cases = [({'failed': ['a']}, []), ({'failed': []}, []), ({'failed': ['a', 'b']}, ['b']),
             ({'failed': ['c', 'b', 'new']}, ['b', 'c']), ({'failed': ['f']}, []),
             ({'failed': ['b'], 'game': 'ds2'}, [])]
    for now, want in cases:
        got = lost_scenarios(prev, dict({'game': 'ds1', 'count': 4}, **now))
        if got != want:
            bad.append(f'lost_scenarios({now}) = {got}, want {want}')
    old = {k: v for k, v in prev.items() if k != 'passed'}      # older format: no passed list
    if lost_scenarios(old, {'game': 'ds1', 'failed': ['b', 'new']}) != ['b', 'new']:
        bad.append('lost_scenarios without a passed list')
    if lost_scenarios(None, {'failed': ['b']}) != []:
        bad.append('lost_scenarios with no previous baseline')
    if lost_scenarios(prev, {'game': 'ds1', 'count': 4, 'failed': ['b', 'c']}, quarantined={'b'}) != ['c']:
        bad.append('lost_scenarios did not ignore quarantined scenario b')
    if lost_scenarios(prev, {'game': 'ds1', 'count': 4, 'failed': ['b']}, quarantined={'b'}) != []:
        bad.append('lost_scenarios with only a quarantined failure should be empty')
    # also verify default quarantine loading from tests/quarantine.json
    import receipt as _receipt
    q_real = _receipt.load_quarantine(cwd=paths.CHECKOUT)
    if q_real:
        q_name = next(iter(q_real))
        q_prev = dict(prev, passed=list(prev['passed']) + [q_name])
        if lost_scenarios(q_prev, {'game': 'ds1', 'count': 5, 'failed': [q_name]}) != []:
            bad.append(f'lost_scenarios did not ignore {q_name} from tests/quarantine.json')
        if report_regression(paths.DS1, q_prev, {'game': 'ds1', 'count': 5, 'failed': [q_name],
                                                 'summary': '4/5 passed in 9s'}, commit=False) is not None:
            bad.append(f'report_regression filed a task for quarantined {q_name}')
    # baseline-skip-incomplete-run: a killed run files nothing and is never the comparison base
    done = {'summary': '164/164 passed in 809s (-j4, 8 lib)'}
    killed = {'summary': 'incomplete (killed?): exit 4294967295, 40 scenarios reported, no summary line'}
    if not complete(done) or complete(killed) or complete(None) or complete({}):
        bad.append('complete() misreads a summary')
    full, part = dict(prev, **done), dict(prev, **killed)
    for p, last, want in ((full, None, full), (part, full, full), (part, None, None), (part, part, None),
                          (None, full, full), (full, dict(full, head='older'), full)):
        if comparison_base(p, last) is not want:
            bad.append(f'comparison_base({p and p["summary"]}, {last and last["summary"]}) is not {want and "it"}')
    lose_b = {'game': 'ds1', 'count': 4, 'failed': ['b'], 'head': 'h1', 'at': 't1'}
    global write_regression_task
    real_write = write_regression_task
    with tempfile.TemporaryDirectory() as d:
        write_regression_task = lambda lay, lost, slugs, p, n: real_write(lay, lost, slugs, p, n, d)
        try:
            if report_regression(paths.DS1, full, dict(lose_b, **killed), commit=False) is not None:
                bad.append('report_regression filed a task for an incomplete run')
            got = report_regression(paths.DS1, full, dict(lose_b, summary='3/4 passed in 9s'), commit=False)
            if not got or 'verify: [b]' not in open(got, encoding='utf-8').read():
                bad.append(f'report_regression on a complete run that lost b: {got}')
        finally:
            write_regression_task = real_write
    subj = ["Merge branch 'task/x-one'", 'task board after merging x-one', "Merge branch 'task/y-two' into main",
            "Merge branch 'task/x-one'", 'feat: z']
    if slugs_from_subjects(subj) != ['x-one', 'y-two']:
        bad.append(f'slugs_from_subjects = {slugs_from_subjects(subj)}')
    with tempfile.TemporaryDirectory() as d:
        now = {'game': 'ds1', 'count': 4, 'failed': ['b'], 'head': 'h1', 'at': 't1', 'summary': '1 failed'}
        for _ in range(2):                      # the second run on the same day gets -2, not an overwrite
            p = write_regression_task(paths.DS1, lost_scenarios(prev, now), ['x-one', 'y-two'], prev, now, d)
        files = sorted(os.listdir(d))
        if files != [f'baseline-regression-{time.strftime("%Y-%m-%d")}-{n}.md' for n in (1, 2)]:
            bad.append(f'write_regression_task files: {files}')
        text = open(p, encoding='utf-8').read()
        for want in ('priority: 1', 'task_state: open', 'verify: [b]', '`b`', 'x-one, y-two', 'baseline.txt'):
            if want not in text:
                bad.append(f'regression task lacks {want!r}')
    for b in bad:
        print('FAIL ' + b)
    return bad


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
    if st.get('game'):
        bits.append(st['game'])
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
        if ds2_present():
            print(f'baseline DS2: {describe_baseline(paths.DS2)}')
    elif cmd == '--selftest':
        sys.exit(_selftest())
    else:
        sys.exit(__doc__)
