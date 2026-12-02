"""visible_watch.py <seconds>: poll the VISIBLE desktop every 10 ms for anything a hidden GemRB run could leak
onto it: windows owned by gemrb.exe, any top-level window that becomes visible, foreground changes, display-mode
changes. Prints each change once. Run it in the background during a suspect run (task harness-window-flash).
Foreground changes and new windows from the user's own apps show up too; look at the process names."""
import ctypes, sys, time
sys.stdout.reconfigure(encoding='utf-8')
import ctypes.wintypes as wt

u, k = ctypes.windll.user32, ctypes.windll.kernel32
k.OpenProcess.restype = wt.HANDLE
k.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
k.CloseHandle.argtypes = [wt.HANDLE]
names = {}


def pname(pid):
    if pid not in names:
        h = k.OpenProcess(0x1000, False, pid)
        n = '?'
        if h:
            b, s = ctypes.create_unicode_buffer(520), wt.DWORD(520)
            if k.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(s)):
                n = b.value.rsplit('\\', 1)[-1].lower()
            k.CloseHandle(h)
        names[pid] = n
    return names[pid]


def title(h):
    b = ctypes.create_unicode_buffer(200)
    u.GetWindowTextW(h, b, 200)
    return b.value


class DM(ctypes.Structure):
    _fields_ = [('n', wt.WCHAR * 32), ('a', wt.WORD * 4), ('f', wt.DWORD), ('pad', ctypes.c_byte * 26),
                ('n2', wt.WCHAR * 32), ('lp', wt.WORD), ('bpp', wt.DWORD), ('w', wt.DWORD), ('h', wt.DWORD),
                ('fl', wt.DWORD), ('hz', wt.DWORD), ('rest', ctypes.c_byte * 64)]


def mode():
    d = DM()
    d.a[2] = ctypes.sizeof(DM)
    u.EnumDisplaySettingsW(None, -1, ctypes.byref(d))
    return d.w, d.h, d.hz


def gemrb_windows():
    out = {}

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        p = wt.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if pname(p.value) == 'gemrb.exe' or (u.IsWindowVisible(h) and h not in base):
            r = wt.RECT()
            u.GetWindowRect(h, ctypes.byref(r))
            out[h] = (pname(p.value), bool(u.IsWindowVisible(h)), (r.left, r.top, r.right, r.bottom), title(h))
        return True
    u.EnumWindows(cb, 0)
    return out


base = set()
base = set(gemrb_windows())   # windows visible at start are not reported
t0, end = time.time(), time.time() + float(sys.argv[1])
last_w, last_fg, last_m = {}, None, None
while time.time() < end:
    w = gemrb_windows()
    if w != last_w:
        print('%7.2f gemrb/new windows on visible desktop: %s' % (time.time() - t0, w), flush=True)
        last_w = w
    fg = u.GetForegroundWindow()
    if fg != last_fg:
        p = wt.DWORD()
        u.GetWindowThreadProcessId(fg, ctypes.byref(p))
        print('%7.2f foreground -> %s %r' % (time.time() - t0, pname(p.value), title(fg)[:50]), flush=True)
        last_fg = fg
    m = mode()
    if m != last_m:
        print('%7.2f display mode %s' % (time.time() - t0, m), flush=True)
        last_m = m
    time.sleep(0.01)
print('watch done')
