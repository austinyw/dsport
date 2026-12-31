"""On-disk cache of single dialog translations (driver._drain; task translation-dialog-cache).

One entry is what driver._worker_build_dialog returns: the dialog's states, its TODOs and the log of its side
effects on the Ctx. It is reused only while everything it was made from is unchanged:
- **fingerprint** (one folder per value): the code the dialog builder imports (buildstamp.build_modules from
  driver.py), Python's version, and all a worker's Ctx is made of (game files, records, areas, doors, sounds).
- **entry file**: the queue item (chunk, offset, stack, gname objects, seed, name) and its region.
- **reads**: each value the build read from the Ctx state that grows during Stage A (Reads below), compared with
  the Ctx at the moment the entry is used. The log's return values (handler numbers, call names, ...) are checked
  the same way by driver._can_commit. An entry file holds several variants, one per state seen.
What a build may read from the worker's own Ctx is driver._BASE_READS (fixed by the fingerprint); any other field
raises driver.UnlistedCtxField (dialog-job-recording-gaps), and a Tracked dict read as a whole is not cached.

DS_DIALOG_CACHE: 'off' (the default; main's rebuild and releases always build clean), 'on', 'verify' (build
every dialog anyway and stop if a reusable entry differs), or 'auto' ('on' for code with a passed receipt for that
game, else 'off'; workers.py sets it for its sessions, session.py gate for its builds: dialog-cache-worker-builds). A Stage A that reused a dialog is stamped `incremental`
with its code_hash() (label()); gates take it only when tools/cache_equiv.py proved that code on the whole game
(buildstamp.equivalent; task build-incremental-equivalence).
DS_DIALOG_CACHE_DIR: the folder (default: the main checkout's work/dialog-cache, shared by all worktrees).

usage: dialogcache.py --selftest
"""
import collections, hashlib, json, os, pickle, shutil, sys, tempfile, time, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

FORMAT = 2            # raise when the entry layout changes
KEEP = 6              # fingerprint folders kept per game, the most recently used
VARIANTS = 8          # entries kept per dialog, the newest first
_STARTED = time.time() - 10      # a little before the modules loaded ahead of this one were read
_CODE = None
_OPENED = []           # the caches this process opened (label)
SCRIPTS_REUSED = 0     # scripts phases scriptcache replayed (label)

class Reads:
    """What one dialog build read from the changing Ctx state: {(kind, key): value}. `opaque`: the first
    undeclared access (the result is then not cached)."""
    def __init__(self):
        self.seen = {}
        self.opaque = None

    def note(self, kind, key, value):
        self.seen.setdefault((kind, key), value)
        return value


def _frozen(v):
    """A copy of a set, or of a stock's (item, count) pairs, that later changes do not reach; None stays None."""
    return None if v is None else frozenset(v.items() if isinstance(v, dict) else v)


class Tracked(dict):
    """A snapshot dict of sets (or stocks) whose lookups are recorded as reads."""
    def __init__(self, data, kind, reads):
        super().__init__(data)
        self._kind, self._reads = kind, reads

    def __contains__(self, key):
        return self._reads.note(self._kind + '?', key, dict.__contains__(self, key))

    def get(self, key, default=None):
        v = dict.get(self, key)
        self._reads.note(self._kind, key, _frozen(v))
        return default if v is None else v

    def _undeclared(self, *_):
        self._reads.opaque = self._reads.opaque or f'{self._kind} read as a whole'

    def __getitem__(self, key):
        self._undeclared()
        return dict.__getitem__(self, key)

    def __iter__(self):
        self._undeclared()
        return dict.__iter__(self)

    def items(self):
        self._undeclared()
        return dict.items(self)

    def keys(self):
        self._undeclared()
        return dict.keys(self)

    def values(self):
        self._undeclared()
        return dict.values(self)


class RegionNames(dict):
    """Record core._region_cmp lookups, including regions missing in this build."""
    def __init__(self, names, reads):
        super().__init__(names)
        self.reads = reads

    def get(self, key, default=None):
        self.reads.note('region_name', key, super().get(key))
        return super().get(key, default)


def regional(hosts, region):
    """Do only scripts of `region` itself start the dialog with these hosts? The one thing a build reads of them."""
    from translate import core as C
    return bool(hosts) and all(h[0] in C.REGION_HOSTS and h[2] == region for h in hosts)


def reads_hold(ctx, reads):
    """True if `ctx` still gives every value in `reads` (Reads.seen)."""
    for (kind, key), value in reads.items():
        if kind == 'region_name':
            now = ctx.areas[key].name if key in ctx.areas else None
        elif kind == 'lookup':
            method, args = key
            try:
                now = getattr(ctx, method)(*args)
            except KeyError:  # point in an omitted region
                return False
        elif kind == 'owner':
            now = ctx.owner
        elif kind == 'regional':
            now = regional(ctx.dialog_hosts.get(key[0]), key[1])
        else:
            d = getattr(ctx, kind.rstrip('?'), {})
            now = key in d if kind.endswith('?') else _frozen(d.get(key))
        if now != value:
            return False
    return True


def canon(x):
    """A text equal for equal values in every process (sets and dicts in sorted order). TypeError for an object it
    does not know."""
    if x is None or isinstance(x, (bool, int, float, str, bytes)):
        return repr(x)
    if isinstance(x, (tuple, list)):
        return ('(' if isinstance(x, tuple) else '[') + ','.join(map(canon, x)) + ')'
    if isinstance(x, (set, frozenset)):
        return '{' + ','.join(sorted(map(canon, x))) + '}'
    if isinstance(x, dict):
        return '{' + ','.join(sorted(canon(k) + ':' + canon(v) for k, v in x.items())) + '}'
    if hasattr(x, 'item') and getattr(x, 'shape', None) == ():      # a numpy scalar
        return repr(x.item())
    if type(x).__module__ != 'builtins' and not callable(x) and vars(type(x)).get('__slots__') is None \
            and hasattr(x, '__dict__'):                             # a plain record (items' DS2 base types)
        return type(x).__qualname__ + canon(vars(x))
    raise TypeError(f'dialog cache: no canonical text for {type(x).__name__}')


def code_files():
    import buildstamp
    return sorted(buildstamp.build_modules(entries=('tools/translate/driver.py',)))


def _code(h, code=None):
    h.update(f'{FORMAT} {sys.version}'.encode())
    for f in [os.path.join(paths.CHECKOUT, f) for f in (code_files() if code is None else code)]:
        with open(f, 'rb') as fh:
            h.update(os.path.relpath(f, paths.CHECKOUT).encode() + hashlib.sha256(
                fh.read().replace(b'\r\n', b'\n')).digest())
    return h


def code_hash(code=None):
    """The fingerprint's code part alone: entry format, Python's version and the dialog builder's code. An
    equivalence receipt (tools/cache_equiv.py, buildstamp.equivalent) holds for this value."""
    return _code(hashlib.sha256(), code).hexdigest()[:20]


def fingerprint(files, values, code=None):
    """Hash of the dialog builder's code, the contents of `files` (a missing one counts as missing) and `values`."""
    h = _code(hashlib.sha256(), code)
    for f in files:
        try:
            with open(f, 'rb') as fh:
                h.update(b'+' + hashlib.sha256(fh.read()).digest())
        except OSError:
            h.update(b'-')
    h.update(canon(values).encode())
    return h.hexdigest()[:20]


def code_edited():
    """True if a code file changed after this process began importing it: what runs is not what is on disk."""
    global _CODE
    _CODE = _CODE or [os.path.join(paths.CHECKOUT, f) for f in code_files()]
    try:
        return any(os.stat(f).st_mtime > _STARTED for f in _CODE)
    except OSError:
        return True


def label():
    """For the Stage A stamp (buildstamp.write_a): did this process take any dialog from the cache?"""
    n = sum(c.counts['reused'] for c in _OPENED)
    if SCRIPTS_REUSED:               # scriptcache: a whole scripts phase replayed, which no receipt proves
        # reused counts it too: buildstamp.incremental takes a stamp with reused 0 as clean
        return {'kind': 'incremental', 'reused': n + SCRIPTS_REUSED, 'scripts_reused': SCRIPTS_REUSED, 'code': None}
    if not n:
        return {'kind': 'clean', 'reused': 0}
    # a gate takes it if that code is proven; code edited during the build: what ran is unknown, so nothing is
    return {'kind': 'incremental', 'reused': n, 'code': None if code_edited() else code_hash()}


def pack(variants):
    """The bytes of an entry file: a SHA-256, then what it covers."""
    data = zlib.compress(pickle.dumps(variants, 4), 1)
    return hashlib.sha256(data).digest() + data


def unpack(raw):
    if hashlib.sha256(raw[32:]).digest() != raw[:32]:
        raise ValueError('damaged entry')
    return pickle.loads(zlib.decompress(raw[32:]))


def mode(game):
    """DS_DIALOG_CACHE for a build of `game`, 'auto' resolved to 'on' or 'off' (and said in the build log)."""
    m = os.environ.get('DS_DIALOG_CACHE') or 'off'
    if m not in ('on', 'off', 'verify', 'auto'):
        raise SystemExit(f'DS_DIALOG_CACHE={m}: use on, off, verify or auto')
    if m == 'auto':
        import buildstamp
        code = code_hash()
        m = 'on' if buildstamp.equivalent(game, code) else 'off'
        print(f'  dialog cache auto: {m} (code {code} has {"a" if m == "on" else "no"} passed {game} receipt)', flush=True)
    return m


class Cache:
    def __init__(self, game, fp, root=None, verify=False):
        root = root or os.environ.get('DS_DIALOG_CACHE_DIR') or os.path.join(paths.MAIN, 'work', 'dialog-cache')
        self.dir = os.path.join(root, f'{game}-{fp}')
        self.verify = verify
        self.counts = collections.Counter()
        self._loaded = {}
        self.damaged = set()                               # entry files that did not read back
        _OPENED.append(self)
        try:
            os.makedirs(self.dir, exist_ok=True)
            os.utime(self.dir)
            old = sorted((d for d in os.scandir(root) if d.is_dir() and d.name.startswith(game + '-')),
                         key=lambda d: d.stat().st_mtime, reverse=True)[KEEP:]
        except OSError:                                    # another build is pruning too
            old = []
        for d in old:
            shutil.rmtree(d.path, ignore_errors=True)      # a build still using it only misses

    def path(self, item, region):
        key = hashlib.sha256(canon((item, region)).encode()).hexdigest()[:32]
        return os.path.join(self.dir, key + '.bin')

    def _variants(self, p):
        if p not in self._loaded:
            try:
                with open(p, 'rb') as f:
                    self._loaded[p] = unpack(f.read())
            except FileNotFoundError:
                self._loaded[p] = []
            except Exception:                              # cut short or altered: built again, then replaced
                self._loaded[p] = []
                self.damaged.add(p)
        return self._loaded[p]

    def find(self, item, region, holds):
        """The stored result whose recorded state `holds(result)` now, or None."""
        return next((r for r in self._variants(self.path(item, region)) if holds(r)), None)

    def forget(self, item, region):
        """Drop the dialog's entries from memory (its result is committed, which changes the states)."""
        self._loaded.pop(self.path(item, region), None)

    def store(self, item, region, result):
        """Keep `result`; a failed write only costs the next build time. Nothing is kept once the code was edited:
        the fingerprint names the code as it was when the build began."""
        if code_edited():
            return
        p = self.path(item, region)
        self._loaded.pop(p, None)
        data = pack(([result] + self._variants(p))[:VARIANTS])
        tmp = None
        try:
            os.makedirs(self.dir, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.dir, suffix='.tmp')
            with os.fdopen(fd, 'wb') as f:
                f.write(data)
            os.replace(tmp, p)
        except OSError:
            if tmp and os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass

    def summary(self):
        c = self.counts
        return (f'dialog cache: {c["reused"]} reused, {c["built"]} built'
                + (f', {c["verified"]} verified' if self.verify else '')
                + (f', {c["uncached"]} not cacheable' if c['uncached'] else '')
                + (f', {len(self.damaged)} damaged entries' if self.damaged else ''))


class SeedCache(Cache):
    """Populate variants from clean full builds without accepting a cached job."""
    def find(self, item, region, holds):
        return None


def selftest():
    import types
    ctx = types.SimpleNamespace(owner=None, creatures={5}, stores={1: {'A': 1}}, speakers={'G1': {7}}, dialog_hosts={})
    r = Reads()
    stores, speakers = Tracked(ctx.stores, 'stores', r), Tracked(ctx.speakers, 'speakers', r)
    assert 1 in stores and 2 not in stores and speakers.get('G1', ()) == {7} and speakers.get('G2', ()) == ()
    r.note('owner', None, None)
    assert r.opaque is None and reads_hold(ctx, r.seen)
    ctx.speakers['G9'] = {1}; ctx.stores[3] = {}
    assert reads_hold(ctx, r.seen), 'state the build never read must not matter'
    for change, undo in ((lambda: ctx.stores.update({2: {}}), lambda: ctx.stores.pop(2)),
                         (lambda: ctx.speakers['G1'].add(8), lambda: ctx.speakers['G1'].discard(8)),
                         (lambda: ctx.speakers.update(G2={1}), lambda: ctx.speakers.pop('G2')),
                         (lambda: setattr(ctx, 'owner', 4), lambda: setattr(ctx, 'owner', None))):
        change(); assert not reads_hold(ctx, r.seen); undo(); assert reads_hold(ctx, r.seen)
    list(stores); assert r.opaque

    assert canon({3, 1, 2}) == canon({2, 3, 1}) and canon({'a': 1, 'b': 2}) == canon({'b': 2, 'a': 1})
    assert len({canon(v) for v in (1, '1', True, (1,), [1], None)}) == 6
    import items
    row = bytes(range(15))
    a, b, c = items.DS2BaseType(1, row), items.DS2BaseType(1, row), items.DS2BaseType(1, row[:-1] + b'\x63')
    assert canon([a]) == canon([b]) != canon([c]), 'DS2 item types go into the fingerprint by value'
    try:
        canon(object()); raise AssertionError('canon took an unknown object')
    except TypeError:
        pass

    code = code_files()
    for f in ('actions', 'core', 'dlgbuild', 'driver', 'stores'):
        assert f'tools/translate/{f}.py' in code
    assert 'tools/translate/bafbuild.py' not in code, 'a script-only change must keep the dialog entries'

    with tempfile.TemporaryDirectory() as root:
        data = os.path.join(root, 'data')
        open(data, 'w').write('x')
        one = fingerprint([data], (1,), code=[])
        assert one == fingerprint([data], (1,), code=[]) != fingerprint([data], (2,), code=[])
        open(data, 'w').write('y')
        assert one != fingerprint([data], (1,), code=[]) != fingerprint([data + '0'], (1,), code=[])
        global _CODE
        c, item = Cache('t', 'a', root), (3, 0x10)
        _CODE = [data]                                     # written just now, after this process started
        c.store(item, 1, 'mixed')
        assert code_edited() and c.find(item, 1, lambda r: True) is None
        os.utime(data, (1, 1)); assert not code_edited()
        assert c.find(item, 1, lambda r: True) is None
        seed = SeedCache('t', 'a', root)
        seed.store(item, 1, 'old')
        assert seed.find(item, 1, lambda r: True) is None
        c.store(item, 1, 'new')
        c = Cache('t', 'a', root)
        assert c.find(item, 1, lambda r: True) == 'new' and c.find(item, 1, lambda r: r == 'old') == 'old'
        assert c.find(item, 2, lambda r: True) is None and c.find(item, 1, lambda r: False) is None
        good = open(c.path(item, 1), 'rb').read()
        for bad in (b'damaged', b'', good[:-1], good[:40], *(good[:i] + bytes([good[i] ^ 1]) + good[i + 1:]
                                                             for i in range(len(good)))):
            open(c.path(item, 1), 'wb').write(bad)
            d = Cache('t', 'a', root)
            assert d.find(item, 1, lambda r: True) is None and len(d.damaged) == 1
        d.store(item, 1, 'again'); assert Cache('t', 'a', root).find(item, 1, lambda r: True) == 'again'
        _OPENED[:] = [c]; assert label() == {'kind': 'clean', 'reused': 0}
        c.counts['reused'] = 2; assert label() == {'kind': 'incremental', 'reused': 2, 'code': code_hash()}
        assert code_hash() != code_hash(code_files()[1:]) and len(code_hash()) == 20
        for i in range(KEEP + 3):
            os.utime(Cache('t', f'n{i}', root).dir, (i + 1, i + 1))
        Cache('t', 'last', root); Cache('other', 'a', root)
        left = [d for d in os.listdir(root) if d.startswith('t-')]
        assert len(left) == KEEP and 't-last' in left, left
    from translate import driver                           # what reaches a result must be checked before it is used
    ctx = types.SimpleNamespace(owner=None, creatures={5}, _pics=({5, 6}, set()))
    ctx.toggle_sets = lambda: ctx._pics
    snap = dict.fromkeys(('handlers', 'followers', 'dialog_walks', 'dialog_calls', 'dialog_hosts', 'speakers', 'stores',
                          'shop_talkers', 'clicks'), {}) \
        | dict.fromkeys(('call_names', 'requested'), ()) | {'owner': None, 'creatures': {5}}
    for oid, ok, change in ((5, True, set()), (6, False, {5, 6})):      # a hit and a miss of toggle_actor
        rc = driver._RecordCtx(ctx, snap, 1)
        assert rc.toggle_actor(oid) is ok
        res = [None] * 9 + [rc._log, None, None, rc._reads.seen, rc._reads.opaque]
        ctx.creatures = {5}; assert driver._holds(ctx, res)
        ctx.creatures = change; assert not driver._holds(ctx, res), 'a changed toggle_actor result was accepted'
        ctx.creatures = {5}
    ctx.speakers, ctx.shop_talkers = {}, {'G0010002': {7}}         # stores.merchant: a dialog without speakers
    rc = driver._RecordCtx(ctx, snap | {'shop_talkers': ctx.shop_talkers}, 1)
    assert rc.shop_talkers.get('G0010002', ()) == {7} and reads_hold(ctx, rc._reads.seen)
    ctx.shop_talkers = {}
    assert not reads_hold(ctx, rc._reads.seen), 'a changed merchant was accepted'
    ctx.areas = {50: types.SimpleNamespace(name='D2RG32')}
    ctx.has_region = lambda r: r in ctx.areas
    ctx.point = lambda r, x, y: (ctx.areas[r].name, x, y)
    rc = driver._RecordCtx(ctx, snap, 1)
    assert rc.has_region(50) and reads_hold(ctx, rc._reads.seen)
    ctx.areas.clear()
    assert not reads_hold(ctx, rc._reads.seen)
    assert not reads_hold(ctx, {('lookup', ('point', (50, 1, 2))): ('D2RG32', 1, 2)})
    names = Reads()
    assert RegionNames({50: 'D2RG32'}, names).get(50) == 'D2RG32'
    assert not reads_hold(ctx, names.seen)
    # G1280001: a new region can place scenery absent from every region previously queried.
    ctx.times_placed = driver.Ctx.times_placed.__get__(ctx)
    ctx.max_times_placed = driver.Ctx.max_times_placed.__get__(ctx)
    ctx.areas[0x38] = types.SimpleNamespace(region=types.SimpleNamespace(etab=[]))
    rc = driver._RecordCtx(ctx, snap, 1)
    assert rc.max_times_placed(2209) == 0
    ctx.areas.clear()
    assert reads_hold(ctx, rc._reads.seen)
    ctx.areas[0x33] = types.SimpleNamespace(region=types.SimpleNamespace(etab=[(0, 0, 0, 0, 2209)] * 3))
    assert not reads_hold(ctx, rc._reads.seen), 'accepted feet(0) instead of laid(2209,0)'
    ctx.areas.clear()
    _CODE = None  # the temporary file used for code_edited has gone
    # Exercise the real full -> partial fingerprint despite a smaller area and placement set.
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, DS_DIALOG_CACHE_DIR=root,
                                                           DS_DIALOG_CACHE='off'):
        ctx.game = 'ds2'
        ctx.partial_stage = False
        ctx.g = types.SimpleNamespace(path=os.path.join(root, 'GPL.GFF'))
        ctx._records, ctx._item_types_path = root, []
        ctx.scale, ctx.sound_prefix = 1, ''
        ctx.sounds, ctx.song_idx, ctx.region_tracks = set(), {}, {}
        ctx.areas[50] = types.SimpleNamespace(name='D2RG32', crop=(0, 0, 8, 8), actors=[],
                                              region=types.SimpleNamespace(etab=[]))
        ctx._doors = {7: 'door'}
        ctx.door = ctx._doors.get
        ctx.count_placed = lambda: {5: 1} if ctx.areas else {}      # varies by partial, like the areas
        ctx.toggle_sets = lambda: (frozenset(), frozenset(ctx.areas))
        # A test may start within the ten-second edit guard after saving the module.
        with patch.object(driver.dialogcache, '_STARTED', time.time()):
            full = driver.open_cache(ctx)
            full.store(item, 1, 'shared')
            assert full.find(item, 1, lambda r: True) is None
            ctx.partial_stage = True
            ctx.areas.clear()
            ctx._doors.clear()
            partial = driver.open_cache(ctx)
            assert partial.find(item, 1, lambda r: True) == 'shared'
            # a full build under auto reuses that entry only when its code has a passed receipt for its game
            ctx.partial_stage = False
            path = os.path.join(root, 'equivalence.json')
            with patch.dict(os.environ, DS_DIALOG_EQUIV=path, DS_DIALOG_CACHE='auto'):
                assert driver.open_cache(ctx).find(item, 1, lambda r: True) is None
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump({'ds2': {code_hash(): {'passed': True, 'full': True}}}, f)
                assert driver.open_cache(ctx).find(item, 1, lambda r: True) == 'shared'
    # auto: on for a game with a passed whole-game receipt (explicit fail still refuses; strict mode requires exact code)
    with tempfile.TemporaryDirectory() as root:
        path = os.path.join(root, 'equivalence.json')
        with patch.dict(os.environ, DS_DIALOG_EQUIV=path, DS_DIALOG_CACHE='auto'):
            assert mode('ds1') == 'off'                    # no receipts file
            for code, passed, want in ((code_hash(), True, 'on'), (code_hash(), False, 'off'), ('other', True, 'on')):
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump({'ds1': {code: {'passed': passed, 'full': True}}}, f)
                assert (mode('ds1'), mode('ds2')) == (want, 'off'), (code, passed)
            with patch.dict(os.environ, DS_DIALOG_EQUIV_STRICT='1'):
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump({'ds1': {'other': {'passed': True, 'full': True}}}, f)
                assert mode('ds1') == 'off'
    ctx.new_field = 1
    try:
        rc.new_field; raise AssertionError('an undeclared Ctx field was read')
    except driver.UnlistedCtxField:
        pass
    res = [None] * 9 + [[], None, None, {}, 'stores read as a whole']
    assert not driver._holds(ctx, res), 'an opaque read was accepted'
    print('dialogcache selftest ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        selftest()
    else:
        raise SystemExit(__doc__)
