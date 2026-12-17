r"""Find the player's GemRB, or fetch GemRB's official release when none is new enough (installer-fetch-gemrb).

The port never ships a GemRB of its own (.okf/decisions/port-decisions.md, "GemRB version"): the player runs a
GemRB release, at least MIN_GEMRB, or a newer source build (new_enough). install.py asks find() for one; without
one it downloads the RELEASE asset for this platform from GemRB's SourceForge release folder (GemRB's GitHub
releases carry no binaries), checks its pinned name, size and SHA-256, and unpacks it, unchanged, into
paths.user_data_dir()/gemrb/<version>. While RELEASE is None (no release is new enough yet: 0.9.6 is not out)
nothing is fetched and the installer says to pass --gemrb <folder>. No GemRB folder is ever written to.
When 0.9.6 is out: set RELEASE and add its ASSETS row (name, size, SHA-256 of each download).

  gemrb_fetch.py [--find] [--fetch] [--archive FILE] [--dest DIR]   (by hand; install.py calls the functions)
  gemrb_fetch.py --selftest

--archive takes an already downloaded release file instead of the network (it must match the pinned hash).
On Linux (x86_64) the fetched release is the AppImage, unpacked with its own --appimage-extract (it needs the
host's libasound.so.2 and libjack.so.0, which a desktop has). find() looks at PATH's gemrb (bin/ or Debian's games/), /usr/local, /usr, /opt/gemrb, and a
GemRB AppImage the player has (~/Applications, ~/Downloads, ...): that one is unpacked with its own
--appimage-extract into paths.user_data_dir()/gemrb/<its name> (the AppImage itself mounts at a random
/tmp/.mount_* path, so a cfg cannot point at its data). Debian and Ubuntu's gemrb package lacks the demo
data the build reads (stripped for its license): reported, not used. An installed Flatpak (org.gemrb.gemrb)
comes last: the build reads its files/ tree on the host, the cfg names them as the sandbox sees them (/app/...),
and install.py prints `flatpak run --filesystem=<out> --command=gemrb org.gemrb.gemrb -c <cfg>` to start it.
"""
import argparse, glob, hashlib, os, platform, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request, \
    zipfile

import paths

MIN_GEMRB = (0, 9, 6)      # the oldest release the port runs on; raise it as upstream fixes are released
LAST_OLD = (0, 9, 5)       # the release before it: a source build still called this can be new enough (new_enough)
RELEASE = None             # the release fetched when the player has none (a key of ASSETS); None: fetch nothing
SF = 'https://downloads.sourceforge.net/project/gemrb/Releases/{ver}/{name}'
RELEASE_PAGE = 'https://sourceforge.net/projects/gemrb/files/Releases/'
# {release: {platform_key(): (asset name, size, SHA-256)}}, platforms 'windows' (zip), 'macos-x86_64' (tar.bz2),
# 'macos-arm64' (zip), 'linux' (the x86_64 AppImage). Empty until 0.9.6 is on SourceForge: never list a release
# below MIN_GEMRB (installer-test-gemrb-ship, user 2026-12-12: an install on 0.9.5 tests bugs already fixed).
ASSETS = {}
SOURCE_STAMP = 'SOURCE.txt'    # written by gemrb_build.py into its installs: the source commit on the first line
VERSION_RE = re.compile(rb'GemRB core version v(\d+)\.(\d+)\.(\d+)([0-9A-Za-z.+-]*)')   # Interface.cpp's log line


def platform_key():
    if os.name == 'nt':
        return 'windows'
    if sys.platform == 'darwin':
        return 'macos-arm64' if platform.machine().lower() in ('arm64', 'aarch64') else 'macos-x86_64'
    return 'linux'


def fetched_root(version):
    return os.path.join(paths.user_data_dir(), 'gemrb', version)


def source_commit(root):
    """The commit a gemrb_build.py install was built from (its SOURCE.txt), or None (a release has no such file)."""
    try:
        with open(os.path.join(root, SOURCE_STAMP), encoding='ascii', errors='replace') as f:
            m = re.match(r'([0-9a-f]{40})(-dirty)?\s*$', f.readline())
    except OSError:
        return None
    return m and m[1]


def new_enough(root, v):
    """Whether the GemRB at root, of version v (version_of), can run the port: MIN_GEMRB or newer, or a source
    build newer than the LAST_OLD release but still carrying its number: upstream master ('0.9.5-git') or our
    ship build (plain '0.9.5' plus the upstream fixes, told from the release by its SOURCE.txt)."""
    if not v:
        return False
    return v[:3] >= MIN_GEMRB or v[:3] == LAST_OLD and (v[3].startswith('-git') or bool(source_commit(root)))


def describe(root, v):
    """'0.9.6', or '0.9.5, source build 5a5b6d48d' for a stamped one; 'of unknown version' without v."""
    c = source_commit(root)
    return (version_text(v) if v else 'of unknown version') + (f', source build {c[:9]}' if c else '')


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
    for f in cands + [binary, os.path.join(root, 'usr', 'bin', 'gemrb')]:      # the last: an AppImage's static binary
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
        out += sorted(glob.glob(os.path.join('/opt', '[Gg][Ee][Mm][Rr][Bb]*')))
    seen, res = set(), []
    for d in out:
        k = os.path.normcase(os.path.abspath(d))
        if k not in seen and os.path.isdir(d):
            seen.add(k)
            res.append(d)
    return res


DEMO_NEEDS = (os.path.join('GUIScripts', 'demo'), os.path.join('demo', 'dialog.tlk'))   # see install.GEMRB_DATA_NEEDS


def lacks(root):
    """The first demo data part the build reads that root's data folder lacks (Debian's package strips them), or
    None."""
    data = paths.gemrb_layout(root)[2]
    return next((n for n in DEMO_NEEDS if not os.path.exists(os.path.join(data, n))), None)


def appimages():
    """GemRB AppImage files in the usual places a Linux player keeps them, newest name first."""
    home = os.path.expanduser('~')
    out = []
    for d in ('Applications', 'Downloads', 'Desktop', 'bin', os.path.join('.local', 'bin'), ''):
        out += sorted(glob.glob(os.path.join(home, d, '[Gg][Ee][Mm][Rr][Bb]*.[Aa]pp[Ii]mage')), reverse=True)
    return out


def extract_appimage(image):
    """Unpack a GemRB AppImage with its own --appimage-extract into the per-user folder (once): the tree root
    holding AppRun and usr/, or None when it cannot be unpacked."""
    dest = os.path.join(paths.user_data_dir(), 'gemrb', os.path.splitext(os.path.basename(image))[0])
    if os.path.isfile(os.path.join(dest, 'AppRun')):
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.path.dirname(dest)) as tmp:
        tree, err = _appimage_tree(image, tmp)
        if not tree:
            print(f'gemrb: {err}')
            return None
        shutil.rmtree(dest, ignore_errors=True)
        os.replace(tree, dest)
    print(f'gemrb: unpacked {image} into {dest}')
    return dest


def _appimage_tree(image, tmp):
    """Run the AppImage's own --appimage-extract in tmp: (its squashfs-root holding AppRun, None) or (None, why)."""
    try:
        subprocess.run([os.path.abspath(image), '--appimage-extract'], cwd=tmp, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
    except (OSError, subprocess.SubprocessError) as e:
        return None, f'could not unpack {image}: {e}'
    tree = os.path.join(tmp, 'squashfs-root')
    if not os.path.isfile(os.path.join(tree, 'AppRun')):
        return None, f'{image} unpacked without an AppRun; not a GemRB AppImage'
    return tree, None


def flatpaks():
    """The files/ tree of each installed GemRB Flatpak (app-id org.gemrb.gemrb, user then system install)."""
    bases = [os.path.join(os.environ.get('XDG_DATA_HOME') or os.path.expanduser(os.path.join('~', '.local', 'share')),
                          'flatpak'), '/var/lib/flatpak']
    out = []
    for b in bases:
        out += glob.glob(os.path.join(b, 'app', 'org.gemrb.[Gg]em[Rr][Bb]', 'current', 'active', 'files'))
    return [d for d in out if os.path.isdir(d)]


def _check(d, verbose, older):
    """(root, version) when d holds a usable GemRB at least MIN_GEMRB, else None (d noted in older)."""
    binary = paths.gemrb_layout(d)[0]
    if not os.path.isfile(binary):
        return None
    v = version_of(d)
    if not new_enough(d, v):
        older.append((d, v, None))
        return None
    missing = lacks(d)
    if missing:
        older.append((d, v, f'its data lacks {missing} (Debian and Ubuntu strip GemRB\'s demo data)'))
        return None
    if verbose:
        print(f'gemrb: found {describe(d, v)} in {d}')
    return d, v


def find(verbose=True):
    """(root, version) of the first candidate GemRB at least MIN_GEMRB with the demo data; (None, older)
    otherwise, older being a list of (root, version, reason or None for too old) for the message. On Linux an
    AppImage found in the player's folders is unpacked (once) and checked after the installed ones."""
    older = []
    for d in candidates():
        hit = _check(d, verbose, older)
        if hit:
            return hit
    if platform_key() == 'linux':
        for image in appimages():
            d = extract_appimage(image)
            hit = d and _check(d, verbose, older)
            if hit:
                return hit
        for d in flatpaks():     # last: the cfg names its files as /app/..., the game runs through `flatpak run`
            hit = _check(d, verbose, older)
            if hit:
                return hit
    return None, older


def _sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def manual_hint():
    need = version_text(MIN_GEMRB)
    if platform_key() == 'linux':
        return (f'get GemRB {need} or newer from {RELEASE_PAGE}: put its AppImage in ~/Applications and run the '
                f'installer again (it unpacks it), or unpack it yourself (--appimage-extract) and pass '
                f'--gemrb "<the squashfs-root folder>". A build of GemRB\'s current source works too')
    return (f'get GemRB {need} or newer from {RELEASE_PAGE} (or your system\'s gemrb package), unpack it and run '
            f'the installer again with --gemrb "<its folder>". A build of GemRB\'s current source works too')


# Host libraries the official Linux AppImage links but does not carry (seen 2026-12-11 in bare WSL Ubuntu:
# AppRun died with "error while loading shared libraries: libjack.so.0"), with the package holding each per
# distribution family. Any other missing library is named with no package.
HOST_LIB_PACKAGES = {
    'libasound.so.2': (('Debian/Ubuntu', 'libasound2t64 (before Ubuntu 24.04 / Debian 13: libasound2)'),
                       ('Fedora', 'alsa-lib'), ('Arch', 'alsa-lib')),
    'libjack.so.0': (('Debian/Ubuntu', 'libjack-jackd2-0 (or pipewire-jack)'),
                     ('Fedora', 'jack-audio-connection-kit or pipewire-jack-audio-connection-kit-libs'),
                     ('Arch', 'jack2 or pipewire-jack')),
}


def missing_host_libs(root):
    """Linux only: the shared libraries GemRB's binary under root needs that the host lacks (`ldd`'s
    `=> not found` lines, LD_LIBRARY_PATH honoured), sorted; [] elsewhere or when ldd cannot tell."""
    if not sys.platform.startswith('linux'):
        return []
    binary = os.path.join(root, 'usr', 'bin', 'gemrb')     # an AppImage tree: AppRun is a shell script
    if not os.path.isfile(binary):
        binary = paths.gemrb_layout(root)[0]
    try:
        out = subprocess.run(['ldd', binary], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_ldd_missing(out)


def parse_ldd_missing(text):
    """The sonames ldd output marks `=> not found`, sorted and unique."""
    return sorted({m[1] for m in re.finditer(r'^\s*(\S+)\s+=>\s+not found', text, re.M)})


def host_libs_hint(missing):
    """Lines telling the player which packages provide the missing host libraries ('' when none miss)."""
    if not missing:
        return ''
    lines = [f'gemrb: GemRB will not start until these system libraries are installed: {", ".join(missing)}']
    for lib in missing:
        for family, pkg in HOST_LIB_PACKAGES.get(lib, ()):
            lines.append(f'  {lib}: {family}: {pkg}')
    lines.append('  (the build itself is fine; install them with your package manager, then launch the game)')
    return '\n'.join(lines)


def fetch(version=None, archive=None, dest=None):
    """Download (or take `archive`), verify and unpack the official release (RELEASE) for this platform; returns its root.
    Exits with a clear message when there is no asset for this platform, the download fails or the file differs."""
    version = version or RELEASE
    if not version:
        sys.exit(f'gemrb: no GemRB release for the installer to fetch yet (this port needs '
                 f'{version_text(MIN_GEMRB)} or newer); ' + manual_hint())
    key = platform_key()
    asset = ASSETS.get(version, {}).get(key)
    if key == 'linux' and platform.machine().lower() not in ('x86_64', 'amd64'):
        asset = None                       # the only Linux release is an x86_64 AppImage
    if not asset:
        sys.exit(f'gemrb: no GemRB {version} release this installer can unpack for {key}; ' + manual_hint())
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
                sys.exit(f'gemrb: download failed ({e}); ' + manual_hint())
        got_size, got = os.path.getsize(f), _sha256(f)
        if (got_size, got) != (size, want):
            sys.exit(f'gemrb: {name} is {got_size} bytes, SHA-256 {got}, not the pinned {size} bytes, {want}: '
                     f'refused. ' + manual_hint())
        if key == 'linux':                # the AppImage unpacks itself (it mounts at a random path when run)
            os.chmod(f, 0o755)
            root, err = _appimage_tree(f, tmp)
            if not root:
                sys.exit(f'gemrb: {err}; ' + manual_hint())
        else:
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
    one, else the official RELEASE fetched into the per-user folder (exits saying what to pass while there is
    none to fetch)."""
    need = version_text(MIN_GEMRB)
    if gemrb:
        v = version_of(gemrb)
        if v and not new_enough(gemrb, v):
            sys.exit(f'--gemrb {gemrb}: GemRB {describe(gemrb, v)}; this port needs GemRB {need} or newer. '
                     + manual_hint())
        print(f'gemrb: --gemrb {gemrb}: ' + (f'GemRB {describe(gemrb, v)}' if v else 'version not found'))
        return gemrb
    root, older = find()
    if root:
        return root
    for d, v, why in older:
        print(f'gemrb: {d} has GemRB {describe(d, v)}; '
              + (f'not used: {why}' if why else f'this port needs {need} or newer'))
    if not older:
        print(f'gemrb: no GemRB {need} or newer found')
    if not allow_fetch:
        sys.exit('gemrb: --no-fetch: ' + manual_hint())
    return fetch(archive=archive)


def selftest():
    """Offline checks: version parsing, the pinned table, the zip path guard, a fake install found by find()."""
    assert VERSION_RE.search(b'xx GemRB core version v0.9.5 loading ...').groups()[:3] == (b'0', b'9', b'5')
    assert VERSION_RE.search(b'GemRB core version v0.9.5-git loading')[4] == b'-git'
    assert RELEASE is None or RELEASE in ASSETS
    for rel, assets in ASSETS.items():
        assert tuple(map(int, rel.split('.'))) >= MIN_GEMRB, rel
        assert all(len(h) == 64 and s > 0 for n, s, h in assets.values()), rel
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['DS_USER_DIR'] = tmp
        try:
            # new_enough: a release by number; 0.9.5 only as master (-git) or with gemrb_build's commit stamp
            stamped = os.path.join(tmp, 'stamped')
            os.makedirs(stamped)
            with open(os.path.join(stamped, SOURCE_STAMP), 'w') as f:
                f.write('5a5b6d48d83bcd641179a82d52f29ab85af467c5\n\n')
            for r, v, ok in ((tmp, (0, 9, 5, ''), False), (tmp, (0, 9, 5, '-git'), True), (tmp, (0, 9, 6, ''), True),
                             (tmp, (0, 10, 0, ''), True), (tmp, (0, 9, 4, '-git'), False), (tmp, None, False),
                             (stamped, (0, 9, 5, ''), True), (stamped, (0, 9, 4, ''), False)):
                assert new_enough(r, v) is ok, (r, v)
            assert describe(stamped, (0, 9, 5, '')) == '0.9.5, source build 5a5b6d48d'
            # a GemRB that is too old, or no release to fetch: a message naming --gemrb, never a download
            g = globals()
            keep = {n: g[n] for n in ('find', 'RELEASE', 'version_of')}
            real_open = urllib.request.urlopen

            def no_net(*_a, **_k):
                raise AssertionError('tried to download')
            urllib.request.urlopen = no_net
            try:
                g['find'] = lambda verbose=True: (None, [(tmp, (0, 9, 5, ''), None)])
                g['RELEASE'] = None
                g['version_of'] = lambda root: (0, 9, 5, '')
                for args in ({}, {'allow_fetch': False}, {'gemrb': tmp}):
                    try:
                        ensure(**args)
                        raise AssertionError(f'0.9.5 accepted: {args}')
                    except SystemExit as e:
                        assert '--gemrb "<' in str(e) and '0.9.6 or newer' in str(e), e
                assert ensure(gemrb=stamped) == stamped
            finally:
                g.update(keep)
                urllib.request.urlopen = real_open
            for ver in ('0.9.5', '0.9.6'):
                root = os.path.join(tmp, 'gemrb', ver)
                os.makedirs(os.path.join(root, 'GUIScripts', 'demo'))
                os.makedirs(os.path.join(root, 'demo'))
                open(os.path.join(root, 'demo', 'dialog.tlk'), 'wb').close()
                binary = paths.gemrb_layout(root)[0]
                with open(binary, 'wb') as f:
                    f.write(b'MZ')
                with open(os.path.join(os.path.dirname(binary), 'gemrb_core.dll' if os.name == 'nt'
                                       else 'libgemrb_core.so'), 'wb') as f:
                    f.write(b'\0GemRB core version v' + ver.encode() + b' loading ...\0')
                assert version_of(root)[:3] == tuple(map(int, ver.split('.')))
            root, v = find(verbose=False)
            assert root and root.endswith('0.9.6') and v[:3] == (0, 9, 6), (root, v)
            core = b'\0GemRB core version v0.9.6 loading ...\0'
            # an extracted AppImage (as unpacked 2026-12-10 from gemrb-linux-v0.9.5.AppImage): AppRun, a static
            # usr/bin/gemrb holding the version, usr/share/gemrb, no plugins folder
            app = os.path.join(tmp, 'appimage')
            for d in ('usr/bin', 'usr/lib', 'usr/share/gemrb/GUIScripts/demo', 'usr/share/gemrb/demo'):
                os.makedirs(os.path.join(app, *d.split('/')))
            for f, body in (('AppRun', b'#!/bin/bash\n'), ('usr/bin/gemrb', core),
                            ('usr/share/gemrb/demo/dialog.tlk', b'')):
                with open(os.path.join(app, *f.split('/')), 'wb') as fh:
                    fh.write(body)
            b, p, d = paths.gemrb_layout(app)
            assert (b, p, d) == (os.path.join(app, 'AppRun'), os.path.join(app, 'usr', 'lib'),
                                 os.path.join(app, 'usr', 'share', 'gemrb')), (b, p, d)
            assert version_of(app)[:3] == (0, 9, 6) and _check(app, False, []) == (app, version_of(app))
            # Debian/Ubuntu's package (as unpacked from Ubuntu 26.04's 0.9.4 debs): games/gemrb, lib/gemrb, no demo
            deb = os.path.join(tmp, 'deb')
            for d in ('games', 'lib/gemrb/plugins', 'share/gemrb/GUIScripts'):
                os.makedirs(os.path.join(deb, *d.split('/')))
            with open(os.path.join(deb, 'games', 'gemrb'), 'wb') as fh:
                fh.write(b'ELF')
            with open(os.path.join(deb, 'lib', 'gemrb', 'libgemrb_core.so.0.9.5'), 'wb') as fh:
                fh.write(core)
            assert paths.gemrb_layout(deb)[0] == os.path.join(deb, 'games', 'gemrb')
            older = []
            assert _check(deb, False, older) is None and older[0][2] and 'demo' in older[0][2], older
            # an installed Flatpak deployment (flathub org.gemrb.GemRB manifest, files as /app/bin/gemrb,
            # /app/lib/gemrb/plugins, /app/share/gemrb): metadata beside files/, the cfg gets the /app paths
            fp = os.path.join(tmp, 'flatpak', 'app', 'org.gemrb.gemrb', 'current', 'active')
            files = os.path.join(fp, 'files')
            for d in ('bin', 'lib/gemrb/plugins', 'share/gemrb/GUIScripts/demo', 'share/gemrb/demo'):
                os.makedirs(os.path.join(files, *d.split('/')))
            for f, body in (('metadata', b'[Application]\nname=org.gemrb.gemrb\nruntime=org.freedesktop.Platform/'
                                         b'x86_64/24.08\ncommand=org.gemrb.gemrb.sh\n\n[Context]\nshared=ipc;\n'),
                            ('files/bin/gemrb', b'ELF'), ('files/lib/gemrb/libgemrb_core.so', core),
                            ('files/share/gemrb/demo/dialog.tlk', b'')):
                with open(os.path.join(fp, *f.split('/')), 'wb') as fh:
                    fh.write(body)
            b, p, d = paths.gemrb_layout(files)
            assert paths.flatpak_app(files) == 'org.gemrb.gemrb' and paths.flatpak_app(deb) == ''
            assert (paths.sandbox_path(d, files), paths.sandbox_path(p, files), paths.sandbox_path(deb, files)) \
                == ('/app/share/gemrb', '/app/lib/gemrb/plugins', deb), (d, p)
            assert _check(files, False, []) == (files, version_of(files)) and version_of(files)[:3] == (0, 9, 6)
            import install, types
            out = os.path.join(tmp, 'out dir')
            lay = types.SimpleNamespace(game=os.path.join(out, 'ds1'), gui=os.path.join(out, 'GUIScripts'),
                                        cache=os.path.join(out, 'cache'), saves=os.path.join(tmp, 'saves'),
                                        cfg=os.path.join(out, 'darksun-ds1.cfg'))
            assert install.flatpak_shares(lay) == sorted([out, os.path.join(tmp, 'saves')]), install.flatpak_shares(lay)
            cmd = install.launch_command(b, lay.cfg, 'org.gemrb.gemrb', [out])
            assert cmd.startswith('flatpak run "--filesystem=' if os.name == 'nt' else "flatpak run '--filesystem=") \
                and '--command=gemrb org.gemrb.gemrb -c ' in cmd, cmd
            # ldd's output for the AppImage's usr/bin/gemrb in bare WSL Ubuntu (2026-12-11)
            ldd = ('\tlinux-vdso.so.1 (0x00007ffd)\n\tlibjack.so.0 => not found\n'
                   '\tlibasound.so.2 => not found\n\tlibm.so.6 => /lib/x86_64-linux-gnu/libm.so.6 (0x00007f)\n')
            assert parse_ldd_missing(ldd) == ['libasound.so.2', 'libjack.so.0']
            hint = host_libs_hint(['libasound.so.2', 'libjack.so.0', 'libfoo.so.1'])
            assert 'libjack-jackd2-0' in hint and 'jack2 or pipewire-jack' in hint and 'libfoo.so.1' in hint
            assert host_libs_hint([]) == '' and parse_ldd_missing('\tnot a dynamic executable\n') == []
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
            print('gemrb: none found' + ''.join(f'\n  not used: {d} ({describe(d, v)}{"; " + why if why else ""})' for d, v, why in older))
            return 1
    else:
        print(ensure(archive=a.archive))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
