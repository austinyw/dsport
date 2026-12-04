"""Default play resolution: the desktop's aspect ratio at a moderate logical height.

GemRB has no GUI-only scale; in fullscreen SDL stretches the whole logical screen to the
desktop, so the logical height decides how big the interface looks (installer-resolution-default).
Height 1080 (user choice, resolution-default-user-check; or the desktop height when smaller), width = height x desktop aspect, rounded to
even and kept within 1024..5120 (the widths the widescreen/ultrawide scenarios cover).

`DS_RES=WxH` overrides the detection. `python tools/resolution.py` prints the pick;
`--selftest` checks the computation for common desktops.
"""
import os, sys

HEIGHT = 1080
MIN_W, MAX_W = 1024, 5120
FALLBACK = (1024, 768)


def desktop_size():
    """Primary desktop size in physical pixels, or None when it cannot be read."""
    if sys.platform != 'win32':
        return None
    try:
        import ctypes
        u = ctypes.windll.user32
        u.SetProcessDPIAware()                 # else a scaled desktop reports its logical size
        w, h = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        return (w, h) if w > 0 and h > 0 else None
    except (AttributeError, OSError):
        return None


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


def selftest():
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
    ]
    bad = [name for ok, name in checks if not ok]
    print('selftest:', 'FAIL ' + '; '.join(bad) if bad else f'ok ({len(checks)} checks)')
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    print('desktop', desktop_size(), '-> %dx%d' % default())
