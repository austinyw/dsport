"""MCP server (stdio) for a live, headless GemRB game: one logic_runner per game, kept open between calls.

Usage: gemrb_mcp.py             serve MCP on stdin/stdout (Claude Code starts it from .mcp.json)
       gemrb_mcp.py --selftest  start a server as a subprocess and drive it through the protocol
Task gemrb-live-mcp. The runner is tools/lib_ticks/logic_runner.cpp in interactive mode (commands on stdin, each
reply ended by "RUN ready"): GemRB's core as a library on game ticks, no window; the core's own GUI script calls
get a stub, while the py tool reaches the real GUIScript engine (see .okf/testing/gemrb-library-mode.md).
The game is this checkout's build (paths.GAME / the DS2 layout), or DS_OUT's. A runner idle for IDLE_S is stopped,
so it never holds a game build open while mainbuild swaps it in; the next call says the game must be loaded again.
No dependency beyond the stdlib: the MCP subset used is initialize, tools/list, tools/call and ping.
"""
import json, os, queue, re, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_ticks, paths

PROTOCOL = '2025-06-18'
IDLE_S = 15 * 60
REPLY_S = 120          # one command's reply; a long TICKS or UNTIL can take a while
MAX_LINES = 300
ANSI = re.compile(r'\x1b\[[0-9;]*m')
GAMES = {'ds1': paths.DS1, 'ds2': paths.DS2}


class Runner:
    """One logic_runner process in interactive mode."""

    def __init__(self, game):
        self.game, self.proc, self.loaded, self.last = game, None, False, 0.0
        self.lines = queue.Queue()

    def start(self):
        lib_ticks.build()
        lay = GAMES[self.game]
        if not os.path.isdir(lay.game):
            raise RuntimeError(f'no {self.game} game build at {lay.game}: build it first (build_game.py / build_ds2.py)')
        env = dict(os.environ, PATH=paths.GEMRB + os.pathsep + os.environ['PATH'])
        self.proc = subprocess.Popen([lib_ticks.RUNNER, lib_ticks.write_cfg(lay), '-'], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True,
                                     encoding='utf-8', errors='replace', bufsize=1,
                                     creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        self.lines = queue.Queue()
        threading.Thread(target=self._pump, args=(self.proc, self.lines), daemon=True).start()
        self.loaded = False
        return self._read(REPLY_S)   # up to the first "RUN ready"

    @staticmethod
    def _pump(proc, q):
        for line in proc.stdout:
            q.put(ANSI.sub('', line.rstrip('\n')))
        q.put(None)

    def _read(self, timeout):
        out, end = [], time.time() + timeout
        while True:
            try:
                line = self.lines.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                self.stop()
                out.append(f'RUN timeout: no reply in {timeout} s, runner stopped')
                return out
            if line is None:
                rc = self.proc.wait() if self.proc else None
                self.proc = None
                self.loaded = False
                # the GemRB log lines before the end say what happened (an error, an assert): keep the last ones
                tail = [l for l in out if l.strip() and not l.startswith('RUN ')][-12:]
                out = [l for l in out if l.startswith('RUN ')] + ['RUN last ' + l.strip() for l in tail]
                code = f'{rc & 0xffffffff:#x}' if rc is not None else '?'
                out.append(f'RUN exited: the runner ended (exit code {code}); load the game again')
                return out
            if line == 'RUN ready':
                return out
            out.append(line)

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self):
        if self.proc:
            try:
                self.proc.kill()
            except OSError:
                pass
        self.proc, self.loaded = None, False

    def send(self, *commands, timeout=REPLY_S):
        if not self.alive():
            self.start()
        self.last = time.time()
        out = []
        for c in commands:
            self.proc.stdin.write(c + '\n')
            self.proc.stdin.flush()
            out += self._read(timeout)
            if not self.alive():
                break
        self.last = time.time()
        return out


RUNNERS = {g: Runner(g) for g in GAMES}


def reaper():
    while True:
        time.sleep(30)
        for r in RUNNERS.values():
            if r.alive() and time.time() - r.last > IDLE_S:
                r.stop()


def shape(lines, log_filter=None, log=False):
    """RUN lines without the prefix; GemRB log lines only if log or they match log_filter."""
    pat = re.compile(log_filter) if log_filter else None
    out = []
    for l in lines:
        if l.startswith('RUN '):
            out.append(l[4:])
        elif l.strip() and (log or (pat and pat.search(l))):
            out.append('log ' + l.strip())
    if len(out) > MAX_LINES:
        out = out[:MAX_LINES] + [f'... {len(out) - MAX_LINES} more lines cut (narrow the query)']
    return '\n'.join(out) or '(no output)'


def need(game):
    r = RUNNERS[game]
    if not r.loaded or not r.alive():
        raise RuntimeError(f'{game}: no game loaded (call load first; a runner restart or idle stop clears it)')
    return r


def tab(*parts):
    return '\t'.join(str(p) for p in parts)


# --- tools -------------------------------------------------------------------------------------------------------

def t_load(game='ds1', area='', party=1, x=-1, y=-1, pre_globals=None, globals=None, items=None, actions=None):
    r = RUNNERS[game]
    if not r.alive():
        r.start()
    cmds = ['NEW', tab('PARTY', party)]
    cmds += [tab('PREGLOBAL', k, v) for k, v in (pre_globals or {}).items()]
    cmds.append(tab('AREA', area or '', x, y))
    cmds += [tab('GLOBAL', k, v) for k, v in (globals or {}).items()]
    cmds += [tab('ITEM', i) for i in items or []]
    cmds += [tab('DO', 1, a) for a in actions or []]
    cmds.append('AREAINFO')
    t = time.time()
    out = r.send(*cmds)
    r.loaded = r.alive()
    return shape(out) + f'\nload_s={time.time() - t:.2f}'


def t_areainfo(game='ds1'):
    return shape(need(game).send('AREAINFO'))


def t_actors(game='ds1', filter=''):
    lines = need(game).send('ACTORS')
    if filter:
        f = filter.lower()
        lines = [l for l in lines if not l.startswith('RUN actor ') or f in l.lower()]
    return shape(lines)


def t_actor(game='ds1', who='Player1'):
    return shape(need(game).send(tab('ACTOR', who)))


def t_globals(game='ds1', prefix=''):
    return shape(need(game).send(tab('GLOBALS', prefix) if prefix else 'GLOBALS'))


def t_set_global(game='ds1', name='', value=0):
    r = need(game)
    return shape(r.send(tab('GLOBAL', name, int(value)), tab('GLOBALS', name)))


def t_eval(game='ds1', trigger='', who='0'):
    return shape(need(game).send(tab('EVAL', who, trigger)))


def t_py(game='ds1', code='', log_filter=None):
    # the runner reads one command per line: send the code hex-encoded
    return shape(need(game).send(tab('PYHEX', code.encode('utf-8').hex())), log_filter)


def t_do(game='ds1', action='', who='Player1', ticks=0, log_filter=None):
    cmds = [tab('DOAS', who, action)] + ([tab('TICKS', int(ticks))] if ticks else [])
    return shape(need(game).send(*cmds), log_filter)


def t_tick(game='ds1', n=15, log_filter=None):
    t = time.time()
    out = need(game).send(tab('TICKS', int(n)), 'AREAINFO')
    return shape(out, log_filter) + f'\ntick_s={time.time() - t:.2f}'


def t_until(game='ds1', trigger='', max_ticks=150, log_filter=None):
    return shape(need(game).send(tab('UNTIL', int(max_ticks), trigger), 'AREAINFO'), log_filter)


def t_restart(game='ds1'):
    r = RUNNERS[game]
    r.stop()
    return shape(r.start()) + '\nrunner restarted: call load'


GAME = {'type': 'string', 'enum': list(GAMES), 'default': 'ds1', 'description': 'which game build'}
WHO = {'type': 'string', 'description': '0 or "area" (the current area), PlayerN or a party slot, or a script name '
                                        '(DS<oid>, as ACTORS lists them)'}
LOGF = {'type': 'string', 'description': 'regex: also return GemRB log lines that match (e.g. "GameScript|COMBAT")'}


def obj(props, required=()):
    return {'type': 'object', 'properties': props, 'required': list(required)}


TOOLS = {
    'load': (t_load, 'Start a new game in the headless runner (the runner starts if needed, ~0.5 s) and travel '
                     'the party to an area. Every other tool needs this first. Same start fields as a scenario.',
             obj({'game': GAME, 'area': {'type': 'string', 'description': 'area resref, e.g. D1RG03; empty: the '
                                         "game's start area"},
                  'party': {'type': 'integer', 'description': 'pregen party (dspregen.2da), 0: protagon only',
                            'default': 1},
                  'x': {'type': 'integer', 'default': -1}, 'y': {'type': 'integer', 'default': -1},
                  'pre_globals': {'type': 'object', 'description': 'globals set before the travel'},
                  'globals': {'type': 'object', 'description': 'globals set after the travel'},
                  'items': {'type': 'array', 'items': {'type': 'string'}, 'description': 'items for Player1'},
                  'actions': {'type': 'array', 'items': {'type': 'string'}, 'description': 'actions on Player1'}})),
    'areainfo': (t_areainfo, 'The current area, game time, party size, actor count, dialog/freeze/fade state.',
                 obj({'game': GAME})),
    'actors': (t_actors, "The current area's actors, one line each: script name, name, position, HP, EA, general, "
                         'race, class, level, state bits, stance, party slot, queued actions, dialog, override script.',
               obj({'game': GAME, 'filter': {'type': 'string', 'description': 'keep lines containing this text'}})),
    'actor': (t_actor, 'One actor in full: the actors line plus AC, global id, all script slots, current action id '
                       'and queue length, and its locals.', obj({'game': GAME, 'who': WHO}, ['who'])),
    'globals': (t_globals, "The game's globals, sorted (optionally only names starting with prefix).",
                obj({'game': GAME, 'prefix': {'type': 'string'}})),
    'set_global': (t_set_global, 'Set a global (as SetGlobal on GLOBAL scope).',
                   obj({'game': GAME, 'name': {'type': 'string'}, 'value': {'type': 'integer'}}, ['name', 'value'])),
    'eval': (t_eval, 'Evaluate a trigger now in the context of who (a script name, PlayerN, or the area): '
                     'returns 1 or 0. Example: See(NearestEnemyOf(Myself)).',
             obj({'game': GAME, 'trigger': {'type': 'string'}, 'who': WHO}, ['trigger'])),
    'py': (t_py, "Run Python in the game's real GUIScript engine (CPython, the GemRB module, the build's "
                 'GUIScripts importable: GUICommon, CommonTables, DS rules modules); started on first use. An '
                 'expression returns its repr, statements return ok, an exception its traceback. Window calls '
                 'have no window manager. Example: GemRB.GetCombatDetails(1, 0).',
           obj({'game': GAME, 'code': {'type': 'string'}, 'log_filter': LOGF}, ['code'])),
    'do': (t_do,"Run an action on who (GameScript::ExecuteString, queued as the actor's own), then optionally step "
                 'ticks so it can play out.',
           obj({'game': GAME, 'action': {'type': 'string'}, 'who': WHO,
                'ticks': {'type': 'integer', 'description': 'game ticks to step after (15 a second)', 'default': 0},
                'log_filter': LOGF}, ['action'])),
    'tick': (t_tick, 'Step n game ticks (15 a second of play), then report areainfo.',
             obj({'game': GAME, 'n': {'type': 'integer', 'default': 15}, 'log_filter': LOGF})),
    'until': (t_until, 'Step ticks until a trigger (area context) holds, at most max_ticks.',
              obj({'game': GAME, 'trigger': {'type': 'string'}, 'max_ticks': {'type': 'integer', 'default': 150},
                   'log_filter': LOGF}, ['trigger'])),
    'restart': (t_restart, 'Kill and restart the runner (after a crash or a hang). The game must be loaded again.',
                obj({'game': GAME})),
}


def handle(msg):
    method, mid = msg.get('method'), msg.get('id')
    if mid is None:
        return None   # a notification
    if method == 'initialize':
        ver = msg.get('params', {}).get('protocolVersion') or PROTOCOL
        result = {'protocolVersion': ver, 'capabilities': {'tools': {}},
                  'serverInfo': {'name': 'gemrb-live', 'version': '0.1'},
                  'instructions': 'A live headless DS1/DS2 game (GemRB core as a library): load first, then query '
                                  'and step it. No windows or dialog UI; the core runs no Python rules, but the py '
                                  'tool evaluates Python (GemRB module, DS GUIScripts) on demand. Use harness.py '
                                  'scenarios for proof, this for exploring.'}
    elif method == 'ping':
        result = {}
    elif method == 'tools/list':
        result = {'tools': [{'name': n, 'description': d, 'inputSchema': s} for n, (_, d, s) in TOOLS.items()]}
    elif method == 'tools/call':
        p = msg.get('params', {})
        name, args = p.get('name'), p.get('arguments') or {}
        if name not in TOOLS:
            return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32602, 'message': f'unknown tool {name}'}}
        try:
            text, err = TOOLS[name][0](**args), False
        except (Exception, SystemExit) as e:   # reported to the caller as a tool error, the server keeps going
            text, err = f'{type(e).__name__}: {e}', True
        result = {'content': [{'type': 'text', 'text': text}], 'isError': err}
    else:
        return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': -32601, 'message': f'unknown method {method}'}}
    return {'jsonrpc': '2.0', 'id': mid, 'result': result}


def serve():
    threading.Thread(target=reaper, daemon=True).start()
    out = sys.stdout
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            reply = handle(json.loads(line))
        except json.JSONDecodeError as e:
            reply = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': str(e)}}
        if reply is not None:
            out.write(json.dumps(reply) + '\n')
            out.flush()
    for r in RUNNERS.values():
        r.stop()


def selftest():
    """Drive a server subprocess through the protocol on DS1's D1RG03 and check each reply."""
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         text=True, encoding='utf-8')
    n = [0]

    def call(method, params=None):
        n[0] += 1
        p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': n[0], 'method': method, 'params': params or {}}) + '\n')
        p.stdin.flush()
        return json.loads(p.stdout.readline())

    def tool(tool_name, **args):
        r = call('tools/call', {'name': tool_name, 'arguments': args})['result']
        return r['content'][0]['text'], r['isError']

    bad = []
    t0 = time.time()
    init = call('initialize', {'protocolVersion': PROTOCOL, 'capabilities': {}, 'clientInfo': {'name': 'selftest'}})
    if init['result']['serverInfo']['name'] != 'gemrb-live':
        bad.append('initialize')
    p.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}) + '\n')
    names = {t['name'] for t in call('tools/list')['result']['tools']}
    if names != set(TOOLS):
        bad.append(f'tools/list {sorted(names)}')
    text, err = tool('actors')
    if not err or 'no game loaded' not in text:
        bad.append('actors before load is an error')
    text, err = tool('load', area='D1RG03')
    print(text.splitlines()[-1])
    if err or 'areainfo area=d1rg03' not in text or 'party=4' not in text:
        bad.append('load: ' + text[-300:])
    text, err = tool('actors', filter='Villager')
    if err or text.count('name="Villager"') < 2:
        bad.append('actors filter: ' + text[:300])
    text, err = tool('actor', who='DS32')
    if err or 'name="Wyrmias"' not in text or 'actor_scripts' not in text:
        bad.append('actor DS32: ' + text[:300])
    text, err = tool('eval', trigger='InParty(Myself)', who='Player1')
    if err or not text.startswith('eval 1'):
        bad.append('eval InParty: ' + text)
    text, err = tool('eval', trigger='InParty(Myself)', who='DS32')
    if err or not text.startswith('eval 0'):
        bad.append('eval not InParty: ' + text)
    text, err = tool('set_global', name='LIVE_MCP_TEST', value=7)
    if err or 'global live_mcp_test=7' not in text.lower():
        bad.append('set_global: ' + text)
    text, err = tool('tick', n=30)
    if err or 'gametime=' not in text:
        bad.append('tick: ' + text)
    text, err = tool('until', trigger='GlobalGT("LIVE_MCP_TEST","GLOBAL",6)', max_ticks=5)
    if err or 'until ok ticks=0' not in text:
        bad.append('until: ' + text)
    text, err = tool('py', code='import DSRecord\nDSRecord.Classes(1)')
    if err or not text.endswith("py [('Gladiator', 3)]"):
        bad.append('py DSRecord.Classes: ' + text[-300:])
    text, err = tool('py', code="GemRB.GetCombatDetails(1, 0)['ToHitStats']['Total']")
    if err or not re.search(r'^py \d+$', text, re.M):
        bad.append('py GetCombatDetails: ' + text[-300:])
    text, err = tool('py', code="GemRB.CreateView(9999, 255, {'x': 0, 'y': 0, 'w': 9, 'h': 9})")
    if err or 'not in the headless runner' not in text:
        bad.append('py window guard: ' + text[-300:])
    p.stdin.close()
    p.wait(timeout=30)
    print('gemrb_mcp selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({time.time() - t0:.1f} s)')
    return 1 if bad else 0


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    serve()
