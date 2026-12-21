"""Task board for the OKF bundle (.okf/tasks/*.md).

Each task concept carries in its frontmatter:
  task_state: open | in-progress | done | needs-user | later | proposed | rejected
                                       proposed: a follow-up a worker filed, never claimed until the user
                                       promotes it (--promote); rejected: a proposal the user declined
  parent: <slug>                       optional: the task that filed it (else read from the body's
                                       '**Opened ...** from [..](/tasks/<slug>.md)' line)
  priority: 1 (first) .. 10     size: S | M | L
  depends_on: [/tasks/<slug>.md, ...]   tasks that must be done first
  touches: [repo paths ...]            files it will mainly edit (for parallel planning)
  reads: [path[:line], ...]            optional: pages to open first (repo paths, or absolute paths into the
                                       GemRB bundle or docs/en); session.py start prints them as READ FIRST
  wait_runs: N   wait_since: 'YYYY-MM-DD HH:MM:SS'   optional gate: blocked until N worker runs
                                       (DONE lines in work/worker-logs/summary.log) postdate wait_since

A task is READY when it is open, every task it depends on is done and its wait_runs gate (if any) is met.

Usage (from dsport/):
  .venv/Scripts/python.exe tools/okf_tasks.py            rewrite .okf/tasks/index.md, print a summary
  .venv/Scripts/python.exe tools/okf_tasks.py --ready    list ready tasks (priority order) with the files they touch
  .venv/Scripts/python.exe tools/okf_tasks.py --plan N   pick up to N ready tasks that touch no common file,
                                                         i.e. a set that N agents can work on at the same time
  .venv/Scripts/python.exe tools/okf_tasks.py --check    exit 1 on unknown dependencies, dependency cycles,
                                                         a `reads` path that does not exist, an unknown
                                                         task_state or frontmatter PyYAML would reject or
                                                         misread (a plain value with ': ' or ' #', a lone '
                                                         in a single-quoted value); the board run prints them
  .venv/Scripts/python.exe tools/okf_tasks.py --selftest   check that frontmatter lint on known shapes
  .venv/Scripts/python.exe tools/okf_tasks.py --proposed [--long]   the inbox: proposed tasks grouped by tag,
                                                         oldest first, with parent; --long adds descriptions
  .venv/Scripts/python.exe tools/okf_tasks.py --promote SLUG... [--priority N]   proposed -> open
  .venv/Scripts/python.exe tools/okf_tasks.py --reject SLUG...   proposed -> rejected (kept, off the board)
The board write also refreshes tools/progress.py's data and page (in the main checkout only).
"""
import os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS = os.path.join(REPO, '.okf', 'tasks')
CLAIMED = set()
SECTIONS = [('in-progress', 'In progress'), ('ready', 'Ready (no open dependencies)'),
            ('blocked', 'Blocked (waiting on another task or on worker runs)'), ('needs-user', 'Needs the user'),
            ('proposed', 'Proposed (worker follow-ups: promote or reject with okf_tasks.py)'),
            ('later', 'Later (epics)'), ('done', 'Done'), ('rejected', 'Rejected')]
INBOX_TAGS = ('ds1', 'ds2', 'upstream', 'workflow')   # the proposed list's groups, in this order, then 'other'



def _scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in '\'"':
        q = v[0]
        v = v[1:-1]
        return v.replace("''", "'") if q == "'" else v
    return v


def _list(v):
    v = v.strip()
    if not (v.startswith('[') and v.endswith(']')):
        return [v] if v else []
    return [_scalar(x) for x in re.split(r',\s*(?![^()]*\))', v[1:-1]) if x.strip()]


HARNESS_TAGS = {'claude-only': 'claude', 'gemini-only': 'gemini', 'codex-only': 'codex'}


def _harness(tags):
    """The one harness allowed to take the task ('claude' = Claude Code, 'gemini' = Antigravity, 'codex'), or None."""
    return next((HARNESS_TAGS[t] for t in tags if t in HARNESS_TAGS), None)


def yaml_issues(fm_text, first_line=2):
    """(line number, message) for each top-level frontmatter line that PyYAML would reject or misread
    (okf-frontmatter-check): a plain value holding ': ' (a nested mapping YAML refuses) or ' #' (YAML cuts the
    rest off as a comment), or a single-quoted value with a lone ' inside (YAML wants it doubled: '').
    first_line: the file line of fm_text's first line (2: right after the opening ---)."""
    out = []
    for i, line in enumerate(fm_text.splitlines()):
        k = re.match(r'^([A-Za-z_][\w-]*):[ \t]+(\S.*?)\s*$', line)
        if not k:
            continue
        v = k.group(2)
        if v[0] == "'":
            if len(v) < 2 or not v.endswith("'") or "'" in v[1:-1].replace("''", ''):
                out.append((first_line + i, f"{k.group(1)}: single-quoted value has a lone ' (write it as '')"))
        elif v[0] not in '"[{|>&*!%@`':
            if ': ' in v or v.endswith(':'):
                out.append((first_line + i, f'{k.group(1)}: plain value holds ": " (quote the value)'))
            elif ' #' in v:
                out.append((first_line + i, f'{k.group(1)}: plain value holds " #", read as a comment '
                                            f'(quote the value)'))
    return out


def _int(fm, key, default):
    """A whole-number field; a bad value counts as DEFAULT (load() lists it), so one task file cannot stop every start."""
    v = _scalar(fm.get(key, ''))
    return int(v) if v.isdigit() else default


def int_issues(fm_text, first_line=2):
    """(line number, message) for each priority / wait_runs that is not a whole number."""
    return [(first_line + i, f'{k.group(1)}: {_scalar(k.group(2))!r} is not a whole number')
            for i, line in enumerate(fm_text.splitlines())
            if (k := re.match(r'^(priority|wait_runs):\s*(\S.*)$', line)) and not _scalar(k.group(2)).isdigit()]


def load():
    tasks = {}
    for f in sorted(os.listdir(TASKS)):
        if not f.endswith('.md') or f == 'index.md':
            continue
        text = open(os.path.join(TASKS, f), encoding='utf-8').read()
        m = re.match(r'---\n(.*?)\n---\n', text, re.S)
        fm = {}
        for line in (m.group(1).splitlines() if m else []):
            k = re.match(r'^([a-z_]+):\s*(.*)$', line)
            if k:
                fm[k.group(1)] = k.group(2)
        slug = f[:-3]
        at = re.search(r'(?m)^\s+at:\s*(\S+)', m.group(1)) if m else None
        par = _scalar(fm.get('parent', '')) or next(iter(re.findall(
            r'\*\*Opened[^\n]*?\bfrom \[[^\]]*\]\(/tasks/([\w.-]+)\.md\)', text)), '')
        tags = _list(fm.get('tags', '[]'))
        tasks[slug] = {
            'slug': slug, 'title': _scalar(fm.get('title', slug)), 'desc': _scalar(fm.get('description', '')),
            'state': _scalar(fm.get('task_state', 'open')), 'prio': _int(fm, 'priority', 2),
            'size': _scalar(fm.get('size', 'M')),
            'deps': [os.path.basename(d)[:-3] for d in _list(fm.get('depends_on', '[]'))],
            'touches': _list(fm.get('touches', '[]')),
            'reads': _list(fm.get('reads', '[]')),
            'harness': _harness(tags), 'tags': tags, 'parent': par, 'at': at.group(1) if at else '',
            'wait_runs': _int(fm, 'wait_runs', 0),
            'wait_since': _scalar(fm.get('wait_since', '')),
            'yaml': yaml_issues(m.group(1)) + int_issues(m.group(1)) if m else [],
        }
    return tasks


_RUNS = {}


def runs_since(since):
    """Finished worker runs (DONE lines in the main checkout's work/worker-logs/summary.log) dated after `since`
    ('YYYY-MM-DD HH:MM:SS'; empty = all). A missing log counts as 0."""
    if since not in _RUNS:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import paths
        f = os.path.join(paths.MAIN, 'work', 'worker-logs', 'summary.log')
        lines = open(f, encoding='utf-8', errors='replace').read().splitlines() if os.path.exists(f) else []
        _RUNS[since] = sum(1 for l in lines if re.match(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d \S+ DONE ', l) and l[:19] > since)
    return _RUNS[since]


def run_wait(t):
    """(runs so far, runs needed) while an open task's wait_runs gate still holds it back, else None."""
    if t['wait_runs'] <= 0:
        return None
    n = runs_since(t['wait_since'])
    return (n, t['wait_runs']) if n < t['wait_runs'] else None


def claimed():
    """Slugs held by a session (tools/session.py claims, shared by all worktrees): in progress elsewhere."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import json, paths
    f = os.path.join(paths.MAIN, '.git', 'dsport-claims.json')
    claims = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    return {s for s, c in claims.items() if os.path.isdir(paths.local_path(c['worktree']))}


def bucket(t, tasks):
    s = t['state']
    deps_done = all(tasks.get(d, {}).get('state') == 'done' for d in t['deps'])
    # a needs-user task waiting on work Claude has not done (e.g. an upstream -submit task before its work task)
    # is blocked; one waiting only on other needs-user tasks (a stacked PR) stays in the user's list
    if s == 'needs-user' and not all(tasks.get(d, {}).get('state') in ('done', 'needs-user') for d in t['deps']):
        return 'blocked'
    if s in ('done', 'in-progress', 'needs-user', 'later', 'proposed', 'rejected'):
        return s
    return 'ready' if deps_done and run_wait(t) is None else 'blocked'


def read_path(entry):
    """A `reads` entry 'path[:line]' -> (absolute file path, line or None). Relative paths are from the repo root."""
    m = re.match(r'(.+?):(\d+)$', entry.strip())
    p, line = (m.group(1), int(m.group(2))) if m else (entry.strip(), None)
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(REPO, p)), line


STATES = ('open', 'in-progress', 'done', 'needs-user', 'later', 'proposed', 'rejected')


def check(tasks):
    errs = [f'{s}: task_state {t["state"]!r} is not one of {", ".join(STATES)}' for s, t in tasks.items()
            if t['state'] not in STATES]
    errs += [f'{s}: unknown dependency {d}' for s, t in tasks.items() for d in t['deps'] if d not in tasks]
    errs += [f'{s}: reads path {r} does not exist' for s, t in tasks.items() for r in t['reads']
             if not os.path.isfile(read_path(r)[0])]
    errs += [f'.okf/tasks/{s}.md:{n}: bad frontmatter: {msg}' for s, t in tasks.items()
             for n, msg in t.get('yaml', ())]
    seen, stack = set(), set()

    def visit(s):
        if s in stack:
            errs.append(f'dependency cycle through {s}'); return
        if s in seen or s not in tasks:
            return
        stack.add(s)
        for d in tasks[s]['deps']:
            visit(d)
        stack.discard(s); seen.add(s)
    for s in tasks:
        visit(s)
    return errs


def write_index(tasks):
    by = {k: [] for k, _ in SECTIONS}
    for t in tasks.values():
        by[bucket(t, tasks)].append(t)
    lines = ['# Tasks', '',
             'Open and finished work. How to take one: [Task workflow](/project/task-workflow.md). '
             'Generated by `tools/okf_tasks.py` from each task\'s frontmatter; do not edit by hand.', '']
    try:                                  # translation-gap totals of main's build (todo-burndown-metric)
        import todo_summary
        lines += todo_summary.board_lines()
    except Exception as e:                # the board must never fail on a metric
        print(f'todo_summary: {e}', file=sys.stderr)
    try:                                  # tasks done over time (progress-report); the page only from main
        import progress
        rows = progress.build_rows(progress.task_rows(), progress.todo_points())
        if os.path.normcase(REPO) == os.path.normcase(progress.paths.MAIN):
            progress.write(rows)
        pl = progress.board_line(rows)
        if pl and len(lines) > 1 and lines[-1] == '' and lines[-2].startswith('* '):
            lines[-1:] = pl                   # last item of the Translation gaps list
        else:
            lines += pl
    except Exception as e:
        print(f'progress: {e}', file=sys.stderr)
    for key, head in SECTIONS:
        if not by[key]:
            continue
        lines += [f'## {head}', '']
        if key == 'rejected':                 # kept so a worker does not file them again; not listed
            lines += [f'{len(by[key])} rejected proposals (`task_state: rejected`).', '']
            continue
        if key == 'proposed':
            lines += [f'`okf_tasks.py --promote <slug>... [--priority N]` or `--reject <slug>...`.', '']
            for tag, ts in inbox(by[key]):
                lines.append(f'### {tag}')
                lines += [f'* [{t["title"]}]({t["slug"]}.md) - {t["desc"]} (P{t["prio"]}, {t["size"]}, '
                          f'from {t["parent"] or "?"})' for t in ts]
                lines.append('')
            continue
        for t in sorted(by[key], key=lambda t: (t['prio'], t['slug'])):
            extra = f' (P{t["prio"]}, {t["size"]})'
            if key == 'blocked':
                waits = [d for d in t['deps'] if tasks.get(d, {}).get('state') != 'done']
                parts = [f'[{tasks[d]["title"] if d in tasks else d}]({d}.md)' for d in waits]
                w = run_wait(t)
                if w:
                    parts.append(f'{w[0]}/{w[1]} worker runs since {t["wait_since"] or "the start"}')
                extra += ' - waits for ' + ', '.join(parts)
            lines.append(f'* [{t["title"]}]({t["slug"]}.md) - {t["desc"]}{extra}')
        lines.append('')
    open(os.path.join(TASKS, 'index.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    return {k: len(v) for k, v in by.items()}


def inbox(proposed):
    """Proposed tasks as [(group tag, [task, ...])]: groups in INBOX_TAGS order then 'other', oldest first."""
    groups = {}
    for t in proposed:
        groups.setdefault(next((g for g in INBOX_TAGS if g in t['tags']), 'other'), []).append(t)
    order = list(INBOX_TAGS) + ['other']
    return [(g, sorted(groups[g], key=lambda t: (t['at'], t['slug']))) for g in order if g in groups]


def set_fields(slug, tasks_dir=TASKS, **fields):
    """Rewrite frontmatter lines `key: value` of a task in place (keeps its line endings); a missing key
    goes after task_state. tasks_dir: another checkout's .okf/tasks (a worktree)."""
    f = os.path.join(tasks_dir, slug + '.md')
    text = open(f, encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in text else '\n'
    for k, v in fields.items():
        text, n = re.subn(rf'(?m)^{k}:[^\r\n]*', f'{k}: {v}', text, count=1)
        if not n:
            text = re.sub(r'(?m)^(task_state:[^\r\n]*)', lambda m: f'{m.group(1)}{nl}{k}: {v}', text, count=1)
    open(f, 'w', encoding='utf-8', newline='').write(text)


def triage(tasks, args):
    """--promote / --reject SLUG...: move proposed tasks out of the inbox. Returns the error count."""
    to = 'open' if '--promote' in args else 'rejected'
    prio = args[args.index('--priority') + 1] if '--priority' in args else None
    slugs = [a for a in args[args.index('--promote' if to == 'open' else '--reject') + 1:] if not a.startswith('--')
             and a != prio]
    bad = 0
    for s in slugs:
        s = s[:-3] if s.endswith('.md') else s
        if tasks.get(s, {}).get('state') != 'proposed':
            print(f'{s}: not a proposed task ({tasks[s]["state"] if s in tasks else "no such task"})'); bad += 1
            continue
        set_fields(s, task_state=to, **({'priority': prio} if prio and to == 'open' else {}))
        tasks[s]['state'] = to
        print(f'{s}: {to}')
    return bad


def ready(tasks):
    """Ready tasks no session holds (claims only filter this list; the board itself shows committed states)."""
    return sorted((t for t in tasks.values() if bucket(t, tasks) == 'ready' and t['slug'] not in CLAIMED), key=lambda t: (t['prio'], t['slug']))


# Bare folder entries that mean "adds a new file here" and overlap nothing;
# a task editing an existing scenario must name tests/scenarios/<name>.json.
NEW_FILE_DIRS = {'tests/scenarios'}


def _norm_touch(x):
    """Normalise a `touches` entry; return None for bare NEW_FILE_DIRS entries (they never clash)."""
    head = x.split(' ')[0].rstrip('/')
    if head in NEW_FILE_DIRS:
        return None
    return head.split('*')[0].rstrip('/')


def touches_overlap(a, b):
    """The paths two `touches` lists share, sorted: the same entry, or the inner one when one contains the other as a
    directory."""
    xs = [p for p in (_norm_touch(x) for x in a) if p]
    ys = [p for p in (_norm_touch(y) for y in b) if p]
    return sorted({max(x, y, key=len) for x in xs for y in ys
                   if x == y or x.startswith(y + '/') or y.startswith(x + '/')})


def touches_clash(a, b):
    """True when two `touches` lists share a file or one contains the other as a directory."""
    return bool(touches_overlap(a, b))


def plan(tasks, n):
    """Greedy: highest priority first, skip a task sharing a touched file with one already picked."""
    picked, used = [], []
    for t in ready(tasks):
        if touches_clash(t['touches'], used):
            continue
        picked.append(t); used += t['touches']
        if len(picked) == n:
            break
    return picked


def selftest():
    """--selftest: yaml_issues flags the two shapes found in okf-task-frontmatter-yaml and passes valid lines."""
    cases = [("verify_none: harness infrastructure: verified by hand", 1),
             ("title: 'Level-up: check DS2's party'", 1),
             ("description: see the log #3 entry", 1),
             ("title: 'Level-up: check DS2''s party'", 0),
             ('title: "Level-up: it\'s quoted"', 0),
             ("touches: [tools/a.py, 'b: c']", 0),
             ("verify: [harness.py --prove x]", 0),
             ("title: Level-up check", 0),
             ("  at: 2026-12-12 10:00:00", 0),       # nested, not top level
             ("task_state: done", 0)]
    bad = [f'{line!r}: {len(yaml_issues(line))} issue(s), want {want}' for line, want in cases
           if len(yaml_issues(line)) != want]
    if yaml_issues('a: 1\nb: x: y', 2) != [(3, 'b: plain value holds ": " (quote the value)')]:
        bad.append('line number')
    if int_issues("priority: high\nwait_runs: '3'\nsize: M") != [(2, "priority: 'high' is not a whole number")]:
        bad.append('whole numbers')
    print('okf_tasks selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(cases) + 2} checks)')
    return 1 if bad else 0


if __name__ == '__main__':
    CLAIMED = claimed()
    tasks = load()
    args = sys.argv[1:]
    if '--selftest' in args:
        sys.exit(selftest())
    errs = check(tasks)
    if '--check' in args:
        print('\n'.join(errs) or 'ok'); sys.exit(1 if errs else 0)
    if '--proposed' in args:
        props = [t for t in tasks.values() if t['state'] == 'proposed']
        for tag, ts in inbox(props):
            print(f'{tag}:')
            for t in ts:
                print(f'  {t["slug"]} {t["size"]} P{t["prio"]} from {t["parent"] or "?"}: {t["title"]}')
                if '--long' in args:
                    print(f'      {t["desc"]}')
        print(f'{len(props)} proposed')
        sys.exit(0)
    if '--promote' in args or '--reject' in args:
        bad = triage(tasks, args)
        write_index(tasks)
        sys.exit(1 if bad else 0)
    if '--ready' in args or '--plan' in args:
        sel = plan(tasks, int(args[args.index('--plan') + 1])) if '--plan' in args else ready(tasks)
        for t in sel:
            only = f' ({t["harness"]} only)' if t['harness'] else ''
            print(f'P{t["prio"]} {t["size"]} {t["slug"]}{only}: {t["title"]}  [touches: {", ".join(t["touches"]) or "-"}]')
        sys.exit(0)
    counts = write_index(tasks)
    print(', '.join(f'{k} {v}' for k, v in counts.items()) + (('\n' + '\n'.join(errs)) if errs else ''))
