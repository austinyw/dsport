"""Load a given SDL2.dll by ctypes, open a window on a hidden desktop, replay harness.py's
center_on_cursor + post_click by posted messages, and print SDL's mouse events and state (no GemRB needed).
Usage: python tools/sdl_hidden_probe.py <path to SDL2.dll> [HINT=value ...]   (log in build/sdlprobe_*.log)
Shows that GetCursorPos fails there (ERROR_ACCESS_DENIED), so SDL 2.0.22's WM_MOUSELEAVE motion comes from
an uninitialised POINT and lands on a clamped window edge ([Building GemRB from source], SDL2.dll)."""
import ctypes, ctypes.wintypes as wt, os, sys, time

if sys.argv[1:2] == ['child']:
    dll = sys.argv[2]
    os.add_dll_directory(os.path.dirname(dll))
    sdl = ctypes.CDLL(dll)
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    user32.FindWindowW.restype = wt.HWND
    for h in sys.argv[3:]:
        k, v = h.split('=')
        sdl.SDL_SetHint(k.encode(), v.encode())
    sdl.SDL_CreateWindow.restype = ctypes.c_void_p
    print('init', sdl.SDL_Init(0x20))
    win = sdl.SDL_CreateWindow(b'sdlprobe', 100, 100, 640, 480, 0x4)
    ev = (ctypes.c_uint8 * 64)()

    def pump(tag, secs=0.15):
        end = time.time() + secs
        while time.time() < end:
            while sdl.SDL_PollEvent(ev):
                t = int.from_bytes(bytes(ev[0:4]), 'little')
                i = lambda o: int.from_bytes(bytes(ev[o:o + 4]), 'little', signed=True)
                if t == 0x400:
                    print(tag, 'motion', i(20), i(24))
                elif t in (0x401, 0x402):
                    print(tag, 'down' if t == 0x401 else 'up', ev[16], i(20), i(24))
                elif t == 0x200:
                    print(tag, 'winevent', ev[12])
            time.sleep(0.01)
        x, y = ctypes.c_int(), ctypes.c_int()
        sdl.SDL_GetMouseState(ctypes.byref(x), ctypes.byref(y))
        p = wt.POINT(12345, 678)
        ok = user32.GetCursorPos(ctypes.byref(p))
        err = ctypes.get_last_error()
        sdl.SDL_GetKeyboardFocus.restype = ctypes.c_void_p
        sdl.SDL_GetMouseFocus.restype = ctypes.c_void_p
        print(tag, 'state', x.value, y.value, 'cursor', p.x, p.y, 'ok', ok, 'err', err,
              'kbdfocus', sdl.SDL_GetKeyboardFocus() == win, 'mousefocus', sdl.SDL_GetMouseFocus() == win,
              'capture', bool(sdl.SDL_GetWindowFlags(ctypes.c_void_p(win)) & 0x4000),
              'fg', user32.GetForegroundWindow() == user32.FindWindowW(None, 'sdlprobe'))

    pump('start', 0.5)
    hwnd = user32.FindWindowW(None, 'sdlprobe')
    r, o, w = wt.RECT(), wt.POINT(0, 0), wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    user32.ClientToScreen(hwnd, ctypes.byref(o))
    user32.GetWindowRect(hwnd, ctypes.byref(w))
    x, y = r.right // 2, r.bottom // 2
    dx, dy = -(o.x + x), -(o.y + y)
    user32.SetWindowPos(hwnd, None, w.left + dx, w.top + dy, 0, 0, 0x0001 | 0x0004 | 0x0010)
    o = wt.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(o))
    print('client origin now', o.x, o.y, 'centre', x, y)
    pump('moved')
    lp = (y << 16) | x
    user32.PostMessageW(hwnd, 0x0200, 0, lp)
    pump('move1', 0.3)
    user32.PostMessageW(hwnd, 0x0200, 0, lp)
    user32.PostMessageW(hwnd, 0x0201, 1, lp)
    pump('down', 0.1)
    user32.PostMessageW(hwnd, 0x0202, 0, lp)
    pump('up', 0.3)
    sys.stdout.flush()
    os._exit(0)
else:
    sys.path.insert(0, 'tools')
    import harness
    dll, hints = sys.argv[1], sys.argv[2:]
    os.makedirs('build', exist_ok=True)
    logp = 'build/sdlprobe_%s.log' % os.path.basename(dll).replace('.', '_')
    with open(logp, 'w') as log:
        p = harness.HiddenProcess([sys.executable, '-u', os.path.abspath(__file__), 'child', dll] + hints,
                                  os.getcwd(), log, 'sdlprobe')
        for _ in range(100):
            if p.poll() is not None:
                break
            time.sleep(0.1)
        else:
            p.kill()
    print(open(logp).read())
