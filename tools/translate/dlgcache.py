"""Stage A dialog cache (ds2-partial-reuse-main-dialogs, 2026-12-19): the result of each recorded dialog job
(driver._worker_job: the dialog's states, its side-effect log and the Ctx lookups it made), kept per translator
inputs, so a partial Stage A takes the dialogs main's full Stage A built instead of rebuilding them (DS2 region 3E:
G2090001, G2070469, S2005409, S200BF9D ~320 s each).

A full Stage A writes <WORK>/<game>/dlgcache/<inputs key>/<item key>.z (zlib'd pickle of (reads, result)) and
removes the folders of other keys. A partial Stage A reads its own WORK's, then main's (a worktree). The inputs key
hashes every tools/ module the translator imports (buildstamp.build_modules of tools/translate/driver.py), the
game's install folder listing, its RECORDS files and the audio tables: a branch that changes any of them makes
another key and builds every dialog itself. The item key is the queued item (chunk, offset, call stack, gname
objects, name, region, seed) and its region. driver._drain reuses an entry only when each lookup the job made
(driver._Reads: speakers, dialog hosts, stores, built areas, doors, the owner) answers the same on this build's Ctx
and its side-effect log replays to the same return values (driver._can_commit), so a hit commits exactly what
building the dialog here would. DS_DLG_CACHE=0: neither read nor write.
"""
import hashlib, os, pickle, shutil, zlib

NAME = 'dlgcache'
ENV = 'DS_DLG_CACHE'


def enabled():
    return os.environ.get(ENV, '1') != '0'


def _file_hash(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.digest()


def inputs_key(modules, checkout, ctx):
    """Hash of what a dialog build reads besides the Ctx lookups driver._Reads records: the translator's modules
    (repo paths under `checkout`), the game install (file names, sizes, times), the RECORDS files and the tables
    Ctx gets at its creation."""
    h = hashlib.sha256(b'dlgcache 1\0')
    for rel in sorted(modules):
        h.update(rel.encode() + b'\0' + _file_hash(os.path.join(checkout, rel)))
    data = os.path.dirname(os.path.abspath(ctx.g.path))
    for e in sorted(os.scandir(data), key=lambda e: e.name):
        if e.is_file():
            st = e.stat()
            h.update(f'{e.name}\0{st.st_size}\0{st.st_mtime_ns}\0'.encode())
    rec = ctx._records
    if os.path.isdir(rec):
        for name in sorted(os.listdir(rec)):
            p = os.path.join(rec, name)
            if os.path.isfile(p):
                h.update(name.encode() + b'\0' + _file_hash(p))
    it = ctx._item_types_path
    # DS2BaseType's default repr contains a process-specific address.
    rows = [sorted(vars(row).items()) for row in it] if isinstance(it, list) else None
    h.update(repr((ctx.game, ctx.scale, ctx.sound_prefix, sorted(ctx.sounds), sorted(ctx.song_idx.items()),
                   sorted(ctx.region_tracks.items()), rows)).encode())
    return h.hexdigest()[:24]


def item_key(item, region):
    norm = tuple(tuple(sorted(x.items(), key=repr)) if isinstance(x, dict) else x for x in item)
    return hashlib.sha256(repr((norm, region)).encode()).hexdigest()[:32]


class Cache:
    """write_dir: the folder a full Stage A fills (None: read only); read_dirs: the folders a lookup tries."""
    def __init__(self, key, write_dir=None, read_dirs=()):
        self.key = key
        self.write_dir = os.path.join(write_dir, key) if write_dir else None
        self.read_dirs = [os.path.join(d, key) for d in read_dirs if os.path.isdir(os.path.join(d, key))]
        self.hits = self.misses = self.rejected = self.written = 0
        if self.write_dir:
            for old in os.listdir(write_dir) if os.path.isdir(write_dir) else ():
                if old != key and not old.endswith('.tmp'):
                    shutil.rmtree(os.path.join(write_dir, old), ignore_errors=True)
            os.makedirs(self.write_dir, exist_ok=True)

    def get(self, item, region):
        """(reads, result) of a stored job for this item, or None."""
        k = item_key(item, region) + '.z'
        for d in self.read_dirs:
            try:
                with open(os.path.join(d, k), 'rb') as f:
                    return pickle.loads(zlib.decompress(f.read()))
            except (OSError, EOFError, ValueError, zlib.error, pickle.UnpicklingError):
                continue
        self.misses += 1
        return None

    @staticmethod
    def pack(reads, res):
        return zlib.compress(pickle.dumps((reads, res), protocol=pickle.HIGHEST_PROTOCOL), 1)

    def put(self, item, region, blob):
        if not self.write_dir:
            return
        p = os.path.join(self.write_dir, item_key(item, region) + '.z')
        tmp = f'{p}.{os.getpid()}.tmp'
        with open(tmp, 'wb') as f:
            f.write(blob)
        os.replace(tmp, p)
        self.written += 1

    def summary(self):
        return (f'dialog cache {self.key}: {self.hits} reused, {self.rejected} not reusable here, {self.misses} not '
                f'cached' + (f', {self.written} written' if self.write_dir else ''))


def open_for(ctx, modules, checkout, work_game, main_work_game=None, write=False):
    """The Cache of a Stage A: work_game is this checkout's WORK/<game> (written when `write`: a full Stage A),
    main_work_game main's (read by a worktree's partial). None when DS_DLG_CACHE=0."""
    if not enabled():
        return None
    key = inputs_key(modules, checkout, ctx)
    reads = [os.path.join(work_game, NAME)]
    if main_work_game and os.path.normcase(os.path.abspath(main_work_game)) != os.path.normcase(
            os.path.abspath(work_game)):
        reads.append(os.path.join(main_work_game, NAME))
    if write:
        return Cache(key, os.path.join(work_game, NAME))
    # Partial-only variants (e.g. a teleport to an unbuilt area) must never replace
    # full jobs. Keep one local variant per item and revalidate it on every use.
    local = os.path.join(work_game, NAME + '-partial')
    return Cache(key, local, [local, *reads])


def selftest():
    """Key normalization, a store/load round trip, and driver._Reads / _reads_hold on a stand-in Ctx."""
    import tempfile, types
    from translate import driver, core as C
    a = (5, 16, (), {1: 'x', 2: 'y'}, 'S005ABCD', 0x3E, {'b': 1, 'a': 2})
    b = (5, 16, (), {2: 'y', 1: 'x'}, 'S005ABCD', 0x3E, {'a': 2, 'b': 1})
    assert item_key(a, 0x3E) == item_key(b, 0x3E) != item_key(a, 0x32)
    with tempfile.TemporaryDirectory() as d:
        from items import DS2BaseType
        ctx = types.SimpleNamespace(g=types.SimpleNamespace(path=os.path.join(d, 'game')), _records=d,
                                    game='ds2', scale=1, sound_prefix='D2S', sounds=set(), song_idx={}, region_tracks={})
        def key(value):
            ctx._item_types_path = [DS2BaseType(0, bytes([value]) * 15)]
            return inputs_key([], d, ctx)
        assert key(1) == key(1) != key(2)
        c = Cache('k1', write_dir=d)
        c.put(a, 0x3E, Cache.pack({('owner', '', None): None}, ('ok', 'S005ABCD')))
        r = Cache('k1', read_dirs=[d])
        assert r.get(b, 0x3E) == ({('owner', '', None): None}, ('ok', 'S005ABCD'))
        assert r.get(a, 0x32) is None and r.misses == 1
        assert Cache('k2', read_dirs=[d]).get(a, 0x3E) is None          # another inputs key
        Cache('k2', write_dir=d)
        assert os.listdir(d) == ['k2']                                  # a full build drops the other keys
    reads = {}
    sp = driver._Reads({'G1': {7}}, 'speakers', reads)
    assert sp.get('G1', ()) == {7} and sp.get('G2', ()) == () and 'G1' in sp
    assert reads == {('speakers', 'get', 'G1'): {7}, ('speakers', 'get', 'G2'): driver._MISSING,
                     ('speakers', 'in', 'G1'): True}
    reads[('owner', '', None)] = None
    areas = {0x3E: 'D2RG3E'}
    reads[('ctx', 'has_region', (0x32,))] = True
    ctx = types.SimpleNamespace(speakers={'G1': {7}}, dialog_hosts={}, owner=None, has_region=lambda r: r in areas)
    saved, C.REGION_AREAS = C.REGION_AREAS, areas
    try:
        assert not driver._reads_hold(ctx, reads)                       # a partial without region 32
        areas[0x32] = 'D2RG32'
        assert driver._reads_hold(ctx, reads)
        ctx.speakers['G2'] = {8}
        assert not driver._reads_hold(ctx, reads)                       # G2 has a speaker here
    finally:
        C.REGION_AREAS = saved
    print('dlgcache selftest ok')


if __name__ == '__main__':
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    selftest()
