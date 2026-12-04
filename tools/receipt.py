"""Suite receipts (finish-suite-gate): `harness.py --all [--ds2]` writes build/receipt-<game>.json in its checkout;
`session.py finish` refuses to merge a branch that changes the game or its tests unless each touched game has a
receipt whose key matches the branch tip and whose failures all fail in main's baseline too.

The key hashes the git blobs of the paths in scope (build inputs as buildstamp judges them, tests/, the run tools
such as harness.py), taken from the working tree when the suite ran and from the branch tip at finish, so a later
commit that only edits .okf/, docs or workflow tools keeps the receipt valid.

    python tools/receipt.py --selftest    throwaway commits (no checkout, no branch) through check()
"""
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

TOP = ('gemrb', 'patches', 'tests')


def _git(*args, cwd=paths.CHECKOUT, env=None, check=True):
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, env=env, errors='replace')
    if check and r.returncode:
        raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def in_scope(path, modules):
    """A path whose change asks for a suite run: gemrb/, patches/, tests/, a tools/ build input or run tool."""
    import buildstamp
    if path.split('/')[0] in TOP:
        return True
    if path.startswith('tools/'):
        return buildstamp._is_input(path, modules) or path.startswith(buildstamp.RUN_TOOLS)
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


def key(tree, cwd=paths.CHECKOUT, modules=None):
    """sha256 over 'mode sha path' of every in-scope blob of `tree` (a tree or commit id)."""
    import buildstamp
    modules = buildstamp.build_modules() if modules is None else modules
    h = hashlib.sha256()
    for line in _git('ls-tree', '-r', '--full-tree', tree, cwd=cwd).splitlines():
        meta, path = line.split('\t', 1)
        if in_scope(path, modules):
            mode, _, sha = meta.split()
            h.update(f'{mode} {sha} {path}\n'.encode())
    return h.hexdigest()


def receipt_file(game, out=paths.OUT):
    return os.path.join(out, f'receipt-{game}.json')


def write(game, results, flaky, summary):
    """harness.py --all (the whole suite of `game`): results {scenario: True/False on its first run}."""
    data = {'game': game, 'key': key(worktree_tree()), 'at': time.strftime('%Y-%m-%d %H:%M:%S'),
            'head': _git('rev-parse', 'HEAD').strip(), 'summary': summary.strip(),
            'results': {n: 'PASS' if ok else 'FAIL' for n, ok in sorted(results.items())},
            'flaky': sorted(flaky), 'failed': sorted(n for n, ok in results.items() if not ok and n not in flaky)}
    os.makedirs(paths.OUT, exist_ok=True)
    with open(receipt_file(game), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    return data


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


def _scenario_game(rev, path, cwd):
    try:
        return json.loads(_git('show', f'{rev}:{path}', cwd=cwd)).get('game', 'ds1')
    except (RuntimeError, ValueError, AttributeError):
        return None


def touched_games(base, rev, games, cwd=paths.MAIN, modules=None):
    """Which of `games` (names) the diff base...rev asks a receipt for: a scenario file its own game, any other
    in-scope path all of them. Empty: a docs/tasks/workflow-only branch."""
    import buildstamp
    modules = buildstamp.build_modules() if modules is None else modules
    hit = set()
    for f in _git('diff', '--name-only', f'{base}...{rev}', cwd=cwd).split():
        if not in_scope(f, modules):
            continue
        g = _scenario_game(rev, f, cwd) if f.startswith('tests/scenarios/') and f.endswith('.json') else None
        hit |= set(games) if g is None else {g} & set(games)
    return [g for g in games if g in hit]


def check(base, rev, slug, out, games, baselines, cwd=paths.MAIN, modules=None, harness_cmd=None):
    """Problems (empty: may merge) and notes for merging `rev` onto `base`. `out`: the worktree's build/ holding the
    receipts; `games`: names main keeps built; `baselines`: {game: main's baseline dict or None}."""
    import buildstamp
    modules = buildstamp.build_modules() if modules is None else modules
    harness_cmd = harness_cmd or (lambda g: 'tools/harness.py --all' + ('' if g == 'ds1' else ' --' + g))
    need = touched_games(base, rev, games, cwd, modules)
    if not need:
        return [], ['no suite receipt needed: the branch changes no build input, test or run tool']
    problems, notes, results = [], [], {}
    want = key(rev, cwd, modules)
    for g in need:
        run = f'run `{harness_cmd(g)}` in the worktree (after its build), commit, then finish again'
        try:
            r = json.load(open(receipt_file(g, out), encoding='utf-8'))
        except (OSError, ValueError):
            problems.append(f'{g}: no suite receipt ({receipt_file(g, out)}): {run}')
            continue
        if r.get('key') != want:
            problems.append(f'{g}: the suite receipt of {r.get("at")} is stale (the game, tests or harness changed '
                            f'since): {run}')
            continue
        base_failed = set((baselines.get(g) or {}).get('failed') or [])
        new = [n for n in r.get('failed', []) if n not in base_failed]
        if new:
            problems.append(f'{g}: failing and not failing in main\'s baseline: {", ".join(new)} (fix them, then '
                            f'{run})')
        old = [n for n in r.get('failed', []) if n in base_failed]
        if old:
            notes.append(f'{g}: accepted failures (they fail in main\'s baseline too): {", ".join(old)}')
        if r.get('flaky'):
            notes.append(f'{g}: flaky (passed only on rerun): {", ".join(r["flaky"])}')
        for n, v in r.get('results', {}).items():
            results[n] = 'PASS' if (v == 'PASS' or n in r.get('flaky', [])) else 'FAIL'
    try:
        text = _git('show', f'{rev}:.okf/tasks/{slug}.md', cwd=cwd)
    except RuntimeError:
        text = ''
    verify, none = task_verify(text)
    if not verify and not none:
        problems.append(f'task {slug} has no `verify: [scenario, ...]` (the scenarios that prove it) and no '
                        f'`verify_none: <reason>` line: add one to its task file and commit')
    for n in verify:
        if n not in results:
            problems.append(f'verify: {n} is in no receipt of {", ".join(need)} (a scenario of an untouched game, '
                            f'or misspelt?)')
        elif results[n] != 'PASS':
            problems.append(f'verify: {n} fails in the receipt')
    return problems, notes


def log_flaky(slug, out, games, logfile):
    """Append 'date slug game scenario' for each flaky scenario of the receipts in `out`."""
    lines = []
    for g in games:
        try:
            r = json.load(open(receipt_file(g, out), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        lines += [f'{time.strftime("%Y-%m-%d %H:%M")} {slug} {g} {n}\n' for n in r.get('flaky', [])]
    if lines:
        os.makedirs(os.path.dirname(logfile), exist_ok=True)
        with open(logfile, 'a', encoding='utf-8') as f:
            f.writelines(lines)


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

    def expect(name, rev, ok, receipt=None, baseline=None, has=''):
        for g in ('ds1', 'ds2'):
            p = receipt_file(g, out)
            if os.path.exists(p):
                os.remove(p)
        if receipt:
            with open(receipt_file('ds1', out), 'w', encoding='utf-8') as f:
                json.dump(receipt, f)
        probs, notes = check(base, rev, slug, out, ['ds1'], {'ds1': baseline}, cwd, modules)
        if (not probs) != ok or (has and has not in '\n'.join(probs + notes)):
            fails.append(f'{name}: expected {"merge" if ok else "refusal"}{" with " + repr(has) if has else ""}, '
                         f'got problems={probs} notes={notes}')
        print(('ok   ' if len(fails) == n0[0] else 'FAIL ') + name)
        n0[0] = len(fails)
    n0 = [0]

    verified = f'.okf/tasks/{slug}.md'
    docs = _commit(base, {'.okf/tasks/receipt-selftest-note.md': 'just docs\n'}, cwd)
    expect('docs-only branch merges without a receipt', docs, True, has='no suite receipt needed')
    code = _commit(base, {translator: _git('show', f'HEAD:{translator}', cwd=cwd) + '\n# selftest\n',
                          verified: task('verify: [sc_a]\n')}, cwd)
    k = key(code, cwd, modules)
    good = {'key': k, 'at': 'now', 'results': {'sc_a': 'PASS', 'sc_b': 'PASS'}, 'failed': [], 'flaky': []}
    expect('translator change without a receipt is refused', code, False, has='no suite receipt')
    expect('stale receipt is refused', code, False, dict(good, key='0' * 64), has='stale')
    expect('passing receipt with a matching key merges', code, True, good)
    bad = dict(good, results={'sc_a': 'PASS', 'sc_b': 'FAIL'}, failed=['sc_b'])
    expect('a failure not in main\'s baseline is refused', code, False, bad, {'failed': []}, has='sc_b')
    expect('a failure main\'s baseline shares is accepted', code, True, bad, {'failed': ['sc_b']}, has='accepted')
    flaky = dict(good, results={'sc_a': 'FAIL', 'sc_b': 'PASS'}, flaky=['sc_a'])
    expect('flaky verify scenario passes and is noted', code, True, flaky, has='flaky')
    later = _commit(code, {'.okf/tasks/receipt-selftest-note.md': 'docs after the suite\n'}, cwd)
    expect('a docs-only commit after the suite keeps the receipt', later, True, good)
    nov = _commit(base, {translator: _git('show', f'HEAD:{translator}', cwd=cwd) + '\n# selftest\n',
                         verified: task('')}, cwd)
    expect('no verify and no verify_none is refused', nov, False, dict(good, key=key(nov, cwd, modules)),
           has='verify_none')
    vnone = _commit(nov, {verified: task('verify_none: tooling only\n')}, cwd)
    expect('verify_none accepted', vnone, True, dict(good, key=key(vnone, cwd, modules)))
    vfail = _commit(nov, {verified: task('verify:\n  - sc_b\n')}, cwd)
    expect('a failing verify scenario is refused', vfail, False,
           dict(bad, key=key(vfail, cwd, modules)), {'failed': ['sc_b']}, has='verify: sc_b fails')
    vmiss = _commit(nov, {verified: task('verify: [sc_zz]\n')}, cwd)
    expect('a verify scenario missing from the receipt is refused', vmiss, False,
           dict(good, key=key(vmiss, cwd, modules)), has='sc_zz')
    assert task_verify('verify: [a, "b"]\n') == (['a', 'b'], None)
    shutil.rmtree(out, ignore_errors=True)
    print('receipt selftest: ' + ('OK' if not fails else f'{len(fails)} FAILED\n' + '\n'.join(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(selftest() if sys.argv[1:] == ['--selftest'] else (print(__doc__) or 2))
