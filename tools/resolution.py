"""Default play resolution: the desktop's aspect ratio at a moderate logical height.

GemRB has no GUI-only scale; in fullscreen SDL stretches the whole logical screen to the
desktop, so the logical height decides how big the interface looks (installer-resolution-default).
Height 1080 (user choice, resolution-default-user-check; or the desktop height when smaller), width = height x desktop aspect, rounded to
even and kept within 1024..5120 (the widths the widescreen/ultrawide scenarios cover).

Where the desktop size comes from: Windows GetSystemMetrics; macOS CGDisplayBounds below the notch, in points (GemRB
opens its window without SDL's high-DPI flag, so its fullscreen window is measured in points too); Linux
`xrandr --current` (X11, or XWayland). Not readable (no display, no xrandr) -> 1024x768.

`DS_RES=WxH` overrides the detection. `python tools/resolution.py` prints the pick;
`--selftest` checks the computation for common desktops.
"""
import os, re, subprocess, sys

HEIGHT = 1080
MIN_W, MAX_W = 1024, 5120
FALLBACK = (1024, 768)


def _windows_size():
    import ctypes
    u = ctypes.windll.user32
    u.SetProcessDPIAware()                     # else a scaled desktop reports its logical size
    return u.GetSystemMetrics(0), u.GetSystemMetrics(1)


def _macos_height(height):
    # The first NSScreen corresponds to CGMainDisplayID. visibleFrame would
    # also exclude the Dock and menu bar, which disappear in fullscreen.
    script = 'ObjC.import("AppKit"); $.NSScreen.screens.firstObject.safeAreaInsets.top'
    try:
        top = int(subprocess.check_output(
            ['/usr/bin/osascript', '-l', 'JavaScript', '-e', script],
            stderr=subprocess.DEVNULL, timeout=5))
    except (OSError, subprocess.SubprocessError, ValueError):
        return height  # older macOS or no readable inset
    # On the MacBook the inset is 38 points and fullscreen starts at y=39.
    return height - top - 1 if 0 < top < height - 1 else height


def _macos_size():
    import ctypes

    class CGRect(ctypes.Structure):
        _fields_ = [(f, ctypes.c_double) for f in ('x', 'y', 'w', 'h')]
    cg = ctypes.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
    cg.CGMainDisplayID.restype = ctypes.c_uint32
    cg.CGDisplayBounds.argtypes = [ctypes.c_uint32]
    cg.CGDisplayBounds.restype = CGRect
    r = cg.CGDisplayBounds(cg.CGMainDisplayID())     # an empty rectangle without a display
    return int(r.w), _macos_height(int(r.h))


def parse_xrandr(text):
    """(w, h) of the primary monitor in `xrandr --current` output, else of the first one that is on, else None.
    The geometry is the one after rotation."""
    on = re.findall(r'^\S+ connected (primary )?(\d+)x(\d+)\+\d+\+\d+', text, re.M)
    on.sort(key=lambda m: not m[0])            # stable: primary first, else xrandr's order
    return (int(on[0][1]), int(on[0][2])) if on else None


def _linux_size():
    out = subprocess.run(['xrandr', '--current'], capture_output=True, text=True, errors='replace', timeout=10)
    return parse_xrandr(out.stdout) if out.returncode == 0 else None


def desktop_size(platform=sys.platform):
    """Main display's size, or None when it cannot be read."""
    read = {'win32': _windows_size, 'darwin': _macos_size, 'linux': _linux_size}.get(platform)
    try:
        size = read and read()
    except (AttributeError, OSError, subprocess.SubprocessError):
        return None
    return size if size and min(size) > 0 else None


def pick(desktop):
    """(Width, Height) for the cfg from a desktop (w, h); None -> FALLBACK."""
    if not desktop:
        return FALLBACK
    dw, dh = desktop
    h = min(HEIGHT, dh)
    w = round(h * dw / dh / 2) * 2
    return max(MIN_W, min(MAX_W, w)), h


def default():
    """The cfg's (Width, Height): DS_RES=WxH if set, else picked from the desktop."""
    env = os.environ.get('DS_RES')
    if env:
        w, h = env.lower().split('x')
        return int(w), int(h)
    return pick(desktop_size())


XRANDR = '''Screen 0: minimum 320 x 200, current 4480 x 1440, maximum 16384 x 16384
HDMI-1 connected 1920x1080+0+0 (normal left inverted right x axis y axis) 510mm x 290mm
   1920x1080     60.00*+  50.00
DP-1 connected primary 2560x1440+1920+0 (normal left inverted right x axis y axis) 600mm x 340mm
   2560x1440     59.95*+
DP-2 disconnected (normal left inverted right x axis y axis)
DP-3 connected (normal left inverted right x axis y axis)
   1280x1024     60.02
'''


def desktop_with(size):
    """desktop_size() on Linux when the reader returns `size` or raises it."""
    global _linux_size
    real = _linux_size

    def fake():
        if isinstance(size, Exception):
            raise size
        return size
    _linux_size = fake
    try:
        return desktop_size('linux')
    finally:
        _linux_size = real


def selftest():
    from unittest.mock import patch

    def mac_pick(inset):
        with patch.object(subprocess, 'check_output', side_effect=[inset]):
            return pick((2056, _macos_height(1329)))

    checks = [
        (pick((1920, 1080)) == (1920, 1080), '1920x1080 -> 1920x1080'),
        (pick((2560, 1440)) == (1920, 1080), '2560x1440 -> 1920x1080'),
        (pick((5120, 1440)) == (3840, 1080), '5120x1440 -> 3840x1080'),
        (pick((3440, 1440)) == (2580, 1080), '3440x1440 -> 2580x1080'),
        (pick((1280, 720)) == (1280, 720), '1280x720 -> 1280x720'),
        (pick((1280, 1024)) == (1280, 1024), '5:4 1280x1024 -> 1280x1024'),
        (pick((15360, 1440)) == (5120, 1080), '96:9 -> 5120 cap'),
        (pick((1024, 600)) == (1024, 600), '1024x600 -> 1024x600 (min width)'),
        (pick(None) == FALLBACK, 'no desktop -> 1024x768'),
        (mac_pick(b'38\n') == (1722, 1080), 'MacBook below notch 2056x1290 -> 1722x1080'),
        (mac_pick(b'0\n') == (1670, 1080), 'no notch -> full desktop'),
        (mac_pick(b'undefined') == (1670, 1080), 'unreadable inset -> full desktop'),
        (mac_pick(subprocess.TimeoutExpired('osascript', 5)) == (1670, 1080), 'timeout -> full desktop'),
        (parse_xrandr(XRANDR) == (2560, 1440), 'xrandr: the primary monitor'),
        (parse_xrandr(XRANDR.replace(' primary', '')) == (1920, 1080), 'xrandr: no primary -> first one on'),
        (parse_xrandr('DP-3 connected (normal left)\n   1280x1024 60.02\n') is None, 'xrandr: every monitor off'),
        (parse_xrandr('') is None, 'xrandr: no output'),
        (desktop_with((2560, 1440)) == (2560, 1440), 'a readable desktop'),
        (desktop_with((0, 0)) is None, 'empty size -> None'),
        (desktop_with(FileNotFoundError('xrandr')) is None, 'no xrandr -> None'),
        (desktop_with(subprocess.TimeoutExpired('xrandr', 10)) is None, 'xrandr hangs -> None'),
        (desktop_size('freebsd14') is None, 'other platform -> None'),
    ]
    bad = [name for ok, name in checks if not ok]
    print('selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(checks)} checks)')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    print('desktop', desktop_size(), '-> %dx%d' % default())
