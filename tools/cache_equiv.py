"""Prove the incremental dialog cache equal to a clean build, so gates may take its output (build-incremental-equivalence).

Builds one game's Stage A once per case, each into its own empty work folder (DS_WORK) with one private cache
(DS_DIALOG_CACHE_DIR) shared by the cases, and compares every file of each tree with the clean build's
(roundtrip.tree / compare_trees): zero differences, no allowed list (.okf/pipeline/translation-cache-design.md,
"Equivalence"). The cases, in order:
  clean    DS_DIALOG_CACHE=off                       the reference
  cold     on, empty cache                           nothing reused, every result stored
  warm     on                                        every cacheable dialog reused (built <= not cacheable)
  serial   on, DS_JOBS=1                             the same reuse without the pool
  damaged  on, a third of the entries cut short and a third with one bit flipped: missed, rebuilt, replaced
  verify   DS_DIALOG_CACHE=verify                    every hit rebuilt and compared, the build stops on a difference
A whole-game run (--full) that passes every case writes a receipt for the dialog builder code it ran
(dialogcache.code_hash) to buildstamp.equivalence_path(), the main checkout's work/dialog-cache/equivalence.json. An
incremental Stage A stamped with that code then satisfies session.py gate, harness.py --gate/--all/--prove and
baselines (buildstamp.equivalent); any edit to that code needs a new run. Main's rebuild always stays clean: it is
the check that catches a wrong entry. A region run (REGION ids) checks the same cases quickly but proves nothing.

The rows of the design's table that test the cache mechanism, not a code version (one changed byte per key part, a
`core.py` edit and its revert, a killed build, two writers, a renumbering change outside the closure) are in
translation-dialog-cache's Result and dialogcache.py --selftest.

--main proves the whole game against this checkout's own full Stage A (WORK/<game>/src) instead of building a clean
one (dialog-cache-receipt-refresh). That tree must be a clean, whole build of the current sources (reference());
it is only read. Code that already has a receipt, passed or failed, is not run again: --full does that. No receipt
is written when a Stage A input changed during the run or a build died without judging the cache (judged()); its log
stays as ROOT-<case>.log. mainbuild.py runs this on main while the rebuilder is idle
(DS_AUTO_EQUIV=1).

usage: cache_equiv.py ds1|ds2 (--full | REGION ...) [--root DIR] [--keep]   (1.5-3 h for --full; ~10 min a region)
       cache_equiv.py ds1|ds2 --main [--root DIR] [--keep]
       cache_equiv.py --selftest
"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildlock, buildstamp, paths, roundtrip
from translate import dialogcache

CASES = ('clean', 'cold', 'warm', 'serial', 'damaged', 'verify')
KEEP = 10                       # receipts kept per game, the newest
SUMMARY = re.compile(r'dialog cache: (\d+) reused, (\d+) built(?:, (\d+) verified)?(?:, (\d+) not cacheable)?'
                     r'(?:, (\d+) damaged entries)?')


def counts(log):
    """The last 'dialog cache:' line of a build log as {'reused', 'built', 'verified', 'uncached', 'damaged'}."""
    found = SUMMARY.findall(log)
    if not found:
        return None
    return dict(zip(('reused', 'built', 'verified', 'uncached', 'damaged'), (int(x or 0) for x in found[-1])))


def damage(cache_dir):
    """Cut every third entry file short and flip one bit in the next one; the number of files changed."""
    files = sorted(os.path.join(d, f) for d, _, fs in os.walk(cache_dir) for f in fs if f.endswith('.bin'))
    n = 0
    for i, p in enumerate(files):
        with open(p, 'rb') as f:
            raw = f.read()
        if i % 3 == 0:
            raw = raw[:len(raw) // 2]
        elif i % 3 == 1:
            k = len(raw) // 2
            raw = raw[:k] + bytes([raw[k] ^ 0x10]) + raw[k + 1:]
        else:
            continue
        with open(p, 'wb') as f:
            f.write(raw)
        n += 1
    return n


def check(case, c, diffs, label, warm=None):
    """The reasons `case` failed (empty: passed). c = counts(), diffs = compare_trees with the clean tree."""
    bad = [f'{len(diffs)} files differ from the clean tree, first: {diffs[:3]}'] if diffs else []
    if case == 'clean':
        return bad + ([f'stamped {label}, not clean'] if (label or {}).get('kind') != 'clean' else [])
    if c is None:
        return bad + ['the build printed no dialog cache summary (cache off?)']
    if case == 'cold' and (c['reused'] or not c['built']):
        bad.append(f'cold cache: {c["reused"]} reused, {c["built"]} built')
    if case in ('warm', 'serial') and (not c['reused'] or c['built'] > c['uncached']):
        bad.append(f'warm cache: {c["reused"]} reused, {c["built"]} built, {c["uncached"]} not cacheable')
    if case == 'serial' and warm and c['reused'] != warm['reused']:
        bad.append(f'DS_JOBS=1 reused {c["reused"]}, the pool {warm["reused"]}')
    if case == 'damaged' and not c['damaged']:
        bad.append('no damaged entry was noticed')
    if case == 'verify' and not c['verified']:
        bad.append('verify compared no entry')
    if case != 'verify' and c['reused'] and (label or {}).get('kind') != 'incremental':
        bad.append(f'reused {c["reused"]} but stamped {label}')
    return bad


def judged(log):
    """Whether a failed Stage A says anything about the dialog code: only a stored entry that differs from a fresh
    build does (driver.py, DS_DIALOG_CACHE=verify). A killed build, a full disk or a crash proves nothing."""
    return bool(re.search(r'dialog cache: the stored .* differs from a fresh build', log))


def not_reference(stamp, moved):
    """Why the Stage A stamped `stamp` cannot stand in for the clean case, or None. moved: the Stage A inputs that
    differ from the sources it was built from (buildstamp.changed)."""
    if not stamp:
        return 'no Stage A here'
    if stamp.get('partial') is not None:
        return 'its Stage A is partial'
    if (stamp.get('translation') or {}).get('kind', 'clean') != 'clean':
        return 'its Stage A reused stored dialogs'
    if moved:
        return f'Stage A inputs changed since it was built: {", ".join(moved[:3])}'
    return None


def reference(lay):
    """(tree, stamp, None) of this checkout's own Stage A of `lay` for --main, else (None, stamp, why not)."""
    with buildlock.stage_a(paths.WORK):                      # no build swaps it while it is read
        stamp = buildstamp._read(lay.stamp_a)
        why = not_reference(stamp, buildstamp.changed(stamp['files'], buildstamp.current(), lay, 'a') if stamp else [])
        if why or not os.path.isdir(lay.src):
            return None, stamp, why or 'no Stage A here'
        return roundtrip.tree(lay.src), stamp, None


def run(game, args, root, keep=False, ref=None):
    """Every case of CASES; ({case: result}, passed, code). ref: (tree, stamp) of a clean build made already
    (reference()), which replaces the clean case. code is None when what was proven is unknown (sources changed)."""
    lay = paths.DS2 if game == 'ds2' else paths.DS1
    script = os.path.join(paths.CHECKOUT, 'tools', 'build_ds2.py' if game == 'ds2' else 'build_game.py')
    code = dialogcache.code_hash()
    before = ref[1]['files'] if ref else buildstamp.current()
    if os.path.isdir(root):
        shutil.rmtree(root)
    cache = os.path.join(root, 'cache')
    os.makedirs(cache)
    clean, out, warm, died = None, {}, None, None
    if ref:
        clean = ref[0]
        out['clean'] = {'reference': ref[1].get('commit'), 'label': ref[1].get('translation'), 'files': len(clean),
                        'fail': []}
        print(f'{game} clean: the Stage A built at {ref[1].get("commit")}, {len(clean)} files', flush=True)
    for case in CASES:
        if case in out:
            continue
        work = os.path.join(root, case)
        env = dict(os.environ, DS_WORK=work, DS_DIALOG_CACHE_DIR=cache, DS_REMOTE_SLOTS='0',
                   DS_DIALOG_CACHE={'clean': 'off', 'verify': 'verify'}.get(case, 'on'))
        if case == 'serial':
            env['DS_JOBS'] = '1'
        r = {}
        if case == 'damaged':
            r['damaged_files'] = damage(cache)
        print(f'{game} {case}: Stage A {" ".join(args)} into {work}', flush=True)
        t = time.time()
        p = subprocess.run([sys.executable, script, 'a', *args], env=env, cwd=paths.CHECKOUT,
                           capture_output=True, text=True, errors='replace')
        r['seconds'] = round(time.time() - t)
        log = p.stdout + p.stderr
        with open(os.path.join(root, f'{case}.log'), 'w', encoding='utf-8') as f:
            f.write(log)
        src = os.path.join(work, lay.name, 'src')
        stamp = buildstamp._read(os.path.join(work, lay.name, 'buildstamp-a.json')) or {}
        label = stamp.get('translation')
        c = counts(log)
        r.update(c or {}, label=label)
        if p.returncode or not os.path.isdir(src):
            r['fail'] = [f'exit {p.returncode}: ' + ' | '.join(log.strip().splitlines()[-3:])]
            shutil.copyfile(os.path.join(root, f'{case}.log'), f'{root}-{case}.log')
            if not judged(log):
                died = case
        else:
            t = roundtrip.tree(src)
            if case == 'clean':
                clean = t
            r['files'] = len(t)
            r['fail'] = check(case, c, roundtrip.compare_trees(t, clean), label, warm)
            if (label or {}).get('kind') == 'incremental' and label.get('code') != code:
                r['fail'].append(f'stamped code {label.get("code")}, this run started with {code}')
        if case == 'warm':
            warm = c
        out[case] = r
        print(f'{game} {case}: {r["seconds"]} s, ' + (f'{c["reused"]} reused, {c["built"]} built, ' if c else '')
              + (f'FAILED: {"; ".join(r["fail"])}' if r['fail'] else f'{r["files"]} files, 0 differences'), flush=True)
        if not keep and case != 'clean':
            shutil.rmtree(work, ignore_errors=True)
        if r['fail']:
            break
    if not keep:
        shutil.rmtree(root, ignore_errors=True)
    passed = len(out) == len(CASES) and not any(r['fail'] for r in out.values())
    if dialogcache.code_hash() != code:
        print(f'the dialog builder code changed during the run ({code} -> {dialogcache.code_hash()}): no receipt')
        code = None
    moved = buildstamp.changed(before, buildstamp.current(), lay, 'a')
    if died:
        print(f'the {died} build died without judging the cache: no receipt (its log: {root}-{died}.log)')
        code = None
    if moved:
        print(f'Stage A inputs changed during the run ({", ".join(moved[:3])}): no receipt')
        code = None
    return out, passed, code


def record(game, code, cases, passed, full, path=None):
    """Add the receipt for `code` (newest first, KEEP per game) to the receipts file, written atomically."""
    path = path or buildstamp.equivalence_path()
    data = buildstamp._read(path) or {}
    head = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=paths.CHECKOUT, capture_output=True,
                          text=True).stdout.strip()
    entry = {'passed': passed, 'full': full, 'at': datetime.datetime.now().isoformat(timespec='seconds'),
             'commit': head, 'cases': cases}
    g = {code: entry, **{k: v for k, v in (data.get(game) or {}).items() if k != code}}
    data[game] = dict(list(g.items())[:KEEP])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.tmp')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def selftest():
    fails = []
    def case(name, got, want):
        if got != want:
            fails.append(name)
            print(f'FAIL {name}: got {got!r}, want {want!r}')
    case('summary parse', counts('x\n  dialog cache: 5 reused, 2 built, 5 verified, 1 not cacheable, 3 damaged entries\n'),
         {'reused': 5, 'built': 2, 'verified': 5, 'uncached': 1, 'damaged': 3})
    case('summary: the last line, short form', counts('dialog cache: 1 reused, 9 built\ndialog cache: 4 reused, 0 built'),
         {'reused': 4, 'built': 0, 'verified': 0, 'uncached': 0, 'damaged': 0})
    case('no summary', counts('cache off'), None)
    inc = {'kind': 'incremental', 'reused': 4}
    warm = {'reused': 4, 'built': 1, 'verified': 0, 'uncached': 1, 'damaged': 0}
    case('warm passes', check('warm', warm, [], inc), [])
    case('warm with a rebuilt cacheable dialog', len(check('warm', dict(warm, built=2), [], inc)), 1)
    case('a differing file fails', len(check('cold', dict(warm, reused=0, built=4), [('a.d', 'content differs')],
                                             {'kind': 'clean'})), 1)
    case('serial reuse differs from the pool', len(check('serial', dict(warm, reused=3), [], inc, warm)), 1)
    case('clean stamped incremental', len(check('clean', None, [], inc)), 1)
    case('damaged unnoticed', len(check('damaged', warm, [], inc)), 1)
    case('a verify mismatch is a verdict', judged("RuntimeError: dialog cache: the stored G1 differs from a fresh build "
                                                  "(DS_DIALOG_CACHE=verify)"), True)
    case('a killed build is none', judged("build pool (ds1 Stage A): slot 0 of 3 taken\n  dialogs: {'dialogs': 166}"), False)
    ok = {'translation': {'kind': 'clean', 'reused': 0}}
    case('reference: a clean whole build', not_reference(ok, []), None)
    case('reference: refused', [bool(not_reference(s, m)) for s, m in (
        (None, []), (dict(ok, partial=[0x2A]), []), ({'translation': inc}, []), (ok, ['tools/items.py']))], [True] * 4)
    with tempfile.TemporaryDirectory() as d:
        sub = os.path.join(d, 'ds1-x')
        os.makedirs(sub)
        orig = {}
        for i in range(6):
            p = os.path.join(sub, f'{i}.bin')
            orig[p] = dialogcache.pack([f'r{i}'])
            with open(p, 'wb') as f:
                f.write(orig[p])
        case('damage: two in three files', damage(d), 4)
        bad = []
        for p, raw in sorted(orig.items()):
            try:
                with open(p, 'rb') as f:
                    dialogcache.unpack(f.read())
            except Exception:
                bad.append(os.path.basename(p))
        case('damage: each changed file is unreadable', bad, ['0.bin', '1.bin', '3.bin', '4.bin'])
        rec = os.path.join(d, 'r', 'equivalence.json')
        for i in range(KEEP + 2):
            record('ds1', f'c{i}', {}, True, True, rec)
        record('ds1', 'c5', {}, False, True, rec)
        data = json.load(open(rec, encoding='utf-8'))
        case('receipts: newest first, KEEP kept', list(data['ds1'])[:2] + [len(data['ds1'])], ['c5', f'c{KEEP + 1}', KEEP])
        case('receipts: a failed rerun replaces a pass', buildstamp.equivalent('ds1', 'c5', data), False)
        case('receipts: proven code', buildstamp.equivalent('ds1', f'c{KEEP + 1}', data), True)
    print('cache_equiv selftest: ' + (f'{len(fails)} FAILED' if fails else 'OK'))
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ['--selftest']:
        return selftest()
    if not argv or argv[0] not in ('ds1', 'ds2'):
        sys.exit(__doc__)
    game, rest = argv[0], argv[1:]
    keep = '--keep' in rest
    root = os.path.join(paths.OUT, 'cache-equiv', game)
    if '--root' in rest:
        i = rest.index('--root')
        root = os.path.abspath(rest[i + 1])
        del rest[i:i + 2]
    args = [a for a in rest if a != '--keep']
    ref = None
    if args == ['--main']:
        code = dialogcache.code_hash()
        old = ((buildstamp._read(buildstamp.equivalence_path()) or {}).get(game) or {}).get(code)
        if old:
            print(f'{game} code {code}: receipt of {old.get("at")} {"passed" if old.get("passed") else "FAILED"}, '
                  'nothing to run')
            return 0 if old.get('passed') else 1
        tree, stamp, why = reference(paths.DS2 if game == 'ds2' else paths.DS1)
        if why:
            sys.exit(f'{game}: {why}; build it first (a --full, DS_DIALOG_CACHE=off) or use --full')
        ref, args = (tree, stamp), ['--full']
    full = args == ['--full']
    if not args:
        sys.exit('give --full or region ids')
    cases, passed, code = run(game, args, root, keep, ref)
    if full and code:
        record(game, code, cases, passed, True)
        print(f'receipt for {game} code {code}: {"passed" if passed else "FAILED"} ({buildstamp.equivalence_path()})')
    print(f'{game} cache equivalence ({"whole game" if full else "regions " + " ".join(args)}): '
          + ('PASSED' if passed else 'FAILED'))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)
    sys.exit(main(sys.argv[1:]))
