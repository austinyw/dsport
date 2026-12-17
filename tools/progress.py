"""Project progress over time: task counts by state (from git) and untranslated GPL sites per game
(from work/todo-history.csv), one row per day.

Task counts: each day's last first-parent commit that touched .okf/tasks (task files are in git since
2026-11-24), read with `git ls-tree` + one `git cat-file --batch`; cached per .okf/tasks tree hash in
work/progress/cache.json, so a rerun only reads new trees. Today also gets the working tree's counts.
Todo sites: the last `ok` row per game on or before each day's end; days without a measurement carry the
last value forward and are marked unmeasured.

Workers: the per-day medians, pass and retry shares, build times and dollars of tools/worker_report.py, which
prints them in full, are drawn on the same page.

Writes, in the main checkout's work/progress/:
  progress-data.js   window.PROGRESS = {generated, rows, ...}; index.html loads it with <script src>
                     (a file:// page cannot fetch() JSON), so a browser refresh shows the latest run
  index.html         the line graph (self-contained, no network); rewritten when this script is newer

Usage (from dsport/):
  .venv/Scripts/python.exe tools/progress.py            write the data and page, print the table
  .venv/Scripts/python.exe tools/progress.py --table    print the per-day markdown table (writes only the cache)
  .venv/Scripts/python.exe tools/progress.py --selftest a board write (okf_tasks.py) gives the page its worker figures
"""
import csv, json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(paths.MAIN, 'work', 'progress')
HISTORY = os.path.join(paths.MAIN, 'work', 'todo-history.csv')
CACHE = os.path.join(OUT, 'cache.json')
STATES = ('done', 'open', 'in-progress', 'needs-user', 'later', 'proposed', 'rejected')
GAMES = ('ds1', 'ds2')
STATE_RE = re.compile(rb'^task_state:\s*[\'"]?([A-Za-z-]+)', re.M)


def _git(*args, inp=None):
    return subprocess.run(['git', '-C', REPO, *args], input=inp, capture_output=True, check=True).stdout


def count_states(texts):
    """Task file contents (bytes) -> {'total': n, state: n, ...}; a file with no state counts as open."""
    c = {'total': 0, **{s: 0 for s in STATES}, 'other': 0}
    for t in texts:
        fm = t.split(b'\n---', 1)[0]
        m = STATE_RE.search(fm)
        s = m.group(1).decode() if m else 'open'
        c['total'] += 1
        c[s if s in STATES else 'other'] += 1
    return c


def _task_blobs(tree):
    """{.okf/tasks tree hash} -> blob hashes of its task files (index.md excluded)."""
    out = []
    for line in _git('ls-tree', tree).decode().splitlines():
        meta, name = line.split('\t', 1)
        if name.endswith('.md') and name != 'index.md' and meta.split()[1] == 'blob':
            out.append(meta.split()[2])
    return out


def _read_blobs(blobs):
    if not blobs:
        return []
    raw = _git('cat-file', '--batch', inp=('\n'.join(blobs) + '\n').encode())
    texts, i = [], 0
    while i < len(raw):
        nl = raw.index(b'\n', i)
        size = int(raw[i:nl].split()[2])
        texts.append(raw[nl + 1:nl + 1 + size])
        i = nl + 1 + size + 1
    return texts


def day_commits():
    """[(day, short commit, subject, .okf/tasks tree)] for each day's last first-parent commit touching tasks."""
    log = _git('log', '--first-parent', '--format=%h%x09%cs%x09%T%x09%s', 'HEAD', '--', '.okf/tasks')
    seen, out = set(), []
    for line in log.decode('utf-8', 'replace').splitlines():          # newest first
        h, day, tree, subj = line.split('\t', 3)
        if day in seen:
            continue
        seen.add(day)
        sub = _git('rev-parse', f'{tree}:.okf/tasks').decode().strip()
        out.append((day, h, subj, sub))
    return out[::-1]


def task_rows():
    try:
        cache = json.load(open(CACHE, encoding='utf-8'))
    except (OSError, ValueError):
        cache = {}
    rows = []
    for day, h, subj, tree in day_commits():
        if tree not in cache:
            cache[tree] = count_states(_read_blobs(_task_blobs(tree)))
        rows.append({'date': day, 'commit': h, 'subject': subj, **cache[tree]})
    os.makedirs(OUT, exist_ok=True)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'))
    tdir = os.path.join(REPO, '.okf', 'tasks')                      # today's working tree
    now = count_states(open(os.path.join(tdir, f), 'rb').read() for f in os.listdir(tdir)
                       if f.endswith('.md') and f != 'index.md')
    today = time.strftime('%Y-%m-%d')
    if rows and rows[-1]['date'] == today:
        if {k: rows[-1].get(k, 0) for k in now} != now:
            rows[-1].update(now, commit='working tree', subject='uncommitted task files')
    else:
        rows.append({'date': today, 'commit': 'working tree', 'subject': 'task files now', **now})
    return rows


def todo_points(history=HISTORY):
    """{game: [(datetime str, sites, commit)]} from the ok rows of the todo history, oldest first."""
    pts = {g: [] for g in GAMES}
    try:
        with open(history, encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                if r.get('status', 'ok') in ('ok', '') and r.get('game') in pts and (r.get('sites') or '').isdigit():
                    pts[r['game']].append((r['date'], int(r['sites']), r['commit']))
    except OSError:
        pass
    for g in pts:
        pts[g].sort()
    return pts


def build_rows(trows, pts):
    """One row per day from the first task or todo day to today: task counts carried forward, and per game
    the sites of the day's last measurement (`<game>_measured` true) or the last earlier one."""
    days = sorted({r['date'] for r in trows} | {p[0][:10] for g in pts for p in pts[g]})
    tby = {r['date']: r for r in trows}
    rows, last_t = [], None
    for d in days:
        row = {'date': d}
        if d in tby:
            last_t = tby[d]
        if last_t:
            row.update({k: last_t.get(k, 0) for k in ('total', 'other') + STATES})
            row['task_commit'] = last_t['commit'] if d in tby else ''
            row['not_done'] = last_t['total'] - last_t['done'] - last_t.get('rejected', 0)
        for g in GAMES:
            upto = [p for p in pts[g] if p[0][:10] <= d]
            if upto:
                row[g] = upto[-1][1]
                row[g + '_commit'] = upto[-1][2]
                row[g + '_measured'] = upto[-1][0][:10] == d
        rows.append(row)
    return rows


def table(rows):
    head = '| Date | Tasks | Done | Not done | Needs user | DS1 sites | DS2 sites |'
    out = [head, '|' + '---|' * 7]
    for r in rows:
        site = lambda g: (f'{r[g]}' + ('' if r[g + '_measured'] else ' (carried)')) if g in r else '-'
        out.append(f'| {r["date"]} | {r.get("total", "-")} | {r.get("done", "-")} | {r.get("not_done", "-")} | '
                   f'{r.get("needs-user", "-")} | {site("ds1")} | {site("ds2")} |')
    return out


def board_line(rows):
    """One markdown line for the task board: tasks done / total and the change since the previous day."""
    t = [r for r in rows if 'total' in r]
    if not t:
        return []
    cur, prev = t[-1], (t[-2] if len(t) > 1 else None)
    d = f' (+{cur["done"] - prev["done"]} done, {cur["total"] - prev["total"]:+d} filed since {prev["date"]})' \
        if prev else ''
    return [f'* **Progress**: {cur["done"]} of {cur["total"]} tasks done{d}; graph: `tools/progress.py`, '
            f'then open `work/progress/index.html` ([Progress](/project/progress.md)).', '']


def add_workers(rows, trends):
    """Put each day's worker_report figures into its row; return the models that cost a dollar or more, dearest first."""
    by, usd = {r['date']: r for r in rows}, {}
    for t in trends:
        row = by.get(t['period'])
        if row is None:
            continue
        row.update({'w_' + k: t[k] for k in ('work', 'elapsed', 'first_pass', 'retried')})
        row.update({f'w_{g}_build': t['builds'][f'{g} A']['median'] for g in GAMES if f'{g} A' in t['builds']})
        for model, m in t['models'].items():
            row['usd_' + model] = round(m['usd'], 2)
            usd[model] = usd.get(model, 0) + m['usd']
    return sorted((m for m in usd if usd[m] >= 1), key=lambda m: -usd[m])


def write(rows):
    """Write the data file, with the worker figures added to `rows`, and the page."""
    models = []
    try:                                  # the page and the task board must not fail on the worker logs
        import worker_report
        models = add_workers(rows, worker_report.collect())
    except Exception as e:
        print(f'worker_report: {e}', file=sys.stderr)
    os.makedirs(OUT, exist_ok=True)
    data = {'generated': time.strftime('%Y-%m-%d %H:%M:%S'), 'states': list(STATES), 'games': list(GAMES),
            'models': models, 'rows': rows}
    tmp = os.path.join(OUT, 'progress-data.js.tmp')
    open(tmp, 'w', encoding='utf-8', newline='\n').write('window.PROGRESS = ' + json.dumps(data, indent=0) + ';\n')
    os.replace(tmp, os.path.join(OUT, 'progress-data.js'))
    page = os.path.join(OUT, 'index.html')
    if not os.path.exists(page) or os.path.getmtime(page) < os.path.getmtime(os.path.abspath(__file__)):
        open(page, 'w', encoding='utf-8', newline='\n').write(PAGE)


def run():
    """Refresh the data file and page; return the rows."""
    rows = build_rows(task_rows(), todo_points())
    write(rows)
    return rows


PAGE = r'''<!doctype html>
<html><head><meta charset="utf-8"><title>dsport progress</title>
<style>
body{font:14px system-ui,sans-serif;margin:24px;color:#222;background:#fafafa}
h1{font-size:20px;margin:0 0 4px} .sub{color:#666;margin-bottom:16px}
.chart{background:#fff;border:1px solid #ddd;border-radius:6px;padding:8px 12px;margin-bottom:16px;max-width:1000px}
.chart h2{font-size:15px;margin:4px 0} svg{display:block;width:100%;height:auto;overflow:visible}
.legend span{display:inline-block;margin-right:16px} .legend i{display:inline-block;width:12px;height:3px;vertical-align:middle;margin-right:5px}
.axis text{fill:#666;font-size:11px} .grid{stroke:#eee}
#tip{position:fixed;pointer-events:none;background:#222;color:#fff;padding:6px 8px;border-radius:4px;font-size:12px;display:none;white-space:pre}
.note{max-width:1000px;color:#444}
</style></head><body>
<h1>dsport progress</h1><div class="sub" id="gen"></div>
<div class="chart"><h2>Untranslated GPL sites (what is left)</h2><div class="legend" id="lg1"></div><svg id="c1"></svg></div>
<div class="chart"><h2>Tasks (work done and filed)</h2><div class="legend" id="lg2"></div><svg id="c2"></svg></div>
<div class="chart"><h2>Workers: minutes per finished task (median)</h2><div class="legend" id="lg3"></div><svg id="c3"></svg></div>
<div class="chart"><h2>Workers: verification and retries (% of tasks)</h2><div class="legend" id="lg4"></div><svg id="c4"></svg></div>
<div class="chart"><h2>Full Stage A build, minutes (median, all worktrees)</h2><div class="legend" id="lg5"></div><svg id="c5"></svg></div>
<div class="chart"><h2>Workers: dollars per day by model (list price)</h2><div class="legend" id="lg6"></div><svg id="c6"></svg></div>
<p class="note">Reading: most tasks are filed by other tasks, so "not done" rises on busy days; tasks done
shows work, untranslated sites show what is left. Hollow points are days without a new measurement
(value carried forward). The worker charts have no point on a day without that figure; what each one counts
is in <code>tools/worker_report.py</code>, which prints the full tables. Refresh after running <code>tools/progress.py</code> (also run by every
<code>tools/okf_tasks.py</code> board write in the main checkout).</p>
<div id="tip"></div>
<script src="progress-data.js"></script>
<script>
const P = window.PROGRESS;
const tip = document.getElementById('tip');
if (!P) { document.getElementById('gen').textContent = 'progress-data.js missing: run tools/progress.py'; }
else {
  document.getElementById('gen').textContent = 'Data generated ' + P.generated + ', ' + P.rows.length + ' days';
  chart('c1', 'lg1', [
    {key: 'ds1', label: 'DS1 sites', color: '#1f77b4', meas: 'ds1_measured', commit: 'ds1_commit'},
    {key: 'ds2', label: 'DS2 sites', color: '#d62728', meas: 'ds2_measured', commit: 'ds2_commit'}]);
  chart('c2', 'lg2', [
    {key: 'done', label: 'done', color: '#2ca02c', commit: 'task_commit'},
    {key: 'not_done', label: 'not done', color: '#ff7f0e', commit: 'task_commit'},
    {key: 'total', label: 'total', color: '#7f7f7f', commit: 'task_commit'}]);
  chart('c3', 'lg3', [
    {key: 'w_work', label: 'sessions and gates', color: '#1f77b4'},
    {key: 'w_elapsed', label: 'first start to merge', color: '#ff7f0e'}]);
  chart('c4', 'lg4', [
    {key: 'w_first_pass', label: 'first verdict a pass', color: '#2ca02c'},
    {key: 'w_retried', label: 'finished after a retry', color: '#d62728'}]);
  chart('c5', 'lg5', [
    {key: 'w_ds1_build', label: 'DS1', color: '#1f77b4'},
    {key: 'w_ds2_build', label: 'DS2', color: '#d62728'}]);
  const colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#9467bd', '#8c564b', '#7f7f7f'];
  chart('c6', 'lg6', P.models.map((m, i) => ({key: 'usd_' + m, label: m, color: colors[i % colors.length]})));
}
function chart(id, lgid, series) {
  const NS = 'http://www.w3.org/2000/svg', W = 960, H = 280, L = 50, R = 10, T = 10, B = 30;
  const svg = document.getElementById(id); svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const rows = P.rows, n = rows.length;
  series = series.filter(s => rows.some(r => r[s.key] != null));
  document.getElementById(lgid).innerHTML = series.map(s => `<span><i style="background:${s.color}"></i>${s.label}</span>`).join('');
  // linear y axis from 0 on both charts (the tasks chart was log from 2026-12-10 to 2026-12-12; user asked it back)
  let max = 1;
  for (const r of rows) for (const s of series) { const v = r[s.key]; if (v > 0) max = Math.max(max, v); }
  const step = Math.pow(10, Math.floor(Math.log10(max))), top = Math.ceil(max / step) * step;
  const x = i => L + (n > 1 ? i * (W - L - R) / (n - 1) : (W - L - R) / 2);
  const y = v => T + (H - T - B) * (1 - v / top);
  const el = (tag, a, parent = svg) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); parent.appendChild(e); return e; };
  const ax = el('g', {class: 'axis'});
  const ticks = [0, 1, 2, 3, 4].map(i => Math.round(top * i / 4));
  for (const v of ticks) { el('line', {x1: L, x2: W - R, y1: y(v), y2: y(v), class: 'grid'}, ax);
    el('text', {x: L - 6, y: y(v) + 4, 'text-anchor': 'end'}, ax).textContent = v.toLocaleString('en-US'); }
  const every = Math.max(1, Math.ceil(n / 12));
  rows.forEach((r, i) => { if (i % every === 0 || i === n - 1) el('text', {x: x(i), y: H - 10, 'text-anchor': 'middle'}, ax).textContent = r.date.slice(5); });
  for (const s of series) {
    const pts = rows.map((r, i) => r[s.key] == null ? null : [x(i), y(r[s.key])]);
    const d = pts.map((p, i) => p ? (i && pts[i - 1] ? 'L' : 'M') + p[0].toFixed(1) + ',' + p[1].toFixed(1) : '').join('');
    el('path', {d, fill: 'none', stroke: s.color, 'stroke-width': 2});
    rows.forEach((r, i) => { if (!pts[i]) return;
      const measured = s.meas ? r[s.meas] : !s.commit || !!r[s.commit];
      const c = el('circle', {cx: pts[i][0], cy: pts[i][1], r: 4, stroke: s.color, 'stroke-width': 2, fill: measured ? s.color : '#fff'});
      c.addEventListener('mousemove', e => { tip.style.display = 'block'; tip.style.left = (e.clientX + 12) + 'px'; tip.style.top = (e.clientY + 12) + 'px';
        tip.textContent = `${r.date}\n${s.label}: ${r[s.key]}${measured ? '' : ' (carried)'}` + (s.commit ? `\ncommit: ${r[s.commit] || '-'}` : ''); });
      c.addEventListener('mouseleave', () => tip.style.display = 'none'); });
  }
}
</script></body></html>
'''


def selftest():
    """The board write of the main checkout (okf_tasks.write_index), into a temporary folder with made-up worker
    figures: the page's data has them, and without them the board and the other data are still written."""
    import contextlib, io, tempfile
    from unittest import mock
    import okf_tasks, progress, worker_report      # `progress`: the module okf_tasks imports, not this __main__
    today = time.strftime('%Y-%m-%d')
    trend = {'period': today, 'work': 30, 'elapsed': 60, 'first_pass': 80, 'retried': 20,
             'builds': {'ds1 A': {'median': 7}}, 'models': {'opus': {'usd': 5}, 'small': {'usd': .5}}}

    def board_write(**collect):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(okf_tasks, 'TASKS', d), \
                mock.patch.object(okf_tasks, 'REPO', progress.paths.MAIN), mock.patch.object(progress, 'OUT', d), \
                mock.patch.object(progress, 'CACHE', os.path.join(d, 'cache.json')), \
                mock.patch.object(worker_report, 'collect', **collect), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            okf_tasks.write_index({})
            with open(os.path.join(d, 'progress-data.js'), encoding='utf-8') as f:
                data = json.loads(f.read().removeprefix('window.PROGRESS = ').rstrip(';\n'))
            with open(os.path.join(d, 'index.md'), encoding='utf-8') as f:
                assert '* **Progress**: ' in f.read(), err.getvalue()
        return data, data['rows'][-1], err.getvalue()

    data, row, err = board_write(return_value=[trend])
    assert data['models'] == ['opus'] and row['date'] == today, (data['models'], row, err)
    assert (row['w_work'], row['w_first_pass'], row['w_ds1_build'], row['usd_opus']) == (30, 80, 7, 5), (row, err)
    data, row, err = board_write(side_effect=ValueError('bad log'))
    assert data['models'] == [] and row['total'] and 'w_work' not in row and 'worker_report: bad log' in err, (row, err)
    print('progress selftest: ok')


if __name__ == '__main__':
    if '--selftest' in sys.argv[1:]:
        selftest()
    elif '--table' in sys.argv[1:]:
        print('\n'.join(table(build_rows(task_rows(), todo_points()))))
    else:
        rows = run()
        print('\n'.join(table(rows)[-8:]))
        print(f'wrote {os.path.join(OUT, "progress-data.js")} ({len(rows)} days); open {os.path.join(OUT, "index.html")}')
