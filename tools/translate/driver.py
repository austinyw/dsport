"""Stage A for dialogs: GPL talk handlers -> plaintext <src>/dlg/*.d + strings (ctx.tra) + TODO reports.
Stage B (tools/plain/dsrc.compile_d) turns those into DLG/TLK.
"""
import collections, gc, json, os, re, struct, sys, time, weakref, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import areaproj, buildslots, fli2mve, gff, gpl, gplir, items
import paths
from translate import core as C
from translate import dialogcache, dlgportraits, foldarith, gamelevel, hostilesight, idvars, runtime, stores, submaps, tryhints
from translate.dlgbuild import DialogBuilder, TooBig, TooDeep, CellsTooBig, END, WIDEN, MAX_NEST
from plain import dsrc


class Ctx:
    _ahead = None                 # _Ahead: dialogs the pool builds before _drain gets to them

    def __init__(self, gpldata, areas, scale, tra=None, audio=None, records=None, item_types=None, sound_prefix='D1S',
                 game='ds1'):
        """records: the game's RECORDS folder (DS1's by default); item_types: items.base_types (DS1: from gpldata);
        sound_prefix: the BVOC WAV names SOUND plays (music.sound_effects: D1S, the DS2 build D2S); game: 'ds1' or
        'ds2', for enums that differ between the games (actions.allegiance_ea)."""
        self.g = gpldata
        self.game = game
        self._records = records or paths.RECORDS
        # what a worker process rebuilds item_types from: a GFF by its path, items.base_types' list (DS2) as is
        # (without it the workers fell back to GPLDATA's IT1R, which DS2 lacks: ds2-main-build-baseline)
        self._item_types_path = item_types if isinstance(item_types, list) else getattr(item_types, 'path', None)
        self._pool = None
        self.dialog_cache = None      # the dialogcache.Cache, opened by the first drain; False: off
        C.GAME = game                              # field numbering (core.fpath)
        C.REGION_AREAS = {r: a.name for r, a in areas.items()}   # gname[4] tests -> AreaCheck (core._region_cmp)
        self.sounds, self.song_idx, self.region_tracks = audio if audio else (set(), {}, {})
        self.sound_prefix = sound_prefix
        self._track_max = {}
        for t, s in self.song_idx:
            if s > self._track_max.get(t, 0):
                self._track_max[t] = s
        self.ft = gpl.field_types(gpldata)
        self.consts = C.scan_constants(gpldata, self.ft)
        C.scan_var_values(gpldata, self.ft)                 # constants each variable holds (money tests)
        idvars.scan(gpldata, self.ft, gff.game_file(os.path.dirname(gpldata.path), 'RESOURCE.GFF'))   # ids, counts
        C.scan_count_vars(gpldata, self.ft)                 # locals that only ever hold one item total
        C.scan_other1_ids(gpldata, self.ft)                # objects each chunk's SET_OTHER names
        self.returning = C.scan_returning(gpldata, self.ft)   # objects that come back from region 255
        C.STORED_NAMES.clear()
        C.STORED_NAMES.update(f'"{C.obj_script_name(o)}"' for o in self.returning)
        C.MULTI_COPY = {o for a in areas.values()
                        for o, k in collections.Counter(p[0] for p in getattr(a, 'placements', ())).items() if k > 1}
        self.talkers = C.scan_talkers(gpldata, self.ft)       # objects with a talk handler somewhere
        records = records or paths.RECORDS
        recs = os.path.join(records, 'item_records.json')
        recs = json.load(open(recs, encoding='utf-8')) if os.path.exists(recs) else []
        C.ITEMS = items.converted_ids(gpldata if item_types is None else item_types, recs)
        C.ITEM_NAMES = {r['rdff']: r['name'] or r['base_name'] for r in recs}
        C.ITEM_CHARGES = {r['rdff']: r.get('charges', 0) for r in recs if r.get('charges', 0)}
        C.ITEM_VALUES = {r['rdff']: r['value'] for r in recs if r.get('value')}
        mons = os.path.join(records, 'monsters.json')
        C.MINDS = ({m['rdff_id']: m.get('mind', 2) for m in json.load(open(mons, encoding='utf-8'))}   # actors.py: default 2
                   if os.path.exists(mons) else {})
        # DS1 creatures hostile by their record, though their CREs are built neutral (actions.new_copy)
        self.hostile_records = {m['rdff_id'] for m in json.load(open(mons, encoding='utf-8')) if m.get('allegiance') == 2} \
            if game == 'ds1' and os.path.exists(mons) else set()
        C.DEFENSE_CODES = ({m['rdff_id']: m.get('special_def') or 0 for m in json.load(open(mons, encoding='utf-8'))}
                           if os.path.exists(mons) else {})
        self.usewith = C.scan_usewith(gpldata, self.ft, {r: {abs(p[4]) for p in a.region.etab} for r, a in areas.items()
                                                         if hasattr(a, 'region')})       # object -> items it reacts to (USEWITH)
        C.scan_use_hosts(gpldata, self.ft)                    # USE handler -> the objects it is put on
        self.clock = C.scan_clock(gpldata, self.ft)           # variable -> offsets compared with the time
        self.times = C.scan_times(gpldata, self.ft)           # names of all variables that hold a time
        C.scan_sum_guards(gpldata, self.ft)                   # sums of variables copy_set must leave out
        # objects TRANSFORM/CLONE copy; objects a TRANSFORM replaces
        self.templates, self.transformed = C.scan_transforms(gpldata, self.ft)
        self.sensed = C.scan_sensed(gpldata, self.ft)          # objects with a sight/attack trigger
        # their guard: dispatch_guard; their HUNTs: own_hunt_block
        self.hostile_sight, self.own_hunts = hostilesight.armed_hostile(gpldata, self.ft, game)
        from translate import actions as A                     # and ARENA_BOUT's fighters
        self.templates |= {A.BOUT_CELGOR} | {oid for oid, _, _ in A.BOUT_FOES}
        if C.GAME == 'ds1':                                     # and GPL 98's random encounter monsters
            from translate import encounters as E
            self.templates |= E.template_oids(gpldata, self.ft)
        else:                                                   # GPL 45's road groups: CLONE(NUMTONAME(lnum[15|16]))
            from translate import patrol
            self.templates |= {oid for g in patrol.GROUPS.items() for oid in g}
        # creatures only a computed or nested CLONE makes and a SET_ALLEGIANCE names: it reaches all their copies
        # too (a new copy starts with its own allegiance: actions.new_copy)
        self.copied = (C.scan_created(gpldata, self.ft, clones=True) & C.scan_allied(gpldata, self.ft)) - self.templates
        self.allegiances = {}         # template oid -> {EA} SET_ALLEGIANCE gives it (bafbuild.allegiance_blocks)
        self.click_dialogs = {}       # creature oid -> dialogs its USE/LOOK clicks switch to (bafbuild)
        self.clicks = {}              # click dialog name -> the creatures' oids (bafbuild; read by DialogBuilder.build)
        self.click_next = {}          # placed object -> the usable creature its USE makes of it (actions, TRANSFORM)
        self.idle_next = {}           # the same for its idle handler (actions._made_of_idle)
        self.usewith_handlers = {}    # oid -> [(handler number, item, host, region, info point?)] (bafbuild)
        self.talker_clicks = {}       # talker oid -> [(U/K, handler number, UC<oid> mark)]: [Use]/[Look] replies
        self._chunks = {}
        self.areas = areas            # region id -> Area (with .name, .crop)
        self.scale = scale
        self.tra = tra if tra is not None else dsrc.TraTable()
        self.dialogs = []             # names of the .d files written
        self.root_pics = {}           # dialog name -> dlgportraits.root_counts of its first pages
        self.no_pics = []             # dialogs built without portrait actions (too big with them: build_tries)
        self.pics = {}                # dialog name -> {PORT id: times reached} of its SHOW_PICs (speaker portraits)
        self.queue = collections.deque()
        self.requested = set()
        self.talk_regions = {}        # queued talk dialog (chunk, off) -> region of the script/dialog asking for it
        self.region = None
        self.creatures = set()        # object ids whose CRE scripts create (CLONE/TRANSFORM); the build makes them
        self.owner = None             # object id whose trigger handler is being translated (gname[6]/[7])
        self.handlers = {}            # (letter, oid) -> [(chunk, off, range, kind, region)]; index+1 = handler number
        self.handler_regions = {}     # (letter, oid, chunk, off, range, kind) -> [every region that registers it]
        self.script_dialogs = {}      # (chunk, off, stack, gname) -> dialog name (dialogs started by scripts)
        self.dialog_jobs = {}         # that key without a stack the dialog can't read -> (job name, {site names})
        self.dialog_leaders = {}      # (region, a job key without its host) -> the first job with it
        self.dialog_followers = {}    # job another host started -> its leader (see _follow)
        self.dialog_built = set()     # the jobs _drain is through with (built, failed or shared)
        self.dialog_aliases = {}      # follower that takes its leader's dialog instead of a build -> leader
        self.dialog_hosts = {}        # script dialog name -> {(host kind, owner, region)} of the scripts starting it
        self.speakers = {}            # talk dialog name -> {oid} of the actors it is set on (translate_regions)
        self.dialog_calls = {}        # see dialog_call
        self.call_names = set()
        self.talk_regions = {}        # talk dialog name -> {region whose MAS gives it: {oid}} (translate_regions)
        self.dialog_cells = {}        # dialog name -> ({DSC* cell globals it tests}, {regions built in}): note_cells
        self.later_dialogs = {}       # placed oid -> talk dialogs its region's scripts give it besides the ARE one (DS2)
        self.dialog_given = set()     # (object id, or a dialog name for its speakers; the dialog it is given): note_cells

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
        regions = self.handler_regions.setdefault((letter, oid, chunk, off, rng, kind), [])
        if self.region not in regions:
            regions.append(self.region)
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
        scope = 'GLOBAL' if dlg in self.dialog_hosts or C.guard_call_region(dlg, chunk, entry) else 'LOCALS'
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
        # started by a move-box handler: its facing tests fold the same way in the dialog (a click handler's
        # facing, bafbuild.click_facing, stays out: its dialogs keep their seeds and names)
        # Not DS1's boxes of any direction: no DS1 dialog tests a facing, the seed would only make copies
        if C.WALKER_FACING and not C.CLICK_FACING and (C.GAME == 'ds2' or len(C.WALKER_FACING) < 8):
            sd['_facing'] = tuple(sorted(C.WALKER_FACING))
        for k in (C.REG_OTHER, 6):
            if f'_reg{k}' in sd and not C.reads_reg_from(self, chunk, off, k, stack):
                sd.pop(f'_reg{k}', None); sd.pop(f'_regid{k}', None)
        seed = tuple(sorted(sd.items(), key=repr))
        key = site + (seed,) if seed else site
        if host is not None and host[0] in C.REGION_HOSTS and host[2] == self.region \
                and C.reads_reg_from(self, chunk, off, C.REG_REGION, stack):
            # one copy per region when the dialog tests the current region (gname[4]): each copy knows it
            # (Winchester's tunnel, GPL 82@0x02d2, started in regions 0x37 and 0x39: ds2-rg3a-unreachable)
            key += (('_region', host[2]),)
        if key not in self.script_dialogs:
            # stable name (scenarios refer to it): S<chunk><16-bit hash of the entry point>, probing on a clash
            h = zlib.crc32(repr(site).encode()) & 0xFFFF
            name = f'S{chunk:03d}{h:04X}'
            while name in self.requested:
                h = (h + 1) & 0xFFFF; name = f'S{chunk:03d}{h:04X}'
            self.requested.add(name)
            # the dialog is the same from every start that differs only in what it can't read (the stack past
            # core.stack_key, gname objects and register seeds it never reads): one job for all of them, built
            # from the first one's start and named (dlgdedupe.apply) after the lowest of their names, so the
            # names scenarios use stay. Per host: a GLOBAL dialog_call of the dialog runs in its hosts' scripts, and
            # a copy another host started would run it there too (S173000F's 16 copies differ only in that call).
            # Whether there is a call is known only once it is built, so another host's job follows the first one
            # (dialog_followers) and _drain builds it only if that one registered a call
            # A dead OTHER or GETXY value goes out of the job key only: `key` keeps the names, and the build may
            # need it to split its states as before (build_tries)
            dead = C.dead_registers(self, chunk, off, stack, sd)
            live = tuple((s, v) for s, v in seed if s not in dead)
            reads = lambda r: C.reads_reg_from(self, chunk, off, r, stack)
            jkey = (host, chunk, off, C.stack_key(self, chunk, off, stack),
                    tuple((r, v) for r, v in site[3] if reads(r)),
                    tuple((s, v) for s, v in live
                          if not C.seed_registers(s) or any(reads(r) for r in C.seed_registers(s)))) \
                + key[len(site) + bool(seed):]
            job = self.dialog_jobs.get(jkey)
            if job is None:
                self.dialog_jobs[jkey] = (name, {name})
                leader = self.dialog_leaders.setdefault((self.region,) + jkey[1:], name)
                if leader != name:
                    self.dialog_followers[name] = leader
                self.queue.append((chunk, off, tuple(stack), dict(gname), name, self.region, dict(seed)))
            else:
                job[1].add(name)
                name = job[0]
            self.script_dialogs[key] = name
        hosts = self.dialog_hosts.setdefault(self.script_dialogs[key], set())
        if host is not None:
            hosts.add(host)
        if self._ahead is not None and self.queue and self.queue[-1][-3:-2] == (self.script_dialogs[key],):
            self._ahead.script(self.queue[-1])
        return self.script_dialogs[key]

    def chunk(self, num):
        """GPL chunk `num`; a MAS as ('MAS ', n) (core.reads_reg_from from an area script) or, from 1000 on, as
        n + 1000 (bafbuild.InitBuilder.cid, the locals' chunk)."""
        if num not in self._chunks:
            tag, n = num if isinstance(num, tuple) else ('GPL ', num) if num < 1000 else ('MAS ', num - 1000)
            self._chunks[num] = C.flag_sums(gplir.Chunk(self.g, tag, n, self.ft))
        return self._chunks[num]

    def has_region(self, r):
        return r in self.areas

    def region_area(self, r):
        return self.areas[r].name if r in self.areas else None

    def point(self, r, tx, ty):
        a = self.areas[r]
        x0, y0, x1, y1 = a.crop
        px, py = areaproj.of(a, self.scale).to_px(min(max(tx * 16 + 8, x0), x1 - 1), min(max(ty * 16 + 8, y0), y1 - 1))
        return a.name, px, py

    def request_dialog(self, chunk, off):
        name = C.dlg_name(chunk, off)
        if name not in self.requested:
            self.requested.add(name); self.queue.append((chunk, off))
            self.talk_regions[(chunk, off)] = self.region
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
                        # a copy only one region has (toggled scenery) must not name that region for the others
                        self._doors[d.oid] = ref
        return self._doors.get(oid)

    def placed_actor(self, oid):
        """Is object `oid` placed as an actor in an area (or in the storage region)?"""
        return oid in self.toggle_sets()[1]

    def toggle(self, door):
        """Record a REQUEST 5 on toggled scenery `door` (DoorRef); toggles.blocks works it in every area
        that has a door of that name (an object placed in two regions has one DoorRef)."""
        if not hasattr(self, 'toggles'):
            self.toggles = set()
        self.toggles.add(door.name)

    def toggle_sets(self):
        """(objects whose toggled state has its own resting picture and is no door: doors.scenery_frames,
        objects placed as actors in an area or in the storage region 0xFF) for toggle_actor."""
        if not hasattr(self, '_toggle_sets'):
            import doors
            from region import Game, Region
            game = Game(os.path.dirname(self.g.path))
            pics = frozenset(o for o in game.objex.types.get('OJFF', {})
                             if not doors.is_door(game, o) and doors.scenery_frames(game, o) is not None)
            placed = {act['oid'] for a in self.areas.values() for act in getattr(a, 'actors', ())
                      if act.get('oid', 0) > 0}
            if 0xFF in game.region_files():
                placed |= {abs(e[4]) for e in Region(game, 0xFF).etab}
            self._toggle_sets = (pics, frozenset(placed))
        return self._toggle_sets

    def toggle_actor(self, oid):
        """REQUEST 5 on object `oid`: True when it is an actor with a toggled picture (placed as an actor, kept
        in storage or created by a script; toggle_sets), recorded in self.toggle_actors so the build writes
        its second animation (actors.ActorBuilder.build_toggled)."""
        pics, placed = self.toggle_sets()
        if oid not in pics or (oid not in placed and oid not in self.creatures):
            return False
        if not hasattr(self, 'toggle_actors'):
            self.toggle_actors = set()
        self.toggle_actors.add(oid)
        return True

    def cell_door(self, r, x, y):
        """Hidden ARE door over GMAP cell (x, y) of region r (BLOCK/UNBLOCK_CELL), recorded in self.cell_doors
        so the build adds it (rgn2area.add_cell_doors)."""
        if not hasattr(self, 'cell_doors'):
            self.cell_doors = {}
        self.cell_doors.setdefault(r, set()).add((x, y))
        return C.DoorRef(f'C{r:02X}{x:02X}{y:02X}', r, [(x, y)], False, False)   # = rgn2area.cell_door_name

    def cell_sight(self, r, x, y):
        """Record that scripts also BLOCK/UNBLOCK_SIGHT on cell door (x, y) of region r so it is built opaque. A
        doors.SIGHT_ONLY cell has no cell_door: this makes its door. -> the door"""
        if not hasattr(self, 'cell_sights'):
            self.cell_sights = {}
        self.cell_sights.setdefault(r, set()).add((x, y))
        return C.DoorRef(f'C{r:02X}{x:02X}{y:02X}', r, [(x, y)], False, False)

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

    def range_mirror(self, oid, r, other=None, los=False):
        """A script tests the party's distance to creature `oid` (within `r` search-map units) and is neither
        of them (core.mirror_formula). Hybrid (task range-nto-reland, user's choice (d) in
        range-nto-every-copy):
        - `oid` placed once in every area and not made by CREATE/CLONE/TRANSFORM -> `oid` present and alive
          and NextTriggerObject("DS<oid>") Range(Player1, r) (core.nto_lit; task range-mirror-native-nto).
        - several copies can exist (placed more than once in an area, created, or a TRANSFORM/CLONE
          template) -> the mirror global (bafbuild.mirror_blocks keeps it in the creature's script): it counts
          every copy, where NextTriggerObject takes only the first match (D1RG28's six worshippers DS63,
          scenario dialog_event_cell_row). A dead copy leaves the count (Die()); it is an area variable, so
          copies in an area the party left do not count elsewhere.
        None: `oid` is no creature the build makes or places (no actor to find or to carry the script).
        "Created" is a scan of the GPL (core.scan_created), not self.creatures: that set grows while scripts are
        translated, so the answer would depend on their order (task range-mirror-static-copies). Whether `oid`
        exists at all is asked of the literal operands (self.templates) and self.creatures, not of the scan: an
        id only a computed CLONE names may never be made (DS2 GPL 197's 130: the CLONE is a TODO), and a script
        that waits for it to come near would wait forever.
        `other`: the distance is to creature `other`, not the party (task range-creature-pair), which must be
        present and alive too (DS: 999).
        `los`: the test is a GET_LOS (task get-los-visual-range), which takes such a template only when it has a
        monster record (C.MINDS): scenery and items are no viewers or targets.
        An id that only a rename makes (C.renamed_ids) is a creature too: SetScriptName gives it the name, so it is
        found as "DS<oid>" from then on and is absent before (task runtime-object-rename)."""
        if not hasattr(self, 'range_mirrors'):
            self.range_mirrors = {}       # oid -> {r (party) or (r, other)}
        self.count_placed()
        if any(o is not None and not self._placed[o] and o not in self.creatures and o not in C.renamed_ids()
               and (o not in self.templates or los and o not in C.MINDS) for o in (oid, other)):
            return None                   # `other` too: a door or info point is no "DS<oid>" Range can find
        if {(C.GAME, oid), (C.GAME, other)} & C.SCENERY_ONLY:
            return None
        if self._placed[oid] > 1 or oid in self._made or oid in C.renamed_copies():
            self.range_mirrors.setdefault(oid, set()).add(r if other is None else (r, other))
            return ('lit', f'GlobalGT("{C.mirror_var(oid, r, other)}","MYAREA",0)')
        x = f'"{C.obj_script_name(oid)}"'
        to = 'Player1' if other is None else f'"{C.obj_script_name(other)}"'
        parts = [C.nto_lit(x, f'Range({to},{r})')] + C.here_formula(x)[1]
        if other is not None:
            parts += C.here_formula(to)[1]
        return ('and', parts)

    def count_placed(self):
        """_placed: object -> the most of it any area has as actors; _made: what scripts create."""
        if hasattr(self, '_made'):
            return self._placed
        if not hasattr(self, '_placed'):               # (a dialog worker is given the build's)
            self._placed = collections.Counter()
            for a in self.areas.values():
                per = collections.Counter(act['oid'] for act in a.actors if act.get('oid', 0) > 0)
                for o, k in per.items():
                    self._placed[o] = max(self._placed[o], k)
            # a partial Stage A: the regions it leaves out (crossregion.preload)
            for o in getattr(self, 'outside_actors', ()):
                self._placed[o] = max(self._placed[o], 1)
            for o, k in getattr(self, 'outside_instances', {}).items():
                self._placed[o] = max(self._placed[o], k)
        self._made = self.templates | C.scan_created(self.g, self.ft)
        return self._placed

    def copies(self, oid):
        """(how many of creature `oid` an area places, at most: each has a name of its own; can scripts make more of
        it, which all bear the name DS<oid>) for runtime.py's distances."""
        placed = self.count_placed()
        return max(placed[oid], placed[C.renamed_copies().get(oid)]), oid in self._made or oid in C.renamed_ids()

    def times_placed(self, region, oid):
        """How often `region` places object `oid`, scenery or creature."""
        area = self.areas.get(region)
        return 0 if area is None else placed_counts(area).get(oid, 0)

    def max_times_placed(self, oid):
        """A partial build can add regions without changing any previous region's count."""
        return max((self.times_placed(r, oid) for r in self.areas), default=0)

    def on_one_spot(self, region, oid):
        """Does `region` place object `oid` at one spot only, once or as several pictures of one thing (one_spot)?"""
        area = self.areas.get(region)
        return area is not None and oid in one_spot(area)

    def start_cell(self, region, oid):
        """The DS cell (x, y) `region` places object `oid` on, None unless it places it exactly once (start_cells)."""
        area = self.areas.get(region)
        return None if area is None else start_cells(area).get(oid)

    def placed_creatures(self, region):
        """The creatures `region` places, sorted; None when there is no such region."""
        area = self.areas.get(region)
        return None if area is None else placed_creatures(area)

    def is_made(self, oid):
        """Can scripts bring creature `oid` in (CLONE, TRANSFORM, a rename)? A scan (_made) may name ids that never
        come, so those count with a monster record only."""
        if (C.GAME, oid) in C.SCENERY_ONLY:
            return False
        self.count_placed()
        return oid in self.templates or oid in C.renamed_ids() or oid in self._made and oid in C.MINDS

    def other_copies(self, oid, counted=1):
        """In a script of creature `oid`: another living copy of it is in the area (core.other_copies_formula).
        The count holds the owner too, also in the pass it dies in: alive_blocks' IncrementGlobal is queued, so it
        runs after the pass (`counted` 1; 0 when the owner died in an earlier pass). Also for an object placed
        once: a script translated later may create more."""
        return ('lit', f'GlobalGT("{self.alive_mirror(oid)}","MYAREA",{counted})')

    def alive_mirror(self, oid):
        """Record that creature `oid`'s script must maintain its MYAREA alive-copy count (`DSAL<oid>`),
        and return the variable name (instances.alive_blocks)."""
        if not hasattr(self, 'alive_mirrors'):
            self.alive_mirrors = set()
        self.alive_mirrors.add(oid)
        return C.alive_var(oid)

    def creature(self, oid):
        """CRE resref for object `oid`, recorded so the build writes that CRE: for a carryable item the helper
        that lays it on the ground (actors.write_item_drops), never a creature that looks like the item."""
        self.creatures.add(oid)
        return C.made_name(oid)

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

    def missile(self, oid):
        """Missile sprite BAM resref for object `oid` (REQUEST 46), recorded so the build writes it
        (sprites.missile_bam)."""
        if not hasattr(self, 'missiles'):
            self.missiles = set()
        self.missiles.add(oid)
        return C.missile_name(oid)

    @property
    def no_ojff(self):
        """Object ids with an OBJEX record but no OJFF (DS2: 1001, 1016, 2205, 3340, ...). DSUN.EXE creates
        nothing for them: a TRANSFORM into one removes the old object only, GETXY of one finds nothing and
        leaves gname[1..3] as they were (service 0x22ce6), and OTHER keeps its value (ds2-no-ojff-exe-check)."""
        if not hasattr(self, '_no_ojff'):
            try:
                o = gff.GFF(gff.game_file(os.path.dirname(self.g.path),
                                          'OBJEX.GFF' if self.game == 'ds2' else 'SEGOBJEX.GFF'))
                oj = o.types.get('OJFF', {})
                self._no_ojff = frozenset(i for t in o.types.values() for i in t if i not in oj)
            except OSError:
                self._no_ojff = frozenset()
        return self._no_ojff

    def missile_fx(self, spell):
        """DS2 spell record `spell` (RESOURCE.GFF DATA) -> (cast effect OJFF, missile OJFF), each None if the
        record has none. The missile code (DSUN.EXE ovr24+0x3c) shows word +0xD as an effect object
        (0xFFFF: none) and flies object 0x1FA4 (8100) + byte +0x10 (0xFF: none), e.g. Fireball 8105, Magic
        Missile 8109, Disintegrate 8115 (task ds2-missile-visuals)."""
        if not hasattr(self, '_spell_data'):
            try:
                self._spell_data = gff.GFF(gff.game_file(os.path.dirname(self.g.path), 'RESOURCE.GFF'))
            except OSError:
                self._spell_data = None
        g = self._spell_data
        if g is None or spell not in g.types.get('DATA', {}):
            return None, None
        d = g.get('DATA', spell)
        cast, idx = struct.unpack_from('<H', d, 0xD)[0], d[0x10]
        return (None if cast == 0xFFFF else cast), (None if idx == 0xFF else 8100 + idx)

    def string_ref(self, text):
        """A string used inside an action argument -> '@id' (resolved to a strref by the D compiler)."""
        return f'@{self.tra.ref(text)}'

    def string_text(self, ref):
        """The text behind a string_ref, or None."""
        return self.tra.text.get(int(ref[1:]))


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


def branch_talks(gpldata, rid, game):
    """{oid: [(chunk, offset, trigger, at start)]} for the objects a region's MAS gives one talk handler in the IF branch
    of a gflag test and another in its ELSE (DS2 MAS 57@0x0418: the miners 274 and 276). `trigger` is the BAF test of the
    branch, `at start` whether it holds in a new game (the flag is 0). DS1 MAS 3 tests gflag 138 directly for Linara."""
    if rid not in gpldata.types.get('MAS ', {}):
        return {}
    ins, found, acc = gplir.decode(gpl.chunk(gpldata, 'MAS ', rid), gpl.field_types(gpldata)), {}, None
    inside = []                                # the open tests: [flag, value, held, IF address]; None: another test
    for i in ins:
        if i.name == 'ACCUM':
            acc = i.args[0]
        elif i.name == 'IF':
            flag = acc[0] == 'bin' and len(acc[1]) == 3 and acc[1][1] == '==' \
                and acc[1][0][:2] == ('var', 'gflag') and acc[1][2][0] == 'num'
            if game == 'ds1' and acc[:2] == ('var', 'gflag'):
                inside.append([acc[2], None, True, i.addr])   # bare flag: nonzero
            else:
                inside.append([acc[1][0][2], acc[1][2][1], True, i.addr] if flag else None)
        elif i.name == 'ELSE' and inside and inside[-1]:
            inside[-1][2] = False
        elif i.name == 'ENDIF' and inside:
            inside.pop()
        elif i.name == 'CREATE_TALKTO_TRIGGER' and inside and inside[-1]:
            (off, ch, who), (n, v, held, at) = i.args, inside[-1]
            if off[0] == 'num' and ch[0] == 'num' and who[0] == 'name':
                equal = held if v is not None else not held
                trig = f'{"" if equal else "!"}Global("{C.var_name("gflag", n, 0)}","GLOBAL",{v or 0})'
                found.setdefault((who[1], at), {})[held] = (ch[1], off[1], trig, (v == 0) == held)
    return {oid: list(b.values()) for (oid, _at), b in found.items()
            if len(b) == 2 and b[True][:2] != b[False][:2]}


def talk_choices(gpldata, oid):
    """The talk handlers {(chunk, offset)} any script of the game registers for object `oid`."""
    if gpldata not in _TALKS:
        found = _TALKS[gpldata] = {}
        for tag in ('MAS ', 'GPL '):
            for n in gpldata.types.get(tag, {}):
                for i in gplir.decode(gpl.chunk(gpldata, tag, n), gpl.field_types(gpldata)):
                    if i.name == 'CREATE_TALKTO_TRIGGER' and [a[0] for a in i.args] == ['num', 'num', 'name']:
                        found.setdefault(i.args[2][1], set()).add((i.args[1][1], i.args[0][1]))
    return _TALKS[gpldata].get(oid, set())


_TALKS = weakref.WeakKeyDictionary()           # GFF -> {oid: {(chunk, offset)}} (talk_choices)


def _reached(b, roots):
    """The states a root reaches, all that is written: a dropped alternative (core.unsat in merge_alts) or a root cloned
    with pre-actions (build) can leave a trigger-less state no transition targets (the builder emits no EXTERN)."""
    seen, todo = set(roots), list(roots)
    while todo:
        for t in b.states[todo.pop()]['trans']:
            if t['next'] != END and t['next'] not in seen:
                seen.add(t['next']); todo.append(t['next'])
    return seen


def _grate_fields(states, ctx):
    """GPL 313 USE. GetStat(Myself,179) identifies 5870 but loses its placement.
    Keep the original expression for the first grate and co-speaker 5869.
    Only field 7 of the speaker changes, never OTHER after 5869 transforms."""
    copies = {f'Name("DS5870_{k}",Myself)': f'F7_5870_{k}' for k in range(2, 8)}
    for state in states:
        exits = []
        for t in state['trans']:
            exprs = {}
            for i, action in enumerate(t['actions']):
                if m := re.fullmatch(r'SetToken\("DSOP",(@\d+)\)', action):
                    expr = ctx.string_text(m[1]) or ''
                    if 'f(7,id(0))' in expr or 'put(7,id(0),' in expr:
                        exprs[i] = expr
            if not exprs:
                exits.append(t)
                continue
            tail = '\n' + t['trigger'] if t['trigger'] else ''
            for test, var in copies.items():
                actions = t['actions'].copy()
                for i, expr in exprs.items():
                    code = expr.replace('f(7,id(0))', f'g({var})').replace('put(7,id(0),', f'let({var},')
                    actions[i] = f'SetToken("DSOP",{ctx.string_ref(code)})'
                exits.append(dict(t, trigger=test + tail, actions=actions))
            exits.append(dict(t, trigger='\n'.join('!' + test for test in copies) + tail))
        state['trans'] = exits


def dialog_source(b: DialogBuilder, todo_lines=()):
    """Builder -> plaintext D states (texts as strings, labels s<index>), root states first."""
    root_of, late, why = {}, [], {}
    for cond, s in b.roots:
        if s in root_of or s in late:
            continue
        try:
            root_of[s] = C.to_triggers(cond) or 'True()'
        except C.Untranslatable as e:
            if C.simplify(cond) == ('const', False):        # never true: not 'True()' (range-condition-folding)
                root_of[s] = 'False()'
                continue
            late.append(s); why[s] = e
    # A root whose condition does not translate (too big for CNF) goes after every other root. The roots are the
    # handler's disjoint paths (DialogBuilder.build), so once no other root holds, only its own paths or one that
    # ends without text (b.exits) are left: it gets `not any exit` (True() without exits) and loses nothing. Before,
    # it kept its place as True() and hid every root after it (G0510001's 'told you all I know' hid the DS_OTHER1
    # == 86 half of Soothsurg's greetings; ds2-g0510001-root-cnf). A second such root can only come after it: TODO.
    for i, s in enumerate(late):
        try:
            if i:
                raise why[s]
            root_of[s] = (C.to_triggers(C.simplify(('not', ('or', b.exits)))) or 'True()') if b.exits else 'True()'
        except C.Untranslatable as e:
            b.todo.append((None, -1, '', f'root condition: {e}')); root_of[s] = 'True()'
    if late:
        b.roots[:] = [r for r in b.roots if r[1] not in late] + [r for r in b.roots if r[1] in late]
    # IE root order = state-trigger order = state index order among roots -> renumber roots first
    order = list(dict.fromkeys(s for _, s in b.roots if s in root_of))
    seen = _reached(b, order)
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
            trans.append({'trigger': trig, 'reply': t['text'], 'actions': C.drop_lost_walk(C.merge_shakes(C.order_actions(t['actions']))),
                          'next': f's{remap[t["next"]]}' if t['next'] != END else None})
        if not trans:
            trans = [{'trigger': None, 'reply': None, 'actions': [], 'next': None}]
        out.append({'label': f's{remap[old]}', 'trigger': root_of.get(old), 'text': s['text'], 'trans': trans})
    if C.GAME == 'ds2' and b.name == 'G3130243':
        _grate_fields(out, b.ctx)
    if C.GAME == 'ds1' and b.name == 'S0170660':
        _bottle_wind(out)
    if C.GAME == 'ds1' and b.name == 'S06238BE':
        # GPL 62@0x1691 follows DSCIN100. All four farewells must run their
        # cleanup after the party receives XP and Dragonsbane, before quitting.
        for state in out:
            for transition in state['trans']:
                if transition['next'] is None:
                    state['text'] = state['text'].replace(
                        'Feel free to continue playing the game.', 'Continue to the main menu.')
                    transition['actions'].append('TextScreen("DSEND")')
    return out




def root_pics(b: DialogBuilder, states):
    """dlgportraits.root_counts of b's first pages (from b.root_pic_conds, before speakers sharing a root state
    merged their triggers)."""
    pages = []
    for pic, cond in b.root_pic_conds:
        try:
            trig = C.to_triggers(cond) or 'True()'
        except C.Untranslatable:
            if C.simplify(cond) == ('const', False):
                continue
            trig = 'True()'
        pages.append((pic, dsrc._lines(trig)))
    return dlgportraits.root_counts(pages)


def _bottle_wind(states):
    """GPL 17@049d repeats the item-use range check while the party is stationary.
    No DS1106 actor exists to test or destroy. Ask the area to play the effect
    because GemRB only respects object rectangles in compiled scripts."""
    test = 'Range("DS1106",57)'
    effect = 'CreateVisualEffectObject("D1E08006","DS1106")'
    for state in states:
        exits = []
        for t in state['trans']:
            conditions = (t['trigger'] or '').splitlines()
            if '!' + test in conditions:
                continue
            if test in conditions:
                conditions.remove(test)
                t['trigger'] = '\r\n'.join(conditions)
                t['actions'] = ['SetGlobal("DS1WIND","GLOBAL",1)' if a == effect else a
                                for a in t['actions'] if a != 'ActionOverride("DS1106",DestroySelf())']
            exits.append(t)
        state['trans'] = exits


def _thin_other1(states):
    """C.drop_dead_other1 on every transition's actions, before write_d merges equal transitions."""
    for s in states:
        for t in s['trans']:
            if t.get('actions'):
                t['actions'] = C.drop_dead_other1(t['actions'])


def share_pages(states):
    """Share identical high-fanout pages. Keep entry points and their order.

    A helper's pass marker depends on its incoming actions (compile_d).
    Compare that too, before redirecting any edges. Equal pages have the
    same outgoing edges, so removing a copy cannot change another marker.
    """
    # Focus on unrolled branches, limiting trace renumbering in small dialogs.
    candidates = [s for s in states if not s.get('trigger') and len(s['trans']) >= 16]
    if len(candidates) < 2:
        return states
    helpers = {s['label'] for s in candidates if s['text'] == dsrc.HELPER}
    late = {t['next'] for s in states for t in s['trans']
            if t['next'] in helpers and not dsrc.quick(dsrc._lines(t.get('actions')))}
    first, redirect = {}, {}
    for s in candidates:
        key = (s['text'], s['label'] in late,
               tuple((tuple(dsrc._lines(t.get('trigger'))), dsrc._merge_key(t)) for t in s['trans']))
        label = s['label']
        target = first.setdefault(key, label)
        if target != label:
            redirect[label] = target
    if not redirect:
        return states
    kept = [s for s in states if s['label'] not in redirect]
    labels = {s['label']: f's{i}' for i, s in enumerate(kept)}
    labels.update({old: labels[new] for old, new in redirect.items()})
    return [dict(s, label=labels[s['label']],
                 trans=[dict(t, next=labels[t['next']]) if t['next'] is not None else t
                        for t in s['trans']]) for s in kept]


def write_dialog(b: DialogBuilder, ctx, src_dir, header='', states=None):
    """Stage A: write <src>/dlg/<name>.d (strings go to ctx.tra)."""
    states = states or dialog_source(b)
    todo = [todo_line(b.name, *t) for t in dict.fromkeys(b.todo)]
    head = header + ('\nUntranslated GPL (TODO):\n' + '\n'.join(todo) if todo else '')
    _thin_other1(states)
    foldarith.fold_states(states, ctx.tra)
    text = dsrc.write_d(b.name, states, ctx.tra, head, share_pages=share_pages)
    note_cells(ctx, b.name, text, ctx.region)
    os.makedirs(os.path.join(src_dir, 'dlg'), exist_ok=True)
    with open(os.path.join(src_dir, 'dlg', b.name + '.d'), 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return todo


GIVEN_DIALOG = re.compile(r'ActionOverride\((Myself|"DS\d+(?:_\d+)?"),SetDialog\("(\w+)"\)\)')


def note_cells(ctx, name, text, region):
    """Record the DSC* cell globals dialog `name` tests (core._pos_cmp) and the region it was built for: the
    area scripts of its regions keep them current (bafbuild.cell_blocks). Also the dialogs it gives to creatures
    (Myself: its own name stands for its speakers), who then are speakers of those."""
    for who, d in GIVEN_DIALOG.findall(text):
        ctx.dialog_given.add((name if who == 'Myself' else int(who[3:-1].split('_')[0]), d))
    found = {m.group(0) for m in C.CELL_VAR.finditer(text)}
    if found:
        names, regions = ctx.dialog_cells.setdefault(name, (set(), set()))
        names |= found
        if region is not None:
            regions.add(region)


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
    for n, rid in enumerate(regions):
        if ctx._ahead is None and start_ahead(ctx):
            ctx._ahead.talk(regions[n:])
        ctx.region = rid
        assign[rid] = {}
        for oid, ch, off in talk_triggers(ctx.g, rid):
            assign[rid][oid] = ctx.request_dialog(ch, off)
            ctx.speakers.setdefault(assign[rid][oid], set()).add(oid)
            ctx.talk_regions.setdefault(assign[rid][oid], {}).setdefault(rid, set()).add(oid)
        for oid, talks in branch_talks(ctx.g, rid, ctx.game).items():
            for ch, off, _trig, at_start in talks:       # the rest: bafbuild.copy_talk_blocks, when the flag changes
                ctx.later_dialogs.setdefault(oid, set()).add(C.dlg_name(ch, off))
                if at_start:
                    assign[rid][oid] = C.dlg_name(ch, off)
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


_TRA_BASE = 900_000_000
_TRA_PLACEHOLDER_RE = re.compile(r'@(900\d{6})\b')
_WCTX = None


def placed_counts(a):
    """{object: how many times area `a`'s region places it} (ETAB)."""
    if isinstance(a, _AreaLite):
        return a.placed_counts
    return dict(sorted(collections.Counter(abs(e[4]) for e in a.region.etab).items()))


def one_spot(a):
    """The objects whose placements in area `a`'s region all lie within half a cell of each other: placed once, or DS2's
    tapestry 1924, a picture and its frame 4 px apart."""
    if isinstance(a, _AreaLite):
        return a.one_spot
    at = {}
    for x, y, _z, _fl, o in a.region.etab:
        at.setdefault(abs(o), []).append((x, y))
    return frozenset(o for o, ps in at.items() if all(max(v) - min(v) <= 8 for v in zip(*ps)))


def start_cells(a):
    """{object: the DS cell (x, y) it starts on} of the objects area `a`'s region places once (ETAB)."""
    if isinstance(a, _AreaLite):
        return a.start_cells
    once = placed_counts(a)
    return {abs(o): (x // C.CELL_PX, y // C.CELL_PX) for x, y, _z, _fl, o in a.region.etab if once[abs(o)] == 1}


def placed_creatures(a):
    if isinstance(a, _AreaLite):
        return a.creatures
    return tuple(sorted({abs(act['oid']) for act in a.actors if act.get('oid')} & set(C.MINDS)))


class _AreaLite:
    """Minimal Area stub (name, crop, how often each object is placed, its creatures) passed to dialog worker processes."""
    def __init__(self, a):
        self.name = a.name
        self.crop = a.crop
        self.placed_counts = placed_counts(a)
        self.one_spot = one_spot(a)
        self.start_cells = start_cells(a)
        self.creatures = placed_creatures(a)


def _init_worker(gpl_path, item_types_path, records, areas_lite, doors_map, placed, scale, audio, sound_prefix, game,
                 multi_copy=(), toggle_sets=None):
    """Initialize a ProcessPoolExecutor worker with its own read-only GFF/Ctx."""
    global _WCTX
    sys.setrecursionlimit(20000)
    g = gff.GFF(gpl_path)
    it = gff.GFF(item_types_path) if isinstance(item_types_path, str) else item_types_path   # list or None
    w = Ctx(g, areas_lite, scale, audio=audio, records=records, item_types=it,
            sound_prefix=sound_prefix, game=game)
    C.MULTI_COPY = set(multi_copy)                         # areas_lite has no placements
    w._doors = doors_map
    w._placed = collections.Counter(placed)
    if toggle_sets is not None:
        w._toggle_sets = toggle_sets
    w._reg_chunk_info = {}
    w._reg_graph_reads = {}
    w._reg_live = {}
    _WCTX = w


class UnlistedCtxField(Exception):
    """A dialog job read a Ctx field _RecordCtx neither copies nor lists in _BASE_READS. Not an AttributeError,
    so getattr(ctx, name, default) cannot swallow it."""


# Ctx fields and methods a dialog job may read from the worker's own Ctx (_WCTX): set once in Ctx.__init__ /
# _init_worker from the game data, or caches of pure functions of it (chunks, doors, register analysis). The
# shared state that grows during the build is copied from the snapshot or logged instead (_RecordCtx); every
# other name raises UnlistedCtxField, since the worker's copy of it would be stale (dialog-job-recording-gaps).
_BASE_READS = frozenset({
    'g', 'game', 'ft', 'consts', 'returning', 'talkers', 'usewith', 'clock', 'times', 'templates',
    'copied', 'hostile_records', 'transformed',
    'sensed', 'hostile_sight', 'own_hunts', 'areas', 'scale', 'sounds', 'song_idx', 'region_tracks', 'sound_prefix', '_track_max',
    '_chunks', '_doors', '_toggle_sets', '_no_ojff', '_spell_data',
    '_reg_chunk_info', '_reg_graph_reads', '_reg_live',
    'chunk', 'has_region', 'region_area', 'point', 'place', 'door', 'toggle_sets', 'no_ojff', 'missile_fx',
    'song_for_track',
})


class _Log(list):
    """A dialog job's side effects [(kind, args, result)], each once: every kind of them does nothing the second time
    (it adds to a set, or finds the entry it added), and paths through the same code repeat them. DS2 S0097BA5 logged
    440,116 for 73 different ones, which the worker pickled and the build replayed twice, serially (translator-speed)."""
    def __init__(self):
        super().__init__()
        self._seen = set()

    def append(self, entry):
        kind, args, ret = entry
        if kind == 'dialog_call':
            key = (kind, args[:4], tuple(sorted(args[4].items(), key=repr)), ret)
        else:
            key = entry
        if key not in self._seen:
            self._seen.add(key)
            super().append(entry)


class _RecordCtx:
    """Per-dialog recording proxy over _WCTX: runs DialogBuilder speculatively and logs side effects."""
    def __init__(self, base, snap, region):
        self._base = base
        self.region = region
        self._reads = reads = dialogcache.Reads()      # checked before the result is used (_holds)
        self._owner = snap['owner']
        self.seeded = snap.get('seeded', False)
        self.in_dialog = True
        self._snap = snap
        self.reset()

    def reset(self):
        """The state at the start of the job: each try of build_tries begins with it, so nothing a try that ends too
        big registered (handlers, walk points, script calls the dialog then does not make) stays in the build."""
        snap, reads = self._snap, self._reads
        self.handlers = {k: list(v) for k, v in snap['handlers'].items()}
        self.followers = {k: list(v) for k, v in snap['followers'].items()}
        self.dialog_walks = {k: list(v) for k, v in snap['dialog_walks'].items()}
        self.dialog_calls = {k: dict(v, dialogs=set(v['dialogs'])) for k, v in snap['dialog_calls'].items()}
        self.call_names = set(snap['call_names'])
        self.dialog_hosts = dialogcache.Tracked(snap['dialog_hosts'], 'dialog_hosts', reads)
        self.speakers = dialogcache.Tracked(snap['speakers'], 'speakers', reads)
        # set once by stores.scan, before any dialog; a partial build knows fewer merchants
        self.shop_talkers = dialogcache.Tracked(snap['shop_talkers'], 'shop_talkers', reads)
        self.stores = dialogcache.Tracked(snap['stores'], 'stores', reads)
        self.clicks = dialogcache.Tracked(snap['clicks'], 'clicks', reads)
        self.creatures = set(snap['creatures'])
        self.requested = set(snap['requested'])
        self.allegiances = {}
        self.usewith_first = {}
        self.bout_regions = set()
        self.opened_stores = set()
        self.click_host = {}          # actions._transform_clicked
        self.missile_to = (None, None)   # REQUEST 47 -> 46 inside this dialog only (_build_one_serial)
        self._log = _Log()
        self._tra_list = []
        self._tra_seen = {}

    def regional(self, name, region):
        return self._reads.note('regional', (name, region),
                                dialogcache.regional(dict.get(self.dialog_hosts, name), region))

    def _lookup(self, name, *args):
        return self._reads.note('lookup', (name, args), getattr(self._base, name)(*args))

    def has_region(self, r):
        return self._lookup('has_region', r)

    def region_area(self, r):
        return self._lookup('region_area', r)

    def point(self, r, tx, ty):
        return self._lookup('point', r, tx, ty)

    def door(self, oid):
        return self._lookup('door', oid)

    def placed_actor(self, oid):
        return self._lookup('placed_actor', oid)

    def copies(self, oid):
        return self._lookup('copies', oid)

    def times_placed(self, region, oid):
        return self._lookup('times_placed', region, oid)

    def max_times_placed(self, oid):
        return self._lookup('max_times_placed', oid)

    def on_one_spot(self, region, oid):
        return self._lookup('on_one_spot', region, oid)

    def start_cell(self, region, oid):
        return self._lookup('start_cell', region, oid)

    def placed_creatures(self, region):
        return self._lookup('placed_creatures', region)

    def is_made(self, oid):
        return self._lookup('is_made', oid)

    def __getattr__(self, name):
        if name in _BASE_READS:
            return getattr(self._base, name)
        if name.startswith('__'):
            raise AttributeError(name)
        raise UnlistedCtxField(f'dialog job read Ctx.{name}: copy it into _RecordCtx (or log it) if the build '
                               f'changes it, else list it in driver._BASE_READS')

    @property
    def owner(self):
        return self._reads.note('owner', None, self._owner)

    def song_for_level(self, level):
        trk = self._base.region_tracks.get(self.region)
        if not trk or level <= 0:
            return None
        mx = self._base._track_max.get(trk, 0)
        if mx <= 0:
            return None
        lvl = min(level, mx)
        return self._base.song_idx.get((trk, lvl)) or self._base.song_idx.get((trk, 1))

    def string_ref(self, text):
        idx = self._tra_seen.get(text)
        if idx is None:
            idx = len(self._tra_list)
            self._tra_list.append(text)
            self._tra_seen[text] = idx
        return f'@{_TRA_BASE + idx}'

    def string_text(self, ref):
        """The text behind a string_ref, or None."""
        i = int(ref[1:]) - _TRA_BASE
        return self._tra_list[i] if 0 <= i < len(self._tra_list) else None

    def entity_handler(self, letter, oid, chunk, off, rng, kind):
        hs = self.handlers.setdefault((letter, oid), [])
        ret = None
        for i, h in enumerate(hs):
            if h[:4] == (chunk, off, rng, kind):
                ret = i + 1; break
        if ret is None:
            hs.append((chunk, off, rng, kind, self.region))
            ret = len(hs)
        self._log.append(('entity_handler', (letter, oid, chunk, off, rng, kind, self.region), ret))
        return ret

    def dialog_call(self, dlg, chunk, entry, stop, seed):
        scope = 'GLOBAL' if dlg in self.dialog_hosts or C.guard_call_region(dlg, chunk, entry) else 'LOCALS'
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
        ret = (c['var'], scope)
        self._log.append(('dialog_call', (dlg, chunk, entry, stop, dict(seed)), ret))
        return ret

    def request_dialog(self, chunk, off):
        name = C.dlg_name(chunk, off)
        self.requested.add(name)
        self._log.append(('request_dialog', (chunk, off), name))
        return name

    def toggle(self, door):
        self._log.append(('toggle', door.name, None))

    def toggle_actor(self, oid):
        pics, placed = self._base.toggle_sets()
        ok = oid in pics and (oid in placed or oid in self.creatures)
        self._log.append(('toggle_actor', oid, ok))    # a False reads creatures too: _can_commit checks both
        return ok

    def cell_door(self, r, x, y):
        self._log.append(('cell_door', (r, x, y), None))
        return C.DoorRef(f'C{r:02X}{x:02X}{y:02X}', r, [(x, y)], False, False)

    def cell_sight(self, r, x, y):
        self._log.append(('cell_sight', (r, x, y), None))
        return C.DoorRef(f'C{r:02X}{x:02X}{y:02X}', r, [(x, y)], False, False)

    def follow(self, oid, target):
        ts = self.followers.setdefault(oid, ['Player1'])
        if target not in ts:
            ts.append(target)
        ret = ts.index(target)
        self._log.append(('follow', (oid, target), ret))
        return ret

    def dialog_walk(self, oid, px, py):
        ps = self.dialog_walks.setdefault(oid, [])
        if (px, py) not in ps:
            ps.append((px, py))
        ret = ps.index((px, py)) + 1
        self._log.append(('dialog_walk', (oid, px, py), ret))
        return ret

    def creature(self, oid):
        self.creatures.add(oid)
        self._log.append(('creature', oid, None))
        return C.made_name(oid)

    def trap(self, oid):
        self.creatures.add(oid)
        self._log.append(('trap', oid, None))
        return C.cre_name(oid)

    def effect(self, oid):
        self._log.append(('effect', oid, None))
        return C.effect_name(oid)

    def missile(self, oid):
        self._log.append(('missile', oid, None))
        return C.missile_name(oid)


def _seed_facing(seed):
    """A start seed -> (the seed without script_dialog's '_facing', core.WALKER_FACING for the dialog build): a
    dialog a move-box handler starts sees the handler's walker facing (ds2-rg39-passage-facing: the handler's
    `== 1/7/2/6` tests after the prompt call fold false as they do in the handler)."""
    f = seed.get('_facing') if seed else None
    return ({k: v for k, v in seed.items() if k != '_facing'} if f else seed), (frozenset(f) if f else None)


def build_tries(ctx, name, item, ch, off, stack, seed, holder):
    """Build one dialog, less exactly each time it is too big; the last DialogBuilder goes to holder. Returns
    build()'s result; raises TooBig when even the last try is too big. Too big: less path sensitivity, then
    without RAND comparisons (S163EA68: RAND(99) < 50 forked it into collapse=True), then without forking on
    text-free IFs, then without forking on SEARCH / RAND assignments (several independent flags fork 2^n
    variants). Each of these steps is tried once more without variable copies (core.copy_set) before the next, less
    exact one: a copy is worth one assumed test, not the lines the next step loses (the Teaquetzl villagers,
    G1870250: 1357 states became 173, whole sentences and RAND variety gone). Only when no try fits, all
    again without SHOW_PIC portrait actions (they keep paths apart): a try without them after each too-big one
    never fitted either and cost four DS1 dialogs 7 s each time (big-dialog-double-tries).
    The first try leaves every unread OTHER / GETXY value out of the environments (`drop`): smaller dialogs. Too big
    that way (fewer environments also mean less widening), it is built again with them, and so are all later tries,
    so no dialog falls to a later try: DS2 G1570001 (1,480 states with them, over MAX_STATES without) then lost its
    random rumours (dialog-dead-seed-states).
    Dev: env DS_DLG_TIME="NAME ..." prints those dialogs' build seconds and, per try, its flags, outcome (ok, TooBig,
    CellsTooBig), seconds and states."""
    if name in DLG_TIME:
        t0 = time.perf_counter()
        try:
            return _more_or_fewer(ctx, name, item, ch, off, stack, seed, holder)
        finally:
            gamelevel.FORK = True
            print(f'dialog build time {name}: {time.perf_counter() - t0:.1f}s', flush=True)
    try:
        return _more_or_fewer(ctx, name, item, ch, off, stack, seed, holder)
    finally:
        gamelevel.FORK = True


def _more_or_fewer(*args):
    """_build_tries, once more without core.MORE_VALUES when no try fits."""
    try:
        return _build_tries(*args)
    except TooBig:
        C.MORE_VALUES = False
        return _build_tries(*args)
    finally:
        C.MORE_VALUES = True


# More triggers than this (DialogBuilder.close_size) in a collapsed dialog: built again with the menus that close by
# themselves once no reply is left staying open instead (auto_close; the player still has Goodbye)
MAX_CLOSE_SIZE = 60000


DLG_TIME = set(os.environ.get('DS_DLG_TIME', '').split())


def _fewer_cells(cells, met):
    """The next poorer DialogBuilder.cells after `cells`, leaving out a kind of cell test in `met` (core.CELL_TESTS)."""
    if cells is True and 'far' in met:
        return 'near'
    return 'party' if cells in (True, 'near') and 'speaker' in met else False


def _poorer(level, met):
    """The next poorer (cells, scratch bits) after `level`, or None. The scratch bits of DS2's fields 25 and 33 go
    first and come back with fewer cell tests, so no dialog has fewer cell tests than without scratch bits."""
    cells, bits = level
    if bits and 'scratch' in met:
        return cells, False
    cells = _fewer_cells(cells, met)
    return (cells, True) if cells else None


# DS1 GPL 120's temple dialog: with its unread values left out it fits the first try, which gains nothing (the same
# texts, replies and actions) and takes 200 MB; the second takes 98, and is the one it needs with them (160 MB).
START_WIDEN_1 = {('ds1', 'G1200001')}


# What sets one try apart. `tests` = (core.RAND_CMP, core.PENDING_BITS), `scratch` = core.SCRATCH_BITS, `keeps` =
# core.READ_KEEPS_OTHER, `levels` = gamelevel.FORK; the rest are DialogBuilder fields, see _build_tries
Try = collections.namedtuple('Try', 'widen collapse forks tests copies scratch pics cells loads drop auto_close '
                                    'unmarked live_marks keeps conds levels', defaults=(True, True))


def _start_try(ctx, name, t, holder):
    """The DialogBuilder of try `t`, on a clean slate: a try gives the same dialog whatever was tried before it."""
    C.reset_formulas(); runtime.reset_calls()
    ctx.reset()
    C.CELL_TESTS.clear(); C.SCRATCH_TESTS.clear(); C.KEPT_OTHER.clear()
    C.RAND_CMP, C.PENDING_BITS = t.tests
    C.SCRATCH_BITS, C.READ_KEEPS_OTHER = t.scratch, t.keeps
    b = DialogBuilder(ctx, name, t.widen, t.collapse)
    b.fork_sets, b.cells, b.pic_actions, b.fork_loads = t.forks, t.cells, t.pics, t.loads
    b.var_copies, b.drop_dead, b.auto_close, b.unmarked = t.copies, t.drop, t.auto_close, t.unmarked
    b.live_marks = t.live_marks
    b.fork_conds, gamelevel.FORK, gamelevel.MET = t.conds, t.levels, False
    b.settings = t
    holder[:] = [b]                  # only the last: a too-big builder holds a lot of memory
    return b


def _build_hinted(ctx, name, item, ch, off, stack, seed, holder, key):
    """(True, build()'s result) of the try tryhints names for this dialog, or (False, None) when there is none or it
    no longer ends as it did when the hints were made; the last try's TooBig when the hint says none fits."""
    hint = tryhints.find(ctx.game, key)
    if hint is None:
        return False, None
    fits, t = hint[0], Try(*hint[1])
    t = t._replace(unmarked=None if t.unmarked is None else set(t.unmarked))
    b = _start_try(ctx, name, t, holder)
    try:
        built = b.build(ch, off, stack, fresh=len(item) == 2, seed=seed)
        matches = b.runs == hint[2]
        if fits and (matches or tryhints.KEEP) and not b.marks_read() and not (t.collapse and t.auto_close and b.close_size() > MAX_CLOSE_SIZE):
            if not matches:
                tryhints.note(ctx.game, key, True, b.settings, tryhints.MIN_RUNS, b.runs)
            return True, built
    except CellsTooBig:
        pass
    except TooBig:
        if not fits and b.runs == hint[2]:
            raise
    finally:
        C.SCRATCH_BITS = C.READ_KEEPS_OTHER = True
    tryhints.stale(f'dialog {name}', 'tries', ctx.game, key)
    return False, None


def _build_tries(ctx, name, item, ch, off, stack, seed, holder):
    key = tryhints.start_key(ctx.game, item, C.REGION_AREAS, getattr(ctx, 'seeded', False))
    done, built = _build_hinted(ctx, name, item, ch, off, stack, seed, holder, key)
    if done:
        return built
    runs = [0]                       # GPL runs of the tries that did not fit: what a hint saves
    try:
        built = _search_tries(ctx, name, item, ch, off, stack, seed, holder, runs)
    except TooBig:
        tryhints.note(ctx.game, key, False, holder[-1].settings, runs[0], holder[-1].runs)
        raise
    b = holder[-1]
    if built and b.saw_conds and b.settings.conds and not b.collapse and _big_conditions(b):
        built = _try_computed(ctx, name, item, ch, off, stack, seed, holder, runs)
    tryhints.note(ctx.game, key, True, holder[-1].settings, runs[0], holder[-1].runs)
    return built


def _big_conditions(b):
    """How many transitions of `b` lose their condition in dialog_source (too big for CNF)."""
    n = 0
    for i in _reached(b, {s for _, s in b.roots}):
        for tr in b.states[i]['trans']:
            try:
                C.to_triggers(tr['cond'])
            except C.Untranslatable:
                n += C.simplify(tr['cond']) != ('const', False)
    return n


def _try_computed(ctx, name, item, ch, off, stack, seed, holder, runs):
    """The try that fits (holder's) leaves conditions untranslated: the same try with the IFs that only assign constants
    computed as the page opens (Try.conds False), kept when it fits, leaves fewer and has no more TODOs (DS2 S1002694).
    Otherwise the first one is built again: the second has reset what it noted in ctx."""
    first, big, todo = holder[-1].settings, _big_conditions(holder[-1]), len(set(holder[-1].todo))
    runs[0] += holder[-1].runs
    try:
        b = _start_try(ctx, name, first._replace(conds=False), holder)
        try:
            other = b.build(ch, off, stack, fresh=len(item) == 2, seed=seed)
            left = _big_conditions(b)
            better = other and not b.marks_read() and left < big and len(set(b.todo)) <= todo
        except (CellsTooBig, TooBig) as ex:
            left, better = type(ex).__name__, False
        print(f'  dialog {name}: {big} conditions too big, {left} with its constant IFs computed: '
              f'{"kept" if better else "not kept"}', flush=True)
        if better:
            return other
        runs[0] += b.runs
        return _start_try(ctx, name, first, holder).build(ch, off, stack, fresh=len(item) == 2, seed=seed)
    finally:
        C.SCRATCH_BITS = C.READ_KEEPS_OTHER = True


def _search_tries(ctx, name, item, ch, off, stack, seed, holder, runs):
    # A try: (widen, collapse, forks, tests, copies, scratch, pics, cells), tests = (core.RAND_CMP,
    # core.PENDING_BITS), scratch = core.SCRATCH_BITS.
    # Each step once more without variable copies (core.copy_set) before the next, less exact one
    fine = tuple((widen, False, True, (rand_cmp, True), copies) for rand_cmp in (True, False)
                 for copies in (True, False) for widen in (WIDEN, 1, 0))
    if (C.GAME, name) in START_WIDEN_1:
        fine = fine[1:]
    # The tries without core.PENDING_BITS, only where such a test was met (PENDING_HIT): the caravan's five event
    # tests (GPL 137@0x0eda-0x0f60) fork 3,425 replies x 32. Collapsed, script calls of the city would do the rest
    # while the reply takes the party out of it
    unpend = ((WIDEN, False, True, (True, False), True), (WIDEN, False, True, (True, False), False),
              (0, False, True, (False, False), False))
    both = (True, True)
    collapsed = tuple((0, True, forks, both, copies) for forks in (True, False) for copies in (True, False))
    C.PENDING_HIT = C.RAND_HIT[0] = False
    top = True                   # whose cell tests become DSC* globals (DialogBuilder.cells); the others are TODOs
    met = set()                  # the kinds of cell tests met so far, and 'scratch' (core.SCRATCH_TESTS)
    gamelevel.FORK = True        # one path per difficulty level
    loads = True                 # fork on DS2 story flags loaded from scratch bits (dlgbuild.flag_loads)
    conds = True                 # fork on IFs that only assign constants (condstore)
    drop = True                  # the very first build only (see build_tries)
    auto_close = True            # see MAX_CLOSE_SIZE
    unmarked = set()             # local flags without marks (DialogBuilder.flag_cases); None: no marks at all
    live_marks = False           # marks whose test changes stay (DialogBuilder.drop_changed_marks)
    keeps = True                 # a read of a DS2 scratch field keeps gname[8] (core.READ_KEEPS_OTHER)
    while True:
        level = (top, True)      # the poorest (cell tests, scratch bits) queued
        probe = None             # the queue to go on with if this first try with poorer tests fits
        # (collapse, forks, tests, scratch, pics, cells) of the too-big tries that might copy a variable, and of
        tried, copied = set(), set()                                                             # those that did
        failed = set()           # the too-big tries, and those that would rebuild one of them identically

        def same(t):             # a try without core.RAND_CMP is the one with it where that made no difference yet
            return (*t[:3], (t[3][0] or not C.RAND_HIT[0], t[3][1]), *t[4:])
        queue = [(*t, True, True, top) for t in fine + unpend + collapsed]
        try:
            while queue:
                widen, collapse, forks, tests, copies, scratch, pics, cells = queue.pop(0)
                if holder:
                    runs[0] += holder[-1].runs
                b = _start_try(ctx, name, Try(widen, collapse, forks, tests, copies, scratch, pics, cells, loads, drop,
                                              auto_close, unmarked, live_marks, keeps, conds, gamelevel.FORK), holder)
                if name in DLG_TIME:
                    started = time.perf_counter()
                    outcome = 'ok'
                try:
                    built = b.build(ch, off, stack, fresh=len(item) == 2, seed=seed)
                    if b.marks_read():
                        unmarked, outcome = unmarked | b.marks_read(), 'ok, but built again: a script tests a marked flag'
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if collapse and auto_close and b.close_size() > MAX_CLOSE_SIZE:
                        auto_close, outcome = False, 'ok, but built again with the menus staying open'
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if probe is None:
                        return built
                    queue, probe = probe, None
                except (CellsTooBig, TooBig) as ex:
                    outcome = type(ex).__name__
                    # Doomed with one state: the dead values would only split its runs (no other state to widen),
                    # so the same paths end too big again
                    again, drop = drop and b.dropped and not (b.doomed and len(b.states) == 1), False
                    if again:                          # the same try with the dead values
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if collapse and auto_close and b.closes and b.marks:    # a menu that closes by itself tests every mark
                        auto_close = False
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if isinstance(ex, CellsTooBig):
                        raise
                    if gamelevel.FORK and gamelevel.MET:   # computed in the game instead, from the first try on
                        gamelevel.FORK = False
                        queue, probe, level, tried, copied = [(*t, True, True, top) for t in fine + unpend + collapsed], \
                            None, (top, True), set(), set()
                        continue
                    if b.marks and not isinstance(ex, TooDeep):    # the same try, fewer states: live marks, then none
                        live_marks, unmarked = True, None if live_marks else unmarked
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if loads and b.saw_loads:              # eight flags: 256 copies of every page
                        loads = False
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if keeps and C.KEPT_OTHER:
                        keeps = False
                        queue.insert(0, (widen, collapse, forks, tests, copies, scratch, pics, cells))
                        continue
                    if name in DLG_TIME:               # which limit: the function that raised it
                        tb = ex.__traceback__
                        while tb.tb_next:
                            tb = tb.tb_next
                        at = [(v['chunk'], hex(v['addr'])) for v in (tb.tb_frame.f_locals,) if 'addr' in v]
                        outcome += f' ({tb.tb_frame.f_code.co_name}, {len(b.states)} states, at {at})'
                    if isinstance(ex, TooDeep):
                        raise
                    met |= C.CELL_TESTS | ({'scratch'} if C.SCRATCH_TESTS else set())
                    this = (collapse, forks, tests, copies, scratch, pics, cells)
                    # a lower widen limit would rebuild it identically and fail again (widen_moot); so would one
                    # whose limit no location went past (0: twice the runs, DialogBuilder._run)
                    most = max(b.variants.values(), default=0)
                    moot = [t for t in queue if t[1:] == this and (b.widen_moot or max(most, 1) <= t[0] < widen)]
                    queue = [t for t in queue if t not in moot]
                    failed.update(map(same, moot + [(widen, *this)]))
                    if copies:
                        tried.add((collapse, forks, tests, scratch, pics, cells))
                    if b.vars_copied:
                        copied.add((collapse, forks, tests, scratch, pics, cells))
                    # so would no copies where the tries with them made none, and no pending tests where none was met
                    while queue and (not queue[0][4] and (*queue[0][1:4], *queue[0][5:]) in tried - copied
                                     or not queue[0][3][1] and not C.PENDING_HIT or same(queue[0]) in failed):
                        queue.pop(0)
                    # Before anything is lost: IFs that only assign constants, computed instead of forked on
                    if conds and b.saw_conds and probe is None and not collapse and (not queue or queue[0][1]):
                        conds, tried, copied = False, set(), set()
                        queue = [(w, False, True, both, c, scratch, pics, cells)
                                 for w, c in ((WIDEN, True), (0, True), (0, False))] + [
                                (w, False, False, both, True, scratch, pics, cells) for w in (WIDEN, 0)] + queue
                        continue
                    # Collapsing splits sentences over windows and loses actions, so before it: DS2's fields 25 and
                    # 33 as TODOs, then fewer cell tests (S163EA68 lost the tapestry's TELEPORT to the tests of a
                    # third creature's cell in GPL 163). The least path-sensitive try goes first: if that one is
                    # too big, so are the others (six tries each doubled the DS2 build)
                    if pics and not collapse and level and (probe is not None or not queue or queue[0][1]):
                        level, probe = _poorer(level, met), None
                        if level:
                            low, bits = level
                            probe = [(*t, bits, True, low) for t in fine + unpend] + queue
                            queue.insert(0, (*(unpend if C.PENDING_HIT else fine)[-1], bits, True, low))
                    if not queue:
                        if not (pics and b.pics):
                            raise
                        bits = (True, False) if 'scratch' in met else (True,)
                        queue = [(*t, x, False, top) for x in bits for t in fine + unpend]
                        queue += [(*t, True, False, top) for t in collapsed]
                finally:
                    C.SCRATCH_BITS = C.READ_KEEPS_OTHER = True
                    if name in DLG_TIME:
                        print(f'try {name} {widen=} {collapse=} {forks=} {tests=} {copies=} {scratch=} {cells=} pics={pics} '
                              f'drop={b.drop_dead} {keeps=} {outcome} {time.perf_counter() - started:.2f}s '
                              f'states={len(b.states)}', flush=True)
            return None
        except CellsTooBig:
            met |= C.CELL_TESTS
            top = _fewer_cells(cells, met)


def _worker_build_dialog(args, base=None):
    """Top-level worker for _drain: build one dialog speculatively and return its states + side-effect log + what it
    read. `base`: the Ctx to build on (a serial build that fills the cache: the build's own; default _WCTX)."""
    with C.formula_scope(), runtime.call_scope():          # as _build_one_serial
        return _worker_job(args, base)


def _worker_job(args, base=None):
    item, snap, region = args
    enabled = gc.isenabled()
    gc.disable()
    try:
        if len(item) == 2:
            (ch, off), stack, gname, name, seed, eff_region = item, (), None, C.dlg_name(*item), {}, region
            what = f'talk handler @{off:#06x} (region {eff_region:02X})'
        else:
            ch, off, stack, gname, name, eff_region, seed = item
            what = (f'started by a script @{off:#06x} (region {eff_region:02X})'
                    + (f', inside calls {[(c, hex(a)) for c, a in stack]}' if stack else ''))
        seed, C.WALKER_FACING = _seed_facing(seed)
        rctx = _RecordCtx(base or _WCTX, snap, eff_region)
        regions = C.REGION_AREAS
        C.REGION_AREAS = dialogcache.RegionNames(regions, rctx._reads)
        saved, saved_static = dict(C.GNAME_OBJECT), dict(C.GNAME_STATIC)
        C.DIALOG_SPEAKERS = (tuple(sorted(rctx.speakers.get(name, ()))) or C.renamed_speakers(rctx.talkers, ch, off)) \
            if len(item) == 2 else ()
        if gname is not None:
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(gname)
        if rctx.regional(name, eff_region):
            C.GNAME_STATIC[C.REG_REGION] = eff_region
        status, msg, states, pics, todo, nstates = 'ok', '', None, None, None, 0
        try:
            holder = []
            ok = build_tries(rctx, name, item, ch, off, stack, seed, holder)
            b = holder[-1]
            if not ok:
                status = 'no_text'
                msg = f'{name}: no text (needs BCS)'
            else:
                states = dialog_source(b)
                pics = (dict(b.pics), root_pics(b, states), not b.pic_actions)
                todo = list(dict.fromkeys(b.todo))
                nstates = len(b.states)
        except TooBig as ex:
            b = holder[-1]
            status = 'too_big'
            deep = f'a loop nests over {MAX_NEST} runs, ' if isinstance(ex, TooDeep) else ''
            msg = (f'{name}: TOO BIG ({deep}{len(b.states)} states, {b.runs} runs, {b.copies} copies; '
                   f'GPL chunk {ch} {what})')
        except RecursionError:
            status = 'recursion'
            msg = f'{name}: recursion limit'
        finally:
            C.RAND_CMP = C.PENDING_BITS = True
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(saved)
            C.REGION_AREAS = regions
            C.GNAME_STATIC.clear(); C.GNAME_STATIC.update(saved_static)
            C.DIALOG_SPEAKERS = ()
            C.WALKER_FACING = None
        deltas = (rctx.allegiances, rctx.usewith_first, rctx.bout_regions, rctx.opened_stores, rctx.click_host)
        return (status, name, what, ch, msg, states, pics, todo, nstates, list(rctx._log), rctx._tra_list, deltas,
                rctx._reads.seen, rctx._reads.opaque)
    finally:
        if enabled:
            gc.enable()


def _worker_args(ctx):
    """_init_worker's arguments: all a worker's Ctx is made of."""
    ctx.door(-1)                                           # populate ctx._doors once before spawning
    areas_lite = {r: _AreaLite(a) for r, a in ctx.areas.items()}
    audio = (ctx.sounds, ctx.song_idx, ctx.region_tracks)
    return (ctx.g.path, ctx._item_types_path, ctx._records, areas_lite, ctx._doors,
            dict(ctx.count_placed()), ctx.scale, audio, ctx.sound_prefix, ctx.game, frozenset(C.MULTI_COPY), ctx.toggle_sets())


def open_pool(ctx, workers, args=None):
    """Create a ProcessPoolExecutor for ctx's dialog drains (attach as ctx._pool; close when done). `args`: the
    workers' _worker_args, taken earlier (a pool opened lazily keeps the state of when it was asked for)."""
    from concurrent.futures import ProcessPoolExecutor
    return ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                               initargs=_worker_args(ctx) if args is None else args)


def open_cache(ctx):
    """The dialogcache.Cache for ctx's dialogs, or False (DS_DIALOG_CACHE=off). Its fingerprint covers
    _worker_args by value, with every path replaced by the contents of the files a worker reads there."""
    mode = dialogcache.mode(ctx.game)
    partial = getattr(ctx, 'partial_stage', None)
    # Full DS2 builds seed partials even when gates require clean results.
    seed = partial is False and mode == 'off'
    if (mode == 'off' and not seed and not partial) or dialogcache.code_edited():
        return False
    gpl_path, item_types, records, areas, *rest = _worker_args(ctx)
    files = [gpl_path, os.path.join(records, 'item_records.json'), os.path.join(records, 'monsters.json')]
    for name in ('OBJEX.GFF' if ctx.game == 'ds2' else 'SEGOBJEX.GFF', 'RESOURCE.GFF'):   # no_ojff, missile_fx
        files.append(gff.game_file(os.path.dirname(gpl_path), name))
    if isinstance(item_types, str):
        files.append(item_types)
        item_types = None
    values = (item_types, {r: (a.name, a.crop, a.placed_counts) for r, a in areas.items()}, rest)
    if partial is not None:
        # The areas and door map vary by partial. Validate individual queries on replay.
        # Actor placements also vary. _can_commit rechecks every toggle_actor result.
        values = (item_types, 'partial-stage', rest[2:-1], rest[-1][0])
    if ctx.game == 'ds2':                                 # REQUEST 6: a movie, or stills when the FLI is missing
        values += (('flis', fli2mve.installed(paths.DS2_DATA)),)
    try:
        fp = dialogcache.fingerprint(files, values)
    except TypeError as e:                                 # an input of a new type: build without the cache
        print(f'  {e}: cache off', flush=True)
        return False
    cache_type = dialogcache.SeedCache if seed else dialogcache.Cache
    return cache_type(ctx.game, fp, verify=mode == 'verify')


def _snapshot(ctx):
    return {
        'owner': ctx.owner,
        'seeded': hasattr(ctx, 'foreign_handlers'),  # set only by crossregion.preload, even when empty
        'handlers': {k: list(v) for k, v in ctx.handlers.items()},
        'followers': {k: list(v) for k, v in getattr(ctx, 'followers', {}).items()},
        'dialog_walks': {k: list(v) for k, v in getattr(ctx, 'dialog_walks', {}).items()},
        'dialog_calls': {k: dict(v, dialogs=set(v['dialogs'])) for k, v in ctx.dialog_calls.items()},
        'call_names': set(ctx.call_names),
        'dialog_hosts': {k: set(v) for k, v in ctx.dialog_hosts.items()},
        'speakers': {k: set(v) for k, v in ctx.speakers.items()},
        'shop_talkers': {k: set(v) for k, v in getattr(ctx, 'shop_talkers', {}).items()},
        'stores': dict(getattr(ctx, 'stores', {})),
        'clicks': {k: set(v) for k, v in getattr(ctx, 'clicks', {}).items()},
        'creatures': set(ctx.creatures),
        'requested': set(ctx.requested),
    }


def _can_commit(ctx, log):
    """True if replaying `log` on real `ctx` produces the exact same return values the worker saw."""
    handlers = {}
    followers = {}
    walks = {}
    calls = None
    call_names = None
    made = set()                  # creature / trap oids the log adds before a later toggle_actor reads them
    for kind, args, expected in log:
        if kind in ('creature', 'trap'):
            made.add(args)
        elif kind == 'toggle_actor':
            pics, placed = ctx.toggle_sets()
            if (args in pics and (args in placed or args in ctx.creatures or args in made)) != expected:
                return False
        elif kind == 'entity_handler':
            letter, oid, ch, off, rng, hkind, reg = args
            key = (letter, oid)
            hs = handlers.get(key)
            if hs is None:
                hs = list(ctx.handlers.get(key, ()))
                handlers[key] = hs
            ret = None
            for i, h in enumerate(hs):
                if h[:4] == (ch, off, rng, hkind):
                    ret = i + 1; break
            if ret is None:
                hs.append((ch, off, rng, hkind, reg))
                ret = len(hs)
            if ret != expected:
                return False
        elif kind == 'dialog_call':
            dlg, ch, entry, stop, seed = args
            scope = 'GLOBAL' if dlg in ctx.dialog_hosts or C.guard_call_region(dlg, ch, entry) else 'LOCALS'
            key = (scope, dlg if scope == 'GLOBAL' else None, ch, entry, stop, tuple(sorted(seed.items(), key=repr)))
            if calls is None:
                calls = dict(ctx.dialog_calls)
                call_names = set(ctx.call_names)
            if key not in calls:
                h = zlib.crc32(repr(key).encode())
                name = f'PW{h:08X}'
                while name in call_names:
                    h = (h + 1) & 0xFFFFFFFF; name = f'PW{h:08X}'
                call_names.add(name)
                calls[key] = {'var': name, 'scope': scope}
            if (calls[key]['var'], scope) != expected:
                return False
        elif kind == 'follow':
            oid, target = args
            ts = followers.get(oid)
            if ts is None:
                ts = list(getattr(ctx, 'followers', {}).get(oid, ['Player1']))
                followers[oid] = ts
            if target not in ts:
                ts.append(target)
            if ts.index(target) != expected:
                return False
        elif kind == 'dialog_walk':
            oid, px, py = args
            ps = walks.get(oid)
            if ps is None:
                ps = list(getattr(ctx, 'dialog_walks', {}).get(oid, []))
                walks[oid] = ps
            if (px, py) not in ps:
                ps.append((px, py))
            if ps.index((px, py)) + 1 != expected:
                return False
    return True


_NUMBER_SET = re.compile(r'(SetGlobal|BitGlobal)\("(T[A-Z]|WK|OF)(\d+)","GLOBAL",(\d+)')


def _renumbered(ctx, res):
    """`res` with the numbers the present `ctx` gives its handlers, walk points and followed targets
    (Ctx.entity_handler, dialog_walk, follow). A dialog only writes them, as SetGlobal("T<letter><oid>") /
    BitGlobal("TW<oid>"), SetGlobal("WK<oid>") and SetGlobal("OF<oid>"), in its actions and in the texts of its
    calls (runtime.orders: `#170|SetGlobal("TL170","GLOBAL",3)`), and different entries keep different numbers, so a build on `ctx` differs in nothing else: G1280001 and G0460001, 90 s each, were built twice for a
    1 that became a 2 (translator-failed-tries). `res` itself when they are the same, or when a number is not
    one the log gave (_holds then says no)."""
    from translate import actions as A
    log, lists, new, changed = [], {}, {}, False           # lists: (variable, oid) -> its entries on `ctx`
    for kind, args, was in res[9]:
        k = was
        if kind in ('entity_handler', 'dialog_walk', 'follow'):
            if kind == 'entity_handler':
                var, oid, entry = 'T' + args[0], args[1], args[2:6]
                have = lambda: [h[:4] for h in ctx.handlers.get((args[0], oid), ())]
            elif kind == 'dialog_walk':
                var, oid, entry = 'WK', args[0], args[1:]
                have = lambda: [tuple(p) for p in getattr(ctx, 'dialog_walks', {}).get(oid, ())]
            else:
                var, oid, entry = 'OF', args[0], args[1]
                have = lambda: list(getattr(ctx, 'followers', {}).get(oid, ('Player1',)))
            if (var, oid) not in lists:
                lists[var, oid] = have()
            entries = lists[var, oid]
            if entry not in entries:
                entries.append(entry)
            k = entries.index(entry) + (var != 'OF')
            if var == 'TW' and max(k, was) > A.USEWITH_BITS:
                return res
            new[var, oid, was] = k
            changed |= k != was
        log.append((kind, args, k))
    if not changed:
        return res

    def sub(m):
        fn, var, oid, v = m[1], m[2], int(m[3]), int(m[4])
        if (var, oid) not in lists or v == 0 and var != 'OF':
            return m[0]
        k = new.get((var, oid, v.bit_length() if fn == 'BitGlobal' else v))
        if k is None and (var, v) == ('OF', 0):            # Player1: always the first
            return m[0]
        if k is None or (fn == 'BitGlobal') != (var == 'TW'):
            raise KeyError(m[0])
        return f'{fn}("{var}{oid}","GLOBAL",{A.usewith_bit(k) if var == "TW" else k}'
    states, texts = res[5], res[10]
    try:
        texts = [_NUMBER_SET.sub(sub, t) for t in texts]
        if states:
            states = [{**s, 'trans': [{**t, 'actions': [_NUMBER_SET.sub(sub, a) for a in t['actions']]}
                                      if t['actions'] else t for t in s['trans']]} for s in states]
    except KeyError:
        return res
    return res[:5] + (states,) + res[6:9] + (log, texts) + res[11:]


def _apply_log(ctx, log, tra_list, deltas):
    """Replay a verified worker log and direct attribute deltas onto real `ctx`; returns tra remap."""
    saved_region = ctx.region
    for kind, args, _expected in log:
        if kind == 'entity_handler':
            letter, oid, ch, off, rng, hkind, reg = args
            ctx.region = reg
            ctx.entity_handler(letter, oid, ch, off, rng, hkind)
        elif kind == 'dialog_call':
            ctx.dialog_call(*args)
        elif kind == 'request_dialog':
            ctx.request_dialog(*args)
        elif kind == 'toggle':
            if not hasattr(ctx, 'toggles'):
                ctx.toggles = set()
            ctx.toggles.add(args)
        elif kind == 'toggle_actor' and _expected:
            if not hasattr(ctx, 'toggle_actors'):
                ctx.toggle_actors = set()
            ctx.toggle_actors.add(args)
        elif kind == 'cell_door':
            ctx.cell_door(*args)
        elif kind == 'cell_sight':
            ctx.cell_sight(*args)
        elif kind == 'follow':
            ctx.follow(*args)
        elif kind == 'dialog_walk':
            ctx.dialog_walk(*args)
        elif kind == 'creature':
            ctx.creature(args)
        elif kind == 'trap':
            ctx.trap(args)
        elif kind == 'effect':
            ctx.effect(args)
        elif kind == 'missile':
            ctx.missile(args)
    ctx.region = saved_region
    allegiances, usewith_first, bout_regions, opened_stores, click_host = deltas
    if click_host:
        if not hasattr(ctx, 'click_host'):
            ctx.click_host = {}
        ctx.click_host.update(click_host)
    for oid, eas in allegiances.items():
        ctx.allegiances.setdefault(oid, set()).update(eas)
    if usewith_first:
        if not hasattr(ctx, 'usewith_first'):
            ctx.usewith_first = {}
        ctx.usewith_first.update(usewith_first)
    if bout_regions:
        ctx.bout_regions = getattr(ctx, 'bout_regions', set()) | bout_regions
    if opened_stores:
        ctx.opened_stores = getattr(ctx, 'opened_stores', set()) | opened_stores
    return [ctx.tra.ref(t) for t in tra_list]


def _build_one_serial(ctx, item, src_dir, stats, reasons, todo_lines):
    """Build one dialog in this process on the present `ctx`, as a pool job is (_RecordCtx), and commit it: nothing
    can have changed what it read."""
    res = _worker_build_dialog((item, _snapshot(ctx), ctx.region), ctx)
    _commit(ctx, res, ctx.region, src_dir, stats, reasons, todo_lines)


def _commit(ctx, res, region, src_dir, stats, reasons, todo_lines):
    """Apply a worker's (or the cache's) result that _holds on `ctx`: side effects, strings, the .d file, TODOs."""
    status, name, what, ch, msg, states, pics, raw_todo, nstates, log, tra_list, deltas = res[:12]
    tra_remap = _apply_log(ctx, log, tra_list, deltas)
    if status != 'ok':
        stats[status] += 1
        todo_lines.append(msg)
        return
    if tra_remap:
        sub = lambda m: f'@{tra_remap[int(m.group(1)) - _TRA_BASE]}'
        for s in states:
            for t in s['trans']:
                if t['actions']:
                    t['actions'] = [_TRA_PLACEHOLDER_RE.sub(sub, a) for a in t['actions']]
    todo = [todo_line(name, *t) for t in raw_todo]
    head = f'{name}: GPL chunk {ch} {what}' + ('\nUntranslated GPL (TODO):\n' + '\n'.join(todo) if todo else '')
    _thin_other1(states)
    foldarith.fold_states(states, ctx.tra)
    text = dsrc.write_d(name, states, ctx.tra, head, share_pages=share_pages)
    note_cells(ctx, name, text, region)
    os.makedirs(os.path.join(src_dir, 'dlg'), exist_ok=True)
    with open(os.path.join(src_dir, 'dlg', name + '.d'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    ctx.dialogs.append(name)
    pics, dropped = pics[:2], pics[2]
    if pics[0]:
        ctx.pics[name], ctx.root_pics[name] = pics
    if dropped:
        stats['no_pics'] += 1; ctx.no_pics.append(name)
    stats['dialogs'] += 1; stats['states'] += nstates; stats['todo'] += len(todo)
    for c, a, txt, why in raw_todo:
        reasons[re.sub(r'\d+', '#', why.split(':')[0])[:60]] += 1
    todo_lines += todo


def _holds(ctx, res):
    """True if building the dialog on the present `ctx` would give `res`: the state it read is unchanged, its side
    effects return the same values and it read nothing dialogcache does not know (it is then built on `ctx`).
    Handler numbers aside: _renumbered puts in those of `ctx`."""
    log, reads = res[9], res[12]
    return not res[13] and dialogcache.reads_hold(ctx, reads) and _can_commit(ctx, log)


def _follow(ctx, item):
    """What to do with a queued dialog (driver.Ctx.script_dialog's followers, task dialog-jobs-across-hosts):
    'build' it; 'share' its leader's dialog, the same one but for the host that starts it (no GLOBAL dialog_call,
    so nothing of it runs in the host's script); or 'wait' while the leader is not built yet."""
    leader = ctx.dialog_followers.get(item[4]) if len(item) != 2 and not ONLY else None
    if leader is None:
        return 'build'
    if leader not in ctx.dialog_built:
        return 'wait'
    called = any(c['scope'] == 'GLOBAL' and leader in c['dialogs'] for c in ctx.dialog_calls.values())
    return 'build' if called else 'share'


def _share(ctx, name):
    """Follower `name` takes its leader's dialog. Its scripts still start it by its own name, until
    dlgdedupe.apply renames both; until then it has the records its own build would have made."""
    leader = ctx.dialog_aliases[name] = ctx.dialog_followers[name]
    for m in (ctx.pics, ctx.root_pics, ctx.dialog_cells):
        if leader in m:
            m[name] = m[leader]


class _Ahead:
    """Dialogs the pool builds before _drain commits up to them, so one long dialog does not hold up the regions and
    scripts after it (translator-failed-tries): every region's talk dialogs from the start (translate_regions), the
    dialogs those ask for as soon as they are built, and script dialogs while the scripts are still being translated.
    Each is built on a snapshot that is older than _drain's would be; _drain checks what it read (_holds) and builds
    it again if that changed, so only the time depends on this."""
    SNAP_S = 5.0                  # a script dialog's snapshot may be this old

    def __init__(self, ctx, pool, cache):
        self.ctx, self.pool, self.cache = ctx, pool, cache
        self.jobs = {}            # (dialog name, region) -> (its queue item, future)
        self.snap, self.taken = None, 0.0
        self.closed = False

    def submit(self, item, region, snap):
        name = C.dlg_name(*item) if len(item) == 2 else item[4]
        old = self.jobs.get((name, region))
        if self.closed or ONLY and name not in ONLY or old and old[0] == item:
            return
        if self.cache and self.cache.find(item, region, lambda res: True) is not None:
            return                                         # _drain looks whether it holds
        if old:
            old[1].cancel()
        fut = self.pool.submit(_worker_build_dialog, (item, snap, region))
        self.jobs[name, region] = item, fut
        fut.add_done_callback(lambda f: self._chain(f, region, snap))

    def _chain(self, fut, region, snap):
        """The talk dialogs a finished one asks for are queued when it is committed: build them now. Runs in the
        pool's own thread."""
        if fut.cancelled() or fut.exception():
            return                                         # _drain meets the exception
        for kind, args, name in fut.result()[9]:
            if kind == 'request_dialog' and name not in snap['requested'] and (name, region) not in self.jobs:
                try:
                    self.submit(args, region, snap)
                except RuntimeError:                       # the pool is closing
                    return

    def talk(self, regions):
        """Every region's talk dialogs, each with the speakers it has when its region's turn comes."""
        ctx, seen = self.ctx, set(self.ctx.requested)
        snap = _snapshot(ctx)
        for rid in regions:
            snap = {**snap, 'speakers': {k: set(v) for k, v in snap['speakers'].items()}}
            items = []
            for oid, ch, off in talk_triggers(ctx.g, rid):
                name = C.dlg_name(ch, off)
                snap['speakers'].setdefault(name, set()).add(oid)
                if name not in seen:
                    seen.add(name)
                    items.append((ch, off))
            snap['requested'] = set(seen)
            for item in items:
                self.submit(item, rid, snap)

    def script(self, item):
        if item[4] in self.ctx.dialog_followers:           # _follow: perhaps shared, not built
            return
        now = time.monotonic()
        if self.snap is None or now - self.taken > self.SNAP_S:
            self.snap, self.taken = {**_snapshot(self.ctx), 'owner': None}, now     # as in _drain, after the scripts
        snap = self.snap
        if item[4] not in snap['dialog_hosts']:
            hosts = {**snap['dialog_hosts'], item[4]: set(self.ctx.dialog_hosts[item[4]])}
            snap = self.snap = {**snap, 'dialog_hosts': hosts}
        self.submit(item, item[5], snap)

    def take(self, item, region):
        """The future that builds queue item `item`, or None."""
        name = C.dlg_name(*item) if len(item) == 2 else item[4]
        job = self.jobs.get((name, region))
        if not job or job[0] != item or job[1].cancelled():
            return None
        del self.jobs[name, region]
        return job[1]

    def close(self):
        self.closed = True
        for _item, fut in list(self.jobs.values()):
            fut.cancel()
        self.jobs.clear()
        self.ctx._ahead = None


def start_ahead(ctx):
    """ctx._ahead, once a pool is there to build on. Without a cache every dialog is built, so a lazy pool opens now;
    with one it opens at the first dialog the cache does not hold (_drain), and building ahead begins then."""
    pool = getattr(ctx, '_pool', None)
    if ctx._ahead is not None or pool is None:
        return ctx._ahead
    if ctx.dialog_cache is None:
        ctx.dialog_cache = open_cache(ctx)
    cache = ctx.dialog_cache or None
    if isinstance(getattr(pool, 'opened', None), bool):
        if not pool.opened and cache and not isinstance(cache, dialogcache.SeedCache):
            return None
        pool = pool.get()
    if pool is not None and not (cache and cache.verify):
        ctx._ahead = _Ahead(ctx, pool, cache)
    return ctx._ahead


def _drain(ctx, src_dir, stats, reasons):
    """Without a pool: one dialog after the other. With one: the workers build the whole queue speculatively on a
    snapshot, and the results are committed in queue order; one that no longer holds is built again. A stored
    result (dialogcache) that holds at commit time replaces the build. A lazy pool (build_game.LazyPool) is
    opened at the first dialog the cache does not hold (with no cache: at the first batch).
    A job that differs from an earlier one only in its host is not built speculatively: _follow decides when that
    one is committed. It keeps its place in the queue, so handler and string numbers don't depend on the sharing."""
    todo_lines = []
    region = ctx.region
    pool = getattr(ctx, '_pool', None)
    # a build_game.LazyPool: opened (machine-wide slot and all) at the first dialog that has to be built, so a
    # Stage A whose dialogs all come from the cache never waits for a slot (dialog-cache-warm-no-slot)
    lazy = pool if isinstance(getattr(pool, 'opened', None), bool) else None
    if ctx.queue and ctx.dialog_cache is None:
        ctx.dialog_cache = open_cache(ctx)
    cache = ctx.dialog_cache or None
    holds = lambda res: _holds(ctx, _renumbered(ctx, res))
    while ctx.queue:
        batch = []                                         # [(item, its region)]
        if lazy is not None:
            pool = lazy.pool if lazy.opened else lazy      # opened to None: it runs serial after all
        while ctx.queue:
            item = ctx.queue.popleft()
            name = C.dlg_name(*item) if len(item) == 2 else item[4]
            if not ONLY or name in ONLY:
                # a talk dialog's cells are those of the region that asked for it (Teaquetzl's council: 0B), not of
                # whatever dialog was queued before it
                batch.append((item, item[5] if len(item) != 2 else ctx.talk_regions.get(item, region)))
            if pool is None:
                break                                      # serial: commit each dialog before the next is looked at
        unopened = lazy is not None and pool is lazy
        if unopened and not cache and len(batch) > 1:     # no cache: every dialog is built
            pool, unopened = lazy.get(), False
        futures = {}

        def speculate(todo):                               # build the misses of the batch's `todo` on a snapshot
            snap = _snapshot(ctx)
            for i in todo:
                item, reg = batch[i]
                if _follow(ctx, item) != 'build':
                    continue
                early = ctx._ahead and ctx._ahead.take(item, reg)
                if early:
                    futures[i] = early
                elif not cache or cache.verify or cache.find(item, reg, holds) is None:
                    futures[i] = pool.submit(_worker_build_dialog, (item, snap, reg))

        def refresh(start):                                # results after `start` that no longer hold: build them now
            todo = [i for i, f in futures.items() if i > start and f.done() and not f.cancelled()
                    and f.exception() is None and not holds(_renumbered(ctx, f.result()))]
            if todo:
                snap = _snapshot(ctx)
                for i in todo:
                    item, reg = batch[i]
                    futures[i] = pool.submit(_worker_build_dialog, (item, snap, reg))
        if not unopened and pool is not None and (cache or ctx._ahead or len(batch) > 1):
            speculate(range(len(batch)))
        waiting = collections.defaultdict(list)            # leader -> its followers' places in the batch
        for i, (item, _) in enumerate(batch):
            if _follow(ctx, item) == 'wait':
                waiting[ctx.dialog_followers[item[4]]].append(i)
        for i, (item, reg) in enumerate(batch):
            buildslots.progress(f'{C.dlg_name(*item) if len(item) == 2 else item[4]} (region {reg}), '
                                f'{len(batch) - i + len(ctx.queue)} dialogs queued')
            ctx.region = reg
            if i:                                          # the one before is committed: build its followers?
                prev = batch[i - 1][0]
                if len(prev) != 2:
                    ctx.dialog_built.add(prev[4])
                    if prev[4] in waiting and pool is not None and not unopened \
                            and _follow(ctx, batch[waiting[prev[4]][0]][0]) == 'build':
                        speculate(waiting[prev[4]])
            if _follow(ctx, item) == 'share':
                _share(ctx, item[4])
                continue
            hit = cache.find(item, reg, holds) if cache else None
            if hit is not None and not cache.verify:
                cache.counts['reused'] += 1
                res = _renumbered(ctx, hit)
            else:
                if unopened:                               # the first dialog to build: open the pool now
                    what = C.dlg_name(*item) if len(item) == 2 else item[4]
                    print(f'  Stage A pool: opened for {what} (region {reg}), the first dialog to build', flush=True)
                    pool, unopened = lazy.get(), False
                    if pool is not None:
                        speculate(range(i + 1, len(batch)))
                res = futures[i].result() if i in futures else None
                if res is not None:
                    res = _renumbered(ctx, res)
                if (cache or res is not None) and (res is None or not holds(res)):      # on the state as it is now
                    if pool is not None:
                        refresh(i)
                    args = (item, _snapshot(ctx), reg)
                    res = pool.submit(_worker_build_dialog, args).result() if pool else _worker_build_dialog(args, ctx)
                if cache:
                    cache.counts['built'] += 1
                if cache and res[13]:                      # it read something dialogcache does not track
                    cache.counts['uncached'] += 1
                if res is None or not holds(res):
                    _build_one_serial(ctx, item, src_dir, stats, reasons, todo_lines)
                    continue
                if hit is not None:
                    if _renumbered(ctx, hit)[:12] != res[:12]:
                        raise RuntimeError(f'dialog cache: the stored {res[1]} differs from a fresh build '
                                           f'({cache.path(item, reg)}): an input is missing from dialogcache')
                    cache.counts['verified'] += 1
                elif cache and res[0] == 'recursion':         # it failed on the stack depth it was called at
                    cache.counts['uncached'] += 1
                elif cache:
                    cache.store(item, reg, res)
            _commit(ctx, res, reg, src_dir, stats, reasons, todo_lines)
            if cache:
                cache.forget(item, reg)
        if batch and len(batch[-1][0]) != 2:
            ctx.dialog_built.add(batch[-1][0][4])
    ctx.region = region
    return todo_lines
