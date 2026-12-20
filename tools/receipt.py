"""Suite receipts (finish-suite-gate, suite-gate-targeted): `harness.py --gate <slug> [--ds2]` (or `--all [--ds2]`)
writes build/receipt-<game>.json in its checkout; `session.py finish` refuses to merge a branch that changes the game
or its tests unless each game the changed files reach (touched_games, buildstamp.path_games) has a receipt whose key matches the branch tip, that ran every required gate
scenario (tests/smoke.json, the task's verify: scenarios, and any scenario the branch added or edited), and whose
non-quarantined scenarios all pass. The full suite runs once on main's post-merge baseline.

A scenario the branch adds also needs a prove entry (build/prove.json, `harness.py --prove <name>`): FAIL on main's
built game with exactly the failures its "base_fails" names, PASS on the branch's; or `"covers_existing": "<reason>"` in the scenario (scenario-fails-without-fix).

The key hashes the git blobs of the paths in scope (build inputs as buildstamp judges them, tests/, the run tools
such as harness.py), taken from the working tree when the suite ran and from the branch tip at finish, so a later
commit that only edits .okf/, docs or workflow tools keeps the receipt valid. "game_key" hashes only the paths that
reach the receipt's own game, so a DS2-only change keeps a DS1 receipt (build-input-dependency-map); "key" (every
in-scope path) still judges a receipt written before that.

    python tools/receipt.py --selftest    throwaway commits (no checkout, no branch) through check()
    python tools/receipt.py --flaky [--days N]
                                          table of flakes from work/flaky.log (default 7 days, marks >= 5)
    python tools/receipt.py --loosened [REV]
                                          expectations removed or changed and times raised in the scenarios
                                          main...REV (default HEAD) edits; workers.py puts the list in the
                                          verifier's prompt
    python tools/receipt.py --evidence <slug>
                                          build identity, receipts, scenario reports and diff of main...HEAD, as
                                          workers.py puts them in the verifier's prompt (build/verify-evidence/)
"""
import ast
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

QUARANTINE_REL = 'tests/quarantine.json'
SMOKE_REL = 'tests/smoke.json'
FLAKY_DAYS = 7
FLAKY_THRESHOLD = 5


def load_smoke(game=None, cwd=paths.CHECKOUT, rev=None):
    """Fixed per-game smoke scenario list from tests/smoke.json (suite-gate-targeted)."""
    try:
        if rev is not None:
            raw = _git('show', f'{rev}:{SMOKE_REL}', cwd=cwd, check=False)
            data = json.loads(raw) if raw.strip() else {}
        else:
            with open(os.path.join(cwd, SMOKE_REL), encoding='utf-8') as f:
                data = json.load(f)
    except (OSError, ValueError, RuntimeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    if game is not None:
        return [s for s in (data.get(game) or []) if isinstance(s, str)]
    return data


def _smoke_for(base, rev, game, cwd):
    """Smoke set for `game` at `rev`, falling back to `base` if `rev` predates tests/smoke.json."""
    return load_smoke(game, cwd=cwd, rev=rev) or load_smoke(game, cwd=cwd, rev=base)


def load_quarantine(rev=None, cwd=paths.CHECKOUT):
    """Committed quarantine map {scenario: {since, task, why}} from tests/quarantine.json (working tree when rev
    is None, else git commit/tree `rev`). Empty dict if absent or unreadable."""
    try:
        if rev is None:
            with open(os.path.join(cwd, QUARANTINE_REL), encoding='utf-8') as f:
                data = json.load(f)
        else:
            data = json.loads(_git('show', f'{rev}:{QUARANTINE_REL}', cwd=cwd))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, RuntimeError):
        return {}


def _quarantine_for(base, rev, fork, cwd):
    """Quarantine map for merging `rev` onto `base`: rev's list if the branch edited tests/quarantine.json, else
    base's (so a quarantine added on main applies to branches forked before it, while a fix branch removing an
    entry sees its own removal)."""
    changed = _git('diff', '--name-only', fork, rev, '--', QUARANTINE_REL, cwd=cwd).strip()
    return load_quarantine(rev if changed else base, cwd)


def _git(*args, cwd=paths.CHECKOUT, env=None, check=True):
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, env=env, errors='replace')
    if check and r.returncode:
        raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def tree_rules(tree, cwd):
    """The suite scope rules (buildstamp.SCOPE_RULES: INPUTS, SUITE_ONLY, NOT_BUILD, RUN_TOOLS, DS1_ONLY, DS2_ONLY) from `tree`'s own
    tools/buildstamp.py, one AST read; a rule the tree lacks or cannot parse takes the running code's value. So a
    receipt keyed in a worktree matches at finish even when the branch, or main since the fork, changed a rule
    (receipt-key-tree-not-build, gate-lib-runner-run-tools)."""
    import buildstamp
    r = subprocess.run(['git', 'show', f'{tree}:tools/buildstamp.py'], cwd=cwd,
                       capture_output=True, text=True, errors='replace')
    return buildstamp.scope_rules(None if r.returncode else r.stdout)


def in_scope(path, modules, rules=None):
    """A path whose change asks for a suite run: a non-tools INPUTS folder (gemrb/, patches/, art/items3d/), a
    SUITE_ONLY folder (tests/), a RUN_TOOLS path, or a tools/ build input. `rules`: tree_rules() of the keyed tree;
    None uses the running code's buildstamp."""
    import buildstamp
    if rules is None:
        rules = {n: getattr(buildstamp, n) for n in buildstamp.SCOPE_RULES}
    if buildstamp.in_top(path, rules['INPUTS'], rules['SUITE_ONLY']):
        return True
    if path.startswith('tools/'):
        if path.startswith(rules['RUN_TOOLS']):
            return True
        if path.startswith(rules['NOT_BUILD']):
            return False
        return (path in modules) if path.endswith('.py') else True
    return False


def worktree_tree(cwd=paths.CHECKOUT):
    """The tree of the working tree as it is now (tracked and untracked, .gitignore honoured), through a copy of
    the index so the real one is not touched."""
    tmp = tempfile.mkdtemp(prefix='receipt-')
    try:
        idx = os.path.join(tmp, 'index')
        src = _git('rev-parse', '--git-path', 'index', cwd=cwd).strip()
        src = src if os.path.isabs(src) else os.path.join(cwd, src)
        if os.path.exists(src):
            shutil.copy(src, idx)
        env = dict(os.environ, GIT_INDEX_FILE=idx)
        _git('add', '-A', '--', '.', cwd=cwd, env=env)
        return _git('write-tree', cwd=cwd, env=env).strip()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def is_scenario(path):
    """A scenario file: it runs on its own "game" alone. In the suite (tests/scenarios/) or out of it (tests/repro/)."""
    return path.startswith(('tests/scenarios/', 'tests/repro/')) and path.endswith('.json')


def _blob_games(blobs, cwd):
    """{blob id: the "game" its scenario JSON names, None if unreadable} in one cat-file."""
    blobs = sorted(set(blobs))
    out = subprocess.run(['git', 'cat-file', '--batch'], cwd=cwd, input=''.join(b + '\n' for b in blobs).encode(),
                         capture_output=True, check=True).stdout
    games, i = {}, 0
    for b in blobs:
        nl = out.index(b'\n', i)
        size = int(out[i:nl].split()[2])
        try:
            games[b] = json.loads(out[nl + 1:nl + 1 + size]).get('game', 'ds1')
        except (ValueError, AttributeError):
            games[b] = None
        i = nl + 1 + size + 1
    return games


def key(tree, cwd=paths.CHECKOUT, modules=None, game=None):
    """sha256 over 'mode sha path' of every in-scope blob of `tree` (a tree or commit id). The tools modules and
    scope rules (tree_rules) are those of `tree` itself, so a receipt written in a worktree and checked at finish on
    the branch tip scope the same files (receipt-new-module-scope, receipt-key-tree-not-build,
    gate-lib-runner-run-tools). game: only the paths that reach that game (buildstamp.path_games; a scenario its own)."""
    rows = _key_rows(tree, cwd, modules, game)
    return hashlib.sha256(''.join(f'{m} {s} {p}\n' for m, s, p in rows).encode()).hexdigest()


def _key_rows(tree, cwd=paths.CHECKOUT, modules=None, game=None):
    """[(mode, sha, path)] of the in-scope blobs of `tree` that key() hashes."""
    import buildstamp
    gmods = buildstamp.game_modules(tree, cwd)
    modules = set().union(*gmods.values()) if modules is None else modules
    rules = tree_rules(tree, cwd)
    rows = []
    for line in _git('ls-tree', '-r', '--full-tree', tree, cwd=cwd).splitlines():
        meta, path = line.split('\t', 1)
        if in_scope(path, modules, rules) and (game is None or game in buildstamp.path_games(path, gmods, rules)):
            mode, _, sha = meta.split()
            rows.append((mode, sha, path))
    if game is not None:
        own = _blob_games([sha for _, sha, path in rows if is_scenario(path)], cwd)
        rows = [r for r in rows if not is_scenario(r[2]) or own[r[1]] in (game, None)]
    return rows


def is_current(r, rev, game, cwd, keys=None):
    """Receipt `r` of `game` was written on the sources of `rev`. keys: a dict that keeps the keys between calls."""
    keys = {} if keys is None else keys
    g = game if r.get('game_key') else None          # none: written before the keys were per game
    if g not in keys:
        keys[g] = key(rev, cwd, game=g)
    return r.get('game_key' if g else 'key') == keys[g]


def main_only_since(r, rev, game, base, cwd):
    """The in-scope files of `game` that differ between receipt `r`'s commit and `rev`, when every one of them is now
    main's (`base`) copy, so the difference came in by merging main and main's own baseline covers it; None when the
    receipt was not written on its committed `head`, or the branch changed one of them since (adjust-not-refuse,
    2026-12-19: merging main to resolve a conflict made both suite receipts stale, two suites for nothing)."""
    head, g = r.get('head'), game if r.get('game_key') else None
    if not head or key(head, cwd, game=g) != r.get('game_key' if g else 'key'):
        return None
    was = {p: s for _, s, p in _key_rows(head, cwd, game=g)}
    now = {p: s for _, s, p in _key_rows(rev, cwd, game=g)}
    changed = sorted(p for p in set(was) | set(now) if was.get(p) != now.get(p))
    if not changed:
        return None
    for p in changed:
        main_sha = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', f'{base}:{p}'], cwd=cwd,
                                  capture_output=True, text=True).stdout.strip() or None
        if now.get(p) != main_sha:
            return None
    return changed


def receipt_file(game, out=paths.OUT):
    return os.path.join(out, f'receipt-{game}.json')


def write(game, results, flaky, summary, scope='all', ran=None, flaky_why=None):
    """harness.py --gate / --all: results {scenario: True/False on its first run}; flaky_why {scenario: the
    flaky.log tag of its first run's end, lowmem.flaky_tag}."""
    tree = worktree_tree()
    data = {'game': game, 'scope': scope, 'key': key(tree), 'game_key': key(tree, game=game), 'at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'head': _git('rev-parse', 'HEAD').strip(), 'summary': summary.strip(),
            'ran': sorted(ran) if ran is not None else sorted(results),
            'results': {n: 'PASS' if ok else 'FAIL' for n, ok in sorted(results.items())},
            'flaky': sorted(flaky), 'failed': sorted(n for n, ok in results.items() if not ok and n not in flaky)}
    why = {n: t for n, t in (flaky_why or {}).items() if n in flaky and t}
    if why:
        data['flaky_why'] = why
    os.makedirs(paths.OUT, exist_ok=True)
    with open(receipt_file(game), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    return data


def prove_file(out=paths.OUT):
    return os.path.join(out, 'prove.json')


def load_proves(out=paths.OUT):
    try:
        return json.load(open(prove_file(out), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


# What a proof is bound to besides its scenario's blob and game (prove-build-identity): {part: what a change to it means}
PROVE_PARTS = {'driver': 'the test driver (harness.py, DSHarness*.py or another run tool)',
               'fixtures': 'a test file scenarios share (tests/ outside the scenarios)',
               'sources': 'a source the game is built from'}


def prove_part(path, rules):
    """The PROVE_PARTS part an in-scope path belongs to, or None: another scenario and the gate's own lists
    (smoke, quarantine) say nothing about this one's proof."""
    if path.startswith('tests/'):
        own = path.startswith(('tests/scenarios/', 'tests/repro/')) or path in (SMOKE_REL, QUARANTINE_REL)
        return None if own else 'fixtures'
    if path.startswith('gemrb/GUIScripts/darksun/DSHarness') or path.startswith(rules['RUN_TOOLS']):
        return 'driver'
    return 'sources'


def prove_ids(tree, cwd=paths.CHECKOUT):
    """{part: sha256 of its blobs} of `tree` for each PROVE_PARTS part, over the files and scope rules of key()."""
    import buildstamp
    modules, rules = buildstamp.build_modules(tree=tree, cwd=cwd), tree_rules(tree, cwd)
    hs = {part: hashlib.sha256() for part in PROVE_PARTS}
    for line in _git('ls-tree', '-r', '--full-tree', tree, cwd=cwd).splitlines():
        meta, path = line.split('\t', 1)
        part = prove_part(path, rules) if in_scope(path, modules, rules) else None
        if part:
            mode, _, sha = meta.split()
            hs[part].update(f'{mode} {sha} {path}\n'.encode())
    return {part: h.hexdigest() for part, h in hs.items()}


def build_id(game, out=paths.OUT):
    """A short id of the built `game` in `out`, from its build stamp: the sources of both stages and the GemRB it
    was built for. Not its commit, nor the GUIScripts (the harness syncs those before each run), so a rebuild from
    the same sources keeps the id. None without a stamp (no finished build)."""
    import buildstamp
    lay = {'ds1': paths.DS1, 'ds2': paths.DS2}[game]
    b = buildstamp._read(os.path.join(out, os.path.relpath(lay.stamp_b, paths.OUT)))
    if not b:
        return None
    a = b.get('a') or {}

    def files(stamp):
        return {p: v for p, v in (stamp.get('files') or {}).items() if not p.startswith(buildstamp.GUI_PREFIX)}
    return buildstamp.stamp_id([game, files(b), files(a), os.path.normcase(b.get('gemrb') or ''), a.get('demo')])


def prove_stale(p, game, ids, built):
    """Why prove entry `p` does not hold for a scenario of `game` on a tree with prove_ids `ids` and a built game
    `built` (build_id); None when it does."""
    if not all(p.get(k) for k in ('game', 'ids', 'build', 'main_build')):
        return 'does not say which build and test driver it ran (written by an older harness.py)'
    if p['game'] != game:
        return f'is of the {p["game"]} game, the scenario is a {game} one'
    changed = [what for part, what in PROVE_PARTS.items() if p['ids'].get(part) != ids[part]]
    if changed:
        return f'is stale ({"; ".join(changed)} changed since)'
    if p['build'] != built:
        return f'is stale (it ran build {p["build"]}, the {game} game here is {built or "not built"})'
    return None


def write_prove(name, entry, out=paths.OUT):
    """harness.py --prove: record {blob, game, ids, build, main_build, base, head, ...} for scenario `name` in
    build/prove.json."""
    data = load_proves(out)
    data[name] = dict(entry, at=time.strftime('%Y-%m-%d %H:%M:%S'))
    os.makedirs(out, exist_ok=True)
    with open(prove_file(out), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, sort_keys=True)


# Report text every failure of its kind has: a "base_fails" key found in one of these would accept any failure
BARE_FAILURES = ('expect FAIL ', 'FAIL   {"step": 0, "msg": "', 'ERROR  {"where": "harness", "msg": "', 'UNTIL timeout: ',
                 'DIALOG_UNKNOWN {"dlg": "', 'FAIL id table clash: ', 'end: ')


def failure_lines(text, sc):
    """Why the run behind a harness.py report failed: its failing lines, the same form for both runners (`expect FAIL
    <label>`, `FAIL   {...}`, `ERROR  {...}`, `UNTIL timeout: <condition>`, `end: <how it ended early>`). Returns
    (lines, None), or (None, why) when the run says nothing about the scenario (no report, the lib runner could not
    run it, a crash the machine's low memory explains)."""
    import lowmem
    lines = text.splitlines()
    head = next((l for l in lines if l.startswith('scenario ')), None)
    if head is None:
        return None, 'no report (harness.py itself failed)'
    status = head.split(': ', 1)[-1].split(' ', 1)[0]
    if status == 'SKIP' or 'missing from runner output' in head:
        return None, f'the lib runner did not run it: {head}'
    if lowmem.TAG in head:
        return None, f'crash on low memory: {head}'
    out, steps_failed, mismatch, xfail = [], False, False, sc.get('expect_fail')
    for l in lines:
        if l.startswith(('log: ', 'python traceback:')):   # log excerpts follow, no failing lines
            break
        if l.startswith('until TIMEOUT '):   # lib runner: "until TIMEOUT ticks=<n> <condition>"
            out.append('UNTIL timeout: ' + l.split(' ', 3)[-1])
        elif l.startswith(('FAIL   ', 'ERROR  ', 'DIALOG_UNKNOWN ')):
            steps_failed = True
            if not (xfail and re.search(xfail, _fail_msg(l))):
                out.append(l)
        elif l.startswith(('expect FAIL ', 'UNTIL timeout: ', 'FAIL id table clash: ', 'error ')):
            out.append(l)
        elif l.startswith('crash '):
            out.append('end: ' + l)
    for l in lines:
        if re.match(r'\d+ choice\(s\) where the DT trace variable did not match', l):
            mismatch = True
            if not sc.get('expect_trace_mismatch'):
                out.append(l)
    if xfail and not steps_failed:
        out.append('expect_fail: no step failed')
    if sc.get('expect_trace_mismatch') and not mismatch:
        out.append('expect_trace_mismatch: every choice matched its trace')
    end = re.search(r', end: (.*)', head)
    if end and end.group(1) != 'steps done':
        out.append('end: ' + end.group(1))
    if status == 'CRASH' and not any(l.startswith('end: ') for l in out):
        out.append('end: crash')
    return list(dict.fromkeys(out)), None


def _fail_msg(line):
    """The "msg" of a report's FAIL/ERROR line (the whole line when its JSON was cut short)."""
    try:
        return json.loads(line.split(None, 1)[1]).get('msg', '')
    except (ValueError, IndexError, AttributeError):
        return line


def check_base_fails(sc, failures):
    """Problems (a list, empty = proven) with how a scenario failed on main's game. The scenario's "base_fails" maps
    part of each expected failing line (plain text, case-sensitive) to the reason main fails it. Every key must be in
    some failing line and every failing line must hold some key, so a broken setup, a timeout or a crash on the way
    to the intended assertion does not count as the proof."""
    want = sc.get('base_fails')
    if not want:
        return ['no "base_fails": {"<text of the failing line>": "<why main fails it>"} in the scenario']
    if not isinstance(want, dict):
        return ['"base_fails" must be an object {"<text of the failing line>": "<why main fails it>"}']
    problems = []
    for k, why in want.items():
        if not (isinstance(why, str) and why.strip()):
            problems.append(f'"base_fails" {k!r} gives no reason')
        if not k.strip() or any(k.strip() in b for b in BARE_FAILURES):
            problems.append(f'"base_fails" {k!r} names no assertion (it would accept any failure of that kind)')
        elif not any(k in l for l in failures):
            problems.append(f'"base_fails" {k!r} did not fail on main\'s game')
    problems += [f'unexpected failure on main\'s game: {l}' for l in failures if not any(k in l for k in want)]
    return problems if failures else problems + ['the report names no failing line']


def added_scenarios(base, rev, cwd=paths.MAIN):
    """tests/scenarios/*.json files the diff base...rev adds."""
    out = _git('diff', '--name-only', '--diff-filter=A', f'{base}...{rev}', '--', 'tests/scenarios', cwd=cwd)
    return [f for f in out.split() if f.endswith('.json') and f.count('/') == 2]


def changed_scenarios(base, rev, cwd=paths.MAIN):
    """tests/scenarios/*.json files the diff base...rev adds or modifies."""
    out = _git('diff', '--name-only', '--diff-filter=AM', f'{base}...{rev}', '--', 'tests/scenarios', cwd=cwd)
    return [f for f in out.split() if f.endswith('.json') and f.count('/') == 2]


# scenario-assertion-diff: what a branch took away from the scenarios main already has, for the verifier.
STEP_LISTS = ('menu_steps', 'steps', 'return_steps')
# Step kinds that fail the scenario by themselves when the game does not reach the state they name. The selftest
# compares them with the kinds DSHarness.py emits an expectation for (_harness_expect_kinds).
EXPECT_KINDS = {'expect', 'until', 'dialog', 'view', 'combat', 'log', 'no_log', 'journal', 'shot_pixels', 'no_reply',
                'continue_shown', 'store'}
NEGATIVE_KEYS = ('expect_fail', 'expect_trace_mismatch')   # they turn a failing run into a pass
# Step keys that give the game more time, with DSHarness.py's default per step kind (ms). Any other unset key counts
# as 0: a wrong guess then flags a line too many, never one too few.
STEP_TIMES = {'timeout': {'until': 10000, 'dialog': 10000, 'talk': 8000, 'view': 3000}, 'aim_timeout': {'click': 5000},
              'time': {'do': 500, 'py': 800, 'press': 1000, 'key': 1000, 'type': 1500, 'move': 3000},
              'retry': {}, 'wait': {}}
MENU_TIMES = dict(STEP_TIMES, time={'py': 600, 'press': 300, 'key': 1000, 'type': 300})   # menu_steps, return_steps
SCENARIO_TIMEOUT = 120   # s, DSHarness.py's default for the scenario's own "timeout"


def _step_kind(step):
    return next(iter(step), '')


def _step_key(step):
    """The step without its label and times: equal keys are the same step, whatever it is called or given. Every
    `wait` has the same key, so waits pair by their place between the other steps."""
    if _step_kind(step) == 'wait':
        return 'wait'
    return json.dumps({k: v for k, v in step.items() if k != 'label' and k not in STEP_TIMES}, sort_keys=True)


def _py_checks(step):
    """The asserts and guarded raises in a py step's code, as normalised source."""
    if _step_kind(step) != 'py':
        return []
    code = step['py'] if isinstance(step['py'], str) else '\n'.join(map(str, step['py']))
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return [ln.strip() for ln in code.splitlines() if re.search(r'\b(assert|raise)\b', ln)]
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            out.append('assert ' + ast.unparse(node.test))   # without its message, as steps go without their label
            continue
        blocks = [getattr(node, part, None) for part in ('body', 'orelse', 'finalbody')]
        raises = [n for block in blocks if isinstance(block, list) for n in block if isinstance(n, ast.Raise)]
        if raises and isinstance(node, (ast.Module, ast.FunctionDef)):
            out += [ast.unparse(n) for n in raises]
        elif raises:
            out.append(ast.unparse(node))   # with its condition: a narrower `if` is a changed check
    return out


def _closest(text, others):
    """Index of the most similar of `others` (None: none is at least 60% alike)."""
    best = max(((difflib.SequenceMatcher(None, text, o, autojunk=False).ratio(), -i) for i, o in enumerate(others)),
               default=(0, 0))
    return -best[1] if best[0] >= 0.6 else None


def _pair_steps(old, new):
    """{old index: new index} of the steps that are the same one: in sequence, then moved, then edited (same kind,
    and the same label or similar content; an expect made an until is an edit)."""
    ok, nk = [_step_key(s) for s in old], [_step_key(s) for s in new]
    pairs = {}
    for a, b, n in difflib.SequenceMatcher(None, ok, nk, autojunk=False).get_matching_blocks():
        pairs.update((a + i, b + i) for i in range(n))

    def group(step):
        return 'expect' if _step_kind(step) == 'until' else _step_kind(step)

    def similar(i, free):
        near = [j for j in free if group(new[j]) == group(old[i])]
        k = _closest(ok[i], [nk[j] for j in near])
        return None if k is None else near[k]
    for match in (lambda i, free: next((j for j in free if nk[j] == ok[i]), None),
                  lambda i, free: next((j for j in free if group(new[j]) == group(old[i])
                                        and old[i].get('label') and new[j].get('label') == old[i]['label']), None),
                  similar):
        for i in range(len(old)):
            if i in pairs or ok[i] == 'wait':
                continue
            used = set(pairs.values())
            j = match(i, [j for j in range(len(new)) if j not in used and nk[j] != 'wait'])
            if j is not None:
                pairs[i] = j
    return pairs


def _short(value, limit=300):
    text = value if isinstance(value, str) else json.dumps(value)
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[:limit] + '...'


def scenario_loosened(old, new):
    """What scenario `new` expects less of, or waits longer for, than its earlier version `old`: one line each. It
    lists candidates and judges nothing: a changed expectation may well be stricter. Not seen: an expectation that
    only moved, and a setup change that makes one trivially true."""
    out = []

    def longer(what, key, a, b, default, unit):
        was, now = default if a is None else a, default if b is None else b
        if now > was:
            show = lambda v: f'{default} (default)' if v is None else str(v)
            out.append(f'increased: {what} {key} {show(a)} -> {show(b)} {unit}')
    longer('scenario', 'timeout', old.get('timeout'), new.get('timeout'), SCENARIO_TIMEOUT, 's')
    for k in NEGATIVE_KEYS:
        if old.get(k) != new.get(k):
            out.append(f'changed: {k} {_short(old.get(k))} -> {_short(new.get(k))}')
    lost, gained = [], []
    for name in STEP_LISTS:
        olds, news = old.get(name) or [], new.get(name) or []
        pairs = _pair_steps(olds, news)
        for i, step in enumerate(olds):
            j, kind = pairs.get(i), _step_kind(step)
            if j is None:
                if kind in EXPECT_KINDS:
                    out.append(f'removed: {name}[{i}] {_short(step)}')
                continue
            if kind in EXPECT_KINDS and _step_key(step) != _step_key(news[j]):
                out.append(f'changed: {name}[{i}] {_short(step)} -> [{j}] {_short(news[j])}')
            for key, defaults in (STEP_TIMES if name == 'steps' else MENU_TIMES).items():
                if key in step or key in news[j]:
                    longer(f'{name}[{j}] {_short(_step_key(news[j]), 120)}', key, step.get(key), news[j].get(key),
                           defaults.get(kind, 0), 'ms')
        kept = set(pairs.values())
        for j, step in enumerate(news):
            if _step_kind(step) != 'wait' or j in kept:
                continue
            after = next((n for n in range(j + 1, len(news)) if _step_kind(news[n]) != 'wait'), None)
            if after in kept and (_step_kind(news[after]) in EXPECT_KINDS or _py_checks(news[after])):
                out.append(f'increased: {name}[{j}] new wait {step["wait"]} ms before the existing [{after}] '
                           f'{_short(news[after], 120)}')
        lost += [(f'{name}[{i}]', c) for i, s in enumerate(olds) for c in _py_checks(s)]
        gained += [c for s in news for c in _py_checks(s)]
    left = []
    for where, c in lost:
        if c in gained:
            gained.remove(c)
        else:
            left.append((where, c))
    for where, c in left:
        k = _closest(c, gained)
        out.append(f'removed: {where} py {_short(c)}' if k is None else
                   f'changed: {where} py {_short(c)} -> {_short(gained.pop(k))}')
    return out


def loosened(base, rev, cwd=paths.MAIN):
    """scenario_loosened over every scenario file (any folder under tests/scenarios/) the diff base...rev modifies,
    renames or deletes, each line headed by its path."""
    fork = _git('merge-base', base, rev, cwd=cwd).strip()
    fields = iter(_git('diff', '--name-status', '-z', '-M', fork, rev, '--', 'tests/scenarios', cwd=cwd).split('\0'))
    out = []
    for status in fields:
        if not status:
            continue
        src = dst = next(fields)
        if status[0] in 'RC':
            dst = next(fields)
        if status[0] in 'AC' or not src.endswith('.json'):
            continue
        if status[0] == 'D':
            out.append(f'{src}: removed: the whole scenario')
            continue
        if src != dst:
            out.append(f'{dst}: renamed from {src} (--all runs only the files directly in tests/scenarios/)')
        try:
            lines = scenario_loosened(json.loads(_git('show', f'{fork}:{src}', cwd=cwd)),
                                      json.loads(_git('show', f'{rev}:{dst}', cwd=cwd)))
        except Exception as e:   # an odd scenario must not hide the others, nor pass as clean
            lines = [f'not compared, read its diff by hand: {type(e).__name__}: {e}']
        out += [f'{dst}: {ln}' for ln in lines]
    return out


def gate_scenarios(base, rev, slug, game, cwd=paths.MAIN):
    """Scenarios required in the gate receipt for `game` when merging `rev` onto `base`:
    tests/smoke.json for `game` + the task's verify: scenarios of `game` + any tests/scenarios/*.json added or
    modified by the branch for `game`."""
    want = set(_smoke_for(base, rev, game, cwd))
    try:
        text = _git('show', f'{rev}:.okf/tasks/{slug}.md', cwd=cwd)
    except RuntimeError:
        text = ''
    verify, _ = task_verify(text)
    for n in verify:
        p = f'tests/scenarios/{n}.json'
        if _scenario_game(rev, p, cwd) == game:
            want.add(n)
    for p in changed_scenarios(base, rev, cwd):
        if _scenario_game(rev, p, cwd) == game:
            want.add(os.path.splitext(os.path.basename(p))[0])
    return sorted(want)


def gate_scenarios_worktree(slug, game, cwd=paths.CHECKOUT):
    """Scenarios `harness.py --gate <slug>` runs in a worktree for `game`: smoke set + task verify: + any
    tests/scenarios/*.json added or modified relative to main (committed or uncommitted)."""
    want = set(load_smoke(game, cwd=cwd))
    def file_game(rel):
        try:
            with open(os.path.join(cwd, rel), encoding='utf-8') as f:
                return json.load(f).get('game', 'ds1')
        except (OSError, ValueError, AttributeError):
            return None
    if slug:
        tpath = os.path.join(cwd, '.okf', 'tasks', f'{slug}.md')
        if os.path.exists(tpath):
            with open(tpath, encoding='utf-8') as f:
                verify, _ = task_verify(f.read())
            for n in verify:
                if file_game(f'tests/scenarios/{n}.json') == game:
                    want.add(n)
    changed = set(_git('diff', '--name-only', '--diff-filter=AM', 'main', '--', 'tests/scenarios',
                       cwd=cwd, check=False).split())
    changed |= set(_git('ls-files', '--others', '--exclude-standard', '--', 'tests/scenarios',
                        cwd=cwd, check=False).split())
    for p in changed:
        if p.endswith('.json') and p.count('/') == 2 and file_game(p) == game:
            want.add(os.path.splitext(os.path.basename(p))[0])
    return sorted(want)


def check_proves(base, rev, out, cwd=paths.MAIN):
    """scenario-fails-without-fix: every scenario the branch adds fails on main's game and passes on the branch's
    (`harness.py --prove <name>`), unless the scenario says `"covers_existing": "<reason>"`. prove-expected-failure:
    the failures on main's game must be the ones its "base_fails" names (check_base_fails). prove-build-identity: the
    entry must be of this scenario, game, test driver, test files, sources and built game (prove_stale). Main's
    build is recorded but not compared: main moves on with every merge."""
    problems, notes, proves, ids = [], [], load_proves(out), None
    for path in added_scenarios(base, rev, cwd):
        name = os.path.splitext(os.path.basename(path))[0]
        run = (f'run `tools/harness.py --prove {name}` in the worktree (after its build), or, for a scenario of '
               f'behaviour that already worked, add `"covers_existing": "<reason>"` to it')
        try:
            sc = json.loads(_git('show', f'{rev}:{path}', cwd=cwd))
        except (RuntimeError, ValueError) as e:
            problems.append(f'new scenario {name}: unreadable ({e})')
            continue
        if isinstance(sc, dict) and sc.get('covers_existing'):
            notes.append(f'new scenario {name} covers existing behaviour: {sc["covers_existing"]}')
            continue
        p = proves.get(name)
        game = (sc.get('game') if isinstance(sc, dict) else None) or 'ds1'
        if p and ids is None:
            ids = prove_ids(rev, cwd)
        if not p:
            problems.append(f'new scenario {name} has no prove entry ({prove_file(out)}): {run}')
        elif p.get('blob') != _git('rev-parse', f'{rev}:{path}', cwd=cwd).strip():
            problems.append(f'new scenario {name}: its prove entry of {p.get("at")} is stale (the scenario '
                            f'changed since): {run}')
        elif (why := prove_stale(p, game, ids, build_id(game, out))):
            problems.append(f'new scenario {name}: its prove entry of {p.get("at")} {why}: {run}')
        elif p.get('base') != 'FAIL':
            problems.append(f'new scenario {name} passes on main\'s game (without this branch), so it proves '
                            f'nothing: make it test the change, or {run.split(", or, ")[1]}')
        elif p.get('head') != 'PASS':
            problems.append(f'new scenario {name} fails on this branch\'s game in its prove run: fix, then {run}')
        elif not isinstance(p.get('failures'), list):
            problems.append(f'new scenario {name}: its prove entry does not say why main\'s game failed (written by an '
                            f'older harness.py): merge main into the branch, then {run}')
        else:
            problems += [f'new scenario {name}, wrong failure on main\'s game: {x} (see "base_fails" in '
                         f'.okf/testing/scenario-format.md), then {run}' for x in check_base_fails(sc, p['failures'])]
    return problems, notes


def task_verify(text):
    """(verify list, verify_none reason or None) from a task file's text: `verify: [a, b]` (or a `- a` block)."""
    m = re.search(r'^verify:[ \t]*\[(.*?)\][ \t]*$', text, re.M)
    if m:
        names = [s.strip().strip('\'"') for s in m.group(1).split(',')]
    else:
        m = re.search(r'^verify:[ \t]*\n((?:[ \t]*-[ \t]*\S.*\n?)+)', text, re.M)
        names = [l.strip()[1:].strip().strip('\'"') for l in m.group(1).splitlines()] if m else []
    none = re.search(r'^verify_none:[ \t]*(\S.*)$', text, re.M)
    return [n for n in names if n], (none.group(1).strip() if none else None)


def task_neutral(text):
    """(paths, reason or None) of a task file's `output_neutral: [tools/a.py, ...]` and `output_neutral_why: <reason>`
    (gate-output-neutral): build modules the branch changes in a way that cannot alter any game's output (a code path
    that is off by default, logging, a new option), so they ask for no gate receipt."""
    m = re.search(r'^output_neutral:[ \t]*\[(.*?)\][ \t]*$', text, re.M)
    names = [s.strip().strip('\'"') for s in m.group(1).split(',')] if m else []
    why = re.search(r'^output_neutral_why:[ \t]*(\S.*)$', text, re.M)
    return [n for n in names if n], (why.group(1).strip().strip('\'"') if why else None)


def neutral_paths(rev, slug, cwd):
    """(paths the gate may leave out, problems) of task `slug`'s output_neutral declaration at `rev`. Only tools/*.py
    modules qualify: never a run tool (it changes how the games are tested), game data, GUIScripts or a test. A
    declaration without output_neutral_why frees nothing."""
    import buildstamp
    if not slug:
        return set(), []
    try:
        text = _git('show', f'{rev}:.okf/tasks/{slug}.md', cwd=cwd)
    except RuntimeError:
        return set(), []
    names, why = task_neutral(text)
    if not names:
        return set(), []
    if not why:
        return set(), [f'task {slug} has `output_neutral:` but no `output_neutral_why: <why the output cannot change>`: '
                       f'add it and commit, or drop the declaration']
    run_tools = tree_rules(rev, cwd)['RUN_TOOLS']
    ok, problems = set(), []
    for n in names:
        if n.startswith('tools/') and n.endswith('.py') and not n.startswith(run_tools):
            ok.add(n)
        else:
            problems.append(f'output_neutral: {n} cannot be declared output-neutral (only tools/*.py build modules, '
                            f'never a run tool, game data or a test): drop it from the list and gate the game')
    return ok, problems


def neutral_note(slug, freed, paths_, why):
    """The note check() gives when a declaration spared games a receipt; finish logs it to work/neutral.log."""
    return (f'output-neutral: no {", ".join(freed)} receipt needed for {", ".join(sorted(paths_))} ({why}); '
            f'main\'s post-merge build and baseline check it')


def _scenario_game(rev, path, cwd):
    try:
        return json.loads(_git('show', f'{rev}:{path}', cwd=cwd)).get('game', 'ds1')
    except (RuntimeError, ValueError, AttributeError):
        return None


def touched_games(base, rev, games, cwd=paths.MAIN, neutral=()):
    """Which of `games` (names) the diff base...rev asks a receipt for: those each in-scope path reaches. A scenario
    file (tests/scenarios/ or the out-of-suite tests/repro/) reaches its own game, a build input the games proven to
    read it (buildstamp.path_games), any other in-scope path all of them. Empty: a docs/tasks/workflow-only branch.
    Judged with the modules and scope rules of both sides: a module or run tool the branch adds or drops, or a folder
    it adds to INPUTS, asks for a receipt (gate-lib-runner-run-tools), and a rule it narrows does not free its own
    changes. Renames count as a delete plus an add, so a file moved out of scope still counts. `neutral`: paths the
    task declared output-neutral (neutral_paths), left out."""
    import buildstamp
    fork = _git('merge-base', base, rev, cwd=cwd).strip()
    files = [f for f in _git('diff', '--name-only', '--no-renames', fork, rev, cwd=cwd).splitlines() if f not in neutral]
    sides = []
    for tree in (base, fork, rev):
        gmods = buildstamp.game_modules(_git('rev-parse', tree, cwd=cwd).strip(), cwd)
        sides.append((gmods, set().union(*gmods.values()), tree_rules(tree, cwd)))
    hit = set()
    for f in files:
        scoped = [(gmods, rules) for gmods, modules, rules in sides if in_scope(f, modules, rules)]
        if not scoped:
            continue
        if is_scenario(f):
            own = {_scenario_game(r, f, cwd) for r in (fork, rev) if _git('ls-tree', r, '--', f, cwd=cwd)}
            hit |= set(games) if None in own else own
            continue
        for gmods, rules in scoped:
            hit |= set(buildstamp.path_games(f, gmods, rules))
    return [g for g in games if g in hit]


def fork_baseline(history, fork, cwd=paths.MAIN):
    """The newest baseline of `history` (oldest first, each with the main `head` it ran on) whose head is an
    ancestor of `fork` (the branch's merge base): main's baseline as the branch last saw it. None if unknown."""
    for b in reversed(history or []):
        h = b.get('head')
        if h and subprocess.run(['git', 'merge-base', '--is-ancestor', h, fork], cwd=cwd,
                                capture_output=True).returncode == 0:
            return b
    return None


def behind_in_scope(base, rev, cwd, modules):
    """In-scope files main (`base`) changed since the branch `rev` forked from it: why a branch that has not
    merged main can fail what main's current baseline passes (suite-gate-behind-main-pilot-verify)."""
    fork = _git('merge-base', base, rev, cwd=cwd).strip()
    return [f for f in _git('diff', '--name-only', fork, base, cwd=cwd).split() if in_scope(f, modules)]


def out_of_suite(rev, name, cwd):
    """The path of scenario `name` at `rev` when `--all` does not run it (tests/scenarios/<sub>/ such as pilot/,
    or tests/repro/), so no receipt can hold it; None otherwise."""
    for p in _git('ls-tree', '-r', '--name-only', rev, '--', 'tests/', cwd=cwd).split():
        if p.endswith('/' + name + '.json') and not (p.startswith('tests/scenarios/') and p.count('/') == 2):
            return p
    return None


def main_baseline(game, main_out=None):
    """Main's latest complete baseline of `game` (the main checkout's build/baseline[-<game>].complete.json, written
    by mainbuild after a full `--all` run), or None."""
    name = 'baseline.complete.json' if game == 'ds1' else f'baseline-{game}.complete.json'
    try:
        return json.load(open(os.path.join(main_out or os.path.join(paths.MAIN, 'build'), name), encoding='utf-8'))
    except (OSError, ValueError):
        return None


def main_fails(base, rev, slug, game, failed, cwd=paths.MAIN, baseline=None, main_out=None):
    """gate-excuse-main-failures: {scenario: 'MAIN-FAIL ...' line} for the gate failures `failed` of `game` that main's
    latest complete baseline also fails (its `failed` or `flaky` list), so they are main's failure (its own
    baseline-regression task), not the branch's. Strict where it matters: a scenario the branch's diff base...rev adds
    or changes, or one named in the task's `verify:`, is never excused, nor one main's baseline passes. A baseline
    older than an in-scope change of main (`base`) says so: the excuse is from that baseline, not proven for HEAD."""
    b = baseline if baseline is not None else main_baseline(game, main_out)
    if not b or not failed:
        return {}
    bad = set(b.get('failed') or []) | set(b.get('flaky') or [])
    own = {os.path.basename(p)[:-len('.json')] for p in changed_scenarios(base, rev, cwd)}
    try:
        own |= set(task_verify(_git('show', f'{rev}:.okf/tasks/{slug}.md', cwd=cwd))[0])
    except RuntimeError:
        pass
    hits = [n for n in failed if n in bad and n not in own]
    if not hits:
        return {}
    head, age = b.get('head') or '', ''
    try:
        if not head:
            age = '; the baseline names no main commit, not proven for main\'s HEAD'
        elif _git('rev-parse', base, cwd=cwd).strip() != head:
            import buildstamp
            changed = [f for f in _git('diff', '--name-only', head, base, cwd=cwd).split()
                       if in_scope(f, buildstamp.build_modules())]
            if changed:
                age = (f'; the baseline is older than main\'s HEAD build input change ({len(changed)} file(s), e.g. '
                       f'{changed[0]}): the excuse is from that baseline, not proven for HEAD')
    except RuntimeError:
        age = f'; baseline commit {head[:8]} unknown here, not proven for main\'s HEAD'
    return {n: f'MAIN-FAIL {n}: main\'s baseline of {b.get("at")} ({game}, main {head[:8] or "?"}) fails it too, '
               f'left to its baseline-regression task{age}' for n in hits}


def check(base, rev, slug, out, games, baselines=None, cwd=paths.MAIN, harness_cmd=None, history=None, main_out=None):
    """Problems (empty: may merge) and notes for merging `rev` onto `base` (suite-gate-targeted). `out`: the
    worktree's build/ holding the receipts; `games`: names main keeps built. Every required gate scenario (smoke set,
    task verify:, branch-changed scenarios) must be present in the receipt, and every non-quarantined scenario in the
    receipt must pass. `baselines` and `history` are ignored (kept in signature for compatibility): the full suite runs
    once on main's post-merge baseline."""
    harness_cmd = harness_cmd or (lambda g: f'tools/harness.py --gate {slug}' + ('' if g == 'ds1' else ' --' + g))
    neutral, problems = neutral_paths(rev, slug, cwd)
    need = touched_games(base, rev, games, cwd, neutral)
    notes = []
    if neutral:
        freed = [g for g in touched_games(base, rev, games, cwd) if g not in need]
        if freed:
            notes.append(neutral_note(slug, freed, neutral, task_neutral(_git('show', f'{rev}:.okf/tasks/{slug}.md',
                                                                               cwd=cwd))[1]))
    if not need:
        return problems, notes + ['no suite receipt needed: the branch changes no build input, test or run tool'
                                  + (' besides its output-neutral modules' if neutral else '')]
    results, keys = {}, {}
    free = [g for g in games if g not in need]
    if free:
        notes.append(f'no {", ".join(free)} receipt needed: no changed file reaches that game')
    fork = _git('merge-base', base, rev, cwd=cwd).strip()
    quar = _quarantine_for(base, rev, fork, cwd)
    for g in need:
        run = f'run `{harness_cmd(g)}` in the worktree (after its build), commit, then finish again'
        try:
            r = json.load(open(receipt_file(g, out), encoding='utf-8'))
        except (OSError, ValueError):
            problems.append(f'{g}: no suite receipt ({receipt_file(g, out)}): {run}')
            continue
        merged = None if is_current(r, rev, g, cwd, keys) else main_only_since(r, rev, g, base, cwd)
        if merged:
            notes.append(f'{g}: the suite receipt of {r.get("at")} predates {len(merged)} file(s) merged from main '
                         f'({", ".join(merged[:5])}{", ..." if len(merged) > 5 else ""}): kept, main\'s baseline covers them')
        elif not is_current(r, rev, g, cwd, keys):
            problems.append(f'{g}: the suite receipt of {r.get("at")} is stale (the game, tests or harness changed '
                            f'since): {run}')
            continue
        res = r.get('results', {})
        req = gate_scenarios(base, rev, slug, g, cwd)
        missing = [n for n in req if n not in res]
        if missing:
            problems.append(f'{g}: gate receipt is missing scenario(s): {", ".join(missing)}: {run}')
        q_failed = [n for n in r.get('failed', []) if n in quar]
        non_q_failed = [n for n in r.get('failed', []) if n not in quar]
        if q_failed:
            notes.append(f'{g}: quarantined failure(s) (ignored by gate): {", ".join(q_failed)}')
        excused = main_fails(base, rev, slug, g, non_q_failed, cwd, main_out=main_out)
        notes += list(excused.values())
        non_q_failed = [n for n in non_q_failed if n not in excused]
        if non_q_failed:
            problems.append(f'{g}: failing in gate receipt: {", ".join(non_q_failed)} (fix them, then {run})')
        q_flaky = [n for n in r.get('flaky', []) if n in quar]
        non_q_flaky = [n for n in r.get('flaky', []) if n not in quar]
        if q_flaky:
            notes.append(f'{g}: quarantined flaky (ignored by gate): {", ".join(q_flaky)}')
        if non_q_flaky:
            notes.append(f'{g}: flaky (passed only on rerun): {", ".join(non_q_flaky)}')
        for n, v in res.items():
            results[n] = 'PASS' if (v == 'PASS' or n in r.get('flaky', [])) else 'FAIL'
    p_problems, p_notes = check_proves(base, rev, out, cwd)
    problems += p_problems
    notes += p_notes
    try:
        text = _git('show', f'{rev}:.okf/tasks/{slug}.md', cwd=cwd)
    except RuntimeError:
        text = ''
    verify, none = task_verify(text)
    if not verify and not none:     # adjust-not-refuse: the receipts above are its proof; naming them is a nicety
        notes.append(f'task {slug} has no `verify:` or `verify_none:` line: its suite receipts (or the absence of any '
                     f'build input) stand as its proof')
    for n in verify:
        if n not in results and out_of_suite(rev, n, cwd):
            problems.append(f'verify: {n} is {out_of_suite(rev, n, cwd)}, which `harness.py --gate` does not run, so no '
                            f'receipt can prove it: name suite scenarios in `verify:` instead, or replace the line '
                            f'with `verify_none: proven by {n} (<how it was run and what it showed>)`')
        elif n not in results:
            problems.append(f'verify: {n} is in no receipt of {", ".join(need)} (a scenario of an untouched game, '
                            f'or misspelt?)')
        elif results[n] != 'PASS':
            problems.append(f'verify: {n} fails in the receipt')
    return problems, notes


EVIDENCE_DIR = 'verify-evidence'   # under the worktree's build/
EVIDENCE_REPORTS = 20              # archived scenario reports listed in the evidence, at most


def build_identity(game, base, rev, out, cwd):
    """What the built `game` in `out` was made from, against the commit `rev`: {build, commit, at, state, changed,
    others}. state: 'matches'; 'stale' (`changed`: files of the branch's own diff the build lacks); 'behind' (only
    `others`, files the branch did not touch: a Stage A seeded from main, or main merged since); 'none' (no stamp).
    GUIScripts do not count: the harness syncs them before each run."""
    import buildstamp
    lay = {'ds1': paths.DS1, 'ds2': paths.DS2}[game]
    stamp = os.path.join(out, os.path.relpath(lay.stamp_b, paths.OUT))
    b = buildstamp._read(stamp)
    if not b:
        return {'build': None, 'state': 'none'}
    bmap, rules = buildstamp.build_map(_git('rev-parse', rev, cwd=cwd).strip(), cwd), tree_rules(rev, cwd)
    blobs = {}
    for line in _git('ls-tree', '-r', '--full-tree', rev, cwd=cwd).splitlines():
        meta, path = line.split('\t', 1)
        blobs[path] = meta.split()[2]

    def stage(p, deleted=False):
        return None if p.startswith(buildstamp.GUI_PREFIX) else buildstamp.dependencies(p, bmap, rules, deleted).get(game)
    want, differ = {p: stage(p) for p in blobs}, set()
    for files, stages in ((b.get('files') or {}, ('a', 'b')), ((b.get('a') or {}).get('files') or {}, ('a',))):
        differ |= {p for p, s in want.items() if s in stages and files.get(p) != blobs[p]}
        # a file only the stamp has counts when the commit deleted it, not when it is no input any more
        differ |= {p for p in files if p not in blobs and stage(p, True) in stages}
    own = set(_git('diff', '--name-only', '--no-renames', f'{base}...{rev}', cwd=cwd).splitlines())
    return {'build': build_id(game, out), 'commit': b.get('commit'), 'stage_a_commit': (b.get('a') or {}).get('commit'),
            'gemrb': b.get('gemrb'), 'at': _mtime(stamp), 'changed': sorted(differ & own),
            'others': sorted(differ - own),
            'state': 'stale' if differ & own else 'behind' if differ else 'matches'}


def _mtime(p):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p)))


def scenario_reports(names, out):
    """{name: {run, at, head, bad}} of the newest archived harness run (harness.archive: <stamp>-<name>[-n]) of each
    scenario: its first report line and its failure lines. A scenario without one is left out."""
    runs = os.path.join(out, 'harness', 'runs')
    found = {}
    for d in sorted(os.listdir(runs)) if os.path.isdir(runs) else []:
        m = re.fullmatch(r'\d{8}-\d{6}-(.+)', d)
        n = m and (m.group(1) if m.group(1) in names else re.sub(r'-\d+$', '', m.group(1)))
        p = os.path.join(runs, d, 'report.txt')
        if n in names and os.path.isfile(p):
            found[n] = p
    reports = {}
    for n, p in found.items():
        with open(p, encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
        reports[n] = {'run': p, 'at': _mtime(p), 'head': lines[0] if lines else '(empty report)',
                      'bad': [ln for ln in lines[1:] if ln.startswith(('expect FAIL', 'FAIL ', 'ERROR ', 'UNTIL',
                                                                     'DIALOG_UNKNOWN'))]}
    return reports


def evidence(slug, games, base='main', rev='HEAD', cwd=paths.CHECKOUT, out=None):
    """worker-verifier-evidence-bundle: what a verifier would otherwise collect by hand, as text for its prompt.
    Snapshots go to <out>/verify-evidence/ (rewritten each time; the verifier's own runs overwrite the originals):
    changes.diff, evidence.json, the receipts, prove.json and the scenario reports. `out`: the worktree's build/.
    A part that cannot be collected says so in its line; it never reads as clean."""
    out = out or os.path.join(cwd, 'build')
    dst = os.path.join(out, EVIDENCE_DIR)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, '.gitignore'), 'w') as f:
        f.write('*\n')
    data, text = {'slug': slug, 'at': time.strftime('%Y-%m-%d %H:%M:%S')}, []

    def part(name, fn):
        try:
            data[name], lines = fn()
        except Exception as e:   # noqa: BLE001 - one broken part must not hide the others
            data[name] = {'error': f'{type(e).__name__}: {e}'}
            lines = [f'{name}: NOT COLLECTED, check it by hand: {data[name]["error"][:300]}']
        text.extend(lines)

    def commits():
        c = {k: _git('rev-parse', r, cwd=cwd).strip() for k, r in (('head', rev), ('main', base))}
        c['fork'] = _git('merge-base', base, rev, cwd=cwd).strip()
        c['uncommitted'] = _git('status', '--porcelain', cwd=cwd).splitlines()
        lines = [f'commit: {c["head"]}, forked from main at {c["fork"][:12]}'
                 + ('' if c['fork'] == c['main'] else f' (main is now {c["main"][:12]})')]
        if c['uncommitted']:
            lines.append(f'UNCOMMITTED, not in what would be merged: {_few(c["uncommitted"])}')
        return c, lines

    def diff():
        r = subprocess.run(['git', 'diff', f'{base}...{rev}'], cwd=cwd, capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode(errors='replace').strip())
        with open(os.path.join(dst, 'changes.diff'), 'wb') as f:
            f.write(r.stdout)
        n = r.stdout.count(b'\n')
        return {'lines': n}, [f'diff: changes.diff ({n} lines, `git diff {base}...{rev}`)']

    def builds():
        need, ids, lines = touched_games(base, rev, games, cwd, neutral_paths(rev, slug, cwd)[0]), {}, []
        for g in games:
            b = ids[g] = build_identity(g, base, rev, out, cwd)
            if b['state'] == 'none':
                lines.append(f'build {g}: none in this worktree')
                continue
            lines.append(f'build {g}: id {b["build"]}, built {b["at"]} at {b["commit"]} (Stage A {b["stage_a_commit"]}); '
                         + {'matches': 'its sources match the commit',
                            'stale': f'STALE, it lacks this branch\'s version of {_few(b["changed"])}',
                            'behind': f'has this branch\'s changes, but {len(b["others"])} file(s) the branch did not '
                                      f'change differ (Stage A seeded from main, or main merged since): '
                                      f'{_few(b["others"])}'}[b['state']])
        return {'needs_receipt': need, 'games': ids}, lines

    def gate():
        rec, lines, keys = {}, [], {}
        for g in games:
            p = receipt_file(g, out)
            if not os.path.exists(p):
                continue
            shutil.copy(p, dst)
            with open(p, encoding='utf-8') as f:
                r = json.load(f)
            rec[g] = dict(r, current=is_current(r, rev, g, cwd, keys))
            lines.append(f'receipt {g}: {r.get("summary")}, {r.get("at")}, scope {r.get("scope")}, '
                         + ('of this commit\'s sources' if rec[g]['current'] else 'STALE: the game, tests or harness '
                                                                                  'changed since')
                         + f'; failed: {_few(r.get("failed") or [])}; flaky: {_few(r.get("flaky") or [])}'
                         + (f'; MAIN-FAIL at gate: {_few(list(r["main_fail"]))}' if r.get('main_fail') else ''))
        if os.path.exists(prove_file(out)):
            shutil.copy(prove_file(out), dst)
        problems, notes = check(base, rev, slug, out, games, cwd=cwd)
        lines += [f'gate problem: {x}' for x in problems] or ['gate: finish\'s own check finds no problem']
        return {'receipts': rec, 'problems': problems, 'notes': notes}, lines + [f'gate note: {x}' for x in notes]

    def reports():
        names = {os.path.splitext(os.path.basename(p))[0] for p in changed_scenarios(base, rev, cwd)}
        added = {os.path.splitext(os.path.basename(p))[0] for p in added_scenarios(base, rev, cwd)}
        names |= set(task_verify(_git('show', f'{rev}:.okf/tasks/{slug}.md', cwd=cwd))[0])
        found, proves, lines = scenario_reports(names, out), load_proves(out), []
        for i, n in enumerate(sorted(names)):
            r = found.get(n)
            if r:
                shutil.copy(r['run'], os.path.join(dst, f'report-{n}.txt'))
            if i >= EVIDENCE_REPORTS:
                continue
            built = (data['builds'].get('games') or {}).get(_scenario_game(rev, f'tests/scenarios/{n}.json', cwd)) or {}
            old = ' BEFORE the current build' if r and r['at'] < built.get('at', '') else ''
            lines.append(f'scenario {n}{" (new)" if n in added else ""}: '
                         + (f'last run {r["at"]}{old}: {r["head"]}' + (f'; {len(r["bad"])} failure line(s)' if r['bad'] else '')
                            + f' (report-{n}.txt)' if r else 'no archived report (never run here, or a lib-runner '
                                                             'scenario: its result is in the receipt only)'))
            if n in added and n in proves:
                p = proves[n]
                lines.append(f'  prove {p.get("at")}: main\'s game {p.get("base")}, this build {p.get("head")}, '
                             f'main\'s failures: {_few(p.get("failures") or [])}')
        if len(names) > EVIDENCE_REPORTS:
            lines.append(f'({len(names) - EVIDENCE_REPORTS} more scenarios: see evidence.json)')
        return {n: found.get(n) for n in sorted(names)}, lines or ['scenarios: the branch changes none and the task '
                                                                   'names none in verify:']
    for name, fn in (('commits', commits), ('diff', diff), ('builds', builds), ('gate', gate), ('scenarios', reports)):
        part(name, fn)
    with open(os.path.join(dst, 'evidence.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    return '\n'.join(text)


def _few(items, n=6):
    items = [str(x)[:160] for x in items]
    return ', '.join(items[:n]) + (f' and {len(items) - n} more' if len(items) > n else '') or 'none'


def _evidence_selftest(cwd, base, translator, good):
    """evidence() on a scratch build/: a matching build and receipt, then a stale one, then parts that fail."""
    out, fails, slug = tempfile.mkdtemp(prefix='receipt-ev-'), [], 'receipt-selftest'
    note = f'.okf/tasks/{slug}.md'
    sc = 'tests/scenarios/receipt_selftest_ev.json'
    src = _git('show', f'{base}:{translator}', cwd=cwd)
    rev = _commit(base, {translator: src + '\n# ev\n', sc: '{"name": "receipt_selftest_ev", "steps": []}\n',
                         note: '---\ntype: task\nverify: [receipt_selftest_ev]\n---\n'}, cwd)

    def case(name, text, *has):
        missing = [h for h in has if h not in text]
        if missing:
            fails.append(f'evidence, {name}: no {missing} in:\n{text}')
        print(('FAIL ' if missing else 'ok   ') + 'evidence: ' + name)

    def stamp(of, skip=()):
        files = {ln.split('\t', 1)[1]: ln.split()[2] for ln in _git('ls-tree', '-r', of, cwd=cwd).splitlines()}
        files = {p: s for p, s in files.items() if p.split('/')[0] in ('tools', 'gemrb', 'patches', 'art') and p not in skip}
        with open(os.path.join(out, os.path.basename(paths.DS1.stamp_b)), 'w', encoding='utf-8') as f:
            json.dump({'commit': 'c1', 'gemrb': 'G', 'files': files, 'a': {'commit': 'c0', 'files': files}}, f)
    run = lambda r=rev: evidence(slug, ['ds1'], base, r, cwd, out)
    try:
        case('nothing built or run', run(), 'build ds1: none', 'gate problem: ds1: no suite receipt', 'no archived report')
        stamp(rev)
        rc = dict(good, key=key(rev, cwd), summary='3/3 passed')
        with open(receipt_file('ds1', out), 'w', encoding='utf-8') as f:
            json.dump(rc, f)
        for d, head in (('20260101-000000-receipt_selftest_ev', 'old'), ('20260102-000000-receipt_selftest_ev-2', 'newest'),
                        ('20260103-000000-receipt_selftest_ev_other', 'other')):
            os.makedirs(os.path.join(out, 'harness', 'runs', d))
            with open(os.path.join(out, 'harness', 'runs', d, 'report.txt'), 'w', encoding='utf-8') as f:
                f.write(f'{head}\nexpect FAIL x\n')
        case('a build, receipt and report of the commit', run(), 'its sources match the commit',
             '3/3 passed', 'of this commit\'s sources', ': newest; 1 failure line(s)', '(new)')
        dst = os.path.join(out, EVIDENCE_DIR)
        with open(os.path.join(dst, 'evidence.json'), encoding='utf-8') as f:
            data = json.load(f)
        with open(os.path.join(dst, 'changes.diff'), encoding='utf-8', errors='replace') as f:
            patch = f.read()
        case('the files', patch + ' '.join(os.listdir(dst)) + data['commits']['head'], '+# ev', 'receipt-ds1.json',
             'report-receipt_selftest_ev.txt', rev)
        os.utime(os.path.join(out, 'harness', 'runs', '20260102-000000-receipt_selftest_ev-2', 'report.txt'), (1e9, 1e9))
        case('a report older than the build', run(), 'BEFORE the current build: newest')
        later = _commit(rev, {translator: src + '\n# ev 2\n'}, cwd)
        case('a later commit makes both stale', run(later), f'STALE, it lacks this branch\'s version of {translator}',
             'STALE: the game, tests or harness')
        other = next(p for p in _git('ls-files', 'patches', cwd=cwd).splitlines())
        stamp(rev, skip=(other,))
        case('a file of main\'s is no stale build', run(), 'has this branch\'s changes, but 1 file(s)', other)
        with open(receipt_file('ds1', out), 'w', encoding='utf-8') as f:
            f.write('{')
        case('an unreadable receipt is said, the rest stays', run(), 'gate: NOT COLLECTED', 'scenario receipt_selftest_ev')
    finally:
        shutil.rmtree(out, ignore_errors=True)
    return fails

def log_flaky(slug, out, games, logfile):
    """Append 'date time slug game scenario [exit=N] [low-commit]' for each flaky scenario of the receipts in
    `out` (the tags from the receipt's flaky_why; harness-crash-low-memory-label)."""
    lines = []
    for g in games:
        try:
            r = json.load(open(receipt_file(g, out), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        why = r.get('flaky_why', {})
        lines += [f'{time.strftime("%Y-%m-%d %H:%M")} {slug} {g} {n} {why.get(n, "")}'.rstrip() + '\n'
                  for n in r.get('flaky', [])]
    if lines:
        os.makedirs(os.path.dirname(logfile), exist_ok=True)
        with open(logfile, 'a', encoding='utf-8') as f:
            f.writelines(lines)


def flaky_counts(logfile, days=FLAKY_DAYS):
    """({scenario: flakes}, {scenario: game}, low-commit flakes left out) of flaky.log over the last `days` days
    (0 = all). A flake tagged low-commit crashed beside a low-memory event: the machine's fault, not the scenario's."""
    cutoff = (time.time() - days * 86400) if days > 0 else 0
    counts, games, low = {}, {}, 0
    with open(logfile, encoding='utf-8', errors='replace') as f:
        for line in f:
            parts = line.split()
            if len(parts) < 5:
                continue
            dt, tm, _slug, game, sc = parts[:5]
            if cutoff:
                try:
                    ts = time.mktime(time.strptime(f'{dt} {tm}', '%Y-%m-%d %H:%M'))
                except ValueError:
                    continue
                if ts < cutoff:
                    continue
            if 'low-commit' in parts[5:]:
                low += 1
                continue
            counts[sc] = counts.get(sc, 0) + 1
            games[sc] = game
    return counts, games, low


def report_flaky(days=FLAKY_DAYS, threshold=FLAKY_THRESHOLD, logfile=None, cwd=paths.CHECKOUT):
    """Print a table of flaky counts per scenario from work/flaky.log over the last `days` days (0 = all),
    marking unquarantined scenarios at or over `threshold`."""
    logfile = logfile or os.path.join(paths.MAIN, 'work', 'flaky.log')
    if not os.path.exists(logfile):
        print(f'no flaky log ({logfile})')
        return 0
    counts, games, low = flaky_counts(logfile, days)
    quar = load_quarantine(cwd=cwd)
    span = f'last {days} days' if days > 0 else 'all time'
    print(f'Flakes in {span} ({logfile}; quarantine threshold: {threshold}):')
    if not counts:
        print('  (none)')
    if low:
        print(f'  ({low} low-commit flakes left out: crashes beside a low-memory event 2004, see tools/lowmem.py)')
    if not counts:
        return 0
    w = max(len('scenario'), *(len(s) for s in counts))
    print(f'  {"count":>5}  {"game":4}  {"scenario":{w}}  status')
    for sc, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if sc in quar:
            st = f'quarantined ({quar[sc].get("task", "?")})'
        elif n >= threshold:
            st = f'>= {threshold} (consider quarantine)'
        else:
            st = ''
        print(f'  {n:5d}  {games[sc]:4}  {sc:{w}}  {st}'.rstrip())
    return 0


# ---------------------------------------------------------------------------------------------------- self-test
def _commit(parent, files, cwd):
    """A throwaway commit on `parent` with `files` {path: text} (None deletes), made through a temp index: no
    checkout and no branch change."""
    tmp = tempfile.mkdtemp(prefix='receipt-st-')
    try:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, 'index'))
        _git('read-tree', parent, cwd=cwd, env=env)
        for p, text in files.items():
            if text is None:
                _git('update-index', '--force-remove', '--', p, cwd=cwd, env=env)
                continue
            src = os.path.join(tmp, 'blob')
            with open(src, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            sha = _git('hash-object', '-w', '--', src, cwd=cwd).strip()
            _git('update-index', '--add', '--cacheinfo', f'100644,{sha},{p}', cwd=cwd, env=env)
        tree = _git('write-tree', cwd=cwd, env=env).strip()
        return _git('commit-tree', tree, '-p', parent, '-m', 'receipt selftest (throwaway)', cwd=cwd).strip()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _selftest_failures():
    """failure_lines and check_base_fails on report texts of both runners (prove-expected-failure)."""
    bad = []
    ok_head = 'scenario x: FAIL  expects 0/1, 9s, end: steps done'
    door = {'base_fails': {'the door opens': 'main has no door'}}

    def case(name, text, sc, want):   # want: '' = proven, else part of a problem (or of the not-a-run reason)
        got, why = failure_lines(text, sc)
        probs = [why] if got is None else check_base_fails(sc, got)
        if bool(probs) != bool(want) or want not in '\n'.join(probs):
            bad.append(f'{name}: wanted {want!r}, got {probs}')
    case('the intended assertion', ok_head + '\nexpect ok   setup\nexpect FAIL the door opens', door, '')
    case('the same on the lib runner', 'scenario x: FAIL  (lib runner, 1.0s, ticks 9)\nexpect FAIL the door opens',
         door, '')
    case('another assertion', ok_head + '\nexpect FAIL the window opens', door, 'did not fail')
    case('the intended assertion after a broken setup',
         ok_head + '\nFAIL   {"step": 1, "msg": "dialog did not start"}\nexpect FAIL the door opens', door,
         'unexpected failure')
    case('a timeout before the assertion', 'scenario x: FAIL  expects 0/0, 99s, end: timeout', door, 'end: timeout')
    case('a crash after the assertion', 'scenario x: FAIL  expects 0/1, 9s, end: no done event (crash? exit code 3)\n'
         'expect FAIL the door opens', door, 'unexpected failure')
    case('a declared crash', 'scenario x: FAIL  expects 0/0, 9s, end: no done event (crash? exit code 3)',
         {'base_fails': {'no done event (crash?': 'main crashes on the cast'}}, '')
    case('a lib runner crash', 'scenario x: CRASH  (lib runner, 0.0s, ticks ?)\ncrash x code=c0000005 during DO',
         {'base_fails': {'crash x code=c0000005': 'main crashes on the cast'}}, '')
    until = {'base_fails': {'Global("A","GLOBAL",1)': 'main never sets A'}}
    case('an until, windowed', ok_head + '\nUNTIL timeout: Global("A","GLOBAL",1)', until, '')
    case('an until, lib', 'scenario x: FAIL  (lib runner, 1s, ticks 9)\nuntil TIMEOUT ticks=150 Global("A","GLOBAL",1)',
         until, '')
    case('no base_fails', ok_head + '\nexpect FAIL the door opens', {}, 'no "base_fails"')
    case('no reason', ok_head + '\nexpect FAIL the door opens', {'base_fails': {'the door opens': ''}}, 'no reason')
    case('a key that names nothing', ok_head + '\nexpect FAIL the door opens', {'base_fails': {'expect FAIL': 'x'}},
         'names no assertion')
    case('a harness.py traceback', 'Traceback (most recent call last):', door, 'no report')
    case('a scenario the lib runner skips', 'scenario x: SKIP  (lib runner, 0.0s, ticks ?)  step 1 click', door,
         'did not run it')
    case('a negative trace test', ok_head, dict(expect_trace_mismatch=True, base_fails={
        'expect_trace_mismatch': 'the stale value passes'}), '')
    case('a negative step test', ok_head + '\nFAIL   {"step": 1, "msg": "other"}', dict(expect_fail='unseen', base_fails={
        '"msg": "other"': 'main has the old message'}), '')
    return bad


# DSHarness.py events that record a pass or a fail (by themselves, or once harness.py has answered them).
EXPECT_EVENTS = {'expect', 'until', 'combat_expect', 'log_expect', 'shot_pixels', 'shots_differ', 'wait_dialog'}


def _harness_expect_kinds(source):
    """(kinds, strays): the step kinds whose branch in DSHarness.py's SOURCE (`k == "x"`, `"x" in cur`) emits one of
    EXPECT_EVENTS, itself or through a function it calls, and the lines of such Emits no branch leads to."""
    emits, calls = [], {}   # (kind or None, function, line); {function: kinds of the branches that call it}

    def kind_of(test):
        for n in ast.walk(test):
            if isinstance(n, ast.Compare) and len(n.ops) == 1:
                a, b = n.left, n.comparators[0]
                if isinstance(n.ops[0], ast.Eq) and getattr(a, 'id', '') == 'k' and isinstance(b, ast.Constant):
                    return b.value
                if isinstance(n.ops[0], ast.In) and getattr(b, 'id', '') == 'cur' and isinstance(a, ast.Constant):
                    return a.value

    def walk(node, kind, func):
        if isinstance(node, ast.FunctionDef):
            kind, func = None, node.name
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            calls.setdefault(node.func.id, set()).add(kind)
            if node.func.id == 'Emit' and node.args and getattr(node.args[0], 'value', None) in EXPECT_EVENTS:
                emits.append((kind, func, node.lineno))
        if isinstance(node, ast.If):
            for n in node.body:
                walk(n, kind_of(node.test) or kind, func)
            for n in [node.test] + node.orelse:
                walk(n, kind, func)
            return
        for n in ast.iter_child_nodes(node):
            walk(n, kind, func)
    walk(ast.parse(source), None, None)
    kinds, strays = set(), []
    for kind, func, line in emits:
        found = {kind} if kind else calls.get(func, set()) - {None}
        kinds |= found
        if not found:
            strays.append(line)
    return kinds, strays


def _loosened_selftest(cwd, base):
    """scenario_loosened on edited step lists, and loosened on throwaway commits (scenario-assertion-diff)."""
    bad = []
    a, b = {'expect': 'Global("A","GLOBAL",1)', 'label': 'a is set'}, {'expect': 'Dead("DS12")', 'label': 'he dies'}
    until = {'until': 'Global("B","GLOBAL",1)', 'timeout': 6000}
    py = {'py': 'x = 3\nassert x == 3, x\nif x > 4:\n    raise ValueError(x)'}
    steps = [{'talk': 'DS1'}, {'wait': 500}, a, until, py, b]

    def case(name, new, *want, old=None, **top):   # want: one substring per expected line, in order
        got = scenario_loosened(old or {'steps': steps}, dict(top, steps=new))
        if len(got) != len(want) or any(w not in g for w, g in zip(want, got)):
            bad.append(f'loosened, {name}: wanted {want}, got {got}')

    def edit(i, **kw):
        return steps[:i] + [dict(steps[i], **kw)] + steps[i + 1:]
    case('no change', steps)
    case('steps added', [{'wait': 900}, {'do': 'X()'}] + steps + [{'wait': 900}, {'expect': 'Z()'}])
    case('a new label, less time', edit(3, label='b', timeout=5000))
    case('an expect removed', steps[:5], 'removed: steps[5] {"expect": "Dead')
    case('one of two equal expects removed', steps, 'removed: ', old={'steps': steps + [b]})
    case('an expect moved', [b] + steps[:5])
    case('an expect changed', edit(5, expect='!Dead("DS12")'), 'changed: steps[5]')
    case('an expect replaced under its label', edit(5, expect='True()'), 'changed: steps[5]')
    case('an expect made an until', steps[:2] + [{'until': a['expect']}] + steps[3:], 'changed: steps[2]')
    case('an until timeout raised', edit(3, timeout=45000), 'timeout 6000 -> 45000 ms')
    case('an until back on the longer default', steps[:3] + [{'until': until['until']}] + steps[4:],
         'timeout 6000 -> 10000 (default) ms')
    case('an explicit default', [{'until': 'Q()', 'timeout': 10000}], old={'steps': [{'until': 'Q()'}]})
    case('an until changed and raised', edit(3, until='Global("B","GLOBAL",2)', timeout=9000), 'changed: steps[3]',
         'timeout 6000 -> 9000')
    case('a wait raised', edit(1, wait=2500), 'wait 500 -> 2500 ms')
    case('a wait put before an expect', steps[:5] + [{'wait': 3000}] + steps[5:], 'new wait 3000 ms before')
    case('a retry added', edit(4, retry=4000), 'retry 0 (default) -> 4000 ms')
    case('an assert removed', edit(4, py='x = 3\nif x > 4:\n    raise ValueError(x)'), 'removed: steps[4] py assert')
    case('an assert message reworded', edit(4, py=py['py'].replace('3, x', '3, "x is %d" % x')))
    case('a raise narrowed', edit(4, py=py['py'].replace('x > 4', 'x > 40')), 'changed: steps[4] py if x > 4')
    case('the scenario timeout raised', steps, 'scenario timeout 120 (default) -> 300 s', timeout=300)
    store = [{'store': 'DSARROW', 'label': 'sells arrows'}, {'buy': 'DSARROW'}]
    case('a store step removed', store[1:], 'removed: steps[0] {"store": "DSARROW"', old={'steps': store})
    case('a store step without its item', [{'store': True, 'label': 'sells arrows'}] + store[1:],
         'changed: steps[0] {"store": "DSARROW"', old={'steps': store})
    with open(os.path.join(paths.SRC, 'GUIScripts', 'darksun', 'DSHarness.py'), encoding='utf-8') as f:
        source = f.read()
    kinds, strays = _harness_expect_kinds(source)
    if kinds != EXPECT_KINDS or strays:
        bad.append(f'EXPECT_KINDS: DSHarness.py also has {sorted(kinds - EXPECT_KINDS)}, has no '
                   f'{sorted(EXPECT_KINDS - kinds)}; expectation Emits of no known step kind at lines {strays}')
    probe = 'def RunStep(k):\n    if k == "brand_new":\n        Emit("expect", ok=True)\n    Emit("expect", ok=True)\n'
    if _harness_expect_kinds(probe) != ({'brand_new'}, [4]):
        bad.append(f'_harness_expect_kinds: a new kind or a stray Emit is missed: {_harness_expect_kinds(probe)}')
    case('a negative test made of it', steps, 'changed: expect_fail null -> ', expect_fail='click')
    path = 'tests/scenarios/{}_loosened_selftest.json'.format
    text = json.dumps({'steps': steps}, indent=1)
    old = _commit(base, {path('a'): text, path('b'): '{"steps": []}\n', path('c'): text, path('d'): text}, cwd)
    new = _commit(old, {path('a'): json.dumps({'steps': steps[:5]}, indent=1), path('b'): None, path('c'): '{',
                        path('d'): None, 'tests/scenarios/pilot/d_loosened_selftest.json': text + '\n',
                        path('e'): '{"name": "a new scenario", "timeout": 900}\n'}, cwd)
    got = loosened(old, new, cwd)
    for want in (path('a') + ': removed: steps[5]', path('c') + ': not compared'):
        if sum(ln.startswith(want) for ln in got) != 1:
            bad.append(f'loosened, git: no {want!r} in {got}')
    if len(got) != 4 or not any('whole scenario' in ln for ln in got) or not any('renamed from' in ln for ln in got):
        bad.append(f'loosened, git: wanted 4 lines with a deletion and a rename, got {got}')
    if loosened(old, old, cwd):
        bad.append('loosened, git: lines without a change')
    return bad


def existing_scenario(cwd):
    """The first committed DS1 scenario of the suite (for the selftest)."""
    return next(f for f in _git('ls-files', 'tests/scenarios', cwd=cwd).split()
                if f.endswith('.json') and f.count('/') == 2 and _scenario_game('HEAD', f, cwd) == 'ds1')


def selftest():
    import buildstamp
    cwd, modules = paths.CHECKOUT, buildstamp.build_modules()
    base = _git('rev-parse', 'HEAD', cwd=cwd).strip()
    translator = next(f for f in _git('ls-files', 'tools/translate', cwd=cwd).split()
                      if f.endswith('.py') and in_scope(f, modules))
    slug = 'receipt-selftest'
    task = lambda extra: ('---\ntype: task\ntitle: t\n' + extra + '---\n\n# t\n')
    out = tempfile.mkdtemp(prefix='receipt-out-')
    fails = []

    def expect(name, rev, ok, receipt=None, baseline=None, has='', proves=None, main=None, history=None):
        for p in [receipt_file(g, out) for g in ('ds1', 'ds2')] + [prove_file(out)]:
            if os.path.exists(p):
                os.remove(p)
        if proves:
            with open(prove_file(out), 'w', encoding='utf-8') as f:
                json.dump(proves, f)
        if receipt:
            with open(receipt_file('ds1', out), 'w', encoding='utf-8') as f:
                json.dump(receipt, f)
        probs, notes = check(main or base, rev, slug, out, ['ds1'], {'ds1': baseline}, cwd,
                             history={'ds1': history or []})
        if (not probs) != ok or (has and has not in '\n'.join(probs + notes)):
            fails.append(f'{name}: expected {"merge" if ok else "refusal"}{" with " + repr(has) if has else ""}, '
                         f'got problems={probs} notes={notes}')
        print(('ok   ' if len(fails) == n0[0] else 'FAIL ') + name)
        n0[0] = len(fails)
    n0 = [0]

    verified = f'.okf/tasks/{slug}.md'
    smoke_json = json.dumps({'ds1': ['sc_smoke'], 'ds2': []}) + '\n'
    sbase = _commit(base, {SMOKE_REL: smoke_json}, cwd)
    docs = _commit(sbase, {'.okf/tasks/receipt-selftest-note.md': 'just docs\n'}, cwd)
    expect('docs-only branch merges without a receipt', docs, True, has='no suite receipt needed', main=sbase)
    code = _commit(sbase, {translator: _git('show', f'HEAD:{translator}', cwd=cwd) + '\n# selftest\n',
                           verified: task('verify: [sc_a]\n')}, cwd)
    k = key(code, cwd)
    good = {'scope': 'gate', 'key': k, 'at': 'now', 'ran': ['sc_a', 'sc_smoke'],
            'results': {'sc_smoke': 'PASS', 'sc_a': 'PASS', 'sc_b': 'PASS'}, 'failed': [], 'flaky': []}
    expect('translator change without a receipt is refused', code, False, has='no suite receipt', main=sbase)
    expect('stale receipt is refused', code, False, dict(good, key='0' * 64), has='stale', main=sbase)
    expect('passing gate receipt with a matching key merges', code, True, good, main=sbase)
    missing_smoke = dict(good, results={'sc_a': 'PASS'}, ran=['sc_a'])
    expect('gate receipt missing a smoke scenario is refused', code, False, missing_smoke,
           has='missing scenario(s): sc_smoke', main=sbase)
    bad_smoke = dict(good, results={'sc_smoke': 'FAIL', 'sc_a': 'PASS'}, failed=['sc_smoke'])
    expect('failing smoke scenario is refused', code, False, bad_smoke, has='sc_smoke', main=sbase)
    bad = dict(good, results={'sc_smoke': 'PASS', 'sc_a': 'PASS', 'sc_b': 'FAIL'}, failed=['sc_b'])
    expect('a non-quarantined failure in gate receipt is refused', code, False, bad, has='sc_b', main=sbase)
    # suite-gate-targeted: a branch behind main (main changed in-scope files after fork) with a passing gate receipt merges
    ahead = _commit(sbase, {translator: _git('show', f'HEAD:{translator}', cwd=cwd) + '\n# main moved on\n'}, cwd)
    expect('a branch behind main with a passing gate receipt merges', code, True, good, main=ahead)
    # adjust-not-refuse: main merged into the branch after its gate; the receipt stays when what changed is main's
    other = next(f for f in _git('ls-files', 'tools/translate', cwd=cwd).split()
                 if f.endswith('.py') and in_scope(f, modules) and f != translator)
    moved = _git('show', f'HEAD:{other}', cwd=cwd) + '\n# main moved on\n'
    mainmv = _commit(sbase, {other: moved}, cwd)
    merged = _commit(code, {other: moved}, cwd)
    expect('a receipt from before a merge of main is kept', merged, True, dict(good, head=code),
           has='merged from main', main=mainmv)
    both = _commit(merged, {other: moved + '# and the branch\n'}, cwd)
    expect('a merged file the branch changed too makes it stale', both, False, dict(good, head=code), has='stale',
           main=mainmv)
    expect('a receipt not of its committed head is stale', merged, False, dict(good, head=sbase), has='stale',
           main=mainmv)
    flaky = dict(good, results={'sc_smoke': 'PASS', 'sc_a': 'FAIL', 'sc_b': 'PASS'}, flaky=['sc_a'])
    expect('flaky verify scenario passes and is noted', code, True, flaky, has='flaky', main=sbase)
    later = _commit(code, {'.okf/tasks/receipt-selftest-note.md': 'docs after the gate\n'}, cwd)
    expect('a docs-only commit after the gate keeps the receipt', later, True, good, main=sbase)
    nov = _commit(sbase, {translator: _git('show', f'HEAD:{translator}', cwd=cwd) + '\n# selftest\n',
                          verified: task('')}, cwd)
    expect('no verify and no verify_none merges, noted', nov, True, dict(good, key=key(nov, cwd)),
           has='no `verify:` or `verify_none:` line', main=sbase)
    vnone = _commit(nov, {verified: task('verify_none: tooling only\n')}, cwd)
    expect('verify_none accepted', vnone, True, dict(good, key=key(vnone, cwd)), main=sbase)
    # gate-output-neutral: a build module declared output-neutral asks for no receipt; the declaration needs a
    # reason, covers tools/*.py build modules only, and frees nothing else the branch changes
    neut = _commit(nov, {verified: task(f'verify_none: tooling\noutput_neutral: [{translator}]\n'
                                        'output_neutral_why: an option that is off by default\n')}, cwd)
    expect('an output-neutral module merges without a receipt', neut, True, main=sbase,
           has='output-neutral: no ds1 receipt needed')
    nowhy = _commit(nov, {verified: task(f'verify_none: tooling\noutput_neutral: [{translator}]\n')}, cwd)
    expect('output_neutral without a reason is refused', nowhy, False, main=sbase, has='output_neutral_why')
    runtool = _commit(nov, {'tools/harness.py': _git('show', 'HEAD:tools/harness.py', cwd=cwd) + '\n# x\n',
                            verified: task('verify_none: tooling\noutput_neutral: [tools/harness.py]\n'
                                           'output_neutral_why: x\n')}, cwd)
    expect('a run tool cannot be declared output-neutral', runtool, False, main=sbase,
           has='tools/harness.py cannot be declared')
    gui = _commit(neut, {'gemrb/GUIScripts/darksun/receipt_selftest.py': '# x\n'}, cwd)
    expect('a declaration frees only its own modules (a GUIScript still needs the receipt)', gui, False, main=sbase,
           has='no suite receipt')
    vfail = _commit(nov, {verified: task('verify:\n  - sc_b\n')}, cwd)
    expect('a failing verify scenario is refused', vfail, False,
           dict(bad, key=key(vfail, cwd)), has='verify: sc_b fails', main=sbase)
    vmiss = _commit(nov, {verified: task('verify: [sc_zz]\n')}, cwd)
    expect('a verify scenario missing from the receipt is refused', vmiss, False,
           dict(good, key=key(vmiss, cwd)), has='sc_zz', main=sbase)
    pilot = next((f for f in _git('ls-files', 'tests/scenarios', cwd=cwd).split() if f.count('/') == 3), None)
    if pilot:
        pname = pilot.rsplit('/', 1)[1][:-5]
        vpilot = _commit(nov, {verified: task(f'verify: [{pname}]\n')}, cwd)
        expect('a pilot verify scenario is refused, pointing at verify_none', vpilot, False,
               dict(good, key=key(vpilot, cwd)), has='verify_none: proven by', main=sbase)
    # scenario-fails-without-fix: a scenario the branch adds must fail on main's game (prove entry) and be in the gate receipt
    scp = 'tests/scenarios/receipt_selftest_new.json'
    fails += _selftest_failures() + _loosened_selftest(cwd, base) + _evidence_selftest(cwd, sbase, translator, good)
    sc_text = '{"name": "receipt_selftest_new", "base_fails": {"the door opens": "main has no door"}, "steps": []}\n'
    added = _commit(vnone, {scp: sc_text}, cwd)
    blob = _git('rev-parse', f'{added}:{scp}', cwd=cwd).strip()
    rc_added_missing = dict(good, key=key(added, cwd))
    rc_added = dict(good, key=key(added, cwd),
                    results=dict(good['results'], receipt_selftest_new='PASS'))
    stamp = os.path.join(out, os.path.basename(paths.DS1.stamp_b))

    def built(**kw):   # a build stamp in `out`; returns its build id
        with open(stamp, 'w', encoding='utf-8') as f:
            json.dump(dict({'commit': 'c1', 'gemrb': 'G', 'files': {'tools/x.py': '1', 'gemrb/GUIScripts/a.py': '1'},
                            'a': {'files': {'tools/x.py': '1'}, 'demo': {}}}, **kw), f)
        return build_id('ds1', out)
    entry = {'blob': blob, 'game': 'ds1', 'base': 'FAIL', 'head': 'PASS', 'failures': ['expect FAIL the door opens'],
             'ids': prove_ids(added, cwd), 'build': built(), 'main_build': 'm1'}
    expect('a new scenario missing from gate receipt is refused', added, False, rc_added_missing,
           proves={'receipt_selftest_new': entry}, has='missing scenario(s): receipt_selftest_new', main=sbase)
    expect('a new scenario without a prove entry is refused', added, False, rc_added, has='no prove entry', main=sbase)
    expect('a new scenario that passes on main\'s game is refused', added, False, rc_added,
           proves={'receipt_selftest_new': dict(entry, base='PASS')}, has='passes on main', main=sbase)
    expect('a new scenario failing on its own branch is refused', added, False, rc_added,
           proves={'receipt_selftest_new': dict(entry, head='FAIL')}, has='fails on this branch', main=sbase)
    expect('a prove entry of an older scenario text is refused', added, False, rc_added,
           proves={'receipt_selftest_new': dict(entry, blob='0' * 40)}, has='stale', main=sbase)
    expect('a new scenario proven FAIL on main, PASS here merges', added, True, rc_added,
           proves={'receipt_selftest_new': entry}, main=sbase)
    expect('a new scenario that failed on main for another reason is refused', added, False, rc_added,
           proves={'receipt_selftest_new': dict(entry, failures=['end: timeout'])}, has='unexpected failure', main=sbase)
    expect('a prove entry without the failures is refused', added, False, rc_added,
           proves={'receipt_selftest_new': {k: v for k, v in entry.items() if k != 'failures'}},
           has='does not say why', main=sbase)
    # prove-build-identity: the entry holds only for its own game, driver, test files, sources and build
    for k in ('game', 'ids', 'build', 'main_build'):
        expect(f'a prove entry without its {k} is refused', added, False, rc_added,
               proves={'receipt_selftest_new': {a: v for a, v in entry.items() if a != k}},
               has='does not say which build', main=sbase)
    expect('a prove entry of the other game is refused', added, False, rc_added,
           proves={'receipt_selftest_new': dict(entry, game='ds2')}, has='is of the ds2 game', main=sbase)
    for path, part in (('tools/harness.py', 'driver'), ('gemrb/GUIScripts/darksun/DSHarness.py', 'driver'),
                       ('tests/baf/receipt_selftest.baf', 'fixtures'), (translator, 'sources')):
        later = _commit(added, {path: '# changed after the prove\n'}, cwd)
        expect(f'a prove entry from before a change to {path} is refused', later, False,
               dict(rc_added, key=key(later, cwd)), proves={'receipt_selftest_new': entry},
               has=f'is stale ({PROVE_PARTS[part]} changed', main=sbase)
    later = _commit(added, {existing_scenario(cwd): sc_text, '.okf/tasks/receipt-selftest-note.md': 'docs\n'}, cwd)
    expect('another scenario or a doc changed after the prove keeps it', later, True, dict(rc_added, key=key(later, cwd),
           results=dict(rc_added['results'], **{os.path.basename(existing_scenario(cwd))[:-5]: 'PASS'})),
           proves={'receipt_selftest_new': entry}, main=sbase)
    for name, kw, ok in (('the same sources at another commit', {'commit': 'c2'}, True),
                         ('other GUIScripts (synced each run)', {'files': {'tools/x.py': '1'}}, True),
                         ('other sources', {'files': {'tools/x.py': '2'}}, False),
                         ('another Stage A', {'a': {'files': {'tools/x.py': '2'}, 'demo': {}}}, False),
                         ('another GemRB', {'gemrb': 'H'}, False)):
        built(**kw)
        expect(f'a rebuild from {name} {"keeps" if ok else "outdates"} the prove entry', added, ok, rc_added,
               proves={'receipt_selftest_new': entry}, has='' if ok else 'it ran build', main=sbase)
    os.remove(stamp)
    expect('a prove entry without a built game is refused', added, False, rc_added,
           proves={'receipt_selftest_new': entry}, has='not built', main=sbase)
    cov = _commit(vnone, {scp: '{"name": "receipt_selftest_new", "covers_existing": "coverage", "steps": []}\n'}, cwd)
    rc_cov = dict(good, key=key(cov, cwd), results=dict(good['results'], receipt_selftest_new='PASS'))
    expect('a covers_existing scenario merges without a prove entry', cov, True,
           rc_cov, has='covers existing', main=sbase)
    existing = existing_scenario(cwd)
    ex_name = os.path.splitext(os.path.basename(existing))[0]
    edited = _commit(code, {existing: sc_text}, cwd)
    rc_edited = dict(good, key=key(edited, cwd), results=dict(good['results'], **{ex_name: 'PASS'}))
    expect('an edited (not added) scenario needs no prove entry', edited, True, rc_edited, main=sbase)
    # receipt-new-module-scope: the branch adds a tools module the build imports. The worktree's receipt is keyed on
    # its working tree (here: the commit's tree), finish keys the branch tip; both must scope the new module.
    newmod, entry_py = 'tools/receipt_selftest_newmod.py', 'tools/build_game.py'
    nm = _commit(vnone, {newmod: 'X = 1\n', entry_py: _git('show', f'HEAD:{entry_py}', cwd=cwd)
                         + '\nimport receipt_selftest_newmod  # noqa\n'}, cwd)
    rc_nm = dict(good, key=key(_git('rev-parse', f'{nm}^{{tree}}', cwd=cwd).strip(), cwd))
    if key(nm, cwd, modules) == key(nm, cwd):
        fails.append('new module: main\'s module set already scopes it (the case tests nothing)')
    expect('a branch adding a build module merges on its worktree receipt', nm, True, rc_nm, main=sbase)
    nm2 = _commit(nm, {newmod: 'X = 2\n'}, cwd)
    expect('a later edit of the new build module makes that receipt stale', nm2, False, rc_nm, has='stale', main=sbase)
    # a tests/repro/ scenario (out of the suite) asks only for its own game's receipt
    both = ['ds1', 'ds2']
    for game, want in (('ds1', ['ds1']), ('ds2', ['ds2'])):
        rp = _commit(sbase, {'.okf/tasks/receipt-selftest-note.md': 'docs\n',
                             'tests/repro/receipt_selftest_repro.json':
                             json.dumps({'name': 'receipt_selftest_repro', 'game': game, 'steps': []}) + '\n'}, cwd)
        got = touched_games(sbase, rp, both, cwd)
        print(('ok   ' if got == want else 'FAIL ') + f'a {game} tests/repro/ scenario asks for {want} only')
        if got != want:
            fails.append(f'{game} repro scenario: expected {want}, got {got}')
    # build-input-dependency-map: a path proven to reach one game asks for, and keys, only that game's receipt
    ds2mod, ds1sc = 'tools/ds2music.py', existing_scenario(cwd)
    ds2sc = next(f for f in _git('ls-files', 'tests/scenarios', cwd=cwd).split()
                 if f.endswith('.json') and f.count('/') == 2 and _scenario_game('HEAD', f, cwd) == 'ds2')
    text = lambda f: _git('show', f'HEAD:{f}', cwd=cwd)
    entry1, entry2 = text('tools/build_game.py'), text('tools/build_ds2.py')
    for name, files, want in (
            ('a translator module', {translator: text(translator) + '# x\n'}, both),
            ('build_game.py', {'tools/build_game.py': entry1 + '# x\n'}, both),
            ('a module only build_ds2.py imports', {ds2mod: text(ds2mod) + '# x\n'}, ['ds2']),
            ('that module, imported by build_game.py too',
             {ds2mod: text(ds2mod) + '# x\n', 'tools/build_game.py': entry1 + '\nimport ds2music\n'}, both),
            ('a new module of build_ds2.py', {'tools/receipt_selftest_ds2.py': 'X = 1\n',
                                              'tools/build_ds2.py': entry2 + '\nimport receipt_selftest_ds2\n'}, ['ds2']),
            ('a deleted DS2 module', {ds2mod: None}, ['ds2']),
            ('DS1 hand edits', {'patches/ds1/areas/x.yaml': 'x\n'}, ['ds1']),
            ('DS2 combat script', {'gemrb/baf_ds2/DSCOMBAT.baf': 'x\n'}, ['ds2']),
            ('DS2 hand edits and a DS1 panel', {'patches/ds2/x': 'x\n', 'art/ui3d/ds1/x.png': 'x\n'}, both),
            ('a GUIScript', {'gemrb/GUIScripts/darksun/x.py': 'x\n'}, both),
            ('the harness', {'tools/harness.py': '# x\n'}, both),
            ('a shared test file', {'tests/baf/x.baf': 'x\n'}, both),
            ('a DS2 scenario', {ds2sc: '{"game": "ds2", "steps": []}\n'}, ['ds2']),
            ('a deleted DS2 scenario', {ds2sc: None}, ['ds2']),
            ('a DS2 scenario made a DS1 one', {ds2sc: '{"steps": []}\n'}, both),
            ('an unreadable scenario', {ds2sc: '{'}, both),
            ('an input moved out of scope', {ds2mod: None, '.okf/x.py': text(ds2mod)}, ['ds2']),
            ('a workflow tool', {'tools/session.py': '# x\n'}, []),
            ('a rule that frees its own change', {translator: '# x\n', 'tools/buildstamp.py': text('tools/buildstamp.py')
             .replace("DS2_ONLY = (", "DS2_ONLY = ('tools/translate/', ")}, both)):
        rev = _commit(sbase, files, cwd)
        got = touched_games(sbase, rev, both, cwd)
        moved = [g for g in both if key(rev, cwd, game=g) != key(sbase, cwd, game=g)]
        # the key follows the branch's own tree, so a rule change moves it as it likes; touched_games judges both sides
        ok = got == want and (moved == want or 'rule' in name)
        print(('ok   ' if ok else 'FAIL ') + f'{name} asks for {want} and changes its key only')
        if not ok:
            fails.append(f'{name}: expected {want}, got {got}, keys changed: {moved}')
    d2 = _commit(vnone, {ds2mod: text(ds2mod) + '# x\n'}, cwd)
    rc_game = dict(good, key='0' * 64, game_key=key(vnone, cwd, game='ds1'))
    expect('a DS2-only commit after the DS1 gate keeps its receipt', d2, True, rc_game, main=sbase)
    expect('a shared commit after the DS1 gate makes it stale', _commit(d2, {translator: '# x\n'}, cwd), False, rc_game,
           has='is stale', main=sbase)
    assert ds1sc != ds2sc
    assert task_verify('verify: [a, "b"]\n') == (['a', 'b'], None)
    # receipt-key-tree-not-build: key() reads NOT_BUILD from the tree's own buildstamp.py, so changing NOT_BUILD on
    # main does not invalidate an older worktree's receipt.
    head_bs = _git('show', 'HEAD:tools/buildstamp.py', cwd=cwd)
    old_bs = head_bs.replace("'tools/run_capture.ps1'", "'tools/no_such_file.ps1'")
    old_nb = _commit(vnone, {'tools/buildstamp.py': old_bs}, cwd)
    nb_ok = tree_rules(old_nb, cwd)['NOT_BUILD'] != tree_rules(sbase, cwd)['NOT_BUILD'] \
        and key(old_nb, cwd) != key(vnone, cwd)
    print(('ok   ' if nb_ok else 'FAIL ') + 'key() uses the tree\'s own buildstamp.NOT_BUILD')
    if not nb_ok:
        fails.append('receipt-key-tree-not-build: key() did not honour tree NOT_BUILD')
    # receipt-walk-tree-not-build: the module walk stops at the keyed tree's NOT_BUILD too. A branch adds a NOT_BUILD
    # module that build_game.py imports and that imports session.py inside a function; main (whose NOT_BUILD lacks the
    # module) and the worktree (whose NOT_BUILD has it) must key that tree alike.
    nb_mod, nb_rule = 'tools/receipt_selftest_nb.py', "'tools/receipt_selftest_nb.py', "
    assert "NOT_BUILD = (" in head_bs and nb_mod not in buildstamp.NOT_BUILD
    nb_files = {nb_mod: 'def f():\n    import session\n',
                'tools/build_game.py': _git('show', 'HEAD:tools/build_game.py', cwd=cwd) + '\nimport receipt_selftest_nb\n'}
    nb_plain = _commit(sbase, nb_files, cwd)
    nb_tree = _commit(sbase, dict(nb_files, **{'tools/buildstamp.py': head_bs.replace(
        "NOT_BUILD = (", "NOT_BUILD = (" + nb_rule, 1)}), cwd)
    main_keys = [key(nb_tree, cwd, game=g) for g in both]
    saved_nb = buildstamp.NOT_BUILD
    buildstamp.NOT_BUILD = (nb_mod,) + saved_nb            # the branch's own code running in its worktree
    try:
        own_keys = [key(nb_tree, cwd, game=g) for g in both]
    finally:
        buildstamp.NOT_BUILD = saved_nb
    walked = set().union(*buildstamp.game_modules(nb_tree, cwd).values())
    unruled = set().union(*buildstamp.game_modules(nb_plain, cwd).values())
    wt_ok = main_keys == own_keys and 'tools/session.py' not in walked and 'tools/session.py' in unruled
    print(('ok   ' if wt_ok else 'FAIL ') + "the module walk stops at the tree's own NOT_BUILD")
    if not wt_ok:
        fails.append(f'receipt-walk-tree-not-build: main keys {main_keys} vs own {own_keys}; session.py walked: '
                     f'{"tools/session.py" in walked} (without the rule: {"tools/session.py" in unruled})')
    # gate-lib-runner-run-tools: a branch that adds a RUN_TOOLS prefix (with the tool) or a top-level INPUTS folder
    # (as art/items3d) is gated, and its worktree receipt, keyed under the branch's rules, matches at finish.
    rt_path, rt_rule = 'tools/receipt_selftest_runtool.py', "'tools/receipt_selftest_runtool'"
    in_path, in_rule = 'art/receipt_selftest_in/a.txt', "'art/receipt_selftest_in'"
    for name, path, const, rule in (('a RUN_TOOLS prefix', rt_path, 'RUN_TOOLS = (', rt_rule),
                                    ('a top-level INPUTS folder', in_path, 'INPUTS = (', in_rule)):
        assert const in head_bs, const
        plain = _commit(sbase, {path: 'x = 1\n', verified: task('verify_none: tooling only\n')}, cwd)
        ruled = _commit(plain, {'tools/buildstamp.py': head_bs.replace(const, const + rule + ', ', 1)}, cwd)
        if path not in [p for p in _git('ls-tree', '-r', '--name-only', ruled, cwd=cwd).split()
                        if in_scope(p, modules, tree_rules(ruled, cwd))]:
            fails.append(f'{name}: the branch rule does not scope {path}')
        if touched_games(sbase, plain, both, cwd):
            fails.append(f'{name}: {path} is in scope without the rule (the case tests nothing)')
        expect(f'a branch adding {name} needs a receipt', ruled, False, has='no suite receipt', main=sbase)
        rc_ruled = dict(good, key=key(_git('rev-parse', f'{ruled}^{{tree}}', cwd=cwd).strip(), cwd))
        expect(f'a branch adding {name} merges on its worktree receipt', ruled, True, rc_ruled, main=sbase)
        expect(f'a later edit under {name} makes that receipt stale', _commit(ruled, {path: 'x = 2\n'}, cwd),
               False, rc_ruled, has='stale', main=sbase)
    # receipt-tools-non-build-scope: non-build tools/blender/*.py scripts are out of scope while RUN_TOOLS and build
    # modules stay in scope.
    bl_ok = (not in_scope('tools/blender/render_sprites.py', modules)
             and in_scope('tools/harness.py', modules)
             and in_scope(translator, modules))
    print(('ok   ' if bl_ok else 'FAIL ') + 'tools/blender/*.py is out of scope while RUN_TOOLS and build modules stay in scope')
    if not bl_ok:
        fails.append('receipt-tools-non-build-scope: unexpected in_scope result for blender/harness/translator')
    # suite-flaky-quarantine: quarantined failures/flakes are noted and never refuse, unless named in verify:
    q_json = json.dumps({'sc_b': {'since': '2026-12-07', 'task': 'fix-b', 'why': 'load timeout'}}) + '\n'
    q_code = _commit(code, {QUARANTINE_REL: q_json}, cwd)
    q_bad = dict(bad, key=key(q_code, cwd))
    expect('quarantined failure does not refuse', q_code, True, q_bad, has='quarantined failure', main=sbase)
    q_flaky = dict(good, key=key(q_code, cwd), results={'sc_smoke': 'PASS', 'sc_a': 'PASS', 'sc_b': 'FAIL'}, flaky=['sc_b'])
    expect('quarantined flaky is noted', q_code, True, q_flaky, has='quarantined flaky', main=sbase)
    q_vfail = _commit(q_code, {verified: task('verify: [sc_b]\n')}, cwd)
    expect('quarantined verify failure still refuses', q_vfail, False,
           dict(bad, key=key(q_vfail, cwd)), has='verify: sc_b fails', main=sbase)
    q_base = _commit(sbase, {QUARANTINE_REL: q_json}, cwd)
    expect('quarantine added on main applies to an older branch', code, True, bad,
           has='quarantined failure', main=q_base)
    shutil.rmtree(out, ignore_errors=True)
    print('receipt selftest: ' + ('OK' if not fails else f'{len(fails)} FAILED\n' + '\n'.join(fails)))
    return 1 if fails else 0


def _cli(argv):
    if argv == ['--selftest']:
        return selftest()
    if argv and argv[0] == '--flaky':
        days, i = FLAKY_DAYS, 1
        while i < len(argv):
            if argv[i] == '--days' and i + 1 < len(argv):
                try:
                    days = int(argv[i + 1])
                except ValueError:
                    sys.exit(f'--days expects an integer, got {argv[i + 1]!r}')
                i += 2
            else:
                sys.exit(f'unknown argument: {argv[i]}\n' + __doc__)
        return report_flaky(days=days)
    if argv and argv[0] == '--loosened' and len(argv) <= 2:
        print('\n'.join(loosened('main', *(argv[1:] or ['HEAD']), cwd=paths.CHECKOUT)) or '(none found)')
        return 0
    if len(argv) == 2 and argv[0] == '--evidence':
        import mainbuild
        print(evidence(argv[1], [lay.name for lay in mainbuild.games()]))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(_cli(sys.argv[1:]))
