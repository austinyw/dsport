r"""Launchers for the installed game (installer-player-defaults): each runs install.launch_argv, <gemrb binary> -c <cfg>
or, for a Flatpak GemRB, flatpak run --filesystem=<dir>... --command=gemrb <app-id> -c <cfg>. macOS is the exception:
GemRB's Cocoa wrapper ignores -c, so its launcher passes the cfg's settings another way (mac_settings).

Windows: a .lnk on the desktop and in the Start menu (Programs), made through PowerShell's WScript.Shell.
Linux:   a .desktop file in $XDG_DATA_HOME/applications (the menu), copied to ~/Desktop when it exists.
macOS:   a .command script on ~/Desktop (double-click runs it in Terminal), and <cfg name>.plist beside the cfg.
Re-running the installer overwrites them in place. Windows and Linux launchers show the game's own icon, taken from the
player's GOG or Steam install (gamedirs.icon, copy_icon); the store's file is never shipped with dsport.

usage: shortcut.py --selftest
"""
import os, plistlib, shlex, shutil, struct, subprocess, sys, tempfile

TITLES = {'ds1': 'Dark Sun - Shattered Lands (GemRB)', 'ds2': 'Dark Sun 2 - Wake of the Ravager (GemRB)'}

_PS = r"""$ErrorActionPreference = 'Stop'
$sh = New-Object -ComObject WScript.Shell
$dirs = if ($env:DS_LNK_DIRS) { $env:DS_LNK_DIRS -split '\|' } else {
    @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs')) }
foreach ($dir in $dirs) {
    if (-not $dir) { continue }
    $p = Join-Path $dir ($env:DS_LNK_NAME + '.lnk')
    $l = $sh.CreateShortcut($p)
    $l.TargetPath = $env:DS_LNK_BIN
    $l.Arguments = $env:DS_LNK_ARGS
    $l.WorkingDirectory = $env:DS_LNK_DIR
    $l.Description = $env:DS_LNK_NAME
    $l.IconLocation = $env:DS_LNK_ICON + ',0'
    $l.Save()
    Write-Output $p
}
"""


def desktop_quote(arg):
    """One Exec= argument of a .desktop file (Desktop Entry spec: quote, escape " ` $ \\ inside; % doubled)."""
    arg = arg.replace('%', '%%')
    if not any(c in arg for c in ' \t\n"\'\\><~|&;$*?#()`'):
        return arg
    return '"' + ''.join('\\' + c if c in '"`$\\' else c for c in arg) + '"'


def start_dir(argv):
    """The launcher's start folder on Linux: a GemRB binary's own folder (unchanged since
    installer-player-defaults), else (a bare command: `flatpak run ...`) the cfg's folder, which every Flatpak
    install shares into the sandbox (install.flatpak_shares), so flatpak keeps it as the sandbox's current folder."""
    return os.path.dirname(argv[0]) or os.path.dirname(argv[-1])


def ico_png(data):
    """The largest, deepest PNG image in an .ico file's bytes. The stores' files hold their 256 px picture as PNG at
    4, 8 and 32 bits per pixel, in that order (Pillow opens the 4-bit one)."""
    best = (0, 0, b'')
    for i in range(struct.unpack_from('<H', data, 4)[0]):
        width, bpp, size, start = struct.unpack_from('<B5xHII', data, 6 + 16 * i)
        image = data[start:start + size]
        if image.startswith(b'\x89PNG'):
            best = max(best, (width or 256, bpp, image))
    if not best[2]:
        raise ValueError('no PNG image in the .ico')
    return best[2]


def copy_icon(src, cfg, platform=None):
    """Put the store's icon src (gamedirs.icon, or None) beside cfg as <cfg name>.ico, so the launcher keeps its
    picture when the original game is moved or uninstalled; on Linux as a .png of its largest image (the icon theme
    spec names PNG, SVG and XPM, not ICO). Returns the copy, or with no usable src an earlier run's copy, else None.
    macOS: None, a .command file has no icon field."""
    platform = platform or sys.platform
    if platform == 'darwin':
        return None
    dst = os.path.splitext(os.path.abspath(cfg))[0] + ('.ico' if platform == 'win32' else '.png')
    if src:
        try:
            if platform == 'win32':
                shutil.copyfile(src, dst)
            else:
                with open(src, 'rb') as f:
                    png = ico_png(f.read())
                with open(dst, 'wb') as f:
                    f.write(png)
        except (OSError, ValueError, struct.error) as e:  # the last two: a damaged file
            print(f'warning: no new icon for the shortcut ({e})')
    return dst if os.path.isfile(dst) else None


def desktop_entry(title, argv, icon=None):
    return ('[Desktop Entry]\nType=Application\nVersion=1.0\n'
            f'Name={title}\nComment=Dark Sun for GemRB\n'
            + (f'Icon={icon}\n' if icon else '') +
            f'Exec={" ".join(desktop_quote(a) for a in argv)}\n'
            f'Path={start_dir(argv)}\nTerminal=false\nCategories=Game;RolePlaying;\n')


# macOS: the gemrb binary is always the Cocoa wrapper (platforms/apple/CocoaWrapper/mac/CocoaWrapper.mm, the same code in
# 0.9.5 and upstream master 5a9dff654), which never reads -c. It builds its config from the bundle's defaults.plist plus
# the user's org.gemrb.gemrb defaults, and starts without its config window only when opened on a folder (the GamePath).
MAC_DOMAIN = 'org.gemrb.gemrb'


def mac_settings(cfg_text):
    """The cfg's settings as the dict the Cocoa wrapper reads from its defaults domain."""
    out = {}
    for line in cfg_text.splitlines():
        key, eq, value = line.partition('=')
        key, value = key.strip(), value.strip()
        if eq and key and not key.startswith('#'):
            out[key] = int(value) if value.isascii() and value.isdigit() else value
    # The wrapper flattens nested dicts over the root keys, and fills a missing AdditionalPaths.SavePath with the
    # GamePath: a SavePath at the root would lose.
    if 'SavePath' in out:
        out['AdditionalPaths'] = {'SavePath': out.pop('SavePath')}
    out.setdefault('SkipIntroVideos', False)              # a value left in the domain would skip the start menu
    out['TerminateOnClose'] = True                        # quitting the game ends the app (and the Terminal command)
    return out


def write_mac_plist(cfg):
    """Write cfg's settings as <cfg name>.plist beside it, for `defaults import`; returns (plist path, GamePath)."""
    with open(cfg, encoding='utf-8') as f:
        settings = mac_settings(f.read())
    if not all(str(v).isascii() for v in (*settings.values(), *settings.get('AdditionalPaths', {}).values())):
        print('warning: GemRB on macOS reads only ASCII paths; install to a folder without accented letters (--out)')
    plist = os.path.splitext(cfg)[0] + '.plist'
    with open(plist, 'wb') as f:
        plistlib.dump(settings, f)
    return plist, settings['GamePath']


def mac_commands(binary, plist, game_dir):
    """The two commands that start the game on macOS. DS1 and DS2 share the domain, so each launch imports its own
    settings. The binary gets the folder itself, not through `open -a`: the installer's GemRB bundle is a folder
    named by its version (gemrb/0.9.5), without .app."""
    return [['/usr/bin/defaults', 'import', MAC_DOMAIN, plist], [binary, game_dir]]


def command_script(binary, plist, game_dir):
    load, run = mac_commands(binary, plist, game_dir)
    return (f'#!/bin/sh\ncd {shlex.quote(os.path.dirname(binary))} || exit 1\n'
            f'{shlex.join(load)} || exit 1\nexec {shlex.join(run)}\n')


def mac_command_text(argv):
    """The .command's text for argv ([binary, '-c', cfg]); writes the plist it imports."""
    return command_script(argv[0], *write_mac_plist(argv[-1]))


def unix_targets(game, home=None, platform=None, env=None):
    """[(path, text maker)] the launcher files for macOS / Linux (pure: the selftest checks it on any OS)."""
    home = home or os.path.expanduser('~')
    platform = platform or sys.platform
    env = os.environ if env is None else env
    if platform == 'darwin':
        return [(os.path.join(home, 'Desktop', TITLES[game] + '.command'), mac_command_text)]
    name = f'dsport-{game}.desktop'
    apps = os.path.join(env.get('XDG_DATA_HOME') or os.path.join(home, '.local', 'share'), 'applications')
    out = [(os.path.join(apps, name), None)]
    if os.path.isdir(os.path.join(home, 'Desktop')):
        out.append((os.path.join(home, 'Desktop', name), None))
    return out


# The Windows launcher starts in the cfg's folder, not GemRB's: a released GemRB (0.9.5) makes CachePath with
# _wmkdir on each prefix, starting with the bare drive "X:", which is EEXIST only when the process's current folder is
# on drive X (else EACCES, "Unable to create cache directory"). The cache sits beside the cfg, so its drive then
# always matches, even with GemRB on C: and the game on D: (upstream gemrb#2625 fixes the engine side).
# That folder then also needs GemRB's Shaders/: 0.9.5's GL driver opens Shaders/*.glsl from the current folder, then
# GemDataPath(), then BinaryPath(), which is empty (LoadFromArgs never copies AbsoluteGemRBPath into the config; still
# so on upstream master 009a63434, 2026-12-11), else it aborts "Cannot initialize shaders" (installer-launcher-shaders).
def copy_shaders(binary, folder):
    """Copy (replace) the Shaders/ beside binary into folder; returns the copy's path, or None when there is none."""
    src, dst = os.path.join(os.path.dirname(binary), 'Shaders'), os.path.join(folder, 'Shaders')
    if not os.path.isdir(src) or os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(dst)):
        return None
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    return dst


def make(game, argv, dirs=None, icon=None):
    """Create or update game's launchers for argv (install.launch_argv: [binary, '-c', cfg] or a `flatpak run`
    argv ending in '-c', cfg); returns their paths. A failure only warns (the game is installed).
    icon: the picture (copy_icon's path); None leaves the system's choice (Windows: gemrb.exe's icon).
    dirs: folders for the launchers instead of the desktop and Start menu / applications folder (the selftest's
    .lnk check); $DS_SHORTCUT_DIR sets one such folder for a whole install run (a test install that must not touch
    the real desktop)."""
    argv = list(argv)
    if os.path.dirname(argv[0]):                          # a binary's path, not a bare command (flatpak)
        argv[0] = os.path.abspath(argv[0])
    argv[-1] = os.path.abspath(argv[-1])                  # the cfg
    binary, cfg = argv[0], argv[-1]
    if dirs is None and os.environ.get('DS_SHORTCUT_DIR'):
        dirs = [os.path.abspath(os.environ['DS_SHORTCUT_DIR'])]
        os.makedirs(dirs[0], exist_ok=True)
    try:
        if os.name == 'nt':
            copy_shaders(binary, os.path.dirname(cfg))
            env = dict(os.environ, DS_LNK_NAME=TITLES[game], DS_LNK_BIN=binary, DS_LNK_DIRS='|'.join(dirs or ()),
                       DS_LNK_ARGS=subprocess.list2cmdline(argv[1:]), DS_LNK_DIR=os.path.dirname(cfg),
                       DS_LNK_ICON=icon or '')
            r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', _PS], env=env,
                               capture_output=True, text=True, check=True)
            return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
        made = []
        targets = unix_targets(game)
        if dirs:
            targets = [(os.path.join(d, os.path.basename(targets[0][0])), targets[0][1]) for d in dirs]
        for path, maker in targets:
            text = (maker or (lambda v: desktop_entry(TITLES[game], v, icon)))(argv)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            os.chmod(path, 0o755)
            made.append(path)
        return made
    except (OSError, subprocess.CalledProcessError) as e:
        print(f'warning: no shortcut made ({getattr(e, "stderr", None) or e})')
        return []


def check_copy_icon():
    """Selftest of copy_icon: the .ico itself on Windows, its largest image as a .png on Linux, nothing on macOS."""
    with tempfile.TemporaryDirectory() as tmp:
        src, cfg = os.path.join(tmp, 'game.ico'), os.path.join(tmp, 'darksun-ds1.cfg')
        ico, png = os.path.join(tmp, 'darksun-ds1.ico'), os.path.join(tmp, 'darksun-ds1.png')
        assert copy_icon(None, cfg, 'win32') is None and copy_icon(None, cfg, 'linux') is None
        images = [(0, 4, b'\x89PNG 4-bit'), (0, 32, b'\x89PNG 32-bit'), (0, 8, b'\x89PNG 8-bit'), (48, 32, b'(bitmap')]
        table, body = struct.pack('<HHH', 0, 1, len(images)), b''
        for width, bpp, image in images:                  # width 0 means 256
            table += struct.pack('<BBBBHHII', width, width, 0, 0, 1, bpp, len(image), 6 + 16 * len(images) + len(body))
            body += image
        with open(src, 'wb') as f:
            f.write(table + body)
        assert copy_icon(src, cfg, 'darwin') is None
        assert copy_icon(src, cfg, 'win32') == ico
        with open(src, 'rb') as a, open(ico, 'rb') as b:
            assert a.read() == b.read()
        assert copy_icon(src, cfg, 'linux') == png
        with open(png, 'rb') as f:
            assert f.read() == b'\x89PNG 32-bit'
        assert copy_icon(None, cfg, 'linux') == png       # the original game is gone: the earlier copy stays in use
        with open(src, 'wb') as f:
            f.write(b'bad')
        assert copy_icon(src, cfg, 'linux') == png        # a damaged .ico only warns


def selftest():
    """Offline: the Linux/macOS launcher paths and texts (written to a temp home), the .desktop quoting."""
    assert desktop_quote('/usr/bin/gemrb') == '/usr/bin/gemrb'
    assert desktop_quote('/home/a b/x$y.cfg') == '"/home/a b/x\\$y.cfg"'
    assert desktop_quote('100%') == '100%%'
    with tempfile.TemporaryDirectory() as home:
        t = unix_targets('ds1', home, 'linux', {})
        assert [p for p, _ in t] == [os.path.join(home, '.local', 'share', 'applications', 'dsport-ds1.desktop')], t
        os.makedirs(os.path.join(home, 'Desktop'))
        t = unix_targets('ds2', home, 'linux', {'XDG_DATA_HOME': os.path.join(home, 'xdg')})
        assert [p for p, _ in t] == [os.path.join(home, 'xdg', 'applications', 'dsport-ds2.desktop'),
                                     os.path.join(home, 'Desktop', 'dsport-ds2.desktop')], t
        t = unix_targets('ds1', home, 'darwin', {})
        assert t == [(os.path.join(home, 'Desktop', TITLES['ds1'] + '.command'), mac_command_text)], t
    e = desktop_entry(TITLES['ds1'], ['/opt/gem rb/gemrb', '-c', '/home/p/.local/share/dsport/darksun-ds1.cfg'])
    assert 'Exec="/opt/gem rb/gemrb" -c /home/p/.local/share/dsport/darksun-ds1.cfg\n' in e, e
    assert 'Path=/opt/gem rb\n' in e, e
    assert 'Icon=' not in e, e
    e = desktop_entry(TITLES['ds1'], ['/usr/bin/gemrb', '-c', '/home/p/a b/darksun-ds1.cfg'], '/home/p/a b/darksun-ds1.png')
    assert '\nIcon=/home/p/a b/darksun-ds1.png\nExec=/usr/bin/gemrb ' in e, e
    check_copy_icon()
    # a Flatpak GemRB (installer-gemrb-flatpak-shortcut): the whole `flatpak run` argv, started in the cfg's folder
    fp = ['flatpak', 'run', '--filesystem=/home/p/Dark Sun', '--command=gemrb', 'org.gemrb.gemrb',
          '-c', '/home/p/Dark Sun/darksun-ds1.cfg']
    e = desktop_entry(TITLES['ds1'], fp)
    assert ('Exec=flatpak run "--filesystem=/home/p/Dark Sun" --command=gemrb org.gemrb.gemrb '
            '-c "/home/p/Dark Sun/darksun-ds1.cfg"\n') in e, e
    assert 'Path=/home/p/Dark Sun\n' in e, e
    if os.name != 'nt':                                   # make() on Linux / macOS keeps a bare argv[0]
        with tempfile.TemporaryDirectory() as tmp:
            for icon in (None, '/x/darksun-ds1.png'):     # the second run updates the first one's file
                made = make('ds1', fp, dirs=[tmp], icon=icon)
                with open(made[0], encoding='utf-8') as f:
                    text = f.read()
                assert 'Exec=flatpak run ' in text and ('Icon=/x/darksun-ds1.png\n' in text) == bool(icon), text
    sup = '/Users/p/Library/Application Support/dsport'   # macOS: the plist and the script, paths with spaces
    s = command_script(f'{sup}/gemrb/0.9.5/Contents/MacOS/gemrb', f'{sup}/darksun-ds1.plist', f'{sup}/ds1')
    assert s == (f"#!/bin/sh\ncd '{sup}/gemrb/0.9.5/Contents/MacOS' || exit 1\n"
                 f"/usr/bin/defaults import org.gemrb.gemrb '{sup}/darksun-ds1.plist' || exit 1\n"
                 f"exec '{sup}/gemrb/0.9.5/Contents/MacOS/gemrb' '{sup}/ds1'\n"), s
    with tempfile.TemporaryDirectory() as tmp:
        cfg = os.path.join(tmp, 'a b', 'darksun-ds1.cfg')
        os.makedirs(os.path.dirname(cfg))
        with open(cfg, 'w', encoding='utf-8') as f:
            f.write(f'# note\nGameType=darksun\nGamePath={sup}/ds1\nSavePath={sup}/saves-ds1\nFullscreen=1\nWidth=1728\n')
        text = mac_command_text([f'{sup}/gemrb', '-c', cfg])
        plist = os.path.join(tmp, 'a b', 'darksun-ds1.plist')
        assert shlex.quote(plist) in text and text.endswith(f"exec '{sup}/gemrb' '{sup}/ds1'\n"), text
        with open(plist, 'rb') as f:
            raw = f.read()
        assert b'<key>GamePath</key>\n\t<string>' + f'{sup}/ds1</string>'.encode() in raw, raw
        assert plistlib.loads(raw) == {
            'GameType': 'darksun', 'GamePath': f'{sup}/ds1', 'Fullscreen': 1, 'Width': 1728, 'SkipIntroVideos': False,
            'TerminateOnClose': True, 'AdditionalPaths': {'SavePath': f'{sup}/saves-ds1'}}, raw
    if os.name == 'nt':                                   # a real .lnk in a temp folder, read back through COM
        with tempfile.TemporaryDirectory() as tmp:
            binary, cfg = os.path.join(tmp, 'gem rb', 'gemrb.exe'), os.path.join(tmp, 'out dir', 'darksun-ds1.cfg')
            out = os.path.dirname(cfg)
            os.makedirs(os.path.join(os.path.dirname(binary), 'Shaders'))
            with open(os.path.join(os.path.dirname(binary), 'Shaders', 'SDLTextureV.glsl'), 'w') as f:
                f.write('new')
            os.makedirs(os.path.join(out, 'Shaders'))     # a stale copy from an earlier --gemrb is replaced
            with open(os.path.join(out, 'Shaders', 'old.glsl'), 'w') as f:
                f.write('old')
            made = make('ds1', [binary, '-c', cfg], dirs=[tmp])
            assert os.listdir(os.path.join(out, 'Shaders')) == ['SDLTextureV.glsl'], os.listdir(out)
            assert copy_shaders(os.path.join(out, 'gemrb.exe'), out) is None   # GemRB's own folder: nothing to copy
            assert made == [os.path.join(tmp, TITLES['ds1'] + '.lnk')], made

            def read_lnk():
                r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                                    '$l = (New-Object -ComObject WScript.Shell).CreateShortcut($env:P); '
                                    '$l.TargetPath; $l.Arguments; $l.WorkingDirectory; $l.IconLocation'],
                                   env=dict(os.environ, P=made[0]), capture_output=True, text=True, check=True)
                return r.stdout.splitlines()
            got = read_lnk()
            assert got == [binary, f'-c "{cfg}"', os.path.dirname(cfg), ',0'], got   # cfg's folder: see make()
            ico = os.path.join(out, 'darksun-ds1.ico')    # a second run gives the existing .lnk its icon
            assert make('ds1', [binary, '-c', cfg], dirs=[tmp], icon=ico) == made
            assert read_lnk()[3] == ico + ',0', read_lnk()
            make('ds1', [binary, '-c', cfg], dirs=[tmp])  # and one without an icon goes back to gemrb.exe's
            assert read_lnk()[3] == ',0', read_lnk()
    print('shortcut selftest: ok')


if __name__ == '__main__':
    if sys.argv[1:] != ['--selftest']:
        sys.exit(__doc__.rsplit('usage: ', 1)[1])
    selftest()
