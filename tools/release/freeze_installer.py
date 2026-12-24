r"""Freeze the installer: a release folder whose install.exe (install on Linux/macOS) needs no Python on the player's PC.

usage: freeze_installer.py [--out DIR] [--art-root DIR]

Output (default <OUT>/release/dsport-installer-<platform>, OUT from paths.py):
  install.exe        PyInstaller one-folder bootloader (tools/release/frozen_main.py): runs tools/install.py
  _internal/         Python 3.13 runtime, the standard-library modules the tools import, numpy, Pillow
  tools/ gemrb/ patches/ COPYING LICENSES/ README.md   copied from this checkout (sources the converter reads)
  vcruntime/         Windows: Microsoft's Visual C++ runtime for GemRB (shortcut.ensure_vc_runtime)
  art/...                                              approved art from disk (tools/release/shipped_art.py); in a worktree
                                                       each entry the worktree lacks comes from main
One-folder, not one-file: it starts without unpacking to %TEMP% and trips fewer antivirus heuristics.

Why the tools stay .py beside the exe instead of frozen into it: the build reads its own sources
(build_game._rules_data scans tools/*.py), install.py starts dump_records.py through sys.executable, and
build_game's ProcessPoolExecutor spawns workers; frozen_main.py makes the exe behave as Python for scripts in
tools/, so all three work unchanged and CHECKOUT (paths.py) is the release folder.

Which modules go into _internal: every standard-library module (and `from <pkg> import <sub>` submodule) that any
tools/ file imports, found with ast, plus numpy and Pillow. PyInstaller follows their own imports. A new stdlib
import in a tool is picked up on the next freeze; no list to maintain.

Tooling: PyInstaller (PINS below) in its own venv at <OUT>/freeze/venv, made with uv from the same Python as the
dev venv; nothing is installed into .venv. PyInstaller is GPL-2.0 with its bootloader exception: the frozen app may
carry any licence (https://pyinstaller.org/en/stable/license.html). numpy is BSD-3-Clause, Pillow MIT-CMU (HPND);
their licence files ship inside _internal (*.dist-info).
Linux and macOS: run this script on that OS (PyInstaller does not cross-compile): see multi-platform-builds.
"""
import argparse, ast, glob, os, re, shutil, subprocess, sys, sysconfig

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import paths
import shipped_art
import shortcut

PINS = ('pyinstaller==6.22.3', 'numpy==2.5.5', 'pillow==13.0.0')
EXTRA = ('numpy', 'PIL', 'PIL.Image')                      # third-party roots the tools use
COPY = ('tools', 'gemrb', 'patches', 'COPYING', 'LICENSES', 'README.md')
SKIP_ART_FILES = ('.ds_store', 'thumbs.db', 'desktop.ini')
SKIP_DIRS = ('__pycache__', 'blender', 'hooks', 'tracy')   # dev-only parts of tools/ (Blender scripts, Claude hooks)


def art_roots(art_root=None):
    """Folders to look for each shipped art entry in, first hit wins: only art_root if given, else this checkout,
    then main (a worktree has the tracked art folders but not the untracked ones)."""
    if art_root:
        return [os.path.abspath(art_root)]
    return list(dict.fromkeys(os.path.abspath(p) for p in (paths.CHECKOUT, paths.MAIN)))


def shipped_art_entries(entries=None):
    """Approved art/ paths from tools/release/shipped_art.py (folders or files, '/'-separated)."""
    items = shipped_art.SHIPPED_ART if entries is None else entries
    if not items:
        sys.exit('tools/release/shipped_art.py: SHIPPED_ART must be non-empty')
    out = []
    for raw in items:
        if not isinstance(raw, str):
            sys.exit(f'tools/release/shipped_art.py: entry must be a string, got {raw!r}')
        rel = raw.replace('\\', '/').strip().rstrip('/')
        parts = rel.split('/')
        if not rel or os.path.isabs(rel) or '..' in parts or parts[0] != 'art' or len(parts) < 2:
            sys.exit(f'tools/release/shipped_art.py: invalid art entry {raw!r} (must be a relative path under art/)')
        out.append(rel)
    return out


def shipped_art_files(art_root=None, entries=None):
    """(rel_path, abs_path) pairs for every approved art file from disk (never git).
    Each entry comes whole from the first of art_roots() that has it, never mixed from two.
    Exits if any listed folder or file is missing or if a listed folder holds no files."""
    roots = art_roots(art_root)
    seen, problems = {}, []
    for entry in shipped_art_entries(entries):
        root = next((r for r in roots if os.path.exists(os.path.join(r, *entry.split('/')))), None)
        if root is None:
            problems.append(f'{entry}: missing under {" and ".join(roots)}')
            continue
        src = os.path.join(root, *entry.split('/'))
        if os.path.isfile(src):
            seen[entry] = src
        else:
            found = []
            for dp, dn, fn in os.walk(src):
                dn[:] = sorted(d for d in dn if d != '__pycache__')
                for f in sorted(fn):
                    if f.lower() in SKIP_ART_FILES:
                        continue
                    full = os.path.join(dp, f)
                    found.append((os.path.relpath(full, root).replace(os.sep, '/'), full))
            if not found:
                problems.append(f'{entry}: folder is empty under {root}')
            for rel, full in found:
                seen[rel] = full
        print(f'shipped art: {entry} from {root}')
    if problems:
        sys.exit('shipped art missing or empty (from tools/release/shipped_art.py):\n  ' + '\n  '.join(problems))
    return sorted(seen.items())


def platform_tag():
    return {'win32': 'windows', 'darwin': 'macos'}.get(sys.platform, 'linux')


def tool_imports(root=TOOLS):
    """Dotted module names imported anywhere under root: `import a.b` -> a.b, `from a import b` -> a and a.b."""
    found = set()
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if not f.endswith('.py'):
                continue
            tree = ast.parse(open(os.path.join(dp, f), encoding='utf-8').read())
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    found.update(a.name for a in n.names)
                elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                    found.add(n.module)
                    found.update(f'{n.module}.{a.name}' for a in n.names if a.name != '*')
    return found


def hidden_imports(py):
    """The tools' stdlib and numpy/Pillow imports that exist for the freezing Python `py` (drops fcntl on Windows,
    msvcrt/winreg elsewhere, and `from x import name` where name is not a module)."""
    names = sorted(m for m in tool_imports() | set(EXTRA)
                   if m.split('.')[0] in sys.stdlib_module_names or m.split('.')[0] in ('numpy', 'PIL'))
    probe = ('import importlib.util, sys\n'
             'for m in sys.argv[1:]:\n'
             '    try:\n'
             '        if importlib.util.find_spec(m): print(m)\n'
             '    except (ImportError, ValueError): pass\n')
    r = subprocess.run([py, '-c', probe, *names], capture_output=True, text=True, check=True)
    return r.stdout.split()


def venv_python(venv):
    return os.path.join(venv, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(venv, 'bin', 'python')


def ensure_venv(venv):
    py = venv_python(venv)
    if not os.path.exists(py):
        subprocess.run(['uv', 'venv', venv, '--python', sys.executable], check=True)
    subprocess.run(['uv', 'pip', 'install', '--python', py, *PINS], check=True)
    return py


def copy_sources(dest, art_root=None, art_files=None):
    def ignore(d, names):
        return [n for n in names if n in SKIP_DIRS or n.endswith(('.pyc', '.pyo'))]
    for name in COPY:
        src = os.path.join(paths.CHECKOUT, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dest, name), ignore=ignore)
        elif os.path.isfile(src):
            shutil.copy2(src, dest)
    for rel, src in (shipped_art_files(art_root) if art_files is None else art_files):
        out = os.path.join(dest, *rel.split('/'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copy2(src, out)


def vc_runtime_source():
    """The folder to take shortcut.VC_RUNTIME from: the newest redistributable x64 set of a Visual Studio on this PC,
    else System32 (where Microsoft's redistributable installer puts the same files)."""
    found = []
    for root in (os.environ.get('ProgramFiles', ''), os.environ.get('ProgramFiles(x86)', '')):
        for d in glob.glob(os.path.join(glob.escape(root), 'Microsoft Visual Studio', '*', '*', 'VC', 'Redist', 'MSVC',
                                        '*', 'x64', 'Microsoft.VC*.CRT')) if root else ():
            version = os.path.basename(os.path.dirname(os.path.dirname(d)))
            if re.fullmatch(r'[0-9.]+', version) and not shortcut.missing_vc_runtime(d):
                found.append(([int(n) for n in version.split('.') if n], d))
    if found:
        return max(found)[1]
    system = os.path.join(os.environ['SystemRoot'], 'System32')
    if shortcut.missing_vc_runtime(system):
        sys.exit(f'no {", ".join(shortcut.VC_RUNTIME)} to ship: install {shortcut.VC_RUNTIME_URL} and freeze again')
    return system


def copy_vc_runtime(dest):
    """Windows: put GemRB's Visual C++ runtime into dest/vcruntime (a new Windows has none; never into GemRB)."""
    src, out = vc_runtime_source(), os.path.join(dest, os.path.basename(shortcut.VC_RUNTIME_DIR))
    os.makedirs(out)
    for n in shortcut.VC_RUNTIME:
        shutil.copy2(os.path.join(src, n), os.path.join(out, n))
    print(f'Visual C++ runtime from {src}')


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', help='release folder to write (replaced)')
    ap.add_argument('--art-root', metavar='DIR',
                    help='the only folder to take art/ from (default: this checkout, and main for each entry '
                         'this checkout lacks)')
    a = ap.parse_args(argv)
    art_files = shipped_art_files(a.art_root)
    name = f'dsport-installer-{platform_tag()}'
    dest = os.path.abspath(a.out or os.path.join(paths.OUT, 'release', name))
    freeze = os.path.join(paths.OUT, 'freeze')
    py = ensure_venv(os.path.join(freeze, 'venv'))
    hidden = hidden_imports(py)
    print(f'{len(hidden)} hidden imports: {" ".join(hidden)}')
    if os.path.exists(dest):
        shutil.rmtree(dest)
    cmd = [py, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--console', '--name', 'install',
           '--distpath', os.path.dirname(dest), '--workpath', os.path.join(freeze, 'work'),
           '--specpath', freeze, '--exclude-module', 'tkinter']
    for m in hidden:
        cmd += ['--hidden-import', m]
    subprocess.run(cmd + [os.path.join(HERE, 'frozen_main.py')], check=True)
    os.replace(os.path.join(os.path.dirname(dest), 'install'), dest)
    copy_sources(dest, a.art_root, art_files=art_files)
    if os.name == 'nt':
        copy_vc_runtime(dest)
    print(f'frozen installer: {dest} ({len(art_files)} art files)')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
