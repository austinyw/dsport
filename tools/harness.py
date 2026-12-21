"""Run a scripted play-test scenario in GemRB and print a compact, structured report.

usage: harness.py <scenario.json | name in tests/scenarios> [--keep-open] [--manual] [--record] [--raw] [--log-all] [--foreground] [--windowed] [--res WxH] [--debugmode N] [--stale-ok] [--ds2]
       harness.py --gate [slug] [-j N] [--retry N] [--windowed] [--ds2]
       harness.py --all [-j N] [--retry N] [--windowed] [--ds2] [name ...]
       harness.py --prove <scenario> [--ds2]
  Scenarios with "runner": "lib" run headless on game ticks via tools/lib_ticks.py (one process, no window);
  pass --windowed to force the windowed GemRB harness path for comparison.
  --gate runs the targeted finish-gate set for this game (tests/smoke.json + the task's verify: scenarios +
  any scenario added or edited on the branch) and writes the gate receipt session.py finish checks. If slug is
  omitted, it is taken from the current task/<slug> branch.
  --prove runs a new scenario on main's built game (a copy in build/prove-base/; must FAIL: it tests the change,
  and with exactly the failures "base_fails": {"<text of the failing line>": "<why main fails it>"} names)
  and on this checkout's build (must PASS) and records both in build/prove.json, which session.py finish requires
  for every scenario the branch adds. "covers_existing": "<reason>" in the scenario skips the first half;
  "proves_driver": true | "<commit>" (a scenario of a DSHarness change) runs the first half without that change.
  The game runs on a private, never-shown desktop (no window, no flash, no focus change) unless
  --foreground, --keep-open or --manual is given. A scenario with no step that needs the window (click, key,
  type, press, view, continue_shown, continue "mouse", shots_differ; with in-game input: none) runs with no
  window at all instead (DSHarness takes its "shot"s; with "input": "window" they are skipped): the no-OpenGL
  GemRB (paths.GEMRB_NOGL) on SDL's dummy video driver, when it is built from GEMRB's commit (harness-dummy-video).
  --video hidden|dummy (or DS_HARNESS_VIDEO) forces either; the report's "video" line says which ran and why.
  --manual applies the scenario's start (area, party, globals, items), skips its steps and hands the game
  to the user: no timeout, no quit; the report is built from the events so far when the window closes.
  It records the play: dialog pages and replies taken, variables changed, travel, actors created or removed
  (DebugMode=4 for the variable writes; play_log). --record (or "record": true) does the same for a scripted run.
  --all runs every scenario (or the named ones), N GemRB instances at once (default 4), each with its own
  folder, cache and desktop (build/harness/slot<n>); one line per scenario, failures rerun one at a time
  (default once; passing then = flaky), then a summary. Exit 1 if any scenario still fails. --retry 0 while
  you are still fixing the failures: a rerun of a scenario that fails for a real cause only costs its timeout again.
  A build older than this checkout's sources (tools/buildstamp.py; GUIScripts changes excepted, they are synced)
  is refused with exit 2 unless --stale-ok is given.
  --ds2 (or the scenario's "game": "ds2") runs on the DS2 game (paths.DS2: build/ds2, darksun-ds2-test.cfg, its
  cache, saves and GUIScripts, work/ds2/src, the DS2 build stamps); --all --ds2 runs only the "game": "ds2" scenarios
  and --all without it only the DS1 ones.

The scenario (format: .okf/testing/scenario-format.md) names a start state (area, position, globals, items)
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
import msvcrt
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plain import dsrc

import paths
import buildlock
import resources
from paths import CHECKOUT as DSPORT, GEMRB
CUR = os.path.join(paths.HARNESS, 'current')


def use_layout(lay):
    """Point the harness at game `lay` (paths.DS1 or paths.DS2): its sources, game folder, test cfg, log, saves."""
    global LAY, SRC, GAME, BASE_CFG, SAVE_STORE
    LAY, SRC, GAME, BASE_CFG = lay, lay.src, lay.game, lay.test_cfg
    # saves made by a `save_by` scenario, kept between runs (one store per game: a DS1 save never loads in DS2)
    SAVE_STORE = os.path.join(paths.HARNESS, 'saves' if lay is paths.DS1 else f'saves-{lay.name}')


use_layout(paths.DS1)

# log lines that are known, understood noise at this stage of the port
ANSI = re.compile(r'\x1b\[[0-9;]*m')
NOISE = [r"Couldn't find 'keymap\.ini'", r'keymap', r"Couldn't find 'BALDUR\.bcs'", r'random treasure',
         r'Bad signature \(\w+\.2da\)', r"Couldn't find '[^']+\.2da'", r'Invalid path given',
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


def area_sizes():
    """{ARE resref: [width, height]} in area pixels for every override ARE (its WED's overlay 0, 64 px tiles):
    DSHarness.Aim clamps its view estimate to the map edges like GameControl::MoveViewportTo."""
    import glob, struct
    sizes = {}
    for a in glob.glob(os.path.join(GAME, 'override', '*.[Aa][Rr][Ee]')):
        try:
            wed = open(a, 'rb').read()[0x08:0x10].split(b'\0')[0].decode('ascii', 'replace')
            p = next(iter(glob.glob(os.path.join(GAME, 'override', wed + '.[Ww][Ee][Dd]'))), None)
            d = open(p, 'rb').read() if p else b''
            if d[:4] != b'WED ':
                continue
            off, = struct.unpack_from('<I', d, 0x10)
            w, h = struct.unpack_from('<HH', d, off)
            sizes[os.path.splitext(os.path.basename(a))[0].upper()] = [w * 64, h * 64]
        except (OSError, struct.error):
            continue
    return sizes


def are_boxes(path):
    """Bounding boxes (l, t, r, b) of an ARE's regions, containers and doors (open and closed): a click there hits
    the object, whatever the search map under it says."""
    import struct
    d = open(path, 'rb').read()
    boxes = []
    for cnt_at, cnt_fmt, off_at, size, at in ((0x5A, '<H', 0x5C, 0xC4, (0x22,)), (0x74, '<H', 0x70, 0xC0, (0x38,)),
                                              (0xA4, '<I', 0xA8, 0xC8, (0x38, 0x40))):
        n, = struct.unpack_from(cnt_fmt, d, cnt_at)
        off, = struct.unpack_from('<I', d, off_at)
        for i in range(n):
            boxes += [struct.unpack_from('<4h', d, off + i * size + a) for a in at]
    return boxes


def ground_clicks(sc):
    """{"bare": {AREA: [[x, y], ...]}, "blocked": {...}}: the scenario's click points on bare ground (outside every
    region, container and door box) in its start area or an area its text names, and of those the impassable ones
    (search map cell whose terrain.2da PASSABLE flags have neither PASSABLE nor TRAVEL). GameControl shows the
    BLOCKED cursor on impassable or unexplored bare ground and drops the click (Map::GetCursor, saneCursor), so
    DSHarness.Aim fails a blocked point, and a bare point out of the party's sight (maybe unexplored). Points on
    objects are not checked: an exit or door out of sight is mostly explored ground. Not seen: doors that close
    later, actors."""
    import glob, struct
    pts = [st['click'] for st in sc.get('steps', []) if isinstance(st.get('click'), list)]
    if not pts:
        return {}
    try:
        from PIL import Image
        row = next(l.split() for l in open(os.path.join(GAME, 'override', 'terrain.2da'), encoding='ascii')
                   if l.upper().startswith('PASSABLE'))[1:17]
    except (ImportError, OSError, StopIteration):
        return {}
    blocked = {i for i, v in enumerate(row) if v != '*' and not int(v) & 3}
    text = json.dumps(sc).upper()
    out = {'bare': {}, 'blocked': {}}
    for are in glob.glob(os.path.join(GAME, 'override', '*.[Aa][Rr][Ee]')):
        name = os.path.splitext(os.path.basename(are))[0].upper()
        if name != (sc.get('start') or {}).get('area', '').upper() and not re.search(rf'\b{name}\b', text):
            continue
        srp = next((p for p in (os.path.join(LAY.merged, 'areas', name + '_sr.png'),
                                os.path.join(LAY.src, 'areas', name + '_sr.png')) if os.path.exists(p)), None)
        if not srp:
            continue
        try:
            im, boxes = Image.open(srp), are_boxes(are)
        except (OSError, struct.error):
            continue
        for x, y in pts:
            c = (x // 16, y // 12)
            if c[0] < im.width and c[1] < im.height and \
                    not any(l <= x <= r and t <= y <= b for l, t, r, b in boxes):
                out['bare'].setdefault(name, []).append([x, y])
                if im.getpixel(c) in blocked:
                    out['blocked'].setdefault(name, []).append([x, y])
    return out


def actor_names():
    """Every DS<oid> script name the build has a creature for (override D1C<oid>.CRE): the names DSHarness
    polls with Exists() in manual runs to report actors created or removed."""
    import glob
    oids = {int(m.group(1)) for p in glob.glob(os.path.join(GAME, 'override', '*.[Cc][Rr][Ee]'))
            for m in [re.fullmatch(r'D1C(\d+)\.CRE', os.path.basename(p).upper())] if m}
    return [f'DS{o}' for o in sorted(oids)]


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


def write_stores(sc):
    """"sto": {"RESREF": {"type": "tavern", "flags": ["buy", "sell", "drink"], "items": [["DI01010", 1]],
    "id_price": 100, "rooms": 1, "room_prices": [5, 0, 0, 0], "drinks": [[name strref, price, strength]],
    "rumours": "DLGRES"}} -> build/ds1/override/RESREF.STO, a test store (formats.write_sto) the scenario
    opens with GemRB.EnterStore (task store-service-screens)."""
    from ie import formats as F
    names = {'buy': F.STO_BUY, 'sell': F.STO_SELL, 'identify': F.STO_ID, 'steal': F.STO_STEAL,
             'donate': F.STO_DONATE, 'cure': F.STO_CURE, 'drink': F.STO_DRINK, 'rent': F.STO_RENT}
    for res, d in sc.get('sto', {}).items():
        flags = 0
        for f in d.get('flags', ['buy', 'sell']):
            flags |= names[f]
        data = F.write_sto(d.get('name', -1), [tuple(i) for i in d.get('items', [])], flags=flags,
                           store_type=F.STO_TYPES[d.get('type', 'store')], id_price=d.get('id_price', 0),
                           rooms=d.get('rooms', 0), room_prices=tuple(d.get('room_prices', (0, 0, 0, 0))),
                           drinks=[tuple(x) for x in d.get('drinks', [])], rumours=d.get('rumours', ''))
        open(os.path.join(GAME, 'override', res.upper() + '.STO'), 'wb').write(data)


def action_names():
    """Lower-case action names GemRB can parse: the build's action.ids plus GemRB's own gemact.ids."""
    names = set()
    for p in (os.path.join(GAME, 'override', 'action.ids'), os.path.join(GEMRB, 'unhardcoded', 'shared', 'gemact.ids')):
        if os.path.exists(p):
            for line in open(p, encoding='latin-1'):
                m = re.match(r'\s*(?:0x)?[0-9a-fA-F]+\s+(\w+)\s*\(', line)
                if m:
                    names.add(m.group(1).lower())
    return names


def unknown_do_actions(sc, known=None):
    """`do` steps whose action (or ActionOverride's inner action) no ids file lists. GemRB's ExecuteString drops
    such a string without a log line, so the step would silently do nothing."""
    known = action_names() if known is None else known
    bad = []
    for st in sc.get('steps', []):
        act = st.get('do')
        if not isinstance(act, str):
            continue
        for m in (re.match(r'\s*(\w+)\s*\(', act), re.match(r'\s*ActionOverride\s*\(.*?,\s*(\w+)\s*\(', act, re.I)):
            if m and m.group(1).lower() not in known:
                bad.append(act)
                break
    return bad if known else []          # no ids file found (no build): nothing to check against


START_KEYS = ('area', 'pos', 'pre_globals', 'globals', 'items', 'actions', 'party', 'save', 'save_by')


def misplaced_start_keys(sc):
    """Top-level keys that only work inside `start`: DSHarness reads them from `start` and ignores them at the top
    level without a word (count_creatures_cap had its `pre_globals` there: the init never saw GN095 = 255)."""
    return [k for k in START_KEYS if k in sc]


def prepare(sc):
    compile_scripts(sc)
    write_stores(sc)
    sc = dict(sc, do_unknown=unknown_do_actions(sc), misplaced=misplaced_start_keys(sc))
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


def find_window(pid, desktop=None):
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h):
            found.append(h)
        return True
    if desktop:
        user32.EnumDesktopWindows(desktop, cb, 0)
    else:
        user32.EnumWindows(cb, 0)
    return found[0] if found else None


kernel32 = ctypes.windll.kernel32
user32.CreateDesktopW.restype = wt.HANDLE
user32.CreateDesktopW.argtypes = [wt.LPCWSTR, wt.LPCWSTR, ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.c_void_p]
user32.CloseDesktop.argtypes = [wt.HANDLE]
user32.EnumDesktopWindows.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.LPARAM]
kernel32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
kernel32.GetExitCodeProcess.argtypes = [wt.HANDLE, ctypes.POINTER(wt.DWORD)]
kernel32.TerminateProcess.argtypes = [wt.HANDLE, ctypes.c_uint]
kernel32.CloseHandle.argtypes = [wt.HANDLE]
HIDDEN_DESKTOP = 'dsharness'
# GemRB CapFPS for runs on a hidden desktop (paranoia-gpu-usage, .okf/reference/gpu-usage.md). GemRB's default
# (CapFPS=0) VSyncs, which on a hidden desktop still renders at the monitor's rate: 144 fps per instance here,
# ~20% of a core and ~1.2% of the GPU's 3D engine each, idling. 30 (GemRB's lowest cap) cuts that to ~5% and
# ~0.5%; game time runs on its own 15 ticks/s clock, and DSHarness counts frames, not ms, where frames matter.
# DS_HARNESS_FPS=0 restores VSync. A scenario's own "cfg": {"CapFPS": ...} wins.
HIDDEN_FPS = int(os.environ.get('DS_HARNESS_FPS') or 30)
# Window-free runs (harness-dummy-video): a scenario that sends the window nothing runs on the no-OpenGL GemRB
# (paths.GEMRB_NOGL) with SDL's dummy video driver: no window, no desktop, no GPU. SDL_RENDER_DRIVER=software
# is needed too: GemRB asks SDL for an accelerated renderer, the dummy driver has only the software one, and
# without it SDL_CreateRenderer fails and GemRB crashes. The run keeps HIDDEN_FPS: with no refresh rate to
# VSync to, an uncapped software renderer would spin.
# --video auto (default) | hidden | dummy, or DS_HARNESS_VIDEO. Scenario steps that need the window: the driver
# posts input to it (DSHarness Emit "click", "key", "type", "hover") or an expect compares its screenshots
# (continue_shown, shots_differ). A plain "shot" does not: with window input a dummy run skips it and says so
# (one note); pass --video hidden for the pictures.
# In-game input (harness-input-in-game): with a CPython 3.10 _ctypes (paths.PY310_DLLS) DSHarness pushes the SDL
# events of clicks, hovers, keys and text itself (scenario "input": "game"), and (harness-shots-in-game) takes
# its "shot"s with SDL_RenderReadPixels, so no step needs the window (PICTURE_STEPS is empty).
# DS_HARNESS_INPUT=window or a scenario's "input": "window" keeps the driver's posted Windows messages and
# PrintWindow shots (and so the hidden desktop for input and picture steps).
WINDOW_STEPS = ('click', 'key', 'type', 'press', 'view', 'continue_shown', 'shots_differ')
PICTURE_STEPS = ()
VIDEO = os.environ.get('DS_HARNESS_VIDEO') or 'auto'
INPUT = os.environ.get('DS_HARNESS_INPUT') or 'auto'
DUMMY_ENV = {'SDL_VIDEODRIVER': 'dummy', 'SDL_RENDER_DRIVER': 'software'}
_SPAWN = threading.Lock()


def ingame_input(sc):
    """(ctypes dir, None) when DSHarness can push the run's input itself, else (None, why not)."""
    if INPUT == 'window' or sc.get('input') == 'window':
        return None, 'input: window asked'
    if sc.get('movies'):
        return None, 'a movie blocks DSHarness, the driver must post its keys'
    if sc.get('mouse_garbage'):
        # the garbage scenarios test the driver's window shift by the click's leave: in-game input posts no
        # Windows messages, so no garbage would ever fire (harness-garbage-scenarios-ingame-input)
        return None, 'mouse_garbage tests the driver'
    d = paths.PY310_DLLS
    if not d or not os.path.isfile(os.path.join(d, '_ctypes.pyd')):
        return None, f'no CPython 3.10 _ctypes.pyd in {d or "DS_PY310_DLLS"}'
    return d, None


def needs_window(sc, ingame=False):
    """The first step (of every *steps list: steps, menu_steps, return_steps; nested ones too) that needs a
    game window, or None. ingame: DSHarness sends the input itself, so only the picture steps need it."""
    keys = PICTURE_STEPS if ingame else WINDOW_STEPS

    def walk(x):
        if isinstance(x, dict):
            k = next((k for k in keys if k in x), None)
            if k or (x.get('continue') == 'mouse' and not ingame):
                return k or 'continue: mouse'
            x = list(x.values())
        if isinstance(x, list):
            return next((w for w in map(walk, x) if w), None)
        return None
    return walk([v for k, v in sc.items() if k.endswith('steps') or k == 'movies'])


def nogl_install():
    """(install, None) for the no-OpenGL GemRB, or (None, why not): it must exist and be built from the same
    source commit as GEMRB (gemrb_build's SOURCE.txt), or a run would test another GemRB."""
    import gemrb_build
    n = paths.GEMRB_NOGL
    if not n:
        return None, 'DS_GEMRB_NOGL is empty'
    if not os.path.isfile(os.path.join(n, 'gemrb.exe')):
        return None, f'no {n} (gemrb_build.py <ship source> ship-nogl -DOPENGL_BACKEND=None)'
    a, b = gemrb_build.source_commit(GEMRB), gemrb_build.source_commit(n)
    if not a or a != b or a.endswith('-dirty'):
        return None, f'{n} is built from {b or "an unknown commit"}, {GEMRB} from {a or "an unknown commit"}'
    return n, None


def video_mode(sc, background=True, keep_open=False):
    """('dummy', install, why) or ('hidden', None, why): how this run shows the game, and why."""
    if not background or keep_open or sc.get('manual'):
        return 'hidden', None, 'visible run'
    want, src = (VIDEO, '--video') if VIDEO != 'auto' else (sc.get('video', 'auto'), 'scenario "video"')
    if want == 'hidden':
        return 'hidden', None, f'{src} hidden'
    if want != 'dummy':
        w = needs_window(sc, bool(ingame_input(sc)[0]))
        if w:
            return 'hidden', None, f'step {w!r} needs the window'
    n, why = nogl_install()
    if not n:
        return 'hidden', None, why
    return 'dummy', n, f'{src} dummy' if want == 'dummy' else 'no step needs the window'


class _SI(ctypes.Structure):
    _fields_ = [('cb', wt.DWORD), ('lpReserved', wt.LPWSTR), ('lpDesktop', wt.LPWSTR), ('lpTitle', wt.LPWSTR),
                ('dwX', wt.DWORD), ('dwY', wt.DWORD), ('dwXSize', wt.DWORD), ('dwYSize', wt.DWORD),
                ('dwXCountChars', wt.DWORD), ('dwYCountChars', wt.DWORD), ('dwFillAttribute', wt.DWORD),
                ('dwFlags', wt.DWORD), ('wShowWindow', wt.WORD), ('cbReserved2', wt.WORD),
                ('lpReserved2', ctypes.c_void_p), ('hStdInput', wt.HANDLE), ('hStdOutput', wt.HANDLE),
                ('hStdError', wt.HANDLE)]


class _PI(ctypes.Structure):
    _fields_ = [('hProcess', wt.HANDLE), ('hThread', wt.HANDLE), ('dwProcessId', wt.DWORD), ('dwThreadId', wt.DWORD)]


def visible_allowed(what):
    """Stop an agent session from starting GemRB on the user's visible desktop: such runs open windows and
    flash the screen when the game goes fullscreen (user report 2026-12-01, harness-window-flash). Claude Code
    sets CLAUDECODE=1; set DSPORT_VISIBLE=1 only when the user asked for a visible run."""
    if os.environ.get('CLAUDECODE') == '1' and os.environ.get('DSPORT_VISIBLE') != '1':
        print(f'refused: {what} shows GemRB on the visible desktop. Agents run hidden; set DSPORT_VISIBLE=1 '
              'only when the user asked for a visible run.', file=sys.stderr)
        return False
    return True


class HiddenProcess:
    """Run GemRB on a private desktop (default; --foreground disables). Windows never shows that desktop,
    so the game window cannot appear, flash or take the focus, while PrintWindow screenshots still work
    (the game renders normally there). Moving the window off-screen was not enough: SDL shows a blank white
    window at screen centre for ~200 ms before any hook or poll can move it.
    Popen-like: pid, poll(), kill(), returncode; .desktop is passed to find_window."""

    def __init__(self, argv, cwd, log, desktop=HIDDEN_DESKTOP, env=None):
        self.desktop = user32.CreateDesktopW(desktop, None, None, 0, 0x10000000, None)  # GENERIC_ALL
        if not self.desktop:
            raise OSError('CreateDesktop failed: %d' % ctypes.GetLastError())
        out = msvcrt.get_osfhandle(log.fileno())
        _SPAWN.acquire()   # parallel runs: no other thread's CreateProcess may inherit this run's log handle
        os.set_handle_inheritable(out, True)
        si = _SI(cb=ctypes.sizeof(_SI), lpDesktop=desktop, dwFlags=0x100,   # STARTF_USESTDHANDLES
                 hStdInput=None, hStdOutput=out, hStdError=out)
        pi = _PI()
        cmd = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
        block = None   # None: inherit ours; else a sorted "k=v\0...\0\0" block (CREATE_UNICODE_ENVIRONMENT)
        if env is not None:
            text = ''.join(f'{k}={v}\0' for k, v in sorted(env.items(), key=lambda kv: kv[0].upper())) + '\0'
            block = ctypes.create_unicode_buffer(text, len(text))
        try:
            if not kernel32.CreateProcessW(None, cmd, None, None, True, 0x08000000 | 0x400, block, cwd,  # NO_WINDOW|UNICODE_ENV
                                           ctypes.byref(si), ctypes.byref(pi)):
                err = ctypes.GetLastError()
                user32.CloseDesktop(self.desktop)
                raise OSError('CreateProcess failed: %d' % err)
        finally:
            os.set_handle_inheritable(out, False)
            _SPAWN.release()
        kernel32.CloseHandle(pi.hThread)
        self.handle, self.pid, self.returncode = pi.hProcess, pi.dwProcessId, None

    def poll(self):
        if self.returncode is None and kernel32.WaitForSingleObject(self.handle, 0) == 0:
            code = wt.DWORD()
            kernel32.GetExitCodeProcess(self.handle, ctypes.byref(code))
            self.returncode = code.value
        return self.returncode

    def kill(self):
        if self.poll() is None:
            kernel32.TerminateProcess(self.handle, 1)
            kernel32.WaitForSingleObject(self.handle, 5000)
            self.poll()

    def close(self):
        kernel32.CloseHandle(self.handle)
        user32.CloseDesktop(self.desktop)


def screenshot(hwnd, path):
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
    write_png(path, w, h, buf.raw)
    return w, h, buf.raw


def game_shot(cur, name, wait=5.0):
    """A shot DSHarness took itself (in-game input: shots/<name>.bgra, int32 w, h + BGRA rows) as (w, h, bgra),
    written out as shots/<name>.png like a PrintWindow shot; None if it never appears within wait seconds."""
    p = os.path.join(cur, 'shots', name + '.bgra')
    end = time.time() + wait
    while not os.path.exists(p) and time.time() < end:
        time.sleep(0.1)
    if not os.path.exists(p):
        return None
    import struct
    raw = open(p, 'rb').read()
    w, h = struct.unpack('<ii', raw[:8])
    write_png(os.path.join(cur, 'shots', name + '.png'), w, h, raw[8:])
    os.remove(p)
    return w, h, raw[8:]


def shots_differ(a, b, rect, gw):
    """Count the pixels that differ between two screenshots (w, h, bgra) inside rect [x, y, w, h], given in
    game pixels of a gw wide screen. None when the shots do not match in size."""
    if not a or not b or a[:2] != b[:2]:
        return None
    w, h = a[:2]
    s = w / gw if gw else 1.0
    x0, y0 = max(0, round(rect[0] * s)), max(0, round(rect[1] * s))
    x1, y1 = min(w, round((rect[0] + rect[2]) * s)), min(h, round((rect[1] + rect[3]) * s))
    n = 0
    for y in range(y0, y1):
        ra, rb = a[2][(y * w + x0) * 4:(y * w + x1) * 4], b[2][(y * w + x0) * 4:(y * w + x1) * 4]
        if ra != rb:
            n += sum(1 for i in range(0, len(ra), 4) if ra[i:i + 3] != rb[i:i + 3])
    return n


def shot_pixels(a, rect, gw, rgb, tol):
    """Count the pixels of a screenshot (w, h, bgra) whose R, G and B are each within tol of rgb, inside rect
    [x, y, w, h] in game pixels of a gw wide screen (None: the whole shot). None when there is no shot."""
    if not a:
        return None
    w, h = a[:2]
    s = w / gw if gw else 1.0
    x0, y0, x1, y1 = (0, 0, w, h) if not rect else (
        max(0, round(rect[0] * s)), max(0, round(rect[1] * s)),
        min(w, round((rect[0] + rect[2]) * s)), min(h, round((rect[1] + rect[3]) * s)))
    r, g, b = rgb
    n = 0
    for y in range(y0, y1):
        row = a[2][(y * w + x0) * 4:(y * w + x1) * 4]
        n += sum(1 for i in range(0, len(row), 4) if abs(row[i + 2] - r) <= tol and abs(row[i + 1] - g) <= tol
                 and abs(row[i] - b) <= tol)
    return n


def center_on_cursor(hwnd, x=None, y=None):
    """Hidden desktop only: move the window so its client point (x, y), default the centre, is at screen
    (0, 0), where that desktop's cursor was assumed to sit. Not what makes clicks work: on the hidden desktop
    GetCursorPos fails (ERROR_ACCESS_DENIED), and SDL 2.0.22's WM_MOUSELEAVE handler ignores that and moves
    its mouse to an uninitialised POINT, clamped to a window edge; button events use SDL's stored position,
    not lParam. Where that garbage lands depends on the SDL2.dll build: the shipped one passes, vcpkg's ends
    at the top left (edge scrolling, missed clicks). See tools/sdl_hidden_probe.py and the reference
    gemrb-source-build.md, SDL2.dll."""
    r, o = wt.RECT(), wt.POINT(0, 0)
    user32.GetClientRect(hwnd, ctypes.byref(r))
    user32.ClientToScreen(hwnd, ctypes.byref(o))
    w = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(w))
    if x is None:
        x, y = r.right // 2, r.bottom // 2
    dx, dy = -(o.x + x), -(o.y + y)
    if dx or dy:
        user32.SetWindowPos(hwnd, None, w.left + dx, w.top + dy, 0, 0, 0x0001 | 0x0004 | 0x0010)  # NOSIZE|NOZORDER|NOACTIVATE
    o = wt.POINT(0, 0)   # where the client point ended up: (0, 0) unless Windows refused or clamped the move
    user32.ClientToScreen(hwnd, ctypes.byref(o))
    return o.x + x, o.y + y


def client_centre(hwnd):
    """(x, y, width) of the client area's centre."""
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    return r.right // 2, r.bottom // 2, r.right


def post_move(hwnd, x=None, y=None):
    """Posted mouse move to client (x, y), default the centre."""
    if x is None:
        x, y, _ = client_centre(hwnd)
    user32.PostMessageW(hwnd, 0x0200, 0, (y << 16) | (x & 0xFFFF))


def post_click(hwnd, x=None, y=None, hold=0.1, right=False, clicks=1):
    """Posted left (right: right) click at client (x, y), default the centre (no real cursor involved, works on the
    hidden desktop). SDL takes the position from lParam.
    hold: seconds between button down and up. 0 (a DSHarness "press" on a window's button) posts the
    second move, down and up back to back: the WM_MOUSELEAVE that SDL's handling of that move brings on
    can then only come after the up. With a hold, GemRB can handle move, down and the leave in one frame,
    the leave's garbage motion drags the mouse off the button, and the up goes elsewhere (Window keeps the
    button as tracking view, which gets the up only when it is the up's target): the press is lost
    (task harness-lost-click-after-save). No hold does not save a map click from garbage off the click point
    (harness_aim_garbage failed both ways): the leave after the second move still comes before GameControl's
    per-frame pick. What makes map clicks work is that the leave lands on the click point (place in run)."""
    if x is None:
        x, y, _ = client_centre(hwnd)
    lp = (y << 16) | (x & 0xFFFF)
    # back to back: each posted move makes SDL call TrackMouseEvent, and the WM_MOUSELEAVE that follows moves
    # SDL's mouse to garbage (GetCursorPos fails on the hidden desktop, see center_on_cursor); button events
    # use SDL's stored position, not lParam
    # GameControl picks the object under the mouse once per frame (UpdateCursor), so one frame must pass
    # between the move and the button
    user32.PostMessageW(hwnd, 0x0200, 0, lp)                                 # move
    time.sleep(0.3)                     # hover: lastActor on the move event, cursor kind on the next frame
    user32.PostMessageW(hwnd, 0x0200, 0, lp)                 # move (no move with the button held: a drag)
    down, up, mk = (0x0204, 0x0205, 2) if right else (0x0201, 0x0202, 1)
    user32.PostMessageW(hwnd, down, mk, lp)                  # button down
    if hold:
        time.sleep(hold)                                     # held for a few frames, like a real click
    user32.PostMessageW(hwnd, up, 0, lp)                     # button up
    for _ in range(clicks - 1):          # a double click: SDL counts a second down at the same point in time
        user32.PostMessageW(hwnd, down, mk, lp)
        user32.PostMessageW(hwnd, up, 0, lp)


# key name -> (virtual-key code, scan code); SDL reads the scan code from lParam bits 16-23
KEYS = {'esc': (0x1B, 0x01), 'space': (0x20, 0x39), 'enter': (0x0D, 0x1C), 'tab': (0x09, 0x0F),
        'f11': (0x7A, 0x57), 'f12': (0x7B, 0x58), 'r': (0x52, 0x13), 'v': (0x56, 0x2F), 'j': (0x4A, 0x24),   # DSHarness menu "press": f12 the button, f11 its sentinel
        'ctrl': (0x11, 0x1D)}   # only as a modifier: "ctrl+space" (GemRB's Python console)
# letters (US layout scan codes) and F1-F10 (the action bar's keys, task ui-hotkeys)
KEYS.update({c: (ord(c.upper()), sc) for c, sc in zip('qwertyuiopasdfghjklzxcvbnm',
            (*range(0x10, 0x1A), *range(0x1E, 0x27), *range(0x2C, 0x33)))})
KEYS.update({'f%d' % n: (0x6F + n, 0x3A + n) for n in range(1, 11)})
# top-row 1-9; keypad 1-9 (in-game input only: DSHarness holds NumLock for them, a posted message cannot)
KEYS.update({str(n): (0x30 + n, 1 + n) for n in range(1, 10)})
KEYS.update({'kp%d' % n: (0x60 + n, sc) for n, sc in zip(range(1, 10), (0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D, 0x47, 0x48, 0x49))})


def post_key(hwnd, name):
    """Posted key press (down, short hold, up) to the game window; works on the hidden desktop.
    "ctrl+<key>" holds left Ctrl around the key: SDL takes its modifier state from the posted Ctrl key events."""
    if name.startswith('ctrl+'):
        vk, sc = KEYS['ctrl']
        user32.PostMessageW(hwnd, 0x0100, vk, 1 | (sc << 16))
        post_key(hwnd, name[5:])
        user32.PostMessageW(hwnd, 0x0101, vk, 1 | (sc << 16) | (1 << 30) | (1 << 31))
        return
    vk, sc = KEYS[name]
    user32.PostMessageW(hwnd, 0x0100, vk, 1 | (sc << 16))                          # WM_KEYDOWN
    time.sleep(0.1)
    user32.PostMessageW(hwnd, 0x0101, vk, 1 | (sc << 16) | (1 << 30) | (1 << 31))  # WM_KEYUP


def post_text(hwnd, text):
    """Posted WM_CHAR per character: SDL turns them into text input for the focused TextEdit."""
    for ch in text:
        user32.PostMessageW(hwnd, 0x0102, ord(ch), 1)
        time.sleep(0.05)


def write_png(path, w, h, bgra):
    """Minimal RGB PNG writer (no PIL needed)."""
    import struct
    import zlib
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    stride = w * 3
    raw = b''.join(b'\0' + bytes(rgb[y * stride:(y + 1) * stride]) for y in range(h))

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


# ---------------------------------------------------------------- run

def sync_guiscripts():
    own = os.path.join(paths.SRC, 'GUIScripts', 'darksun')
    # --prove's run on main's game: main's GUIScripts, but this checkout's test driver (DSHarness*.py), or
    # the driver prove_driver() made with the tested driver change taken out (a "proves_driver" scenario)
    src = os.environ.get('DS_PROVE_GUISRC') or own
    drv = os.environ.get('DS_PROVE_DRIVER') or own
    dst = os.path.join(LAY.gui, 'GUIScripts', 'darksun')   # this build's copy (GUIScriptsPath in the cfg)
    names = set(os.listdir(src)) | {f for f in os.listdir(drv) if f.startswith('DSHarness')}
    for f in sorted(names):
        a, b = os.path.join(drv if f.startswith('DSHarness') else src, f), os.path.join(dst, f)
        if os.path.isfile(a) and (not os.path.exists(b) or open(a, 'rb').read() != open(b, 'rb').read()):
            shutil.copy2(a, b)


def archive_old_log():
    p = LAY.log
    if os.path.exists(p):
        d = paths.PLAYLOGS; os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, time.strftime('%Y%m%d-%H%M%S', time.localtime(os.path.getmtime(p))) + '.log')
        if not os.path.exists(dst):
            shutil.copy2(p, dst)




def save_dirs(root):
    """Every GemRB save folder under `root` (a folder holding a .gam: <root>/save/000000001-Name)."""
    for dp, dns, fns in os.walk(root) if os.path.isdir(root) else ():
        if any(f.lower().endswith('.gam') for f in fns):
            dns[:] = []
            yield dp


def find_save(name):
    """start.save -> the save folder: a path (absolute or from dsport/), else the newest save of that name
    (the part after the number, case-insensitive) in the harness store, the build's saves, main's saves."""
    for p in (name, os.path.join(DSPORT, name)):
        if os.path.isdir(p) and next(save_dirs(p), None):
            return next(save_dirs(p))
    for root in (SAVE_STORE, LAY.saves, os.path.join(paths.MAIN, 'build', os.path.basename(LAY.saves))):
        hits = [d for d in save_dirs(root)
                if os.path.basename(d).split('-', 1)[-1].lower() == name.lower()]
        if hits:
            return max(hits, key=os.path.getmtime)
    return None


def stage_save(src, root):
    """Copy save folder `src` into the run's save root (as <root>/save/<its folder name>), unless it is there."""
    dst = os.path.join(root, 'save', os.path.basename(src))
    if os.path.normcase(os.path.abspath(src)) != os.path.normcase(os.path.abspath(dst)):
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst)
    return dst


def run(sc, keep_open=False, background=True, cur=CUR, slot=None):
    """_run inside one of the machine-wide GemRB slots (buildlock.slot, paths.GEMRB_SLOTS): every harness.py in
    every worktree waits there, so all sessions together run at most that many GemRB instances. The wait does
    not count against the timeout; one of over a second is reported as a note. Manual, keep-open and
    foreground runs (a visible window the user watches) do not wait. With its slot it also waits, for at most
    resources.GEMRB_WAIT_S, while the machine is short of commit memory, which would kill GemRB at once."""
    if keep_open or sc.get('manual') or not background:
        return _run(sc, keep_open, background, cur, slot)
    with buildlock.slot(paths.GEMRB_SLOTS_DIR, paths.GEMRB_SLOTS) as waited:
        short = resources.wait_memory(resources.GEMRB_FLOOR_GB, resources.GEMRB_WAIT_S)
        events, rc, secs = _run(sc, keep_open, background, cur, slot)
    if short >= 1:
        events.append({'ev': 'note', 'msg': f'waited {short:.0f} s for {resources.GEMRB_FLOOR_GB} GB of commit memory '
                       '(tools/resources.py)', 't': 0})
    if waited >= 1:
        events.append({'ev': 'note', 'msg': f'waited {waited:.0f} s for a GemRB slot '
                       f'({paths.GEMRB_SLOTS} machine-wide, DS_GEMRB_SLOTS)', 't': 0})
    return events, rc, secs


def _run(sc, keep_open=False, background=True, cur=CUR, slot=None):
    """One GemRB run in folder `cur`. slot=None: a single run (build/harness/current, the cfg's cache and saves,
    GUIScripts synced, old GemRB.log archived). slot=n (run_all): cur/cache and cur/saves of its own, hidden
    desktop dsharness_<pid>_<n>, so several runs (and concurrent worktrees) do not share a desktop; the caller
    syncs and archives once for the batch.
    start.save: the save is copied into the run's saves (Start.py loads it). With start.save_by (a scenario
    name) that scenario runs first, every time (a save from an older build may not load), and its save of
    that name is kept in build/harness/saves; without it the save is looked up (find_save)."""
    st = sc.get('start', {})
    src = find_save(st['save']) if st.get('save') and not st.get('save_by') else None
    if st.get('save') and st.get('save_by'):
        by = prepare(load_scenario(st['save_by']))
        by_root = os.path.join(cur, 'saves') if slot is not None else LAY.saves
        run(by, background=background, cur=cur, slot=slot)   # its report is not kept: the save is what counts
        made = [d for d in save_dirs(by_root) if os.path.basename(d).split('-', 1)[-1].lower() == st['save'].lower()]
        if made:
            src = os.path.join(SAVE_STORE, os.path.basename(max(made, key=os.path.getmtime)))
            shutil.rmtree(src, ignore_errors=True)
            shutil.copytree(max(made, key=os.path.getmtime), src)
    if st.get('save') and not src:   # an empty run folder: no old run.log or shots in the report
        shutil.rmtree(cur, ignore_errors=True)
        os.makedirs(os.path.join(cur, 'shots'))
        return [{'ev': 'fail', 'msg': f"start.save {st['save']!r}: no such save"
                 + (f" (save_by {st['save_by']!r} did not make it)" if st.get('save_by') else ''), 't': 0}], 1, 0
    if os.path.exists(cur):
        shutil.rmtree(cur)
    os.makedirs(os.path.join(cur, 'shots'))
    over = sc.get('cfg', {})   # scenario cfg overrides, e.g. {"Width": 1280, "Height": 720}
    bits = int(sc.get('debugmode', 0))   # GemRB DebugMode bits this run needs (.okf/testing/debugmode-flags.md)
    if sc.get('manual') or sc.get('record'):   # record the play (DSHarness.TrackPlay, play_log):
        bits |= 4                                   # bit 4 logs every variable write
        sc = dict(sc, actor_names=actor_names())
    if bits:   # an explicit cfg DebugMode still wins
        over = dict({'DebugMode': bits}, **over)
    if sc.get('audio'):   # a real but silent driver: SDL's dummy device, so MUSImporter logs "Playing <file>"
        over = dict({'AudioDriver': 'SDLAudio'}, **over)
    if background and not keep_open and HIDDEN_FPS:   # nobody watches a hidden desktop: GemRB's default VSync
        over = dict({'CapFPS': HIDDEN_FPS}, **over)       # renders at the monitor's rate (144 Hz here), see HIDDEN_FPS
    mode, nogl, why = video_mode(sc, background, keep_open)
    if nogl:   # the no-OpenGL GemRB's own data and plugins (the game cfg names GEMRB's)
        _, plugins, data = paths.gemrb_layout(nogl)
        over = dict(over, GemRBPath=data, PluginsPath=plugins)
    cdir, no_ingame = ingame_input(sc) if nogl else (None, None)
    if cdir:   # no window to post to: DSHarness pushes the SDL input events itself and acks them
        sc = dict(sc, input='game', ctypes_dir=cdir)
        why += ', input in game'
    elif nogl:
        why += f', no in-game input ({no_ingame})'
    # GemRB seeds its RNG from time(): runs started in the same second roll alike. DSHarness.SpreadRandom skips
    # rng_seed % 4096 rolls, so each run gets its own dice; the report prints it (rng event)
    sc = dict(sc, rng_seed=int(sc['seed']) if 'seed' in sc else random.randrange(1, 1 << 31))
    sc = dict(sc, area_sizes=area_sizes())   # DSHarness.Aim's view estimate (harness-aim-view-position)
    sc = dict(sc, ground=ground_clicks(sc))   # DSHarness.Aim fails a click GemRB drops (harness-ground-click-blocked)
    json.dump(sc, open(os.path.join(cur, 'scenario.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    own = '|'.join(['DSAutoTest', 'DSHarness'] + list(over) + ([] if slot is None else ['CachePath', 'SavePath']))
    cfg = [l for l in open(BASE_CFG, encoding='utf-8').read().splitlines() if not re.match(rf'\s*({own})\s*=', l)]
    cfg.append('DSHarness=1')
    cfg += [f'{k}={v}'.replace('{DSPORT}', DSPORT) for k, v in over.items()]   # a folder of this checkout
    if slot is not None:
        for key, sub in (('CachePath', 'cache'), ('SavePath', 'saves')):
            os.makedirs(os.path.join(cur, sub))
            cfg.append(f'{key}={os.path.join(cur, sub)}')
    if src:   # the save's folder name, which Start.py matches by GetName (the part after the number)
        stage_save(src, os.path.join(cur, 'saves') if slot is not None else LAY.saves)
    cfgp = os.path.join(cur, 'harness.cfg')
    open(cfgp, 'w', encoding='ascii').write('\n'.join(cfg) + '\n')
    if slot is None:
        sync_guiscripts()
        archive_old_log()
    env = dict(os.environ, DS_HARNESS_DIR=cur)
    if sc.get('audio'):   # SDL opens its dummy device: nothing reaches the speakers
        env['SDL_AUDIODRIVER'] = 'dummy'
    log = open(os.path.join(cur, 'run.log'), 'w', encoding='utf-8', errors='replace')
    t0 = time.time()
    # cwd = the run folder (on DS_OUT's drive), never GemRB's: released 0.9.5 MakeDirectories(CachePath) does
    # _wmkdir("D:") first, EEXIST only when the cwd is on drive D, so GemRB on C: with DS_OUT on D: aborted
    # "Unable to create cache directory" (gemrb#2625). Every cfg path is absolute; DLLs load from the exe's folder.
    # Only the GL driver's Shaders/*.glsl are cwd-relative in 0.9.5 (BinaryPath() is empty: LoadFromArgs never
    # copies AbsoluteGemRBPath into the config), so the run folder gets its own copy (2 files, 2 KB)
    shaders = os.path.join(nogl or GEMRB, 'Shaders')
    if os.path.isdir(shaders):
        shutil.copytree(shaders, os.path.join(cur, 'Shaders'))
    # -q: AudioDriver none (no audio, music too) unless the scenario asks for the silent driver ("audio": true)
    argv = [os.path.join(nogl or GEMRB, 'gemrb.exe')] + ([] if sc.get('audio') else ['-q']) + ['-c', cfgp]
    if nogl:   # no window at all: nothing to hide, so no desktop either
        env.update(DUMMY_ENV)
        with _SPAWN:   # as HiddenProcess: no parallel CreateProcess may inherit this run's log handle
            p = subprocess.Popen(argv, cwd=cur, stdout=log, stderr=subprocess.STDOUT, env=env,
                                 stdin=subprocess.DEVNULL, creationflags=0x08000000)   # CREATE_NO_WINDOW
    elif background and not keep_open:
        # Include the driver PID so concurrent harness.py runs in different worktrees (or main's rebuilder)
        # never open the same hidden desktop (CreateDesktopW opens an existing desktop by name).
        desk_name = f'{HIDDEN_DESKTOP}_{os.getpid()}' + ('' if slot is None else f'_{slot}')
        p = HiddenProcess(argv, cur, log, desk_name, env)
    else:
        p = subprocess.Popen(argv, cwd=cur, stdout=log, stderr=subprocess.STDOUT, env=env)
    desk = getattr(p, 'desktop', None)
    evp = os.path.join(cur, 'events.jsonl')
    # manual (--manual): the user plays and closes the window; no time limit, no kill
    seen, missed, shots, unshot = 0, [{'ev': 'video', 'mode': mode, 'why': why, 't': 0}], {}, []
    ingame_shots = []   # shot names DSHarness writes itself (in-game input): shots/<name>.bgra until loaded
    limit = float('inf') if sc.get('manual') else sc.get('timeout', 120) + 40

    def place(hwnd, x, y, ev):
        """center_on_cursor for a hover or click at client (x, y) (None: the centre). SDL's WM_MOUSELEAVE puts
        its mouse on the client point at screen (0, 0) (task harness-aim-real-cursor), so that is where the
        leave's garbage lands. A scenario's "mouse_garbage" [dx, dy] (game pixels) places the window that far
        off, as on 2026-12-05 (harness_aim_garbage); a window that ends elsewhere than asked is noted."""
        cx, cy, cw = client_centre(hwnd)
        x, y = (cx, cy) if x is None else (x, y)
        g = sc.get('mouse_garbage') or (0, 0)
        # a click whose aim found the garbage off the hovered point ("leave", game pixels; Aim's "view"): move
        # the window by it, so a leave at a fixed screen point lands on the click point
        lv = ev.get('leave') or (0, 0)
        s = cw / ev['w'] if ev.get('w') else 1.0
        at = center_on_cursor(hwnd, x + round((g[0] - lv[0]) * s), y + round((g[1] - lv[1]) * s))
        if at != (0, 0):
            missed.append({'ev': 'note', 'msg': f"driver: {ev['ev']} window placed with the leave point at screen "
                           f"{list(at)}, not [0, 0]: SDL's mouse rests off the posted point", 't': ev.get('t')})

    while p.poll() is None and time.time() - t0 < limit:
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
            if ev['ev'] in ('shot', 'click', 'key', 'hover', 'type') and sc.get('input') == 'game':
                if ev['ev'] == 'shot':   # DSHarness carries out (and acks) the input and writes the shots itself
                    ingame_shots.append(ev['name'])
            elif ev['ev'] in ('shot', 'click', 'key', 'hover', 'type'):
                h = None if nogl else find_window(p.pid, desk)
                if nogl and ev['ev'] == 'shot':   # video dummy: no window to take it from
                    unshot.append(ev['name'])
                elif not h:   # reported: a silently skipped click looks like a game bug
                    missed.append({'ev': 'note', 'msg': f"driver: no game window for {ev['ev']}", 't': ev.get('t')})
                elif ev['ev'] == 'shot':
                    time.sleep(ev.get('delay', 0) / 1000.0)   # only a movie's shots have one (DSHarness.MovieStarts)
                    shots[ev['name']] = screenshot(h, os.path.join(cur, 'shots', ev['name'] + '.png'))
                elif ev['ev'] == 'hover':   # rest the mouse on the centre: the game reads the area point under it
                    x = y = None
                    if 'dx' in ev:          # off the centre (a "do" with who 0: the window's left edge), game pixels
                        cx, cy, cw = client_centre(h)
                        s = cw / ev['w'] if ev.get('w') else 1.0
                        x, y = cx + round(ev['dx'] * s), cy + round(ev['dy'] * s)
                    if desk:
                        place(h, x, y, ev)
                    time.sleep(ev.get('delay', 300) / 1000.0)
                    post_move(h, x, y)
                elif ev['ev'] == 'click':
                    x = y = None
                    if 'dx' in ev:          # aimed (a creature): centre + offset, in game pixels
                        cx, cy, cw = client_centre(h)
                        s = cw / ev['w'] if ev.get('w') else 1.0
                        x, y = cx + round(ev['dx'] * s), cy + round(ev['dy'] * s)
                    if desk:
                        place(h, x, y, ev)
                    time.sleep(ev.get('delay', 600) / 1000.0)
                    post_click(h, x, y, ev.get('hold', 0.1), ev.get('right', False), ev.get('clicks', 1))
                    if ev.get('then'):   # a menu "press" by mouse: the sentinel key DSHarness waits for
                        post_key(h, ev['then'])
                elif ev['ev'] == 'type':
                    time.sleep(ev.get('delay', 200) / 1000.0)
                    post_text(h, ev['text'])
                else:
                    time.sleep(ev.get('delay', 300) / 1000.0)
                    post_key(h, ev['key'])
                    if ev.get('then'):   # a menu "press": the sentinel key DSHarness waits for
                        post_key(h, ev['then'])
                # tell the game how many events are handled: menu steps wait for it (DSHarness._DriverAck),
                # since a screenshot can keep the driver a second or more behind the game
                tmp = os.path.join(cur, 'driver.ack.tmp')
                open(tmp, 'w', encoding='ascii').write(str(seen))
                for _ in range(20):
                    try:
                        os.replace(tmp, os.path.join(cur, 'driver.ack'))
                        break
                    except PermissionError:   # the game is reading it right now
                        time.sleep(0.01)
            if ev['ev'] == 'shots_differ':   # an expect the driver answers: two shots differ inside a rect
                for k in (ev['a'], ev['b']):
                    if k not in shots and k in ingame_shots:
                        shots[k] = game_shot(cur, k)
                n = shots_differ(shots.get(ev['a']), shots.get(ev['b']), ev['rect'], ev.get('w'))
                missed.append({'ev': 'expect', 'label': ev['label'], 'ok': bool(n), 'differing_pixels': n,
                               't': ev.get('t')})
            if ev['ev'] == 'shot_pixels':   # an expect the driver answers: count a colour in a shot
                k = ev['a']
                if k not in shots and k in ingame_shots:
                    shots[k] = game_shot(cur, k)
                n = shot_pixels(shots.get(k), ev.get('rect'), ev.get('w'), ev['rgb'], ev.get('tol', 8))
                ok = n is not None and (ev.get('min') is None or n >= ev['min']) and \
                    (ev.get('max') is None or n <= ev['max'])
                missed.append({'ev': 'expect', 'label': ev['label'], 'ok': ok, 'pixels': n, 't': ev.get('t')})
            if ev['ev'] == 'done' and keep_open:
                pass
    if p.poll() is None:
        if not keep_open:
            time.sleep(2)
            if p.poll() is None:
                p.kill()
                # still running at the limit: the game never reached its own timeout check (stuck loading an
                # area, ds2-d2rg44-load-hang), so the report says timeout, not crash
                missed.append({'ev': 'harness_kill', 'limit': limit, 't': time.time() - t0})
    if desk:
        p.close()
    log.close()
    events = []
    if os.path.exists(evp):
        for ln in open(evp, encoding='utf-8').read().splitlines():
            try:
                events.append(json.loads(ln))
            except ValueError:
                pass
    lost = [k for k in ingame_shots if k not in shots and not game_shot(cur, k, wait=0)]
    if lost:   # a shot the game never wrote (it closed first, or the read failed: see its notes)
        missed.append({'ev': 'note', 'msg': f"in-game shots not written: {', '.join(lost[:6])}", 't': 0})
    if unshot:
        missed.append({'ev': 'note', 'msg': f"video dummy: no window, {len(unshot)} shot(s) not taken "
                       f"({', '.join(unshot[:6])}{', ...' if len(unshot) > 6 else ''}); --video hidden takes them",
                       't': 0})
    return events + missed, p.returncode, time.time() - t0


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


# 0.9.5 logs the attack header on DEBUG, master on COMBAT (upstream f728a909a)
RE_ATTACK = re.compile(r'\[Actor/(?:DEBUG|COMBAT)\]: Performattack for (.+?), target is: (.+)')
RE_RESULT = re.compile(r'\[Attack/COMBAT\]: .*?\[([^\]]+)\]')
RE_DAMAGE = re.compile(r'\[Actor/COMBAT\]: (\d+) (.+?) damage taken\.')
RE_IMMUNE = re.compile(r'\[Actor/COMBAT\]: is immune to damage type (.+?) from (.+?)\.')


def parse_combat(path):
    """Parse GemRB combat log lines (run.log) into attack dicts:
    {attacker, target, result, damage, damage_type}."""
    if not os.path.exists(path):
        return []
    out, cur = [], None
    for raw in open(path, encoding='utf-8', errors='replace'):
        ln = ANSI.sub('', raw).strip()
        m = RE_ATTACK.search(ln)
        if m:
            if cur is not None:
                out.append(cur)
            cur = {'attacker': m.group(1), 'target': m.group(2), 'result': None, 'damage': 0, 'damage_type': None}
            continue
        m = RE_RESULT.search(ln)
        if m:
            if cur is None:
                cur = {'attacker': None, 'target': None, 'result': None, 'damage': 0, 'damage_type': None}
            cur['result'] = m.group(1)
            if 'hit' not in cur['result'].lower():
                out.append(cur)
                cur = None
            continue
        m = RE_DAMAGE.search(ln)
        if m:
            dmg, dtype = int(m.group(1)), m.group(2)
            if cur is not None and cur['damage']:
                # A weapon hit is one damage effect (Actor::UseItem); a second damage line before the next
                # attack is someone else's, e.g. a spell landing in the same tick (bout-pacing-celgor-dies:
                # the rampager's critical 16 and Celgor's Ice Storm 20 read as one 36-point hit).
                out.append(cur)
                cur = None
            if cur is not None and cur['result'] is not None:
                # Weapon damage follows its [Hit] roll line; damage after a Performattack with no roll yet is
                # someone else's (creature-spell-area-score: Celgor's 28-point Fireball read as a rampager hit).
                cur['damage'] += dmg
                cur['damage_type'] = dtype
            else:
                out.append({'attacker': None, 'target': None, 'result': 'Damage', 'damage': dmg, 'damage_type': dtype})
            continue
        m = RE_IMMUNE.search(ln)
        if m:
            dtype, damager = m.group(1), m.group(2)
            if cur is not None:
                cur['result'] = 'Immune'
                cur['damage_type'] = dtype
                out.append(cur)
                cur = None
            else:
                out.append({'attacker': damager, 'target': None, 'result': 'Immune', 'damage': 0, 'damage_type': dtype})
            continue
        if '[Attack/COMBAT]: (Leaving attack)' in ln and cur is not None:
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def eval_combat_expect(spec, attacks, deaths):
    """Evaluate a scenario {"combat": {...}} expect against parsed attacks and death events."""
    if 'death' in spec:
        want = spec['death'].lower()
        if not any(want in (d.get('who') or '').lower() for d in deaths):
            return False
    atk_keys = ('attacker', 'target', 'result', 'min_damage', 'max_damage', 'min_count', 'max_count')
    if not any(k in spec for k in atk_keys):
        return 'death' in spec
    matched = []
    for a in attacks:
        if 'attacker' in spec and spec['attacker'].lower() not in (a.get('attacker') or '').lower():
            continue
        if 'target' in spec and spec['target'].lower() not in (a.get('target') or '').lower():
            continue
        if 'result' in spec:
            res = spec['result']
            wants = [res] if isinstance(res, str) else list(res)
            got = (a.get('result') or '').lower()
            if spec.get('result_exact'):            # "Hit" is not "Critical Hit" (harness-combat-result-exact)
                if got not in (w.lower() for w in wants):
                    continue
            elif not any(w.lower() in got for w in wants):
                continue
        if 'min_damage' in spec and a.get('damage', 0) < spec['min_damage']:
            continue
        if 'max_damage' in spec and a.get('damage', 0) > spec['max_damage']:
            continue
        matched.append(a)
    if len(matched) < spec.get('min_count', 1):
        return False
    if 'max_count' in spec and len(matched) > spec['max_count']:
        return False
    return True


def short(s, n=90):
    s = (s or '').replace('\n', ' ')
    return s if len(s) <= n else s[:n - 3] + '...'


RE_ID_CLASH = re.compile(r'(\w+)\([^\n]*?\) overrides existing (?:action|trigger) \d+ (\w+)\([^\n]*')


# manual runs (DebugMode=4): GemRB logs each variable write and read; DSHarness logs "ev <n>" per event
RE_MARK = re.compile(r'\[DSHarness[^\]]*\]: ev (\d+)')
RE_SETVAR = re.compile(r'Setting variable\("([^"]+)", (-?\d+)\)')
RE_CHECKVAR = re.compile(r'CheckVariable (\S+): (-?\d+)')
RE_TRAVEL = re.compile(r'MoveBetweenAreas: (.+?) to (\w+) \[(-?\d+)\.(-?\d+)\]')


def split_var(s):
    """A logged variable -> (scope, name): 'globalglobalgf026' and 'globalgf026' -> ('global', 'gf026').
    The scope is GLOBAL, LOCALS, MYAREA or an area resref (area variables); GemRB logs it lower case."""
    s = s.lower()
    ctx, rest = s[:6], s[6:]
    return ctx, rest[6:] if rest.startswith(ctx) else rest


def play_log(log_txt, events, render, src=None):
    """The play transcript of a manual run, in log order: the harness events (at their "ev <n>" markers),
    each dialog transition (the DT<dialog> trace writes: page text, the replies in the source, the one
    taken), every global or area variable that changed (old value from the last write or read the log
    shows, '?' if none), the party's area travel, and a closing summary of LOCALS writes (GemRB does not
    log their owner). Transitions are logged when their actions run, i.e. with the next choice or at the
    dialog's end, so a page can show up a little after events that happened while it was open."""
    src = src or SRC
    by_n = {e['n']: e for e in events if 'n' in e}
    known = {}
    for e in events:
        if e['ev'] == 'ready':
            known.update((('global', k.lower()), v) for k, v in (e.get('vars') or {}).items())
    out, shown, started = [], set(), False
    dlgs, tra, cur = {}, [], {'dlg': None, 'next': None}
    loc, travel = {}, [None]

    def dialog(dlg, v):
        if dlg not in dlgs:
            p = os.path.join(src, 'dlg', dlg + '.d')
            dlgs[dlg] = dsrc.parse_d(open(p, encoding='utf-8').read(), p)[1] if os.path.exists(p) else None
        states = dlgs[dlg]
        if states is None:
            return None
        if not tra:
            tra.append(dsrc.TraTable.read(os.path.join(src, 'text', 'strings.tra')))
        si, ti = divmod(v - 1, 1000)
        if v <= 0 or si >= len(states) or ti >= len(states[si]['trans']):
            return [f'dialog {dlg}: no state {si} transition {ti} in the source']
        s = states[si]
        t = s['trans'][ti]
        o = []
        if cur['dlg'] != dlg or cur['next'] is None:
            o.append(f"dialog {dlg} opened" + (f" (root {s['label']})" if s['trigger'] else ''))
        elif cur['next'] != (dlg, s['label']):
            o.append(f"     (jump: expected {cur['next'][1]}, now at {s['label']})")
        o.append(f"[{dlg} {s['label']}] {short(text_of(s['text'], tra[0]), 110)}")
        reps = [(i, x) for i, x in enumerate(s['trans']) if x['reply'] is not None]
        for i, x in reps if len(reps) <= 6 else [(ti, t)] if t['reply'] is not None else []:
            o.append(f"   {'>' if i == ti else ' '} [{i}] {short(text_of(x['reply'], tra[0]), 60)}")
        if t['reply'] is None:
            o.append(f"   > [{ti}] ({'end' if t['next'] is None else 'continue'})")
        elif len(reps) > 6:
            o.append(f"     (+{len(reps) - 1} more replies)")
        if t['next'] is not None and t['dlg'] and t['dlg'].upper() != dlg:
            o.append(f"     -> {t['dlg'].upper()} {t['next']}")
        cur['dlg'] = dlg
        cur['next'] = None if t['next'] is None else ((t['dlg'] or dlg).upper(), t['next'])
        return o

    for ln in ANSI.sub('', log_txt).splitlines():
        m = RE_MARK.search(ln)
        if m:
            e = by_n.get(int(m.group(1)))
            if e:
                shown.add(e['n'])
                started = started or e['ev'] == 'ready'
                out += render(e)
                travel[0] = None
            continue
        m = RE_SETVAR.search(ln)
        if m:
            ctx, name = split_var(m.group(1))
            v = int(m.group(2))
            if name.startswith('dsh'):   # the harness's own (DSHarness AIM_VAR)
                continue
            if started and ctx == 'global' and name.startswith('dt'):
                if v == 0:   # DSHarness.Choose clears the trace before each scripted choice
                    continue
                o = dialog(name[2:].upper(), v)
                if o is not None:
                    out += o
                    travel[0] = None
                    continue
            if ctx == 'locals':   # one name, many owners: only count the writes that change the value
                if started and loc.get(name, [0, None])[1] != v:
                    loc[name] = [loc.get(name, [0])[0] + 1, v]
                continue
            old = known.get((ctx, name))
            known[(ctx, name)] = v
            if started and old != v:
                out.append(f"var    {name.upper() if ctx == 'global' else ctx.upper() + ':' + name.upper()} "
                           f"{'?' if old is None else old}->{v}")
                travel[0] = None
            continue
        m = RE_CHECKVAR.search(ln)
        if m:
            known[split_var(m.group(1))] = int(m.group(2))   # a read shows the current value
            continue
        m = RE_TRAVEL.search(ln)
        if m and started:
            dest = f'{m.group(2).upper()} [{m.group(3)}.{m.group(4)}]'
            if travel[0] == dest:   # the party's members one after another: one line
                out[-1] += f', {m.group(1)}'
            else:
                out.append(f'travel -> {dest}: {m.group(1)}')
                travel[0] = dest
    left = [e for e in events if 'n' not in e or e['n'] not in shown]
    if left:
        out.append('events without a log marker:')
        for e in left:
            out += render(e)
    if loc:
        out.append('locals written (owner not logged): ' + ', '.join(
            f'{k.upper()}={v}' + (f' ({n}x)' if n > 1 else '') for k, (n, v) in sorted(loc.items())[:16])
            + (f' (+{len(loc) - 16} more)' if len(loc) > 16 else ''))
    return out


def report(sc, events, rc, secs, raw=False, log_all=False, cur=CUR):
    out = []
    log_path = os.path.join(cur, 'run.log')
    log_txt = open(log_path, encoding='utf-8', errors='replace').read() if os.path.exists(log_path) else ''
    attacks = parse_combat(log_path)
    deaths = [e for e in events if e['ev'] == 'death']
    expects = []
    for e in events:
        if e['ev'] == 'expect':
            expects.append(e)
        elif e['ev'] == 'combat_expect':
            e['ok'] = eval_combat_expect(e['spec'], attacks, deaths)
            expects.append(e)
        elif e['ev'] == 'log_expect':
            e['ok'] = bool(re.search(e['pat'], log_txt)) != bool(e.get('absent'))
            expects.append(e)
    fails = [e for e in events if e['ev'] in ('fail', 'error', 'dialog_unknown')]
    for act in sc.get('do_unknown', []):   # unknown_do_actions: GemRB dropped these steps without a word
        out.append(f'WARN   "do" action not in action.ids/gemact.ids, GemRB ignored it: {act}')
    for k in sc.get('misplaced', []):      # misplaced_start_keys: DSHarness never reads them
        fails.append({'ev': 'fail', 'msg': f'top-level "{k}" is ignored: it belongs inside "start"'})
        out.append(f'FAIL   top-level "{k}" is ignored: it belongs inside "start"')
    untils = [e for e in events if e['ev'] == 'until' and not e['ok']]
    done = next((e for e in events if e['ev'] == 'done'), None)
    effects = {e['seq']: e for e in events if e['ev'] == 'effects'}
    trace_bad = [e for e in events if e['ev'] == 'effects' and not e.get('trace_ok')]
    # GemRB merges gemtrig.ids/gemact.ids over our ids by code: a clash makes a compiled trigger/action run as
    # another (logged at MESSAGE level, so log_errors misses it); see gemrb-id-tables, hplost-trigger-id-clash.
    # Same-name lines are GemRB's false alarm (it compares flags before adding TF_HAS_OBJECT): skip them.
    id_clash = sorted({m.group(0) for m in RE_ID_CLASH.finditer(ANSI.sub('', log_txt))
                       if m.group(1).lower() != m.group(2).lower()})
    manual = sc.get('manual')   # no done event is expected: the user closed the game
    ready = any(e['ev'] == 'ready' for e in events)
    # "expect_fail": a regex; a negative test of a harness step's own failure message (harness_click_unseen): it
    # passes only when there are step fails and every one matches it
    xfail = sc.get('expect_fail')
    fails_ok = (bool(fails) and all(re.search(xfail, e.get('msg', '')) for e in fails)) if xfail else not fails
    ok = ((ready if manual else done and done['reason'] == 'steps done') and all(e['ok'] for e in expects)
          and fails_ok and not untils and not id_clash
          # "expect_trace_mismatch": a negative test of the trace check itself; it passes only on a mismatch
          and bool(trace_bad) == bool(sc.get('expect_trace_mismatch')))
    if done:
        end = done['reason']
    elif manual:
        end = f"manual, closed by the user (exit code {rc})" if ready else f"no ready event (exit code {rc})"
    elif any(e['ev'] == 'harness_kill' for e in events):
        lim = next(e['limit'] for e in events if e['ev'] == 'harness_kill')
        end = f'timeout (no done event; killed by the harness at {lim:.0f} s, the scenario timeout + 40)'
    else:
        # a crash beside a low-memory event 2004 is the machine's, not the scenario's (harness-crash-low-memory-label)
        import lowmem
        end = 'no done event (crash? exit code %s)' % rc + lowmem.note()
    out.append(f"scenario {sc.get('name', '?')}: {'PASS' if ok else 'FAIL'}  "
               f"expects {sum(e['ok'] for e in expects)}/{len(expects)}, {secs:.0f}s, end: {end}")
    rng = next((e for e in events if e['ev'] == 'rng'), None)
    if rng:   # GemRB's time() seed still varies, so this spreads runs but cannot replay one
        out.append(f"rng_seed {rng['seed']} (skipped {rng['skipped']} rolls)")
    vid = next((e for e in events if e['ev'] == 'video'), None)
    if vid:   # dummy: no window (harness-dummy-video); hidden: a window on a private desktop
        out.append(f"video  {vid['mode']} ({vid['why']})")
    for ln in id_clash:
        out.append(f'FAIL id table clash: {short(ln, 160)}')
    def render(e):
        o = []
        k = e['ev']
        if k == 'ready':
            at = f" at={e['at']}" if e.get('at') and e['at'] != e['pos'] else ''
            o.append(f"ready  {e['area']} pos={e['pos']}{at} party={e['party']}")
        elif k == 'talk':
            o.append(f"talk   {e['who']} ({e['dlg']})")
        elif k == 'npc':
            o.append(f"[{e['dlg']} {e['state']}] {short(e['text'], 110)}")
            for ti, rep in e['options']:
                o.append(f"     [{ti}] {short(rep)}")
            if e['cont']:
                o.append(f"     [{e['cont'][0]}] ({e['cont'][1]})")
        elif k == 'chose':
            fx = effects.get(e.get('seq'), {'vars': {}, 'trace_ok': False})
            e = dict(e, vars=fx['vars'], trace_ok=fx['trace_ok'])
            v = ', '.join(f'{n} {a}->{b}' for n, (a, b) in e['vars'].items())
            o.append(f"   >  [{e['trans']}] {short(e['reply'] or ('(end)' if e.get('end') else '(continue)'), 60)}"
                       + (f'   vars: {v}' if v else '')
                       + ('   (actions ran with the next choice; vars shown there)' if fx.get('merged_into') else '')
                       + ('' if e.get('trace_ok') else '   (trace var mismatch!)'))
        elif k == 'auto_continue':
            pass
        elif k in ('expect', 'combat_expect', 'log_expect'):
            o.append(f"expect {'ok  ' if e['ok'] else 'FAIL'} {e['label']}")
            if not e['ok'] and 'journal' in e:   # what the journal held instead
                o += [f"         journal: {j}" for j in e['journal'] or ['(empty)']]
        elif k == 'hp':
            sign = '+' if e['delta'] > 0 else ''
            o.append(f"hp     {e['who']} {e['old']}->{e['hp']}/{e['max']} ({sign}{e['delta']})")
        elif k == 'death':
            o.append(f"death  {e['who']}")
        elif k == 'manual':
            o.append(f"manual {e['msg']}")
        elif k == 'start_pos':   # the start.pos probe answered only after the start dialog closed
            o.append(f"start  pos={e['pos']} at={e['at']} (probed after the start dialog)")
        elif k in ('fail', 'error', 'dialog_unknown', 'note', 'warn'):
            o.append(f"{k.upper():6} " + json.dumps({x: y for x, y in e.items() if x not in ('ev', 't')})[:400])
        elif k == 'until' and not e['ok']:
            o.append(f"UNTIL timeout: {e['cond']}")
        elif k in ('move', 'jump', 'do', 'shot'):
            o.append(f"{k:6} {e.get('to') or e.get('action') or e.get('name')}")
        elif k == 'area':
            o.append(f"area   {e['area']}")
        elif k == 'actor':
            o.append(f"actor  {e['who']} {e['change']}")
        return o
    if manual or sc.get('record'):   # the run's variable writes, dialog transitions and travel, in log order with the events
        out += play_log(log_txt, events, render)
    else:
        for e in events:
            out += render(e)
    if attacks:
        out.append(f'combat {len(attacks)} attack(s):')
        for a in attacks[:20]:
            who = f"{a['attacker'] or '?'} -> {a['target'] or '?'}"
            res = a['result'] or '?'
            dmg = f" ({a['damage']} {a['damage_type']})" if a.get('damage') else ''
            out.append(f'     {who}: {res}{dmg}')
        if len(attacks) > 20:
            out.append(f'     ... ({len(attacks) - 20} more)')
    c, tb = log_errors(os.path.join(cur, 'run.log'), log_all)
    if c:
        out.append(f'log: {sum(c.values())} errors/warnings ({len(c)} distinct)')
        for ln, n in c.most_common(12):
            out.append(f'  {n:4}x {short(ln, 160)}')
    for t in tb[:3]:
        out.append('python traceback:\n' + t)
    shots = sorted(os.listdir(os.path.join(cur, 'shots')))
    if shots:
        out.append('shots: ' + ', '.join(os.path.join(cur, 'shots', s) for s in shots))
    if trace_bad:
        out.append(f'{len(trace_bad)} choice(s) where the DT trace variable did not match (untraced build?)')
    if raw:
        out.append(json.dumps(events, ensure_ascii=False, indent=1))
    return '\n'.join(out), ok


def load_scenario(arg):
    p = arg
    if not os.path.exists(p):
        p = os.path.join(DSPORT, 'tests', 'scenarios', arg + ('' if arg.endswith('.json') else '.json'))
    sc = json.load(open(p, encoding='utf-8'))
    sc.setdefault('name', os.path.splitext(os.path.basename(p))[0])
    import scenproj                                  # "ds_px": positions in DS px, per the area's mode
    return scenproj.project(sc)


def archive(cur, name, text):
    base = os.path.join(paths.HARNESS, 'runs', time.strftime('%Y%m%d-%H%M%S') + '-' + name)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    dst, n = base, 1
    while True:   # parallel runs of one scenario end in the same second: mkdir claims a name atomically
        try:
            os.mkdir(dst)
            break
        except FileExistsError:
            n += 1
            dst = f'{base}-{n}'
    shutil.copytree(cur, dst, ignore=shutil.ignore_patterns('cache', 'saves'), dirs_exist_ok=True)
    open(os.path.join(dst, 'report.txt'), 'w', encoding='utf-8').write(text + '\n')
    return dst


def run_all(names, jobs, retry, scope='all', windowed=False):
    """--all / --gate: every scenario (or the named ones). Scenarios marked `"runner": "lib"` run headless in one
    `lib_ticks` batch (unless `windowed=True`); the rest run `jobs` windowed GemRB instances at once in
    build/harness/slot<n>. Windowed failures are rerun one at a time (`retry` times; passing then = flaky).
    Both kinds share one receipt. Exit status 1 if any non-quarantined scenario still fails."""
    import concurrent.futures as cf
    import glob
    import queue
    given = bool(names)
    names = names or sorted(os.path.splitext(os.path.basename(p))[0]
                            for p in glob.glob(os.path.join(DSPORT, 'tests', 'scenarios', '*.json')))
    scs = [load_scenario(n) for n in names]
    if not given:   # every scenario of this game only
        scs = [sc for sc in scs if sc.get('game', 'ds1') == LAY.name]
    lib_scs = [] if windowed else [sc for sc in scs if sc.get('runner') == 'lib']
    win_scs = [sc for sc in scs if sc not in lib_scs]
    t0 = time.time()
    lib_results = []
    if lib_scs:
        import lib_ticks
        lib_results = lib_ticks.run_for_harness(lib_scs, lay=LAY)
    win_results = []
    if win_scs:
        win_scs = [prepare(sc) for sc in win_scs]   # serial: compiles test BAFs into the shared override
        sync_guiscripts()
        archive_old_log()   # GemRB.log (GamePath) is shared by the instances: reports read each run's own run.log
        slots = queue.Queue()
        for i in range(jobs):
            slots.put(i)
        lock = threading.Lock()

        def one(sc, tag=''):
            slot = slots.get()
            try:
                cur = os.path.join(paths.HARNESS, f'slot{slot}')
                events, rc, secs = run(sc, cur=cur, slot=slot)
                text, ok = report(sc, events, rc, secs, cur=cur)
                dst = archive(cur, sc['name'], text)
            finally:
                slots.put(slot)
            with lock:
                print(f"{'PASS' if ok else 'FAIL'}{tag} {sc['name']:28} {secs:4.0f}s"
                      + ('' if ok else f'  {dst}'), flush=True)
            return sc['name'], ok, text, dst

        with cf.ThreadPoolExecutor(jobs) as ex:
            win_results = list(ex.map(one, win_scs))
    wall = time.time() - t0
    import receipt
    quarantined = set(receipt.load_quarantine(cwd=DSPORT))
    all_pairs = list(zip(lib_scs, lib_results)) + list(zip(win_scs, win_results))
    results = [r for _, r in all_pairs]
    lib_names = {sc['name'] for sc in lib_scs}
    failed = [(sc, r) for sc, r in all_pairs if not r[1]]
    to_rerun = [(sc, r) for sc, r in failed if sc['name'] not in quarantined and sc['name'] not in lib_names]
    flaky = []
    for sc, r in to_rerun:
        for k in range(retry):
            again = one(sc, ' (rerun %d)' % (k + 1))
            if again[1]:
                flaky.append(sc['name'])
                break
    still = [(sc, r) for sc, r in failed if sc['name'] not in flaky]
    still_non_q = [(sc, r) for sc, r in still if sc['name'] not in quarantined]
    lib_note = f', {len(lib_scs)} lib' if lib_scs else ''
    summary = (f'{len(all_pairs) - len(still)}/{len(all_pairs)} passed in {wall:.0f}s (-j{jobs}{lib_note})'
               + (f', reruns {time.time() - t0 - wall:.0f}s' if to_rerun else ''))
    print('\n' + summary)
    modes = [m.group(1) for r in results for m in [re.search(r'^video  (\w+)', r[2], re.M)] if m]
    if modes:   # harness-dummy-video: how many ran with no window
        print(f"video: {modes.count('dummy')} dummy (no window), {modes.count('hidden')} hidden desktop")
    q_ran = [r for r in results if r[0] in quarantined]
    if q_ran:
        q_pass = sum(1 for r in q_ran if r[1])
        q_fail = sorted(r[0] for r in q_ran if not r[1])
        print(f'quarantined: {q_pass} passed, {len(q_fail)} failed'
              + (f' ({", ".join(q_fail)})' if q_fail else ''))
    if not given or scope == 'gate':   # full suite or --gate: the receipt session.py finish checks
        try:
            import lowmem   # flaky.log tags: exit code, low commit (harness-crash-low-memory-label)
            why = {r[0]: lowmem.flaky_tag(next(iter(re.findall(r'end: (.*)', r[2])), '')) for _, r in failed}
            receipt.write(LAY.name, {r[0]: r[1] for r in results}, flaky, summary,
                          scope=scope, ran=[sc['name'] for sc, _ in all_pairs], flaky_why=why)
            label = 'gate receipt' if scope == 'gate' else 'suite receipt'
            print(f'{label}: {receipt.receipt_file(LAY.name)}')
        except Exception as e:   # noqa: BLE001 - the run's result stands; finish will ask for a receipt
            print(f'WARNING: no suite receipt written: {e}')
    if flaky:
        print('flaky (failed in parallel, passed on rerun): ' + ', '.join(flaky))
    for sc, (name, _, text, dst) in still_non_q:
        lines = text.splitlines()
        bad = [l for l in lines if l.startswith(('expect FAIL', 'FAIL ', 'ERROR ', 'UNTIL', 'DIALOG_UNKNOWN'))]
        print(f'\nFAIL {name}: {lines[0]}\n' + '\n'.join('  ' + l for l in bad[:6]) + f'\n  report: {dst}')
    if still_non_q:   # a fail from a seeded Stage A older than the fork is no main regression
        try:
            import buildstamp
            stale_lines = buildstamp.seed_gap_lines([r[0] for _, r in still_non_q], lay=LAY)[0]
        except Exception as e:   # noqa: BLE001 - only a hint
            stale_lines = [f'(seed gap check failed: {e})']
        if stale_lines:
            print('\n' + '\n'.join(stale_lines) + f'\n  rebuild Stage A ({"build_ds2.py" if LAY is paths.DS2 else "build_game.py"} '
                  'ab --full) and rerun before calling it a regression (session.py gate does this itself)')
    return 1 if still_non_q else 0


def mirror_main_game(lay):
    """--prove's copy of main's built `lay` game, in build/prove-base/ (a DS_OUT for a harness run): main's big
    read-only game folders linked (junctions), override/ and the small files copied (the harness writes test BCS/STO
    into override/, GemRB its log into the game folder), main's GUI folder copied and its test cfg pointed at the
    copy. Remade when main's build stamp changes; never writes to main's build/."""
    import _winapi
    main_out, base = os.path.join(paths.MAIN, 'build'), os.path.join(paths.OUT, 'prove-base')

    def at(root, p):
        return os.path.join(root, os.path.relpath(p, paths.OUT))
    stamp_m, stamp_b = at(main_out, lay.stamp_b), at(base, lay.stamp_b)
    if not os.path.exists(stamp_m):
        raise SystemExit(f'--prove: main has no built {lay.name} game ({stamp_m})')
    if os.path.exists(stamp_b) and open(stamp_b, 'rb').read() == open(stamp_m, 'rb').read():
        return base
    bg = at(base, lay.game)
    if os.path.isdir(bg):
        for e in os.scandir(bg):
            if e.is_junction():
                os.rmdir(e.path)   # the link only, never main's folder behind it
        shutil.rmtree(bg)
    os.makedirs(bg)
    print(f'--prove: copying main\'s {lay.name} game to {bg} (once per main build)', flush=True)
    for e in os.scandir(at(main_out, lay.game)):
        dst = os.path.join(bg, e.name)
        if e.is_dir() and e.name.lower() != 'override':
            _winapi.CreateJunction(e.path, dst)
        elif e.is_dir():
            shutil.copytree(e.path, dst)
        elif e.name != 'GemRB.log':
            shutil.copy2(e.path, dst)
    shutil.rmtree(at(base, lay.gui), ignore_errors=True)
    shutil.copytree(at(main_out, lay.gui), at(base, lay.gui))
    cfg = open(at(main_out, lay.test_cfg), encoding='utf-8').read()
    with open(at(base, lay.test_cfg), 'w', encoding='utf-8') as f:
        f.write(re.sub(re.escape(main_out), lambda m: base, cfg, flags=re.I))
    shutil.copy2(stamp_m, stamp_b)   # last: a half-made copy is made again
    return base


def prove_driver(rev, base):
    """--prove's test driver for the run on main's game when the scenario says "proves_driver": this checkout's
    DSHarness*.py with the tested driver change taken out, in <base>/driver/. rev true: main's DSHarness*.py (the
    branch's change is not on main yet); rev a commit: that commit's own change to DSHarness*.py reversed on top
    of this checkout's (the change is already merged; other driver changes since stay)."""
    rel = 'gemrb/GUIScripts/darksun'
    own, drv = os.path.join(paths.SRC, 'GUIScripts', 'darksun'), os.path.join(base, 'driver')
    shutil.rmtree(drv, ignore_errors=True)
    os.makedirs(drv)
    take = os.path.join(paths.MAIN, *rel.split('/')) if rev is True else own
    for f in os.listdir(take):
        if f.startswith('DSHarness'):
            shutil.copy2(os.path.join(take, f), drv)
    if rev is True:
        return drv
    git = ['git', '-C', DSPORT]
    diff = subprocess.run(git + ['diff', '--binary', rev, rev + '^', '--', rel + '/DSHarness*.py'],
                          capture_output=True)   # bytes: text mode would write the patch back with CRLF
    if diff.returncode or not diff.stdout.strip():
        raise SystemExit(f'--prove: proves_driver {rev!r} changes no {rel}/DSHarness*.py '
                         f'({diff.stderr.decode(errors="replace").strip()})')
    # --directory: apply to the copies in drv (relative to the checkout; build/ is git-ignored)
    sub = os.path.relpath(drv, DSPORT).replace('\\', '/')
    r = subprocess.run(git + ['apply', f'-p{rel.count("/") + 2}', f'--directory={sub}', '-'],
                       input=diff.stdout, capture_output=True)
    if r.returncode:
        raise SystemExit(f'--prove: cannot take {rev}\'s driver change out of this checkout\'s driver '
                         f'(later edits overlap it):\n{r.stderr.decode(errors="replace").strip()}')
    return drv


def prove(arg, argv):
    """--prove <scenario>: run it on main's built game (the state before this branch; must FAIL) and on this
    checkout's build (must PASS); record both in build/prove.json, which session.py finish checks for every
    scenario the branch adds (receipt.check_proves). The failing lines on main's game must be the ones the
    scenario's "base_fails" names (receipt.check_base_fails). A scenario with "covers_existing": "<reason>" skips the
    first half. The run on main's game uses main's work/ sources and GUIScripts but this checkout's scenario,
    test files, harness.py and DSHarness.py; with "proves_driver" (a scenario of a DSHarness change) that run's
    DSHarness has the change taken out (prove_driver). The entry names the scenario, game, test driver, test files,
    sources and build it ran (receipt.prove_stale)."""
    import receipt
    sc = load_scenario(arg)
    path = arg if os.path.exists(arg) else os.path.join(DSPORT, 'tests', 'scenarios', sc['name'] + '.json')
    game = sc.get('game', 'ds2' if '--ds2' in argv else 'ds1')
    lay = {'ds1': paths.DS1, 'ds2': paths.DS2}[game]
    extra =['--ds2'] if game == 'ds2' else []

    def half(label, env, flags):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), path, *flags, *extra], env=env,
                           capture_output=True, text=True, errors='replace')
        lines = r.stdout.splitlines()
        res = {0: 'PASS', 1: 'FAIL'}.get(r.returncode, f'ERROR (exit {r.returncode})')
        failures = []
        if res == 'FAIL':
            failures, why = receipt.failure_lines(r.stdout, sc)
            if failures is None:   # exit 1 without a run of the scenario: no proof either way
                res, failures = f'ERROR ({why})', []
        head = next((l for l in lines if l.startswith('scenario ')), lines[0] if lines else '')
        where = next((l for l in reversed(lines) if l.startswith('(run archived')), '')
        print(f'{label:12} {res:5} {head}  {where}', flush=True)
        if res.startswith('ERROR'):
            print('\n'.join(lines[-15:]) + r.stderr[-2000:])
        for l in failures:
            print(f'             {l}')
        return res, failures
    failures, problems = [], []
    # prove-build-identity: what the entry is bound to, read before the runs and again after them
    def identity():
        return {'blob': subprocess.run(['git', 'hash-object', path], cwd=DSPORT, capture_output=True,
                                       text=True).stdout.strip(),
                'ids': receipt.prove_ids(receipt.worktree_tree()), 'build': receipt.build_id(game)}
    before, main_build = identity(), None
    if sc.get('covers_existing'):
        base = 'SKIP'
        print(f'main\'s game  SKIP  covers_existing: {sc["covers_existing"]}')
    else:
        out = mirror_main_game(lay)
        main_build = receipt.build_id(game, out)
        env = dict(os.environ, DS_OUT=out, DS_WORK=os.path.join(paths.MAIN, 'work'),
                   DS_PROVE_GUISRC=os.path.join(paths.MAIN, 'gemrb', 'GUIScripts', 'darksun'))
        if sc.get('proves_driver'):   # the scenario tests a test-driver change: take it out of the base run
            env['DS_PROVE_DRIVER'] = prove_driver(sc['proves_driver'], out)
            print(f'main\'s game  driver without {"this branch" if sc["proves_driver"] is True else sc["proves_driver"]}'
                  f'\'s DSHarness change ({env["DS_PROVE_DRIVER"]})', flush=True)
        base, failures = half('main\'s game', env, ['--stale-ok'])
        if base == 'FAIL':
            problems = receipt.check_base_fails(sc, failures)
        # the copy links main's big folders, so a rebuild of main during the run swaps them under it
        if receipt.build_id(game, os.path.join(paths.MAIN, 'build')) != main_build:
            print(f'prove: main\'s {game} game was rebuilt during the run (no entry written): run it again')
            return 2
    head, _ = half('this build', None, ['--clean'])
    main_head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=paths.MAIN, capture_output=True,
                               text=True).stdout.strip()
    if base.startswith('ERROR') or head.startswith('ERROR'):
        print('prove: a run did not complete (no entry written)')
        return 2
    after = identity()
    if after != before:
        changed = [k for k in before if before[k] != after[k]]
        print(f'prove: the scenario, sources, test files or build changed during the runs ({", ".join(changed)}; '
              f'no entry written): run it again')
        return 2
    receipt.write_prove(sc['name'], dict(before, game=game, base=base, head=head, main=main_head,
                                         main_build=main_build, failures=failures))
    for p in problems:
        print(f'prove: {p}')
    ok = base in ('FAIL', 'SKIP') and head == 'PASS' and not problems
    print(f'prove {sc["name"]}: ' + ('OK' if ok else 'NOT PROVEN') + f' (main\'s game {base}, this build {head}); '
          f'{receipt.prove_file()}')
    return 0 if ok else 1


def opt(argv, name, default):
    for i, a in enumerate(argv):
        if a == name and i + 1 < len(argv):
            return int(argv[i + 1])
        if a.startswith(name) and a[len(name):].lstrip('=').isdigit():
            return int(a[len(name):].lstrip('='))
    return default


def check_build(argv):
    """The build must match this checkout's sources: GUIScripts synced over an older game crash it (main-build-stale).
    A partial Stage A (partialstage.py) runs, but never for --gate: a receipt is for the full build."""
    import buildstamp
    gate = '--gate' in argv
    clean = any(a in argv for a in ('--gate', '--clean', '--all'))   # receipts, prove entries (prove), baselines
    s = buildstamp.stale(ignore_gui=True, lay=LAY, full=gate, clean=clean)
    tool = 'build_game.py' if LAY is paths.DS1 else f'build_{LAY.name}.py'
    part = buildstamp.partial_regions(LAY)
    if gate and part is not None:
        print(f'PARTIAL BUILD ({LAY.name}): {s["why"]}\n  rebuild: {paths.VENV} tools/{tool} ab --full'
              f'   (or: session.py gate <slug> --build)')
        return False
    if s and '--stale-ok' not in argv:
        print(f'STALE BUILD ({LAY.name}): {s["why"]}\n  rebuild: {paths.VENV} tools/{tool} {s["stage"]}'
              + (' --full' if gate and 'a' in s['stage'] else '') + '   (or pass --stale-ok to run anyway)')
        return False
    if part is not None:
        print(f'NOTE ({LAY.name}): partial Stage A, regions {", ".join(f"{r:02X}" for r in part)} only: a scenario '
              f'elsewhere fails, and what other regions add to these (creatures, cell doors) is the seed\'s '
              f'(cross_region.json): rerun a fail on a full build (tools/{tool} ab --full) before debugging it; '
              f'the gate builds the full one', flush=True)
    return True


def main(argv):
    global VIDEO
    for i, a in enumerate(argv):   # --video auto|hidden|dummy (or --video=...): taken out before the names are read
        if a == '--video' or a.startswith('--video='):
            v = a.split('=', 1)[1] if '=' in a else (argv[i + 1] if i + 1 < len(argv) else '')
            if v not in ('auto', 'hidden', 'dummy'):
                print(f'--video {v!r}: auto, hidden or dummy')
                return 2
            argv = argv[:i] + argv[i + (1 if '=' in a else 2):]
            VIDEO = os.environ['DS_HARNESS_VIDEO'] = v   # the env reaches child harness.py runs (--prove)
            break
    if '--ds2' in argv:
        use_layout(paths.DS2)
    if '--prove' in argv:
        names = [a for a in argv if not a.startswith('-')]
        return prove(names[0], argv) if names else (print(__doc__) or 2)
    windowed = '--windowed' in argv
    if '--gate' in argv:
        if not check_build(argv):
            return 2
        import receipt
        i = argv.index('--gate')
        slug = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith('-') else ''
        if not slug:
            br = subprocess.run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], cwd=DSPORT,
                                capture_output=True, text=True).stdout.strip()
            slug = br[len('task/'):] if br.startswith('task/') else ''
        names = receipt.gate_scenarios_worktree(slug, LAY.name, cwd=DSPORT)
        if not names:
            print(f'--gate {slug} ({LAY.name}): no scenarios to run')
            return 2
        print(f'--gate {slug} ({LAY.name}): {len(names)} scenario(s): {", ".join(names)}', flush=True)
        return run_all(names, opt(argv, '-j', 4), opt(argv, '--retry', 1), scope='gate', windowed=windowed)
    if '--all' in argv:
        if not check_build(argv):
            return 2
        vals = {a for i, a in enumerate(argv) if i and argv[i - 1] in ('-j', '--retry')}
        names = [a for a in argv if not a.startswith('-') and a not in vals]
        return run_all(names, opt(argv, '-j', 4), opt(argv, '--retry', 1), windowed=windowed)
    res = next((argv[i + 1] for i, a in enumerate(argv[:-1]) if a == '--res'), None)
    dm = opt(argv, '--debugmode', None)   # --debugmode N: these DebugMode bits for this one run
    vals = {argv[i + 1] for i, a in enumerate(argv[:-1]) if a in ('--res', '--debugmode')}
    args = [a for a in argv if not a.startswith('--') and a not in vals]
    if not args:
        print(__doc__); return 2
    manual = '--manual' in argv
    if (manual or '--foreground' in argv or '--keep-open' in argv) and not visible_allowed(
            '--manual/--foreground/--keep-open'):
        return 2
    sc = load_scenario(args[0])
    if sc.get('game', LAY.name) != LAY.name:   # the scenario names its game: DS2 even without --ds2
        use_layout({'ds1': paths.DS1, 'ds2': paths.DS2}[sc['game']])
    if not check_build(argv):
        return 2
    if (sc.get('runner') == 'lib' and not windowed and not manual and '--foreground' not in argv
            and '--keep-open' not in argv and '--record' not in argv and not res and dm is None):
        import lib_ticks
        _, ok, text, _ = lib_ticks.run_for_harness([sc], lay=LAY)[0]
        print(text)
        return 0 if ok else 1
    sc = prepare(sc)
    if res:   # --res WxH: run this scenario at another screen size
        w, h = res.lower().split('x')
        sc.setdefault('cfg', {}).update(Width=int(w), Height=int(h))
    if dm is not None:   # replaces the scenario's own "debugmode"
        sc['debugmode'] = dm
    if manual:   # DSHarness reads it from the run's scenario.json
        sc['manual'] = True
    if '--record' in argv:   # a scripted run that records like a manual one
        sc['record'] = True
    events, rc, secs = run(sc, manual or '--keep-open' in argv,
                           background='--foreground' not in argv and not manual)
    text, ok = report(sc, events, rc, secs, '--raw' in argv, '--log-all' in argv)
    dst = archive(CUR, sc['name'], text)
    print(text)
    print(f'(run archived to {dst})')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)   # redirected to a log: each line lands at once, so a watcher sees it
    sys.exit(main(sys.argv[1:]))
