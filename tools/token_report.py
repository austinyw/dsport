r"""Which tool calls cost the most context, from Claude Code session logs (token-usage-review).

A tool result stays in the conversation until the session ends, and every later call re-reads it (cache reads
are most of a session's cost: a 1.6 $ worker session read 3 M cached tokens and wrote 80 k). So a result's
cost here is its size times the number of model calls that come after it ("carried"), in tokens (~chars/4).

Long sessions are compacted by Claude Code, so "carried" overstates them; it still ranks what to replace.

usage: token_report.py [FILES or DIRS ...] [--since YYYY-MM-DD] [--top N] [--calls N] [--sessions N] [--by tool|kind]
  default input: the workers' stream-json logs (work/worker-logs/*.jsonl of the main checkout). Interactive
  sessions: pass ~/.claude/projects/<project folder> (Claude Code's own transcripts, same event shapes).
  Prints per session cost (when the log has it), the kinds of call carrying the most tokens, and the single
  heaviest calls, the costliest sessions, and how much came from reading a file the session had already read.
  --by tool groups by tool name only. --task-files instead splits the reads of .okf/tasks/*.md (Read and shell
  Get-Content/cat/sed/Select-String) by own task vs other tasks, first read vs re-read, whole vs ranged.
"""
import glob, json, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

SCRIPT = re.compile(r'(tools[/\\][\w/\\.-]+?\.(?:py|ps1))')
WORD = re.compile(r'[&"\'\s]*([^\s"\'|;]+)')


def kind(name, inp):
    """A short label grouping calls that would be served by the same local tool."""
    if name in ('Bash', 'PowerShell'):
        cmd = inp.get('command', '')
        m = SCRIPT.search(cmd)
        if m:
            script = m.group(1).replace('\\', '/')
            rest = cmd[m.end():].split()
            arg = next((a for a in rest if a.startswith('-') or a.isalpha()), '')
            return f'{name}: {script} {arg}'.rstrip()
        w = WORD.match(cmd)
        first = os.path.basename(w.group(1)) if w else '?'
        return f'{name}: {first}'
    if name == 'Read':
        p = inp.get('file_path', '').replace('\\', '/')
        p = re.sub(r'^.*?/dsport/(\.claude/worktrees/[^/]+/)?', '', p)
        ext = os.path.splitext(p)[1] or os.path.basename(p)
        top = p.split('/')[0] if '/' in p else ''
        return f'Read: {top}/*{ext}' if top else f'Read: *{ext}'
    if name in ('Grep', 'Glob'):
        return f'{name}: {inp.get("output_mode", "")}'.rstrip(': ')
    return name


def text_len(content):
    if isinstance(content, str):
        return len(content)
    n = 0
    for c in content or []:
        if c.get('type') == 'text':
            n += len(c.get('text', ''))
        elif c.get('type') == 'image':
            n += 6000                         # an image is ~1.5 k tokens
    return n


def session(path):
    """(calls, cost): calls = [(kind, tool, chars, later_model_calls, label)] for one log file."""
    uses, order, results, cost = {}, [], {}, 0.0
    msgs = 0
    for line in open(path, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get('type')
        if t == 'result':
            cost = max(cost, e.get('total_cost_usd') or 0)   # cumulative: a resumed session logs it again
        if t not in ('assistant', 'user'):
            continue
        msg = e.get('message') or {}
        content = msg.get('content')
        if t == 'assistant':
            mid = msg.get('id')
            if mid and mid != getattr(session, '_last', None):
                msgs += 1
                session._last = mid
            for c in content if isinstance(content, list) else []:
                if c.get('type') == 'tool_use':
                    uses[c['id']] = (c.get('name', '?'), c.get('input') or {})
        else:
            for c in content if isinstance(content, list) else []:
                if c.get('type') == 'tool_result' and c.get('tool_use_id') in uses:
                    results[c['tool_use_id']] = (text_len(c.get('content')), msgs)
                    order.append(c['tool_use_id'])
    calls = []
    for tid in order:
        name, inp = uses[tid]
        chars, at = results[tid]
        label = inp.get('command') or inp.get('file_path') or inp.get('pattern') or ''
        calls.append((kind(name, inp), name, chars, max(msgs - at, 0), ' '.join(str(label).split())[:110]))
    return calls, cost


TASKREAD = re.compile(r'(?:Get-Content|\bgc|\bcat|\btype|\bhead|\btail|\bsed|Select-String)\b[^;|&]*?'
                      r'\.okf[/\\]tasks[/\\]([\w.-]+)\.md')
RANGED = re.compile(r'-TotalCount|-First|-Skip|-Tail|-Pattern|\)\[\d|\bsed -n|\bhead\b|\btail\b|Select-String')
CLAIMED = re.compile(r'CLAIMED ([\w.-]+):')
WTREE = re.compile(r'\.claude[/\\]worktrees[/\\]([\w.-]+)')


def task_reads(path):
    """[(own, reread, ranged, chars, later)] for every read of an .okf/tasks/*.md file in one log."""
    own, uses, out, msgs, last = None, {}, [], 0, None
    for line in open(path, encoding='utf-8', errors='replace'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t, msg = e.get('type'), e.get('message')
        msg = msg if isinstance(msg, dict) else {}
        content = msg.get('content') if isinstance(msg.get('content'), list) else []
        if t == 'assistant':
            if msg.get('id') and msg.get('id') != last:
                msgs += 1; last = msg.get('id')
            for c in content:
                if c.get('type') != 'tool_use':
                    continue
                inp = c.get('input') or {}
                s = str(inp.get('command') or inp.get('file_path') or '')
                own = own or (WTREE.search(s).group(1) if WTREE.search(s) else None)
                m = None
                if c.get('name') == 'Read':
                    m = re.search(r'\.okf[/\\]tasks[/\\]([\w.-]+)\.md$', s)
                    ranged = bool(inp.get('offset') or inp.get('limit'))
                elif c.get('name') in ('Bash', 'PowerShell'):
                    m = TASKREAD.search(s)
                    ranged = bool(m and RANGED.search(s[m.start():]))
                if m:
                    uses[c['id']] = (m.group(1), ranged)
        elif t == 'user':
            for c in content:
                if c.get('type') != 'tool_result':
                    continue
                body = c.get('content')
                text = body if isinstance(body, str) else ' '.join(x.get('text', '') for x in body or [])
                if not own and CLAIMED.search(text):
                    own = CLAIMED.search(text).group(1)
                if c.get('tool_use_id') in uses:
                    out.append((uses[c['tool_use_id']], text_len(body), msgs))
    rows, seen = [], set()
    for (slug, ranged), chars, at in out:
        rows.append((slug == own, slug in seen, ranged, chars, max(msgs - at, 0)))
        seen.add(slug)
    return rows


def task_split(fs):
    """--task-files: split task-file reads by own/other task, first/re-read, whole/ranged."""
    agg, total = defaultdict(lambda: [0, 0]), 0
    for f in fs:
        for own, reread, ranged, chars, later in task_reads(f):
            k = ('own' if own else 'other', 're-read' if reread else 'first', 'ranged' if ranged else 'whole')
            agg[k][0] += 1; agg[k][1] += chars * later; total += chars * later
    print(f'{len(fs)} sessions, {sum(a[0] for a in agg.values())} task-file reads, '
          f'{total / 4e6:.2f} M tokens carried')
    print(f'{"carried Mtok":>12} {"share":>6} {"calls":>6}  task / read / range')
    for k, (n, carried) in sorted(agg.items(), key=lambda kv: -kv[1][1]):
        print(f'{carried / 4e6:12.2f} {carried / max(total, 1):6.1%} {n:6}  {" / ".join(k)}')


def files(args, since):
    out = []
    for a in args or [os.path.join(paths.MAIN, 'work', 'worker-logs')]:
        a = os.path.expanduser(a)
        out += sorted(glob.glob(os.path.join(a, '*.jsonl'))) if os.path.isdir(a) else [a]
    if since:
        import datetime
        t0 = datetime.datetime.strptime(since, '%Y-%m-%d').timestamp()
        out = [f for f in out if os.path.getmtime(f) >= t0]
    return out


def main(argv):
    def opt(name, default):
        if name in argv:
            i = argv.index(name)
            v = argv[i + 1]
            del argv[i:i + 2]
            return v
        return default
    since, top, ncalls, by = opt('--since', None), int(opt('--top', 15)), int(opt('--calls', 10)), opt('--by', 'kind')
    nsess = int(opt('--sessions', 8))
    split = '--task-files' in argv
    argv = [a for a in argv if a != '--task-files']
    fs = files(argv, since)
    if split:
        return task_split(fs)
    agg =defaultdict(lambda: [0, 0, 0, 0])   # kind -> calls, chars, carried chars, max chars
    heavy, total_cost, total_carried, sess, reread = [], 0.0, 0, [], [0, 0]
    for f in fs:
        calls, cost = session(f)
        total_cost += cost
        seen = set()
        for k, name, chars, later, label in calls:
            if name == 'Read':
                if label in seen:
                    reread[0] += 1; reread[1] += chars * later
                seen.add(label)
        sess.append((cost, len(calls), sum(c[2] * c[3] for c in calls), os.path.basename(f)))
        for k, name, chars, later, label in calls:
            key = name if by == 'tool' else k
            a = agg[key]
            a[0] += 1; a[1] += chars; a[2] += chars * later; a[3] = max(a[3], chars)
            total_carried += chars * later
            heavy.append((chars * later, chars, later, k, label, os.path.basename(f)))
    if not fs:
        sys.exit('no session logs found')
    print(f'{len(fs)} sessions, {sum(a[0] for a in agg.values())} tool calls'
          + (f', ${total_cost:.2f} in logged results' if total_cost else '')
          + f'; tool output carried: {total_carried / 4e6:.1f} M tokens (~chars/4 x later model calls)')
    print(f'\n{"carried Mtok":>12} {"share":>6} {"calls":>6} {"avg tok":>8} {"max tok":>8}  kind')
    for k, (n, chars, carried, mx) in sorted(agg.items(), key=lambda kv: -kv[1][2])[:top]:
        print(f'{carried / 4e6:12.2f} {carried / max(total_carried, 1):6.1%} {n:6} {chars / n / 4:8.0f} {mx / 4:8.0f}  {k}')
    print(f'\nre-reads of a file already read in the session: {reread[0]} calls, '
          f'{reread[1] / 4e6:.1f} M tokens carried ({reread[1] / max(total_carried, 1):.1%})')
    print('\ncostliest sessions:')
    for cost, n, carried, f in sorted(sess, reverse=True)[:nsess]:
        print(f'  ${cost:6.2f} {n:5} calls {carried / 4e6:7.1f} M carried  {f}')
    print(f'\nheaviest single calls (tokens x later calls):')
    for carried, chars, later, k, label, f in sorted(heavy, reverse=True)[:ncalls]:
        print(f'{carried / 4e6:6.2f} M  {chars / 4:7.0f} tok x {later:3}  {f}  {label}')


if __name__ == '__main__':
    main(sys.argv[1:])
