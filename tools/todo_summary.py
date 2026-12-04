"""Count the GPL sites the translator could not express, per game (todo-burndown-metric).

Stage A writes one line per untranslated statement into work/<game>/src/todo/todo_rgn*.txt:
  <where>: GPL <file>@<addr> <statement>  -- <reason>[; <effect>]
A site is `<file>@<addr>` (the same statement can be listed by several outputs). The reason is
normalised (parenthesised detail -> (...), numbers -> N) into a group; the effect after `;` says what
the build did instead (`assumed true`, `body skipped`, `registered always`, ...). `registered always`
lines are notes, not gaps: they are left out of `sites`.

Usage: .venv/Scripts/python.exe tools/todo_summary.py [GAME ...] [--main] [--write] [--top N]
  GAME     ds1 (default) and/or ds2
  --main   read the main checkout's work/ (default: this checkout's)
  --write  also write work/<game>/src/todo/summary.json
  --top N  print the N biggest reason groups (default 10)
okf_tasks.py calls board_lines(): main's totals at the top of the task board, and one row per new Stage A
commit in the main checkout's work/todo-history.csv (date, commit, game, sites, assumed_true, body_skipped, lines).
"""
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

LINE = re.compile(r'\bGPL (\S+@0x[0-9a-fA-F]+) .*? -- (.*)$')
NOTE_EFFECTS = {'registered always'}


def todo_dir(game, main=False):
    work = os.path.join(paths.MAIN, 'work') if main else paths.WORK
    return os.path.join(work, game, 'src', 'todo')


def strip_parens(s):
    out, depth = [], 0
    for ch in s:
        if ch == '(':
            if depth == 0:
                out.append('(...)')
            depth += 1
        elif ch == ')' and depth:
            depth -= 1
        elif depth == 0:
            out.append(ch)
    return ''.join(out)


def split_reason(reason):
    """(group, effect): 'condition: comparison (x > 2); assumed true' -> ('condition: comparison (...)', 'assumed true')."""
    base, _, effect = strip_parens(reason).partition(';')
    base = re.sub(r'-?\b\d+\b', 'N', base).strip()
    effect = effect.replace('(...)', '').strip()
    return base, effect


def summarize(folder):
    """The summary dict of one todo folder, or None when it has no todo_rgn*.txt."""
    files = sorted(glob.glob(os.path.join(folder, 'todo_rgn*.txt')))
    if not files:
        return None
    lines, gaps, notes, groups, effects = 0, set(), set(), {}, {}
    for path in files:
        with open(path, encoding='utf-8', errors='replace') as f:
            for line in f:
                m = LINE.search(line.rstrip('\n'))
                if not m:
                    continue
                lines += 1
                site, (group, effect) = m.group(1), split_reason(m.group(2))
                if effect in NOTE_EFFECTS:
                    notes.add(site)
                    continue
                gaps.add(site)
                groups.setdefault(group, set()).add(site)
                if effect:
                    effects.setdefault(effect, set()).add(site)
    return {
        'sites': len(gaps),
        'note_sites': len(notes - gaps),
        'lines': lines,
        'assumed_true': len(effects.get('assumed true', ())),
        'body_skipped': len(effects.get('body skipped', ())),
        'by_effect': {k: len(v) for k, v in sorted(effects.items(), key=lambda kv: -len(kv[1]))},
        'by_reason': {k: len(v) for k, v in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))},
    }


HISTORY = os.path.join(paths.MAIN, 'work', 'todo-history.csv')
HIST_COLS = ('date', 'commit', 'game', 'sites', 'assumed_true', 'body_skipped', 'lines')
GAMES = ('ds1', 'ds2')


def stage_a_commit(game, main=True):
    work = os.path.join(paths.MAIN, 'work') if main else paths.WORK
    try:
        with open(os.path.join(work, game, 'buildstamp-a.json'), encoding='utf-8') as f:
            return json.load(f).get('commit') or '?'
    except (OSError, ValueError):
        return '?'


def read_history(path=HISTORY):
    try:
        with open(path, encoding='utf-8') as f:
            rows = [l.rstrip('\n').split(',') for l in f if l.strip()]
    except OSError:
        return []
    return [dict(zip(HIST_COLS, r)) for r in rows[1:] if len(r) == len(HIST_COLS)]


def record(game, commit, s, path=HISTORY, when=None):
    """Append a history row unless the last row for this game already has this commit. Returns the
    previous row with another commit (for the delta), or None."""
    rows = [r for r in read_history(path) if r['game'] == game]
    if not rows or rows[-1]['commit'] != commit:
        new = not os.path.exists(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a', encoding='utf-8', newline='\n') as f:
            if new:
                f.write(','.join(HIST_COLS) + '\n')
            f.write(','.join([when or time.strftime('%Y-%m-%d %H:%M:%S'), commit, game, str(s['sites']),
                              str(s['assumed_true']), str(s['body_skipped']), str(s['lines'])]) + '\n')
        rows.append({'commit': commit})
    prev = [r for r in rows if r.get('commit') != commit]
    return prev[-1] if prev else None


def board_lines(history=HISTORY):
    """Markdown lines for the task board: main's untranslated-site totals per built game, with the change
    since the previous Stage A commit. Records history as a side effect. [] when no game is built."""
    out = []
    for game in GAMES:
        s = summarize(todo_dir(game, main=True))
        if s is None:
            continue
        commit = stage_a_commit(game)
        prev = record(game, commit, s, history)
        if prev:
            d = s['sites'] - int(prev['sites'])
            delta = f'{d:+d} since {prev["commit"]}' if d else f'no change since {prev["commit"]}'
        else:
            delta = 'first count'
        top = ', '.join(f'{k} {v}' for k, v in list(s['by_reason'].items())[:3])
        out.append(f'* **{game.upper()}** at {commit}: **{s["sites"]}** untranslated GPL sites ({delta}); '
                   f'{s["assumed_true"]} conditions assumed true, {s["body_skipped"]} bodies skipped. '
                   f'Biggest: {top}.')
    if out:
        out = ['## Translation gaps', '',
               'Distinct GPL sites in main\'s build the translator could not express (`tools/todo_summary.py`; '
               'history in `work/todo-history.csv`).', ''] + out + ['']
    return out


def main(args):
    games = [a for a in args if not a.startswith('--') and not a.isdigit()] or ['ds1']
    top = int(args[args.index('--top') + 1]) if '--top' in args else 10
    for game in games:
        folder = todo_dir(game, '--main' in args)
        s = summarize(folder)
        if s is None:
            print(f'{game}: no todo files in {folder}')
            continue
        if '--write' in args:
            with open(os.path.join(folder, 'summary.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(s, f, indent=1)
        print(f'{game}: {s["sites"]} untranslated GPL sites ({s["assumed_true"]} conditions assumed true, '
              f'{s["body_skipped"]} bodies skipped; {s["lines"]} lines, {s["note_sites"]} note-only sites)')
        for k, v in list(s['by_reason'].items())[:top]:
            print(f'  {v:5}  {k}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
