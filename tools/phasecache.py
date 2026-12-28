"""On-disk reuse of a partial Stage A's whole phases that no region changes: `ui-art` (both games) and DS1's `audio`
(task partial-stage-a-reuse-ui-art-audio).

run(game, name, fn, src) calls fn(src), which writes files into the Stage A folder `src`, or puts back what an earlier
call wrote and returned. An entry is reused while everything the call could see is unchanged:
- **code**: the source of fn and the tools/ modules it names, with all they import (buildstamp.build_modules), the
  Python, numpy and Pillow versions, the plain values fn names (DS1_DATA, ...) and the environment variables those
  modules read;
- **files read**: recorded while fn runs (a Python audit hook sees every open), compared by content. So a new input
  needs no list to be kept up to date. What the hook cannot see is in the key instead: files *looked for* and not
  found (the names in the game folders and in PROBES) and the programs fn may start (`programs`, by content);
- a call that does something this cannot replay (writes outside src, reads or replaces an earlier phase's file, starts
  a program not named) is not stored, and the build log says why.

An entry is a folder with copies of the files (never links: Stage A rewrites files in place) and `entry.bin`, which
holds their SHA-256; a hit checks them, so a damaged entry only costs a normal run.

DS_PHASE_CACHE: 'on' (the default; used only by a partial Stage A), 'off', or 'verify' (run fn anyway and stop if a
stored entry for the same input differs).
DS_PHASE_CACHE_DIR: the folder (default: the main checkout's work/phase-cache, shared by all worktrees).

usage: phasecache.py --selftest
"""
import dis, hashlib, inspect, os, re, shutil, sys, tempfile, time, types
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diskspace, paths
from translate import dialogcache

FORMAT = 1                 # raise when the entry layout changes
KEEP = 3                   # entries kept per game and phase, the most recently used (DS1's audio is about 0.5 GB)
MIN_FREE = 10              # GB: store nothing on a fuller drive
THREADS = 8
TOOLS = os.path.dirname(os.path.abspath(__file__))
# repo folders where the UI tools use a file if it exists (portraits.py looks in the main checkout too)
PROBES = [os.path.join(base, 'art', d) for base in dict.fromkeys((paths.CHECKOUT, paths.MAIN))
          for d in ('ui3d', 'portraits', 'portraits-game', 'ui-kit')]
ENV = re.compile(r"""environ(?:\.get\(|\[)\s*['"](\w+)""")
_WRITE = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_LIBRARY = tuple(os.path.normcase(os.path.abspath(p)) + os.sep for p in {sys.prefix, sys.base_prefix})
_recorder = None           # the Recorder of the call being recorded; the audit hook, once added, cannot be removed
_hooked = False


def mode():
    m = os.environ.get('DS_PHASE_CACHE') or 'on'
    if m not in ('on', 'off', 'verify'):
        raise SystemExit(f'DS_PHASE_CACHE={m}: use on, off or verify')
    return m


def _sha(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _name(path):
    """How a path is stored: from the checkout as '@/...', so worktrees share entries."""
    rel = os.path.relpath(path, paths.CHECKOUT) if _under(path, paths.CHECKOUT) else None
    return '@/' + rel.replace(os.sep, '/') if rel else path


def _path(name):
    return os.path.join(paths.CHECKOUT, *name[2:].split('/')) if name.startswith('@/') else name


def _under(path, folder):
    return os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(os.path.abspath(folder)) + os.sep)


class Recorder:
    """What a call opened: `reads` (absolute paths), and `bad`, the reasons it cannot be replayed."""

    def __init__(self, src, before, programs, folders):
        self.src, self.before, self.programs, self.folders = src, before, programs, folders
        self.reads, self.bad = set(), set()
        tempfile.gettempdir()              # found now: its first call opens a file, so in the hook it waits for itself

    def event(self, event, args):
        if event == 'open':
            path, _mode, flags = args
            if isinstance(path, bytes):
                path = os.fsdecode(path)
            if isinstance(path, str) and path.lower() not in ('nul', os.devnull):
                self.opened(os.path.abspath(path), bool((flags or 0) & _WRITE))
        elif event == 'subprocess.Popen':
            cmd = args[1] if isinstance(args[1], str) else ' '.join(map(str, args[1]))
            if not any(p in cmd for p in self.programs):
                self.bad.add(f'starts {cmd[:80]}')

    def opened(self, path, write):
        if _under(path, self.src):
            rel = os.path.relpath(path, self.src).replace(os.sep, '/')
            if rel in self.before:
                self.bad.add(f'{"replaces" if write else "reads"} {rel} of an earlier phase')
        elif _under(path, tempfile.gettempdir()) and not any(_under(path, d) for d in self.folders):
            pass                           # fn's own scratch files
        elif write:
            if not path.endswith('.pyc') and '__pycache__' not in path:
                self.bad.add(f'writes {path}')
        elif not (os.path.normcase(path).startswith(_LIBRARY) or path.endswith(('.py', '.pyc'))):
            self.reads.add(path)


def _hook(event, args):
    r = _recorder
    if r is not None and event in ('open', 'subprocess.Popen'):
        try:
            r.event(event, args)
        except Exception as e:             # an exception here would make the open itself fail
            r.bad.add(f'{event}: {e!r}')


def _names(code):
    """The globals the code reads (co_names holds attribute names too)."""
    out = {i.argval for i in dis.get_instructions(code) if i.opname in ('LOAD_GLOBAL', 'LOAD_NAME')}
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            out |= _names(c)
    return out


def sees(fn):
    """(tools/ module files, {name: plain value}, sources) of what fn's code names, its own module's functions too."""
    files, values, sources, todo, seen = set(), {}, [], [fn], set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        sources.append(inspect.getsource(f).replace('\r\n', '\n'))
        for n in sorted(_names(f.__code__)):
            v = f.__globals__.get(n)
            if isinstance(v, types.ModuleType):
                path = getattr(v, '__file__', None)
                if path and _under(path, TOOLS):
                    files.add(os.path.relpath(path, paths.CHECKOUT).replace(os.sep, '/'))
            elif isinstance(v, types.FunctionType):
                if v.__globals__ is f.__globals__:
                    todo.append(v)
                else:
                    files.add(os.path.relpath(inspect.getsourcefile(v), paths.CHECKOUT).replace(os.sep, '/'))
            elif isinstance(v, (str, int, float, tuple, list, dict)):
                values[n] = repr(v)
    return files, values, sorted(sources)


def _dlls(program):
    """The DLLs beside a Windows program (FluidSynth's synthesizer is one)."""
    d = os.path.dirname(program)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith('.dll')] \
        if program.lower().endswith('.exe') else []


def _listing(folder):
    out = []
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        out += [os.path.relpath(os.path.join(root, f), folder).replace(os.sep, '/') for f in sorted(files)]
    return out


def key(fn, programs, folders):
    """(the entry's key, the code files it covers)."""
    import buildstamp, numpy, PIL
    files, values, sources = sees(fn)
    code = sorted(f for f in buildstamp.build_modules(entries=tuple(files))
                  if os.path.isfile(os.path.join(paths.CHECKOUT, f)))
    env = set()
    for f in code:
        if f != 'tools/paths.py':          # its settings are paths, seen as values and as files read
            with open(os.path.join(paths.CHECKOUT, f), encoding='utf-8') as fh:
                env |= set(ENV.findall(fh.read()))
    seen = (FORMAT, dialogcache.code_hash(code), numpy.__version__, PIL.__version__, sources, sorted(values.items()),
            [(n, os.environ.get(n)) for n in sorted(env)],
            [(p, _sha(p)) for q in programs for p in [q] + _dlls(q)],
            [(_name(d), sorted(os.listdir(d)) if os.path.isdir(d) else None) for d in folders],
            [(_name(d), _listing(d)) for d in PROBES])
    code.append(os.path.relpath(inspect.getsourcefile(fn), paths.CHECKOUT))
    return hashlib.sha256(repr(seen).encode()).hexdigest()[:20], code


def _edited(code):
    """True if a code file changed after this process began importing it (dialogcache.code_edited, our files)."""
    try:
        return any(os.stat(os.path.join(paths.CHECKOUT, f)).st_mtime > dialogcache._STARTED for f in code)
    except OSError:
        return True


def _tree(src):
    """({relative file: (size, mtime)}, {relative folder}) under src."""
    from translate.scriptcache import src_files
    dirs = {os.path.relpath(os.path.join(r, d), src).replace(os.sep, '/') for r, ds, _f in os.walk(src) for d in ds}
    return src_files(src), dirs


def _copy(jobs):
    """Copy [(from, to)] at once; -> the SHA-256 of each."""
    for d in {os.path.dirname(b) for _a, b in jobs}:
        os.makedirs(d, exist_ok=True)

    def one(job):
        with open(job[0], 'rb') as f:
            data = f.read()
        with open(job[1], 'wb') as f:
            f.write(data)
        return hashlib.sha256(data).hexdigest()
    with ThreadPoolExecutor(THREADS) as ex:
        return list(ex.map(one, jobs))


def _entries(root, prefix):
    """The entry folders of a prefix, the most recently used first."""
    try:
        found = [(d.stat().st_mtime, d.path) for d in os.scandir(root) if d.is_dir() and d.name.startswith(prefix)]
    except OSError:                        # no cache yet, or another build is pruning it
        return []
    return [p for _t, p in sorted(found, reverse=True)]


def find(root, prefix):
    """(folder, entry) of a stored call whose files read are unchanged, or (None, None)."""
    known = {}

    def same(name, sha):
        if name not in known:
            try:
                known[name] = _sha(_path(name))
            except OSError:
                known[name] = None
        return known[name] == sha
    for d in _entries(root, prefix):
        try:
            with open(os.path.join(d, 'entry.bin'), 'rb') as f:
                entry, = dialogcache.unpack(f.read())
        except Exception:                  # cut short, altered or just pruned
            continue
        if all(same(n, sha) for n, sha in entry['reads'].items()):
            return d, entry
    return None, None


def _replay(folder, entry, src):
    """Put the entry's files into src; False (and none of them left) if one is missing or damaged."""
    rels = list(entry['files'])
    try:
        for d in entry['dirs']:
            os.makedirs(os.path.join(src, *d.split('/')), exist_ok=True)
        shas = _copy([(os.path.join(folder, 'files', *r.split('/')), os.path.join(src, *r.split('/'))) for r in rels])
        if shas == [entry['files'][r] for r in rels]:
            os.utime(folder)
            return True
    except OSError:
        pass
    for r in rels:
        p = os.path.join(src, *r.split('/'))
        if os.path.exists(p):
            os.remove(p)
    return False


def _store(root, group, prefix, src, entry):
    tmp = None
    try:
        os.makedirs(root, exist_ok=True)
        if diskspace.free(root) < MIN_FREE:
            return f'under {MIN_FREE} GB free'
        tmp = tempfile.mkdtemp(prefix='tmp-', dir=root)
        rels = list(entry['files'])
        shas = _copy([(os.path.join(src, *r.split('/')), os.path.join(tmp, 'files', *r.split('/'))) for r in rels])
        entry['files'] = dict(zip(rels, shas))
        with open(os.path.join(tmp, 'entry.bin'), 'wb') as f:
            f.write(dialogcache.pack([entry]))
        os.replace(tmp, os.path.join(root, prefix + os.path.basename(tmp)[4:]))
    except OSError as e:                   # a failed store only costs the next build time
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
        return f'{type(e).__name__}: {e}'
    for d in _entries(root, group)[KEEP:]:
        shutil.rmtree(d, ignore_errors=True)       # a build copying from it runs its phase instead
    for d in _entries(root, 'tmp-'):
        if time.time() - os.path.getmtime(d) > 86400:
            shutil.rmtree(d, ignore_errors=True)   # a build killed while storing
    return None


def _record(fn, src, before, programs, folders):
    """Run fn(src); -> (its return value, the Recorder)."""
    global _recorder, _hooked
    if not _hooked:
        sys.addaudithook(_hook)
        _hooked = True
    rec = _recorder = Recorder(src, before, programs, folders)
    try:
        return fn(src), rec
    finally:
        _recorder = None


def run(game, name, fn, src, partial, programs=(), folders=()):
    """fn(src), or its stored result in a partial Stage A. `programs`: files of programs fn may start and what they
    read (None: not installed). `folders`: the game folders fn looks for files in."""
    m = mode()
    if m == 'off' or not partial:
        return fn(src)
    programs = [p for p in programs if p]
    k, code = key(fn, programs, folders)
    if _edited(code):
        print(f'  phase cache: {name} off (code edited during the build)', flush=True)
        return fn(src)
    root = os.environ.get('DS_PHASE_CACHE_DIR') or os.path.join(paths.MAIN, 'work', 'phase-cache')
    group = f'{game}-{name}-'
    prefix = f'{group}{k}-'
    folder, entry = find(root, prefix)
    if entry and m == 'on':
        if _replay(folder, entry, src):
            print(f'  phase cache: reused {name} {k[:12]} ({len(entry["files"])} files)', flush=True)
            return entry['ret']
        shutil.rmtree(folder, ignore_errors=True)
        print(f'  phase cache: {name} {k[:12]} is damaged, dropped', flush=True)
    before, dirs = _tree(src)
    ret, rec = _record(fn, src, before, programs, folders)
    after, dirs_after = _tree(src)
    changed = sorted(r for r in after if before.get(r) != after[r])
    if entry and m == 'verify':
        now = {r: _sha(os.path.join(src, *r.split('/'))) for r in changed}
        diff = [r for r in sorted(set(now) | set(entry['files'])) if now.get(r) != entry['files'].get(r)]
        if diff or ret != entry['ret']:
            raise SystemExit(f'phase cache verify: {name} {k[:12]} differs: ' + (', '.join(diff[:20]) or 'return value'))
        print(f'  phase cache: verified {name} {k[:12]} ({len(now)} files)', flush=True)
        return ret
    why = '; '.join(sorted(rec.bad)[:3])
    if not why and set(before) - set(after):
        why = 'removes files of an earlier phase'
    if not why and _edited(code):          # what ran is not what the key names
        why = 'code edited during the build'
    if not why:
        entry = {'ret': ret, 'files': dict.fromkeys(changed), 'dirs': sorted(dirs_after - dirs),
                 'reads': {_name(p): _sha(p) for p in sorted(rec.reads)}}
        why = _store(root, group, prefix, src, entry)
    print(f'  phase cache: {name} not stored ({why})' if why else
          f'  phase cache: stored {name} {k[:12]} ({len(changed)} files, {len(rec.reads)} read)', flush=True)
    return ret


# --- selftest: a phase over a throwaway game folder ---
_calls = []


def _test_phase(src):
    _calls.append(1)
    with open(os.path.join(os.environ['PHASECACHE_TEST'], 'IN.GFF'), 'rb') as f:
        data = f.read()
    os.makedirs(os.path.join(src, 'bin', 'empty'), exist_ok=True)
    with open(os.path.join(src, 'bin', 'a.wav'), 'wb') as f:
        f.write(data * 2)
    return {(1, 2): len(data)}


def _test_outside(src):
    with open(os.path.join(os.path.dirname(src), 'outside.txt'), 'w') as f:
        f.write('x')


def _test_reads_earlier(src):
    with open(os.path.join(src, 'old.txt')) as f:
        return f.read()


def selftest():
    from unittest import mock
    top = tempfile.mkdtemp(prefix='selftest-', dir=os.path.join(paths.CHECKOUT))   # outside %TEMP%, which is ignored
    try:
        with tempfile.TemporaryDirectory() as other, \
                mock.patch.dict(os.environ, DS_PHASE_CACHE_DIR=os.path.join(top, 'cache'), PHASECACHE_TEST=top), \
                mock.patch.object(dialogcache, '_STARTED', float('inf')), \
                mock.patch.object(tempfile, 'gettempdir', lambda: other), \
                mock.patch.object(sys.modules[__name__], 'MIN_FREE', 0):
            game = os.path.join(top, 'IN.GFF')
            open(game, 'wb').write(b'one')
            n = [0]

            def go(fn=_test_phase, partial=True, folders=(), **env):
                n[0] += 1
                src = os.path.join(top, f'src{n[0]}')
                os.makedirs(src)
                open(os.path.join(src, 'old.txt'), 'w').write('old')
                _calls.clear()
                with mock.patch.dict(os.environ, env):
                    ret = run('t', 'phase', fn, src, partial, folders=folders)
                wav = os.path.join(src, 'bin', 'a.wav')
                return ret, len(_calls), open(wav, 'rb').read() if os.path.exists(wav) else None, src
            stored = lambda: _entries(os.path.join(top, 'cache'), 't-phase-')
            assert go(partial=False)[:3] == ({(1, 2): 3}, 1, b'oneone') and not stored(), 'a full build stores nothing'
            assert go()[:3] == ({(1, 2): 3}, 1, b'oneone') and len(stored()) == 1, 'first run stores'
            ret, calls, wav, src = go()
            assert (ret, calls, wav) == ({(1, 2): 3}, 0, b'oneone'), 'second run replays'
            assert os.path.isdir(os.path.join(src, 'bin', 'empty')), 'empty folders come back'
            assert go(DS_PHASE_CACHE='off')[1] == 1 and go(DS_PHASE_CACHE='verify')[1] == 1
            open(os.path.join(src, 'bin', 'a.wav'), 'wb').write(b'edited')      # a later phase rewrites its copy
            assert go()[1:3] == (0, b'oneone'), 'an edit in src leaves the entry alone'
            open(game, 'wb').write(b'two')
            assert go()[1:3] == (1, b'twotwo') and go()[1] == 0, 'a changed input is read again'
            before = len(stored())
            assert go(folders=[top])[1] == 1 and len(stored()) == before + 1, 'game folder names are in the key'
            for d in stored():
                open(os.path.join(d, 'files', 'bin', 'a.wav'), 'wb').write(b'broken')
            assert go()[1:3] == (1, b'twotwo') and go()[1:3] == (0, b'twotwo'), 'a damaged entry is made again'
            for d in stored():
                e, = dialogcache.unpack(open(os.path.join(d, 'entry.bin'), 'rb').read())
                e['files']['bin/a.wav'] = 'other'
                open(os.path.join(d, 'entry.bin'), 'wb').write(dialogcache.pack([e]))
            try:
                go(DS_PHASE_CACHE='verify')
                raise AssertionError('verify accepts a differing entry')
            except SystemExit:
                pass
            before = stored()
            for fn in (_test_outside, _test_reads_earlier):
                go(fn), go(fn)
                assert stored() == before, f'{fn.__name__} is not stored'
            with mock.patch.object(dialogcache, '_STARTED', 0):
                assert go()[1] == 1, 'edited code turns it off'
            for i in range(KEEP + 2):
                open(game, 'wb').write(b'%d' % i)
                go()
            assert len(stored()) == KEEP, 'old entries are pruned'
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print('phasecache selftest: ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        sys.exit(__doc__)
