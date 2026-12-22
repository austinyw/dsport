"""On-disk cache of a partial Stage A's scripts phase (bafbuild.translate_inits; task ds2-partial-script-cost).

translate_inits reads and changes most of the Ctx (handlers, dialogs it drains, strings.tra, areas' regions and
actors) and writes baf/, dlg/, todo/ and sensor CREs, so one entry is the whole call, kept while all of its input is
unchanged:
- **folder** (dialogcache.fingerprint): the code bafbuild.py and driver.py import (and this file), Python's
  version, and the game files a Ctx is made of;
- **key**: a digest of the regions, every public Ctx field (the areas field by field, numpy art and Pillow images
  by their bytes; not `g`, the GPL data, which the game files fix, nor `_`-prefixed memo caches, the worker pool
  and the dialog cache) and the files of the Stage A folder (baf/, dlg/, todo/, text/ by content, the rest by
  name and size);
- **entry**: the return value, the Stage A files the call wrote or removed, and the Ctx fields (and area fields)
  whose digest changed, pickled together. A hit puts those back in place (a dict, set, list or record keeps its
  identity, so other references to it see the change: build_game's areas and ActorBuilder.dialogs).

DS_SCRIPT_CACHE: 'on' (the default; used only by a partial DS2 Stage A, ctx.partial_stage True), 'off', or
'verify' (translate anyway and stop if a stored entry for the same key differs). A hit marks the Stage A stamp
incremental with no proven code (dialogcache.label), so gates never take it.
DS_SCRIPT_CACHE_DIR: the folder (default: the main checkout's work/script-cache, shared by all worktrees).

usage: scriptcache.py --selftest
"""
import hashlib, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths
from translate import dialogcache

EXCLUDE = {'g', 'dialog_cache'}          # besides `_`-prefixed fields
HASHED_DIRS = ('baf', 'dlg', 'todo', 'text')
STATS = {'reused': 0, 'stored': 0}
_MISSING = object()


def mode():
    m = os.environ.get('DS_SCRIPT_CACHE') or 'on'
    if m not in ('on', 'off', 'verify'):
        raise SystemExit(f'DS_SCRIPT_CACHE={m}: use on, off or verify')
    return m


def code_files():
    import buildstamp
    return sorted(buildstamp.build_modules(entries=('tools/translate/bafbuild.py', 'tools/translate/driver.py',
                                                    'tools/translate/scriptcache.py')))


def code_edited():
    """True if a code file changed after this process began importing it (dialogcache.code_edited, our files)."""
    try:
        return any(os.stat(os.path.join(paths.CHECKOUT, f)).st_mtime > dialogcache._STARTED for f in code_files())
    except OSError:
        return True


def digest(x, _seen=None):
    """32 bytes equal for equal values in every process (sets and dicts in sorted order). TypeError for a value it
    cannot read (a function, a pool, a cycle)."""
    t = type(x)
    if x is None or t in (bool, int, float, complex, str, range):
        return hashlib.sha256(t.__name__.encode() + b':' + repr(x).encode()).digest()
    if t in (bytes, bytearray, memoryview):
        return hashlib.sha256(t.__name__.encode() + b':' + bytes(x)).digest()
    if hasattr(x, 'tobytes') and hasattr(x, 'typecode'):              # array.array
        return hashlib.sha256(f'array{x.typecode}:'.encode() + x.tobytes()).digest()
    if isinstance(x, (int, str)):                                     # an IntEnum, a str subclass
        return hashlib.sha256(f'{t.__qualname__}:{x!r}'.encode()).digest()
    _seen = set() if _seen is None else _seen
    if id(x) in _seen:
        raise TypeError(f'script cache: a cycle through {t.__name__}')
    _seen.add(id(x))
    try:
        h = hashlib.sha256(t.__qualname__.encode())
        if isinstance(x, (tuple, list)) or t.__name__ == 'deque':
            for v in x:
                h.update(digest(v, _seen))
        elif isinstance(x, (set, frozenset)):
            for d in sorted(digest(v, _seen) for v in x):
                h.update(d)
        elif isinstance(x, dict):
            for d in sorted(digest(k, _seen) + digest(v, _seen) for k, v in x.items()):
                h.update(d)
        elif hasattr(x, 'tobytes') and hasattr(x, 'dtype'):          # numpy
            if getattr(x, 'shape', None) == ():
                return digest(x.item(), _seen)
            h.update(f'{x.dtype}{x.shape}'.encode() + x.tobytes())
        elif hasattr(x, 'tobytes') and hasattr(x, 'mode') and hasattr(x, 'size'):   # a Pillow image
            pal = x.getpalette() if x.mode == 'P' else None
            h.update(f'{x.mode}{x.size}{pal}'.encode() + x.tobytes())
        elif t.__module__ != 'builtins' and not callable(x) and hasattr(x, '__dict__'):
            h.update(digest(vars(x), _seen))
        elif t.__module__ != 'builtins' and not callable(x) and hasattr(t, '__slots__'):
            h.update(digest([getattr(x, s, None) for s in t.__slots__], _seen))
        else:
            raise TypeError(f'script cache: no digest for {t.__name__}')
        return h.digest()
    finally:
        _seen.discard(id(x))


def _fields(ctx):
    return {k: v for k, v in vars(ctx).items() if not k.startswith('_') and k not in EXCLUDE}


def ctx_state(ctx):
    """{field: digest} of the Ctx, the areas as {('areas', rid, field): digest}."""
    out = {}
    for k, v in _fields(ctx).items():
        try:
            if k == 'areas':
                out[k] = digest(sorted(v))
                for rid, a in v.items():
                    for f, fv in vars(a).items():
                        out[(k, rid, f)] = digest(fv)
            else:
                out[k] = digest(v)
        except TypeError as e:
            raise TypeError(f'{e} (Ctx field {k})') from None
    return out


def src_files(src_dir):
    """{relative path: (size, mtime_ns)} of the Stage A folder."""
    out = {}
    for root, _dirs, files in os.walk(src_dir):
        for f in files:
            p = os.path.join(root, f)
            st = os.stat(p)
            out[os.path.relpath(p, src_dir).replace(os.sep, '/')] = (st.st_size, st.st_mtime_ns)
    return out


def src_digest(src_dir, files):
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(rel.encode() + b'\0' + str(files[rel][0]).encode())
        if rel.split('/')[0] in HASHED_DIRS:
            with open(os.path.join(src_dir, rel), 'rb') as f:
                h.update(hashlib.sha256(f.read()).digest())
    return h.digest()


def fingerprint(ctx):
    """The folder's hash (code and game files), as driver.open_cache's files."""
    import fli2mve, gff
    gpl_path = ctx.g.path
    files = [gpl_path, os.path.join(ctx._records, 'item_records.json'), os.path.join(ctx._records, 'monsters.json')]
    for name in ('OBJEX.GFF' if ctx.game == 'ds2' else 'SEGOBJEX.GFF', 'RESOURCE.GFF'):
        files.append(gff.game_file(os.path.dirname(gpl_path), name))
    if isinstance(ctx._item_types_path, str):
        files.append(ctx._item_types_path)
    flis = fli2mve.installed(paths.DS2_DATA) if ctx.game == 'ds2' else ()      # REQUEST 6: a movie or its stills
    return dialogcache.fingerprint(files, ('scripts', ctx.game, ctx.scale, flis), code=code_files())


def _put(cur, new):
    """Give `cur` the value `new` in place when both are the same kind of container or record; False if it cannot."""
    if cur is _MISSING or type(cur) is not type(new):
        return False
    if isinstance(cur, dict):
        cur.clear(); cur.update(new)
    elif isinstance(cur, (set, list)) or type(cur).__name__ == 'deque':
        cur.clear(); (cur.update if isinstance(cur, set) else cur.extend)(new)
    elif type(cur).__module__ != 'builtins' and hasattr(cur, '__dict__') and not callable(cur):
        cur.__dict__.clear(); cur.__dict__.update(vars(new))
    else:
        return False
    return True


def _apply(ctx, src_dir, entry):
    ret, files, fields = entry['ret'], entry['files'], pickle.loads(entry['fields'])
    for rel, data in files.items():
        p = os.path.join(src_dir, *rel.split('/'))
        if data is None:
            if os.path.exists(p):
                os.remove(p)
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data)
    for k, v in fields.items():
        if isinstance(k, tuple):                       # ('areas', rid, field)
            a = ctx.areas[k[1]]
            if not _put(getattr(a, k[2], _MISSING), v):
                setattr(a, k[2], v)
        elif not _put(getattr(ctx, k, _MISSING), v):
            setattr(ctx, k, v)
    for k in entry['gone']:
        if isinstance(k, tuple):
            delattr(ctx.areas[k[1]], k[2])
        else:
            delattr(ctx, k)
    return ret


def _record(ctx, src_dir, ret, before, files_before):
    after = ctx_state(ctx)
    changed = [k for k, d in after.items() if before.get(k) != d]
    fields = {k: (getattr(ctx.areas[k[1]], k[2]) if isinstance(k, tuple) else getattr(ctx, k)) for k in changed}
    files_after = src_files(src_dir)
    files = {}
    for rel, st in files_after.items():
        if files_before.get(rel) != st:
            with open(os.path.join(src_dir, *rel.split('/')), 'rb') as f:
                files[rel] = f.read()
    files.update({rel: None for rel in files_before if rel not in files_after})
    return {'ret': ret, 'files': files, 'fields': pickle.dumps(fields, 4),
            'gone': [k for k in before if k not in after]}


def _same(a, b):
    """The differences between two entries (verify mode), as text lines."""
    out = [f'file {r}' for r in sorted(set(a['files']) | set(b['files'])) if a['files'].get(r) != b['files'].get(r)]
    fa, fb = pickle.loads(a['fields']), pickle.loads(b['fields'])
    out += [f'field {k}' for k in sorted(set(fa) | set(fb), key=repr)
            if k not in fa or k not in fb or digest(fa[k]) != digest(fb[k])]
    if digest(a['ret']) != digest(b['ret']):
        out.append('return value')
    if sorted(a['gone'], key=repr) != sorted(b['gone'], key=repr):
        out.append('removed fields')
    return out


def translate_inits(ctx, regions, src_dir):
    """bafbuild.translate_inits(ctx, regions, src_dir), taken from the cache when a partial DS2 Stage A ran it on
    the same input before."""
    from translate import bafbuild
    m = mode()
    partial = getattr(ctx, 'partial_stage', None)
    if m == 'off' or partial is not True or code_edited():
        if partial is True:
            print(f'  script cache: off ({"DS_SCRIPT_CACHE=off" if m == "off" else "code edited during the build"})')
        return bafbuild.translate_inits(ctx, regions, src_dir)
    try:
        before = ctx_state(ctx)
        files_before = src_files(src_dir)
        key = digest((list(regions), ctx.region, sorted(before.items(), key=repr), src_digest(src_dir, files_before)))
        root = os.environ.get('DS_SCRIPT_CACHE_DIR') or os.path.join(paths.MAIN, 'work', 'script-cache')
        cache = dialogcache.Cache(ctx.game, fingerprint(ctx), root=root)
        dialogcache._OPENED.remove(cache)              # its counts are not dialogs (label() reads STATS)
    except TypeError as e:                             # an input of a new type: translate without the cache
        print(f'  {e}: script cache off', flush=True)
        return bafbuild.translate_inits(ctx, regions, src_dir)
    item = key.hex()
    stored = cache.find(item, None, lambda r: True)
    if stored is not None and m == 'on':
        STATS['reused'] += 1
        dialogcache.SCRIPTS_REUSED += 1
        ret = _apply(ctx, src_dir, stored)
        print(f'  script cache: reused {item[:12]} ({len(stored["files"])} files)', flush=True)
        return ret
    ret = bafbuild.translate_inits(ctx, regions, src_dir)
    try:
        entry = _record(ctx, src_dir, ret, before, files_before)
    except (TypeError, AttributeError, pickle.PicklingError) as e:   # a new kind of result: not cached
        print(f'  script cache: not stored ({type(e).__name__}: {e})', flush=True)
        return ret
    if stored is not None:                             # verify
        diff = _same(stored, entry)
        if diff:
            raise SystemExit(f'script cache verify: entry {item[:12]} differs: ' + '; '.join(diff[:20]))
        print(f'  script cache: verified {item[:12]}', flush=True)
        return ret
    if code_edited():                                  # what ran is not what the folder names
        return ret
    cache.store(item, None, entry)
    STATS['stored'] += 1
    print(f'  script cache: stored {item[:12]} ({len(entry["files"])} files)', flush=True)
    return ret


def selftest():
    import tempfile, collections
    class Rec:
        def __init__(self, **kw):
            self.__dict__.update(kw)
    assert digest({1, 2, 3}) == digest({3, 2, 1}) and digest({'a': 1}) != digest({'a': 2})
    assert digest(collections.deque([1])) != digest([1]) and digest((1,)) != digest([1])
    try:
        digest([lambda: 0])
        raise AssertionError('a function has no digest')
    except TypeError:
        pass
    shared = {'k': 1}
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'baf'))
        open(os.path.join(d, 'baf', 'old.baf'), 'w').write('x')
        ctx = Rec(areas={1: Rec(regions=[], name='A')}, talk_cre=shared, n=1, region=None, g=object(), _memo={})
        before, fb = ctx_state(ctx), src_files(d)
        ctx.areas[1].regions.append({'name': 'R'}); shared['k'] = 2; ctx.n = 5; ctx.made = {7}
        os.remove(os.path.join(d, 'baf', 'old.baf'))
        open(os.path.join(d, 'baf', 'new.baf'), 'w').write('y')
        entry = pickle.loads(pickle.dumps(_record(ctx, d, {9: 'S'}, before, fb)))
        assert set(entry['files']) == {'baf/new.baf', 'baf/old.baf'} and entry['files']['baf/old.baf'] is None
        assert not _same(entry, entry)
        # replay on a fresh copy of the old state
        os.remove(os.path.join(d, 'baf', 'new.baf'))
        open(os.path.join(d, 'baf', 'old.baf'), 'w').write('x')
        shared2 = {'k': 1}
        ctx2 = Rec(areas={1: Rec(regions=[], name='A')}, talk_cre=shared2, n=1, region=None, g=object(), _memo={})
        regions2 = ctx2.areas[1].regions
        assert _apply(ctx2, d, entry) == {9: 'S'}
        assert ctx2.areas[1].regions is regions2 and regions2 == [{'name': 'R'}]
        assert shared2 == {'k': 2} and ctx2.n == 5 and ctx2.made == {7}
        assert sorted(os.listdir(os.path.join(d, 'baf'))) == ['new.baf']
        assert ctx_state(ctx2) == ctx_state(ctx)
    # a replayed scripts phase stamps the Stage A incremental with no proven code (buildstamp.incremental: reused > 0)
    dialogcache.SCRIPTS_REUSED += 1
    try:
        lab = dialogcache.label()
        assert lab['kind'] == 'incremental' and lab['reused'] >= 1 and lab['code'] is None, lab
    finally:
        dialogcache.SCRIPTS_REUSED -= 1
    print('scriptcache selftest: ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        sys.exit(__doc__)
