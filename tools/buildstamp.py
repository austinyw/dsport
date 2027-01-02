r"""Which sources a build was made from, so a stale build says so instead of crashing in the user's hands.

A stamp maps each build input file (tools/, gemrb/, patches/, working-tree content, untracked files included,
ignored ones not) to its git blob id. build_game.py writes one per stage, from a snapshot
taken when it starts (before its imports), so the stamp names what the build read, not what is on disk at its end:
  WORK/ds1/buildstamp-a.json      Stage A (the extracted sources: depend on tools/ only)
  OUT/BUILD_STAMP.json            Stage B (the game: all inputs now, plus Stage A's stamp under "a")
The DS2 game (build_ds2.py) has its own pair, WORK/ds2/buildstamp-a.json and OUT/BUILD_STAMP-ds2.json
(paths.Layout.stamp_a / stamp_b); write_a, write_b and stale take the layout, DS1 by default.
stale() compares them with this checkout; harness.py refuses a stale build and session.py finish rebuilds main.
A worktree whose Stage A was seeded from main (stageseed.seed_work writes WORK/<game>/seed.json: the seeded stamp's
id and the branch's fork point) judges Stage A against its own branch: tools/ changes main made before the fork
do not ask for `ab`, only those the branch made since (stage-a-last-good-seed, 2026-12-12).

dependencies() maps each input to the games and the stage that read it (build-input-dependency-map, 2026-12-17):
stale() asks for a rebuild, and the suite gate (receipt.touched_games) for a receipt, only of a game the file reaches.
What is not proven to belong to one game counts for both, what is not proven Stage B-only counts for Stage A.

usage: buildstamp.py [--ds2] [--quiet]   prints "build fresh" or "STALE: ..." (exit 1) for this checkout's build
       buildstamp.py --deps PATH...      the games and stages each repo path reaches, one line per path
       buildstamp.py --selftest
"""
import functools, hashlib, json, os, posixpath, re, shutil, subprocess, sys, tempfile, types

import paths

# art/items3d: the rendered item icons items.py reads (items3d-icons); art/ui3d: the rendered UI panels and buttons
# the UI tools take through ui3d.swap (ui3d-panels); art/portraits-game: the painted L-size portraits portraits.py
# reads (portraits-ship-painted; both games build both sets); art/sprite3d: the rendered creature BAMs Stage B adds
# (paths.SPRITE3D; tracked although git ignores art/, sprite3d-build-route); art/ui-kit/darksun-b: the
# interface's hide and clay textures (ui_kit.py); the rest of art/ is no build input
INPUTS = ('tools', 'gemrb', 'patches', 'art/items3d', 'art/ui3d', 'art/portraits-game', 'art/sprite3d',
          'art/ui-kit/darksun-b')
# folders no build reads but only a built game runs: a change to them asks for a suite run like an input does
SUITE_ONLY = ('tests',)
# Data only one game's build reads, as path prefixes (build-input-dependency-map; checked with a log of every repo file
# both builds opened, 2026-12-17). Everything else outside tools/*.py counts for both games: add a prefix here only
# with such a proof.
#   patches/<game>: Layout.patches; art/ui3d/<game>: ui3d.game_key; baf_ds2, parties*.txt: build_game.compile_game
DS1_ONLY = ('patches/ds1/', 'art/ui3d/ds1/', 'gemrb/pregens/parties.txt')
DS2_ONLY = ('patches/ds2/', 'art/ui3d/ds2/', 'gemrb/pregens/parties_ds2.txt', 'gemrb/baf_ds2/')
# Inputs outside tools/ that Stage A reads: items.py (icons), ui3d.swap, portraits.py, ui_kit.py, actors.SLOTTYPE. The rest of
# gemrb/ and patches/ is Stage B's alone.
STAGE_A_DATA = ('art/items3d/', 'art/ui3d/', 'art/portraits-game/', 'art/ui-kit/darksun-b/',
                'gemrb/override/slottype.2da')
# Suite scope rules (gate-lib-runner-run-tools): which paths are in scope, and for which game. receipt.key() reads
# these from the keyed tree's own copy of this file, so a branch that changes one still matches its receipt at finish.
SCOPE_RULES = ('INPUTS', 'SUITE_ONLY', 'NOT_BUILD', 'RUN_TOOLS', 'DS1_ONLY', 'DS2_ONLY')


def in_top(path, inputs=None, suite_only=None):
    """`path` lies in a non-tools INPUTS folder or a SUITE_ONLY folder (gemrb/, patches/, art/items3d/, art/ui3d/, tests/)."""
    dirs = [d for d in (INPUTS if inputs is None else inputs) if d != 'tools']
    dirs += list(SUITE_ONLY if suite_only is None else suite_only)
    return any(path == d or path.startswith(d + '/') for d in dirs)
# A tools/*.py file is a build input only if build_game.py or build_ds2.py imports it, directly or through other
# modules (build_modules(): found from the source, so a new test or dev tool never triggers a rebuild). Other files
# under tools/ count, except these, which no build reads; the .py ones are imported but do not shape the output
# (diskspace.py: free-space checks, and merge_patches' link_or_copy, whose hard link and copy give the same bytes).
NOT_BUILD = ('tools/buildstamp.py', 'tools/buildlock.py', 'tools/diskspace.py', 'tools/run_capture.ps1',
             'tools/partialstage.py',     # picks the regions of a partial Stage A, which its stamp names
             'tools/remote_hosts.json',   # where remote_build.py runs Stage A, not what it builds (linux-build-host)
             'tools/remote_build.py',     # runs the same snapshot's Stage A on a host, copies it back (remote-build-not-build-input)
             # which try a dialog's build starts with: time only, a hint that no longer fits is searched again. finish
             # commits new ones after a merge (try_hints.py), which must not make any build stale (gate-records-start-hints)
             'tools/translate/tryhints_data.py',
             # data files only non-build tools read (buildstamp-tools-data-inputs): area_scene_parts.py (art tool),
             # gemrb_build.py (GemRB's own build), release/make_release.py, and a vendored licence text
             'tools/area_scales.json',  # Games 3-7 painting measurements for offline map drafts
             'tools/area_scene_parts_names.json', 'tools/gemrb_live_tests.cmake', 'tools/release/README-player.md',
             'tools/vendor/LICENSE.yuan-ti',
             'tools/tracy/', 'tools/lib_ticks/')
# Non-.py files under tools/ that only Stage B reads (the rest count for Stage A): plain/baf.py's flag table, read
# when compile_game() compiles the BAF scripts
STAGE_B_DATA = ('tools/ie/gsflags.json',)
TOOLS = os.path.join(paths.CHECKOUT, 'tools')
BUILD_ENTRIES = ('tools/build_game.py', 'tools/build_ds2.py')
GAME_ENTRY = {'ds1': 'tools/build_game.py', 'ds2': 'tools/build_ds2.py'}   # build_ds2 imports build_game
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
    """{repo path: text} of every tools/**/*.py blob of git `tree` (a tree or commit id), read in one cat-file. A full
    object id names the same files for ever, so it is read once per process."""
    if not re.fullmatch('[0-9a-f]{40}', tree):
        return _read_tree_files(tree, cwd)
    if tree not in _TREE_FILES:
        _TREE_FILES[tree] = _read_tree_files(tree, cwd)
    return _TREE_FILES[tree]


_TREE_FILES = {}


@functools.lru_cache(maxsize=1024)
def _parse(text):
    """ast.parse(text), once per text: the module walks of both games and stages read the same files."""
    import ast
    return ast.parse(text)


@functools.lru_cache(maxsize=1024)
def _import_nodes(text):
    """Every import statement of `text`, function-local ones too, once per text: walking the whole trees was 3 s per
    receipt key (gate-receipt-main-moves, 2026-12-23)."""
    import ast
    return [n for n in ast.walk(_parse(text)) if isinstance(n, (ast.Import, ast.ImportFrom))]


def _read_tree_files(tree, cwd):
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


def scope_rules(text):
    """The SCOPE_RULES as a buildstamp.py source `text` sets them, one AST read; a rule the text lacks or cannot
    parse (None: no such file) takes the running code's value."""
    import ast
    rules = {n: globals()[n] for n in SCOPE_RULES}
    try:
        body = ast.parse(text).body if text is not None else []
    except SyntaxError:
        body = []
    for node in body:
        if not isinstance(node, ast.Assign):
            continue
        for tgt in node.targets:
            if isinstance(tgt, ast.Name) and tgt.id in rules:
                try:
                    val = ast.literal_eval(node.value)
                except ValueError:
                    continue
                if isinstance(val, (tuple, list)) and all(isinstance(v, str) for v in val):
                    rules[tgt.id] = tuple(val)
    return rules


def _tree_reader(tree, cwd):
    """(exists, read, not_build) for the working tree (None) or git `tree`. not_build is the NOT_BUILD of that tree's
    own buildstamp.py, so the module walk stops where the keyed tree says, whatever the running code's rules are: main's
    finish and the branch's worktree then scope the same modules (receipt-walk-tree-not-build)."""
    if tree is None:
        return (lambda rel: os.path.isfile(os.path.join(paths.CHECKOUT, rel)),
                lambda rel: open(os.path.join(paths.CHECKOUT, rel), encoding='utf-8').read(), NOT_BUILD)
    files = _tree_files(tree, cwd or paths.CHECKOUT)
    return files.__contains__, files.__getitem__, scope_rules(files.get('tools/buildstamp.py'))['NOT_BUILD']


def build_modules(entries=BUILD_ENTRIES, tree=None, cwd=None):
    """Repo paths of the tools/*.py files the build entry points (build_game.py, build_ds2.py) import, transitively:
    every import statement in each file counts (function-local ones too), plus the __init__.py of each package on the
    way. `tree` (a git tree or commit id, read in `cwd`, default this checkout): the modules of that tree instead of
    the working tree, so a branch that adds a module scopes it the same way in its worktree and at finish."""
    exists, read, not_build = _tree_reader(tree, cwd)
    todo, seen = list(entries), set()
    while todo:
        rel = todo.pop()
        if rel in seen:
            continue
        seen.add(rel)
        if rel.startswith(not_build):
            continue                          # nor do its imports (diskspace's selftest imports build_ds2)
        base = posixpath.dirname(rel)
        try:
            nodes = _import_nodes(read(rel))
        except (OSError, KeyError, SyntaxError, ValueError):
            continue                          # a missing or broken file: its importer's change already shows
        for node in nodes:
            todo.extend(_import_files(node, base, exists))
    return seen


def stage_a_modules(lay=None, tree=None, cwd=None):
    """Repo paths of the tools/*.py files Stage A (`extract()`) imports for `lay` (DS1, DS2, or both when None).
    Walks only functions/classes reachable from `extract` in the entry script(s), skipping `__main__` guards and
    `selftest()` helpers, so Stage B-only compilers (plain/baf.py, check_anims.py, resolution.py, pregens.py) and
    the other game's Stage A modules are excluded (seed-gap-stage-a-only-modules)."""
    import ast
    exists, read, not_build = _tree_reader(tree, cwd)
    fn_queue = []
    if lay is None or lay.name == 'ds1':
        fn_queue.append(('tools/build_game.py', ('extract',)))
    if lay is None or lay.name == 'ds2':
        fn_queue.append(('tools/build_ds2.py', ('extract',)))
    todo, seen, seen_entries = [], set(), set()
    while fn_queue:
        rel, start_fns = fn_queue.pop()
        seen.add(rel)
        if rel.startswith(not_build):
            continue                          # nor do its imports (diskspace's selftest imports build_ds2)
        base = posixpath.dirname(rel)
        try:
            tree_ = _parse(read(rel))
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
        # the module-level statements (constants, calls) run when the script starts, so what they name counts too
        defs[''] = ast.Module(body=[n for n in tree_.body if not isinstance(
            n, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))], type_ignores=[])
        q, done = [*start_fns, ''], set()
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
    entries, whole = set(seen), set()
    while todo:
        rel = todo.pop()
        if rel in whole or (rel in seen and rel not in entries):
            continue
        whole.add(rel)                        # an entry script another module imports: all of it counts
        seen.add(rel)
        if rel.startswith(not_build):
            continue                          # nor do its imports (diskspace's selftest imports build_ds2)
        base = posixpath.dirname(rel)
        try:
            tree_ = _parse(read(rel))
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


def game_modules(tree=None, cwd=None):
    """{game: build_modules() of its own entry script}. build_ds2.py imports build_game.py, so DS1's are DS2's too."""
    return {g: build_modules((entry,), tree, cwd) for g, entry in GAME_ENTRY.items()}


def build_map(tree=None, cwd=None):
    """{game: (its tools modules, those its Stage A runs)}: what dependencies() looks tools/*.py files up in."""
    lays = {lay.name: lay for lay in (paths.DS1, paths.DS2)}
    return {g: (mods, stage_a_modules(lays[g], tree, cwd)) for g, mods in game_modules(tree, cwd).items()}


def path_games(path, gmods, rules=None):
    """The games an in-scope `path` can change: one only when proven (a DS1_ONLY / DS2_ONLY prefix, or a tools module
    only that game's build imports), else both. gmods: game_modules(); rules: {'DS1_ONLY': ..., 'DS2_ONLY': ...}."""
    for g in GAME_ENTRY:
        const = g.upper() + '_ONLY'
        if path.startswith(tuple(rules[const] if rules else globals()[const])):
            return (g,)
    hit = tuple(g for g in GAME_ENTRY if path in gmods[g])
    return hit if hit and not path.startswith(tuple(rules['RUN_TOOLS'] if rules else RUN_TOOLS)) else tuple(GAME_ENTRY)


def dependencies(path, bmap=None, rules=None, deleted=False):
    """{game: 'a' | 'b'}: the first build stage of each game that reads repo file `path` ('a': Stage A, so Stage B after
    it; 'b': Stage B alone); {} when no build reads it. bmap: build_map(), rules: receipt.tree_rules() of the judged tree,
    both this checkout's by default. deleted: `path` is gone, so no import names it any more: a tools/*.py counts
    for everything."""
    inputs, not_build = (rules['INPUTS'], rules['NOT_BUILD']) if rules else (INPUTS, NOT_BUILD)
    if path.startswith(tuple(not_build)) or not path.startswith(tuple(d + '/' for d in inputs)):
        return {}
    if path.startswith('tools/') and path.endswith('.py'):
        if deleted:
            return dict.fromkeys(GAME_ENTRY, 'a')
        bmap = build_map() if bmap is None else bmap
        return {g: 'a' if path in mods_a else 'b' for g, (mods, mods_a) in bmap.items() if path in mods}
    stage = 'a' if path.startswith(('tools/',) + STAGE_A_DATA) and not path.startswith(STAGE_B_DATA) else 'b'
    return dict.fromkeys(path_games(path, {g: () for g in GAME_ENTRY}, rules), stage)


def changed(old, new, lay, stage=None):
    """The inputs of game `lay` that differ between two stamps' `files` ({path: blob id}; `new` is this checkout's):
    all of them, or only those of `stage` ('a': what makes Stage A stale)."""
    diff = _diff(old, new)
    bmap = build_map() if diff else None
    deps = {p: dependencies(p, bmap, deleted=p not in new).get(lay.name) for p in diff}
    return [p for p in diff if deps[p] and stage in (None, deps[p])]


# tools that are no build input but are checked by running GemRB or the harness (tools/blender/ stays out:
# neither build nor harness runs Blender; rendered assets it produces under art/items3d and art/ui3d are in INPUTS)
RUN_TOOLS = ('tools/harness.py', 'tools/play2scenario.py', 'tools/gemrb_', 'tools/sdl_hidden_probe.py',
             'tools/visible_watch.py',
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


def _listing(top):
    """{path below top: [size, mtime_ns]} of every file under it."""
    out = {}
    for root, _, names in os.walk(top):
        for n in names:
            p = os.path.join(root, n)
            st = os.stat(p)
            out[os.path.relpath(p, top).replace(os.sep, '/')] = [st.st_size, st.st_mtime_ns]
    return out


def borrow_art(refresh=False):
    """Give a worktree main's art/ build inputs (worktree-build-missing-art, 2026-12-22): git ignores art/ since
    4c96ae667 (2026-12-20), so a new worktree has none of them, and its builds quietly fell back to the original icons,
    UI and portraits, which failed the scenarios that look at the new ones. current() calls this, so it runs before a
    build reads them (build_game.py takes its snapshot before its imports). A folder that is already here stays.
    refresh (the gate): a copy made here that nobody changed since is replaced when main's folder changed.
    Returns the folders copied."""
    if not paths.IS_WORKTREE:
        return []
    rec, done = os.path.join(paths.CHECKOUT, 'art', '.borrowed.json'), []
    for d in (d for d in INPUTS if d.startswith('art/')):
        src, dst = (os.path.join(root, *d.split('/')) for root in (paths.MAIN, paths.CHECKOUT))
        if not os.path.isdir(src) or os.path.isdir(dst) and not refresh:
            continue
        old = (_read(rec) or {}).get(d)
        if os.path.isdir(dst) and (_listing(dst) != old or _listing(src) == old):
            continue                              # changed here, not our copy, or still what main has
        tmp = f'{dst}.copy-{os.getpid()}'
        try:
            shutil.copytree(src, tmp)             # copy2 keeps the times, so a listing tells an untouched copy
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            os.rename(tmp, dst)
        except OSError:
            shutil.rmtree(tmp, ignore_errors=True)
            if not os.path.isdir(dst):            # else another process copied it meanwhile
                raise
            continue
        _write(rec, dict(_read(rec) or {}, **{d: _listing(dst)}))
        done.append(d)
    return done


def current():
    """{path: blob id} of the build inputs as they are on disk (a scratch index, so the real one is untouched)."""
    if not has_git():
        return _current_nogit()
    borrow_art()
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
        # an input dir under an ignored parent (.gitignore has `art/` since 2026-12-20) makes a plain
        # `git add` fail: add those with -f, so what is on disk is stamped either way
        r = subprocess.run(['git', 'check-ignore', '--no-index', '--', *dirs], cwd=paths.CHECKOUT,
                           capture_output=True, text=True)
        ignored = {p.strip().rstrip('/') for p in r.stdout.splitlines() if p.strip()}
        plain = [d for d in dirs if d not in ignored]
        if plain:
            _git('add', '-A', '--', *plain, env=env)
        if ignored:
            _git('add', '-A', '-f', '--', *[d for d in dirs if d in ignored], env=env)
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
        with open(p, encoding='utf-8') as stamp:
            return json.load(stamp)
    except (OSError, ValueError):
        return None


SEED = 'seed.json'      # beside the Stage A stamp in a seeded worktree's WORK/<game>


def stamp_id(stamp):
    """A short id of a Stage A stamp, so a seed record knows whether the stamp it seeded is still the one in place."""
    return hashlib.sha1(json.dumps(stamp, sort_keys=True).encode()).hexdigest()[:16]


def tree_blobs(commit, prefixes=INPUTS):
    """{path: blob id} of the files under prefixes at commit."""
    out = {}
    for line in _git('ls-tree', '-r', commit, '--', *prefixes).splitlines():
        meta, p = line.split('\t', 1)
        out[p] = meta.split()[2]
    return out


def _live_fork(seed):
    """Current merge-base of HEAD and main (advances when merge_main_for_gate merges main into a seeded worktree,
    so main's own Stage A edits do not falsely look like the branch's own), falling back to seed['fork']."""
    try:
        mb = _git('merge-base', 'HEAD', 'main').strip()
        if mb:
            return mb
    except RuntimeError:
        pass
    return seed['fork']


def seeded_own(a, cur, da, lay=paths.DS1):
    """For a worktree seeded from main: (fork, the paths of da the branch itself changed since its current fork
    point). None when Stage A was not seeded, or was rebuilt since (the stamp is no longer the seeded one)."""
    seed = _read(os.path.join(os.path.dirname(lay.stamp_a), SEED))
    if not seed or seed.get('a') != stamp_id(a) or not seed.get('fork'):
        return None
    fork_rev = _live_fork(seed)
    try:
        fork = tree_blobs(fork_rev)
    except RuntimeError:                       # the fork commit is gone: judge strictly
        return None
    return fork_rev, [p for p in da if cur.get(p) != fork.get(p)]


def seed_gap(lay=paths.DS1):
    """For a worktree whose Stage A is still the one seeded from main: (the seeded stamp's commit, {scenario name:
    (commit, Stage A input)}) for each scenario that a first-parent commit of main between that Stage A and the
    branch's current fork changed together with a file that Stage A read (dependencies()). Such a scenario can
    fail only because the seeded Stage A predates that change (stage-a-seed-gap-fail-hint, 2026-12-12); stale()
    still trusts the seed, since judging it against the fork would undo most seeds. None when not seeded, rebuilt
    since, or git cannot tell."""
    a = _read(lay.stamp_a)
    seed = _read(os.path.join(os.path.dirname(lay.stamp_a), SEED))
    if not a or not seed or seed.get('a') != stamp_id(a) or not seed.get('from') or not seed.get('fork'):
        return None
    fork_rev = _live_fork(seed)
    bmap = build_map()
    inputs = {p for p in a.get('files', {}) if dependencies(p, bmap).get(lay.name) == 'a'}
    try:   # merges diffed against their first parent: what the merge brought into main
        log = _git('log', '--first-parent', '--diff-merges=first-parent', '--name-only', '--format=%x00%h',
                   f'{seed["from"]}..{fork_rev}')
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


def mixed(snap, lay):
    """The Stage A inputs that changed on disk since `snap`: a merge landed while Stage A ran. Its worker processes
    import tools/ when they start, so the output may be made from both versions (main-build-mixed-sources)."""
    try:
        return changed(snap['files'], current(), lay, 'a')
    except (RuntimeError, OSError, SyntaxError) as e:   # a merge is writing files right now: never lose the build to it
        return [f'(sources unreadable at the end of Stage A: {type(e).__name__})']


def write_a(snap=None, lay=paths.DS1, translation=None, partial=None):
    """translation: dialogcache.label(), whether Stage A reused stored dialogs (default: it did not).
    partial: the region ids of a partial Stage A (partialstage.py); stale(full=True) refuses such a build.
    The stamp's `mixed`, only there when not empty: mixed(). `files` stay those of `snap`, so such a build reads STALE."""
    moved = mixed(snap, lay) if snap else []
    _write(lay.stamp_a, dict(snap or snapshot(), translation=translation or {'kind': 'clean', 'reused': 0},
                             **({'mixed': moved} if moved else {}),
                             **({'partial': list(partial)} if partial is not None else {})))


def partial_regions(lay=paths.DS1):
    """The region ids of `lay`'s Stage A when it is partial, else None."""
    return (_read(lay.stamp_a) or {}).get('partial')


def write_b(snap=None, lay=paths.DS1):
    _write(lay.stamp_b, dict(snap or snapshot(), a=_read(lay.stamp_a)))


def _diff(old, new):
    """Paths whose blob differs. A path only the old stamp has counts if it was deleted, not if it still exists but
    is no input now: a stamp written under an older input rule must not read as a change."""
    return sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k)
                  and not (k not in new and os.path.exists(os.path.join(paths.CHECKOUT, k))))


def equivalence_path():
    """The receipts tools/cache_equiv.py writes: {game: {code_hash: {...}}}, shared by all worktrees like the cache."""
    return os.environ.get('DS_DIALOG_EQUIV') or os.path.join(paths.MAIN, 'work', 'dialog-cache', 'equivalence.json')


def equivalent(game, code, receipts=None, strict=None):
    """True if tools/cache_equiv.py showed, for the whole game, that incremental Stage A trees are byte-identical to
    a clean one (build-incremental-equivalence). If `code` has its own receipt (passed or failed), that rules.
    Otherwise, when `strict` is False (default at runtime unless DS_DIALOG_EQUIV_STRICT=1; True when an explicit
    `receipts` dict is passed), any passed whole-game receipt for `game` suffices: translator edits already isolate
    their cache entries via dialogcache.fingerprint(), and mainbuild stays clean as the safety net."""
    if not (game and code):
        return False
    if strict is None:
        strict = receipts is not None or os.environ.get('DS_DIALOG_EQUIV_STRICT') == '1'
    if receipts is None:
        receipts = _read(equivalence_path()) or {}
    game_rec = receipts.get(game) or {}
    if code in game_rec:
        r = game_rec[code] or {}
        return bool(r.get('passed') and r.get('full'))
    if strict:
        return False
    return any(bool((r or {}).get('passed') and (r or {}).get('full')) for r in game_rec.values())


def incremental(a, b=None, game=None, receipts=None):
    """What to rebuild if Stage A (stamp `a`), or the game compiled from it (`b`), reused stored dialog translations
    (DS_DIALOG_CACHE=on) with code no equivalence receipt covers for `game` (equivalent()): {'stage', 'why'}, else
    None. A stamp without the label predates the cache: clean."""
    def reused(stamp):
        t = (stamp or {}).get('translation') or {}
        if t.get('kind') != 'incremental' or equivalent(game, t.get('code'), receipts):
            return 0
        return t.get('reused', 0)
    for stage, n in (('ab', reused(a)), ('b', reused((b or {}).get('a')))):
        if n:
            return {'stage': stage, 'why': f'its Stage A reused {n} stored dialogs (DS_DIALOG_CACHE) with dialog code '
                                           f'tools/cache_equiv.py has not proven on the whole game; gates, proofs, '
                                           f'baselines and releases need a clean one'}
    return None


def stale(ignore_gui=False, lay=paths.DS1, full=False, clean=False):
    """None if this checkout's build of game `lay` matches its sources, else {'stage': 'ab' | 'b', 'why': text}.
    stage = what a rebuild needs. ignore_gui: GUIScripts changes alone do not count (the harness syncs them).
    full (the gate): a partial Stage A (partialstage.py) is stale too; rebuild it with `ab --full`, unless the full
    Stage A it replaced was kept and is still current: then that is restored here and only `b` is asked for.
    clean (gates, proofs, baselines): a build from an incremental Stage A (incremental()) counts as stale too,
    unless an equivalence receipt covers its code (equivalent()).
    A worktree with no Stage A of the game yet seeds it from main's first (stageseed.ensure_seeded)."""
    s = _stale(ignore_gui, lay)
    part = partial_regions(lay) if full else None
    if part is not None and not (s and s['stage'] == 'ab'):
        import partialstage                     # the full Stage A an iteration partial kept aside, when still current
        if partialstage.restore_full(lay):      # (partial-after-gate-rebuilds-full): only Stage B is left
            s = _stale(ignore_gui, lay)
        else:
            return {'stage': 'ab', 'why': f'Stage A is partial (regions {", ".join(f"{r:02X}" for r in part)}): '
                                          'the gate needs the full Stage A (--full)'}
    if s or not clean:
        return s
    return incremental(_read(lay.stamp_a), _read(lay.stamp_b), lay.name)


def a_stale(a, lay=paths.DS1, cur=None):
    """Why the Stage A stamped `a` no longer matches this checkout's sources, or None. Also judges a full Stage A
    kept aside while a partial one is in place (partialstage.keep_full)."""
    cur = current() if cur is None else cur
    da = changed(a['files'], cur, lay, 'a')
    seeded = seeded_own(a, cur, da, lay) if da else None
    if seeded and seeded[1]:
        return (f'the branch changed Stage A inputs since its fork ({seeded[0][:8]}; Stage A '
                f'seeded from main\'s {a["commit"]}): {_few(seeded[1])}')
    if da and not seeded:
        return f'Stage A inputs changed since Stage A ({a["commit"]}): {_few(da)}'
    if a.get('demo') is not None and a['demo'] != demo_inputs():
        return f'GemRB demo files Stage A read differ in {paths.GEMRB} (Stage A used {a.get("gemrb")})'
    return None


def _stale(ignore_gui, lay):
    if not os.path.exists(lay.src) and paths.IS_WORKTREE:
        import stageseed
        note = stageseed.ensure_seeded(lay)
        if note:
            print(note, flush=True)
    if not os.path.isfile(os.path.join(lay.src, 'game.yaml')):
        return {'stage': 'ab', 'why': f'no Stage A output in {lay.src}'}
    cur = current()
    a = _read(lay.stamp_a)
    if not a:
        return {'stage': 'ab', 'why': 'Stage A output has no stamp (built before buildstamp.py)'}
    why = a_stale(a, lay, cur)
    if why:
        return {'stage': 'ab', 'why': why}
    b = _read(lay.stamp_b)
    if not b:
        return {'stage': 'b', 'why': f'no game stamp {lay.stamp_b} (built before buildstamp.py, or never built)'}
    # partial too: a full Stage A kept aside and restored (partialstage.restore_full) has the same files as the
    # partial one the game was compiled from
    if (b.get('a') or {}).get('files') != a['files'] or (b.get('a') or {}).get('partial') != a.get('partial'):
        return {'stage': 'b', 'why': 'Stage A was rerun after the game was compiled'}
    if b.get('gemrb') and os.path.normcase(b['gemrb']) != os.path.normcase(paths.GEMRB):
        return {'stage': 'b', 'why': f'built for GemRB {b["gemrb"]}, $DS_GEMRB is now {paths.GEMRB}'}
    db = [p for p in changed(b['files'], cur, lay) if not (ignore_gui and p.startswith(GUI_PREFIX))]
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


def selftest():
    """dependencies(), changed() and stage_a_modules() on this checkout's files and on a small fake tree."""
    both, bmap, fails = ('ds1', 'ds2'), build_map(), []

    def case(name, got, want):
        print(('ok   ' if got == want else 'FAIL ') + name + ('' if got == want else f': {got}, want {want}'))
        if got != want:
            fails.append(name)
    a, b = dict.fromkeys(both, 'a'), dict.fromkeys(both, 'b')
    for path, want in (('tools/build_game.py', a), ('tools/build_ds2.py', {'ds2': 'a'}), ('tools/ds2music.py', {'ds2': 'a'}),
                       ('tools/items.py', a), ('tools/translate/driver.py', a), ('tools/portrait_genders.txt', a),
                       ('tools/pregens.py', b), ('tools/check_anims.py', b), ('tools/plain/baf.py', b),
                       ('tools/harness.py', {}), ('tools/session.py', {}), ('tools/buildstamp.py', {}),
                       ('tools/partialstage.py', {}), ('tools/remote_hosts.json', {}),
                       ('tools/area_scales.json', {}), ('tools/area_scene_parts_names.json', {}),
                       ('tools/gemrb_live_tests.cmake', {}),
                       ('tools/release/README-player.md', {}), ('tools/vendor/LICENSE.yuan-ti', {}),
                       ('tools/translate/tryhints_data.py', {}), ('tools/translate/tryhints.py', a),
                       ('tools/ie/gsflags.json', b),
                       ('tools/tracy/x.md', {}), ('tests/scenarios/x.json', {}), ('.okf/index.md', {}),
                       ('art/style.json', {}), ('art/items3d/index.json', a), ('art/ui3d/new.png', a),
                       ('art/portraits-game/ds1/00001.png', a), ('art/portraits-game/ds2/00001.png', a),
                       ('art/sprite3d/D3TKG1.BAM', b), ('art/ui3d/ds1/5016.png', {'ds1': 'a'}), ('art/ui3d/ds2/12001.png', {'ds2': 'a'}),
                       ('patches/ds1/areas/D1RG02.png', {'ds1': 'b'}), ('patches/ds2/areas/x.yaml', {'ds2': 'b'}),
                       ('patches/README.md', b), ('gemrb/baf/DSCOMBAT.baf', b), ('gemrb/baf_ds2/DSCOMBAT.baf', {'ds2': 'b'}),
                       ('gemrb/pregens/parties.txt', {'ds1': 'b'}), ('gemrb/pregens/parties_ds2.txt', {'ds2': 'b'}),
                       ('gemrb/override/slottype.2da', a), ('gemrb/override/script.2da', b),
                       ('gemrb/GUIScripts/darksun/Start.py', b), ('gemrb/sprite3d.json', b)):
        case(f'dependencies({path})', dependencies(path, bmap), want)
    case('a deleted tools module counts for everything', dependencies('tools/gone.py', bmap, deleted=True), a)
    borrow_art()                          # git ignores the art/ folders the rules name
    missing = [p for g in both for p in globals()[g.upper() + '_ONLY'] + STAGE_A_DATA + STAGE_B_DATA + NOT_BUILD
               if not p.startswith('patches/ds2/') and not os.path.exists(os.path.join(paths.CHECKOUT, p))]
    case('every rule names a path that exists', missing, [])
    old = {'tools/ds2music.py': '1', 'tools/pregens.py': '1', 'gemrb/baf_ds2/DSCOMBAT.baf': '1', 'tools/items.py': '1'}
    for path, lay, stage, hit in (('tools/ds2music.py', paths.DS1, None, False), ('tools/ds2music.py', paths.DS2, 'a', True),
                                  ('tools/pregens.py', paths.DS1, 'a', False), ('tools/pregens.py', paths.DS1, None, True),
                                  ('gemrb/baf_ds2/DSCOMBAT.baf', paths.DS1, None, False),
                                  ('gemrb/baf_ds2/DSCOMBAT.baf', paths.DS2, None, True), ('tools/items.py', paths.DS1, 'a', True)):
        case(f'changed({path}, {lay.name}, {stage})', changed(old, dict(old, **{path: '2'}), lay, stage), [path] if hit else [])
    case('changed: a deleted module', changed(dict(old, **{'tools/gone.py': '1'}), old, paths.DS1, 'a'), ['tools/gone.py'])
    fake = {'tools/build_game.py': 'import ma, mb, mc, md, me\nX = mc.Y\ndef extract():\n    ma.f(T)\nT = md.Z\n'
                                   'def compile_game():\n    mb.f()\n    me.f()\n',
            'tools/build_ds2.py': 'import m2\nfrom build_game import compile_game\ndef extract():\n    m2.f()\n'}
    fake.update({f'tools/{m}.py': '' for m in ('ma', 'mb', 'mc', 'md', 'me')}, **{'tools/m2.py': 'import build_game\n'})
    _TREE_FILES['f' * 40] = fake
    m = build_map('f' * 40)
    names = lambda s: sorted(posixpath.basename(p)[:-3] for p in s)
    case('Stage A: extract() and module-level names, not compile_game()', names(m['ds1'][1]), ['build_game', 'ma', 'mc', 'md'])
    case('an entry script a module imports counts whole', names(m['ds2'][1]),
         ['build_ds2', 'build_game', 'm2', 'ma', 'mb', 'mc', 'md', 'me'])
    case('a module only build_ds2.py imports is no DS1 input', 'tools/m2.py' in m['ds1'][0], False)
    del _TREE_FILES['f' * 40]
    inc, cln = {'translation': {'kind': 'incremental', 'reused': 3}}, {'translation': {'kind': 'clean', 'reused': 0}}
    case('incremental: the Stage A, the game made from one, neither, no label',
         [(incremental(*s) or {}).get('stage') for s in ((inc, {'a': inc}), (cln, {'a': inc}), (cln, {'a': cln}), ({}, {}))],
         ['ab', 'b', None, None])
    inc = {'translation': {'kind': 'incremental', 'reused': 3, 'code': 'c1'}}
    rec = {'ds1': {'c1': {'passed': True, 'full': True}, 'c2': {'passed': True, 'full': False},
                   'c3': {'passed': False, 'full': True}}}
    case('equivalence receipt: proven code, other game, regions only, failed, other code, no code (edited)',
         [(incremental(dict(inc, translation=dict(inc['translation'], code=c)), {}, g, rec) or {}).get('stage')
          for g, c in (('ds1', 'c1'), ('ds2', 'c1'), ('ds1', 'c2'), ('ds1', 'c3'), ('ds1', 'c9'), ('ds1', None))],
         [None, 'ab', 'ab', 'ab', 'ab', 'ab'])
    case('equivalence relaxed: other code reuses passed game receipt, explicit fail still refuses, no code refuses',
         [equivalent('ds1', 'c9', rec, strict=False), equivalent('ds1', 'c3', rec, strict=False),
          equivalent('ds2', 'c9', rec, strict=False), equivalent('ds1', None, rec, strict=False)],
         [True, False, False, False])
    with tempfile.TemporaryDirectory() as tmp:
        from unittest.mock import patch
        main, wt = os.path.join(tmp, 'main'), os.path.join(tmp, 'wt')

        def put(root, rel, text):
            p = os.path.join(root, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w') as f:
                f.write(text)

        def get(rel):
            p = os.path.join(wt, *rel.split('/'))
            return open(p).read() if os.path.exists(p) else None
        put(main, 'art/items3d/a.png', 'one'), put(main, 'art/ui3d/ds1/b.png', 'b'), put(wt, 'art/ui3d/own.png', 'mine')
        with patch.multiple(paths, MAIN=main, CHECKOUT=wt, IS_WORKTREE=True):
            case('borrow_art: only the missing folder is copied', (borrow_art(), get('art/items3d/a.png'),
                 get('art/ui3d/ds1/b.png')), (['art/items3d'], 'one', None))
            case('borrow_art: refresh with main unchanged copies nothing', borrow_art(refresh=True), [])
            put(main, 'art/items3d/a.png', 'newer')
            case('borrow_art: a build keeps its copy when main changes', (borrow_art(), get('art/items3d/a.png')), ([], 'one'))
            case('borrow_art: refresh takes main\'s change, leaves the worktree\'s own folder',
                 (borrow_art(refresh=True), get('art/items3d/a.png'), get('art/ui3d/own.png')), (['art/items3d'], 'newer', 'mine'))
            put(wt, 'art/items3d/a.png', 'edited'), put(main, 'art/items3d/a.png', 'newest')
            case('borrow_art: refresh keeps a copy edited here', (borrow_art(refresh=True), get('art/items3d/a.png')), ([], 'edited'))
            case('borrow_art: nothing half-copied is left', sorted(os.listdir(os.path.join(wt, 'art'))),
                 ['.borrowed.json', 'items3d', 'ui3d'])
        with patch.multiple(paths, MAIN=main, CHECKOUT=os.path.join(tmp, 'x'), IS_WORKTREE=False):
            case('borrow_art: not outside a worktree', borrow_art(), [])
    with tempfile.TemporaryDirectory() as tmp:
        lay = types.SimpleNamespace(name='ds1', stamp_a=os.path.join(tmp, 'a.json'))
        snap = {'commit': 'c', 'files': {'tools/translate/core.py': '1', 'tools/pregens.py': '1', 'tools/ds2music.py': '1'}}

        def stamped(now):
            with patch.dict(globals(), current=now):
                write_a(snap, lay)
            st = _read(lay.stamp_a)
            return st['files'] == snap['files'], st.get('mixed')

        def broken():
            raise RuntimeError('x')
        case('write_a: nothing changed during Stage A', stamped(lambda: dict(snap['files'])), (True, None))
        case('write_a: names only the Stage A inputs of its game that changed during it',
             stamped(lambda: dict.fromkeys(snap['files'], '2')), (True, ['tools/translate/core.py']))
        case('write_a: unreadable sources do not lose the build', stamped(broken),
             (True, ['(sources unreadable at the end of Stage A: RuntimeError)']))
        # seeded_own: advancing merge-base (after merge_main_for_gate) keeps main's Stage A edits from looking like own
        _write(os.path.join(tmp, SEED), {'a': stamp_id(snap), 'from': 'm0', 'fork': 'm0'})
        blobs = {'m0': {'tools/translate/core.py': '1'}, 'm5': {'tools/translate/core.py': '2'}}
        with patch.dict(globals(), _git=lambda *a: 'm5\n', tree_blobs=lambda rev: blobs[rev]):
            case('seeded_own: main Stage A edit merged into branch does not invalidate seed',
                 seeded_own(snap, {'tools/translate/core.py': '2'}, ['tools/translate/core.py'], lay), ('m5', []))
            case('seeded_own: branch own Stage A edit still invalidates seed',
                 seeded_own(snap, {'tools/translate/core.py': '3'}, ['tools/translate/core.py'], lay),
                 ('m5', ['tools/translate/core.py']))
    print('buildstamp selftest: ' + (f'{len(fails)} FAILED' if fails else 'OK'))
    return 1 if fails else 0


def _print_deps(files):
    bmap = build_map()
    for f in files:
        f = f.replace('\\', '/')
        deps = dependencies(f, bmap, deleted=not os.path.exists(os.path.join(paths.CHECKOUT, f)))
        print(f'{f}: ' + (', '.join(f'{g} stage {s}' for g, s in deps.items()) or 'no build input'))


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    if sys.argv[1:2] == ['--deps']:
        sys.exit(_print_deps(sys.argv[2:]))
    lay = paths.DS2 if '--ds2' in sys.argv else paths.DS1
    s = stale(lay=lay)
    if s:
        print(f'STALE: {s["why"]} -> rebuild: {"build_ds2.py" if lay is paths.DS2 else "build_game.py"} {s["stage"]}')
        sys.exit(1)
    if '--quiet' not in sys.argv:
        print(f'build fresh ({lay.game})')
