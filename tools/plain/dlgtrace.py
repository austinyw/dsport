"""Turn a GemRB log from a traced build back into a readable conversation transcript.

Traced builds (build_game.py, default; DS_TRACE=0 disables) make every dialog transition set
GLOBAL DT<dialog> = state*1000 + transition + 1 (0 = never ran), and the cfg sets DebugMode=4 so GemRB logs each
variable write. GemRB overwrites the log on every launch, so the build archives nothing: run this
right after playing (it also copies the log to build/playlogs/<timestamp>.log).

usage: dlgtrace.py [GemRB.log] [--src work/ds1/src] [--no-archive]
"""
import os, re, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from plain import dsrc

DSPORT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SETVAR = re.compile(r'Setting variable\("(?:global)+dt(g[0-9a-f]{7})", (\d+)\)', re.I)   # "globalglobaldtg00503a3"


def text(t, tra):
    if t is None:
        return None
    return tra.text.get(t[1], f'@{t[1]}?') if t[0] == 'ref' else t[1]


def main(argv):
    log = os.path.join(DSPORT, 'build', 'ds1', 'GemRB.log')
    src = os.path.join(DSPORT, 'work', 'ds1', 'src')
    archive = '--no-archive' not in argv
    args = [a for a in argv if a != '--no-archive']
    if '--src' in args:
        i = args.index('--src'); src = args[i + 1]; del args[i:i + 2]
    if args:
        log = args[0]
    if archive:
        d = os.path.join(DSPORT, 'build', 'playlogs'); os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, time.strftime('%Y%m%d-%H%M%S', time.localtime(os.path.getmtime(log))) + '.log')
        shutil.copy2(log, dst)
        print(f'(log archived to {dst})')
    tra = dsrc.TraTable.read(os.path.join(src, 'text', 'strings.tra'))
    cache = {}
    last = None
    for line in open(log, encoding='utf-8', errors='replace'):
        m = SETVAR.search(line)
        if not m:
            continue
        dlg, v = m.group(1).upper(), int(m.group(2))
        si, ti = divmod(v - 1, 1000)
        if dlg not in cache:
            p = os.path.join(src, 'dlg', dlg + '.d')
            cache[dlg] = dsrc.parse_d(open(p, encoding='utf-8').read(), p)[1] if os.path.exists(p) else None
        states = cache[dlg]
        if states is None:
            print(f'{dlg}: no source for state {si} transition {ti}'); continue
        s = states[si]; t = s['trans'][ti]
        if last is None or last[0] != dlg:
            print(f'\n=== {dlg}' + (f'  (root {s["label"]})' if s['trigger'] else ''))
        elif last != (dlg, s['label']):
            print(f'    (jump: expected {last[1]}, now at {s["label"]})')
        print(f'[{s["label"]}] NPC: {text(s["text"], tra)}')
        reply = text(t['reply'], tra)
        where = 'END' if t['next'] is None else t['next']
        cond = ' if ' + ' & '.join(t['trigger']) if t['trigger'] else ''
        print(f'    -> {"PLAYER: " + reply if reply else "(continue)"}  [trans {ti}{cond}] -> {where}')
        last = (dlg, t['next']) if t['next'] else None
    if last is None and not cache:
        print('no traced dialog transitions in the log (was the build traced and DebugMode=4 set?)')


if __name__ == '__main__':
    main(sys.argv[1:])
