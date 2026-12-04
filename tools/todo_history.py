"""Backfill work/todo-history.csv with the untranslated-site totals of past main commits
(todo-burndown-metric-historical). work/ is never committed, so each point is regenerated: the commit is
checked out in a scratch worktree, its own Stage A runs there, and today's counter (todo_summary.py)
counts the output.

Usage (main checkout or a worktree; one job at a time, not while workers run suites):
  .venv/Scripts/python.exe tools/todo_history.py [--all | --per-day K] [--list] [--limit N] [--no-ds2]
  --per-day K  sample: per day the last commit plus up to K-1 evenly spaced earlier ones (default 4;
               days before the 2026-11-27 stage split, whose runs are full builds, take at most 2)
  --all        every commit (185 on 2026-12-04, about 9 h)
  --list       print the selection and the commits already in the CSV, run nothing
  --limit N    run at most N commits this time (rerun to continue: done commits are skipped)
  --no-ds2     DS1 only
  --retry-failed  run commits whose row says failed again (default: skipped like done ones)
  --table [ds1|ds2]  print the markdown table for .okf/translation/gpl-script-translation.md from the CSV

Selection: first-parent commits on main touching tools/translate/, tools/build_game.py or tools/build_ds2.py.
Per commit: `git worktree add --detach` at D:/Downloads/gemrb/dsport-hist (a sibling of dsport/: commits
before the paths.py split find extract/, the GemRB demo and the game data relative to their own
checkout's parent), with extract/ and ref/ copied in when its paths.py has no DS_EXTRACT; then
`build_game.py a` (a full `build_game.py` before the stage split) and, where build_ds2.py has a Stage A,
`build_ds2.py a`; count `work/<game>/src/todo/todo_rgn*.txt`, or the `// TODO` lines of the generated
.baf/.d when no todo files exist (source=baf); a failing Stage A gives a `failed` row, never a patched
commit. The worktree is removed after each commit. Rows are dated with the commit's date on main.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import todo_summary as ts  # noqa: E402

MAIN = paths.MAIN
# Old commits read the demo and the games from a GemRB root: `<checkout's parent>/demo`, `/Dark Sun`,
# `/Dark Sun 2` (before paths.py), later `DS_GEMRB` (default: the main checkout's parent). FAKE_ROOT holds
# junctions with those names to today's folders, and the scratch checkout sits inside it.
FAKE_ROOT = os.path.join(os.path.dirname(MAIN), 'dsport-hist')
WT = os.path.join(FAKE_ROOT, 'dsport')
LINKS = {'demo': paths.DEMO, 'Dark Sun': paths.DS1_DATA, 'Dark Sun 2': paths.DS2_DATA}
PY = paths.VENV
WATCH = ['tools/translate', 'tools/build_game.py', 'tools/build_ds2.py']
STAGE_SPLIT = '2026-11-27 04:23:00'      # 5e6453e installer-stage-split: build_game.py a exists from here
DS2_FROM = '2026-12-03 04:05:21'         # c6b8b4e ds2-build-stage-b: build_ds2.py [a|b] exists from here
TIMEOUT = 45 * 60
LOG = os.path.join(MAIN, 'work', 'todo-history-runs')


def git(*args, cwd=MAIN):
    return subprocess.run(['git', '-C', cwd] + list(args), capture_output=True, text=True,
                          encoding='utf-8', errors='replace').stdout


def commits():
    """[(sha, date on main, subject)] oldest first."""
    out = git('log', '--first-parent', 'main', '--reverse', '--date=format:%Y-%m-%d %H:%M:%S',
              '--format=%h%x09%cd%x09%s', '--', *WATCH)
    return [tuple(l.split('\t', 2)) for l in out.splitlines() if l.count('\t') == 2]


def select(all_commits, per_day):
    if per_day is None:
        return all_commits
    days = {}
    for c in all_commits:
        days.setdefault(c[1][:10], []).append(c)
    picked = []
    for day, cs in sorted(days.items()):
        k = min(per_day, 2) if cs[-1][1] < STAGE_SPLIT else per_day
        k = min(k, len(cs))
        idx = sorted({round((len(cs) - 1) * (i + 1) / k) for i in range(k)})
        picked += [cs[i] for i in idx]
    return picked


def count_baf(work, game):
    """Fallback for outputs without todo files: distinct GPL sites (or lines) in // TODO comments."""
    sites, lines = set(), 0
    for p in glob.glob(os.path.join(work, game, 'src', '**', '*.*'), recursive=True):
        if not p.endswith(('.baf', '.d')):
            continue
        with open(p, encoding='utf-8', errors='replace') as f:
            for line in f:
                if '// TODO' in line or '//TODO' in line:
                    lines += 1
                    m = re.search(r'GPL\s*(\S+@0x[0-9a-fA-F]+)', line)
                    sites.add(m.group(1) if m else f'{os.path.basename(p)}:{lines}')
    if not lines:
        return None
    return {'sites': len(sites), 'assumed_true': '', 'body_skipped': '', 'lines': lines, 'by_reason': {}}


def top_groups(s, n=3):
    return '; '.join(f'{k} {v}' for k, v in list(s.get('by_reason', {}).items())[:n])


def make_root():
    os.makedirs(FAKE_ROOT, exist_ok=True)
    for name, target in LINKS.items():
        link = os.path.join(FAKE_ROOT, name)
        if not os.path.exists(link) and os.path.isdir(target):
            subprocess.run(['cmd', '/c', 'mklink', '/J', link, target], capture_output=True)


def remove_root():
    """Junctions first, with os.rmdir (removes the link, never the target), then the empty folder."""
    remove_wt()
    for name in LINKS:
        link = os.path.join(FAKE_ROOT, name)
        if os.path.lexists(link):
            os.rmdir(link)
    if os.path.isdir(FAKE_ROOT) and not any(os.path.lexists(os.path.join(FAKE_ROOT, n)) for n in LINKS):
        shutil.rmtree(FAKE_ROOT, ignore_errors=True)  # links are gone: only old builds' leftovers remain
    for target in LINKS.values():                    # paranoia: the real folders must still be there
        if target and not os.path.isdir(target):
            print(f'WARNING: {target} is missing', flush=True)


def remove_wt():
    if os.path.exists(WT):
        subprocess.run(['git', '-C', MAIN, 'worktree', 'remove', '--force', WT], capture_output=True)
    if os.path.exists(WT):
        shutil.rmtree(WT, ignore_errors=True)     # extract/ and ref/ are copies, never links
    subprocess.run(['git', '-C', MAIN, 'worktree', 'prune'], capture_output=True)


def run_commit(sha, date, subject, games, log):
    """Rows for one commit: Stage A in a scratch worktree, then today's counter."""
    remove_wt()
    r = subprocess.run(['git', '-C', MAIN, 'worktree', 'add', '--detach', WT, sha], capture_output=True, text=True)
    if r.returncode:
        return [row(sha, date, subject, g, None, 'failed', 'worktree: ' + r.stderr.strip()[:80]) for g in games]
    try:
        tools = os.path.join(WT, 'tools')
        paths_src = open(os.path.join(tools, 'paths.py'), encoding='utf-8').read() \
            if os.path.exists(os.path.join(tools, 'paths.py')) else ''
        if 'DS_EXTRACT' not in paths_src:
            for d in ('extract', 'ref'):
                if os.path.isdir(os.path.join(MAIN, d)):
                    shutil.copytree(os.path.join(MAIN, d), os.path.join(WT, d))
        work = os.path.join(WT, 'work')
        env = dict(os.environ, DS_WORK=work, DS_OUT=os.path.join(WT, 'build'),
                   DS_EXTRACT=os.path.join(MAIN, 'extract'), DS_REF=os.path.join(MAIN, 'ref'))
        env.pop('DS_WORKTREES', None)
        if re.search(r"join\(GEMRB, 'Dark Sun'\)", paths_src) or 'DS_GEMRB' in paths_src:
            # the paths era read demo (and early on the games) from GEMRB, default the workspace root,
            # whose demo/ is gone since ship-own-gemrb-build: point it at FAKE_ROOT's junctions
            env['DS_GEMRB'] = FAKE_ROOT
        rows = []
        for game in games:
            script = 'build_game.py' if game == 'ds1' else 'build_ds2.py'
            src = os.path.join(tools, script)
            if not os.path.exists(src):
                continue                               # no DS2 build yet at this commit: no row
            text = open(src, encoding='utf-8', errors='replace').read()
            staged = re.search(r'Usage: \S+ \[a\|b', text) is not None
            if game == 'ds2' and not staged:
                continue
            cmd = [PY, os.path.join('tools', script)] + (['a'] if staged else [])
            t0 = time.time()
            with open(log + f'-{game}.log', 'w', encoding='utf-8') as f:
                try:
                    p = subprocess.run(cmd, cwd=WT, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=TIMEOUT)
                    rc = p.returncode
                except subprocess.TimeoutExpired:
                    rc = 'timeout'
            secs = time.time() - t0
            s = ts.summarize(os.path.join(work, game, 'src', 'todo'))
            source = 'todo'
            if s is None:
                s, source = count_baf(work, game), 'baf'
            late = False
            if rc != 0 and not staged and s is not None:
                # a pre-split full build that died after translating (it compiles the scripts right after
                # Stage A; the later GUIScripts step wrote into the GemRB folder, which FAKE_ROOT does not give it)
                logtext = open(log + f'-{game}.log', encoding='utf-8', errors='replace').read()
                late = re.search(r'compiled \d+ scripts', logtext) is not None
            if rc != 0 and late:
                rows.append(row(sha, date, subject, game, s, 'ok',
                                f'full build stopped after Stage A, exit {rc}', source))
            elif rc != 0:
                rows.append(row(sha, date, subject, game, s, 'failed', f'exit {rc} after {secs:.0f} s', source))
            elif s is None:
                rows.append(row(sha, date, subject, game, None, 'failed', 'no todo output'))
            else:
                rows.append(row(sha, date, subject, game, s, 'ok', '', source))
            print(f'  {game}: {rows[-1]["status"]} {rows[-1]["sites"]} sites ({source}, {secs:.0f} s)', flush=True)
        return rows
    finally:
        remove_wt()


def row(sha, date, subject, game, s, status, why='', source=''):
    r = {k: '' for k in ts.HIST_COLS}
    r.update(date=date, commit=sha, game=game, status=status, source=source,
             subject=re.sub(r'\s+', ' ', subject)[:80] + (f' [{why}]' if why else ''))
    if s:
        r.update(sites=s['sites'], assumed_true=s['assumed_true'], body_skipped=s['body_skipped'],
                 lines=s['lines'], top=top_groups(s))
    return r


def table(game='ds1', n=5):
    """Markdown: the game's last `ok` total per day, then the n largest drops and rises between consecutive ok rows."""
    rows = [r for r in ts.read_history() if r['game'] == game and r['status'] == 'ok' and r['sites'] != '']
    by_commit = {}
    for r in rows:                                   # one row per commit (a live row may repeat a backfilled one)
        by_commit.setdefault(r['commit'], r)
    rows = sorted(by_commit.values(), key=lambda r: r['date'])
    if not rows:
        return []
    days = {}
    for r in rows:
        days[r['date'][:10]] = r
    out = [f'| Day ({game.upper()}) | Sites at the day\'s last point | Commit |', '|---|---|---|']
    out += [f'| {d} | {r["sites"]} | {r["commit"]} |' for d, r in sorted(days.items())]
    steps = [(int(b['sites']) - int(a['sites']), a, b) for a, b in zip(rows, rows[1:])]
    for title, picked in (('drops', sorted(steps, key=lambda s: s[0])[:n]),
                          ('rises', sorted(steps, key=lambda s: -s[0])[:n])):
        picked = [s for s in picked if (s[0] < 0 if title == 'drops' else s[0] > 0)]
        if picked:
            out += ['', f'Largest {title} (between sampled points; a step can span several commits):', '']
            out += [f'- {d:+d}: {a["commit"]} -> {b["commit"]} ({b["subject"]})' for d, a, b in picked]
    return out


def main(args):
    if '--table' in args:
        print('\n'.join(table(*(a for a in args if a in ('ds1', 'ds2')))))
        return 0
    per_day = None if '--all' in args else int(args[args.index('--per-day') + 1]) if '--per-day' in args else 4
    limit = int(args[args.index('--limit') + 1]) if '--limit' in args else None
    games = ['ds1'] if '--no-ds2' in args else ['ds1', 'ds2']
    sel = select(commits(), per_day)
    retry = '--retry-failed' in args
    have = {(r['commit'], r['game']) for r in ts.read_history()
            if r['source'] != 'live' and not (retry and r['status'] == 'failed')}
    # a game that has no Stage A at a commit (DS2 before 12-03) gets no row: not owed there
    owed = lambda c, g: g == 'ds1' or c[1] >= DS2_FROM
    todo = [c for c in sel if any((c[0], g) not in have and owed(c, g) for g in games)]
    print(f'{len(sel)} commits selected ({"all" if per_day is None else f"per day {per_day}"}), '
          f'{len(sel) - len(todo)} already in {ts.HISTORY}', flush=True)
    if '--list' in args:
        for c in sel:
            print(('  done ' if c not in todo else '  todo ') + ' '.join(c)[:110])
        return 0
    os.makedirs(LOG, exist_ok=True)
    make_root()
    try:
        for i, (sha, date, subject) in enumerate(todo[:limit] if limit else todo, 1):
            print(f'[{i}/{len(todo)}] {sha} {date} {subject[:70]}', flush=True)
            run_games = [g for g in games if (sha, g) not in have and owed((sha, date), g)]
            new = run_commit(sha, date, subject, run_games, os.path.join(LOG, sha))
            # replace only the rows of the games just run (a DS2-only rerun keeps the DS1 row)
            rows = [r for r in ts.read_history()
                    if not (r['commit'] == sha and r['source'] != 'live' and r['game'] in run_games)]
            ts.write_history(rows + new)                # after every commit: an interrupted run keeps its rows
    finally:
        remove_root()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
