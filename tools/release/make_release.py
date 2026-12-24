r"""Build the player release zip for this platform from the repo (one repo; a release is a zip built from it).

usage: make_release.py <version> [--installer DIR] [--out DIR] [--allow-dirty] [--test-gemrb DIR] [--art-root DIR]

Writes <OUT>/release/dsport-<version>-<platform>.zip (OUT from paths.py) holding one folder
dsport-<version>-<platform>/ with:
  install.exe, _internal/   the frozen installer (freeze_installer.py; --installer reuses a folder it made)
  tools/                    only the tools the installer runs: the import closure of ENTRIES (plus scripts they
                            start by name and the data files they name), from git-tracked files
  gemrb/                    GUIScripts, override, BAF sources and the other inputs Stage B compiles (git-tracked)
  art/...                   approved art from the maintainer's disk (tools/release/shipped_art.py, never git)
  COPYING, LICENSES/        licences; the README's licence section is copied from README.md (the source of truth)
  README.md                 the player README (tools/release/README-player.md + that licence section)
  VERSION, MANIFEST.txt     version, commit and platform; every file's SHA-256 and size
Never in it: .okf/, tests/, the harness and other dev tools, work/, extract/, ref/, build/, the old test voice pack
(dropped, task drop-test-voice-pack; never shipped or fetched) and any Dark
Sun data; check_contents() refuses the zip if one slips in.
A test bundle (--test-gemrb DIR, version label such as 0.0.0-launchertest): its README opens with the install
command that names DIR (our ship build, gemrb-build/ship-install, until GemRB 0.9.6 is out), and VERSION records
DIR. The GemRB itself is never in the zip.
PyInstaller does not cross-compile: run this on each platform for its zip (multi-platform-builds).
"""
import argparse, ast, datetime, hashlib, os, re, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
import paths
import freeze_installer
import gemrb_fetch

ENTRIES = ('install.py',)              # what install.exe runs; every other tool comes in by import or by name
TOP_FILES = ('COPYING',)
TOP_DIRS = ('gemrb', 'LICENSES', 'patches')   # git-tracked; approved art/ folders come from disk via shipped_art.py
# Checked on the final file list (lower-cased, '/'-separated, relative to the release folder)
FORBIDDEN_DIRS = ('.okf', 'tests', 'work', 'extract', 'ref', 'build', '.claude', '.venv', 'voices')
FORBIDDEN_TOOLS = ('harness.py', 'session.py', 'workers.py', 'workers_api.py', 'kb.py', 'run_capture.ps1',
                   'okf_tasks.py', 'receipt.py', 'play2scenario.py')
FORBIDDEN_EXT = ('.gff', '.voc', '.tlk', '.bif', '.bifc', '.cre', '.itm', '.spl', '.are', '.wed', '.tis', '.mos',
                 '.dlg', '.bcs', '.sto', '.wav', '.ogg')   # not .zip: _internal holds base_library.zip
DARK_SUN_NAMES = ('dsun.exe', 'gpldata.gff', 'resource.gff', 'segobjex.gff', 'objex.gff')


def git(*args):
    return subprocess.run(['git', '-C', paths.CHECKOUT, *args], capture_output=True, text=True,
                          check=True).stdout


def tracked(prefix):
    """Git-tracked files under prefix ('tools/', 'gemrb/', ...), '/'-separated."""
    return [p for p in git('ls-files', '-z', '--', prefix).split('\0') if p]


def tool_module_files():
    """Map of an importable top-level name (module or package dir under tools/) to its tracked files."""
    mods = {}
    for p in tracked('tools/'):
        rel = p[len('tools/'):]
        head = rel.split('/')[0]
        name = head[:-3] if head.endswith('.py') and '/' not in rel else head
        mods.setdefault(name, []).append(p)
    return mods


def _imports_and_names(src):
    """Top-level names a file imports, and the string constants that are a bare file name ('x.py', 'y.txt')."""
    tree = ast.parse(src)
    imp, strs = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imp.update(a.name.split('.')[0] for a in n.names)
            imp.update(a.name.split('.')[1] for a in n.names if '.' in a.name)   # `import plain.baf` -> baf too
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            imp.add(n.module.split('.')[0])
            imp.update(a.name for a in n.names)            # `from translate import x` with x a module
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r'[\w.-]+\.\w+', n.value):
            strs.add(n.value)     # a whole constant naming a file (os.path.join(HERE, 'x.py')), not prose
    return imp, strs


def needed_tools():
    """Tracked tools/ files the installer needs: import closure of ENTRIES; a package dir comes whole (its
    modules import each other by name); a '<name>.py' or data file named in a kept file's string comes too
    (install.py starts dump_records.py by path, portraits.py reads portrait_genders.txt)."""
    mods = tool_module_files()
    by_base = {os.path.basename(p): p for p in tracked('tools/') if p.count('/') == 1}
    keep, todo = set(), [f'tools/{e}' for e in ENTRIES]
    while todo:
        p = todo.pop()
        if p in keep:
            continue
        keep.add(p)
        if not p.endswith('.py'):
            continue
        imp, strs = _imports_and_names(open(os.path.join(paths.CHECKOUT, p), encoding='utf-8').read())
        for name in imp:
            todo.extend(mods.get(name, ()))
        for s in strs:
            if s in by_base:
                todo.append(by_base[s])
    return sorted(keep)


def rules_reads(files):
    """rules.<NAME> names read in these .py files (build_game._rules_data scans every file under tools/)."""
    used = set()
    for p in files:
        if p.endswith('.py') and not p.endswith('/rules.py'):
            used.update(re.findall(r'\brules\.([A-Za-z_]\w*)',
                                   open(os.path.join(paths.CHECKOUT, p), encoding='utf-8').read()))
    return used


def check_rules_data(kept):
    """Pruning tools/ must not change what build_game._rules_data exports, or the release would build different
    rule tables than a checkout. Only module-level assignments of rules.py count (that is what it exports)."""
    tree = ast.parse(open(os.path.join(TOOLS, 'rules.py'), encoding='utf-8').read())
    data = {t.id for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]) if isinstance(t, ast.Name)}
    lost = (rules_reads(tracked('tools/')) - rules_reads(kept)) & data
    if lost:
        sys.exit(f'pruned tools drop rules data the build exports: {sorted(lost)}; add their reader to ENTRIES')


def licence_section():
    text = open(os.path.join(paths.CHECKOUT, 'README.md'), encoding='utf-8').read()
    m = re.search(r'^## Licensing\n.*?(?=^## |\Z)', text, re.S | re.M)
    if not m:
        sys.exit('README.md has no "## Licensing" section')
    return m.group(0).rstrip() + '\n'


def check_test_gemrb(root):
    """What --test-gemrb names, as VERSION records it; exits unless the installer would accept that GemRB."""
    v = gemrb_fetch.version_of(root)
    if not gemrb_fetch.new_enough(root, v):
        sys.exit(f'--test-gemrb {root}: GemRB {gemrb_fetch.describe(root, v)}; the installer would refuse it')
    return f'{root} (GemRB {gemrb_fetch.describe(root, v)})'


def test_section(test_gemrb):
    """The README's first section in a test bundle: how to install with the GemRB under test ('' in a release)."""
    if not test_gemrb:
        return ''
    exe = r'.\install.exe' if os.name == 'nt' else './install'
    return ('## Test build: install with this command\n'
            'This is a test package, not a release. In a terminal opened in this folder, run:\n\n'
            f'```\n{exe} --gemrb "{test_gemrb}"\n```\n\n'
            'It must run on that GemRB build, so do not start the installer without `--gemrb`.\n\n')


def player_readme(version, test_gemrb=None):
    body = open(os.path.join(HERE, 'README-player.md'), encoding='utf-8').read()
    first = '## What you need\n'
    if body.count(first) != 1:
        sys.exit(f'README-player.md must have one "{first.strip()}" heading')
    body = body.replace('{version}', version).replace(first, test_section(test_gemrb) + first)
    return body.rstrip() + '\n\n' + licence_section()


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def all_files(root):
    out = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            out.append(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/'))
    return sorted(out)


def check_contents(files):
    """Problems in a release file list (relative '/' paths); empty when clean."""
    bad = []
    for p in files:
        low = p.lower()
        parts = low.split('/')
        if any(d in parts[:-1] for d in FORBIDDEN_DIRS) or parts[0] in FORBIDDEN_DIRS:
            bad.append(f'{p}: dev or game-data folder')
        elif parts[0] == 'tools' and parts[-1] in FORBIDDEN_TOOLS:
            bad.append(f'{p}: dev tool')
        elif parts[-1] in DARK_SUN_NAMES or low.endswith(FORBIDDEN_EXT) or 'rpg voice' in low:
            bad.append(f'{p}: game data or voice pack')
    return bad


def stage(dest, installer, version, test_gemrb=None, art_root=None, art_files=None):
    """Fill dest from the frozen installer folder, git-tracked sources and approved art from disk."""
    for name in os.listdir(installer):                       # install.exe, _internal/ (freeze's copies left out)
        if name in ('tools', 'gemrb', 'patches', 'art', 'COPYING', 'LICENSES', 'README.md'):
            continue
        src = os.path.join(installer, name)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, os.path.join(dest, name))
    kept = needed_tools()
    check_rules_data(kept)
    art_list = freeze_installer.shipped_art_files(art_root) if art_files is None else art_files
    files = kept + [p for d in TOP_DIRS for p in tracked(d + '/')] + [f for f in TOP_FILES]
    for p in files:
        out = os.path.join(dest, *p.split('/'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copy2(os.path.join(paths.CHECKOUT, *p.split('/')), out)
    for rel, src in art_list:
        out = os.path.join(dest, *rel.split('/'))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copy2(src, out)
    with open(os.path.join(dest, 'README.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(player_readme(version, test_gemrb))
    commit = git('rev-parse', 'HEAD').strip()
    with open(os.path.join(dest, 'VERSION'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'dsport {version}\ncommit {commit}\nplatform {freeze_installer.platform_tag()}\n'
                f'built {datetime.date.today().isoformat()}\n'
                + (f'test build for {check_test_gemrb(test_gemrb)}\n' if test_gemrb else ''))
    lines = [f'{sha256(os.path.join(dest, p))}  {os.path.getsize(os.path.join(dest, p))}  {p}'
             for p in all_files(dest)]
    with open(os.path.join(dest, 'MANIFEST.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('# sha256  size  path (every file in this folder but MANIFEST.txt)\n' + '\n'.join(lines) + '\n')
    return kept


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('version', help='release version, e.g. 0.1.0 (goes in the zip name and VERSION)')
    ap.add_argument('--installer', help='use this freeze_installer.py output instead of freezing again')
    ap.add_argument('--out', help='folder for the zip (default <OUT>/release)')
    ap.add_argument('--allow-dirty', action='store_true',
                    help='build even if tracked files have uncommitted changes (VERSION then names a commit '
                         'that does not match the contents)')
    ap.add_argument('--test-gemrb', metavar='DIR',
                    help='make a test bundle: its README tells the tester to install with --gemrb DIR')
    ap.add_argument('--art-root', metavar='DIR',
                    help='the only folder to take art/ from (default: this checkout, and main for each entry '
                         'this checkout lacks)')
    a = ap.parse_args(argv)
    if a.test_gemrb:
        a.test_gemrb = os.path.abspath(a.test_gemrb)
        check_test_gemrb(a.test_gemrb)
    if not re.fullmatch(r'[0-9A-Za-z][0-9A-Za-z.+-]*', a.version):
        sys.exit(f'bad version {a.version!r}: letters, digits, . + - only')
    if git('status', '--porcelain', '--untracked-files=no').strip() and not a.allow_dirty:
        sys.exit('tracked files have uncommitted changes: commit them, or pass --allow-dirty')
    art_files = freeze_installer.shipped_art_files(a.art_root)
    name = f'dsport-{a.version}-{freeze_installer.platform_tag()}'
    outdir = os.path.abspath(a.out or os.path.join(paths.OUT, 'release'))
    os.makedirs(outdir, exist_ok=True)
    installer = a.installer
    if not installer:
        installer = os.path.join(outdir, f'dsport-installer-{freeze_installer.platform_tag()}')
        freeze_args = ['--out', installer] + (['--art-root', a.art_root] if a.art_root else [])
        freeze_installer.main(freeze_args)
    exe = 'install.exe' if os.name == 'nt' else 'install'
    if not os.path.isfile(os.path.join(installer, exe)):
        sys.exit(f'{installer} has no {exe}: not a freeze_installer.py output')
    tmp = tempfile.mkdtemp(prefix='dsport-release-', dir=outdir)
    try:
        dest = os.path.join(tmp, name)
        os.makedirs(dest)
        kept = stage(dest, installer, a.version, a.test_gemrb, a.art_root, art_files=art_files)
        files = all_files(dest)
        bad = check_contents(files)
        if bad:
            sys.exit('release refused, it would ship:\n  ' + '\n  '.join(bad[:40]))
        zpath = os.path.join(outdir, name + '.zip')
        part = zpath + '.part'
        with zipfile.ZipFile(part, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for p in files:
                z.write(os.path.join(dest, *p.split('/')), f'{name}/{p}')
        os.replace(part, zpath)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'{len(files)} files ({len(kept)} of {len(tracked("tools/"))} tracked tools, {len(art_files)} art), '
          f'{os.path.getsize(zpath) / 1e6:.1f} MB: {zpath}')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
