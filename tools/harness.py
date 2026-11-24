"""Run a scripted play-test scenario in GemRB and print a compact, structured report.

usage: harness.py <scenario.json | name in tests/scenarios> [--keep-open] [--raw] [--log-all] [--foreground]
  The game window runs off-screen without taking the focus unless --foreground (or --keep-open) is given.

The scenario (see tests/scenarios/README.md) names a start state (area, position, globals, items)
and steps (move, talk, say, continue, expect, shot, ...). This driver:
  1. resolves each talk target's dialog (CRE file) and the dialog closure (EXTERN), and loads
     their states/texts from work/ds1/src (the same plaintext sources the build compiles);
  2. writes build/harness/current/scenario.json and a cfg with DSHarness=1, syncs GUIScripts;
  3. launches GemRB; the in-game half (gemrb/GUIScripts/darksun/DSHarness.py) runs the steps and
     writes events.jsonl; screenshots requested by "shot" steps are taken here (PrintWindow);
  4. prints: dialog transcript with the options that were actually available, variable changes
     per choice, expect results, and the GemRB log's errors deduplicated with counts.
Each run is archived to build/harness/runs/<time>-<name>/ (events, run.log, shots).
Exit status: 0 if every expect passed and nothing failed, else 1.
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plain import dsrc

DSPORT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEMRB = os.path.dirname(DSPORT)
SRC = os.path.join(DSPORT, 'work', 'ds1', 'src')
GAME = os.path.join(DSPORT, 'build', 'ds1')
CUR = os.path.join(DSPORT, 'build', 'harness', 'current')
BASE_CFG = os.path.join(DSPORT, 'darksun-ds1-test.cfg')

# log lines that are known, understood noise at this stage of the port
ANSI = re.compile(r'\x1b\[[0-9;]*m')
NOISE = [r"Couldn't find 'keymap\.ini'", r'keymap', r"Couldn't find 'BALDUR\.bcs'", r'random treasure',
         r'Bad signature \(\w+\.2da\)', r"Couldn't create animationfactory", r"Couldn't find '[^']+\.2da'", r'Invalid path given',
         r"'[^']+\.2da' not found", r'Bad signature \(xplevel', r'proficiency data is incomplete',
         r"Couldn't assign function to action", r"Couldn't find saved trigger symbols"]


# ---------------------------------------------------------------- dialogs

def text_of(t, tra):
    if t is None:
        return None
    return tra.text.get(t[1], f'@{t[1]}?') if t[0] == 'ref' else t[1]


def load_dialog(name, tra):
    p = os.path.join(SRC, 'dlg', name.upper() + '.d')
    if not os.path.exists(p):
        return None
    _, states = dsrc.parse_d(open(p, encoding='utf-8').read(), p)
    out = {'order': [s['label'] for s in states], 'roots': [s['label'] for s in states if s['trigger']],
           'states': {}}
    for s in states:
        out['states'][s['label']] = {
            'text': text_of(s['text'], tra), 'trigger': s['trigger'],
            'trans': [{'reply': text_of(t['reply'], tra), 'trigger': t['trigger'], 'next': t['next'],
                       'dlg': t['dlg'], 'actions': t['actions']} for t in s['trans']]}
    return out


def actor_dialog(script_name, area=None):
    """DS<oid> -> dialog resref: the ARE actor entry's dialog (start area first), else the CRE's."""
    import glob, struct
    m = re.fullmatch(r'DS(\d+)', script_name.upper())
    if not m:
        return None
    cre = f'D1C{int(m.group(1)):05d}'
    ares = sorted(glob.glob(os.path.join(GAME, 'override', '*.are')) + glob.glob(os.path.join(GAME, 'override', '*.ARE')))
    if area:
        ares.sort(key=lambda a: os.path.basename(a).upper() != area.upper() + '.ARE')
    for a in ares:
        d = open(a, 'rb').read()
        off, = struct.unpack_from('<I', d, 0x54); n, = struct.unpack_from('<H', d, 0x58)
        for i in range(n):
            e = d[off + i * 0x110:off + (i + 1) * 0x110]
            if e[0x80:0x88].split(b'\0')[0].decode('ascii', 'replace').upper() == cre:
                dlg = e[0x48:0x50].split(b'\0')[0].decode('ascii', 'replace').upper()
                if dlg:
                    return dlg
    p = os.path.join(GAME, 'override', cre + '.CRE')
    if os.path.exists(p):
        return open(p, 'rb').read()[0x2CC:0x2D4].split(b'\0')[0].decode('ascii', 'replace').upper() or None
    return None


GLOBAL_RE = re.compile(r'Global\w*\(\s*"([^"]+)"\s*,\s*"GLOBAL"', re.I)


def compile_scripts(sc):
    """"baf": {"RESREF": "path/to/file.baf"} -> build/ds1/override/RESREF.BCS before the run."""
    from plain import baf
    if not sc.get('baf'):
        return
    c = baf.Compiler()
    for res, path in sc['baf'].items():
        p = path if os.path.isabs(path) else os.path.join(DSPORT, path)
        blocks = c.compile(open(p, encoding='utf-8').read(), p)
        open(os.path.join(GAME, 'override', res.upper() + '.BCS'), 'w', encoding='latin-1',
             newline='\n').write(baf.write_bcs(blocks))


def prepare(sc):
    compile_scripts(sc)
    tra = dsrc.TraTable.read(os.path.join(SRC, 'text', 'strings.tra'))
    want = [d.upper() for d in sc.get('dialogs', [])]
    for st in sc.get('steps', []):
        if 'dialog' in st:                                 # script-started dialog
            want.append(st['dialog'].upper())
        if 'talk' in st:
            st.setdefault('dlg', actor_dialog(st['talk'], sc.get('start', {}).get('area')))
            if st['dlg']:
                want.append(st['dlg'].upper())
    dialogs, todo = {}, list(want)
    while todo:
        n = todo.pop()
        if n in dialogs:
            continue
        d = load_dialog(n, tra)
        dialogs[n] = d
        if d:
            for s in d['states'].values():
                for t in s['trans']:
                    if t['dlg']:
                        todo.append(t['dlg'].upper())
    dialogs = {k: v for k, v in dialogs.items() if v}
    watch = set(sc.get('watch', []))
    for d in dialogs.values():
        for s in d['states'].values():
            for line in s['trigger'] + [x for t in s['trans'] for x in t['trigger'] + t['actions']]:
                watch.update(m.upper() for m in GLOBAL_RE.findall(line))
    watch = sorted(w for w in watch if not w.upper().startswith('DT'))
    return dict(sc, dialogs=dialogs, watch=watch)


# ---------------------------------------------------------------- screenshots

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32


def find_window(pid):
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h):
            found.append(h)
        return True
    user32.EnumWindows(cb, 0)
    return found[0] if found else None


SWP_NOSIZE, SWP_NOACTIVATE, HWND_BOTTOM = 0x1, 0x10, 1
SM_XVIRTUALSCREEN = 76
SW_SHOWNOACTIVATE = 4


class Background:
    """Keep the game window out of the way (default; --foreground disables): it is moved off-screen
    and the window that was in front before the launch gets the focus back whenever the game takes it.
    PrintWindow screenshots still work on an off-screen window."""

    def __init__(self):
        self.prev = user32.GetForegroundWindow()
        self.moved = None

    def give_back(self):
        if not self.prev or not user32.IsWindow(self.prev):
            return
        fg = user32.GetForegroundWindow()
        t_fg = user32.GetWindowThreadProcessId(fg, None)
        t_me = ctypes.windll.kernel32.GetCurrentThreadId()
        user32.AttachThreadInput(t_me, t_fg, True)          # lets us pass the focus on
        user32.SetForegroundWindow(self.prev)
        user32.AttachThreadInput(t_me, t_fg, False)

    def enforce(self, hwnd):
        if not hwnd:
            return
        r = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        x = user32.GetSystemMetrics(SM_XVIRTUALSCREEN) - (r.right - r.left) - 400
        if r.left != x:
            user32.SetWindowPos(hwnd, HWND_BOTTOM, x, r.top, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)
        if user32.GetForegroundWindow() == hwnd:
            self.give_back()


def screenshot(hwnd, path):
    from PIL import Image
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    w, h = r.right, r.bottom
    if w <= 0 or h <= 0:
        return False
    hdc = user32.GetDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 3)  # PW_CLIENTONLY | PW_RENDERFULLCONTENT

    class BIH(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG), ('biPlanes', wt.WORD),
                    ('biBitCount', wt.WORD), ('biCompression', wt.DWORD), ('biSizeImage', wt.DWORD),
                    ('biXPelsPerMeter', wt.LONG), ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD),
                    ('biClrImportant', wt.DWORD)]
    bi = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(hwnd, hdc)
    Image.frombuffer('RGBA', (w, h), buf, 'raw', 'BGRA', 0, 1).convert('RGB').save(path)
    return True


# ---------------------------------------------------------------- run

def sync_guiscripts():
    src = os.path.join(DSPORT, 'gemrb', 'GUIScripts', 'darksun')
    dst = os.path.join(GEMRB, 'GUIScripts', 'darksun')
    for f in os.listdir(src):
        a, b = os.path.join(src, f), os.path.join(dst, f)
        if os.path.isfile(a) and (not os.path.exists(b) or open(a, 'rb').read() != open(b, 'rb').read()):
            shutil.copy2(a, b)


def archive_old_log():
    p = os.path.join(GAME, 'GemRB.log')
    if os.path.exists(p):
        d = os.path.join(DSPORT, 'build', 'playlogs'); os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, time.strftime('%Y%m%d-%H%M%S', time.localtime(os.path.getmtime(p))) + '.log')
        if not os.path.exists(dst):
            shutil.copy2(p, dst)


def run(sc, keep_open=False, background=True):
    if os.path.exists(CUR):
        shutil.rmtree(CUR)
    os.makedirs(os.path.join(CUR, 'shots'))
    json.dump(sc, open(os.path.join(CUR, 'scenario.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    cfg = [l for l in open(BASE_CFG, encoding='utf-8').read().splitlines()
           if not re.match(r'\s*(DSAutoTest|DSHarness)\s*=', l)]
    cfg.append('DSHarness=1')
    cfgp = os.path.join(CUR, 'harness.cfg')
    open(cfgp, 'w', encoding='ascii').write('\n'.join(cfg) + '\n')
    sync_guiscripts()
    archive_old_log()
    log = open(os.path.join(CUR, 'run.log'), 'w', encoding='utf-8', errors='replace')
    t0 = time.time()
    bg = Background() if background and not keep_open else None
    kw = {}
    if bg:
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = SW_SHOWNOACTIVATE
        env = dict(os.environ, SDL_WINDOW_NO_ACTIVATION_WHEN_SHOWN='1')   # newer SDL2 only; harmless
        kw = {'startupinfo': si, 'env': env}
    p = subprocess.Popen([os.path.join(GEMRB, 'gemrb.exe'), '-c', cfgp], cwd=GEMRB, stdout=log,
                         stderr=subprocess.STDOUT, **kw)
    evp = os.path.join(CUR, 'events.jsonl')
    seen, limit = 0, sc.get('timeout', 120) + 40
    if bg:                                  # catch the window as soon as it appears
        t1 = time.time()
        while p.poll() is None and time.time() - t1 < 20 and not find_window(p.pid):
            time.sleep(0.01)
    while p.poll() is None and time.time() - t0 < limit:
        if bg:
            bg.enforce(find_window(p.pid))
        time.sleep(0.2)
        if not os.path.exists(evp):
            continue
        lines = open(evp, encoding='utf-8').read().splitlines()
        for ln in lines[seen:]:
            try:
                ev = json.loads(ln)
            except ValueError:
                break
            seen += 1
            if ev['ev'] == 'shot':
                h = find_window(p.pid)
                if h:
                    screenshot(h, os.path.join(CUR, 'shots', ev['name'] + '.png'))
            if ev['ev'] == 'done' and keep_open:
                pass
    if p.poll() is None:
        if not keep_open:
            time.sleep(2)
            if p.poll() is None:
                p.kill()
    log.close()
    events = []
    if os.path.exists(evp):
        for ln in open(evp, encoding='utf-8').read().splitlines():
            try:
                events.append(json.loads(ln))
            except ValueError:
                pass
    return events, p.returncode, time.time() - t0


# ---------------------------------------------------------------- report

def log_errors(path, show_all=False):
    pats = [] if show_all else [re.compile(n) for n in NOISE]
    c, tb = Counter(), []
    lines = ANSI.sub('', open(path, encoding='utf-8', errors='replace').read()).splitlines() if os.path.exists(path) else []
    for i, ln in enumerate(lines):
        if 'Traceback' in ln:
            t = '\n'.join(lines[i:i + 8])
            if show_all or 'CanLevelUp' not in t:  # known: shared LUCommon vs our classless actors
                tb.append(t)
            continue
        if ln.startswith('[Python/ERROR]'):
            continue  # traceback body; reported once via tb
        if ('ERROR' in ln or 'WARN' in ln or 'FATAL' in ln) and not any(r.search(ln) for r in pats):
            # fold the object dump GemRB prints after "ActionOverride failed" into one line
            extra = ''
            if 'failed for object and action' in ln and i + 3 < len(lines):
                extra = ' ' + ' / '.join(x.strip() for x in lines[i + 1:i + 6] if 'String0' in x or 'Object:' in x)
            c[ln.strip() + extra] += 1
    return c, tb


def short(s, n=90):
    s = (s or '').replace('\n', ' ')
    return s if len(s) <= n else s[:n - 3] + '...'


def report(sc, events, rc, secs, raw=False, log_all=False):
    out = []
    expects = [e for e in events if e['ev'] == 'expect']
    fails = [e for e in events if e['ev'] in ('fail', 'error', 'dialog_unknown')]
    untils = [e for e in events if e['ev'] == 'until' and not e['ok']]
    done = next((e for e in events if e['ev'] == 'done'), None)
    effects = {e['seq']: e for e in events if e['ev'] == 'effects'}
    trace_bad = [e for e in events if e['ev'] == 'effects' and not e.get('trace_ok')]
    ok = done and done['reason'] == 'steps done' and all(e['ok'] for e in expects) and not fails and not untils
    out.append(f"scenario {sc.get('name', '?')}: {'PASS' if ok else 'FAIL'}  "
               f"expects {sum(e['ok'] for e in expects)}/{len(expects)}, {secs:.0f}s, "
               f"end: {done['reason'] if done else 'no done event (crash? exit code %s)' % rc}")
    for e in events:
        k = e['ev']
        if k == 'ready':
            out.append(f"ready  {e['area']} pos={e['pos']} party={e['party']}")
        elif k == 'talk':
            out.append(f"talk   {e['who']} ({e['dlg']})")
        elif k == 'npc':
            out.append(f"[{e['dlg']} {e['state']}] {short(e['text'], 110)}")
            for ti, rep in e['options']:
                out.append(f"     [{ti}] {short(rep)}")
            if e['cont']:
                out.append(f"     [{e['cont'][0]}] ({e['cont'][1]})")
        elif k == 'chose':
            fx = effects.get(e.get('seq'), {'vars': {}, 'trace_ok': False})
            e = dict(e, vars=fx['vars'], trace_ok=fx['trace_ok'])
            v = ', '.join(f'{n} {a}->{b}' for n, (a, b) in e['vars'].items())
            out.append(f"   >  [{e['trans']}] {short(e['reply'] or ('(end)' if e.get('end') else '(continue)'), 60)}"
                       + (f'   vars: {v}' if v else '')
                       + ('   (actions ran with the next choice; vars shown there)' if fx.get('merged_into') else '')
                       + ('' if e.get('trace_ok') else '   (trace var mismatch!)'))
        elif k == 'auto_continue':
            pass
        elif k == 'expect':
            out.append(f"expect {'ok  ' if e['ok'] else 'FAIL'} {e['label']}")
        elif k in ('fail', 'error', 'dialog_unknown', 'note'):
            out.append(f"{k.upper():6} " + json.dumps({x: y for x, y in e.items() if x not in ('ev', 't')})[:400])
        elif k == 'until' and not e['ok']:
            out.append(f"UNTIL timeout: {e['cond']}")
        elif k in ('move', 'jump', 'do', 'shot'):
            out.append(f"{k:6} {e.get('to') or e.get('action') or e.get('name')}")
    c, tb = log_errors(os.path.join(CUR, 'run.log'), log_all)
    if c:
        out.append(f'log: {sum(c.values())} errors/warnings ({len(c)} distinct)')
        for ln, n in c.most_common(12):
            out.append(f'  {n:4}x {short(ln, 160)}')
    for t in tb[:3]:
        out.append('python traceback:\n' + t)
    shots = sorted(os.listdir(os.path.join(CUR, 'shots')))
    if shots:
        out.append('shots: ' + ', '.join(os.path.join(CUR, 'shots', s) for s in shots))
    if trace_bad:
        out.append(f'{len(trace_bad)} choice(s) where the DT trace variable did not match (untraced build?)')
    if raw:
        out.append(json.dumps(events, ensure_ascii=False, indent=1))
    return '\n'.join(out), ok


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if not args:
        print(__doc__); return 2
    p = args[0]
    if not os.path.exists(p):
        p = os.path.join(DSPORT, 'tests', 'scenarios', args[0] + ('' if args[0].endswith('.json') else '.json'))
    sc = json.load(open(p, encoding='utf-8'))
    sc.setdefault('name', os.path.splitext(os.path.basename(p))[0])
    sc = prepare(sc)
    events, rc, secs = run(sc, '--keep-open' in argv, background='--foreground' not in argv)
    text, ok = report(sc, events, rc, secs, '--raw' in argv, '--log-all' in argv)
    dst = os.path.join(DSPORT, 'build', 'harness', 'runs', time.strftime('%Y%m%d-%H%M%S') + '-' + sc['name'])
    shutil.copytree(CUR, dst)
    open(os.path.join(dst, 'report.txt'), 'w', encoding='utf-8').write(text + '\n')
    print(text)
    print(f'(run archived to {dst})')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
