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
import json, os, re, subprocess

import paths

AREA = re.compile(r'^D([12])RG([0-9A-Fa-f]{2})$')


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
    out = [int(a[4:], 16) for a in _areas(sc) if a[1] == tag]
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


def plan(argv, game, start_region):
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


def selftest():
    fails = []

    def case(name, got, want):
        print(('ok   ' if got == want else 'FAIL ') + name + ('' if got == want else f': {got}, want {want}'))
        if got != want:
            fails.append(name)
    case('area match', AREA.match('D1RG2A').group(2), '2A')
    case('areas in a scenario', _areas({'about': 'D1RG01 text', 'start': {'area': 'D1RG27'}, 'steps': [{'to': 'D2RG32'}]}),
         ['D1RG27', 'D2RG32'])
    case('plan ids', plan(['2a', '42'], 'ds1', 0x2A), [0x2A, 0x42])
    case('plan adds the start region', plan(['27'], 'ds1', 0x2A), [0x2A, 0x27])
    case('plan --full', plan(['--full'], 'ds1', 0x2A), None)
    try:
        plan(['--full', '2a'], 'ds1', 0x2A)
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
    import sys
    if sys.argv[1:] == ['--selftest']:
        sys.exit(0 if selftest() else 1)
    for game, start in (('ds1', 0x2A), ('ds2', 0x32)):
        print(f'{game}: {pick(game, start)[1]}')
