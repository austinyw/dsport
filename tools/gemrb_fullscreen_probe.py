"""Press Ctrl+F in GemRB's bundled demo game and print the window's size, place and frame after each switch.

usage: gemrb_fullscreen_probe.py <install dir> [WxH] [trips] [--max] [--resize=WxH] [--startfull] [--cursor=X,Y] [--cursor-full=X,Y] [--fg]
  <install dir>  a gemrb-build\\<name>-install folder (tools/gemrb_build.py); its demo game is run, so this
                 also works for GemRB master builds, on which the Dark Sun port does not start yet.
  WxH            game size (default 800x600); trips: fullscreen->windowed round trips (default 3).
  --max          maximize the window first; --resize=WxH: resize the window (outer size) first;
  --startfull    start with Fullscreen=1 and leave it first; --fg: on the visible desktop (default: hidden).
  --cursor=X,Y   put the OS cursor on that game point first and also print, after each switch, where the
                 cursor is: in the client area and as a game point (GemRB letterboxes the game picture).
                 With --fg this moves the real mouse pointer.
  --cursor-full=X,Y  with --cursor: move the cursor to that game point after each switch to fullscreen
                 (a point outside the game size is in a black bar beside the picture).

Each line: the client area (screen x, y, width, height), the outer window rectangle, whether it is maximized,
the frame Windows reports for the window's style (AdjustWindowRectEx: left, top, right, bottom) and the real
frame. SDL sizes a window by the reported frame: where the two differ (a window skinner such as WindowBlinds),
SDL-made sizes and places are off by the difference. Scratch files go to build/fsprobe.
"""
import ctypes
import os
import subprocess
import sys
import threading
import time
from ctypes import wintypes as wt

import harness as H
from paths import CHECKOUT

BUILD = os.path.join(CHECKOUT, 'build')
user32 = ctypes.windll.user32


def state(h):
    r, o, w = wt.RECT(), wt.POINT(0, 0), wt.RECT()
    user32.GetClientRect(h, ctypes.byref(r))
    user32.ClientToScreen(h, ctypes.byref(o))
    user32.GetWindowRect(h, ctypes.byref(w))
    style = user32.GetWindowLongW(h, -16) & 0xFFFFFFFF
    a = wt.RECT(0, 0, 0, 0)
    user32.AdjustWindowRectEx(ctypes.byref(a), style, False, user32.GetWindowLongW(h, -20) & 0xFFFFFFFF)
    return ('client', (o.x, o.y, r.right, r.bottom), 'outer', (w.left, w.top, w.right - w.left, w.bottom - w.top),
            'max', bool(user32.IsZoomed(h)), 'reported frame', (-a.left, -a.top, a.right, a.bottom),
            'real frame', (o.x - w.left, o.y - w.top, w.right - o.x - r.right, w.bottom - o.y - r.bottom))


def on_desktop(desktop, fn):
    """fn() on a thread attached to `desktop` (None: this thread). The cursor belongs to a desktop."""
    if not desktop:
        return fn()
    out = []

    def run():
        user32.SetThreadDesktop(desktop)
        out.append(fn())
    t = threading.Thread(target=run)
    t.start()
    t.join()
    return out[0]


def picture(h, gw, gh):
    """(scale, x, y) of the letterboxed gw x gh game picture in the client area."""
    r = wt.RECT()
    user32.GetClientRect(h, ctypes.byref(r))
    s = min(r.right / gw, r.bottom / gh)
    return s, (r.right - gw * s) / 2, (r.bottom - gh * s) / 2


def set_cursor(h, gw, gh, gx, gy):
    """Put the OS cursor on game point (gx, gy) and tell the window (a posted move: SDL then has the mouse)."""
    s, ox, oy = picture(h, gw, gh)
    p = wt.POINT(round(ox + gx * s), round(oy + gy * s))
    lp = (p.y << 16) | (p.x & 0xFFFF)
    user32.ClientToScreen(h, ctypes.byref(p))
    ok = user32.SetCursorPos(p.x, p.y)
    user32.PostMessageW(h, 0x0200, 0, lp)
    return bool(ok)


def cursor(h, gw, gh):
    p = wt.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    user32.ScreenToClient(h, ctypes.byref(p))
    s, ox, oy = picture(h, gw, gh)
    return 'cursor client', (p.x, p.y), 'game', (round((p.x - ox) / s), round((p.y - oy) / s))


def ctrl_f(h):
    """Posted Ctrl+F (scan codes in lParam bits 16-23, as SDL reads them); works on the hidden desktop."""
    post = user32.PostMessageW
    post(h, 0x0100, 0x11, 1 | (0x1D << 16))                  # ctrl down
    time.sleep(0.05)
    post(h, 0x0100, 0x46, 1 | (0x21 << 16))                  # f down
    time.sleep(0.1)
    post(h, 0x0101, 0x46, 1 | (0x21 << 16) | (3 << 30))      # f up
    time.sleep(0.05)
    post(h, 0x0101, 0x11, 1 | (0x1D << 16) | (3 << 30))      # ctrl up
    time.sleep(1.2)


def main(argv):
    flags = [a for a in argv if a.startswith('--')]
    args = [a for a in argv if not a.startswith('--')]
    if not args or '--help' in flags:
        print(__doc__)
        return 2
    if '--fg' in flags and not H.visible_allowed('--fg'):
        return 2
    install = os.path.abspath(args[0])
    w, h = (args[1] if len(args) > 1 else '800x600').split('x')
    trips = int(args[2]) if len(args) > 2 else 3
    d = os.path.join(BUILD, 'fsprobe')
    os.makedirs(os.path.join(d, 'cache'), exist_ok=True)
    cfg = os.path.join(d, 'demo.cfg')
    with open(cfg, 'w', newline='\n') as f:
        f.write(f'GameType=demo\nGamePath={install}\\demo\nGemRBPath={install}\nPluginsPath={install}\\plugins\n'
                f'CachePath={d}\\cache\nSavePath={d}\nWidth={w}\nHeight={h}\nBpp=32\n'
                f'Fullscreen={int("--startfull" in flags)}\nSkipIntroVideos=1\nAudioDriver=none\n')
    cmd = [os.path.join(install, 'gemrb.exe'), '-q', '-c', cfg]
    with open(os.path.join(d, 'run.log'), 'w') as log:
        if '--fg' in flags:
            p, desktop = subprocess.Popen(cmd, cwd=install, stdout=log, stderr=subprocess.STDOUT), None
        else:
            p = H.HiddenProcess(cmd, install, log, 'dsfsprobe')
            desktop = p.desktop
        try:
            hwnd = None
            for _ in range(100):
                hwnd = H.find_window(p.pid, desktop)
                if hwnd or p.poll() is not None:
                    break
                time.sleep(0.2)
            if not hwnd:
                print('no window (exit code %s): see %s' % (p.poll(), os.path.join(d, 'run.log')))
                return 1
            time.sleep(4)   # the demo loads its area
            if '--max' in flags:
                user32.ShowWindow(hwnd, 3)
                time.sleep(1)
            for a in flags:
                if a.startswith('--resize='):
                    rw, rh = a[9:].split('x')
                    user32.SetWindowPos(hwnd, None, 0, 0, int(rw), int(rh), 0x0002 | 0x0004 | 0x0010)
                    time.sleep(1)
            gw, gh, spot, full_spot = int(w), int(h), None, None
            for a in flags:
                if a.startswith('--cursor='):
                    spot = [int(v) for v in a[9:].split(',')]
                if a.startswith('--cursor-full='):
                    full_spot = [int(v) for v in a[14:].split(',')]

            def show(tag):
                print(tag, *state(hwnd), *(on_desktop(desktop, lambda: cursor(hwnd, gw, gh)) if spot else ()))
            if spot and '--startfull' not in flags:
                print('cursor set:', on_desktop(desktop, lambda: set_cursor(hwnd, gw, gh, *spot)))
                time.sleep(0.5)
            show('start     ')
            if '--startfull' in flags:
                ctrl_f(hwnd)
                if spot:
                    print('cursor set:', on_desktop(desktop, lambda: set_cursor(hwnd, gw, gh, *spot)))
                    time.sleep(0.5)
                show('windowed 0')
            for i in range(trips):
                ctrl_f(hwnd)
                show(f'full {i + 1}    ')
                if spot and full_spot:
                    on_desktop(desktop, lambda: set_cursor(hwnd, gw, gh, *full_spot))
                    time.sleep(0.5)
                    show('  moved to')
                ctrl_f(hwnd)
                show(f'windowed {i + 1}')
            if p.poll() is not None:
                print('GemRB exited with code', p.poll())
                return 1
        finally:
            p.kill()
            if desktop:
                p.close()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
