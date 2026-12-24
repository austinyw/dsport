"""Seed a worktree's Stage A output (WORK/<game>/src) from the main checkout's (worktree-lazy-seeding, 2026-12-17).

A new worktree starts with no work/: the first build of a game would be a full `ab` (11-18 min for DS1, ~26 min for
DS2). ensure_seeded copies main's last good Stage A in instead, on the first need: buildstamp.stale() (harness.py,
session.py gate) or build_game.py / build_ds2.py b or r. session.py start no longer seeds every game up front.
Kept apart from session.py so only this module and its few imports count as build inputs (buildstamp.build_modules).
"""
import os, shutil, subprocess, time

import paths


def git(*args, cwd=paths.MAIN):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True)


def build_cmd(lay):
    return 'build_ds2.py' if lay is paths.DS2 else 'build_game.py'


def _copy_seed_tree(src, dst):
    """Copy Stage A `src` into `dst`, hardlinking read-only files (falls back to copy2 on OSError such as
    cross-device or NTFS link limits). Only `bin/override/*`, `bin/dialog.tlk` and `game.yaml` are copied so
    in-place rewrites (`refresh_rules`) never touch main's Stage A."""
    norm_src = os.path.normcase(os.path.abspath(src))
    mutable_prefix = os.path.normcase(os.path.join(norm_src, 'bin', 'override')) + os.sep
    mutable_files = {
        os.path.normcase(os.path.join(norm_src, 'bin', 'dialog.tlk')),
        os.path.normcase(os.path.join(norm_src, 'game.yaml')),
    }

    def copy_fn(s, d):
        ns = os.path.normcase(os.path.abspath(s))
        if ns in mutable_files or ns.startswith(mutable_prefix):
            return shutil.copy2(s, d)
        try:
            os.link(s, d)
            return d
        except OSError:
            return shutil.copy2(s, d)

    return shutil.copytree(src, dst, copy_function=copy_fn)


def seed_work(wt, lay=paths.DS1, wait=120, main_work=None, dst=None):
    """Copy main's last good Stage A output of game `lay` (WORK/<game>/src + its stamp) into the new worktree wt, so
    its first build is Stage B alone (`build_game.py b`, ~1 min) instead of a full `ab` (11-18 min for DS1, ~26 min
    for DS2). Seeded whenever the branch's own changes since its fork point (none, for a new worktree) touch no
    file main's Stage A read (buildstamp.dependencies), even when main's Stage A predates HEAD's tools/ (stage-a-last-good-seed,
    2026-12-12): WORK/<game>/seed.json records the seeded stamp and the fork, and buildstamp.stale() then asks for
    `ab` only once the branch itself changes a Stage A input. Main's rebuild after the merge stays the check for
    Stage A changes merged meanwhile. Builds write Stage A into src.next and swap it in under WORK's short Stage A
    lock (buildlock.stage_a), which this copy holds too: a running rebuild of main no longer blocks the seed.
    The GemRB demo files Stage A reads must be unchanged. Copied, not linked: Stage A rewrites some files in place
    (refresh_rules), which must not reach main. DS2 too (ds2-main-build-baseline). Returns a one-line note for
    start's output ('' for DS2 while main has no DS2 Stage A).
    main_work: main's WORK (default: this process's paths.WORK, i.e. called from the main checkout); dst: the
    worktree's WORK/<game> (default wt/work/<game>). ensure_seeded passes both when a worktree's build seeds."""
    import buildlock, buildstamp
    mwork = main_work or paths.WORK
    src, stamp_a, cmd = os.path.join(mwork, lay.name, 'src'), os.path.join(mwork, lay.name, os.path.basename(
        lay.stamp_a)), build_cmd(lay)
    fork = git('merge-base', 'HEAD', 'main', cwd=wt).stdout.strip() or git('rev-parse', 'HEAD', cwd=wt).stdout.strip()
    own = set(git('diff', '--name-only', '--no-renames', fork, '--', *buildstamp.INPUTS, cwd=wt).stdout.splitlines())
    bmap = buildstamp.build_map() if own else None
    try:
        with buildlock.stage_a(mwork, 'worktree seed', timeout=wait):
            stamp = buildstamp._read(stamp_a)
            if not stamp or not os.path.isfile(os.path.join(src, 'game.yaml')):
                return '' if lay is paths.DS2 else f"main has no stamped Stage A output: the first build is {cmd} ab"
            changed = sorted(p for p in own if p in stamp['files'] and buildstamp.dependencies(
                p, bmap, deleted=not os.path.exists(os.path.join(wt, p))).get(lay.name) == 'a')
            if changed:
                return (f"the branch changed Stage A inputs since its fork ({', '.join(changed[:3])}): "
                        f"the first build is {cmd} ab")
            if stamp.get('demo') is not None and stamp['demo'] != buildstamp.demo_inputs():
                return (f"main's {lay.name} Stage A used other GemRB demo files than {paths.GEMRB}: "
                        f"the first build is {cmd} ab")
            dst = dst or os.path.join(wt, 'work', lay.name)
            t0 = time.time()
            # copied beside and renamed in last, so a stale() check in another process never sees half a src
            tmp, final = os.path.join(dst, f'src.seed-{os.getpid()}'), os.path.join(dst, 'src')
            try:
                _copy_seed_tree(src, tmp)
                shutil.copy2(stamp_a, os.path.join(dst, os.path.basename(stamp_a)))
                buildstamp._write(os.path.join(dst, buildstamp.SEED),
                                  {'a': buildstamp.stamp_id(stamp), 'from': stamp['commit'], 'fork': fork})
                os.rename(tmp, final)
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True)
                if os.path.isfile(os.path.join(final, 'game.yaml')):
                    return f'work/{lay.name}/src was seeded meanwhile by another build or check: not copied again'
                raise
    except TimeoutError:
        return f"main's Stage A swap lock was held over {wait} s, not copied: the first build is {cmd} ab"
    behind = '' if stamp['commit'] == fork[:len(stamp['commit'])] else f', fork {fork[:8]}'
    return (f"SEEDED work/{lay.name}/src from main's Stage A ({stamp['commit']}{behind}, {time.time() - t0:.0f} s): "
            f"build the game with {cmd} b (~1-1.5 min), or ab after changing a Stage A input in tools/")


def ensure_seeded(lay=paths.DS1, wait=120):
    """Seed this worktree's Stage A of game `lay` from main's on first need (worktree-lazy-seeding, 2026-12-17):
    start no longer copies both games into every worktree (most tasks build neither, many only one); the first
    buildstamp.stale() check (harness.py, session.py gate) or build_game.py / build_ds2.py b or r does it instead.
    Does nothing in the main checkout, when WORK/<game> already holds Stage A output or a stamp (built or seeded
    before: never overwritten), or when this checkout's WORK is main's. Returns seed_work's note ('' when nothing
    was tried). Never raises: a failed copy is removed and only costs the full `ab` build it would have saved."""
    if not paths.IS_WORKTREE:
        return ''
    mwork = os.path.join(paths.MAIN, 'work')
    dst = os.path.dirname(lay.src)
    if (os.path.normcase(os.path.abspath(mwork)) == os.path.normcase(os.path.abspath(paths.WORK))
            or os.path.exists(lay.src) or os.path.exists(lay.stamp_a)):
        return ''
    os.makedirs(dst, exist_ok=True)
    try:
        return seed_work(paths.CHECKOUT, lay, wait=wait, main_work=mwork, dst=dst)
    except Exception as e:
        import buildstamp
        if os.path.exists(lay.src):          # another process seeded it: its stamp and seed record stay
            return f'{lay.name} Stage A seeded meanwhile by another build or check'
        for name in (os.path.basename(lay.stamp_a), buildstamp.SEED):
            try:
                os.remove(os.path.join(dst, name))
            except OSError:
                pass
        return (f'{lay.name} Stage A not seeded from main ({type(e).__name__}: {e}): '
                f'the first build is {build_cmd(lay)} ab')


def selftest():
    """ensure_seeded on a fake main WORK and worktree WORK (temp folders; git runs in this checkout)."""
    import json, tempfile
    from types import SimpleNamespace
    from unittest.mock import patch
    import buildstamp
    fails = []

    def check(name, ok, got=''):
        print(f'  {"ok  " if ok else "FAIL"} {name}' + ('' if ok else f': {got!r}'))
        if not ok:
            fails.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        main, wt = os.path.join(tmp, 'main'), os.path.join(tmp, 'wt')
        msrc = os.path.join(main, 'work', 'ds1', 'src')
        os.makedirs(os.path.join(msrc, 'areas'))
        open(os.path.join(msrc, 'game.yaml'), 'w').write('name: x\n')
        open(os.path.join(msrc, 'areas', 'a.yaml'), 'w').write('a\n')
        stamp = {'commit': 'abc1234', 'files': {}}
        mstamp = os.path.join(main, 'work', 'ds1', 'buildstamp-a.json')
        lay = SimpleNamespace(name='ds1', src=os.path.join(wt, 'work', 'ds1', 'src'),
                              stamp_a=os.path.join(wt, 'work', 'ds1', 'buildstamp-a.json'))
        seedf = os.path.join(wt, 'work', 'ds1', buildstamp.SEED)

        def clean():
            shutil.rmtree(os.path.join(wt, 'work'), ignore_errors=True)

        def leftovers():
            d = os.path.dirname(lay.src)
            return sorted(os.listdir(d)) if os.path.isdir(d) else []

        base = dict(IS_WORKTREE=True, MAIN=main, WORK=os.path.join(wt, 'work'), CHECKOUT=paths.CHECKOUT)
        with patch.multiple(paths, **base):
            with patch.object(paths, 'IS_WORKTREE', False):
                check('main checkout: nothing', ensure_seeded(lay) == '' and not leftovers(), leftovers())
            note = ensure_seeded(lay)
            check('no main stamp: ab note, nothing copied',
                  'main has no stamped Stage A' in note and not os.path.exists(lay.src), note)
            clean()
            json.dump(stamp, open(mstamp, 'w'))
            note = ensure_seeded(lay)
            check('seeds on first need', note.startswith('SEEDED work/ds1/src') and
                  os.path.isfile(os.path.join(lay.src, 'areas', 'a.yaml')) and os.path.isfile(lay.stamp_a) and
                  json.load(open(seedf))['a'] == buildstamp.stamp_id(stamp), note)
            check('read-only files are hardlinked, game.yaml is copied',
                  os.path.samefile(os.path.join(msrc, 'areas', 'a.yaml'), os.path.join(lay.src, 'areas', 'a.yaml')) and
                  not os.path.samefile(os.path.join(msrc, 'game.yaml'), os.path.join(lay.src, 'game.yaml')))
            check('no temp folder left', leftovers() == ['buildstamp-a.json', 'seed.json', 'src'], leftovers())
            open(os.path.join(lay.src, 'game.yaml'), 'w').write('own\n')
            check('seeded once: never overwritten', ensure_seeded(lay) == '' and
                  open(os.path.join(lay.src, 'game.yaml')).read() == 'own\n')
            clean()
            with patch.object(paths, 'WORK', os.path.join(main, 'work')):
                check("WORK is main's: nothing", ensure_seeded(lay) == '' and not leftovers(), leftovers())

            def broken(s, d, **_kw):
                os.makedirs(d)
                raise OSError('disk full')
            with patch.object(shutil, 'copytree', broken):
                note = ensure_seeded(lay)
            check('failed copy: ab note, nothing left', 'not seeded from main (OSError: disk full)' in note and
                  note.endswith('build_game.py ab') and leftovers() == [], (note, leftovers()))
            clean()
            real_rename = os.rename

            def raced(a, b):
                os.makedirs(b)
                open(os.path.join(b, 'game.yaml'), 'w').write('theirs\n')
                return real_rename(a, b)                  # Windows: FileExistsError
            with patch.object(os, 'rename', raced):
                note = ensure_seeded(lay)
            check('raced: the other copy stays', 'seeded meanwhile' in note and
                  open(os.path.join(lay.src, 'game.yaml')).read() == 'theirs\n' and
                  not [f for f in leftovers() if f.startswith('src.seed')], (note, leftovers()))
            clean()
            # the hook: buildstamp.stale() seeds a worktree's missing Stage A before judging it
            with patch.object(buildstamp, 'current', lambda: {}), patch.object(buildstamp, 'demo_inputs', lambda: None):
                s = buildstamp.stale(lay=SimpleNamespace(**vars(lay), stamp_b=os.path.join(tmp, 'none.json')))
            check('stale() seeds, then asks for b only', os.path.isfile(os.path.join(lay.src, 'game.yaml'))
                  and s and s['stage'] == 'b', s)
    print('stageseed selftest:', 'FAIL ' + ', '.join(fails) if fails else 'ok')
    return 1 if fails else 0


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    sys.exit('usage: stageseed.py --selftest')