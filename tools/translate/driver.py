"""Stage A for dialogs: GPL talk handlers -> plaintext <src>/dlg/*.d + strings (ctx.tra) + TODO reports.
Stage B (tools/plain/dsrc.compile_d) turns those into DLG/TLK.
"""
import collections, gc, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gpl, gplir, items
import paths
from translate import core as C
from translate import stores
from translate.dlgbuild import DialogBuilder, TooBig, TooDeep, END, WIDEN, MAX_NEST
from plain import dsrc


class Ctx:
    def __init__(self, gpldata, areas, scale, tra=None, audio=None, records=None, item_types=None, sound_prefix='D1S',
                 game='ds1'):
        """records: the game's RECORDS folder (DS1's by default); item_types: items.base_types (DS1: from gpldata);
        sound_prefix: the BVOC WAV names SOUND plays (music.sound_effects: D1S, the DS2 build D2S); game: 'ds1' or
        'ds2', for enums that differ between the games (actions.allegiance_ea)."""
        self.g = gpldata
        self.game = game
        C.GAME = game                              # field numbering (core.fpath)
        self.sounds, self.song_idx, self.region_tracks = audio if audio else (set(), {}, {})
        self.sound_prefix = sound_prefix
        self._track_max = {}
        for t, s in self.song_idx:
            if s > self._track_max.get(t, 0):
                self._track_max[t] = s
        self.ft = gpl.field_types(gpldata)
        self.consts = C.scan_constants(gpldata, self.ft)
        self.returning = C.scan_returning(gpldata, self.ft)   # objects that come back from region 255
        self.talkers = C.scan_talkers(gpldata, self.ft)       # objects with a talk handler somewhere
        records = records or paths.RECORDS
        recs = os.path.join(records, 'item_records.json')
        recs = json.load(open(recs)) if os.path.exists(recs) else []
        C.ITEMS = items.converted_ids(gpldata if item_types is None else item_types, recs)
        C.ITEM_NAMES = {r['rdff']: r['name'] or r['base_name'] for r in recs}
        mons = os.path.join(records, 'monsters.json')
        C.MINDS = ({m['rdff_id']: m.get('mind', 2) for m in json.load(open(mons))}   # actors.py: default 2
                   if os.path.exists(mons) else {})
        self.usewith = C.scan_usewith(gpldata, self.ft)       # object -> items it reacts to (USEWITH)
        self.clock = C.scan_clock(gpldata, self.ft)           # variable -> offsets compared with the time
        self.templates = C.scan_templates(gpldata, self.ft)   # objects TRANSFORM/CLONE copy
        from translate import actions as A                     # and ARENA_BOUT's fighters
        self.templates |= {A.BOUT_CELGOR} | {oid for oid, _, _ in A.BOUT_FOES}
        self.allegiances = {}         # template oid -> {EA} SET_ALLEGIANCE gives it (bafbuild.allegiance_blocks)
        self.click_dialogs = {}       # creature oid -> dialogs its USE/LOOK clicks switch to (bafbuild)
        self.usewith_handlers = {}    # oid -> [(handler number, item, host, region, info point?)] (bafbuild)
        self.talker_clicks = {}       # talker oid -> [(U/K, handler number, UC<oid> mark)]: [Use]/[Look] replies
        self._chunks = {}
        self.areas = areas            # region id -> Area (with .name, .crop)
        self.scale = scale
        self.tra = tra if tra is not None else dsrc.TraTable()
        self.dialogs = []             # names of the .d files written
        self.pics = {}                # dialog name -> {PORT id: times reached} of its SHOW_PICs (speaker portraits)
        self.queue = collections.deque()
        self.requested = set()
        self.region = None
        self.creatures = set()        # object ids whose CRE scripts create (CLONE/TRANSFORM); the build makes them
        self.owner = None             # object id whose trigger handler is being translated (gname[6]/[7])
        self.handlers = {}            # (letter, oid) -> [(chunk, off, range, kind, region)]; index+1 = handler number
        self.script_dialogs = {}      # (chunk, off, stack, gname) -> dialog name (dialogs started by scripts)
        self.dialog_hosts = {}        # script dialog name -> {(host kind, owner, region)} of the scripts starting it
        self.speakers = {}            # talk dialog name -> {oid} of the actors it is set on (translate_regions)
        self.dialog_calls = {}        # see dialog_call
        self.call_names = set()

    def song_for_track(self, track):
        return self.song_idx.get((track, 1))

    def song_for_level(self, level):
        trk = self.region_tracks.get(self.region)
        if not trk or level <= 0:
            return None
        mx = self._track_max.get(trk, 0)
        if mx <= 0:
            return None
        lvl = min(level, mx)
        return self.song_idx.get((trk, lvl)) or self.song_idx.get((trk, 1))

    def entity_handler(self, letter, oid, chunk, off, rng, kind):
        """Register an object trigger handler -> its number (value of the T<letter><oid> variable)."""
        hs = self.handlers.setdefault((letter, oid), [])
        for i, h in enumerate(hs):
            if h[:4] == (chunk, off, rng, kind):
                return i + 1
        hs.append((chunk, off, rng, kind, self.region))
        return len(hs)

    def dialog_call(self, dlg, chunk, entry, stop, seed):
        """Text-free code a dialog can't branch on (a dynamic loop, a collapsed IF), run by a script instead:
        dialog `dlg` sets the returned (variable, scope) to 1 at GPL (chunk, entry), and bafbuild translates
        the code from there to `stop` into the scripts of the dialog's hosts (translate_inits). A talk dialog's
        call is LOCALS (its speaker's script runs it); a script dialog's is GLOBAL (the script that started it).
        `seed`: static values {var key: value} the code starts from. A GLOBAL call belongs to one dialog (its
        hosts run it; another dialog's hosts must not run it too), a LOCALS call is shared by talk dialogs."""
        scope = 'GLOBAL' if dlg in self.dialog_hosts else 'LOCALS'
        key = (scope, dlg if scope == 'GLOBAL' else None, chunk, entry, stop, tuple(sorted(seed.items(), key=repr)))
        if key not in self.dialog_calls:
            h = zlib.crc32(repr(key).encode())
            name = f'PW{h:08X}'
            while name in self.call_names:
                h = (h + 1) & 0xFFFFFFFF; name = f'PW{h:08X}'
            self.call_names.add(name)
            self.dialog_calls[key] = {'var': name, 'scope': scope, 'chunk': chunk, 'entry': entry, 'stop': stop,
                                      'seed': dict(seed), 'dialogs': set()}
        c = self.dialog_calls[key]
        c['dialogs'].add(dlg)
        return c['var'], scope

    def script_dialog(self, chunk, off, stack, gname, host=None, seed=None):
        """A dialog that a script starts at GPL (chunk, off) inside the calls `stack` [(chunk, return addr)],
        with gname objects `gname` ({n: object text}) -> dialog name. Plain talk-handler names when possible.
        `host` (kind, owner, region) of the script, recorded in dialog_hosts (it runs the dialog's calls).
        `seed`: static values {var key: value} the starting script set (e.g. a TELEPORT destination written
        just before the dialog); the dialog starts from them, and a start with other values is another copy."""
        site = (chunk, off, tuple(stack), tuple(sorted(gname.items())))
        sd = dict(seed or {})
        k = C.REG_OTHER
        if f'_reg{k}' in sd and not C.reads_reg_from(self, chunk, off, k, stack):
            sd.pop(f'_reg{k}', None); sd.pop(f'_regid{k}', None)
        seed = tuple(sorted(sd.items(), key=repr))
        key = site + (seed,) if seed else site
        if key not in self.script_dialogs:
            # stable name (scenarios refer to it): S<chunk><16-bit hash of the entry point>, probing on a clash
            h = zlib.crc32(repr(site).encode()) & 0xFFFF
            name = f'S{chunk:03d}{h:04X}'
            while name in self.requested:
                h = (h + 1) & 0xFFFF; name = f'S{chunk:03d}{h:04X}'
            self.script_dialogs[key] = name
            self.requested.add(name)
            self.queue.append((chunk, off, tuple(stack), dict(gname), name, self.region, dict(seed)))
        hosts = self.dialog_hosts.setdefault(self.script_dialogs[key], set())
        if host is not None:
            hosts.add(host)
        return self.script_dialogs[key]

    def chunk(self, num):
        if num not in self._chunks:
            self._chunks[num] = gplir.Chunk(self.g, 'GPL ', num, self.ft)
        return self._chunks[num]

    def has_region(self, r):
        return r in self.areas

    def region_area(self, r):
        return self.areas[r].name if r in self.areas else None

    def point(self, r, tx, ty):
        a = self.areas[r]
        x0, y0, x1, y1 = a.crop
        px = (min(max(tx * 16 + 8, x0), x1 - 1) - x0) * self.scale
        py = (min(max(ty * 16 + 8, y0), y1 - 1) - y0) * self.scale
        return a.name, px, py

    def request_dialog(self, chunk, off):
        name = C.dlg_name(chunk, off)
        if name not in self.requested:
            self.requested.add(name); self.queue.append((chunk, off))
        return name

    def door(self, oid):
        """The ARE door (doors.DoorRef) that object `oid` is a leaf of, or None (not a door, or an actor)."""
        if not hasattr(self, '_doors'):
            self._doors = {}
            for r, a in self.areas.items():
                for _wed, grp, _tiles in getattr(a, 'door_groups', []):
                    ref = C.DoorRef(f'DR{grp[0].oid}', r, [c for d in grp for c in d.cells],
                                    any(d.toggle for d in grp), bool(grp[0].state & 0x0E))
                    for d in grp:
                        self._doors[d.oid] = ref
        return self._doors.get(oid)

    def toggle(self, door):
        """Record a REQUEST 5 on toggled scenery `door` (DoorRef); bafbuild.toggle_blocks works it in every area
        that has a door of that name (an object placed in two regions has one DoorRef)."""
        if not hasattr(self, 'toggles'):
            self.toggles = set()
        self.toggles.add(door.name)

    def cell_door(self, r, x, y):
        """Hidden ARE door over GMAP cell (x, y) of region r (BLOCK/UNBLOCK_CELL), recorded in self.cell_doors
        so the build adds it (rgn2area.add_cell_doors)."""
        if not hasattr(self, 'cell_doors'):
            self.cell_doors = {}
        self.cell_doors.setdefault(r, set()).add((x, y))
        return C.DoorRef(f'C{r:02X}{x:02X}{y:02X}', r, [(x, y)], False, False)   # = rgn2area.cell_door_name

    def cell_sight(self, r, x, y):
        """Record that scripts also BLOCK/UNBLOCK_SIGHT on cell door (x, y) of region r so it is built opaque."""
        if not hasattr(self, 'cell_sights'):
            self.cell_sights = {}
        self.cell_sights.setdefault(r, set()).add((x, y))

    def follow(self, oid, target):
        """Record a FOLLOW of `target` (IE object text) by object `oid` -> the target's index (follow_var).
        bafbuild.follow_blocks writes the follow loop into oid's script; index 0 is always Player1."""
        if not hasattr(self, 'followers'):
            self.followers = {}
        ts = self.followers.setdefault(oid, ['Player1'])
        if target not in ts:
            ts.append(target)
        return ts.index(target)

    def dialog_walk(self, oid, px, py):
        """Record a GOXY of object `oid` to (px, py) inside a dialog -> its 1-based index (core.walk_var);
        bafbuild.walk_blocks writes the walk into oid's script."""
        if not hasattr(self, 'dialog_walks'):
            self.dialog_walks = {}
        ps = self.dialog_walks.setdefault(oid, [])
        if (px, py) not in ps:
            ps.append((px, py))
        return ps.index((px, py)) + 1

    def range_mirror(self, oid, r, other=None):
        """A script tests the party's distance to creature `oid` (within `r` search-map units) and is neither
        of them (core.mirror_formula) -> the formula on the mirror global, recorded so that
        bafbuild.mirror_blocks keeps the global in the creature's script. None: `oid` is no creature the build
        makes (no CRE to carry the script). Several copies can exist (placed more than once, or a
        TRANSFORM/CLONE template): then the count alone decides (a dead copy leaves it, Die(); it is an area
        variable, so copies in an area the party left do not count elsewhere); an object
        placed once is also tested as in the reader's area and alive (DS: 999 when it is not there).
        `other`: the distance is to creature `other`, not the party (task range-creature-pair)."""
        if not hasattr(self, 'range_mirrors'):
            self.range_mirrors = {}       # oid -> {r (party) or (r, other)}
            self._placed = collections.Counter()
            for a in self.areas.values():
                per = collections.Counter(act['oid'] for act in a.actors if act.get('oid', 0) > 0)
                for o, k in per.items():
                    self._placed[o] = max(self._placed[o], k)
        if any(o is not None and not self._placed[o] and o not in self.creatures for o in (oid, other)):
            return None                   # `other` too: a door or info point is no "DS<oid>" Range can find
        self.range_mirrors.setdefault(oid, set()).add(r if other is None else (r, other))
        near = ('lit', f'GlobalGT("{C.mirror_var(oid, r, other)}","MYAREA",0)')
        if self._placed[oid] > 1 or oid in self.creatures or oid in self.templates:
            return near
        name = f'"{C.obj_script_name(oid)}"'
        return ('and', [near, ('lit', f'InMyArea({name})'), ('not', ('lit', f'StateCheck({name},{C.STATE_DEAD})'))])

    def creature(self, oid):
        """CRE resref for object `oid`, recorded so the build writes that CRE."""
        self.creatures.add(oid)
        return C.cre_name(oid)

    def trap(self, oid):
        """CRE resref of the helper creature for trap object `oid` (REQUEST 7), recorded so the build writes it
        invisible, with its trap script and SPL (tools/traps.py)."""
        if not hasattr(self, 'traps'):
            self.traps = set()
        self.traps.add(oid)
        return self.creature(oid)

    def effect(self, oid):
        """Effect BAM resref for object `oid` (REQUEST 17), recorded so the build writes it
        (sprites.effect_bam)."""
        if not hasattr(self, 'effects'):
            self.effects = set()
        self.effects.add(oid)
        return C.effect_name(oid)

    def string_ref(self, text):
        """A string used inside an action argument -> '@id' (resolved to a strref by the D compiler)."""
        return f'@{self.tra.ref(text)}'


def talk_triggers(gpldata, rid):
    """[(object id, chunk, offset)] for CREATE_TALKTO_TRIGGER in the region's MAS."""
    out = []
    if rid not in gpldata.types.get('MAS ', {}):
        return out
    for ins in gplir.decode(gpl.chunk(gpldata, 'MAS ', rid), gpl.field_types(gpldata)):
        if ins.name == 'CREATE_TALKTO_TRIGGER':
            off, ch, who = ins.args
            if off[0] == 'num' and ch[0] == 'num' and who[0] == 'name':
                out.append((who[1], ch[1], off[1]))
    return out


def dialog_source(b: DialogBuilder, todo_lines=()):
    """Builder -> plaintext D states (texts as strings, labels s<index>), root states first."""
    root_of = {}
    for cond, s in b.roots:
        if s in root_of:
            continue
        try:
            root_of[s] = C.to_triggers(cond) or 'True()'
        except C.Untranslatable as e:
            if C.simplify(cond) == ('const', False):        # never true: not 'True()' (range-condition-folding)
                root_of[s] = 'False()'
                continue
            b.todo.append((None, -1, '', f'root condition: {e}')); root_of[s] = 'True()'
    # IE root order = state-trigger order = state index order among roots -> renumber roots first
    order = list(dict.fromkeys(s for _, s in b.roots if s in root_of))
    # only states a root reaches: a dropped alternative (core.unsat in merge_alts) or a root cloned with
    # pre-actions (build) can leave a trigger-less state no transition targets (the builder emits no EXTERN)
    seen, todo = set(order), list(order)
    while todo:
        for t in b.states[todo.pop()]['trans']:
            if t['next'] != END and t['next'] not in seen:
                seen.add(t['next']); todo.append(t['next'])
    rest = [i for i in range(len(b.states)) if i in seen and i not in root_of]
    remap = {old: new for new, old in enumerate(order + rest)}
    out = []
    for old in order + rest:
        s = b.states[old]
        trans = []
        for t in s['trans']:
            try:
                trig = C.to_triggers(t['cond'])
            except C.Untranslatable as e:
                if C.simplify(t['cond']) == ('const', False):
                    trig = 'False()'
                else:
                    b.todo.append((None, -1, '', f'transition condition: {e}')); trig = None
            trans.append({'trigger': trig, 'reply': t['text'], 'actions': C.order_actions(t['actions']),
                          'next': f's{remap[t["next"]]}' if t['next'] != END else None})
        if not trans:
            trans = [{'trigger': None, 'reply': None, 'actions': [], 'next': None}]
        out.append({'label': f's{remap[old]}', 'trigger': root_of.get(old), 'text': s['text'], 'trans': trans})
    return out




def write_dialog(b: DialogBuilder, ctx, src_dir, header=''):
    """Stage A: write <src>/dlg/<name>.d (strings go to ctx.tra)."""
    states = dialog_source(b)
    todo = [todo_line(b.name, *t) for t in dict.fromkeys(b.todo)]
    head = header + ('\nUntranslated GPL (TODO):\n' + '\n'.join(todo) if todo else '')
    text = dsrc.write_d(b.name, states, ctx.tra, head)
    os.makedirs(os.path.join(src_dir, 'dlg'), exist_ok=True)
    with open(os.path.join(src_dir, 'dlg', b.name + '.d'), 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return todo


def todo_line(name, c, a, txt, why):
    return f'{name}: GPL {c}@{a:#06x} {txt}  -- {why}' if c is not None else f'{name}: {why}'


def translate_regions(ctx, regions, src_dir):
    """Stage A for dialogs: translate talk handlers of `regions` into <src>/dlg/*.d (+ ctx.tra strings)
    and <src>/todo/todo_rgnXX.txt. Returns ({region: {oid: dlg}}, stats, todo reasons)."""
    report_dir = os.path.join(src_dir, 'todo')
    os.makedirs(report_dir, exist_ok=True)
    assign, stats = {}, collections.Counter()
    stores.scan(ctx, [t for rid in regions for t in talk_triggers(ctx.g, rid)])   # merchants -> STO stock
    reasons = collections.Counter()
    for rid in regions:
        ctx.region = rid
        assign[rid] = {}
        for oid, ch, off in talk_triggers(ctx.g, rid):
            assign[rid][oid] = ctx.request_dialog(ch, off)
            ctx.speakers.setdefault(assign[rid][oid], set()).add(oid)
        todo_lines = drain(ctx, src_dir, stats, reasons)
        with open(os.path.join(report_dir, f'todo_rgn{rid:02X}.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(todo_lines) + '\n')
    return assign, stats, reasons


ONLY = set(os.environ.get('DLG_ONLY', '').split())   # dev: build only these dialogs (try_region.py)


def drain(ctx, src_dir, stats, reasons):
    """Build every queued dialog: talk handlers (chunk, off) and script-started dialogs
    (chunk, off, stack, gname objects, name, region). Returns TODO lines."""
    # A dialog build allocates millions of objects that mostly stay alive while it runs (memo copies,
    # formulas), so the cyclic GC kept re-walking the growing heap: ~20% of DS2 region 01's time
    # (ds2-region01-dialog-cost). The builds make no reference cycles (see core._clobber_walk), so
    # refcounting frees their garbage; the GC runs again once the queue is empty.
    enabled = gc.isenabled()
    gc.disable()
    try:
        return _drain(ctx, src_dir, stats, reasons)
    finally:
        if enabled:
            gc.enable()


def _drain(ctx, src_dir, stats, reasons):
    todo_lines = []
    region = ctx.region
    while ctx.queue:
        item = ctx.queue.popleft()
        if len(item) == 2:
            (ch, off), stack, gname, name, seed = item, (), None, C.dlg_name(*item), {}
            what = f'talk handler @{off:#06x} (region {ctx.region:02X})'
        else:
            ch, off, stack, gname, name, ctx.region, seed = item
            what = (f'started by a script @{off:#06x} (region {ctx.region:02X})'
                    + (f', inside calls {[(c, hex(a)) for c, a in stack]}' if stack else ''))
        if ONLY and name not in ONLY:
            continue
        saved, saved_static = dict(C.GNAME_OBJECT), dict(C.GNAME_STATIC)
        C.DIALOG_SPEAKERS = tuple(sorted(ctx.speakers.get(name, ()))) if len(item) == 2 else ()
        if gname is not None:
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(gname)
        hosts = ctx.dialog_hosts.get(name)
        if hosts and {(h[0], h[2]) for h in hosts} == {('region', ctx.region)}:
            C.GNAME_STATIC[C.REG_REGION] = ctx.region      # started only by move triggers of one region
        ctx.in_dialog = True             # actions.GOXY defers walks to the walker's script (walk_blocks)
        try:
            # too big: retry with less path sensitivity, then without forking on text-free IFs, then
            # without forking on SEARCH / RAND assignments (several independent flags fork 2^n variants)
            tries = ((WIDEN, False, True), (1, False, True), (0, False, True), (0, True, True), (0, True, False))
            moot = None                  # (collapse, forks) of a too-big try the widen limit did not affect
            for widen, collapse, forks in tries:
                if moot == (collapse, forks):
                    continue             # a lower widen limit would rebuild it identically and fail again
                b = DialogBuilder(ctx, name, widen, collapse)
                b.fork_sets = forks
                try:
                    ok = b.build(ch, off, stack, fresh=len(item) == 2, seed=seed); break
                except TooBig as ex:
                    if not forks or isinstance(ex, TooDeep):
                        raise
                    moot = (collapse, forks) if b.widen_moot else None
        except TooBig as ex:
            stats['too_big'] += 1
            deep = f'a loop nests over {MAX_NEST} runs, ' if isinstance(ex, TooDeep) else ''
            todo_lines.append(f'{name}: TOO BIG ({deep}{len(b.states)} states, {b.runs} runs, {b.copies} copies; '
                              f'GPL chunk {ch} {what})'); continue
        except RecursionError:
            stats['recursion'] += 1; todo_lines.append(f'{name}: recursion limit'); continue
        finally:
            ctx.in_dialog = False
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(saved)
            C.GNAME_STATIC.clear(); C.GNAME_STATIC.update(saved_static)
            C.DIALOG_SPEAKERS = ()
        if not ok:
            stats['no_text'] += 1; todo_lines.append(f'{name}: no text (needs BCS)'); continue
        todo = write_dialog(b, ctx, src_dir, f'{name}: GPL chunk {ch} {what}')
        ctx.dialogs.append(name)
        if b.pics:
            ctx.pics[name] = b.pics
        stats['dialogs'] += 1; stats['states'] += len(b.states); stats['todo'] += len(todo)
        for c, a, txt, why in dict.fromkeys(b.todo):
            reasons[re.sub(r'\d+', '#', why.split(':')[0])[:60]] += 1
        todo_lines += todo
    ctx.region = region
    return todo_lines
