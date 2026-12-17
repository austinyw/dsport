r"""Which sources a build was made from, so a stale build says so instead of crashing in the user's hands.

A stamp maps each build input file (tools/, gemrb/, patches/, working-tree content, untracked files included,
ignored ones not) to its git blob id. build_game.py writes one per stage, from a snapshot
taken when it starts (before its imports), so the stamp names what the build read, not what is on disk at its end:
  WORK/ds1/buildstamp-a.json      Stage A (the extracted sources: depend on tools/ only)
  OUT/BUILD_STAMP.json            Stage B (the game: all inputs now, plus Stage A's stamp under "a")
The DS2 game (build_ds2.py) has its own pair, WORK/ds2/buildstamp-a.json and OUT/BUILD_STAMP-ds2.json
(paths.Layout.stamp_a / stamp_b); write_a, write_b and stale take the layout, DS1 by default.
stale() compares them with this checkout; harness.py refuses a stale build and session.py finish rebuilds main.
A worktree whose Stage A was seeded from main (session.seed_work writes WORK/<game>/seed.json: the seeded stamp's
id and the branch's fork point) judges Stage A against its own branch: tools/ changes main made before the fork
do not ask for `ab`, only those the branch made since (stage-a-last-good-seed, 2026-12-12).

usage: buildstamp.py [--ds2] [--quiet]   prints "build fresh" or "STALE: ..." (exit 1) for this checkout's build
"""
import hashlib, json, os, posixpath, shutil, subprocess, sys, tempfile

import paths

# art/items3d: the rendered item icons items.py reads (items3d-icons); art/ui3d: the rendered UI panels and buttons
# the UI tools take through ui3d.swap (ui3d-panels); the rest of art/ is no build input
INPUTS = ('tools', 'gemrb', 'patches', 'art/items3d', 'art/ui3d')
# folders no build reads but only a built game runs: a change to them asks for a suite run like an input does
SUITE_ONLY = ('tests',)
# Suite scope rules (gate-lib-runner-run-tools): INPUTS, SUITE_ONLY, NOT_BUILD and RUN_TOOLS. receipt.key() reads
# these from the keyed tree's own copy of this file, so a branch that changes one still matches its receipt at finish.
SCOPE_RULES = ('INPUTS', 'SUITE_ONLY', 'NOT_BUILD', 'RUN_TOOLS')


def in_top(path, inputs=None, suite_only=None):
    """`path` lies in a non-tools INPUTS folder or a SUITE_ONLY folder (gemrb/, patches/, art/items3d/, art/ui3d/, tests/)."""
    dirs = [d for d in (INPUTS if inputs is None else inputs) if d != 'tools']
    dirs += list(SUITE_ONLY if suite_only is None else suite_only)
    return any(path == d or path.startswith(d + '/') for d in dirs)
# A tools/*.py file is a build input only if build_game.py or build_ds2.py imports it, directly or through other
# modules (build_modules(): found from the source, so a new test or dev tool never triggers a rebuild). Other files
# under tools/ count, except these, which no build reads; the two .py ones are imported but do not shape the output.
NOT_BUILD = ('tools/buildstamp.py', 'tools/buildlock.py', 'tools/run_capture.ps1', 'tools/tracy/',
             'tools/lib_ticks/')
TOOLS = os.path.join(paths.CHECKOUT, 'tools')
BUILD_ENTRIES = ('tools/build_game.py', 'tools/build_ds2.py')
GUI_PREFIX = 'gemrb/GUIScripts/'   # the harness syncs these into a build itself
STAMP_A = paths.DS1.stamp_a
STAMP_B = paths.DS1.stamp_b
# GemRB demo files Stage A reads (build_game.extract, actors, creature_spells, translate.bafbuild): another GemRB
# install with other copies of these needs Stage A again; otherwise only Stage B depends on the install.
DEMO_A_INPUTS = ('dialog.tlk', 'override/rabbit.cre')


def _git(*args, env=None):
    r = subprocess.run(['git', *args], cwd=paths.CHECKOUT, capture_output=True, text=True, env=env)
    if r.returncode:
        raise RuntimeError(f'git {" ".join(args)}: {r.stderr.strip()}')
    return r.stdout


def _module_file(name, base, exists):
    """'a.b' -> 'tools/a/b.py' (or its package __init__), looked up under base (a repo path), then tools/; None if
    not ours. `exists(repo_path)` says whether a file is there."""
    for root in (base, 'tools'):
        p = posixpath.join(root, *name.split('.'))
        for f in (p + '.py', posixpath.join(p, '__init__.py')):
            f = posixpath.normpath(f)
            if not f.startswith('../') and exists(f):
                return f
    return None


def _tree_files(tree, cwd):
    """{repo path: text} of every tools/**/*.py blob of git `tree` (a tree or commit id), read in one cat-file."""
    blobs = []
    for line in subprocess.run(['git', 'ls-tree', '-r', '--full-tree', tree, '--', 'tools'], cwd=cwd,
                               capture_output=True, text=True, check=True, errors='replace').stdout.splitlines():
        meta, path = line.split('\t', 1)
        if path.endswith('.py') and meta.split()[1] == 'blob':
            blobs.append((path, meta.split()[2]))
    out = subprocess.run(['git', 'cat-file', '--batch'], cwd=cwd, input=''.join(s + '\n' for _, s in blobs).encode(),
                         capture_output=True, check=True).stdout
    files, i = {}, 0
    for path, _ in blobs:
        nl = out.index(b'\n', i)
        size = int(out[i:nl].split()[2])
        files[path] = out[nl + 1:nl + 1 + size].decode('utf-8', 'replace')
        i = nl + 1 + size + 1
    return files


def _is_non_runtime(node):
    """True for `if __name__ == '__main__':` and `def selftest` blocks, which no build executes when importing."""
    import ast
    if isinstance(node, ast.FunctionDef) and node.name == 'selftest':
        return True
    return (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name) and node.test.left.id == '__name__')


def _walk_runtime(node):
    """ast.walk(node), skipping __main__ guards and selftest() helpers."""
    import ast
    stack = [node]
    while stack:
        cur = stack.pop()
        if _is_non_runtime(cur):
            continue
        yield cur
        stack.extend(ast.iter_child_nodes(cur))


def _import_files(node, base, exists):
    """Repo paths under tools/ (including package __init__.py files) imported by an ast.Import / ast.ImportFrom."""
    import ast
    names = []
    if isinstance(node, ast.Import):
        names = [(a.name, base) for a in node.names]
    elif isinstance(node, ast.ImportFrom):
        b = base
        for _ in range(max(node.level - 1, 0)):
            b = posixpath.dirname(b)
        mod = node.module or ''
        if mod:
            names.append((mod, b))
        names += [((mod + '.' if mod else '') + a.name, b) for a in node.names]   # from pkg import module
    out = []
    for name, b in names:
        parts = name.split('.')
        for i in range(1, len(parts) + 1):        # each package on the way runs its __init__
            f = _module_file('.'.join(parts[:i]), b, exists)
            if f and f.startswith('tools/'):
                out.append(f)
    return out


def _tree_reader(tree, cwd):
    if tree is None:
        return (lambda rel: os.path.isfile(os.path.join(paths.CHECKOUT, rel)),
                lambda rel: open(os.path.join(paths.CHECKOUT, rel), encoding='utf-8').read())
    files = _tree_files(tree, cwd or paths.CHECKOUT)
    return files.__contains__, files.__getitem__


def build_modules(entries=BUILD_ENTRIES, tree=None, cwd=None):
    """Repo paths of the tools/*.py files the build entry points (build_game.py, build_ds2.py) import, transitively:
    every import statement in each file counts (function-local ones too), plus the __init__.py of each package on the
    way. `tree` (a git tree or commit id, read in `cwd`, default this checkout): the modules of that tree instead of
    the working tree, so a branch that adds a module scopes it the same way in its worktree and at finish."""
    import ast
    exists, read = _tree_reader(tree, cwd)
    todo, seen = list(entries), set()
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        base = posixpath.dirname(rel)
        try:
            tree_ = ast.parse(read(rel), rel)
        except (OSError, KeyError, SyntaxError, ValueError):
            continue                          # a missing or broken file: its importer's change already shows
        for node in ast.walk(tree_):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                todo.extend(_import_files(node, base, exists))
    return seen


def stage_a_modules(lay=None, tree=None, cwd=None):
    """Repo paths of the tools/*.py files Stage A (`extract()`) imports for `lay` (DS1, DS2, or both when None).
    Walks only functions/classes reachable from `extract` in the entry script(s), skipping `__main__` guards and
    `selftest()` helpers, so Stage B-only compilers (plain/baf.py, check_anims.py, resolution.py, pregens.py) and
    the other game's Stage A modules are excluded (seed-gap-stage-a-only-modules)."""
    import ast
    exists, read = _tree_reader(tree, cwd)
    fn_queue = []
    if lay is None or lay.name == 'ds1':
        fn_queue.append(('tools/build_game.py', ('extract',)))
    if lay is None or lay.name == 'ds2':
        fn_queue.append(('tools/build_ds2.py', ('extract',)))
    todo, seen, seen_entries = [], set(), set()
    while fn_queue:
        rel, start_fns = fn_queue.pop()
        seen.add(rel)
        base = posixpath.dirname(rel)
        try:
            tree_ = ast.parse(read(rel), rel)
        except (OSError, KeyError, SyntaxError, ValueError):
            continue
        a2f, from_entry = {}, {}
        for node in tree_.body:
            if isinstance(node, ast.Import):
                for a in node.names:
                    files = _import_files(ast.Import(names=[a]), base, exists)
                    if files:
                        a2f[a.asname or a.name.split('.')[0]] = files
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ''
                mod_files = _import_files(ast.ImportFrom(module=mod, names=[ast.alias(name='*')], level=node.level),
                                          base, exists) if mod else []
                for a in node.names:
                    local = a.asname or a.name
                    sub = _import_files(ast.ImportFrom(module=mod, names=[a], level=node.level), base, exists)
                    if mod_files and mod_files[-1] in BUILD_ENTRIES and sub == mod_files:
                        from_entry[local] = (mod_files[-1], a.name)
                    elif sub:
                        a2f[local] = sub
        defs = {n.name: n for n in tree_.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        q, done = list(start_fns), set()
        while q:
            fn = q.pop()
            if fn in done or fn not in defs:
                continue
            done.add(fn)
            for n in _walk_runtime(defs[fn]):
                if isinstance(n, ast.Name):
                    if n.id in defs and n.id not in done:
                        q.append(n.id)
                    if n.id in a2f:
                        todo.extend(a2f[n.id])
                    if n.id in from_entry and from_entry[n.id] not in seen_entries:
                        seen_entries.add(from_entry[n.id])
                        fn_queue.append((from_entry[n.id][0], (from_entry[n.id][1],)))
                elif isinstance(n, (ast.Import, ast.ImportFrom)):
                    todo.extend(_import_files(n, base, exists))
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        base = posixpath.dirname(rel)
        try:
            tree_ = ast.parse(read(rel), rel)
        except (OSError, KeyError, SyntaxError, ValueError):
            continue
        for node in _walk_runtime(tree_):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                todo.extend(_import_files(node, base, exists))
    return seen


def _is_input(path, modules):
    if path.startswith(NOT_BUILD):
        return False
    if path.startswith('tools/') and path.endswith('.py'):
        return path in modules
    return True


# tools that are no build input but are only checked by running GemRB (or rendering what it shows)
RUN_TOOLS = ('tools/harness.py', 'tools/play2scenario.py', 'tools/gemrb_', 'tools/sdl_hidden_probe.py',
             'tools/visible_watch.py', 'tools/blender/',
             'tools/lib_ticks')     # lib_ticks.py and lib_ticks/: the logic runner of "runner": "lib" scenarios


def touched_inputs(touches, modules=None):
    """Which entries of a task's `touches` make the session build and run the game (scoped-baseline): build inputs
    (gemrb/, patches/, tools/ files the build reads, or a tools/ folder holding one), scenarios (tests/: a
    scenario only runs on a built game) and RUN_TOOLS. '.okf/', other dev tools, gemrb-wt/ and other paths do
    not. Notes after a space ('tools/ (new test script)') and globs ('gemrb/override/*.2da') are cut off.
    modules: build_modules() when the caller already has it (session.start checks many tasks)."""
    hits = []
    for t in touches:
        p = t.split(' ')[0].split('*')[0].replace('\\', '/').lstrip('./').rstrip('/')
        if not p:
            continue
        if in_top(p):
            hits.append(t)
        elif p == 'tools' or p.startswith('tools/'):
            if modules is None:
                modules = build_modules()
            files = _git('ls-files', '--', p).split() or [p]       # a new file: judged by its own name
            if any(_is_input(f, modules) or f.startswith(RUN_TOOLS) for f in files):
                hits.append(t)
    return hits


_HAS_GIT = None


def has_git():
    """True if paths.CHECKOUT is the top of a git work tree; an unpacked release (no .git) is not, even when it sits
    inside another repository's folder, and is stamped without git."""
    global _HAS_GIT
    if _HAS_GIT is None:
        try:
            top = _git('rev-parse', '--show-toplevel').strip()
            _HAS_GIT = os.path.normcase(os.path.abspath(top)) == os.path.normcase(os.path.abspath(paths.CHECKOUT))
        except (OSError, RuntimeError):
            _HAS_GIT = False
    return _HAS_GIT


def _blob_id(data):
    import hashlib
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()


def _current_nogit():
    """current() for a release copy: the same {path: blob id} (git's blob hash, so a stamp reads alike), from a walk
    of the input folders; caches (__pycache__, *.pyc) are skipped as git's ignore rules would."""
    files, modules = {}, build_modules()
    for d in INPUTS:
        for root, dirs, names in os.walk(os.path.join(paths.CHECKOUT, d)):
            dirs[:] = sorted(x for x in dirs if x != '__pycache__')
            for n in sorted(names):
                if n.endswith('.pyc'):
                    continue
                full = os.path.join(root, n)
                rel = os.path.relpath(full, paths.CHECKOUT).replace(os.sep, '/')
                if _is_input(rel, modules):
                    with open(full, 'rb') as f:
                        files[rel] = _blob_id(f.read())
    return files


def current():
    """{path: blob id} of the build inputs as they are on disk (a scratch index, so the real one is untouched)."""
    if not has_git():
        return _current_nogit()
    real = _git('rev-parse', '--path-format=absolute', '--git-path', 'index').strip()
    fd, idx = tempfile.mkstemp(prefix='dsstamp-', suffix='.idx')
    os.close(fd)
    try:
        if os.path.isfile(real):
            shutil.copyfile(real, idx)          # starts from the real index: only changed files get hashed
        else:
            os.remove(idx)
        env = dict(os.environ, GIT_INDEX_FILE=idx)
        dirs = [d for d in INPUTS if os.path.isdir(os.path.join(paths.CHECKOUT, d))]
        _git('add', '-A', '--', *dirs, env=env)
        tree = _git('write-tree', env=env).strip()
        out = _git('ls-tree', '-r', tree, '--', *dirs)
    finally:
        if os.path.exists(idx):
            os.remove(idx)
    files = {}
    modules = build_modules()
    for line in out.splitlines():
        meta, path = line.split('\t', 1)
        if _is_input(path, modules):
            files[path] = meta.split()[2]
    return files


def head():
    """The short commit id, or 'release' in a copy without git (an unpacked release)."""
    return _git('rev-parse', '--short', 'HEAD').strip() if has_git() else 'release'


def _read(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


SEED = 'seed.json'      # beside the Stage A stamp in a seeded worktree's WORK/<game>


def stamp_id(stamp):
    """A short id of a Stage A stamp, so a seed record knows whether the stamp it seeded is still the one in place."""
    return hashlib.sha1(json.dumps(stamp, sort_keys=True).encode()).hexdigest()[:16]


def tree_blobs(commit, prefix='tools'):
    """{path: blob id} of the files under prefix at commit."""
    out = {}
    for line in _git('ls-tree', '-r', commit, '--', prefix).splitlines():
        meta, p = line.split('\t', 1)
        out[p] = meta.split()[2]
    return out


def seeded_own(a, cur, da, lay=paths.DS1):
    """For a worktree seeded from main: (fork, the paths of da the branch itself changed since its fork point).
    None when Stage A was not seeded, or was rebuilt since (the stamp is no longer the seeded one)."""
    seed = _read(os.path.join(os.path.dirname(lay.stamp_a), SEED))
    if not seed or seed.get('a') != stamp_id(a) or not seed.get('fork'):
        return None
    try:
        fork = tree_blobs(seed['fork'])
    except RuntimeError:                       # the fork commit is gone: judge strictly
        return None
    return seed['fork'], [p for p in da if cur.get(p) != fork.get(p)]


def seed_gap(lay=paths.DS1):
    """For a worktree whose Stage A is still the one seeded from main: (the seeded stamp's commit, {scenario name:
    (commit, Stage A input)}) for each scenario that a first-parent commit of main between that Stage A and the
    branch's fork changed together with a tools/ file that Stage A read (its stamp's `files`). Such a scenario can
    fail only because the seeded Stage A predates that tools/ change (stage-a-seed-gap-fail-hint, 2026-12-12); stale()
    still trusts the seed, since judging it against the fork would undo most seeds. None when not seeded, rebuilt
    since, or git cannot tell."""
    a = _read(lay.stamp_a)
    seed = _read(os.path.join(os.path.dirname(lay.stamp_a), SEED))
    if not a or not seed or seed.get('a') != stamp_id(a) or not seed.get('from') or not seed.get('fork'):
        return None
    mods_a = stage_a_modules(lay)
    inputs = {p for p in a.get('files', {})
              if p.startswith('tools/') and (not p.endswith('.py') or p in mods_a)}
    try:   # merges diffed against their first parent: what the merge brought into main
        log = _git('log', '--first-parent', '--diff-merges=first-parent', '--name-only', '--format=%x00%h',
                   f'{seed["from"]}..{seed["fork"]}')
    except RuntimeError:
        return None
    gap = {}
    for chunk in reversed(log.split('\x00')[1:]):          # oldest first: the first commit that changed it is named
        lines = [l for l in chunk.splitlines() if l]
        commit, names = lines[0], lines[1:]
        tools = sorted((p for p in names if p in inputs), key=lambda p: (p.startswith('tools/plain/'), p))
        if not tools:
            continue
        for p in names:
            if p.startswith('tests/scenarios/') and p.endswith('.json'):
                gap.setdefault(posixpath.splitext(posixpath.basename(p))[0], (commit, tools[0]))
    return seed['from'], gap


def seed_gap_lines(failed, lay=paths.DS1):
    """`stale seed: ...` lines for the scenarios of `failed` in seed_gap(lay), and their names."""
    sg = seed_gap(lay)
    if not sg:
        return [], []
    frm, gap = sg
    hit = [n for n in failed if n in gap]
    return [f'stale seed: {n} changed in {gap[n][0]} with {gap[n][1]}; Stage A is from {frm}' for n in hit], hit


def _write(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=0, sort_keys=True)


def clear(p):
    if os.path.exists(p):
        os.remove(p)


def demo_inputs():
    """{file: sha1 or None} of the GemRB demo files Stage A reads (DEMO_A_INPUTS)."""
    import hashlib
    out = {}
    for f in DEMO_A_INPUTS:
        try:
            out[f] = hashlib.sha1(open(os.path.join(paths.DEMO, f), 'rb').read()).hexdigest()
        except OSError:
            out[f] = None
    return out


def snapshot():
    """The sources as they are now. build_game.py takes one before it imports the translator and stamps each stage
    with it: a file changed while the build runs (a merge into main mid-build) then leaves the build STALE.
    gemrb and demo: the GemRB install ($DS_GEMRB) Stage B deployed and the demo files Stage A read, so switching
    GemRB asks for b alone unless those demo files differ."""
    return {'commit': head(), 'files': current(), 'gemrb': paths.GEMRB, 'demo': demo_inputs()}


def write_a(snap=None, lay=paths.DS1):
    _write(lay.stamp_a, dict(snap or snapshot()))


def write_b(snap=None, lay=paths.DS1):
    _write(lay.stamp_b, dict(snap or snapshot(), a=_read(lay.stamp_a)))


def _diff(old, new, prefix=''):
    """Paths whose blob differs. A path only the old stamp has counts if it was deleted, not if it still exists but
    is no input now: a stamp written under an older input rule must not read as a change."""
    keys = {k for k in set(old) | set(new) if k.startswith(prefix)}
    return sorted(k for k in keys if old.get(k) != new.get(k)
                  and not (k not in new and os.path.exists(os.path.join(paths.CHECKOUT, k))))


def stale(ignore_gui=False, lay=paths.DS1):
    """None if this checkout's build of game `lay` matches its sources, else {'stage': 'ab' | 'b', 'why': text}.
    stage = what a rebuild needs. ignore_gui: GUIScripts changes alone do not count (the harness syncs them)."""
    if not os.path.isfile(os.path.join(lay.src, 'game.yaml')):
        return {'stage': 'ab', 'why': f'no Stage A output in {lay.src}'}
    cur = current()
    a = _read(lay.stamp_a)
    if not a:
        return {'stage': 'ab', 'why': 'Stage A output has no stamp (built before buildstamp.py)'}
    da = _diff(a['files'], cur, 'tools/')
    seeded = seeded_own(a, cur, da, lay) if da else None
    if seeded and seeded[1]:
        return {'stage': 'ab', 'why': f'the branch changed Stage A inputs since its fork ({seeded[0][:8]}; Stage A '
                                      f'seeded from main\'s {a["commit"]}): {_few(seeded[1])}'}
    if da and not seeded:
        return {'stage': 'ab', 'why': f'tools changed since Stage A ({a["commit"]}): {_few(da)}'}
    if a.get('demo') is not None and a['demo'] != demo_inputs():
        return {'stage': 'ab', 'why': f'GemRB demo files Stage A read differ in {paths.GEMRB} '
                                      f'(Stage A used {a.get("gemrb")})'}
    b = _read(lay.stamp_b)
    if not b:
        return {'stage': 'b', 'why': f'no game stamp {lay.stamp_b} (built before buildstamp.py, or never built)'}
    if (b.get('a') or {}).get('files') != a['files']:
        return {'stage': 'b', 'why': 'Stage A was rerun after the game was compiled'}
    if b.get('gemrb') and os.path.normcase(b['gemrb']) != os.path.normcase(paths.GEMRB):
        return {'stage': 'b', 'why': f'built for GemRB {b["gemrb"]}, $DS_GEMRB is now {paths.GEMRB}'}
    db = [p for p in _diff(b['files'], cur) if not (ignore_gui and p.startswith(GUI_PREFIX))]
    if db:
        return {'stage': 'b', 'why': f'sources changed since the game was built ({b["commit"]}): {_few(db)}'}
    cfg = _cfg_game(lay)
    if cfg and os.path.normcase(os.path.abspath(cfg)) != os.path.normcase(lay.game):
        return {'stage': 'b', 'why': f'{lay.cfg} points at another folder ({cfg})'}
    return None


def _cfg_game(lay=paths.DS1):
    try:
        for line in open(lay.cfg, encoding='utf-8', errors='replace'):
            if line.startswith('GamePath='):
                return line[9:].strip()
    except OSError:
        pass
    return None


def _few(files, n=4):
    return ', '.join(files[:n]) + (f' (+{len(files) - n} more)' if len(files) > n else '')


if __name__ == '__main__':
    lay = paths.DS2 if '--ds2' in sys.argv else paths.DS1
    s = stale(lay=lay)
    if s:
        print(f'STALE: {s["why"]} -> rebuild: {"build_ds2.py" if lay is paths.DS2 else "build_game.py"} {s["stage"]}')
        sys.exit(1)
    if '--quiet' not in sys.argv:
        print(f'build fresh ({lay.game})')
