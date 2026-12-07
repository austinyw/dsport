"""Build and run tools/lib_ticks/logic_poc.cpp: GemRB's core as a library, stepping DS1 game ticks headless.

Usage: lib_ticks.py [--build-only] [area] [ticks] [action ...]
       lib_ticks.py run [--harness] scenario ...   (the library logic runner, logic_runner.cpp: logic-only
         scenarios in one process; prints PASS/FAIL/SKIP/CRASH and times, --harness also times harness.py)
  e.g. lib_ticks.py D1RG03 15000 'SetGlobal("DS_AREA","GLOBAL",1042)' 'SetGlobalTimer("T","GLOBAL",30)'
Builds against the ship tree (gemrb-wt\\ship, its build gemrb-build\\ship) into build\\lib_ticks, writes
build\\lib_ticks\\poc.cfg (UseAsLibrary=1, the DS1 game of paths.GAME) and runs the driver with
paths.GEMRB on PATH for gemrb_core.dll. Prints the driver's "POC ..." lines; the full log is
build\\lib_ticks\\poc.log. Findings: task gemrb-library-logic-runner.
"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

CMAKE = r'C:\Program Files\CMake\bin\cmake.exe'
SHIP_SRC = os.path.join(paths.ROOT, 'gemrb-wt', 'ship')
SHIP_BUILD = os.path.join(paths.ROOT, 'gemrb-build', 'ship')
VCPKG_INC = os.path.join(paths.ROOT, 'gemrb-build', 'vcpkg_installed', 'x64-windows', 'include')
SRC = os.path.join(paths.HERE, 'lib_ticks')
OUT = os.path.join(paths.CHECKOUT, 'build', 'lib_ticks')   # this checkout's, even when DS_OUT names another game
EXE = os.path.join(OUT, 'RelWithDebInfo', 'logic_poc.exe')


def build(force=False):
    os.makedirs(OUT, exist_ok=True)
    if not force and os.path.exists(RUNNER):
        src_mtime = max(os.path.getmtime(os.path.join(SRC, f))
                        for f in ('logic_runner.cpp', 'logic_poc.cpp', 'CMakeLists.txt')
                        if os.path.exists(os.path.join(SRC, f)))
        if os.path.getmtime(RUNNER) >= src_mtime:
            return
    log = os.path.join(OUT, 'build.log')
    with open(log, 'w') as f:
        for cmd in ([CMAKE, '-S', SRC, '-B', OUT, '-G', 'Visual Studio 17 2022', '-A', 'x64',
                     f'-DGEMRB_SRC={SHIP_SRC}', f'-DGEMRB_BUILD={SHIP_BUILD}', f'-DVCPKG_INC={VCPKG_INC}'],
                    [CMAKE, '--build', OUT, '--config', 'RelWithDebInfo', '--', '/m', '/v:minimal', '/nologo']):
            if subprocess.call(cmd, stdout=f, stderr=subprocess.STDOUT):
                sys.exit(f'build failed, see {log}')


def screen_size(lay=paths.DS1):
    """The harness's Width/Height (the test cfg's): the viewport decides which actors always get script updates."""
    try:
        with open(lay.test_cfg, encoding='utf-8') as f:
            return [l.strip() for l in f if l.startswith(('Width=', 'Height='))]
    except OSError:
        return []


def write_cfg(lay=paths.DS1):
    cfg = os.path.join(OUT, f'poc-{lay.name}.cfg')
    with open(cfg, 'w') as f:
        f.write('\n'.join([
            'GameType=darksun', f'GamePath={lay.game}', f'GemRBPath={paths.GEMRB}',
            f'PluginsPath={os.path.join(paths.GEMRB, "plugins")}',
            f'CachePath={os.path.join(OUT, f"cache-{lay.name}")}',
            f'SavePath={os.path.join(OUT, f"saves-{lay.name}")}',
            'UseAsLibrary=1', 'AudioDriver=none', 'MaxPartySize=4', *screen_size(lay),
            f'DebugMode={os.environ.get("LIB_DEBUGMODE", 0)}', '']))   # e.g. 4: log GameScript actions
    return cfg


TICKS_PER_S = 15   # GemRB's game ticks per second of play at normal speed
RUNNER = os.path.join(OUT, 'RelWithDebInfo', 'logic_runner.exe')
STEP_INFO = {'label', 'time', 'timeout', 'who'}   # keys that only qualify a step


def ticks(ms):
    return max(1, -(-int(ms) * TICKS_PER_S // 1000))


def to_commands(sc):
    """A scenario (dict) -> the runner's command lines, or raise ValueError naming what it cannot run."""
    start = sc.get('start', {})
    bad = sorted(set(start) - {'area', 'pos', 'pre_globals', 'globals', 'items', 'actions', 'party'})
    bad += sorted(set(sc) & {'menu_steps', 'return_steps', 'sto', 'cfg', 'watch_actors'})
    party = start.get('party', 1)
    if not isinstance(party, int):
        bad.append('custom party')
    if 'area' not in start:
        bad.append('no start.area')
    out = ['SCN\t' + sc['name'], f'PARTY\t{party}'] + ['WATCH\t' + g for g in sc.get('watch', [])]
    out += [f'PREGLOBAL\t{k}\t{v}' for k, v in start.get('pre_globals', {}).items()]
    x, y = start.get('pos', (-1, -1))
    out.append(f'AREA\t{start.get("area", "")}\t{x}\t{y}')
    out += [f'GLOBAL\t{k}\t{v}' for k, v in start.get('globals', {}).items()]
    out += ['ITEM\t' + r for r in start.get('items', [])]
    out += ['DO\t1\t' + a for a in start.get('actions', [])]
    for i, st in enumerate(sc.get('steps', [])):
        kind = sorted(set(st) - STEP_INFO)
        k = kind[0] if len(kind) == 1 else None
        if k in ('until', 'expect') and not isinstance(st[k], str):
            k = None   # a list with OR(n) groups
        if k == 'info':   # debugging only
            out.append('INFO\t' + st['info'])
        elif k == 'wait':
            out.append(f'TICKS\t{ticks(st["wait"])}')
        elif k == 'do':
            out.append(f'DO\t{st.get("who", 1)}\t{st["do"]}')
            out.append(f'TICKS\t{ticks(st.get("time", 500))}')
        elif k == 'until':
            out.append(f'UNTIL\t{ticks(st.get("timeout", 10000))}\t{st["until"]}')
        elif k == 'expect':
            out.append(f'EXPECT\t{st.get("label", st["expect"])}\t{st["expect"]}')
        elif k == 'combat' and isinstance(st['combat'], dict) and 'death' not in st['combat']:
            pass   # evaluated in run_batch from the scenario's GemRB combat log (harness.parse_combat)
        else:
            bad.append(f'step {i} {"/".join(kind)}')
    if bad:
        raise ValueError(', '.join(bad))
    return out + ['END']


def load_scenario(name):
    path = name if name.endswith('.json') else os.path.join(paths.CHECKOUT, 'tests', 'scenarios', name + '.json')
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def run_batch(names, log, lay=paths.DS1):
    """Run the named scenarios (or scenario dicts) in one runner process (restarted after a crash).
    Returns {name: result}."""
    import harness   # compile_scripts: a scenario's "baf" -> the game's override
    harness.use_layout(lay)
    lines, order = [], []
    results = {}
    combat_expects = {}
    for n in names:
        sc = n if isinstance(n, dict) else load_scenario(n)
        try:
            cmds = to_commands(sc)
        except ValueError as e:
            results[sc['name']] = {'status': 'SKIP', 'why': str(e)}
            continue
        harness.compile_scripts(sc)
        lines += cmds
        order.append(sc['name'])
        ce = [(st.get('label') or ('combat ' + json.dumps(st['combat'])), st['combat'])
              for st in sc.get('steps', []) if 'combat' in st]
        if ce:
            combat_expects[sc['name']] = ce
    if not order:
        results['_batch_s'] = 0.0
        return results
    cmdfile = os.path.join(OUT, f'batch-{lay.name}.txt')
    with open(cmdfile, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    env = dict(os.environ, PATH=paths.GEMRB + os.pathsep + os.environ['PATH'])
    first, t0 = 0, time.time()
    combat_log = os.path.join(OUT, f'scn_combat-{lay.name}.log')
    with open(log, 'w', encoding='utf-8', errors='replace') as lf:
        while first < len(order):
            p = subprocess.run([RUNNER, write_cfg(lay), cmdfile, str(first)], capture_output=True, env=env,
                               text=True, errors='replace')
            lf.write(p.stdout + p.stderr)
            cur, cur_name, scn_lines = None, None, []
            for line in p.stdout.splitlines():
                if not line.startswith('RUN '):
                    if cur is not None:
                        scn_lines.append(line)
                    continue
                w = line.split(' ')
                if w[1] == 'scn':
                    cur_name = w[3]
                    key = w[3] if w[3] not in results else f'{w[3]}#{w[2]}'   # a scenario run twice in one batch
                    cur = results[key] = {'status': 'CRASH', 'lines': []}
                    scn_lines = []
                    first = int(w[2]) + 1
                elif w[1] == 'end' and cur is not None:
                    cur['status'] = w[3]
                    cur.update(kv.split('=') for kv in w[4:])
                    if cur_name in combat_expects:
                        with open(combat_log, 'w', encoding='utf-8') as cf:
                            cf.write('\n'.join(scn_lines) + '\n')
                        attacks = harness.parse_combat(combat_log)
                        for label, spec in combat_expects[cur_name]:
                            ok = harness.eval_combat_expect(spec, attacks, [])
                            cur['lines'].append(f'expect {"ok" if ok else "FAIL"} {label} (attacks={len(attacks)})')
                            if not ok:
                                cur['status'] = 'FAIL'
                    scn_lines = []
                elif w[1] == 'init_s':
                    pass
                elif cur is not None and w[1] != 'guiscript':
                    cur['lines'].append(line[4:])
            if p.returncode not in (0, 3) and cur is None:
                sys.exit(f'logic_runner exited {p.returncode:#x} before any scenario, see {log}')
    results['_batch_s'] = time.time() - t0
    return results


def run_for_harness(scs, lay=paths.DS1):
    """Run scenario dicts on the headless library runner for harness.py (--all / --gate / single).
    Returns list of (name, ok, text, log_path) matching harness.run_all's result tuple."""
    os.makedirs(OUT, exist_ok=True)
    build()
    log = os.path.join(OUT, f'runner-{lay.name}.log')
    res = run_batch(scs, log, lay=lay)
    res.pop('_batch_s', None)
    out = []
    for sc in scs:
        name = sc['name']
        r = res.get(name, {'status': 'FAIL', 'why': 'missing from runner output'})
        ok = r['status'] == 'PASS'
        secs = float(r.get('setup_s', 0)) + float(r.get('run_s', 0))
        head = f"scenario {name}: {r['status']}  (lib runner, {secs:.1f}s, ticks {r.get('ticks', '?')})"
        if r.get('why'):
            head += f"  {r['why']}"
        text = '\n'.join([head] + r.get('lines', []))
        print(f"{'PASS' if ok else 'FAIL'} (lib) {name:28} {secs:4.1f}s"
              + ('' if ok else f'  {log}'), flush=True)
        out.append((name, ok, text, log))
    return out


def main_run(args):
    """lib_ticks.py run [--ds2] [--harness] name ...: run scenarios on the library runner; --harness also times harness.py."""
    with_harness = '--harness' in args
    lay = paths.DS2 if '--ds2' in args else paths.DS1
    names = [a for a in args if not a.startswith('--')]
    os.makedirs(OUT, exist_ok=True)
    build()
    res = run_batch(names, os.path.join(OUT, f'runner-{lay.name}.log'), lay=lay)
    batch = res.pop('_batch_s')
    for name, r in res.items():
        extra = r.get('why') or f'setup {float(r.get("setup_s", 0)):.2f}s run {float(r.get("run_s", 0)):.2f}s ticks {r.get("ticks", "?")}'
        print(f'{r["status"]:5} {name}: {extra}')
        for line in r.get('lines', []):
            if 'FAIL' in line or 'TIMEOUT' in line or line.startswith(('error', 'crash', 'watch', 'fresh')):
                print('      ' + line)
        if r['status'] == 'CRASH':
            print('      (an access violation: most likely a dialog, BeginDialog -> SetCutSceneMode needs the window manager)')
        if with_harness and r['status'] != 'SKIP' and '#' not in name:
            t = time.time()
            rc = subprocess.call([sys.executable, os.path.join(paths.HERE, 'harness.py'), '--stale-ok', name],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f'      harness: {"PASS" if rc == 0 else "FAIL"} {time.time() - t:.1f}s')
    print(f'batch: {len(res)} scenarios in {batch:.1f}s (one process, restarted after a crash)')
    if any(r['status'] not in ('PASS', 'SKIP') for r in res.values()):
        sys.exit(1)


def main():
    args = sys.argv[1:]
    if args[:1] == ['run']:
        return main_run(args[1:])
    os.makedirs(OUT, exist_ok=True)
    build()
    if args[:1] == ['--build-only']:
        return
    if not os.path.isdir(paths.GAME):
        sys.exit(f'no DS1 build at {paths.GAME}: run tools/build_game.py first (or set DS_OUT)')
    env = dict(os.environ, PATH=paths.GEMRB + os.pathsep + os.environ['PATH'])
    log = os.path.join(OUT, 'poc.log')
    with open(log, 'w') as f:
        rc = subprocess.call([EXE, write_cfg(), *args], stdout=f, stderr=subprocess.STDOUT, env=env)
    with open(log, errors='replace') as f:
        for line in f:
            if line.startswith('POC'):
                print(line.rstrip())
    if rc:
        sys.exit(f'logic_poc exited {rc:#x}, see {log}')


if __name__ == '__main__':
    main()
