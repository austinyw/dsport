r"""Find the player's GemRB, or fetch GemRB's official release when none is new enough (installer-fetch-gemrb).

The port never ships a GemRB of its own (.okf/decisions/port-decisions.md, "GemRB version"): the player runs a
GemRB release, at least MIN_GEMRB. install.py asks find() for one; without one it downloads the release asset
for this platform from GemRB's SourceForge release folder (GemRB's GitHub releases carry no binaries), checks
its pinned name, size and SHA-256, and unpacks it, unchanged, into paths.user_data_dir()/gemrb/<version>.
No GemRB folder is ever written to.

  gemrb_fetch.py [--find] [--fetch] [--archive FILE] [--dest DIR]   (by hand; install.py calls the functions)
  gemrb_fetch.py --selftest

--archive takes an already downloaded release file instead of the network (it must match the pinned hash).
Linux has no fetch: GemRB's AppImage is a single file without the data folders the build reads, so the
installer asks for the distribution's gemrb package (or --gemrb) instead.
"""
import argparse, glob, hashlib, os, platform, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request, \
    zipfile

import paths

MIN_GEMRB = (0, 9, 5)      # the oldest release the port runs on; raise it as upstream fixes are released
RELEASE = '0.9.5'          # the release fetched when the player has none (newest one listed in ASSETS)
SF = 'https://downloads.sourceforge.net/project/gemrb/Releases/{ver}/{name}'
RELEASE_PAGE = 'https://sourceforge.net/projects/gemrb/files/Releases/{ver}/'
# per release and platform: (asset name, size, SHA-256); SourceForge's MD5s matched these downloads (2026-12-10)
ASSETS = {
    '0.9.5': {
        'windows': ('gemrb-win32-v0.9.5.zip', 34082506,
                    '356e210a5b13d81ec0c16da5081c42f9949b8bf7d46d19cf532750b4042e1243'),
        'macos-x86_64': ('gemrb-macos-v0.9.5.tar.bz2', 14142069,
                         '22b060e01bb4e2259cba57e8b96d1ae59383539fa66bfb32fb8368c3080d449a'),
        'macos-arm64': ('gemrb-macos-arm64-v0.9.5.zip', 18317327,
                        '4e3368b2e31cbd551faeb775d91c304db48f184b10492ef767623c3c8cf7cab2'),
    },
}
VERSION_RE = re.compile(rb'GemRB core version v(\d+)\.(\d+)\.(\d+)([0-9A-Za-z.+-]*)')   # Interface.cpp's log line


def platform_key():
    if os.name == 'nt':
        return 'windows'
    if sys.platform == 'darwin':
        return 'macos-arm64' if platform.machine().lower() in ('arm64', 'aarch64') else 'macos-x86_64'
    return 'linux'


def fetched_root(version=RELEASE):
    return os.path.join(paths.user_data_dir(), 'gemrb', version)


def version_text(v):
    return '.'.join(map(str, v[:3])) + (v[3] if len(v) > 3 else '')


def version_of(root):
    """(major, minor, patch, suffix) of the GemRB at root, or None. GemRB has no --version option; its core
    library (gemrb_core.dll, libgemrb_core.so / .dylib, or the binary when linked static) holds the literal
    'GemRB core version v<VERSION_GEMRB>' (master reads '0.9.5-git': newer than 0.9.5, compared as 0.9.5)."""
    if not os.path.isdir(root):
        return None
    binary, _plugins, _data = paths.gemrb_layout(root)
    bindir = os.path.dirname(binary)
    cands = []
    for d in (bindir, os.path.join(os.path.dirname(bindir), 'Frameworks'),       # Windows zip / macOS bundle
              *[os.path.join(root, lib, sub) for lib in ('lib64', 'lib', 'lib32') for sub in ('', 'gemrb')]):
        cands += sorted(glob.glob(os.path.join(d, '*gemrb_core*')))
    for f in cands + [binary]:
        if not os.path.isfile(f):
            continue
        with open(f, 'rb') as fh:
            m = VERSION_RE.search(fh.read())
        if m:
            return int(m[1]), int(m[2]), int(m[3]), m[4].decode('ascii', 'replace')
    return None


def candidates():
    """Folders that may hold a GemRB install, most specific first: earlier fetches, then the usual places."""
    out = sorted(glob.glob(os.path.join(paths.user_data_dir(), 'gemrb', '*')), reverse=True)
    home = os.path.expanduser('~')
    if os.name == 'nt':
        bases = [os.environ.get(k) for k in ('ProgramFiles', 'ProgramFiles(x86)', 'ProgramW6432')]
        bases += [os.path.join(os.environ.get('LOCALAPPDATA') or '', 'Programs')]
        bases += [os.path.join(home, d) for d in ('', 'Downloads', 'Desktop', 'Documents', 'Games')]
        for b in filter(None, bases):
            for d in sorted(glob.glob(os.path.join(b, '[Gg][Ee][Mm][Rr][Bb]*'))):
                out += [d] + sorted(glob.glob(os.path.join(d, 'gemrb*')))   # the zip's own top folder below
    elif sys.platform == 'darwin':
        out += ['/Applications/gemrb.app', '/Applications/GemRB.app', os.path.join(home, 'Applications', 'gemrb.app'),
                os.path.join(home, 'Applications', 'GemRB.app')]
    else:
        exe = shutil.which('gemrb')
        if exe:
            out.append(os.path.dirname(os.path.dirname(os.path.realpath(exe))))
        out += ['/usr/local', '/usr', '/opt/gemrb']
    seen, res = set(), []
    for d in out:
        k = os.path.normcase(os.path.abspath(d))
        if k not in seen and os.path.isdir(d):
            seen.add(k)
            res.append(d)
    return res


def find(verbose=True):
    """(root, version) of the first candidate GemRB at least MIN_GEMRB; (None, older) when only older ones
    exist, older being a list of (root, version) for the message."""
    older = []
    for d in candidates():
        binary = paths.gemrb_layout(d)[0]
        if not os.path.isfile(binary):
            continue
        v = version_of(d)
        if v and v[:3] >= MIN_GEMRB:
            if verbose:
                print(f'gemrb: found {version_text(v)} in {d}')
            return d, v
        older.append((d, v))
    return None, older


def _sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def manual_hint(version=RELEASE):
    return (f'get GemRB {version_text(MIN_GEMRB)} or newer from {RELEASE_PAGE.format(ver=version)} (or your '
            f'system\'s gemrb package), unpack it and run the installer again with --gemrb <its folder>')


def fetch(version=RELEASE, archive=None, dest=None):
    """Download (or take `archive`), verify and unpack the official release for this platform; returns its root.
    Exits with a clear message when there is no asset for this platform, the download fails or the file differs."""
    key = platform_key()
    asset = ASSETS.get(version, {}).get(key)
    if not asset:
        sys.exit(f'gemrb: no GemRB {version} release this installer can unpack for {key}; ' + manual_hint(version))
    name, size, want = asset
    dest = dest or fetched_root(version)
    url = SF.format(ver=version, name=name)
    parent = os.path.dirname(dest)
    os.makedirs(parent, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        f = os.path.join(tmp, name)
        if archive:
            print(f'gemrb: using {archive} (GemRB {version}, {name})')
            shutil.copyfile(archive, f)
        else:
            print(f'gemrb: downloading the official GemRB {version} release, {name} ({size / 1e6:.0f} MB), '
                  f'from {url}')
            try:
                with urllib.request.urlopen(url, timeout=60) as r, open(f, 'wb') as out:
                    shutil.copyfileobj(r, out)
            except (urllib.error.URLError, OSError) as e:
                sys.exit(f'gemrb: download failed ({e}); ' + manual_hint(version))
        got_size, got = os.path.getsize(f), _sha256(f)
        if (got_size, got) != (size, want):
            sys.exit(f'gemrb: {name} is {got_size} bytes, SHA-256 {got}, not the pinned {size} bytes, {want}: '
                     f'refused. ' + manual_hint(version))
        unpacked = os.path.join(tmp, 'unpacked')
        _unpack(f, unpacked)
        root = _release_root(unpacked)
        if os.path.exists(dest):         # replace only our own earlier fetch, never another GemRB install
            ours = os.path.normcase(os.path.abspath(os.path.join(paths.user_data_dir(), 'gemrb')))
            if os.path.normcase(os.path.dirname(os.path.abspath(dest))) != ours:
                sys.exit(f'gemrb: {dest} exists; pick an empty folder')
            shutil.rmtree(dest)
        shutil.move(root, dest)
    v = version_of(dest)
    if not v:
        sys.exit(f'gemrb: unpacked {name} to {dest}, but found no GemRB version in it')
    print(f'gemrb: GemRB {version_text(v)} -> {dest}')
    return dest


def _unpack(f, out):
    os.makedirs(out)
    if sys.platform == 'darwin':           # keep the bundle's symlinks and exec bits (zipfile drops them)
        cmd = ['ditto', '-x', '-k', f, out] if f.endswith('.zip') else ['tar', '-xjf', f, '-C', out]
        subprocess.run(cmd, check=True)
    elif f.endswith('.zip'):
        with zipfile.ZipFile(f) as z:
            for n in z.namelist():         # refuse paths leaving the folder
                p = os.path.normpath(os.path.join(out, n))
                if not p.startswith(os.path.normpath(out) + os.sep) and p != os.path.normpath(out):
                    sys.exit(f'gemrb: {os.path.basename(f)}: unsafe path {n}')
            z.extractall(out)
    else:
        import tarfile
        with tarfile.open(f) as t:
            t.extractall(out, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))


def _release_root(unpacked):
    """The release's own folder inside the unpacked archive: the one holding gemrb.exe (the Windows zip's
    gemrb-win32-<commit>/) or the .app bundle (macOS: GemRB.app/ or Applications/gemrb.app/)."""
    for dirpath, dirs, files in os.walk(unpacked):
        if 'gemrb.exe' in (f.lower() for f in files):
            return dirpath
        app = next((d for d in dirs if d.lower().endswith('.app')), None)
        if app:
            return os.path.join(dirpath, app)
    sys.exit('gemrb: no gemrb.exe or .app in the release archive')


def ensure(gemrb=None, allow_fetch=True, archive=None):
    """The GemRB root install.py builds for: --gemrb if given (it must be at least MIN_GEMRB), else a found
    one, else the official release fetched into the per-user folder."""
    need = version_text(MIN_GEMRB)
    if gemrb:
        v = version_of(gemrb)
        if v and v[:3] < MIN_GEMRB:
            sys.exit(f'--gemrb {gemrb}: GemRB {version_text(v)}; this port needs GemRB {need} or newer. '
                     + manual_hint())
        print(f'gemrb: --gemrb {gemrb}: ' + (f'GemRB {version_text(v)}' if v else 'version not found'))
        return gemrb
    root, older = find()
    if root:
        return root
    for d, v in older:
        print(f'gemrb: {d} has GemRB {version_text(v) if v else "of unknown version"}; this port needs {need} '
              f'or newer')
    if not older:
        print(f'gemrb: no GemRB {need} or newer found')
    if not allow_fetch:
        sys.exit('gemrb: --no-fetch: ' + manual_hint())
    return fetch(archive=archive)


def selftest():
    """Offline checks: version parsing, the pinned table, the zip path guard, a fake install found by find()."""
    assert VERSION_RE.search(b'xx GemRB core version v0.9.5 loading ...').groups()[:3] == (b'0', b'9', b'5')
    assert VERSION_RE.search(b'GemRB core version v0.9.5-git loading')[4] == b'-git'
    assert RELEASE in ASSETS and all(len(h) == 64 and s > 0 for n, s, h in ASSETS[RELEASE].values())
    assert tuple(map(int, RELEASE.split('.'))) >= MIN_GEMRB
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['DS_USER_DIR'] = tmp
        try:
            for ver, ok in (('0.9.4', False), ('0.9.5', True)):
                root = os.path.join(tmp, 'gemrb', ver)
                os.makedirs(os.path.join(root, 'GUIScripts'))
                binary = paths.gemrb_layout(root)[0]
                with open(binary, 'wb') as f:
                    f.write(b'MZ')
                with open(os.path.join(os.path.dirname(binary), 'gemrb_core.dll' if os.name == 'nt'
                                       else 'libgemrb_core.so'), 'wb') as f:
                    f.write(b'\0GemRB core version v' + ver.encode() + b' loading ...\0')
                assert version_of(root)[:3] == tuple(map(int, ver.split('.')))
            root, v = find(verbose=False)
            assert root and root.endswith('0.9.5') and v[:3] == (0, 9, 5), (root, v)
            z = os.path.join(tmp, 'evil.zip')
            with zipfile.ZipFile(z, 'w') as zf:
                zf.writestr('../evil.txt', 'x')
            try:
                _unpack(z, os.path.join(tmp, 'u'))
                raise AssertionError('unsafe zip path accepted')
            except SystemExit:
                pass
        finally:
            del os.environ['DS_USER_DIR']
    print('gemrb_fetch selftest: ok')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--find', action='store_true', help='only report the GemRB found')
    ap.add_argument('--fetch', action='store_true', help='fetch the release even if one is found')
    ap.add_argument('--archive', help='a downloaded release file to use instead of the network')
    ap.add_argument('--dest', help='unpack here instead of the per-user folder')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
    elif a.fetch:
        fetch(archive=a.archive, dest=a.dest)
    elif a.find:
        root, older = find()
        if not root:
            print('gemrb: none found' + ''.join(f'\n  older: {d} ({version_text(v) if v else "?"})' for d, v in older))
            return 1
    else:
        print(ensure(archive=a.archive))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
