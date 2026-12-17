r"""Search every doc source with one cheap command (kb-lookup-tool, 2026-12-04).

Worker runs read GemRB C++ source in half the tasks and opened the GemRB bundle, GemRB's docs/en or
pitfalls.md almost never: agents read what is put in front of them. This prints the best hits as
path:line snippets in at most 40 lines, so a doc lookup costs less than grepping source.

usage: kb.py WORDS... [--src dsport|gemrb|doc|pitfalls ...] [-n N] [--tasks]
       kb.py --for-task SLUG [-n N]     search with the task's title, tags and touches
       kb.py --read-first SLUG          the READ FIRST lines session.py start prints for the task
       kb.py --section PATH[:LINE]      one doc section: from LINE to the next heading of its level, at most 80
                                        lines or 6000 characters (whole lines) then a `more:` line; PATH "Heading" by heading; PATH:L1,L2 or
                                        --bullets prints just the bullets at those lines
       kb.py --selftest

Sources: dsport = this checkout's .okf/ (tasks/ only with --tasks), gemrb = the GemRB clone's .okf/
(ROOT/gemrb/.okf, skipped with a note when absent), doc = GemRB's docs/en (ROOT/gemrb-wt/ship/gemrb/docs/en),
pitfalls = .okf/project/pitfalls.md, one hit per bullet (matching bullets are always shown).
Ranking: every word in the title or description first, then more distinct words matched, then heading
hits, then body hit count. Words match case-insensitively at a word start ("seed" finds "seeds").
No index: a plain scan of a few hundred files takes well under a second.

Importable: search(words, srcs, n, tasks) -> (hits, notes); task_words(slug) -> words; render(...) -> lines;
read_first(slug) -> READ FIRST lines (start-read-first); section(spec, heading) -> the lines --section prints.
"""
import argparse, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

MAX_LINES = 40
SNIP = 150
READ_FIRST = 4     # most READ FIRST lines session.py start prints
UPSTREAM_CHECKLIST = '.okf/reference/gemrb-upstream-checklist.md'    # READ FIRST for every upstream task
FLOOR = 0.5        # share of the query's idf weight a READ FIRST match must carry: on the 2026-12-04 open tasks
                   # hub pages (translator-internals, scenario-format, gemrb-reference) matched at 0.25-0.45
FLOOR_MORE = 0.7   # the floor for the further dsport concepts after the best one: in 40 worker runs (2026-12-04,
                   # read_first_usage.py) workers opened 8 of 54 such lines before their first edit, all at 0.75+
PIT_RARE = 0.05    # read_first's pitfalls rule (read-first-pitfalls-line, 2026-12-05): a bullet matches with 2 task
PIT_RARE2 = 0.1    # words found in at most PIT_RARE of the dsport bundle's files and bullets, or with 3 task words
PIT_SHARE = 0.3    # (2 rare among the bullets) carrying PIT_SHARE of the query's bullet idf, one of them in at most
PIT_MAX = 3        # PIT_RARE2 of the bundle, 2 of them title words outside a slug; or with PIT_PHRASES title
PIT_PHRASES = 2    # phrases (adjacent title words) each in at most PIT_RARE2 of the bundle; at most PIT_MAX bullets
PER_ENTRY = {'gemrb-facts.md'}   # read_first needs one bullet of these to hold ENTRY_WORDS distinct task words
ENTRY_WORDS = 4    # carrying ENTRY_SHARE of the query's weight, and points at it (read-first-ui-mix-facts-misfire,
ENTRY_SHARE = 0.25 # 2026-12-06): the whole file matched on words spread over unrelated entries; of 19 lines the 8
                   # fits' bullets held 4-8 words at 0.27-0.93, the loose ones 2-3 words, or 4-5 common ones at 0.14-0.19
SRCS = ('dsport', 'gemrb', 'doc', 'pitfalls')
STOP = set('a an and are as at be by for from in into is it its of on or the to with without one when '
           'not no do does all every each this that than then via per new use'.split())


def roots():
    """Source tag -> folder (or file for pitfalls)."""
    return {
        'dsport': os.path.join(paths.CHECKOUT, '.okf'),
        'gemrb': os.path.join(paths.ROOT, 'gemrb', '.okf'),
        'doc': os.path.join(paths.ROOT, 'gemrb-wt', 'ship', 'gemrb', 'docs', 'en'),
        'pitfalls': os.path.join(paths.CHECKOUT, '.okf', 'project', 'pitfalls.md'),
    }


def _files(src, root, tasks):
    pit = os.path.normcase(roots()['pitfalls'])
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if not x.startswith('.') and (tasks or src != 'dsport' or x != 'tasks'))
        for name in sorted(names):
            p = os.path.join(d, name)
            if name.endswith('.md') or (src == 'doc' and name.endswith('.txt')):
                if os.path.normcase(p) != pit:
                    yield p


def _read(p):
    try:
        with open(p, encoding='utf-8', errors='replace') as f:
            return f.read().splitlines()
    except OSError:
        return []


def _pats(words):
    return [re.compile(r'(?<![A-Za-z0-9])' + re.escape(w), re.I) for w in words]


def _meta(lines):
    """(title, description, first body line index) of a markdown file with YAML frontmatter."""
    title = desc = ''
    start = 0
    if lines and lines[0].strip() == '---':
        for i in range(1, len(lines)):
            s = lines[i]
            if s.strip() == '---':
                start = i + 1
                break
            m = re.match(r'(title|description):\s*(.*)', s)
            if m:
                v = m.group(2).strip().strip('\'"')
                if m.group(1) == 'title':
                    title = v
                else:
                    desc = v
    return title, desc, start


def _headings(lines, start, txt):
    """Line index -> heading text."""
    out = {}
    for i in range(start, len(lines)):
        s = lines[i]
        if not txt and s.startswith('#'):
            out[i] = s.lstrip('#').strip()
        elif txt and s.strip() and i + 1 < len(lines) and re.fullmatch(r'\s*([-=*])\1{3,}\s*', lines[i + 1]):
            out[i] = s.strip()
    return out


def _snip(s):
    s = ' '.join(s.split()).encode('ascii', 'replace').decode('ascii')
    return s if len(s) <= SNIP else s[:SNIP - 3] + '...'


def _score_unit(pats, lines, lo, hi, heads, title, desc):
    """Score lines[lo:hi]: ((all words in title/desc, found per word, heading hits, hit count),
    [(line index, found per word)] for matching lines), or None when nothing matches."""
    found = [False] * len(pats)
    count = head = 0
    matched = []
    for i in range(lo, hi):
        s = lines[i]
        mask = [False] * len(pats)
        for k, p in enumerate(pats):
            c = len(p.findall(s))
            if c:
                mask[k] = found[k] = True
                count += c
                if i in heads:
                    head += 1
        if any(mask):
            matched.append((i, mask))
    td = title + ' ' + desc
    for k, p in enumerate(pats):
        if p.search(td):
            found[k] = True
    if not any(found):
        return None
    all_td = all(p.search(td) for p in pats) if td.strip() else False
    return (int(all_td), found, head, count), matched


def _rank(units, pats):
    """Weight each unit (rare words count more: idf over all units) and pick its best line.
    units: [(key, matched, info)] -> [(rank key, distinct words, best line index or None, info)]."""
    n = len(units) + 1
    df = [sum(u[0][1][k] for u in units) for k in range(len(pats))]
    idf = [math.log((n + 1) / (d + 0.5)) for d in df]

    def weight(mask):
        return sum(i for i, f in zip(idf, mask) if f)

    total = sum(idf) or 1
    out = []
    for (all_td, found, head, count), matched, info in units:
        best = max(matched, key=lambda m: weight(m[1]))[0] if matched else None
        w = weight(found)    # last key field: the query's weight this unit carries (read_first's floor)
        out.append(((all_td, round(w, 2), head, count, round(w / total, 3)), sum(found), best, info))
    return out


def _entries(lines, start):
    """(first, end) line index of each top-level bullet with its indented continuation lines."""
    out = []
    for i in range(start, len(lines)):
        if lines[i].startswith('- '):
            j = i + 1
            while j < len(lines) and lines[j].startswith('  '):
                j += 1
            out.append((i, j))
    return out


def entry_hit(p, words):
    """(share, 1-based line, heading) of the PER_ENTRY file's best bullet: the most query weight (idf over the
    dsport bundle's files, as search weighs) among the bullets holding ENTRY_WORDS distinct task words (a word
    another task word is a prefix of counts once: 'pos' and 'position'); share 0 when no bullet holds that many."""
    words = [w for w in words if not any(v != w and w.lower().startswith(v.lower()) for v in words)]
    pats = _pats(words)
    texts = ['\n'.join(_read(f)) for f in _files('dsport', roots()['dsport'], False)]
    n = len(texts) + 1
    idf = [math.log((n + 1) / (sum(1 for t in texts if q.search(t)) + 0.5)) for q in pats]
    total = sum(idf) or 1
    lines = _read(p)
    start = _meta(lines)[2]
    best = (0, start)
    for i, j in _entries(lines, start):
        s = ' '.join(lines[i:j])
        m = [k for k, q in enumerate(pats) if q.search(s)]
        w = sum(idf[k] for k in m) / total
        if len(m) >= ENTRY_WORDS and w > best[0]:
            best = (w, i)
    return round(best[0], 3), best[1] + 1, _heading_for(_headings(lines, start, False), best[1], '')


def _heading_for(heads, i, fallback):
    above = [k for k in heads if k <= i]
    return heads[max(above)] if above else fallback


def _show(p):
    p = os.path.abspath(p)
    try:
        rel = os.path.relpath(p, paths.CHECKOUT)
        if not rel.startswith('..'):
            p = rel
    except ValueError:
        pass
    return p.replace('\\', '/')


def search(words, srcs=SRCS, n=12, tasks=False):
    """Ranked hits [(key, src, path, line no, heading, snippet)] and notes [str] for missing sources."""
    words = [w for w in words if w]
    pats = _pats(words)
    need = 1 if len(pats) <= 2 else (len(pats) + 1) // 2
    units, notes = [], []
    r = roots()
    for src in srcs:
        root = r[src]
        if src == 'pitfalls':
            lines = _read(root)
            _, _, start = _meta(lines)
            heads = _headings(lines, start, False)
            for i in range(start, len(lines)):
                if lines[i].startswith('- '):
                    j = i + 1
                    while j < len(lines) and lines[j].startswith('  '):
                        j += 1
                    sc = _score_unit(pats, lines, i, j, {}, '', '')
                    if sc:
                        units.append(sc + ((src, root, lines, heads, 'Pitfalls', '', i),))
            continue
        if not os.path.isdir(root):
            notes.append('note: %s source missing (%s), skipped' % (src, root.replace('\\', '/')))
            continue
        for p in _files(src, root, tasks):
            lines = _read(p)
            txt = p.endswith('.txt')
            title, desc, start = _meta(lines) if not txt else (os.path.basename(p), '', 0)
            heads = _headings(lines, start, txt)
            sc = _score_unit(pats, lines, start, len(lines), heads, title, desc)
            if sc:
                units.append(sc + ((src, p, lines, heads, title or os.path.basename(p), desc, start),))
    ranked = sorted((u for u in _rank(units, pats) if u[1] >= need), key=lambda u: u[0], reverse=True)
    out = []
    for key, _, best, (src, p, lines, heads, fallback, desc, start) in ranked:
        i = start if best is None else best
        snip = lines[best] if best is not None else desc
        out.append((key, src, p, i + 1, _heading_for(heads, i, fallback), _snip(snip)))
    pits = [h for h in out if h[1] == 'pitfalls']
    hits = [h for h in out if h[1] != 'pitfalls']
    # a pitfall bullet is shown only when it carries at least half the query's weight (else common words flood it)
    top = ranked[0][0][1] if ranked else 0
    pits = [h for h in pits if h[0][1] >= top / 2]
    return pits[:4] + hits[:n], notes


def render(hits, notes, limit=MAX_LINES):
    out = list(notes)
    for key, src, p, ln, head, snip in hits:
        if len(out) + 2 > limit:
            break
        out.append('[%s] %s:%d  # %s' % (src, _show(p), ln, _snip(head)[:80]))
        out.append('    ' + snip)
    if not hits:
        out.append('no hits')
    return out[:limit]


def task_words(slug):
    """Search words from a task file: title words, tags and the basenames of touches."""
    p = os.path.join(paths.CHECKOUT, '.okf', 'tasks', slug + '.md')
    lines = _read(p)
    if not lines:
        raise SystemExit('kb.py: no task file %s' % _show(p))
    title, _, start = _meta(lines)
    words = []
    for s in lines[:start]:
        m = re.match(r'(tags|touches):\s*\[(.*)\]', s)
        if m:
            for v in m.group(2).split(','):
                v = os.path.splitext(os.path.basename(v.strip().strip('\'"').rstrip('/')))[0]
                if v:
                    words.append(v)
    words += re.findall(r'[A-Za-z][A-Za-z0-9_]{2,}', title)
    seen, out = set(), []
    for w in words:
        if w.lower() not in seen and w.lower() not in STOP:
            seen.add(w.lower())
            out.append(w)
    return out


def _bullets(lines, start):
    """pitfalls.md bullets: [(line index, text with its indented continuation lines)]."""
    out = []
    for i in range(start, len(lines)):
        if lines[i].startswith('- '):
            j = i + 1
            while j < len(lines) and lines[j].startswith('  '):
                j += 1
            out.append((i, ' '.join(lines[i:j])))
    return out


def pitfall_hits(words, title=''):
    """Line numbers of the pitfalls.md bullets read_first points to for these task words. kb.search asks a unit
    for half the query's words, which one bullet never holds for a task's 8-13 words (0 lines in 40 worker runs);
    so here a bullet needs a few words that are rare across the whole dsport bundle (see PIT_RARE)."""
    p = roots()['pitfalls']
    lines = _read(p)
    if not lines:
        return []
    bul = _bullets(lines, _meta(lines)[2])
    # a word another query word is a prefix of adds nothing (the patterns match prefixes)
    words = [w for w in words if not any(v != w and w.lower().startswith(v.lower()) for v in words)]
    pats = _pats(words)
    # a rare word counts only outside a hyphenated task slug: 'guards' in '(talk-range-guards, ...)' says
    # nothing about guards (slug matches still count for the weight test)
    bare = [re.compile(r'(?<![A-Za-z0-9-])' + re.escape(w), re.I) for w in words]
    # ... unless that slug holds 2 query words: 'ship-getpc-onlyalive' is the task's own problem
    for sl in {x for _, b in bul for x in re.findall(r'[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+', b)}:
        if sum(q.search(sl) is not None for q in pats) >= 2:
            bul = [(i, b.replace(sl, sl.replace('-', ' '))) for i, b in bul]
    corpus = [' '.join(_read(f)) for f in _files('dsport', roots()['dsport'], False)] + [s for _, s in bul]
    n = len(corpus)
    cdf = [sum(1 for s in corpus if q.search(s)) for q in pats]
    df = [sum(1 for _, s in bul if q.search(s)) for q in pats]
    idf = [math.log((len(bul) + 1) / (d + 0.5)) for d in df]
    total = sum(idf) or 1
    # title phrases: adjacent title words (stop words dropped), one word allowed between them in the bullet, so
    # 'click: the target is off screen' in a title finds the bullets quoting that error (no single word of it is rare)
    tw = [w for w in re.findall(r'[A-Za-z][A-Za-z0-9_]{2,}', title) if w.lower() not in STOP]
    phr = [re.compile(r'(?<![A-Za-z0-9-])%s\W+(?:\w+\W+)?%s' % (re.escape(a), re.escape(b)), re.I)
           for a, b in zip(tw, tw[1:]) if a.lower() != b.lower()]
    phr = [q for q in phr if sum(1 for s in corpus if q.search(s)) <= PIT_RARE2 * n]
    titled = {w.lower() for w in tw}
    hits = []
    for i, s in bul:
        m = [k for k, q in enumerate(pats) if q.search(s)]
        rare = sum(cdf[k] <= PIT_RARE * n and bare[k].search(s) is not None for k in m)
        w = sum(idf[k] for k in m)
        ph = sum(1 for q in phr if q.search(s))
        # 3 words, 2 of them rare title words: tag and touches words ('actions ai combat') name an area, and a
        # common title word ('Windows' for multi-platform-builds) not the task's problem
        local = (len(m) >= 3 and sum(df[k] <= 4 for k in m) >= 2 and w / total >= PIT_SHARE
                 and any(cdf[k] <= PIT_RARE2 * n for k in m) and sum(words[k].lower() in titled and df[k] <= 4 and bare[k].search(s) is not None for k in m) >= 2)
        if rare >= 2 or local or ph >= PIT_PHRASES:
            hits.append((rare + ph, w, i + 1))
    return sorted(h[2] for h in sorted(hits, reverse=True)[:PIT_MAX])


def _title(p):
    lines = _read(p)
    return (_meta(lines)[0] if lines and not p.endswith('.txt') else '') or os.path.basename(p)


def _line(p, ln=None, head=None):
    t = _title(p)
    head = re.sub(r'\[([^\]]*)\]\([^)]*\)|\s*\(.*', r'\1', head or '').strip()   # drop links and asides
    sect = ' > ' + _snip(head)[:50] if head and head != t else ''
    return 'READ FIRST %s%s - %s%s%s' % (_show(p), ':%d' % ln if ln else '', t, sect, _cmd(p, ln))


def _cmd(p, ln=None):
    """The `--section` command for a READ FIRST line (kb-section-reader): from the heading that holds ln, so the
    reader gets the section's top too; whole-file pointers name the file's first section."""
    if not p.endswith('.md'):
        return ''
    if ln:
        lines = _read(p)
        ln = max((h + 1 for h in _levels(lines, _meta(lines)[2]) if h < ln), default=ln)
    return '  (read: tools/kb.py --section %s%s)' % (_show(p), ':%d' % ln if ln else '')


def read_first(slug, n=READ_FIRST, floor=FLOOR):
    """Up to n 'READ FIRST <path>[:line] - <title>' lines for session.py start (start-read-first). Order: the
    task's own `reads:` entries; the best dsport concept; one GemRB bundle page (a direct match only: the
    `GemRB side:` fallback was dropped, read-first-gemrb-page);
    pitfalls.md (all matching bullets make one line); then further dsport concepts. Every match must carry
    `floor` of the query's idf weight, searched per source: a wrong pointer teaches agents to ignore the
    line, so no line beats a weak one."""
    import okf_tasks
    t = okf_tasks.load().get(slug)
    if not t:
        return []
    out, seen = [], set()

    def add(p, line):
        k = os.path.normcase(os.path.abspath(p))
        if k not in seen:
            seen.add(k)
            out.append(line)

    for r in t['reads']:
        p, ln = okf_tasks.read_path(r)
        add(p, _line(p, ln) if os.path.isfile(p) else 'READ FIRST %s - MISSING' % _show(p))
    if 'upstream' in (t['tags'] or []) or slug.startswith('upstream-'):
        # upstream-mrs-checklist (2026-12-06): the short checklist, not the 23 KB conventions page workers paged through
        p, ln = okf_tasks.read_path(UPSTREAM_CHECKLIST)
        add(p, _line(p, ln))
    words = task_words(slug)
    found = {src: [h for h in search(words, (src,), n + 2)[0]
                   if h[0][4] >= floor and os.path.basename(h[2]) != 'index.md']    # an index only lists pages
             for src in ('dsport', 'gemrb')}
    ds = []
    for h in found['dsport']:
        if os.path.basename(h[2]) in PER_ENTRY:    # point at its best bullet, or drop it (see ENTRY_WORDS)
            w, ln, head = entry_hit(h[2], words)
            if w < ENTRY_SHARE:
                continue
            h = h[:3] + (ln, head) + h[5:]
        ds.append(h)
    if ds:
        add(ds[0][2], _line(ds[0][2], ds[0][3], ds[0][4]))
    # no `GemRB side:` fallback (read-first-gemrb-page, 2026-12-05): it named the same overview page for a whole
    # area (gamescript.md for 51 of 213 tasks), which never held the task's engine fact; 0 of 14 runs opened it
    if found['gemrb']:
        h = found['gemrb'][0]
        add(h[2], _line(h[2], h[3], h[4]))
    pits = pitfall_hits(words, t['title'])    # its own rule, not search's half-the-words (read-first-pitfalls-line)
    if pits:
        p = roots()['pitfalls']
        spec = '%s:%s' % (_show(p), ','.join(map(str, pits)))
        add(p, 'READ FIRST %s - Pitfalls (matching entries)  (read: tools/kb.py --section %s --bullets)' % (
            spec, spec))
    for h in ds[1:]:
        if h[0][4] >= max(floor, FLOOR_MORE):
            add(h[2], _line(h[2], h[3], h[4]))
    return out[:n]


SECTION_MAX = 80   # most lines --section prints before a `more:` tail (kb-section-reader, 2026-12-06)
SECTION_CHARS = 6000   # and most characters (~1500 tokens; kb-section-output-size, 2026-12-11: 367 of 380 logged
                       # calls were under 80 lines, the size came from 2-4 k-character paragraph lines)
BULLET_MAX = 30   # most lines per bullet in the PATH:L1,L2 form (pitfalls.md READ FIRST lines)
_HEAD = re.compile(r'(#{1,6})\s')
_ITEM = re.compile(r'(\s*)(?:[-*+]|\d+[.)])\s')


def _levels(lines, start):
    """0-based line index -> heading level (1-6) for markdown headings outside ``` fences."""
    out, fence = {}, False
    for i in range(start, len(lines)):
        s = lines[i]
        if s.lstrip().startswith('```'):
            fence = not fence
        elif not fence:
            m = _HEAD.match(s)
            if m:
                out[i] = len(m.group(1))
    return out


BRIEF_SKIP = re.compile(r'(context|results?|findings|progress|outcome|log|history|notes|status|done)$', re.I)
BRIEF_CHARS = 6000
RESULT = re.compile(r'\*\*(result|outcome|findings|progress)\b', re.I)


def task_brief(p, show=None):
    """Lines `session.py start` prints for the claimed task (task-file-read-share, 2026-12-11: the worker's own
    first whole read of its task file was 53% of task-file read tokens): the body without frontmatter and title,
    with reference sections (Context, Result, Findings, ...) and anything past BRIEF_CHARS cut to a one-line
    `kb.py --section` pointer. The sections workers.py sends a task back with (Verifier, Gate, Finish) are always printed in full."""
    lines = _read(p)
    if not lines:
        return []
    show = show or _show(p)
    start = _meta(lines)[2]
    heads = sorted(i for i, lv in _levels(lines, start).items() if lv == 2)
    bounds = [start] + heads + [len(lines)]
    out, used = [f'TASK {show} (~{sum(len(s) + 1 for s in lines) // 4} tok whole; below is what to act on, '
                 f'read a cut section only by its --section line, never the whole file)'], 0
    for a, b in zip(bounds, bounds[1:]):
        body = lines[a:b]
        if a not in heads:                             # preamble: drop the # title line
            body = [s for s in body if not s.startswith('# ')]
            if not ''.join(body).strip():
                continue
        name = re.sub(r'\s*\(.*', '', lines[a].lstrip('#').strip()) if a in heads else ''
        size = sum(len(s) + 1 for s in body)
        sent_back = name.lower() in ('verifier', 'gate', 'finish')
        if a in heads and not sent_back and (BRIEF_SKIP.match(name) or used + size > BRIEF_CHARS):
            out.append(f'{lines[a].strip()}  [{b - a} lines cut: tools/kb.py --section {show}:{a + 1}]')
            continue
        res = next((k for k, s in enumerate(body) if RESULT.match(s)), None)   # an inline **Result ...** log
        if res is not None and not sent_back:
            out += [s for s in body[:res] if s.strip()]
            out.append(f'{body[res][:60].strip()}...  [{len(body) - res} lines cut: '
                       f'tools/kb.py --section {show}:{a + res + 1}]')
            used += sum(len(s) + 1 for s in body[:res])
            continue
        used += size
        out += [s for s in body if s.strip()]
    return out


def section(spec, heading=None, cap=SECTION_MAX, bullets=False, chars=SECTION_CHARS):
    """Lines to print for `--section PATH[:LINE] [HEADING]` (kb-section-reader). LINE (1-based) starts the window
    and it runs to the next heading of the same or higher level than the heading that holds LINE, so a READ FIRST
    `path:line` (a heading line) gives that whole section and a `more:` line continues it; an H1 (the page title)
    stops at the next heading of any level, so it gives the page intro. No LINE: the section of
    HEADING (first heading containing it, case-insensitive), or the body's first section. `PATH:L1,L2` or bullets=True:
    just the bullets at those lines (pitfalls.md READ FIRST lines). At most `cap` lines, then a `more:` line."""
    m = re.fullmatch(r'(.+?):(\d+(?:,\d+)*)', spec)
    path, nums = (m.group(1), [int(x) for x in m.group(2).split(',')]) if m else (spec, [])
    bullets = bool(nums) and (bullets or len(nums) > 1)    # no trailing-comma form: PowerShell reads it as an array
    if not os.path.isfile(path):
        return ['no such file: %s' % path]
    lines = _read(path)
    body = _meta(lines)[2] if not path.endswith('.txt') else 0
    lv = _levels(lines, body)
    show = _show(path)
    if bullets:
        out = []
        for n in nums:
            i = n - 1
            if not 0 <= i < len(lines):
                out.append('%s:%d - past the end (%d lines)' % (show, n, len(lines)))
                continue
            ind = len(_ITEM.match(lines[i]).group(1)) if _ITEM.match(lines[i]) else -1
            j = i + 1
            while j < len(lines) and j not in lv and lines[j].strip() and j - i < BULLET_MAX:
                mi = _ITEM.match(lines[j])
                if mi and len(mi.group(1)) <= ind:
                    break
                j += 1
            out.append('== %s:%d' % (show, n))
            out += lines[i:j]
        return out
    if nums:
        i = nums[0] - 1
        if not 0 <= i < len(lines):
            return ['%s:%d - past the end (%d lines)' % (show, nums[0], len(lines))]
        i = max(i, body)
    elif heading:
        k = heading.lower()
        hit = [h for h in sorted(lv) if k in lines[h].lstrip('#').strip().lower()]
        if not hit:
            return ['no heading containing %r in %s; headings: %s' % (
                heading, show, '; '.join(lines[h].lstrip('#').strip() for h in sorted(lv))[:600])]
        i = hit[0]
    else:
        i = body
    owner = max((h for h in lv if h <= i), default=None)
    level = lv[owner] if owner is not None else 0
    # an H1 is the page title: its "section" is the intro up to the next heading, not the whole page
    end = next((h for h in sorted(lv) if h > i and (level <= 1 or lv[h] <= level)), len(lines))
    title = lines[owner].lstrip('#').strip() if owner is not None else _title(path)
    stop, size = i + 1, len(lines[i])   # whole lines, at least one; then the line cap and the character cap
    while stop < min(end, i + cap) and size + len(lines[stop]) <= chars:
        size += len(lines[stop]) + 1
        stop += 1
    stop = min(stop, end)
    out = ['== %s:%d-%d  %s' % (show, i + 1, end, title)] + lines[i:stop]
    if stop < end:
        out.append('more: tools/kb.py --section %s:%d  (%d more lines in this section)' % (show, stop + 1, end - stop))
    return out


def selftest():
    import tempfile
    doc = ('---\ntitle: T\n---\n# Top\nintro\n## A\na1\n```\n# not a heading\n```\na2\n### A.1\nsub\n## B\n'
           '- one\n  more one\n- two\n# Next\n')
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'x.md')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(doc)
        ok = True

        def check(got, want, what):
            nonlocal ok
            if got != want:
                ok = False
                print('FAIL %s:\n  got  %r\n  want %r' % (what, got, want))
        r = section(p + ':6')
        check(r[1:], ['## A', 'a1', '```', '# not a heading', '```', 'a2', '### A.1', 'sub'], 'section A, fence skipped')
        check(section(p, 'a.1')[1:], ['### A.1', 'sub'], 'by heading')
        check(section(p)[1:], ['# Top', 'intro'], 'no line: the H1 intro')
        check(section(p + ':7')[1:3], ['a1', '```'], 'mid-section start')
        r = section(p + ':6', cap=3)
        check(r[1:4] + [r[4].split('  ')[0]], ['## A', 'a1', '```', 'more: tools/kb.py --section %s:9' % _show(p)], 'cap')
        r = section(p + ':6', chars=10)
        check(r[1:4] + [r[4].split('  ')[0]], ['## A', 'a1', '```', 'more: tools/kb.py --section %s:9' % _show(p)], 'char cap')
        check(section(p + ':6', chars=1)[1:2] + [section(p + ':6', chars=1)[2].split('  ')[0]],
              ['## A', 'more: tools/kb.py --section %s:7' % _show(p)], 'char cap keeps one whole line')
        check(section(p + ':15,17'), ['== %s:15' % _show(p), '- one', '  more one', '== %s:17' % _show(p), '- two'],
              'bullets')
        check(section(p + ':17', bullets=True), ['== %s:17' % _show(p), '- two'], 'one bullet (--bullets)')
        check(_cmd(p, 13), '  (read: tools/kb.py --section %s:12)' % _show(p), 'READ FIRST command from the heading')
        check(section(p + ':99')[0].endswith('past the end (18 lines)'), True, 'past end')
        check(section(p, 'zzz')[0].startswith('no heading'), True, 'missing heading')
        t = os.path.join(d, 't.md')
        with open(t, 'w', encoding='utf-8') as f:
            f.write('---\ntitle: T\n---\n# T\n**Opened:** x\n## Context\nc\n## Do\n- d\n## Done when\nw\n'
                    '**Result (agent):** r\n- r2\n## Verifier\nv\n## Gate\n**Result** g\n')
        check(task_brief(t, 't.md')[1:], ['**Opened:** x', '## Context  [2 lines cut: tools/kb.py --section t.md:6]',
                                          '## Do', '- d', '## Done when', 'w',
                                          '**Result (agent):** r...  [2 lines cut: tools/kb.py --section t.md:12]',
                                          '## Verifier', 'v', '## Gate', '**Result** g'], 'task brief')
    facts = os.path.join(roots()['dsport'], 'engine', 'gemrb-facts.md')
    if os.path.isfile(facts):    # the PER_ENTRY gate on the real file (read-first-ui-mix-facts-misfire)
        # the misfire was the CaseSensitive line; since art-ui-panels (c491ee4a) the window-background /
        # DSUIMix.Frame bullet is a right hit for these words (kb-selftest-ui-journal-fail)
        w, ln, _ = entry_hit(facts, 'darksun override scenarios ui mix journal window frame'.split())
        hit = _read(facts)[ln - 1] if w else ''
        check(('CaseSensitive' in hit, not w or 'window' in hit.lower()), (False, True),
              'old ui-journal-window words: no CaseSensitive line, only a window bullet')
        w, ln, _ = entry_hit(facts, 'upstream gemrb deleting button unbinds global hotkey key'.split())
        check((w >= ENTRY_SHARE, 'global hotkey' in _read(facts)[ln - 1]), (True, True), 'hotkey task: its own bullet')
    print('selftest ok' if ok else 'selftest FAILED')
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('words', nargs='*')
    ap.add_argument('--src', nargs='+', choices=SRCS, default=list(SRCS))
    ap.add_argument('-n', type=int, default=12, help='most non-pitfalls hits (default 12)')
    ap.add_argument('--tasks', action='store_true', help='also search .okf/tasks/')
    ap.add_argument('--for-task', metavar='SLUG')
    ap.add_argument('--read-first', metavar='SLUG', help="print session.py start's READ FIRST lines for a task")
    ap.add_argument('--section', metavar='PATH[:LINE]',
                    help='print the doc section holding LINE (or of the heading given as WORDS), at most %d lines'
                    % SECTION_MAX)
    ap.add_argument('--bullets', action='store_true', help='with --section PATH:LINE: just the bullet at LINE')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.section:
        print('\n'.join(section(a.section, ' '.join(a.words) or None, bullets=a.bullets)))
        return 0
    if a.read_first:
        print('\n'.join(read_first(a.read_first)) or 'no READ FIRST lines')
        return 0
    words = [w for s in a.words for w in s.split()]
    if a.for_task:
        words += task_words(a.for_task)
    if not words:
        ap.error('give search words or --for-task SLUG')
    hits, notes = search(words, a.src, a.n, a.tasks)
    print('\n'.join(render(hits, notes)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
