r"""How often worker runs looked things up in the docs (worker-prompt-doc-lookups, 2026-12-04).

Counts, over the worker runs that finished a task (its report has an outcome), how many runs touched each
doc source, matched by path in the tool calls' inputs (file_path, path, pattern, command):

  gemrb-bundle  D:/Downloads/gemrb/gemrb/.okf (or a gemrb-wt copy)
  gemrb-doc     GemRB doc/en, or .okf/reference/gemrb-reference.md / gemrb-facts.md
  gemrb-src     GemRB C++/Python source (gemrb/gemrb/gemrb/... or gemrb-wt/*/gemrb/...)
  pitfalls      .okf/project/pitfalls.md, or `kb.py` with pitfalls in its sources
  kb            any tools/kb.py call
  dsport-okf    dsport's own .okf concepts (not tasks/)
  consulted     the `consulted` field of the run's report is present and not `none`

and the two targets: of the runs that hit a failing run (a tool result with FAIL / failed / Traceback from
harness.py, build_game.py or tests), how many used pitfalls or kb; of the runs that read GemRB source, how
many opened the GemRB bundle or doc/en first or at all.

usage: doc_usage.py [FILES or DIRS ...] [--since YYYY-MM-DD] [--last N] [--runs]
  default input: work/worker-logs/*.jsonl of the main checkout. --last N keeps the N newest finished runs.
  --runs prints one line per run.
"""
import argparse, datetime, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import worker_result  # noqa: E402

GEMRB = r'downloads/gemrb/(?:gemrb|gemrb-wt/[^/\s"\']+)/'
SOURCES = {
    'gemrb-bundle': re.compile(GEMRB + r'\.okf'),
    'gemrb-doc': re.compile(GEMRB + r'doc/en|gemrb-reference\.md|gemrb-facts\.md'),
    'gemrb-src': re.compile(GEMRB + r'gemrb/'),
    'pitfalls': re.compile(r'pitfalls\.md|kb\.py[^\n]*--src[^\n]*pitfalls'),
    'kb': re.compile(r'tools/kb\.py'),
    'dsport-okf': re.compile(r'(?<!gemrb/)\.okf/(?!tasks/)(?:project|engine|reference|content|[a-z-]+/)'),
}
FAIL_TOOL = re.compile(r'harness\.py|build_game\.py|run_tests|pytest|selftest')
FAIL_TEXT = re.compile(r'\bFAIL(?:ED)?\b|\b[1-9]\d* failed\b|Traceback \(most recent')


def norm(s):
    return str(s).replace('\\', '/').lower()


def text_of(content):
    if isinstance(content, list):
        return ' '.join(c.get('text', '') for c in content if isinstance(c, dict))
    return str(content or '')


def run(path):
    """dict for one log, or None when the run did not finish a task."""
    uses, hit, failed, final, report = {}, set(), False, '', None
    for line in open(path, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get('type')
        if t == 'result':
            final = e.get('result') or final
            report = e.get('structured_output') or report
            continue
        content = (e.get('message') or {}).get('content') if t in ('assistant', 'user') else None
        for c in content if isinstance(content, list) else []:
            if c.get('type') == 'tool_use':
                inp = c.get('input') or {}
                s = norm(' '.join(str(inp.get(k, '')) for k in ('file_path', 'path', 'pattern', 'command', 'glob')))
                uses[c['id']] = s
                for name, rx in SOURCES.items():
                    if name not in hit and rx.search(s):
                        hit.add(name)
                        if name in ('gemrb-src',) and not hit & {'gemrb-bundle', 'gemrb-doc'}:
                            hit.add('src-before-doc')
            elif c.get('type') == 'tool_result' and FAIL_TOOL.search(uses.get(c.get('tool_use_id'), '')):
                if FAIL_TEXT.search(text_of(c.get('content'))):
                    failed = True
    fields, _errors = worker_result.read({'result': final, 'structured_output': report})
    if fields.get('outcome', 'no-task') == 'no-task':
        return None
    if fields.get('consulted', 'none').lower() not in ('', 'none'):
        hit.add('consulted')
    return {'log': os.path.basename(path), 'slug': fields.get('slug', '?'), 'hit': hit, 'failed': failed,
            'mtime': os.path.getmtime(path)}


def pct(n, d):
    return f'{n}/{d} ({100 * n // d}%)' if d else '0/0'


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('inputs', nargs='*')
    ap.add_argument('--since')
    ap.add_argument('--last', type=int)
    ap.add_argument('--runs', action='store_true')
    a = ap.parse_args()
    files = []
    for p in a.inputs or [os.path.join(paths.MAIN, 'work', 'worker-logs')]:
        files += sorted(glob.glob(os.path.join(p, '*.jsonl'))) if os.path.isdir(p) else [p]
    if a.since:
        t0 = datetime.datetime.fromisoformat(a.since).timestamp()  # date or 'YYYY-MM-DD HH:MM[:SS]'
        files = [f for f in files if os.path.getmtime(f) >= t0]
    runs = sorted((r for r in map(run, files) if r), key=lambda r: r['mtime'])
    if a.last:
        runs = runs[-a.last:]
    n = len(runs)
    if not n:
        print('no finished worker runs')
        return
    print(f'{n} finished runs, {datetime.date.fromtimestamp(runs[0]["mtime"])}..'
          f'{datetime.date.fromtimestamp(runs[-1]["mtime"])}')
    for name in list(SOURCES) + ['consulted']:
        print(f'  {name:13} {pct(sum(name in r["hit"] for r in runs), n)}')
    fail = [r for r in runs if r['failed']]
    src = [r for r in runs if 'gemrb-src' in r['hit']]
    print(f'  failing run -> pitfalls or kb: {pct(sum(bool(r["hit"] & {"pitfalls", "kb"}) for r in fail), len(fail))}')
    print(f'  GemRB source -> bundle or doc/en: '
          f'{pct(sum(bool(r["hit"] & {"gemrb-bundle", "gemrb-doc"}) for r in src), len(src))}, '
          f'doc before source: {pct(sum("src-before-doc" not in r["hit"] for r in src), len(src))}')
    if a.runs:
        for r in runs:
            print(f'{r["log"]:28} {r["slug"][:40]:40} {"F" if r["failed"] else " "} '
                  f'{" ".join(sorted(r["hit"]))}')


if __name__ == '__main__':
    main()
