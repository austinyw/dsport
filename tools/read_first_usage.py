r"""Do worker runs open the READ FIRST pages before their first edit? (read-first-usage-check, 2026-12-04)

For each worker log (stream-json from tools/workers.py), takes the `READ FIRST <path>[:line] - <title>`
lines from the `session.py start` tool result and checks whether a tool call names that path (Read
file_path, Grep/Glob path, or a shell command such as Get-Content / Select-String) before the run's first
Edit / Write / NotebookEdit. Each line gets a kind:

  reads     a path listed in the task's own `reads:` field (current task file)
  gemrb     a GemRB bundle page or GemRB doc/en page
  pitfalls  .okf/project/pitfalls.md
  concept   the first other dsport page (kb's best concept)
  concept+  further dsport pages

Each opened line also records how the first call opened it (kb-section-usage-check, 2026-12-10): section
(`kb.py --section`), slice (ranged Read / Get-Content -First / sed -n), whole, or search (Grep / Select-String);
the summary ends with that tally and how many runs used `--section` at all.

usage: read_first_usage.py [FILES or DIRS ...] [--since 'YYYY-MM-DD HH:MM'] [--runs]
  default input: work/worker-logs/w*.jsonl of the main checkout.
"""
import argparse, datetime, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
from doc_usage import norm, text_of  # noqa: E402

LINE = re.compile(r'^READ FIRST (\S+?)(?::[\d,]+)?(?: - |$)', re.M)
EDIT_TOOLS = ('Edit', 'Write', 'NotebookEdit', 'MultiEdit')
KINDS = ('reads', 'concept', 'gemrb', 'pitfalls', 'concept+')


def task_reads(slug):
    try:
        import okf_tasks
        t = okf_tasks.load().get(slug)
        return {norm(os.path.relpath(okf_tasks.read_path(r)[0], paths.CHECKOUT)) for r in t['reads']} if t else set()
    except Exception:
        return set()


def kind(path, reads, seen_concept):
    p = norm(path)
    if p in reads:
        return 'reads'
    if 'pitfalls.md' in p:
        return 'pitfalls'
    if 'gemrb/.okf' in p or 'gemrb-wt/' in p or 'doc/en' in p or p.startswith('../gemrb'):
        return 'gemrb'
    return 'concept+' if seen_concept else 'concept'


def key(path):
    """A path suffix that a tool input naming the file will contain, whatever its root."""
    p = norm(path).lstrip('./')
    return p.split('downloads/gemrb/')[-1] if 'downloads/gemrb/' in p else p


def run(path):
    starts, lines, uses, opened, first_edit, slug, n = {}, [], {}, {}, None, '?', 0
    for raw in open(path, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get('type') == 'result':
            m = re.search(r'^slug:\s*(\S+)', e.get('result') or '', re.M)
            slug = m.group(1) if m else slug
        content = (e.get('message') or {}).get('content') if e.get('type') in ('assistant', 'user') else None
        for c in content if isinstance(content, list) else []:
            if c.get('type') == 'tool_use':
                n += 1
                inp = c.get('input') or {}
                if c.get('name') in EDIT_TOOLS and first_edit is None:
                    first_edit = n
                s = norm(' '.join(str(inp.get(k, '')) for k in ('file_path', 'path', 'pattern', 'command', 'glob')))
                if re.search(r'session\.py\s+start(?!.*--dry-run)', s):
                    starts[c['id']] = n
                for p in lines:
                    if p not in opened and key(p) in s and 'session.py' not in s:
                        opened[p] = (n, via(c.get('name'), s, inp))
            elif c.get('type') == 'tool_result' and c.get('tool_use_id') in starts and not lines:
                lines = LINE.findall(text_of(c.get('content')))
    if not lines:
        return None
    reads = task_reads(slug)
    out, concept = [], False
    for p in lines:
        k = kind(p, reads, concept)
        concept = concept or k == 'concept'
        at, how = opened.get(p, (None, None))
        out.append((k, p, 'before' if at and (first_edit is None or at < first_edit) else 'after' if at else 'never', how))
    return {'log': os.path.basename(path), 'slug': slug, 'lines': out, 'edit': first_edit is not None}


def via(tool, s, inp):
    """How a call opened a page: section (kb.py --section), search (Grep / Select-String / grep),
    slice (Read with offset/limit, Get-Content -First/-Skip/-TotalCount, sed -n, head/tail), whole (the rest)."""
    if 'kb.py' in s and '--section' in s:
        return 'section'
    if tool in ('Grep', 'Glob') or re.search(r'select-string|\bgrep\b|\brg\b', s):
        return 'search'
    if tool == 'Read':
        return 'slice' if (inp.get('offset') or inp.get('limit')) else 'whole'
    if re.search(r'-first|-skip|-totalcount|-tail|-last|sed -n|\bhead\b|\btail\b', s):
        return 'slice'
    return 'whole'


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('inputs', nargs='*')
    ap.add_argument('--since')
    ap.add_argument('--runs', action='store_true')
    a = ap.parse_args()
    files = []
    for i in a.inputs or [os.path.join(paths.MAIN, 'work', 'worker-logs')]:
        files += sorted(glob.glob(os.path.join(i, 'w*.jsonl'))) if os.path.isdir(i) else [i]
    if a.since:
        t0 = datetime.datetime.fromisoformat(a.since).timestamp()
        files = [f for f in files if os.path.getmtime(f) >= t0]
    runs = [r for r in map(run, files) if r]
    if a.runs:
        for r in runs:
            print('%-28s %-34s %s' % (r['log'], r['slug'][:34], ' '.join(
                '%s:%s%s' % (k, w, '/' + h if h else '') for k, _, w, h in r['lines'])))
    any_before = sum(any(w == 'before' for _, _, w, _ in r['lines']) for r in runs)
    print('runs with READ FIRST lines: %d (of %d logs); opened >=1 before the first edit: %d' % (
        len(runs), len(files), any_before))
    for k in KINDS:
        ws = [w for r in runs for kk, _, w, _ in r['lines'] if kk == k]
        if ws:
            print('  %-9s lines %3d  before %3d  after %3d  never %3d' % (
                k, len(ws), ws.count('before'), ws.count('after'), ws.count('never')))
    hs = [h for r in runs for _, _, _, h in r['lines'] if h]
    if hs:
        print('opened via: ' + '  '.join('%s %d' % (h, hs.count(h)) for h in ('section', 'slice', 'whole', 'search')))
        ok = [r for r in runs if any(h for *_, h in r['lines'])]
        print('runs that opened a page: %d; via section: %d; only other ways: %d' % (
            len(ok), sum(any(h == 'section' for *_, h in r['lines']) for r in ok),
            sum(not any(h == 'section' for *_, h in r['lines']) for r in ok)))


if __name__ == '__main__':
    main()
