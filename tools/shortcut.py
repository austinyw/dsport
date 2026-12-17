r"""Launchers for the installed game (installer-player-defaults): each runs install.launch_argv, <gemrb binary> -c <cfg>
or, for a Flatpak GemRB, flatpak run --filesystem=<dir>... --command=gemrb <app-id> -c <cfg>.

Windows: a .lnk on the desktop and in the Start menu (Programs), made through PowerShell's WScript.Shell.
Linux:   a .desktop file in $XDG_DATA_HOME/applications (the menu), copied to ~/Desktop when it exists.
macOS:   a .command script on ~/Desktop (double-click runs it in Terminal).
Re-running the installer overwrites them in place.

usage: shortcut.py --selftest
"""
import os, shlex, shutil, subprocess, sys, tempfile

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
    """The launcher's start folder on Linux / macOS: a GemRB binary's own folder (unchanged since
    installer-player-defaults), else (a bare command: `flatpak run ...`) the cfg's folder, which every Flatpak
    install shares into the sandbox (install.flatpak_shares), so flatpak keeps it as the sandbox's current folder."""
    return os.path.dirname(argv[0]) or os.path.dirname(argv[-1])


def desktop_entry(title, argv):
    return ('[Desktop Entry]\nType=Application\nVersion=1.0\n'
            f'Name={title}\nComment=Dark Sun for GemRB\n'
            f'Exec={" ".join(desktop_quote(a) for a in argv)}\n'
            f'Path={start_dir(argv)}\nTerminal=false\nCategories=Game;RolePlaying;\n')


def command_script(argv):
    return f'#!/bin/sh\ncd {shlex.quote(start_dir(argv))} || exit 1\nexec {shlex.join(argv)}\n'


def unix_targets(game, home=None, platform=None, env=None):
    """[(path, text maker)] the launcher files for macOS / Linux (pure: the selftest checks it on any OS)."""
    home = home or os.path.expanduser('~')
    platform = platform or sys.platform
    env = os.environ if env is None else env
    if platform == 'darwin':
        return [(os.path.join(home, 'Desktop', TITLES[game] + '.command'), command_script)]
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


def make(game, argv, dirs=None):
    """Create or update game's launchers for argv (install.launch_argv: [binary, '-c', cfg] or a `flatpak run`
    argv ending in '-c', cfg); returns their paths. A failure only warns (the game is installed).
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
                       DS_LNK_ARGS=subprocess.list2cmdline(argv[1:]), DS_LNK_DIR=os.path.dirname(cfg))
            r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', _PS], env=env,
                               capture_output=True, text=True, check=True)
            return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
        made = []
        targets = unix_targets(game)
        if dirs:
            targets = [(os.path.join(d, os.path.basename(targets[0][0])), targets[0][1]) for d in dirs]
        for path, maker in targets:
            text = (maker or (lambda v: desktop_entry(TITLES[game], v)))(argv)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            os.chmod(path, 0o755)
            made.append(path)
        return made
    except (OSError, subprocess.CalledProcessError) as e:
        print(f'warning: no shortcut made ({getattr(e, "stderr", None) or e})')
        return []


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
        assert t == [(os.path.join(home, 'Desktop', TITLES['ds1'] + '.command'), command_script)], t
    e = desktop_entry(TITLES['ds1'], ['/opt/gem rb/gemrb', '-c', '/home/p/.local/share/dsport/darksun-ds1.cfg'])
    assert 'Exec="/opt/gem rb/gemrb" -c /home/p/.local/share/dsport/darksun-ds1.cfg\n' in e, e
    assert 'Path=/opt/gem rb\n' in e, e
    # a Flatpak GemRB (installer-gemrb-flatpak-shortcut): the whole `flatpak run` argv, started in the cfg's folder
    fp = ['flatpak', 'run', '--filesystem=/home/p/Dark Sun', '--command=gemrb', 'org.gemrb.gemrb',
          '-c', '/home/p/Dark Sun/darksun-ds1.cfg']
    e = desktop_entry(TITLES['ds1'], fp)
    assert ('Exec=flatpak run "--filesystem=/home/p/Dark Sun" --command=gemrb org.gemrb.gemrb '
            '-c "/home/p/Dark Sun/darksun-ds1.cfg"\n') in e, e
    assert 'Path=/home/p/Dark Sun\n' in e, e
    if os.name != 'nt':                                   # make() on Linux / macOS keeps a bare argv[0]
        with tempfile.TemporaryDirectory() as tmp:
            made = make('ds1', fp, dirs=[tmp])
            with open(made[0], encoding='utf-8') as f:
                assert 'Exec=flatpak run ' in f.read(), made
    s = command_script(['/Applications/GemRB.app/Contents/MacOS/GemRB', '-c',
                        '/Users/p/Library/Application Support/x.cfg'])
    assert s.endswith("exec /Applications/GemRB.app/Contents/MacOS/GemRB -c "
                      "'/Users/p/Library/Application Support/x.cfg'\n"), s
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
            r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                                '$l = (New-Object -ComObject WScript.Shell).CreateShortcut($env:P); '
                                '$l.TargetPath; $l.Arguments; $l.WorkingDirectory'],
                               env=dict(os.environ, P=made[0]), capture_output=True, text=True, check=True)
            got = r.stdout.splitlines()
            assert got == [binary, f'-c "{cfg}"', os.path.dirname(cfg)], got   # cfg's folder: see make()
    print('shortcut selftest: ok')


if __name__ == '__main__':
    if sys.argv[1:] != ['--selftest']:
        sys.exit(__doc__.rsplit('usage: ', 1)[1])
    selftest()
