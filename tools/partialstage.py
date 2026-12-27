"""Which regions a worktree's Stage A builds while iterating (worktree-partial-stage-a, 2026-12-18).

A full Stage A takes ~18 min (DS1) / ~39 min (DS2) with its pool wait, a partial one (named regions only) ~1 / ~5 min;
a DS2 region with huge dialogs takes longer (ds2-partial-scripts-phase: 3E ~19 min on 2 workers, its four ~320 s dialogs).
In a worktree, `build_game.py a|ab` and `build_ds2.py a|ab` with no region ids build only the regions the claimed
task's scenarios load: every area a `verify:` scenario of that game names (start.area, a step's area), plus those of
each scenario of that game the branch adds or edits (committed since its fork from main, or uncommitted). A scenario
with no start.area starts a new game, so it adds the start region. `--full` (or no such scenario, or the main checkout) builds every region.

The stamp of a partial Stage A names its regions (buildstamp.write_a `partial`): harness.py runs on it, but the gate
(harness.py --gate, session.py gate) refuses it and builds the full Stage A (`--full`) first.
Imported only under the build scripts' __main__ guard, so this module is no Stage A input (buildstamp.stage_a_modules).
"""
import json, os, re, subprocess, sys

import paths

AREA = re.compile(r'^D([12])(?:RG(?=..$)|(?=..\d\d$))([0-9A-Fa-f]{2})(?:\d\d)?$')   # D1RG2B, or a sub-area of it: D12B00


def arguments(argv, doc, stages):
    """(stage, the arguments after it) of a build script's command line; no arguments: `ab`. -h / --help prints the
    usage (the script's docstring `doc` from its Usage line on) and exits 0; an unknown stage or a wrong argument
    after it prints the reason and the usage to stderr and exits 2 (build-ds2-help-starts-build)."""
    usage = doc[doc.index('Usage:'):].rstrip()
    if '-h' in argv or '--help' in argv:
        print(usage)
        raise SystemExit(0)
    stage, rest = (argv[0], argv[1:]) if argv else ('ab', [])
    ids = [a for a in rest if a != '--full']
    bad = [a for a in ids if not re.fullmatch('[0-9A-Fa-f]{1,2}', a)]
    why = (f'unknown stage {stage!r}' if stage not in stages else
           'region ids and --full are for Stage A only' if rest and 'a' not in stage else
           f'not a region id (hex) or --full: {" ".join(bad)}' if bad else
           'give region ids or --full, not both' if ids and '--full' in rest else None)
    if why:
        print(f'{why}\n{usage}', file=sys.stderr)
        raise SystemExit(2)
    return stage, rest


def _git(*args):
    r = subprocess.run(['git', *args], cwd=paths.CHECKOUT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ''


def task_slug():
    br = _git('rev-parse', '--abbrev-ref', 'HEAD').strip()
    return br[len('task/'):] if br.startswith('task/') else None


def task_scenarios(slug):
    """(verify: names of the task, scenario names the branch adds or edits)."""
    # Not `import receipt`: buildstamp's AST import walk follows function-level imports, and main's buildstamp
    # (before this file is in its NOT_BUILD) would then add receipt's whole import tree (session.py, ...) to the
    # build modules, so finish keyed every receipt of this branch differently from the worktree (always stale).
    import importlib
    receipt = importlib.import_module('receipt')
    verify = []
    try:
        verify = receipt.task_verify(open(os.path.join(paths.CHECKOUT, '.okf', 'tasks', slug + '.md'),
                                          encoding='utf-8').read())[0]
    except OSError:
        pass
    fork = _git('merge-base', 'main', 'HEAD').strip()
    files = set(_git('diff', '--name-only', '--diff-filter=AM', fork, 'HEAD', '--', 'tests/scenarios').split()
                if fork else ())
    for line in _git('status', '--porcelain', '--untracked-files=all', '--', 'tests/scenarios').splitlines():
        if line[:2] != ' D' and line[:2] != 'D ':
            files.add(line[3:].strip().strip('"'))
    edited = sorted(os.path.splitext(os.path.basename(f))[0] for f in files if f.endswith('.json'))
    return verify, edited


def _areas(v):
    """Every string in the JSON value v that is an area name (start.area, a step's area or exit target)."""
    if isinstance(v, str):
        return [v] if AREA.match(v) else []
    if isinstance(v, dict):
        v = list(v.values())
    return [a for x in v for a in _areas(x)] if isinstance(v, list) else []


def scenario_regions(name, game, start_region):
    """Region ids suite scenario NAME loads when it is of `game` (every area name in it; the start region when it
    has no start.area, as it starts a new game), else []."""
    try:
        sc = json.load(open(os.path.join(paths.CHECKOUT, 'tests', 'scenarios', name + '.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return []
    if not isinstance(sc, dict) or sc.get('game', 'ds1') != game:
        return []
    tag = game[2]
    out = [int(AREA.match(a).group(2), 16) for a in _areas(sc) if a[1] == tag]
    if not (sc.get('start') or {}).get('area'):
        out.append(start_region)
    return list(dict.fromkeys(out))


def pick(game, start_region):
    """(regions, why) for a worktree's iteration Stage A of `game` ('ds1' | 'ds2'): regions None = build all."""
    if not paths.IS_WORKTREE:
        return None, 'main checkout: full Stage A'
    slug = task_slug()
    if not slug:
        return None, 'branch is no task/<slug>: full Stage A'
    verify, edited = task_scenarios(slug)
    used = {}
    for n in dict.fromkeys(verify + edited):
        for r in scenario_regions(n, game, start_region):
            used.setdefault(r, []).append(n)
    if not used:
        return None, f'no {game} scenario in {slug}\'s verify: or the branch\'s scenario edits: full Stage A'
    # always the start region: without it the new game starts in the first built region, and a scenario there
    # failed where main passes (actor_region_palette_cycle, D1RG27 alone: start.pos moved; partial-stage-a-cross-region)
    used.setdefault(start_region, ['the new game start'])
    regions = sorted(used, key=lambda r: (r != start_region, r))   # the start region first: new games start there
    why = ', '.join(f'{r:02X} ({", ".join(used[r])})' for r in regions)
    return regions, f'partial Stage A for {slug}: regions {why}'


def plan(argv, game, start_region, keep=True):
    """See _plan. keep: a partial Stage A first keeps the full one in place (keep_full), so the gate restores it."""
    regions = _plan(argv, game, start_region)
    if regions is not None and keep:
        if note := keep_full(paths.DS1 if game == 'ds1' else paths.DS2):
            print(note, flush=True)
    return regions


def _plan(argv, game, start_region):
    """Regions to build from the build script's arguments after the stage: hex region ids, or `--full`, or nothing
    (pick). Prints what it chose. Returns None for a full Stage A."""
    full = '--full' in argv
    ids = [a for a in argv if a != '--full']
    if ids:
        if full:
            raise SystemExit('give region ids or --full, not both')
        regions = [int(a, 16) for a in ids]
        if start_region not in regions:   # a new game starts there as in the full build (partial-stage-a-cross-region)
            print(f'{game}: start region {start_region:02X} added (the new game starts there, as in the full build)',
                  flush=True)
            regions.insert(0, start_region)
        return regions
    if full:
        return None
    regions, why = pick(game, start_region)
    print(f'{game}: {why}' + ('; `--full` builds every region, and the gate needs the full build' if regions else ''),
          flush=True)
    return regions


GATE_ENV = 'DSPORT_BUILD_REASON'   # session.py gate sets it to 'gate' on the builds it starts


def reason(argv, regions):
    """Why this Stage A builds what it builds, for its build-times.jsonl row (build_times.py --by-reason):
    `gate` (session.py gate's build), `partial` (regions named or picked), `main` (the main checkout),
    `full-flag` (`--full` given), or `no-verify-scenario` (a worktree whose task names no scenario of the game)."""
    if os.environ.get(GATE_ENV) == 'gate':
        return 'gate'
    if regions is not None:
        return 'partial'
    if not paths.IS_WORKTREE:
        return 'main'
    return 'full-flag' if '--full' in argv else 'no-verify-scenario'


STAMP_IN_KEEP = 'stamp-a.json'      # the kept Stage A's stamp, inside <src>.full so it moves with it


def keep_path(lay):
    return lay.src + '.full'


def keep_full(lay, link=None):
    """Before a partial Stage A: keep a full Stage A of `lay` that is in place and current as <src>.full (hard links,
    no extra space until the swap frees the old src), so the gate's `ab --full` restores it instead of rebuilding
    (partial-after-gate-rebuilds-full, 2026-12-19: a sent-back task's partial cost a second 30-60 min full Stage A).
    A partial Stage A in place leaves an earlier keep as it is. Returns a note or ''."""
    import buildstamp, shutil
    a = buildstamp._read(lay.stamp_a)
    if not a or a.get('partial') is not None or not os.path.isfile(os.path.join(lay.src, 'game.yaml')):
        return ''
    if why := buildstamp.a_stale(a, lay):
        return f'{lay.name}: full Stage A not kept ({why})'
    if link is None:
        import diskspace
        link = diskspace.link_or_copy
    keep = keep_path(lay)
    shutil.rmtree(keep, ignore_errors=True)
    tmp = keep + '.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(lay.src, tmp, copy_function=link)
    with open(os.path.join(tmp, STAMP_IN_KEEP), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(a, f, indent=0, sort_keys=True)
    os.replace(tmp, keep)                                  # only a complete keep is ever restored
    return f'{lay.name}: full Stage A kept in {keep}; a full build (`--full`, the gate) restores it while current'


def _swap(new, dest):
    """build_game.swap_dir in short (that module is a build input; this one is not): dest's content is replaced."""
    import shutil, time
    old = dest + '.old'
    shutil.rmtree(old, ignore_errors=True)
    for i in range(20):
        try:
            if os.path.isdir(dest):
                os.replace(dest, old)
            break
        except PermissionError:          # a reader holds a file open for a moment
            if i == 19:
                raise
            time.sleep(0.5)
    os.replace(new, dest)
    shutil.rmtree(old, ignore_errors=True)


def _lock():
    import buildlock
    return buildlock.stage_a(paths.WORK, 'restore the kept full Stage A')


def restore_full(lay, swap=_swap, lock=_lock):
    """With a partial Stage A in place (buildstamp.stale(full=True), the gate): put the kept full Stage A (keep_full)
    back when its inputs are unchanged; drop it otherwise. The game then needs only Stage B. swap(new, dest) and
    lock() are for the selftest. Returns True when restored."""
    import buildstamp, shutil
    keep = keep_path(lay)
    if not os.path.isdir(keep):
        return False
    a = buildstamp._read(os.path.join(keep, STAMP_IN_KEEP))
    why = 'no stamp' if not a or a.get('partial') is not None else buildstamp.a_stale(a, lay)
    if why:
        print(f'{lay.name}: kept full Stage A is stale ({why}): building it', flush=True)
        shutil.rmtree(keep, ignore_errors=True)
        return False
    os.remove(os.path.join(keep, STAMP_IN_KEEP))
    with lock():
        buildstamp.clear(lay.stamp_a)                      # a failed swap leaves no stamp
        swap(keep, lay.src)
        buildstamp._write(lay.stamp_a, a)
    print(f'{lay.name}: restored the kept full Stage A ({a.get("commit", "?")}) in place of the partial one: '
          'no Stage A to build', flush=True)
    return True


def selftest_keep():
    """keep_full / restore_full on a fake layout in a temp folder (buildstamp.a_stale patched)."""
    import shutil, tempfile
    from types import SimpleNamespace
    from unittest.mock import patch
    import buildstamp
    from contextlib import nullcontext
    fails = []

    def case(name, got, want):
        print(('ok   ' if got == want else 'FAIL ') + name + ('' if got == want else f': {got}, want {want}'))
        if got != want:
            fails.append(name)

    def swap(new, dest):
        shutil.rmtree(dest, ignore_errors=True)
        os.replace(new, dest)

    def put(lay, tag, partial=None):
        shutil.rmtree(lay.src, ignore_errors=True)
        os.makedirs(lay.src)
        open(os.path.join(lay.src, 'game.yaml'), 'w').write(tag)
        buildstamp._write(lay.stamp_a, dict({'files': {}, 'commit': tag}, **({'partial': partial} if partial else {})))

    def body(lay):
        return open(os.path.join(lay.src, 'game.yaml')).read()
    tmp = tempfile.mkdtemp()
    try:
        lay = SimpleNamespace(name='ds9', src=os.path.join(tmp, 'src'), stamp_a=os.path.join(tmp, 'stamp-a.json'))
        restore = lambda: restore_full(lay, swap, nullcontext)
        stale = {'why': None}
        with patch.object(buildstamp, 'a_stale', lambda a, l, cur=None: stale['why']):
            put(lay, 'full')
            case('full in place is kept', bool(keep_full(lay, shutil.copy2)), True)
            put(lay, 'part', [0x27])                       # the partial build swaps in
            case('partial keeps no partial', keep_full(lay, shutil.copy2), '')
            case('restored', (restore(), body(lay), buildstamp.partial_regions(lay)), (True, 'full', None))
            case('keep gone after restore', os.path.isdir(keep_path(lay)), False)
            case('nothing kept: build', restore(), False)
            keep_full(lay, shutil.copy2)
            put(lay, 'part', [0x27])
            stale['why'] = 'inputs changed'
            case('stale keep: build, dropped', (restore(), os.path.isdir(keep_path(lay)), body(lay)),
                 (False, False, 'part'))
            put(lay, 'full')
            case('stale full not kept', (keep_full(lay, shutil.copy2).startswith('ds9: full Stage A not kept'),
                                         os.path.isdir(keep_path(lay))), (True, False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return not fails


def selftest():
    fails = [] if selftest_keep() else ['keep']

    def case(name, got, want):
        print(('ok   ' if got == want else 'FAIL ') + name + ('' if got == want else f': {got}, want {want}'))
        if got != want:
            fails.append(name)
    case('area match', AREA.match('D1RG2A').group(2), '2A')
    case('sub-area match', AREA.match('D12B00').group(2), '2B')
    case('no region script', AREA.match('D1RG2B00'), None)
    case('areas in a scenario', _areas({'about': 'D1RG01 text', 'start': {'area': 'D1RG27'}, 'steps': [{'to': 'D2RG32'}]}),
         ['D1RG27', 'D2RG32'])
    def args(*argv):
        import contextlib, io
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return arguments(list(argv), 'x\nUsage: y\n', ('a', 'b', 'ab'))
        except SystemExit as e:
            return e.code
    case('arguments none', args(), ('ab', []))
    case('arguments regions', args('a', '2a', '3'), ('a', ['2a', '3']))
    case('arguments --full', args('ab', '--full'), ('ab', ['--full']))
    case('arguments help', [args('--help'), args('-h'), args('a', '--help')], [0, 0, 0])
    case('arguments refused', [args('nosuchstage'), args('ba'), args(''), args('--full'), args('b', '2a'), args('a', 'zz'),
                               args('a', '2a', '--full')], [2] * 7)
    case('plan ids', plan(['2a', '42'], 'ds1', 0x2A, keep=False), [0x2A, 0x42])
    case('plan adds the start region', plan(['27'], 'ds1', 0x2A, keep=False), [0x2A, 0x27])
    case('plan --full', plan(['--full'], 'ds1', 0x2A, keep=False), None)
    try:
        plan(['--full', '2a'], 'ds1', 0x2A, keep=False)
        case('ids and --full refused', False, True)
    except SystemExit:
        case('ids and --full refused', True, True)
    env, wt = os.environ.pop(GATE_ENV, None), paths.IS_WORKTREE
    try:
        paths.IS_WORKTREE = True
        case('reason partial', reason([], [0x2A]), 'partial')
        case('reason full-flag', reason(['--full'], None), 'full-flag')
        case('reason no scenario', reason([], None), 'no-verify-scenario')
        paths.IS_WORKTREE = False
        case('reason main', reason([], None), 'main')
        os.environ[GATE_ENV] = 'gate'
        case('reason gate', reason(['--full'], None), 'gate')
    finally:
        paths.IS_WORKTREE = wt
        os.environ.pop(GATE_ENV, None)
        if env is not None:
            os.environ[GATE_ENV] = env
    return not fails


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(0 if selftest() else 1)
    for game, start in (('ds1', 0x2A), ('ds2', 0x32)):
        print(f'{game}: {pick(game, start)[1]}')
