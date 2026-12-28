r"""Find the player's GemRB, or fetch GemRB's official release when none is new enough (installer-fetch-gemrb).

The port never ships a GemRB of its own (.okf/decisions/port-decisions.md, "GemRB version"): the player runs a
GemRB release, at least MIN_GEMRB, or a newer source build (new_enough). install.py asks find() for one; without
one it downloads the RELEASE asset for this platform from GemRB's GitHub release (macOS: from its SourceForge
folder, GitHub has no Mac file for 0.9.6), checks its pinned name, size and SHA-256, and unpacks it, unchanged, into
paths.user_data_dir()/gemrb/<version>. Where RELEASE has no asset for the platform (0.9.6: Intel Macs), or RELEASE is
None (after raising MIN_GEMRB past the newest release), nothing is fetched and the installer says to pass --gemrb
<folder>. No GemRB folder is ever written to.
For a newer release: set RELEASE and add its ASSETS row (name, size, SHA-256 of each download).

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
On macOS every GemRB ensure() returns is checked by check_macos_deps(): the release links Homebrew formulas
(Python, SDL2_mixer, freetype, ...) by absolute path and needs the macOS it was built on; missing formulas are
brew-installed, a too old macOS stops the installer.
"""
import argparse, glob, os, platform, re, shutil, subprocess, sys, tempfile, zipfile

import download, paths

MIN_GEMRB = (0, 9, 6)      # the oldest release the port runs on; raise it as upstream fixes are released
LAST_OLD = (0, 9, 5)       # the release before it: a source build still called this can be new enough (new_enough)
RELEASE = '0.9.6'          # the release fetched when the player has none (a key of ASSETS); None: fetch nothing
GITHUB = 'https://github.com/gemrb/gemrb/releases/download/v{ver}/{name}'
SF = 'https://downloads.sourceforge.net/project/gemrb/Releases/{ver}/{name}'    # the Mac builds are only here
RELEASE_PAGE = ('https://sourceforge.net/projects/gemrb/files/Releases/' if sys.platform == 'darwin'
                else 'https://github.com/gemrb/gemrb/releases')
# {release: {platform_key(): (asset name, size, SHA-256)}}, platforms 'windows' (zip), 'macos-x86_64' (tar.bz2),
# 'macos-arm64' (zip), 'linux' (the x86_64 AppImage). Never list a release below MIN_GEMRB
# (installer-test-gemrb-ship, user 2026-12-12: an install on 0.9.5 tests bugs already fixed).
# 0.9.6 has no Intel Mac download; its Windows and Linux files are the same on GitHub and SourceForge (2026-12-28).
ASSETS = {
    '0.9.6': {
        'windows': ('gemrb-win32-v0.9.6.zip', 32424003,
                    'b25bb0dbe61498691f7cca972c494b298517ad16dc44aae2cc2dd23e8cc8c0d7'),
        'macos-arm64': ('gemrb-macos-arm64-v0.9.6.zip', 18430912,
                        '45b8252ed1cbbb9805b876fed50a58fe7ddd427bcf131a258e7c38987370c76e'),
        'linux': ('gemrb-linux-v0.9.6.AppImage', 29247992,
                  '75377009174050490e2551e6b7a543b3fff8d5777776d2e9d980d3f9d216c176')},
}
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


# macOS (installer-gemrb-macos-brew-deps): the official release bundles only libgemrb_core, SDL2 and SDL2_mixer;
# its plugins link Homebrew by absolute path (/opt/homebrew/opt/python@3.14/..., sdl2_mixer, freetype, libpng,
# libvorbis, ...; 0.9.5 arm64, 2026-12-12) and every binary carries the macOS it was built on as its minimum.
# Read straight from the Mach-O load commands (pure Python: no otool on Windows, none needed on the Mac).
LC_DYLIB_CMDS = {0xc, 0x20, 0x80000018, 0x8000001f, 0x80000023}  # LOAD, LAZY_LOAD, LOAD_WEAK, REEXPORT, LOAD_UPWARD
LC_BUILD_VERSION, LC_VERSION_MIN_MACOSX = 0x32, 0x24
CPU_ARM64, CPU_X86_64 = 0x0100000c, 0x01000007
BREW_PREFIXES = ('/opt/homebrew/', '/usr/local/')          # Apple Silicon, Intel
BREW_FORMULA_RE = re.compile(r'^(?:/opt/homebrew|/usr/local)/(?:opt|Cellar)/([^/]+)/')
# The 0.9.6 release keeps paths of the machine it was built on (installer-mac-096-library-paths): its only LC_RPATH is
# /Users/distiller/project/..., and GUIScript.so links /Users/distiller/.pyenv/versions/3.14.6/lib/libpython3.14.dylib.
# Its libSDL2 is a copy of Homebrew's sdl2-compat, which opens libSDL3 when it is loaded (no load command names it) and
# stops the game with a message box when it finds none.
# The launcher's DYLD_FALLBACK_LIBRARY_PATH (mac_library_dirs) lets dyld find all three by file name.
MAC_SYSTEM = ('/usr/lib/', '/System/')                     # in dyld's shared cache: no files on disk
LIBPYTHON_RE = re.compile(r'/libpython(\d+\.\d+)\.dylib$')


def _macho_slice(data, off):
    """(cputype, [dylib paths], minos tuple or None) of the thin Mach-O at data[off:], or None if it is not one."""
    import struct
    magic = data[off:off + 4]
    if magic in (b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe'):
        end, hdr = '<', 32 if magic[0] == 0xcf else 28
    elif magic in (b'\xfe\xed\xfa\xcf', b'\xfe\xed\xfa\xce'):
        end, hdr = '>', 32 if magic[3] == 0xcf else 28
    else:
        return None
    cpu, _, _, ncmds, _ = struct.unpack_from(end + 'iIIII', data, off + 4)
    dylibs, minos, p = [], None, off + hdr
    for _ in range(ncmds):
        cmd, size = struct.unpack_from(end + 'II', data, p)
        if size < 8:
            break
        if cmd in LC_DYLIB_CMDS:
            name_off = struct.unpack_from(end + 'I', data, p + 8)[0]
            dylibs.append(data[p + name_off:p + size].split(b'\0', 1)[0].decode('utf-8', 'replace'))
        elif cmd in (LC_BUILD_VERSION, LC_VERSION_MIN_MACOSX):
            v = struct.unpack_from(end + 'I', data, p + (12 if cmd == LC_BUILD_VERSION else 8))[0]
            minos = (v >> 16, (v >> 8) & 0xff, v & 0xff)
        p += size
    return cpu & 0xffffffff, dylibs, minos


def macho_info(path):
    """The slices of a thin or fat (universal) Mach-O file: [(cputype, [dylib paths], minos)]; [] if not Mach-O."""
    import struct
    with open(path, 'rb') as f:
        data = f.read()
    if data[:4] in (b'\xca\xfe\xba\xbe', b'\xca\xfe\xba\xbf'):   # fat: big-endian header (fat64 uses 64-bit offsets)
        fat64, n = data[3] == 0xbf, struct.unpack_from('>I', data, 4)[0]
        if n > 64:                                             # 0xcafebabe is also a Java class file's magic
            return []
        slices = []
        for i in range(n):
            if fat64:
                off = struct.unpack_from('>Q', data, 8 + i * 32 + 8)[0]
            else:
                off = struct.unpack_from('>I', data, 8 + i * 20 + 8)[0]
            s = _macho_slice(data, off)
            if s:
                slices.append(s)
        return slices
    s = _macho_slice(data, 0)
    return [s] if s else []


def _host_cpu():
    m = platform.machine().lower()
    return CPU_ARM64 if m in ('arm64', 'aarch64') else CPU_X86_64 if m in ('x86_64', 'amd64') else None


def bundle_binaries(root):
    """The Mach-O files of the GemRB bundle at root: Contents/MacOS/*, PlugIns/*.so, Frameworks/*.dylib."""
    contents = os.path.dirname(os.path.dirname(paths.gemrb_layout(root)[0]))
    found = []
    for pat in ('MacOS/*', 'PlugIns/*.so', 'Frameworks/*.dylib', 'Frameworks/*/*.dylib'):
        found += sorted(p for p in glob.glob(os.path.join(contents, *pat.split('/'))) if os.path.isfile(p))
    return found


def brew_libpython(path, cpu):
    """Where Homebrew keeps the libpython<X.Y>.dylib that `path` names, for a binary of this cpu; None: another library."""
    m = LIBPYTHON_RE.search(path)
    return m and (f'{BREW_PREFIXES[cpu == CPU_X86_64]}opt/python@{m[1]}/Frameworks/Python.framework/Versions/{m[1]}'
                  f'/lib/libpython{m[1]}.dylib')


def brew_sdl3(path, cpu):
    """Homebrew's libSDL3 when `path` is a bundle's own copy of sdl2-compat and no libSDL3 lies beside it, else None."""
    folder, name = os.path.split(path)
    if os.path.basename(folder) != 'Frameworks' or not name.startswith('libSDL2-') \
            or glob.glob(os.path.join(glob.escape(folder), 'libSDL3*.dylib')):
        return None
    with open(path, 'rb') as f:
        return f'{BREW_PREFIXES[cpu == CPU_X86_64]}opt/sdl3/lib/libSDL3.0.dylib' if b'sdl2-compat' in f.read() else None


def mac_library_dirs(binary, cpu=None, exists=os.path.exists):
    """The folders dyld must also search for the libraries of the GemRB bundle whose program is `binary`: its own
    Frameworks, Homebrew's Python where a file links a libpython at a path this Mac does not have, and Homebrew's
    SDL3 for a bundled sdl2-compat."""
    contents = os.path.dirname(os.path.dirname(binary))
    dirs, cpu = [f'{contents}/Frameworks'], cpu or _host_cpu()
    for b in sorted(p for d in ('PlugIns/*.so', 'Frameworks/*.dylib') for p in glob.glob(f'{glob.escape(contents)}/{d}')):
        slices = macho_info(b)
        for c, dylibs, _ in [s for s in slices if s[0] == cpu] or slices:
            libs = [brew_libpython(d, c) for d in dylibs if d.startswith('/') and not exists(d)] + [brew_sdl3(b, c)]
            for lib in filter(None, libs):
                if os.path.dirname(lib) not in dirs:
                    dirs.append(os.path.dirname(lib))
    return dirs


def fonts_without_ttf(plugins, override):
    """GemRB stops while loading when a fonts.2da row names a .ttf font and it was built without FreeType (no TTFImporter
    plugin: the 0.9.6 Mac release). Give such rows of the installed game its own BAM font, DSFONT; returns their
    names. Stage B writes the file anew, so an install for a complete GemRB has the .ttf font again."""
    import fsnames
    if not os.path.isdir(plugins) or glob.glob(os.path.join(glob.escape(plugins), '*TTFImporter*')):
        return []
    path, changed = fsnames.ci_path(override, 'fonts.2da'), []
    with open(path, encoding='utf-8', newline='') as f:
        lines = f.read().splitlines(keepends=True)
    for i, line in enumerate(lines):
        row = line.split()                                 # number, RESREF, FONT_NAME, PX_SIZE, STYLE, BACKGRND, FLAGS
        if len(row) == 7 and row[0].isdigit() and not int(row[6]) & 1:        # 1 = the BAM font of that name
            lines[i] = f'{row[0]:<4}{row[1]:<12}{"DSFONT":<12}{0:<12}{0:<8}{0:<10}1' + line[len(line.rstrip('\r\n')):]
            changed.append(row[1])
    if changed:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.writelines(lines)
    return changed


def brew_needs(binaries, cpu=None, exists=os.path.exists):
    """What the binaries need from the host: (missing {formula: [paths]}, [other missing Homebrew paths],
    newest minos, formulas present but lacking a linked file). Only the slice for cpu is read when a fat file
    has one (all slices otherwise). A library at a path of the build machine is fine when the bundle's Frameworks has
    it, is Homebrew's Python when it is a libpython (mac_library_dirs), and is reported in the second list otherwise.
    The system's libraries and @rpath, @loader_path ones are not checked."""
    missing, other, stale, minos = {}, [], {}, None
    bundled = {os.path.basename(b) for b in binaries if os.path.basename(os.path.dirname(b)) == 'Frameworks'}
    for b in binaries:
        slices = macho_info(b)
        mine = [s for s in slices if s[0] == cpu] or slices
        for c, dylibs, mo in mine:
            if mo and (minos is None or mo > minos):
                minos = mo
            for d in dylibs + list(filter(None, [brew_sdl3(b, c)])):
                if not d.startswith('/') or d.startswith(MAC_SYSTEM) or exists(d):
                    continue
                if not d.startswith(BREW_PREFIXES):        # a path of the machine it was built on
                    if os.path.basename(d) in bundled:
                        continue
                    d = brew_libpython(d, c) or d
                    if exists(d):
                        continue
                m = BREW_FORMULA_RE.match(d)
                if not m:
                    if d not in other:
                        other.append(d)
                    continue
                f = m[1]
                into = stale if exists(d[:m.end(1)]) else missing  # formula there, file not: an older version
                if d not in into.setdefault(f, []):
                    into[f].append(d)
    return missing, sorted(other), minos, stale


def find_brew():
    """The brew executable: PATH's, else Homebrew's default places (a Finder-started shell may lack them)."""
    return shutil.which('brew') or next((b for b in ('/opt/homebrew/bin/brew', '/usr/local/bin/brew')
                                         if os.access(b, os.X_OK)), None)


def check_macos_deps(root, brew=None, run=subprocess.run, mac_ver=None, exists=os.path.exists,
                     cpu=None):
    """macOS: stop if this GemRB needs a newer macOS; brew install the Homebrew formulas it links that are
    missing (say what and why first); without brew, stop with the Homebrew install line and the formulas.
    Returns the formulas installed. A no-op elsewhere (brew, run, mac_ver, exists, cpu: the selftest's)."""
    if sys.platform != 'darwin' and mac_ver is None:
        return []
    bins = bundle_binaries(root)
    missing, other, minos, stale = brew_needs(bins, cpu or _host_cpu(), exists)
    host = mac_ver if mac_ver is not None else platform.mac_ver()[0]
    hv = tuple(int(x) for x in re.findall(r'\d+', host)[:3])
    if minos and hv and hv + (0,) * (3 - len(hv)) < minos:
        sys.exit(f'gemrb: this GemRB needs macOS {version_text(minos)} or newer (this Mac runs {host}): it was '
                 f'built for it and cannot run here. Update macOS, or build GemRB on this Mac and give it with --gemrb.')
    for f, ds in stale.items():
        print(f'gemrb: Homebrew\'s {f} is installed but lacks {", ".join(ds)}; if GemRB fails to start, '
              f'run: brew upgrade {f}')
    for d in other:
        print(f'gemrb: GemRB links {d}, which is missing, and the installer knows no Homebrew '
              f'formula for it; the game may not start')
    if not missing:
        return []
    formulas = sorted(missing)
    why = f'GemRB ({root}) links these Homebrew libraries, which are not installed: {", ".join(formulas)}'
    brew = brew or find_brew()
    if not brew:
        sys.exit(f'gemrb: {why}.\n  Install Homebrew (https://brew.sh): /bin/bash -c "$(curl -fsSL '
                 f'https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"\n'
                 f'  then: brew install {" ".join(formulas)}\n  and run the installer again.')
    print(f'gemrb: {why}; installing them: {brew} install {" ".join(formulas)}')
    if run([brew, 'install'] + formulas).returncode:
        sys.exit(f'gemrb: brew install {" ".join(formulas)} failed; fix what brew said and run the installer again')
    return formulas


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
    url = (SF if key.startswith('macos') else GITHUB).format(ver=version, name=name)
    parent = os.path.dirname(dest)
    os.makedirs(parent, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        f = os.path.join(tmp, name)
        if archive:
            print(f'gemrb: using {archive} (GemRB {version}, {name})')
        else:
            print(f'gemrb: downloading the official GemRB {version} release, {name} ({size / 1e6:.0f} MB), '
                  f'from {url}', flush=True)
        try:
            download.get(url, f, want, size, archive)
        except OSError as e:
            sys.exit(f'gemrb: could not get GemRB: {e}\nThe games run on GemRB, so they cannot be installed without '
                     f'it. Check the internet connection and run the installer again, or ' + manual_hint())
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
        check_macos_deps(gemrb)
        return gemrb
    root, older = find()
    if root:
        check_macos_deps(root)
        return root
    for d, v, why in older:
        print(f'gemrb: {d} has GemRB {describe(d, v)}; '
              + (f'not used: {why}' if why else f'this port needs {need} or newer'))
    if not older:
        print(f'gemrb: no GemRB {need} or newer found')
    if not allow_fetch:
        sys.exit('gemrb: --no-fetch: ' + manual_hint())
    root = fetch(archive=archive)
    check_macos_deps(root)
    return root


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
            real_get = download.get

            def no_net(*_a, **_k):
                raise AssertionError('tried to download')
            download.get = no_net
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
                download.get = real_get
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
            _selftest_macho(tmp)
            _selftest_moved_libs(tmp)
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


def _fake_macho(cpu, dylibs, minos, cmd=LC_BUILD_VERSION):
    """A little-endian 64-bit Mach-O header plus a version command and one LC_LOAD_DYLIB per path."""
    import struct
    v = (minos[0] << 16) | (minos[1] << 8) | minos[2]
    cmds = [struct.pack('<IIIIII', cmd, 24, 1, v, v, 0) if cmd == LC_BUILD_VERSION
            else struct.pack('<IIII', cmd, 16, v, v)]
    for d in dylibs:
        name = d.encode() + b'\0'
        name += b'\0' * (-(24 + len(name)) % 8)
        cmds.append(struct.pack('<IIIIII', 0xc, 24 + len(name), 24, 2, 0x10000, 0x10000) + name)
    body = b''.join(cmds)
    return struct.pack('<IiIIIIII', 0xfeedfacf, cpu, 0, 2, len(cmds), len(body), 0, 0) + body


def _selftest_macho(tmp):
    """macho_info on thin and fat files, brew_needs' formula mapping, check_macos_deps' three outcomes."""
    import struct
    py = '/opt/homebrew/opt/python@3.14/Frameworks/Python.framework/Versions/3.14/Python'
    mixer = '/opt/homebrew/opt/sdl2_mixer/lib/libSDL2_mixer-2.0.0.dylib'
    png = '/opt/homebrew/opt/libpng/lib/libpng16.16.dylib'
    sysl = '/usr/lib/libSystem.B.dylib'
    app = os.path.join(tmp, 'GemRB.app', 'Contents')
    for d in ('MacOS', 'PlugIns', 'Frameworks', 'Resources'):
        os.makedirs(os.path.join(app, d))
    thin = _fake_macho(CPU_ARM64, [sysl, py, '@rpath/libgemrb_core.dylib'], (26, 0, 0))
    with open(os.path.join(app, 'PlugIns', 'GUIScript.so'), 'wb') as fh:
        fh.write(thin)
    # fat: an x86_64 slice (Intel prefix, older minos) and an arm64 slice, each aligned at 4096
    x86 = _fake_macho(CPU_X86_64, ['/usr/local/opt/freetype/lib/libfreetype.6.dylib'], (11, 0, 0),
                      LC_VERSION_MIN_MACOSX)
    arm = _fake_macho(CPU_ARM64, [mixer, png, '/opt/homebrew/lib/libodd.dylib'], (15, 2, 0))
    fat = struct.pack('>II', 0xcafebabe, 2) + struct.pack('>iiIII', CPU_X86_64, 3, 4096, len(x86), 12) \
        + struct.pack('>iiIII', CPU_ARM64, 0, 8192, len(arm), 12)
    fat = fat.ljust(4096, b'\0') + x86.ljust(4096, b'\0') + arm
    with open(os.path.join(app, 'MacOS', 'gemrb'), 'wb') as fh:
        fh.write(fat)
    with open(os.path.join(app, 'Frameworks', 'notes.txt'), 'w') as fh:
        fh.write('not Mach-O')
    assert macho_info(os.path.join(app, 'PlugIns', 'GUIScript.so')) == \
        [(CPU_ARM64, [sysl, py, '@rpath/libgemrb_core.dylib'], (26, 0, 0))]
    info = macho_info(os.path.join(app, 'MacOS', 'gemrb'))
    assert info == [(CPU_X86_64, ['/usr/local/opt/freetype/lib/libfreetype.6.dylib'], (11, 0, 0)),
                    (CPU_ARM64, [mixer, png, '/opt/homebrew/lib/libodd.dylib'], (15, 2, 0))], info
    assert macho_info(os.path.join(app, 'Frameworks', 'notes.txt')) == []
    root = os.path.dirname(app)
    bins = bundle_binaries(root)
    assert [os.path.basename(b) for b in bins] == ['gemrb', 'GUIScript.so'], bins
    have = {'/usr/lib/libSystem.B.dylib', '/opt/homebrew/opt/libpng', '/opt/homebrew/opt/libpng/lib'}
    missing, other, minos, stale = brew_needs(bins, CPU_ARM64, exists=have.__contains__)
    assert missing == {'python@3.14': [py], 'sdl2_mixer': [mixer]} and other == ['/opt/homebrew/lib/libodd.dylib'] \
        and minos == (26, 0, 0) and stale == {'libpng': [png]}, (missing, other, minos, stale)
    missing, _, minos, _ = brew_needs(bins, CPU_X86_64, exists=have.__contains__)
    assert sorted(missing) == ['freetype', 'python@3.14'] and minos == (26, 0, 0), missing
    assert BREW_FORMULA_RE.match('/usr/local/Cellar/sdl2/2.30.1/lib/libSDL2.dylib')[1] == 'sdl2'
    # check_macos_deps: too old a macOS stops; no brew stops with the formulas; brew present installs them
    import types
    calls = []
    run = lambda argv: calls.append(argv) or types.SimpleNamespace(returncode=0)
    kw = dict(run=run, exists=have.__contains__, cpu=CPU_ARM64)
    for ver, brew, want in (('15.6.1', '/x/brew', 'needs macOS 26.0.0'),
                            ('26.1', None, 'brew install python@3.14 sdl2_mixer')):
        try:
            check_macos_deps(root, brew=brew, mac_ver=ver, **kw) if brew else _no_brew(root, ver, **kw)
            raise AssertionError(f'{ver}: did not stop')
        except SystemExit as e:
            assert want in str(e), e
    assert not calls
    got = check_macos_deps(root, brew='/x/brew', mac_ver='26.1', **kw)
    assert got == ['python@3.14', 'sdl2_mixer'] and calls == [['/x/brew', 'install', 'python@3.14', 'sdl2_mixer']], calls


def _selftest_moved_libs(tmp):
    """A release that links paths of its build machine, as 0.9.6 does: what is reported, what is installed, and the
    folders the launcher must name."""
    app = os.path.join(tmp, 'moved', 'Contents')
    gone = '/Users/distiller/.pyenv/versions/3.14.6/lib/libpython3.14.dylib'
    lib = '/opt/python@3.14/Frameworks/Python.framework/Versions/3.14/lib'
    arm, x86 = '/opt/homebrew' + lib, '/usr/local' + lib
    for d, name, dylibs in (('MacOS', 'gemrb', ['@rpath/libgemrb_core.0.9.6.dylib', '/usr/lib/libz.1.dylib']),
                            ('PlugIns', 'GUIScript.so', [gone, '/System/Library/Frameworks/Cocoa.framework/Cocoa']),
                            ('PlugIns', 'Odd.so', ['/Users/distiller/lib/libodd.dylib', '/Users/distiller/libSDL2.dylib']),
                            ('Frameworks', 'libSDL2.dylib', [])):
        os.makedirs(os.path.join(app, d), exist_ok=True)
        with open(os.path.join(app, d, name), 'wb') as fh:
            fh.write(_fake_macho(CPU_ARM64, dylibs, (15, 0, 0)))
    bins = bundle_binaries(os.path.dirname(app))
    want = arm + '/libpython3.14.dylib'
    odd = ['/Users/distiller/lib/libodd.dylib']
    for have, missing, stale in ((set(), {'python@3.14': [want]}, {}), ({want}, {}, {}),
                                 ({'/opt/homebrew/opt/python@3.14'}, {}, {'python@3.14': [want]})):
        got = brew_needs(bins, CPU_ARM64, exists=have.__contains__)
        assert got == (missing, odd, (15, 0, 0), stale), got
    binary = f'{app}/MacOS/gemrb'
    assert mac_library_dirs(binary, CPU_ARM64, lambda p: False) == [f'{app}/Frameworks', arm]
    assert mac_library_dirs(binary, CPU_ARM64, {gone}.__contains__) == [f'{app}/Frameworks']   # a build made here
    sdl, sdl3 = os.path.join(app, 'Frameworks', 'libSDL2-2.0.0.dylib'), '/opt/homebrew/opt/sdl3/lib/libSDL3.0.dylib'
    with open(sdl, 'wb') as fh:                            # sdl2-compat: SDL3 is needed though no load command says so
        fh.write(_fake_macho(CPU_ARM64, [], (15, 0, 0)) + b'sdl2-compat.window.brightness')
    bins = bundle_binaries(os.path.dirname(app))
    assert brew_needs(bins, CPU_ARM64, exists={want}.__contains__)[0] == {'sdl3': [sdl3]}
    assert brew_needs(bins, CPU_ARM64, exists={want, sdl3}.__contains__)[0] == {}
    assert mac_library_dirs(binary, CPU_ARM64, lambda p: False) == [f'{app}/Frameworks', os.path.dirname(sdl3), arm]
    open(os.path.join(app, 'Frameworks', 'libSDL3.0.dylib'), 'wb').close()                     # a bundle with its own
    assert brew_sdl3(sdl, CPU_ARM64) is None
    # the port's own fonts.2da for a GemRB without, then with the TTF plugin
    plugins, ovr = os.path.join(app, 'PlugIns'), os.path.join(tmp, 'ovr')
    os.makedirs(ovr)
    table = os.path.join(ovr, 'fonts.2da')
    shutil.copyfile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gemrb', 'override',
                                 'fonts.2da'), table)
    rows = lambda: {r[1]: r[2:] for r in map(str.split, open(table, encoding='utf-8')) if len(r) == 7 and r[0].isdigit()}
    old = rows()
    assert old['INITIALS'][0] == 'Eadui' and fonts_without_ttf(plugins, ovr) == ['INITIALS']
    assert rows() == {**old, 'INITIALS': ['DSFONT', '0', '0', '0', '1']}, rows()
    assert fonts_without_ttf(plugins, ovr) == []
    shutil.copyfile(os.path.join(plugins, 'Odd.so'), os.path.join(plugins, 'TTFImporter.so'))
    with open(table, 'w') as fh:
        fh.write('2   INITIALS    Eadui       36          0       0         0\n')
    assert fonts_without_ttf(plugins, ovr) == [] and rows()['INITIALS'][0] == 'Eadui'
    assert brew_libpython(gone, CPU_X86_64) == x86 + '/libpython3.14.dylib' and brew_libpython(odd[0], CPU_ARM64) is None


def _no_brew(root, ver, **kw):
    """check_macos_deps with find_brew finding nothing."""
    global find_brew
    saved, find_brew = find_brew, lambda: None
    try:
        check_macos_deps(root, mac_ver=ver, **kw)
    finally:
        find_brew = saved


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
