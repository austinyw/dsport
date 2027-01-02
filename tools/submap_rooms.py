"""DS2 rooms and DS1 parts (submaps.PARTS) as areas of their own: scripts that act across the rooms of a region
(ds2-submap-cross-area-refs; DS1: ds1-split-areas-tool).

DS2 runs a region's rooms on one map, so its init puts creatures in every room and any handler may act on a
creature of another room. As separate GemRB areas only the area the party stands in is alive: an action on a room
the party is not in is lost. This pass runs at the end of Stage A, over the scripts and dialogs of every region that
has rooms in submaps.OPEN_ROOMS:

 - mail: an action that belongs to another place (a creature made at a point of an open room, or an order to a
   creature, door or container that stands there) becomes SetGlobal("DSQ<rr><nn>_<n>",1); that place's area script
   runs the action, in its own coordinates, as soon as the party is there. The region area gets mail too.
 - recall: DestroySelf of a creature elsewhere counts DSK<rr>_<name> up; every place the creature can stand in
   destroys its copy before it reads the mail, so a new copy sent there afterwards stays. DS1: a removal also marks the
   unread mail that makes the creature (its flag above 1, World.age); that mail is read before the recalls (GPL 200's
   beetles below, ordered away before the party has been there).
 - presence: InMyArea / Exists / StateCheck on a creature elsewhere reads DSAT<rr><nn>_<name>, which its place's area
   script keeps (gone: 2, there and alive: 1); any other state than dead has a flag of its own (DSS<state>..., 1: on).
 - copies: "is another one left" (DSAL<n>, MYAREA: the living copies) also asks for the region's other places. Each
   place's area script notes in DSAL<rr><nn>_DS<n> whether it has any (before the first visit: as placed), and in DSAO<n>
   (MYAREA) whether another place has. Who is recalled or crosses to another place leaves the counts he is in.
 - meetings: who is told to walk to someone does so where both stand: DS2's camera border keeps the party in its room
   (submaps.OPEN_ROOMS), and what follows it there comes by a TELEPORT of its own. The view goes to a creature the block's tests find beside the party.
 - pull: a region script that jumps the party to a creature (DS1's Wyrmias at Gedron's exits) sets DSJ<rr>_<name>; the
   area script takes the party to the place where the creature is. It also handles the genie's onward trip after
   the stop at Wyrmias.
 - walk-out: a creature of a DS1 house whose own script walks it to a point on the street (Linara of Gedron) walks to
   its doorway, and the house's area script sends it on outside (DSW<rr>_<name>).
 - walk across: a creature that goes somewhere after a talk (GOXY: Chahl of Teaquetzl to his own house) walks to the
   doorway on its way; there, or as soon as the party is in another area than it, it goes on to where it was sent.
 - coordinates: points and boxes of a script or dialog that only one room uses move to its origin; a box test in one
   that several places use is written per place (`not this area, or in this box`).

What it cannot write stays in `problems` and keeps the room closed: `python tools/submap_rooms.py [src]` lists every
room with its reasons (src: DS2's Stage A output) and the set of rooms that can be open together. --selftest."""
import collections, functools, glob, itertools, os, re, sys, types
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import crossregion, doors, paths, readahead
from plain import dsrc
from translate import submaps
from walkers import IE_NPCBUMP

CELL = 48                                                 # area pixels per DS cell
BACK = 6                                                  # seconds until one made to be taken along is sent to his room (comes)
REBASED = re.compile(r'LeaveAreaLUA|MoveViewPoint|MoveGlobal')
NO_POINT = re.compile(r'Fade|ScreenShake|ObjectOffset')   # colours, amplitudes, offsets
POINT = re.compile(r'\[(\d+)\.(\d+)\]')
BOX = re.compile(r'\[(\d+)\.(\d+)\.(\d+)\.(\d+)\]')
MAIL_FROM = re.compile(r'(?:CreateCreature|CreateVisualEffect|CreateItem\w*)\(')
CREATED = re.compile(r'CreateCreature\("D[12]C0*(\d+)",\[(\d+)\.(\d+)\]')
TO_PARTY = re.compile(r'ActionOverride\("(\w+)",MoveToObject\(Player1\)\)')
NEAR = re.compile(r'CreateCreatureObject\w*\("D[12]C0*(\d+)"')
TRANSFORM = re.compile(r'ActionOverride\("(DS\w+)",CreateCreatureObject\w*\("D[12]C0*(\d+)",Myself')     # X becomes Y where X stands
LEAVE = re.compile(r'LeaveAreaLUA\("(D[12]\w{4})","([^"]*)",\[(\d+)\.(\d+)\]')
MOVED = re.compile(r'MoveGlobal\("(D[12]\w{4})","(\w+)",\[(\d+)\.(\d+)\]')
SELF_MOVED = re.compile(r'MoveGlobal\("(D[12]\w{4})",(Myself),\[(\d+)\.(\d+)\]')     # a creature's own script moves it
JUMP = re.compile(r'ActionOverride\("(DS\d+)",JumpToPoint\(\[(\d+)\.(\d+)\]')
SIDE = re.compile(r'Change(?:EnemyAlly|Specifics)\(')
SELF_WALK = re.compile(r'(?m)^\s*MoveToPoint\(\[(\d+)\.(\d+)\]\)')
SELF_JUMP = re.compile(r'(?m)^\s*JumpToPoint\(\[(\d+)\.(\d+)\]')
PULL = re.compile(r'ActionOverride\(Player(\d),JumpToObject\("(DS\d+)"\)\)$')
WALK = re.compile(r'ActionOverride\("(DS\d+)",MoveToPoint\(\[(\d+)\.(\d+)\]')
OVER = re.compile(r'ActionOverride\("(\w+)",(.*)\)$')
VERB = re.compile(r'(\w+)\("(\w+)"[,)]')
TALK = re.compile(r'"([GS]\d{3}[0-9A-F]{4})"')
SET_TALK = re.compile(r'ActionOverride\("(\w+)",SetDialog\("(\w+)"')
AREA_OF = re.compile(r'"D[12]RG([0-9A-F]{2})"')
STATE = re.compile(r'(!?)(InMyArea|Exists|IsActive|StateCheck)\("(\w+)"(?:,(\d+))?\)$')
OPEN_STATE = re.compile(r'OpenState\("(\w+)"')
IN_AREA = re.compile(r'(!?)AreaCheckObject\("D[12]RG([0-9A-F]{2})",(.*)$')
PILE = re.compile(r'!?Contains\("\w+","(\w+)"\)$')
COPIES = re.compile(r'(!?)GlobalGT\("DSAL(\d+)","MYAREA",\d+\)$')            # core.others_formula: is another one left
COUNTED = re.compile(r'IncrementGlobal\("(DS(?:AL|RG)\w+)","MYAREA",1\)')   # a creature's script counts it in its area
AWAY_FALSE = ('Range', 'See', 'Name', 'NextTriggerObject', 'HPLT', 'HPPercentLT', 'HP', 'Allegiance', 'HPGT', 'Entered')
NEEDS_BOTH = re.compile(r'MoveViewObject|MoveToObject|StartDialog|Dialogue|FaceObject')
WALKS = re.compile(r'ActionOverride\("(DS\w+)",(?:Move|Run)To')
ARMED = re.compile(r'SetGlobal\("TN(\d+)","GLOBAL",(\d+)\)')               # his NOORDERS handler: what he does once he is there
WALK_TO = re.compile(r'MoveToObject\w*\((?:"(\w+)"|\w+)[,)]')
# a test only one near the party passes, or one in the area of the script that runs (DS430 looks at DS3)
BESIDE = re.compile(r'^(?:GlobalGT\("DSRG(\d+)_\d+","MYAREA",0\)|Range\("(DS\d+)\w*",\d+\)|InMyArea\("(DS\d+)\w*"\))$')
# the name a copy wears for one call (runtime._Encoder.copies): read, renamed and named back in one list, never mailed. From
# a queue it came after the naming back, and Romila was DS173_P1 for good (dialog-action-order-hash-seed)
WORN = re.compile(r'SetScriptName\("(DS\d+)","\1_P\d+"\)$')
# DS1's cull: the names it gives the copies it has dealt with (instances.reach_culled_copies), and its count per copy
CULLED = re.compile(r'SetScriptName\("(DS\d+)","(\1_CULL\d+)"\)$')
COUNT_OFF = re.compile(r'ActionOverride\("\w+",IncrementGlobal\("\w+","GLOBAL",-1\)\)$')
MAIN = None                                               # the region area itself, as a place


def rebase(text, at, size):
    """A region script's text for the sub-area whose top left corner is `at` and whose size is `size` (area px):
    points move with it, boxes are moved and clipped (one outside the sub-area becomes a corner pixel no one can
    stand on). Offsets and the lines the translator already wrote per sub-area (REBASED: World.actions) stay. TODO comments are left
    out: the region's script has them."""
    def point(m):
        return f'[{int(m[1]) - at[0]}.{int(m[2]) - at[1]}]'

    def box(m):
        v = [min(max(int(m[k + 1]) - at[k % 2], 0), size[k % 2]) for k in range(4)]
        return '[%d.%d.%d.%d]' % (tuple(v) if v[0] < v[2] and v[1] < v[3] else (0, 0, 1, 1))
    return '\n'.join(ln if NO_POINT.search(ln) or REBASED.search(ln) or ln.lstrip().startswith('//')
                     else POINT.sub(point, BOX.sub(box, ln)) for ln in text.split('\n') if not ln.lstrip().startswith('// TODO'))


def base(name):
    """DS79_2 -> DS79: a renamed copy stands where its creature was made."""
    return re.sub(r'^(DS\d+)_\d+$', r'\1', name)


def clauses(lines):
    """Trigger lines -> [[terms of an OR], ...]. In an OR a NextTriggerObject and the trigger it aims are one term
    ('NextTriggerObject(..)\\nRange(..)'): OR(n) does not count the first (bafbuild writes n so, GemRB reads it so)."""
    out, k = [], 0
    while k < len(lines):
        m = re.fullmatch(r'OR\((\d+)\)', lines[k])
        k += 1
        if not m:
            out.append([lines[k - 1]])
            continue
        terms = []
        while len(terms) < int(m[1]) and k < len(lines):
            n = 2 if lines[k].startswith('NextTriggerObject(') else 1
            terms.append('\n'.join(lines[k:k + n]))
            k += n
        out.append(terms)
    return out


def unclause(cls):
    return [t for c in cls for q in ([f'OR({len(c)})'] if len(c) > 1 else []) + c for t in q.split('\n')]


class World:
    """The regions, their places and what stands where. areas: {region: dict or object with an area source's fields}."""

    def __init__(self, areas, bafs, dlgs, opened, entry=None, game='ds2'):
        self.game, self.tag = game, 'D' + game[2]
        self.areas = {r: a if isinstance(a, dict) else vars(a) for r, a in areas.items()}
        self.bafs, self.dlgs, self.opened = bafs, dlgs, set(opened)
        self.table, self.entry = submaps.table(game), entry or {}    # {(region, room): its Entry}
        self.problems = collections.defaultdict(lambda: collections.defaultdict(set))
        self.mail = collections.defaultdict(dict)         # (r, place) -> {tuple(actions): number}
        self.pending_walks = collections.defaultdict(set)  # walker -> (handler, destination area, mail flag)
        self.recall = collections.defaultdict(set)        # region -> names
        self.pull = collections.defaultdict(set)          # region -> names the party is jumped to from another place
        self.genie_trips = {}                             # Gedron: party travel orders after Wyrmias's warning
        self.crossed, self.crossers = {}, collections.defaultdict(set)   # the line that takes someone out -> his name; (r, part) -> names
        self.leaves = collections.defaultdict(set)        # (r, house) -> names that walk out to the street
        self.goes = collections.defaultdict(dict)         # (r, name) -> {(from place, x, y): number} of walks to another place
        self.fetched = collections.defaultdict(set)       # region -> (who a script of another place takes out of it, place)
        self.comers = collections.defaultdict(dict)       # region -> {who comes() makes there: (his room, the spot)}
        self.log, self.whole, self.beside = [], 1, set()   # beside: who the block's tests find near the party
        self.close = set()                                # and who of them within a range of it, not only in its area
        self.watch = collections.defaultdict(set)         # region -> (name, 'AT' | 'AC' | 'S<state>' | box) read elsewhere
        self.refs = collections.Counter()                 # region -> references across places written here
        self.box_numbers = collections.defaultdict(dict)  # (region, name) -> rectangle -> first-use number
        self.done, self.noted = {}, 0                     # dialog: rewrites to use again; problems noted
        self._rooms = {}                                  # (r, cell x, cell y) -> submaps.room_at (place)
        self._homes()
        self._contexts()

    def place(self, r, x, y):
        """The open room of region r that owns area px (x, y), else MAIN. Cell 0,0 is where DS2 parks things."""
        x, y = int(x), int(y)
        if (x < CELL and y < CELL) or r not in self.areas:
            return MAIN
        crop = self.areas[r]['crop']
        cell = r, x // CELL + crop[0] // 16, y // CELL + crop[1] // 16
        if cell not in self._rooms:
            self._rooms[cell] = submaps.room_at(*cell, self.game)
        i = self._rooms[cell]
        return i if (r, i) in self.opened else MAIN

    def name(self, r, p):
        return f'{self.tag}RG{r:02X}' if p is MAIN else f'{self.tag}{r:02X}{p:02d}'

    def frame(self, r, i):
        """(origin, size) of open room i in area px."""
        rect, crop = submaps.box(self.table[r][i]), self.areas[r]['crop']
        at = submaps.origin(rect, crop)
        end = [min(rect[k] + rect[k + 2], crop[k + 2] // 16) - crop[k] // 16 for k in (0, 1)]
        return at, tuple(-(-(end[k] * CELL - at[k]) // 64) * 64 for k in (0, 1))

    def local(self, r, p, line):
        return line if p is MAIN else rebase(line, *self.frame(r, p))

    def way(self, r, p):
        """The first doorway of place p, if it is a house on a DS1 street map (submaps.Way)."""
        return next(iter(submaps.PARTS[r][p].ways), None) if self.game == 'ds1' and p is not MAIN else None

    def made_at(self, r, oid, x, y):
        """The place a script's copy of object oid is made in, and the point there if it is another one: the attackers
        that come from all round a town (submaps.BESIEGERS) start in front of a house, not in its walls."""
        p = self.place(r, x, y)
        if self.game == 'ds1' and int(oid) in submaps.BESIEGERS.get(r, ()) and self.way(r, p):
            return MAIN, self.cell(r, self.way(r, p).outside)
        return p, None

    def makes(self, r, p, name, lines):
        """Do these actions make a creature in place p that is then called `name` (DS5, or DS5_2: a copy renamed)?"""
        o = base(name)
        return any(f'DS{int(m[1])}' == o and self.made_at(r, *m.groups())[0] == p for m in map(CREATED.match, lines) if m) \
            and (name == o or f'SetScriptName("{o}","{name}")' in lines)

    def cell(self, r, c):
        """The middle of cell c as a script point of region r's area."""
        return '[%d.%d]' % tuple((c[k] - self.areas[r]['crop'][k] // 16) * CELL + CELL // 2 for k in (0, 1))

    def counts(self, name):
        """The MYAREA counts (living copies DSAL.., copies near someone DSRG..) creature `name` keeps itself in."""
        return sorted(set(COUNTED.findall(self.bafs.get(base(name), ''))))

    def elsewhere(self, r, p, name):
        """The other places of region r where a creature of this name can stand."""
        return sorted(self.homes[r].get(name, set()) - {p}, key=str)

    def _homes(self):
        self.homes = collections.defaultdict(lambda: collections.defaultdict(set))
        self.placed = collections.defaultdict(set)
        self.mobile, self.spot, self.copies = set(), {}, set()    # copies: (region, DS55_6) the area places itself
        self.taken = set()                                # (region, name) a MoveGlobal takes to a place of it
        mid = lambda v: (min(v) + max(v)) // 2
        for r, a in self.areas.items():
            for x in a['actors']:
                if x.get('oid') is not None:
                    n = f'DS{abs(x["oid"])}'              # below 0: the unseen host of a still object (bafbuild 'sensor')
                    self.homes[r][n].add(self.place(r, x['x'], x['y']))
                    self.placed[r, self.place(r, x['x'], x['y'])].add(n)
                    self.spot[r, n] = x['x'], x['y']
                    if x.get('script_name'):
                        self.copies.add((r, x['script_name']))
            for k, poly in (('doors', lambda d: d['closed'] or d['open']), ('regions', lambda d: d['poly']),
                            ('containers', lambda d: [(d['x'], d['y'])])):
                for x in a.get(k) or ():
                    p = poly(x)
                    if x.get('name'):
                        self.homes[r][x['name']].add(self.place(r, mid([q[0] for q in p]), mid([q[1] for q in p])))
            for s in sorted({x.get('script') for x in a['regions']} & set(self.bafs)):   # who walks out through an opening
                for m in filter(None, (OVER.match(ln.strip()) for ln in self.bafs[s].split('\n'))):
                    to = re.fullmatch(r'MoveToPoint\(\[(\d+)\.(\d+)\]\)', m[2])
                    if to and self.opening(r, s, self.place(r, to[1], to[2])):
                        self.homes[r][base(m[1])].add(self.place(r, to[1], to[2]))
        # creatures kept as still objects in an open room: transformed on the spot, they never stand elsewhere
        self.still = {f'DS{n}' for r, ns in (doors.SLEEPERS if self.game == 'ds2' else {}).items() for n in ns
                      if self.homes[r].get(f'DS{n}', set()) - {MAIN}}

    def _regions_of(self, text):
        return {int(x, 16) for x in AREA_OF.findall(text)}

    def _contexts(self):
        """{dialog or creature script: {(region, place)}} from where the party can be when it runs."""
        ctx = self.ctx = collections.defaultdict(set)
        opens = {}
        for n, t in list(self.bafs.items()) + list(self.dlgs.items()):
            if 'SetDialog(' in t:
                t = '\n'.join(ln for ln in t.split('\n') if 'SetDialog(' not in ln)
            opens[n] = set(TALK.findall(t))
        todo = []

        def add(n, more):
            more = more - ctx[n]
            if more:
                ctx[n] |= more
                todo.append((n, more))

        def creature(r, name, homes):
            add(name, {(r, p) for p in homes}) if name in self.bafs else None
            for d in talks.get(name, ()):
                add(d, {(r, p) for p in homes})
        talks = collections.defaultdict(set)
        for n, t in list(self.bafs.items()) + list(self.dlgs.items()):
            for x, d in set(SET_TALK.findall(t)) if 'SetDialog(' in t else ():
                talks[base(x)].add(d)
        for r, a in self.areas.items():
            for x in a['actors']:
                if x.get('dialog'):
                    talks[f'DS{x["oid"]}'].add(x['dialog'])
                # the script of an object's unseen host has its creature's name; what it starts runs where the host stands
                # (DS1: only in an open room, as before: the wider rule changes 15 scripts there that nobody has checked)
                if (x.get('oid') or 0) < 0 and x.get('cre') in self.bafs \
                        and (self.game == 'ds2' or self.place(r, x['x'], x['y']) is not MAIN):
                    add(x['cre'], {(r, self.place(r, x['x'], x['y']))})
            script = a.get('script')
            for b in self.blocks(self.bafs.get(script, '')):
                here = {(r, MAIN)} if self.of_init(r, b) else \
                    {(r, MAIN)} | {k for k in self.opened if k[0] == r}
                for d in set(TALK.findall(b)):
                    add(d, here)
            for x in a['regions']:
                p = {(r, h) for h in self.homes[r].get(x.get('name'), {MAIN})}
                for d in opens.get(x.get('script'), ()):
                    add(d, p)
                if x.get('dialog'):
                    add(x['dialog'], p)
        # G0400001 creates Magnolia by offset from DS146, without an absolute
        # point for moves(). Her walk to the exit runs on the street before
        # GPL 45@0614 sends her to the room in 3B.
        if self.game == 'ds2' and 1 in self.areas and 'DS4' in self.bafs:
            add('DS4', {(1, MAIN)})
        # creatures made by scripts: their homes need the maker's region, so settle both together
        made = [(n, t) for n, t in list(self.bafs.items()) + list(self.dlgs.items()) if 'CreateCreature' in t or 'MoveGlobal' in t]
        walkers = {n for n, t in self.bafs.items() if self.game == 'ds1' and any(m[0] == n for m in WALK.findall(t))}
        # who is sent somewhere after a talk (GOXY), in a region with houses: maybe through a doorway
        goers = {n for n, t in self.bafs.items() if self.game == 'ds1' and SELF_WALK.search(t)
                 and any(n in self.homes[r] for r, i in self.opened if self.way(r, i))}
        made += [(n, self.bafs[n]) for n in sorted((walkers | goers) - {n for n, _ in made})]
        area_script = {a.get('script'): r for r, a in self.areas.items()}
        reg_script = {x['script']: r for r, a in self.areas.items() for x in a['regions'] if x.get('script')}
        uniq = lambda found: list(dict.fromkeys(found))

        @functools.cache
        def moves(n, by_list):
            """What script or dialog n makes and moves: (regions named, creates, moves, jumps, own walks, after talks) of each
            different action list, or of the whole text; found once, however many rounds the loop below takes."""
            t = self.bafs[n] if n in self.bafs else self.dlgs[n]
            got = uniq((frozenset(self._regions_of(part)), tuple(uniq(CREATED.findall(part))), tuple(uniq(MOVED.findall(part)
                        + ([(a, n, x, y) for a, _, x, y in SELF_MOVED.findall(part)] if n in self.bafs else []))),
                        tuple(uniq(JUMP.findall(part) + ([(n, *q) for q in SELF_JUMP.findall(part)] if n in self.bafs else []))),
                        tuple(q for q in uniq(WALK.findall(part)) if q[0] == n) if n in walkers else (),
                        tuple(uniq(SELF_WALK.findall(part))) if n in goers else ())
                       for part in uniq(self.lists(t) if by_list else [t]))
            return [x for x in got if any(x[1:])]
        # made beside someone: anywhere. One the areas place that is only made where another stood (D2RG36's Halla,
        # who turns into a picture and back) stands where that one stands
        fixed, turns = set().union(*self.placed.values()), set()
        beside = collections.defaultdict(set)             # DS1: creature made beside someone -> the scripts that make it
        for n, t in made:
            got = {(base(x), f'DS{int(y)}') for x, y in TRANSFORM.findall(t)}
            turns |= got
            self.mobile |= {f'DS{int(c)}' for c in NEAR.findall(TRANSFORM.sub('', t))} - self.still
            for c in NEAR.findall(TRANSFORM.sub('', t)):
                beside[f'DS{int(c)}'].add(n)
        turned = {y for _, y in turns if y not in fixed}
        self.mobile |= turned
        for r in self.areas:
            for x, y in sorted(turns):
                if y not in self.mobile and self.homes[r].get(x):
                    self.homes[r][y] |= self.homes[r][x]
        done = set()
        while True:
            for r in self.areas:
                for name, hs in list(self.homes[r].items()):
                    if (r, name, len(hs)) not in done:
                        done.add((r, name, len(hs)))
                        creature(r, name, hs)
            while todo:
                n, more = todo.pop()
                for d in opens.get(n, ()):
                    if d in self.dlgs:
                        add(d, set(more))
            before = sum(len(h) for r in self.homes for h in self.homes[r].values())
            for n, _ in made:
                r = area_script.get(n, reg_script.get(n))
                rs = {r} if r is not None else {c[0] for c in ctx.get(n, ())}
                for named, creates, moved, jumps, walks, own in moves(n, len(rs) > 1):
                    near = named & rs if len(rs) > 1 else rs
                    if len(near) == 1:
                        r1, = near
                        for c, x, y in creates:
                            self.homes[r1][f'DS{int(c)}'].add(self.made_at(r1, c, x, y)[0])
                    for a, x, px, py in moved:
                        if a.startswith(self.tag + 'RG'):
                            r2 = int(a[4:], 16)
                            if self.leveled(r2):          # the guides, who climb along; one creature per name
                                self.taken.add((r2, x))
                            self.homes[r2][x].add(self.place(r2, px, py))
                    if len(near) == 1:
                        for x, px, py in jumps:
                            if self.homes[r1].get(x):
                                self.homes[r1][x].add(self.place(r1, px, py))
                        for x, px, py in walks:
                            if self.place(r1, px, py) is MAIN and any(self.way(r1, p) for p in self.homes[r1][x]):
                                self.homes[r1][x].add(MAIN)
                        for px, py in own:
                            q = self.place(r1, px, py)
                            if self.homes[r1].get(n) and any(self.way(r1, p) for p in self.homes[r1][n] | {q}):
                                self.homes[r1][n].add(q)
            for r in self.areas if self.game == 'ds2' else ():     # a Kartang sent into a room falls asleep there (D2RG36's
                # GPL 89's serving slave takes a temporary name. Its walks still use the kitchen's origin.
                if r == 0x3a and self.homes[r].get('DS254'):
                    self.homes[r]['DS285'] |= self.homes[r]['DS254']
                for x, y in turns:                                 # 550 -> 6550) and must be found there to wake
                    if y not in self.mobile and self.homes[r].get(x):
                        self.homes[r][y] |= self.homes[r][x]
            if sum(len(h) for r in self.homes for h in self.homes[r].values()) == before and not todo:
                break
        self.roam = {}
        for c in self.mobile - turned if self.game == 'ds1' else ():
            at = [{area_script.get(n, reg_script.get(n))} - {None} or {q[0] for q in ctx.get(n, ())} for n in beside[c]]
            if all(at):                                    # a maker nobody knows the region of may run anywhere
                self.roam[c] = set().union(*at)
        for n in list(ctx):                                # a dialog that moves the party goes on in the new place
            if n in self.dlgs:
                for a, _, x, y in LEAVE.findall(self.dlgs[n]):
                    r = int(a[4:], 16) if a.startswith(self.tag + 'RG') else None
                    if r in {c[0] for c in ctx[n]}:
                        ctx[n] = ctx[n] | {(r, self.place(r, x, y))}

    def roams(self, r, name):
        """Whether creature name may stand anywhere in region r, made beside someone. In a region of two levels only where
        that is done in r itself: D1RG0F makes the beetles 150 beside the party, and they still stand in D1RG1E's lower
        caves. Other DS1 regions keep the coarser answer (ds1-parts-roam-per-region: 1D's wyverns 160)."""
        return name in self.mobile and (not self.leveled(r) or r in self.roam.get(name, {r}))

    def leveled(self, r):
        """Is region r cut into levels that the party climbs between (DS1's 1E)?"""
        return self.game == 'ds1' and any(p.levels for p in submaps.PARTS.get(r, ()))

    def of_init(self, r, block):
        """Whether block belongs to region r's init (bafbuild: it tests the region area and DS_AREA). A block with the
        region test alone is the original's "in this region" (GPL 197 in region 3E), and runs in the rooms too."""
        tests = block.split('\nTHEN\n')[0].split('\n')
        return f'  AreaCheckObject("{self.tag}RG{r:02X}",Player1)' in tests and \
            any(x.lstrip(' !').startswith('Global("DS_AREA","GLOBAL",') for x in tests)

    @staticmethod
    def blocks(text):
        return re.split(r'(?m)^(?=IF$)', text)

    @staticmethod
    def lists(text):
        return re.findall(r'DO ~([^~]*)~', text) or re.findall(r'(?s)THEN(.*?)\nEND', text)

    def bad(self, r, p, kind, who, line):
        self.log.append((r, p, kind, f'{who}: {line}'))

    def commit(self, log):
        self.noted += bool(log)
        for r, p, kind, text in log:
            self.problems[r, p][kind].add(text)

    def each(self, work, ctx):
        """work(places) for all the places at once, or, where that has problems, place by place:
        [(places, or None: no guard needed, result)]."""
        self.log, refs, self.whole = [], self.refs.copy(), len(ctx)
        got = work(ctx)
        if not self.log:
            return [(None, got)]
        if len(ctx) == 1:
            self.commit(self.log)
            return [(None, got)]
        self.refs, same, logs = refs, {}, []
        for c in sorted(ctx, key=str):
            self.log = []
            got = work({c})
            logs += self.log
            same.setdefault(repr(got), (got, []))[1].append(c)
        self.commit(logs)
        return [(ps if len(same) > 1 else None, got) for got, ps in same.values()]

    def guard(self, ps, who):
        names = [f'AreaCheckObject("{self.name(*c)}",{who})' for c in ps or ()]
        return ([f'OR({len(names)})'] if len(names) > 1 else []) + names

    @staticmethod
    def near(tests, area=True):
        """The creatures that stand near the party when these tests pass (alone, not in an OR). area: also who is only
        known to be in its area."""
        got = [BESIDE.match(c[0]) for c in clauses(tests) if len(c) == 1]
        return {m[2] or m[3] or 'DS' + m[1] for m in got if m and (area or not m[3])}

    def number(self, r, p, acts):
        box = self.mail[r, p]
        return box.setdefault(tuple(acts), len(box))

    def actions(self, lines, ctx, who, init=False):
        """split_actions, with the wait before a walk to Player1 (dlgportraits.walk_after_helper) kept with the walk:
        two orders to one creature, and the walk stays where the party is while the wait would go by mail."""
        waits, bare = {}, []
        for ln in lines:
            m = TO_PARTY.fullmatch(ln)
            if m and bare and bare[-1].startswith(f'ActionOverride("{m[1]}",SmallWait('):
                waits[ln] = bare.pop()
            bare.append(ln)
        out = self.split_actions(bare, ctx, who, init)
        return [x for ln in out for x in ([waits[ln]] if ln in waits else []) + [ln]] if waits else out

    def split_actions(self, lines, ctx, who, init=False):
        """One action list for the places ctx -> its lines, with what belongs elsewhere mailed."""
        rs = {c[0] for c in ctx} & {r for r, _ in self.opened}
        if not rs:
            return lines
        if len(rs) > 1 or len({c[0] for c in ctx}) > 1:
            named = self._regions_of('\n'.join(lines)) & {c[0] for c in ctx}
            if len(named) != 1:
                for ln in lines:
                    for r in rs:
                        for x, y in () if NO_POINT.search(ln) or LEAVE.search(ln) else POINT.findall(ln):
                            if self.place(r, x, y) is not MAIN:
                                self.bad(r, self.place(r, x, y), 'region', who, ln)
                        m = OVER.match(ln) or VERB.match(ln)
                        o = base(m[1] if ln.startswith('ActionOverride') else m[2]) if m else None
                        for p in self.homes[r].get(o, ()) if not self.roams(r, o) else ():
                            if p is not MAIN:
                                self.bad(r, p, 'region', who, ln)
                return lines
            rs = named
        r, = rs
        if r not in {k[0] for k in self.opened}:
            return lines
        here = {c[1] for c in ctx if c[0] == r}
        climb = set()                                     # the level the party climbs to: it still stands on the other one
        if len(here) == 2 and self.leveled(r):
            climb = {self.place(r, m[3], m[4]) for m in map(LEAVE.search, lines)
                     if m and m[1] == f'{self.tag}RG{r:02X}' and 'ActionOverride(Player1,' in m.string}
            here = here - climb if len(climb) == 1 else here
        only = next(iter(here)) if len(here) == 1 else 'many'
        homes, made, named, fresh = self.homes[r], {}, {}, collections.defaultdict(list)   # fresh: made, not renamed yet
        woken = {m[1] for m in map(TRANSFORM.match, lines) if m and base(m[1]) in self.still}
        out, post, first, went = [], collections.defaultdict(list), {}, only
        called = {}                                       # who is moved here out of a room -> (x, y)
        ends = {m[1] for m in map(OVER.match, lines) if m and m[2] == 'DestroySelf()'}
        culls, less = {}, collections.defaultdict(list)    # culled copies' names -> their places; counts before a recall

        def send(p, ln):
            if p not in first:
                first[p] = len(out)
                out.append(None)
            post[p].append(self.local(r, p, ln))
            self.refs[r] += 1
        for pos, ln in enumerate(lines):
            if WORN.match(ln):
                out.append(ln)
                continue
            m = LEAVE.search(ln)
            if m:                                         # the party (or a creature) to an open room of this region
                p = self.place(r, m[3], m[4]) if m[1] == f'{self.tag}RG{r:02X}' else MAIN
                if who == self.areas[r]['script'] and only is MAIN:
                    p = MAIN                              # the init must end first; go_on takes the party there
                went = p if 'ActionOverride(Player1,' in ln else went
                if p is not MAIN:
                    at, _ = self.frame(r, p)
                    ln = ln.replace(m[0], f'LeaveAreaLUA("{self.name(r, p)}","{m[2]}",[{int(m[3]) - at[0]}.{int(m[4]) - at[1]}]')
                out.append(ln)
                continue
            m = re.match(r'MoveViewPoint\((\[(\d+)\.(\d+)\])', ln)
            if m and went not in (MAIN, 'many') and self.place(r, m[2], m[3]) == went:
                at, _ = self.frame(r, went)
                ln = ln.replace(m[1], f'[{int(m[2]) - at[0]}.{int(m[3]) - at[1]}]')
            m = MOVED.fullmatch(ln.rstrip(')'))
            if m and m[1] == self.name(r, MAIN) and only is MAIN and self.placed[r, MAIN].isdisjoint({m[2]}) \
                    and any(m[2] in self.placed[r, q] for q in homes.get(m[2], ()) if self.way(r, q)):
                # out of a house the party may never have been in: nobody finds him there (the Visionary of Teaquetzl
                # comes to the party). A new one here; the old one, wherever he is, goes when the party gets there
                self.recall[r].add(m[2])
                self.refs[r] += 1
                made[m[2]] = MAIN
                out += [f'ActionOverride("{m[2]}",DestroySelf())', f'IncrementGlobal("DSK{r:02X}_{m[2]}","GLOBAL",1)',
                        f'IncrementGlobal("DSK{r:02X}M_{m[2]}","GLOBAL",1)',
                        f'CreateCreature("{self.tag}C{int(m[2][2:]):05d}",[{m[3]}.{m[4]}],0)']
                continue
            if m and self.game == 'ds2' and m[1] == self.name(r, MAIN) and only is MAIN and m[2] not in made \
                    and m[2] not in self.placed[r, MAIN]:
                rooms = [q for q in sorted(homes.get(m[2], set()) - {MAIN}) if m[2] in self.placed[r, q]]
                self.fetched[r] |= {(m[2], q) for q in rooms}
                if rooms:
                    called[m[2]] = m[3], m[4]
            if 'MoveGlobal(' in ln or 'MoveViewPoint(' in ln or ln.startswith('//'):
                out.append(ln)
                continue
            m = re.match(r'ForceAIScript\("\w+","(\w+)",', ln)
            left = [i for i, x in enumerate(out) if m and self.crossed.get(x) == m[1]]
            if left:                                      # he crosses in this list (below): gone, no order finds him
                out.insert(left[-1], ln)
                continue
            m = PULL.match(ln)
            if m and who.startswith(self.tag + 'RG') and not self.roams(r, m[2]) and homes.get(m[2], here) != here:
                out.append(ln)                            # does nothing when the creature is elsewhere
                if m[1] == '1':
                    self.pull[r].add(m[2])
                    self.refs[r] += 1
                    out.append(f'SetGlobal("DSJ{r:02X}_{m[2]}","GLOBAL",1)')
                continue
            m = TRANSFORM.match(ln)
            if m and f'DS{m[2]}' in self.still:            # back to the still object as the party leaves: there again
                out += [f'SetGlobal("{self.flag(r, p, f"DS{m[2]}", "AT")}","GLOBAL",1)' for p in sorted(homes[f'DS{m[2]}'], key=str)]
            m = CREATED.match(ln)
            if m and self.made_at(r, *m.groups())[1]:
                ln = ln.replace(f'[{m[2]}.{m[3]}]', self.made_at(r, *m.groups())[1])
            pts = [] if NO_POINT.search(ln) else [self.place(r, x, y) for x, y in POINT.findall(ln)]
            over, verb = OVER.match(ln), VERB.match(ln)
            obj = over[1] if over else verb[2] if verb and 'Global' not in verb[1] and not MAIL_FROM.match(ln) else None
            # The soup call can open outside the kitchen. Mail the script and id with SetScriptName.
            if self.game == 'ds2' and r == 0x3a and ln in ('ForceAIScript("DS285","DS254",2)',
                                                          'ApplySpellRES("DSI00285","DS254")'):
                obj = 'DS254'
            if MAIL_FROM.match(ln) and pts:
                p = pts[0]
                m = CREATED.match(ln)
                if m:
                    made[f'DS{int(m[1])}'] = p
                    fresh[f'DS{int(m[1])}'].append(p)
                if p == only:
                    out.append(self.local(r, p, ln))
                else:
                    if m and only == 'many' and p in here and who in self.dlgs:
                        # who comes in during a talk is seen on its next page: place by place, then. Mail is read
                        # when the talk is over
                        self.bad(r, MAIN, 'meets', who, ln)
                    send(p, ln)
                continue
            o = base(obj) if obj else None
            m = re.match(r'SetScriptName\("(DS\d+)","(\w+)"\)', ln)
            if m and fresh[m[1]]:                          # the copy made last gets a name of its own
                named[m[2]] = fresh[m[1]].pop()
            if self.leveled(r):                           # the cull of copies elsewhere: all of it there, in one mail
                m1 = CULLED.match(ln)
                if m1 and o in homes and o not in made and not self.roams(r, o):
                    culls[m1[2]] = homes[o]
                if m1 and m1[2] in culls or obj in culls:
                    for p in sorted(culls[m1[2] if m1 else obj], key=str):
                        out.append(ln) if p == only else send(p, ln)
                    continue
                if COUNT_OFF.match(ln) and obj in ends and o in homes and o not in made and not self.roams(r, o):
                    for p in sorted(homes[o], key=str):
                        out.append(ln) if p == only else less[p].append(ln)
                    continue
            walk = re.fullmatch(r'MoveToPoint\((\[\d+\.\d+\])\)', over[2]) if over and only is MAIN else None
            if walk and self.opening(r, who, pts[0]):
                # he stands in the opening and walks out. GemRB holds him among the global characters until the party is
                # there too, then sets him down: at the end of his walk, not at the opening, where the party that
                # arrives on the same cell boxed him in (5 of 8 runs)
                q, n = pts[0], f'DSAL{o[2:]}'
                out.append(f'MoveGlobal("{self.name(r, q)}","{obj}",{self.local(r, q, walk[1])})')
                self.crossed[out[-1]] = obj
                self.crossers[r, q].add(obj)
                if f'"{n}","MYAREA"' in self.bafs.get(o, ''):                 # each area counts its living copies
                    out.append(f'IncrementGlobal("{n}","MYAREA",-1)')
                    # mail that adds up (post_office): several copies may cross before the party comes
                    k = self.number(r, q, [f'IncrementGlobal("{n}","MYAREA",1)'])
                    out.append(f'IncrementGlobal("DSQ{r:02X}{q:02d}_{k}","GLOBAL",1)')
                    out.append(f'SetGlobal("{self.flag(r, q, o, "AL")}","GLOBAL",1)')
                    self.refs[r] += 1
                continue
            new = TRANSFORM.match(ln)
            if new and obj == o and o not in made and obj not in woken and self.comes(r, only, o, f'DS{int(new[2])}', who):
                # he is made here, on the cell he has in the region (dark ground here): the script reads that cell before
                # it moves him. Nobody of that name is left in the room, which notes it only when the party comes
                out.append(f'CreateCreatureImpassableAllowOverlap("{ln.split(chr(34))[3]}",[%d.%d],0)' % self.spot[r, o])
                out += [f'SetGlobal("{self.flag(r, p, o, "AT")}","GLOBAL",2)' for p in sorted(homes[o], key=str)]
                y, p = f'DS{int(new[2])}', self.place(r, *self.spot[r, o])
                out.append(f'SetGlobalTimer("DSV{r:02X}_{y}","GLOBAL",{BACK})')
                self.comers[r][y] = p, self.spot[r, o]
                self.refs[r] += 1
                continue
            if TRANSFORM.match(ln) and o in homes and o not in made and homes[o] != {only} and obj not in woken:
                if only == 'many' and homes[o] & here:
                    self.bad(r, MAIN, 'meets', who, ln)   # the new one is seen on the talk's next page: place by place
                if only in homes[o] or self.roams(r, o):
                    out.append(ln)
                for p in sorted(homes[o] - {only}, key=str):
                    # mail of its own, read before the recall that destroys the old one
                    out.append(f'SetGlobal("DSQ{r:02X}{"M" if p is MAIN else f"{p:02d}"}_{self.number(r, p, [ln])}","GLOBAL",1)')
                    self.refs[r] += 1
                continue
            if o in homes and (o in made or not self.roams(r, o) or ln.endswith(',DestroySelf())')) \
                    and (homes[o] - {MAIN} or here - {MAIN}):
                hs = homes[o]
                if over and over[2] == 'DestroySelf()':
                    if hs == {only}:
                        out.append(ln)
                    elif obj in woken:                    # after its TRANSFORM, in the same mail: a recall comes first
                        for p in sorted(hs, key=str):
                            out.append(ln) if p == only else send(p, ln)
                    else:
                        self.recall[r].add(obj)
                        self.refs[r] += 1
                        if obj == o and f'DSAL{o[2:]}' in self.counts(o):
                            # the order is for every copy (instances repeats it per name): none is left in the places the
                            # party is not in. Before the recall: a new copy's mail, posted after it, notes 1 again
                            out += [f'SetGlobal("{self.flag(r, p, o, "AL")}","GLOBAL",2)' for p in sorted(hs - {only}, key=str)]
                        out.append(f'IncrementGlobal("DSK{r:02X}_{obj}","GLOBAL",1)')
                        remade = only in hs and self.makes(r, only, obj, lines[pos + 1:])
                        if remade:
                            # the list makes a new one here (Ptar's friends): the old one goes at once, out of the counts he
                            # is in (LOCALS: 1, or 0), and this place's script has had its turn, or it would recall the new one
                            for v in self.counts(o):
                                out += [f'ActionOverride("{obj}",GlobalSubGlobal("{v}","MYAREA","{v}","LOCALS"))',
                                        f'ActionOverride("{obj}",SetGlobal("{v}","LOCALS",0))']
                            out += [ln, f'IncrementGlobal("DSK{r:02X}{"M" if only is MAIN else f"{only:02d}"}_{obj}","GLOBAL",1)']
                        elif self.roams(r, o):            # one made beside someone stands where the script runs
                            out.append(ln)
                        # a move box's list ends with the party's leave: this area has no turn left to note it (D2RG44's
                        # doors take the Lord Warrior out). The rooms are not read yet, so who asks is not known
                        if who == f'{self.tag}RG{r:02X}' and (obj, 'AT') in self.watch[r] or \
                                len(who) == 8 and who.startswith(f'{self.tag}RG{r:02X}') and not self.roams(r, o):
                            out += [f'SetGlobal("{self.flag(r, p, obj, "AT")}","GLOBAL",2)'
                                    for p in sorted(hs - {only} if remade else hs, key=str)]
                    continue
                stands = {p for p in hs if o in self.placed[r, p]} or hs
                away = (o not in made or (r, obj) in self.copies) and only not in stands and NEEDS_BOTH.match(over[2] if over else ln)
                walk = WALK_TO.match(over[2]) if over and away else None
                if walk:                                  # on foot: only where both can be
                    to = base(walk[1]) if walk[1] else None
                    both = hs & here if to is None else hs & homes[to] if homes.get(to) and not self.roams(r, to) else hs
                    if to and only == 'many':
                        self.bad(r, MAIN, 'meets', who, ln)                  # place by place, then
                    if both & here:
                        out.append(ln)
                    # an area script's other copies give the order in their own place
                    for p in sorted(both - here, key=str) if to and who != self.areas[r]['script'] else ():
                        send(p, ln)
                    continue
                if away and (o in self.beside or only in hs and who == self.areas[r]['script']):
                    out.append(ln)                        # beside the party, or not found
                    continue
                if away:
                    # the party would watch or meet it there; the area script's copies just don't find it
                    for p in stands | here if len(ctx) == self.whole and who != self.areas[r]['script'] else ():
                        self.bad(r, p, 'meets', who, ln)
                    if only == 'many':
                        self.bad(r, MAIN, 'meets', who, ln)                  # place by place, then
                    continue
                if o == who and only == 'many' and SIDE.match(ln):
                    out.append(ln)                        # his own turn of side holds at once; the mail is for his copies
                jump = re.fullmatch(r'JumpToPoint\((\[\d+\.\d+\])\)', over[2]) if over else None
                if over and who == o and over[2].startswith('MoveToPoint(') and any(self.way(r, p) for p in hs):
                    if only == 'many':
                        self.bad(r, MAIN, 'walks', who, ln)                  # place by place, then
                    elif pts[0] == only:
                        out.append(self.local(r, only, ln))
                    elif pts[0] is MAIN and self.way(r, only):
                        # one action in its queue: a creature killed with another one waiting never finishes dying
                        # (Actor::CheckOnDeath: no death variable)
                        self.leaves[r, only].add(obj)
                        out += [f'SetGlobal("DSW{r:02X}_{obj}","GLOBAL",1)',
                                f'ActionOverride("{obj}",MoveToPoint({self.local(r, only, self.cell(r, self.way(r, only).inside))}))']
                    continue
                if jump and self.game == 'ds2' and o not in made and (r, obj) not in self.copies and hs | here != {only}:
                    # he goes at once, from wherever he is: each of his places makes him global. By mail he stayed behind
                    # when the talk took the party along, and the old mail took him away when it came back (the followers
                    # 166 and 167). Mail is left for a place the party has never been in: nobody finds him there
                    go = f'MoveGlobal("{self.name(r, pts[0])}","{obj}",{self.local(r, pts[0], jump[1])})'
                    out.append(go)
                    self.refs[r] += 1
                    near = o in self.close
                    self.fetched[r] |= {(obj, p) for p in hs}
                    for p in sorted((p for p in hs - {only} if o in self.placed[r, p] and not near), key=str):
                        k = self.number(r, p, [f'Global("DSG{r:02X}_{obj}","GLOBAL",0)', go])
                        out.append(f'SetGlobal("DSQ{r:02X}{"M" if p is MAIN else f"{p:02d}"}_{k}","GLOBAL",1)')
                    continue
                # orders to someone made in this list go where that copy was made
                to = [made.get(o)] if m else [named[obj]] if obj in named else list(dict.fromkeys(fresh[o])) or [made.get(o)]
                for p in to if o in made and (r, obj) not in self.copies else sorted(hs, key=str):
                    if pts and pts[0] != p and over and over[2].startswith('MoveToPoint('):
                        continue                          # no way there on foot, in DS2 either
                    if pts and pts[0] != p and jump:
                        q = pts[0]
                        go = f'MoveGlobal("{self.name(r, q)}","{obj}",{self.local(r, q, jump[1])})'
                        if p == only:
                            out.append(go)
                        else:
                            send(p, go)
                        continue
                    if any(q != p for q in pts):
                        self.bad(r, p, 'crosses', who, ln)
                        for q in pts:
                            self.bad(r, q, 'crosses', who, ln)
                    if p == only:
                        out.append(self.local(r, p, ln))
                    else:
                        send(p, ln)
                continue
            if pts and (set(pts) != {MAIN} or here != {MAIN}):
                p = pts[0]
                if set(pts) == here:
                    ln = self.local(r, only, ln)
                elif len(here) == 1 and obj and not self.roams(r, o):   # someone from another region: if they are there
                    send(p, ln)
                    continue
                elif len(here) == 1 and who in self.bafs and who in homes and SELF_WALK.fullmatch(ln) and (self.way(r, only) or self.way(r, p)):
                    # through a doorway: global, so that he is found from elsewhere if the party leaves before he is there
                    k = self.goes[r, who].setdefault((only, *SELF_WALK.fullmatch(ln).groups()), len(self.goes[r, who]) + 2)
                    door = self.way(r, only).inside if self.way(r, only) else self.way(r, p).outside
                    out += [f'SetGlobal("DSW{r:02X}_{who}","GLOBAL",{k})', 'MakeGlobal()', f'MoveToPoint({self.local(r, only, self.cell(r, door))})']
                    self.refs[r] += 1
                    continue
                elif len(here) == 1 and 'MoveToPoint(' in ln:           # no way there on foot, in DS2 either
                    continue
                elif len(here) == 1 and re.fullmatch(r'JumpToPoint\(\[\d+\.\d+\]\)', ln) and who in self.bafs and who in homes:
                    ln = f'MoveGlobal("{self.name(r, p)}","{who}",{self.local(r, p, ln[12:-1])})'
                elif len(here) == 1 and re.search(r'JumpToPoint\(\[\d+\.\d+\]\)', ln) and over is None and ln.startswith('ActionOverride('):
                    ln = re.sub(r'JumpToPoint\((\[\d+\.\d+\])\)', lambda m: f'LeaveAreaLUA("{self.name(r, p)}","",{self.local(r, p, m[1])},0)', ln)
                elif not all(q is MAIN for q in here | set(pts)):
                    for q in here | set(pts):
                        self.bad(r, q, 'point', who, ln)
            out.append(ln)
        for p, acts in less.items():                       # mail of its own, read before the recall that takes who counts
            out.append(f'SetGlobal("DSQ{r:02X}{"M" if p is MAIN else f"{p:02d}"}_{self.number(r, p, acts)}","GLOBAL",1)')
            self.refs[r] += 1
        # the mail is posted after the last recall of the list: a list runs over several ticks, and what the room's
        # script had already made would be recalled with the old copies
        recalls = [k for k, ln in enumerate(out) if ln and ln.startswith('IncrementGlobal("DSK')]
        at = collections.defaultdict(list)
        # who the list itself takes to a place gets his orders there once he has come: an own mail that waits for him
        taken = [(k, *m) for k, ln in enumerate(out) if ln for m in MOVED.findall(ln)]
        to = lambda a, x: (OVER.match(a) or [0, 0])[1] == x or (VERB.match(a) or [0, 0, 0])[2] == x
        for k, a, x, _, _ in taken:
            if self.game == 'ds2' and only is not MAIN and base(x) in self.placed[r, MAIN]:
                self.fetched[r].add((x, MAIN))
            if only != 'many' and a == self.name(r, only) and base(x) not in made and homes.get(base(x), {only}) != {only}:
                for j in range(k):                        # orders before he is here
                    if out[j] and to(out[j], x) and 'DestroySelf' not in out[j] and not TRANSFORM.match(out[j]):
                        at[k].append(out[j])
                        out[j] = None
            if x in called:
                # a room the party has not seen yet is not loaded, and the move finds nobody: then he is made here, and
                # the one in the room goes when the party gets there
                x0, y0 = called.pop(x)
                he = next(a for a in self.areas[r]['actors'] if f'DS{a["oid"]}' == x)
                self.recall[r].add(x)
                self.refs[r] += 1
                acts = [f'Global("DSG{r:02X}_{x}","GLOBAL",0)', f'SetGlobal("DSG{r:02X}_{x}","GLOBAL",1)',
                        f'IncrementGlobal("DSK{r:02X}_{x}","GLOBAL",1)', f'IncrementGlobal("DSK{r:02X}M_{x}","GLOBAL",1)',
                        f'CreateCreature("{he["cre"]}",[{x0}.{y0}],0)', f'ActionOverride("{x}",MakeGlobal())']
                if he.get('dialog'):
                    acts.append(f'ActionOverride("{x}",SetDialog("{he["dialog"]}"))')
                acts += [a for a in out[k + 1:] if a and to(a, x) and 'DestroySelf' not in a]
                # not behind the list's Continue(): it goes on only as the last action, and the pass would end here
                last = max(j for j, a in enumerate(out) if a != 'Continue()')
                at[last].append(f'SetGlobal("DSQ{r:02X}M_{self.number(r, MAIN, acts)}","GLOBAL",1)')
        either = self.arm(r, who, here, made, out, post, first, recalls, at, taken)
        for q, x in dict.fromkeys((q, x) for _, a, x, _, _ in taken for q in post if a == self.name(r, q)):
            his = [a for a in post[q] if to(a, x)]
            if any(map(WALKS.match, his)):                # and his arrival behind his walk (arm)
                his += [a for a in post[q] if (ARMED.match(a) or [0, 0])[1] == base(x)[2:]]
            if his:
                post[q] = [a for a in post[q] if a not in his]
                if self.leveled(r):
                    his = self.once(r, q, x, his, out, at, next(k for k, a, y, _, _ in taken if (a, y) == (self.name(r, q), x)), to)
                if not his:
                    continue
                k = self.number(r, q, [f'InMyArea("{x}")'] + his)
                at[max([first[q]] + recalls)].append(f'SetGlobal("DSQ{r:02X}{"M" if q is MAIN else f"{q:02d}"}_{k}","GLOBAL",1)')
        for p, acts in post.items():
            if not acts:
                continue
            if init:                                      # the region's init makes the room's creatures anew
                acts = [f'ActionOverride("DS{n}",DestroySelf())' for n in
                        dict.fromkeys(int(x[0]) for a in acts for x in CREATED.findall(a))] + acts
            there = [f'SetGlobal("{self.flag(r, p, f"DS{n}", what)}","GLOBAL",1)' for n in  # from now on, for who asks
                     dict.fromkeys(int(x[0]) for a in acts for x in CREATED.findall(a))
                     for what in (('AT', 'AL') if f'DSAL{n}' in self.counts(f'DS{n}') else ('AT',))]
            q = f'DSQ{r:02X}{"M" if p is MAIN else f"{p:02d}"}_{self.number(r, p, acts)}'
            for o, handler in either.get(p, ()):
                self.pending_walks[o].add((handler, self.name(r, p), q))
            at[max([first[p]] + recalls)] += there + [f'SetGlobal("{q}","GLOBAL",1)']
        out = [x for k, ln in enumerate(out) for x in ([ln] if ln else []) + at[k]]
        if out != lines:
            # the area the party leaves may stop at once: what the list notes in globals comes before the travel
            go = next((k for k, ln in enumerate(out) if ln.startswith('ActionOverride(Player1,LeaveAreaLUA(')), None)
            if go is not None:
                note = [ln for ln in out[go:] if re.match(r'(Set|Increment)Global\(', ln)]
                # and a creature that goes back to its still object does so while the party is there, which waits for it:
                # later nobody of that name is near, and its queue would run only on the next visit, after the mail
                back = [(ln, m[1]) for ln, m in ((ln, TRANSFORM.match(ln)) for ln in out) if m and f'DS{m[2]}' in self.still]
                ends = {f'ActionOverride("{n}",DestroySelf())' for _, n in back}
                note += [ln for ln in out[go:] if ln in {b for b, _ in back}] + [ln for ln in out[go:] if ln in ends]
                note += ['SmallWait(3)'] if back else []
                out[go:] = note + [ln for ln in out[go:] if ln not in note]
            if len(climb) == 1:
                # orders to who stays behind reach nobody once the party has gone: first they, then the climb
                gone = [ln for ln in out if LEAVE.search(ln)]
                stay = [ln for ln in out if ln not in gone]
                out = stay + ['SmallWait(3)'] * any(ln.startswith('ActionOverride("') for ln in stay) + gone
        return out

    def once(self, r, q, x, his, out, at, move, to):
        """HIS: the orders that the list mails to place q for x, whom its line MOVE takes there. The party's place may be x's
        home too, and the list gives them here as well. All but his count (COUNT_OFF) may run twice; with it D1RG1E's
        ambassador was counted off here and there. Behind the move only the mail counts. Before it the order is his, if he
        is here (he takes it along: the move comes before his turn), and is mailed only if he was last seen at q: the mail
        gets the value of that note, and 1 posts it. Returns the orders for the mail."""
        for j, ln in enumerate(out):
            if ln and ln in his and COUNT_OFF.match(ln) and to(ln, x):
                if j < move:
                    his = [a for a in his if a != ln]
                    k = self.number(r, q, [f'InMyArea("{x}")', ln])
                    mail = f'DSQ{r:02X}{"M" if q is MAIN else f"{q:02d}"}_{k}'
                    self.watch[r].add((x, 'AT'))
                    at[j] += [f'SetGlobal("{mail}","GLOBAL",0)', f'AddGlobals("{mail}","{self.flag(r, q, x, "AT")}")']
                    self.refs[r] += 1
                else:
                    out[j] = None
        return his

    def arm(self, r, who, here, made, out, post, first, recalls, at, taken):
        """A walk that goes by mail takes along what tells his handler to wait for its end (TN<oid>): set in the list, the
        handler found him with no orders and noted him as arrived before his first step (Nortemus, DS2 object 64). Until
        the mail is read no handler of his is on. Return the uncertain cases for wait_for_walk instead."""
        either = collections.defaultdict(list)
        for o in dict.fromkeys(f'DS{m[1]}' for m in map(ARMED.fullmatch, filter(None, out)) if m):
            walks = lambda acts: any(m and base(m[1]) == o for m in map(WALKS.match, filter(None, acts)))
            to = [p for p in post if walks(post[p])]
            if len(to) != 1 or base(who) == o or walks(out):
                continue
            p, = to
            sets = [k for k, ln in enumerate(out) if ln and (ARMED.fullmatch(ln) or [0, 0])[1] == o[2:]]
            last = out[sets[-1]]
            handler = ARMED.fullmatch(last)[2]
            if handler == '0':
                continue
            if not (o in made and made[o] == p or any(base(x) == o and a == self.name(r, p) for _, a, x, _, _ in taken)
                    or self.homes[r].get(o, set()).isdisjoint(here)):
                either[p].append((o, handler))
                continue
            for k in sets:
                out[k] = None
            post[p].append(last)
            at[max([first[p]] + recalls)].append(f'SetGlobal("TN{o[2:]}","GLOBAL",0)')      # before the mail is posted
        return either

    def wait_for_walk(self, o, text):
        """Only the walker in the destination area has a walk to wait for. Elsewhere the point is
        unreachable and NOORDERS must still run at once. Apply after all senders have numbered their mail."""
        guards = collections.defaultdict(list)
        for handler, area, flag in sorted(self.pending_walks[o]):
            guards[handler].append(f'  OR(2)\n  !AreaCheck("{area}")\n  Global("{flag}","GLOBAL",0)\n')
        for handler, tests in guards.items():
            start = f'  Global("TN{o[2:]}","GLOBAL",{handler})\n  ActionListEmpty()\n'
            text = text.replace(start, start + ''.join(tests))
        return text

    def opening(self, r, script, i):
        """Does the move box that runs `script` lie in an opening from the region area to part i (submaps.Link: it holds
        the cell the way back leads to)?"""
        if self.game != 'ds1' or i is MAIN:
            return False
        crop = self.areas[r]['crop']
        for link in submaps.PARTS[r][i].links:
            x, y = ((v - crop[k] // 16) * CELL + CELL // 2 for k, v in enumerate(link.to_region))
            for box in self.areas[r]['regions']:
                xs, ys = zip(*box['poly'])
                if box.get('script') == script and min(xs) <= x < max(xs) and min(ys) <= y < max(ys):
                    return True
        return False

    def comes(self, r, only, x, y, who):
        """X of a room becomes y (a TRANSFORM) and script `who`, run in the region area, then takes y to a point of that
        area: Ptar, whose friend is attacked outside (GPL 29@0x02f2). A y made in the room by mail would not be there to
        be taken along."""
        homes = self.homes[r].get(x)                      # never homes[x]: that would give x a place in name only
        return only is MAIN and y in self.mobile and homes and MAIN not in homes and (r, x) in self.spot \
            and any(a == self.name(r, MAIN) and n == y for a, n, _, _ in MOVED.findall(self.bafs.get(who) or self.dlgs.get(who, '')))

    def flag(self, r, p, name, what):
        """The global in which place p's area script keeps a state of creature `name` for the other places."""
        box = ''
        if what[0] == '[':
            # Readers are emitted before the complete set of boxes is known.
            numbers = self.box_numbers[r, name]
            box = f'_{numbers.setdefault(what, len(numbers))}'
        return f'DS{what if not box else "IN"}{r:02X}{"M" if p is MAIN else f"{p:02d}"}_{name}{box}'

    def state(self, r, p, name, what, yes):
        """Is `name` there (AT: alive in the area, AC: active, S<n>: in state n, else in that box)? Before the first
        visit: as placed, in no state."""
        self.watch[r].add((name, what))
        self.refs[r] += 1
        now = what[0] != 'S' and base(name) in self.placed[r, p]
        if now and what[0] == '[':
            v, (x, y) = [int(k) for k in BOX.search(what).groups()], self.spot[r, base(name)]
            now = v[0] <= x < v[2] and v[1] <= y < v[3]
        return ('' if yes != now else '!') + f'Global("{self.flag(r, p, name, what)}","GLOBAL",{2 if now else 1})'

    def apart(self, cls, ctx):
        """`X is not near Y` (NextTriggerObject(X), !Range(Y)) also holds where X stands in another room of the region.
        GemRB takes a trigger whose NextTriggerObject finds nobody for false, `!` or not: without a term of its own
        neither the test nor its opposite held, and a cut script waited for ever (D2RG36's init: DS7, DS5; DS1:
        Teaquetzl's alarm, DS283, DS285, and Tynan's heart on the centre circle of D1RG2D, DS225;
        a guide of D1RG1E left on the other level)."""
        out, k = [], 0
        while k < len(cls):
            cl = list(cls[k])
            if cl[0].startswith('NextTriggerObject(') and len(cl) == 1 and '\n' not in cl[0] and k + 1 < len(cls) \
                    and len(cls[k + 1]) == 1 and cls[k + 1][0].startswith('!'):
                k += 1
                cl = [cl[0] + '\n' + cls[k][0]]
            k += 1
            for t in list(cl):
                m = re.match(r'NextTriggerObject\("(\w+)"\)\n!', t)
                if m and any(self.homes[r].get(base(m[1]), set()) - {p} for r, p in ctx if r in {q for q, _ in self.opened}):
                    cl.append(f'!InMyArea("{m[1]}") ')
            out.append(cl)
        return out

    def triggers(self, lines, ctx, who, idle=False):
        """One condition for the places ctx. idle: its block has nothing to do and no Continue(), so it only holds back
        the blocks after it. It gets no apart(): the party may stay in the other room (1D's terrace, the guard DS281)."""
        rs = {c[0] for c in ctx} & {r for r, _ in self.opened}
        if not rs:
            return lines
        todo = []
        for cl in clauses(lines) if idle else self.apart(clauses(lines), ctx):
            ways = [[]]                                    # AND of these ORs
            for t in cl:
                if t.startswith('!InMyArea(') and t.endswith(' '):         # apart()'s own: this area, not the region
                    ways = [w + [t.strip()] for w in ways]
                    continue
                n = re.match(r'(!?)(\w+)\("(\w+)"', t)
                more = [[t]]
                box, there, left = PILE.match(t), IN_AREA.match(t), COPIES.match(t)
                if there and int(there[2], 16) in rs:
                    # "in this region": in any of the places the script runs in
                    r = int(there[2], 16)
                    got = [f'{there[1]}AreaCheckObject("{self.name(*c)}",{there[3]}' for c in sorted(ctx, key=str) if c[0] == r]
                    more = [[g] for g in got] if there[1] else [got]
                elif left:
                    # who asks is in his own area's count: any copy in another place is another one.
                    asked = {r for r, p in ctx if r in rs and self.elsewhere(r, p, f'DS{left[2]}')}
                    if asked:
                        for r in asked:
                            self.watch[r].add((f'DS{left[2]}', 'AL'))
                            self.refs[r] += 1
                        other = f'{left[1]}GlobalGT("DSAO{left[2]}","MYAREA",0)'
                        more = [[t], [other]] if left[1] else [[t, other]]
                elif box and len(ctx) == 1 and all(box[1] in self.homes[r] and p not in self.homes[r][box[1]] for r, p in ctx):
                    more = [['False()']]                   # a pile is emptied where it lies: no pickup is seen from here
                elif self.game == 'ds1' and n and n[2] == 'Dead':
                    pass                                   # no state of the area: the global SPRITE_IS_DEAD<name>
                elif n and n[2] not in AWAY_FALSE and 'Global' not in n[2]:   # a variable may be named like a pile
                    o = base(n[3])
                    for r in (q for q in rs if not self.roams(q, o)):
                        hs, here = self.homes[r].get(o, set()), {c[1] for c in ctx if c[0] == r}
                        if hs == here or not (hs - {MAIN} or hs and here - {MAIN}):
                            continue
                        m = STATE.match(t)
                        box = BOX.search(t) if n[2] == 'Exists' else None
                        # it runs in another region too, with open rooms or without: place by place
                        if len({q for q, _ in ctx}) > 1 or not m and not box:
                            for p in hs | here if len(rs) == 1 else hs:
                                if p is not MAIN:
                                    self.bad(r, p, 'state', who, t)
                            continue
                        bit = m[4] if m and n[2] == 'StateCheck' and m[4] != '2048' else None   # 2048: dead
                        yes = (n[2] == 'StateCheck' and not bit) == bool(n[1])
                        what = box[0] if box else 'S' + bit if bit else 'AC' if n[2] == 'IsActive' else 'AT'
                        got = [self.state(r, p, n[3], what, yes) for p in sorted(hs, key=str)]
                        more = [got] if yes else [[g] for g in got]
                ways = [w + g for w in ways for g in more]
            todo += ways
        out = []
        for new in todo:
            boxed = [t for t in new if BOX.search(t)]
            if not boxed:
                if any(POINT.search(t) for t in new):
                    for r, p in ctx:
                        self.bad(r, p, 'point', who, ' | '.join(new))
                out.append(new)
                continue
            places = sorted(ctx, key=str)
            if all(p is MAIN for _, p in places):
                out.append(new)
                continue
            same = collections.defaultdict(list)          # (terms, or None: always true) -> places
            for r, p in places:
                terms = self.boxes(r, p, new)
                same[None if terms is None else tuple(terms)].append((r, p))
            if len(places) == 1:
                k, = same
                out.append(['True()'] if k is None else list(k) or ['False()'])
                continue
            for k, ps in same.items():
                if k is None:
                    continue
                if not k and None not in same and len(same) == 1:
                    out.append(['False()'])
                    continue
                for r, p in ps:
                    out.append([f'!AreaCheckObject("{self.name(r, p)}",Player1)'] + list(k))
        return unclause(out)

    def boxes(self, r, p, terms):
        """An OR's terms with its boxes in place p's coordinates; None: always true there."""
        if p is MAIN:
            return terms
        at, size = self.frame(r, p)
        out = []
        for t in terms:
            m = BOX.search(t)
            if not m:
                out.append(t)
                continue
            v = [int(m[k + 1]) - at[k % 2] for k in range(4)]
            no = t.startswith('!')
            if v[0] >= size[0] or v[1] >= size[1] or v[2] <= 0 or v[3] <= 0:
                if no:
                    return None
                continue
            if v[0] <= 0 and v[1] <= 0 and v[2] >= size[0] and v[3] >= size[1] and '"DS' not in t:
                if not no:
                    return None
                continue
            out.append(rebase(t, at, size))
        return out

    def script(self, text, ctx, who, init=()):
        """A BAF text for the places ctx. init: the region whose init blocks (region area only) it holds."""
        out = []
        for b in self.blocks(text):
            m = re.match(r'(?s)IF\n(.*?)\nTHEN\n(.*?)\nEND(.*)', b)
            if not m:
                out.append(b)
                continue
            is_init = f'AreaCheckObject("{self.tag}RG' in m[1] and who.startswith(self.tag + 'RG') and len(who) == 6

            if who.startswith(self.tag + 'RG') and len(who) == 6 and self.door_elsewhere(m[1], m[2], ctx):
                continue                                   # its door's own place has the block

            own = [x.strip() for x in m[1].split('\n') if x.strip() and not x.strip().startswith('//')]

            # Wyrmias moves from the mayor's house to the well. Both area scripts
            # run cell_blocks, so measure him locally and never mail a stale value.
            # His LOCALS travel with him, unlike the receiving area's last reading.
            if self.game == 'ds1' and who == 'D1RG03' and 'ActionOverride("DS32",SetGlobal("DSCM' in m[2]:
                (_, place), = ctx
                cell = self.local(3, place, '\n  '.join(own[1:]))
                changed = own[0].replace('DSC32', 'DSCM').replace('"MYAREA"', '"LOCALS"')
                tests = f'InMyArea("DS32")\n  {cell}\n  NextTriggerObject("DS32")\n  {changed}'
                out.append(f'IF\n  {tests}\nTHEN\n{m[2]}\nEND{m[3]}')
                continue

            idle = not re.sub(r'(?m)^  RESPONSE #\d+$', '', m[2]).strip()

            def work(ps):
                self.beside, self.close = self.near(own), self.near(own, False)
                trig = self.triggers(own, ps, who, idle)
                acts = []
                for part in re.split(r'(?m)^(  RESPONSE #\d+\n)', m[2] + '\n'):
                    if part.startswith('  RESPONSE') or not part.strip():
                        acts.append(part)
                    else:
                        lines = self.actions([x.strip() for x in part.split('\n') if x.strip()], ps, who, init and is_init)
                        acts.append(''.join(f'    {x}\n' for x in lines))
                return trig, acts
            for ps, (trig, acts) in self.each(work, ctx):
                # a False() the rewriting added: never here. One the block came with stays: its conditions do the work
                # (bafbuild.mirror_blocks), so its guard goes before them
                if clauses(trig).count(['False()']) <= clauses(own).count(['False()']):
                    guard = self.guard(ps, 'Myself')
                    tests = ''.join(f'  {t}\n' for t in (guard + trig if 'False()' in own else trig + guard))
                    for n in dict.fromkeys(self.crossed[x.strip()] for a in acts for x in a.split('\n') if x.strip() in self.crossed):
                        # first he leaves the near counts here: 2, neither in nor out, until he is there (post_office)
                        out += [self.uncount(n, v, 2, tests) for v in self.counts(n) if v.startswith('DSRG')]
                    out.append('IF\n' + tests + 'THEN\n' + ''.join(acts) + 'END' + m[3])
        return ''.join(out)

    @staticmethod
    def uncount(name, v, to, tests):
        """A block that takes creature `name` off the area's count v he is in, and notes that on him at once (a
        trigger does it: an order to him could wait, and his own script would run before it)."""
        return (f'IF\n{tests}  NextTriggerObject("{name}")\n  Global("{v}","LOCALS",1)\n  NextTriggerObject("{name}")\n'
                f'  TriggerSetGlobal("LOCALS{v}",{to})\nTHEN\n  RESPONSE #100\n    IncrementGlobal("{v}","MYAREA",-1)\n'
                f'    Continue()\nEND\n\n')

    def door_elsewhere(self, tests, acts, ctx):
        """Is this block of an area script about a door of another place (it tests its OpenState and orders it)?"""
        doors = set(OPEN_STATE.findall(tests))
        return len(ctx) == 1 and any(self.homes[r].get(d) and p not in self.homes[r][d] and f'Door("{d}")' in acts
                                     for d in doors for r, p in ctx)

    def dialog(self, name):
        ctx = self.ctx[name]
        split = lambda body: [x.strip() for x in body.split('\n') if x.strip()]
        tilde = lambda old, lines: f'~{old}~' if split(old) == lines else '~' + ''.join(f'\n      {x}' for x in lines) + '\n    ~'

        places = frozenset(ctx)
        climb_areas = {self.name(r, p) for r, _ in places
                       if self.game == 'ds1' and r in (0x1E, 0x28) for p in (MAIN, 0)}

        def once(key, work):
            """work(), or what it gave before. Dialogs hold the same few options over and over (DS2: up to tens of
            thousands in one, and siblings share theirs), and what one leaves behind it leaves once, but for the count of
            references. Another dialog's counts too unless it noted a problem, which names its dialog.
            Later box registrations leave the cached flag names valid."""
            for k in (key, (name, key)):
                if k in self.done:
                    self.refs.update(self.done[k][1])
                    return self.done[k][0]
            before, noted = self.refs.copy(), self.noted
            got = work()
            self.done[key if self.noted == noted else (name, key)] = got, self.refs - before
            return got

        def state(m):                                      # which state the talk starts in
            def work():
                """A state cannot be written once per place as an option is: its tests ask for the place themselves. Each
                clause that some places do not have reads `in one of those, or ..`."""
                got = self.each(lambda ps: self.triggers(split(m[1]), ps, name), ctx)
                if len(got) == 1:
                    return tilde(m[1], got[0][1])
                ways, out = [(ps, clauses(lines)) for ps, lines in got], []
                for cl in dict.fromkeys(tuple(c) for _, cls in ways for c in cls if c != ['True()']):
                    rest = sorted((p for ps, cls in ways if list(cl) not in cls for p in ps), key=str)
                    out.append([f'AreaCheckObject("{self.name(*p)}",Player1)' for p in rest] + list(cl))
                return tilde(m[1], unclause(out))
            return f'IF {once((places, m[1]), work)} THEN BEGIN'

        def rewrite(m, cleared):
            """each() of an option's tests and actions -> [(its tests, its DO part)]."""
            old = split(m[1]), split(m[3] or '')
            self.beside, self.close = self.near(old[0]), self.near(old[0], False)
            out = []
            for ps, (trig, acts) in self.each(lambda ps: (self.triggers(old[0], ps, name), self.actions(old[1], ps, name)), ctx):
                # Stop EndDialog's return pan before ChangeMap centres the new level.
                # Match the trip, not the dialog name: once() shares options between
                # the two cliff dialogs. Leave trips from other regions alone.
                if climb_areas:
                    for i, act in enumerate(acts):
                        trip = LEAVE.search(act) if act.startswith('ActionOverride(Player1,') else None
                        if trip and trip[1] in climb_areas:
                            acts = acts[:i] + ['MoveViewObject(Player1,0)'] + acts[i:]
                            break
                if 'False()' not in unclause([c for c in clauses(trig) if len(c) == 1]):
                    # A clear or the switch back from narration adds a portrait break
                    # before queued actions. Mailing them can leave only instant writes
                    # (S3131025 s2). Keep their timing from before the portrait change.
                    if acts and dsrc.BREAK in acts and dsrc.portrait_of(acts[0]) is not None:
                        i = acts.index(dsrc.BREAK)
                        if (cleared or dsrc.portrait_of(acts[0]) == 0) and all(
                                dsrc.is_name_action(a) for a in acts[1:i]) and dsrc.immediate(acts[i+1:]):
                            acts = acts[:i] + acts[i+1:]
                    out.append((tilde(m[1], trig + self.guard(ps, 'Player1')), f'DO {tilde(m[3], acts)} ' if acts and m[3] else ''))
            return out

        text = re.sub(r'(?m)^IF ~([^~]*)~ THEN BEGIN', state, self.dlgs[name])
        # A page reached by CLEAR_PIC can switch back even to the same speaker.
        cleared_pages = set(re.findall(r'DO ~[^~]*DSPIC000[^~]*~ GOTO (\w+)', text)) if 'DSPIC000' in text else set()

        def option(m):
            cleared = False
            if cleared_pages and m[3] and 'DSPIC' in m[3] and dsrc.BREAK in m[3]:
                start = text.rfind(' THEN BEGIN ', 0, m.start()) + len(' THEN BEGIN ')
                cleared = text[start:text.index('\n', start)].strip() in cleared_pages
            ways = once((places, m[1], m[3], cleared), lambda: rewrite(m, cleared))
            return '\n'.join(f'  IF {t} THEN {m[2]}{do}{m[4]}' for t, do in ways)
        text = re.sub(r'(?m)^  IF ~([^~]*)~ THEN ((?:REPLY @\d+ )?)(?:DO ~([^~]*)~ )?((?:EXIT|GOTO|EXTERN).*)$', option, text)
        if self.game == 'ds1' and 'JumpToObject("DS32")' in text:
            text = self.genie_departure(text)
        return text

    def genie_departure(self, text):
        """GPL 73@09b0, then GPL 82. Both pages run their orders on dialog close.
        Keep the jump (it works at the well), and let the same pull as at the
        village exits reach the house before dispatching the chosen trip."""
        pages = set(re.findall(r'JumpToObject\("DS32"\)\)\s*~ GOTO (\w+)', text))

        def defer(m):
            self.pull[3].add('DS32')
            key = self.genie_trips.setdefault(m[0], len(self.genie_trips) + 1)
            return ('      SetGlobal("DSJ03_DS32","GLOBAL",1)\n'
                    f'      SetGlobal("DSGENIETRIP","GLOBAL",{key})\n')

        def page(m):
            if m[1] not in pages:
                return m[0]
            return re.sub(r'(?m)^(?:      ActionOverride\(Player\d,LeaveAreaLUA\(.*\)\)\n){6}', defer, m[0])

        return re.sub(r'(?ms)^IF ~~ THEN BEGIN (\w+)\n.*?^END$', page, text)

    def post_office(self, r, p):
        """The blocks place p's area script starts with: recalls, mail, presence."""
        tag, out = ('M' if p is MAIN else f'{p:02d}'), []
        block = lambda trig, acts: out.append('IF\n' + ''.join(f'  {t}\n' for t in trig) + 'THEN\n  RESPONSE #100\n'
                                              + ''.join(f'    {a}\n' for a in acts) + '    Continue()\nEND\n\n')
        if (self.game, r, p) == ('ds2', 1, 2):
            # GPL 30@057c. The transform runs here on arrival. Only the live
            # Dariya can take the greeting, once, after the party has crossed.
            here = ['AreaCheckObject("D20102",Player1)', 'InMyArea("DS81")', '!StateCheck("DS81",2048)']
            block(['GlobalGT("DSDARIYALOS","GLOBAL",0)', *here, 'ObjectActionListEmpty("DS81")'],
                  ['SetGlobal("TL81","GLOBAL",0)', 'AddGlobals("TL81","DSDARIYALOS")',
                   'SetGlobal("DSDARIYALOS","GLOBAL",0)'])
            block(['GlobalGT("DSDARIYA","GLOBAL",0)', *here],
                  ['AddGlobals("DSDARIYALOS","DSDARIYA")', 'SetGlobal("DSDARIYA","GLOBAL",0)',
                   'ActionOverride("DS81",StartDialogNoSet(Player1))'])
        mine = lambda n: p in self.homes[r].get(base(n), ())
        if r == 3 and self.genie_trips:
            # Start the pause on arrival. An unloaded area's queue cannot finish a trip.
            ready = ['Global("DSJ03_DS32","GLOBAL",0)', 'InMyArea(Player1)']
            block(ready + ['GlobalGT("DSGENIETRIP","GLOBAL",0)', 'Global("DSGENIETIME","GLOBAL",0)'],
                  ['SetGlobalTimer("DSGENIETIME","GLOBAL",2)'])
            for orders, key in self.genie_trips.items():
                block(ready + [f'Global("DSGENIETRIP","GLOBAL",{key})', 'GlobalTimerExpired("DSGENIETIME","GLOBAL")'],
                      ['SetGlobal("DSGENIETRIP","GLOBAL",0)', 'SetGlobal("DSGENIETIME","GLOBAL",0)']
                      + [line.strip() for line in orders.splitlines()])
        gone = {n for n in self.recall[r] if mine(n)}
        mail = self.mail.get((r, p), {}).items()
        early = lambda acts: (len(acts) == 1 and TRANSFORM.match(acts[0])
                              or self.game == 'ds1' and all(COUNT_OFF.match(a) for a in acts))
        for acts, k in mail:
            q = f'DSQ{r:02X}{tag}_{k}'
            if q in self.aged:
                # removed since it was posted: made first, then counted off and removed. Without the orders to who is
                # removed: an Attack in his queue came before the removal, and he stayed
                here = [a for a in acts[:1] if a.startswith(('InMyArea(', 'Global("DSG'))]
                todo = [a for a in acts[len(here):] if (OVER.match(a) or [0, 0])[1] not in self.aged[q] or 'DestroySelf()' in a]
                block([f'GlobalGT("{q}","GLOBAL",1)'] + here, [f'SetGlobal("{q}","GLOBAL",0)', *todo])
        for acts, k in mail:
            if early(acts):
                # X becomes Y: while X still stands; or who is recalled counts himself off first
                block([f'Global("DSQ{r:02X}{tag}_{k}","GLOBAL",1)'], [f'SetGlobal("DSQ{r:02X}{tag}_{k}","GLOBAL",0)', *acts])
        for n in sorted(gone):
            k, seen = f'DSK{r:02X}_{n}', f'DSK{r:02X}{tag}_{n}'
            out += [self.uncount(n, v, 0, f'  GlobalsGT("{k}","{seen}")\n') for v in self.counts(n)]    # no Die() pass
            pending = f'GlobalsGT("{k}","{seen}")'
            if self.game == 'ds2' and (r, p, n) == (0x3a, 7, 'DS254'):
                # GPL 96@0390 removes the group cloned at 0f99..0fd1.
                # One name lookup reaches one worker. Keep new arrivals
                # waiting on the recall until the last old copy is gone.
                block([pending, 'Exists("DS254")'], ['ActionOverride("DS254",DestroySelf())'])
                block([pending, '!Exists("DS254")'], [f'IncrementGlobal("{seen}","GLOBAL",1)'])
                continue
            remove = [f'ActionOverride("{n}",DestroySelf())']
            if (self.game, r, n) == ('ds2', 0x45, 'DS556'):
                # GPL 327@0239/0245 recalls both 556 and 565, so every original
                # name goes, whatever GPL 324 stamped. GPL 325 makes four more
                # with the first of GPL 326's six names.
                from translate import instances
                remove = instances._peel(556, 5)
                remove.extend(f'ActionOverride("DS556_{i}",DestroySelf())' for i in range(2, 7))
            block([pending], [f'IncrementGlobal("{seen}","GLOBAL",1)', *remove])
        for acts, k in mail:
            if early(acts):
                continue
            here = [a for a in acts[:1] if a.startswith(('InMyArea(', 'Global("DSG'))]   # who the mail waits for, or is not here
            acts = acts[len(here):]
            q = f'DSQ{r:02X}{tag}_{k}'
            if len(acts) == 1 and acts[0].startswith('IncrementGlobal('):    # a count: as often as it was posted
                block([f'GlobalGT("{q}","GLOBAL",0)'], [f'IncrementGlobal("{q}","GLOBAL",-1)', *acts])
                continue
            wait = sorted({f'DS{int(m[0])}' for a in acts for m in CREATED.findall(a)} & gone)
            ready = [f'Global("{q}","GLOBAL",1)'] + here + [f'!GlobalsGT("DSK{r:02X}_{n}","DSK{r:02X}{tag}_{n}")' for n in wait]
            if q in self.snapshots:
                if here and here[0].startswith('Global("DSG') and len(self.snapshots[q]) == 1:
                    # Calling someone out of an unvisited room (e.g. Asim, GPL 63).
                    # The call itself sets DSG and advances the recall counts. Check
                    # the snapshot once, before those actions invalidate both guards.
                    (recall, saved), = self.snapshots[q].values()
                    block(ready + [f'!GlobalsGT("{recall}","{saved}")'],
                          [f'SetGlobal("{q}","GLOBAL",0)', *acts])
                    block(ready, [f'SetGlobal("{q}","GLOBAL",0)'])
                    continue
                # One letter can make several kinds of creature. Keep the order, but skip the
                # creations and orders for just the kinds recalled since it was sent.
                def guard(a):
                    made, verb = CREATED.match(a), VERB.match(a)
                    n = f'DS{int(made[1])}' if made else base(verb[2]) if verb else None
                    return self.snapshots[q].get(n)

                for pair, group in itertools.groupby(acts, guard):
                    check = [f'!GlobalsGT("{pair[0]}","{pair[1]}")'] if pair else []
                    block(ready + check, list(group))
                block(ready, [f'SetGlobal("{q}","GLOBAL",0)'])
            else:
                if self.game == 'ds2' and r == 0x3a and 'ForceAIScript("DS285","DS254",2)' in acts:
                    # Remember which GPL 96 removals predate this serving shift.
                    acts = ['SetGlobal("DSSoupStart","GLOBAL",0)', 'AddGlobals("DSSoupStart","DSK3A_DS285")', *acts]
                block(ready, [f'SetGlobal("{q}","GLOBAL",0)', *acts])
        for n in sorted(self.crossers[r, p]):              # come from the other side: near nobody yet (script)
            for v in self.counts(n):
                if v.startswith('DSRG'):
                    out.append(f'IF\n  NextTriggerObject("{n}")\n  Global("{v}","LOCALS",2)\n  NextTriggerObject("{n}")\n'
                               f'  TriggerSetGlobal("LOCALS{v}",0)\n  False()\nTHEN\n  RESPONSE #100\n    NoAction()\nEND\n\n')
        for n in sorted(self.leaves[r, p]):
            way, q = self.way(r, p), f'DSW{r:02X}_{n}'
            x, y = (int(v) for v in self.local(r, p, self.cell(r, way.inside))[1:-1].split('.'))
            block([f'Global("{q}","GLOBAL",1)', f'Exists("{n}"[{x - 72}.{y - 72}.{x + 72}.{y + 72}])', f'!StateCheck("{n}",2048)'],
                  [f'SetGlobal("{q}","GLOBAL",0)', f'MoveGlobal("{self.name(r, MAIN)}","{n}",{self.cell(r, way.outside)})'])
        for n, (src, x, y), k in sorted(((n, w, k) for (q, n), ws in self.goes.items() if q == r for w, k in ws.items()), key=str):
            q, to = f'DSW{r:02X}_{n}', self.place(r, x, y)
            if to is MAIN:                                # out of the doorway, then on along the street, past who stands in the way
                # (the Visionary: the guard at the gate). Only there: in a house it could push the party onto the exit
                then, at = k + 100, self.cell(r, self.way(r, src).outside)
                if p is MAIN:
                    block([f'Global("{q}","GLOBAL",{then})', f'InMyArea("{n}")'],
                          [f'SetGlobal("{q}","GLOBAL",0)', f'ChangeStat("{n}",{IE_NPCBUMP},1,FALSE)', f'ActionOverride("{n}",MoveToPoint([{x}.{y}]))'])
            else:
                then, at = 0, self.local(r, to, f'[{x}.{y}]')
            there = [f'!InMyArea("{n}")']
            if p == src:
                door = self.way(r, src).inside if self.way(r, src) else self.way(r, to).outside
                a, b = (int(v) for v in self.local(r, p, self.cell(r, door))[1:-1].split('.'))
                there = [f'Exists("{n}"[{a - 72}.{b - 72}.{a + 72}.{b + 72}])', f'!StateCheck("{n}",2048)']
            block([f'Global("{q}","GLOBAL",{k})'] + there, [f'SetGlobal("{q}","GLOBAL",{then})', f'MoveGlobal("{self.name(r, to)}","{n}",{at})'])
        for n in sorted(self.pull[r]):
            q = f'DSJ{r:02X}_{n}'
            block([f'Global("{q}","GLOBAL",1)', f'InMyArea("{n}")'], [f'SetGlobal("{q}","GLOBAL",0)'])     # jumped already
            for h in sorted(self.homes[r][n] - {p}, key=str):
                if n in self.placed[r, h]:                # where it was placed; elsewhere it only passes through
                    to = self.local(r, h, '[%d.%d]' % self.spot[r, n])
                    tests = [f'Global("{q}","GLOBAL",1)', self.state(r, h, n, 'AT', True)]
                    out.append(submaps.clear_for_travel(tests))
                    block(tests, [f'SetGlobal("{q}","GLOBAL",0)'] + [
                        f'ActionOverride(Player{k},LeaveAreaLUA("{self.name(r, h)}","",{to},0))' for k in range(1, 7)])
            block([f'Global("{q}","GLOBAL",1)'], [f'SetGlobal("{q}","GLOBAL",0)'])
        # made here to be taken along (comes), but the script's other branch left him on his cell: on to his room
        for n, (h, (x, y)) in sorted(self.comers[r].items()) if p is MAIN else ():
            (a, b), (w, l) = self.frame(r, h)
            block([f'GlobalTimerExpired("DSV{r:02X}_{n}","GLOBAL")', f'Exists("{n}"[{a}.{b}.{a + w}.{b + l}])', f'!StateCheck("{n}",2048)'],
                  [f'SetGlobal("DSV{r:02X}_{n}","GLOBAL",0)', f'MoveGlobal("{self.name(r, h)}","{n}",{self.local(r, h, f"[{x}.{y}]")})'])
        # GemRB finds someone of another area only if he is global (D2RG3B's jann)
        for n in sorted(n for n, q in self.fetched[r] if q == p):
            block([f'Global("DSG{r:02X}_{n}","GLOBAL",0)', f'InMyArea("{n}")'],
                  [f'SetGlobal("DSG{r:02X}_{n}","GLOBAL",1)', f'ActionOverride("{n}",MakeGlobal())'])
        for n, what in sorted(x for x in self.watch[r] if mine(x[0])):
            v = self.flag(r, p, n, what)
            if what == 'AL':
                any_ = f'GlobalGT("DSAL{n[2:]}","MYAREA",0)'
                block([any_, f'!Global("{v}","GLOBAL",1)'], [f'SetGlobal("{v}","GLOBAL",1)'])
                block(['!' + any_, f'!Global("{v}","GLOBAL",2)'], [f'SetGlobal("{v}","GLOBAL",2)'])
                continue
            if (r, n) in self.taken:                      # taken along from another place: that place's note is out of date
                for h in sorted(self.homes[r][base(n)] - {p}, key=str):
                    old = self.flag(r, h, n, what)
                    block([f'InMyArea("{n}")', f'Global("{old}","GLOBAL",1)'], [f'SetGlobal("{old}","GLOBAL",2)'])
            if what[0] == '[':
                there = self.local(r, p, f'Exists("{n}"{what})')
                block([there, f'!Global("{v}","GLOBAL",1)'], [f'SetGlobal("{v}","GLOBAL",1)'])
                block(['!' + there, f'!Global("{v}","GLOBAL",2)'], [f'SetGlobal("{v}","GLOBAL",2)'])
                continue
            if what != 'AT':
                on = f'IsActive("{n}")' if what == 'AC' else f'StateCheck("{n}",{what[1:]})'
                block([on, f'!Global("{v}","GLOBAL",1)'], [f'SetGlobal("{v}","GLOBAL",1)'])
                block(['!' + on, f'!Global("{v}","GLOBAL",2)'], [f'SetGlobal("{v}","GLOBAL",2)'])
                continue
            block([f'InMyArea("{n}")', f'!StateCheck("{n}",2048)', f'!Global("{v}","GLOBAL",1)'], [f'SetGlobal("{v}","GLOBAL",1)'])
            block(['OR(2)', f'!InMyArea("{n}")', f'StateCheck("{n}",2048)', f'!Global("{v}","GLOBAL",2)'], [f'SetGlobal("{v}","GLOBAL",2)'])
        for n in sorted(x for x, what in self.watch[r] if what == 'AL'):          # what the other places have
            others, v = self.elsewhere(r, p, n), f'DSAO{n[2:]}'
            if others:
                block(unclause([[self.state(r, q, n, 'AL', True) for q in others]]) + [f'!Global("{v}","MYAREA",1)'],
                      [f'SetGlobal("{v}","MYAREA",1)'])
                block([self.state(r, q, n, 'AL', False) for q in others] + [f'!Global("{v}","MYAREA",0)'],
                      [f'SetGlobal("{v}","MYAREA",0)'])
        return ''.join(out)

    def ageing(self):
        """What removes a creature that mail makes -> the flags of that mail: a recall by (region, number), and the flag
        of a mail that destroys (a cull elsewhere). DS2 instead saves the recall numbers when posting:
        a single arena removal list would otherwise have to mark over 100 different letters."""
        out, posts = collections.defaultdict(set), {}
        self.aged = collections.defaultdict(set)          # those flags -> the names that are removed
        self.snapshots = {}
        for (r, p), mail in self.mail.items():
            for acts, k in mail.items():
                posts[r, p, k] = ({f'DS{int(m[0])}' for a in acts for m in CREATED.findall(a)},
                                  {base(m[1]) for m in map(OVER.match, acts) if m and m[2] == 'DestroySelf()'})
        flag = lambda r, p, k: f'DSQ{r:02X}{"M" if p is MAIN else f"{p:02d}"}_{k}'
        for (r, p, k), (made, _) in posts.items():
            if self.game == 'ds2':
                q = flag(r, p, k)
                names = made & self.recall[r]
                if names:
                    self.snapshots[q] = {n: (f'DSK{r:02X}_{n}', f'DSV{q[3:]}_{n}') for n in sorted(names)}
                continue
            for x in self.recall[r]:
                if base(x) in made:
                    out[r, base(x)].add(flag(r, p, k))
                    self.aged[flag(r, p, k)].add(x)
            for (r2, p2, k2), (_, ended) in posts.items():
                if (r2, p2) == (r, p) and k2 != k and made & ended:
                    out[flag(r, p, k2)].add(flag(r, p, k))
                    self.aged[flag(r, p, k)] |= made & ended
        return out

    def age(self, text, ageing):
        """TEXT with the older mail marked before each removal: an unread flag (1) is doubled, one that is read (0) stays 0."""
        if self.snapshots:
            def stamp(m):
                return ''.join(f'{m[1]}SetGlobal("{saved}","GLOBAL",0)\n{m[1]}AddGlobals("{saved}","{recall}")\n'
                               for recall, saved in self.snapshots.get(m[2], {}).values()) + m[0]
            return re.sub(r'(?m)^([ \t]*)SetGlobal\("(DSQ\w+)","GLOBAL",1\)', stamp, text)
        if not ageing:
            return text
        out, done = [], set()                             # done: marked, posted or read by this list already
        for ln in text.split('\n'):
            if 'RESPONSE' in ln or '~' in ln or ln.startswith('END'):
                done = set()
            m = re.match(r'(\s*)(?:IncrementGlobal\("DSK([0-9A-F]{2})_(\w+)","GLOBAL",1\)|SetGlobal\("(DSQ\w+)","GLOBAL",[01]\))', ln)
            if m:
                for q in sorted(ageing.get(m[4] or (int(m[2], 16), base(m[3])), set()) - done):
                    out.append(f'{m[1]}GlobalShL("{q}","GLOBAL",1)')
                    done.add(q)
                done.add(m[4])
            out.append(ln)
        return '\n'.join(out)

    def go_on(self, r, script, cells):
        """Blocks that start region r's area script, after its mail (a block of its own that is true on every pass
        would keep them from running at its end: D2RG01's object 3508 without orders): a party that stands in an open room there (come from another region
        at one of `cells`, out of an older save, by a computed teleport) goes on to the room's own area."""
        def block(tests, q, to):
            tests = [f'Global("DS_AREA","GLOBAL",{1000 + r})', f'Global("P{script}","GLOBAL",0)',
                     f'AreaCheckObject("{self.tag}RG{r:02X}",Player1)', *tests]
            return (f'\n\n// the party is in room {self.name(r, q)}: on to it\n'
                    + submaps.clear_for_travel(tests) + 'IF\n'
                    + ''.join(f'  {t}\n' for t in tests) + 'THEN\n  RESPONSE #100\n'
                    + ''.join(f'    ActionOverride(Player{k},LeaveAreaLUA("{self.name(r, q)}",{to},0))\n' for k in range(1, 7))
                    + '    MoveViewObject(Player1,0)\nEND')
        crop, out = self.areas[r]['crop'], ''
        for x, y in cells:
            q = self.place(r, x, y)
            out += block([f'Exists(Player1[{max(x - 120, 0)}.{max(y - 120, 0)}.{x + 121}.{y + 121}])'], q, f'"",{self.local(r, q, f"[{x}.{y}]")}')

        def box(rect):
            x, y, w, h = rect
            v = [(x, 0), (y, 1), (x + w, 0), (y + h, 1)]
            return 'Exists(Player1[%d.%d.%d.%d])' % tuple(max(a - crop[k] // 16, 0) * CELL for a, k in v)
        own = lambda i: submaps.own(self.table[r][i])
        size = lambda i: (sum(q[2] * q[3] for q in own(i)), i)
        rooms = submaps.rooms(r) if self.game == 'ds2' else range(len(self.table[r]))
        for i in sorted((i for q, i in self.opened if q == r and (r, i) in self.entry), key=size):
            for mine in submaps.floor(r, i, self.game):
                inner = [q for k in rooms if (r, k) not in self.opened and size(k) < size(i) for q in own(k) if submaps._overlap(q, mine)]
                if self.game == 'ds2':                     # ground in this room's border that is another room's (D2RG41's cave mouth)
                    inner += [q for q, k in submaps.CLAIMS.get(r, ()) if k != i and submaps._overlap(q, mine)]
                if self.game == 'ds1':                     # the openings are the region area's ground too: write_links' exits
                    # and a house's doorways the street's (rgn2area.add_ways): their own exits know which side it is
                    inner += [q for q in (*submaps.PARTS[r][i].ground, *(w.box for w in submaps.PARTS[r][i].ways)) if submaps._overlap(q, mine)]
                out += block([box(mine)] + ['!' + box(q) for q in inner], i, '"",[%d.%d]' % tuple(self.entry[r, i]))
        return out + '\n'

    def run(self):
        """Translate everything -> {file stem: text} for changed creature scripts and dialogs, and the region and
        room scripts as {(region, place): {old script name: text}}."""
        def moved(m):                                      # an object goes to a room's own area from anywhere
            r = int(m[1][4:], 16) if m[1].startswith(self.tag + 'RG') else None
            p = self.place(r, m[3], m[4])
            if p is MAIN:
                return m[0]
            at, _ = self.frame(r, p)
            who = m[2] if m.re is SELF_MOVED else f'"{m[2]}"'
            return f'MoveGlobal("{self.name(r, p)}",{who},[{int(m[3]) - at[0]}.{int(m[4]) - at[1]}]'
        files, scripts = {}, {}
        for texts in (self.bafs, self.dlgs):
            for n, t in texts.items():
                new = SELF_MOVED.sub(moved, MOVED.sub(moved, t))
                if new != t:
                    texts[n] = files[n] = new
        regions = sorted({r for r, _ in self.opened})
        for n, ctx in sorted(self.ctx.items()):            # the mail is numbered as it is met: never in a set's order
            if any(r in regions for r, _ in ctx) and (n in self.dlgs or n in self.bafs):
                t = self.dialog(n) if n in self.dlgs else self.script(self.bafs[n], ctx, n)
                if self.game == 'ds2' and n == 'DS285' and 0x3a in regions:
                    # GPL 89's first soup order aims at the middle place
                    # setting (84,75). Stop in the north aisle on its column.
                    t = t.replace('MoveToPoint([2136.552])', 'MoveToPoint([2136.408])')
                    # 0.9.6 stores the original CRE name (DS254) but keeps the
                    # SPECIFICS script. A reloaded runner can miss the room's
                    # named DestroySelf. Check the same recall before resuming.
                    t = ('IF\n  GlobalsGT("DSK3A_DS285","DSSoupStart")\nTHEN\n  RESPONSE #100\n'
                         '    DestroySelf()\nEND\n\n' + t)
                if t != self.dlgs.get(n, self.bafs.get(n)):
                    files[n] = t
        for r in regions:
            a = self.areas[r]
            for p in [MAIN] + sorted(i for q, i in self.opened if q == r):
                got = scripts[r, p] = {}
                todo = (lambda t: t) if p is MAIN else lambda t: re.sub(r'(?m)^\s*// TODO.*\n', '', t)   # the region's script has them
                main = todo(self.bafs.get(a['script'], ''))
                if p is not MAIN:                          # no init in a room; any other test for the region holds there too
                    main = ''.join(b for b in self.blocks(main) if not self.of_init(r, b))
                got[a['script']] = self.script(main, {(r, p)}, a['script'], init=p is MAIN)
                for s in sorted({x['script'] for x in a['regions'] if x.get('script') in self.bafs
                                 and p in self.homes[r].get(x.get('name'), {MAIN})}):
                    got[s] = self.script(todo(self.bafs[s]), {(r, p)}, s)
        # who comes from another region arrives in the region area, where the init runs, and goes on to the room
        arrive = collections.defaultdict(set)
        new = {**self.bafs, **self.dlgs, **files, **{k: '' for k in scripts}}
        for r in regions:                                  # their region scripts: as written for each place
            new.update({s: '' for s in scripts[r, MAIN]})
        for t in list(new.values()) + [t for got in scripts.values() for t in got.values()]:
            for a, _, x, y in set(LEAVE.findall(t)):
                if a.startswith(self.tag + 'RG') and self.place(int(a[4:], 16), x, y) is not MAIN:
                    arrive[int(a[4:], 16)].add((int(x), int(y)))
        self.arrivals = arrive
        for r in regions:                                  # the pulls ask where the creature is: before any place's blocks
            for n in self.pull[r]:
                self.watch[r].add((n, 'AT'))
        ageing = self.ageing()
        for (r, p), got in scripts.items():
            s = self.areas[r]['script']
            on = self.go_on(r, s, sorted(arrive[r])).lstrip('\n') + '\n' if p is MAIN else ''
            got = {k: self.age(t, ageing) for k, t in got.items()}
            scripts[r, p] = {**got, s: self.post_office(r, p) + on + got[s]}
        for o in self.pending_walks:
            if o in self.bafs:
                files[o] = self.wait_for_walk(o, files.get(o, self.bafs[o]))
        return {k: self.age(t, ageing) for k, t in files.items()}, scripts



STAND = 2                                                 # cells kept walkable on each side of where a party lands


def landings(world, r, mine, entrances=()):
    """The ground (rects of cells) region r's area keeps in its open rooms, mine(x, y), because the party lands in the
    region area before go_on takes it to its room: round every known arrival, every entrance and each room's Entry."""
    x0, y0, x1, y1 = (v // 16 for v in world.areas[r]['crop'])
    at = {p for p in world.arrivals.get(r, ())} | {tuple(e[1:3]) for e in entrances}
    for i in (i for q, i in world.opened if q == r and (q, i) in world.entry):
        (ox, oy), (x, y) = world.frame(r, i)[0], world.entry[r, i]
        at.add((x + ox, y + oy))
    cells = sorted(c for c in {(x // CELL + x0, y // CELL + y0) for x, y in at} if mine(*c))
    stand = []
    for x, y in cells:
        a, b, c, d = max(x - STAND, x0), max(y - STAND, y0), min(x + STAND + 1, x1), min(y + STAND + 1, y1)
        stand.append((a, b, c - a, d - b))
    return stand


def room_cut(world, r, entrances=()):
    """What region r's area loses to its open DS2 rooms (ds2-main-rooms-own-crop) -> rgn2area.cut_parts' (rects, walls,
    ground, stand) in cells: the cells an open room owns (World.place: the smallest room holding them) and those in no
    room, but for the edge of a room walked in the region area and a cell with a door of its own; of those, the strips
    the rects of the rooms walked in the region area share, whose picture stays; and, since the party lands in the
    region area before go_on takes it to its room, the ground round every known arrival, every entrance of the area in
    an open room, and each open room's Entry (a landing anywhere else in the room is moved to the nearest)."""
    import rgn2area
    x0, y0, x1, y1 = (v // 16 for v in world.areas[r]['crop'])
    room = {(x, y): submaps.room_at(r, x, y, world.game) for y in range(y0 - 1, y1 + 1) for x in range(x0 - 1, x1 + 1)}
    here = {c for c, i in room.items() if i is not None and (r, i) not in world.opened}
    here |= {(x + dx, y + dy) for x, y in here for dx in (-1, 0, 1) for dy in (-1, 0, 1) if room.get((x + dx, y + dy)) is None}
    doors = (rgn2area.anchor('doors', d) for d in world.areas[r]['doors'])
    here |= {c for c in ((int(x) // CELL + x0, int(y) // CELL + y0) for x, y in doors) if room.get(c) is None}
    mine = lambda x, y: (x, y) not in here
    rects, live = [], {}                                   # live: (x, w) -> the rect that ends in the row above
    for y in range(y0, y1):
        row, x = {}, x0
        while x < x1:
            n = x
            while n < x1 and mine(n, y):
                n += 1
            if n > x:
                q = live.get((x, n - x)) or [x, y, n - x, 0]
                if not q[3]:
                    rects.append(q)
                q[3] += 1
                row[x, n - x] = q
            x = max(n, x + 1)
        live = row
    walls = []
    for i, s in enumerate(world.table[r]):
        if (r, i) not in world.opened and s.rect not in submaps.DROP.get(r, ()):
            for x, y, w, h in rects:
                a, b, c, d = s.rect
                a, b, c, d = max(a, x), max(b, y), min(a + c, x + w), min(b + d, y + h)
                if a < c and b < d:
                    walls.append((a, b, c - a, d - b))
    stand = landings(world, r, mine, entrances)
    return [tuple(q) for q in rects], walls, [], stand


def edge_objects(world):
    """[(area, kind, name, room)]: what stands in no room, one cell from an open room and from no closed one. It stays
    in the region area, where nobody can reach it, until submaps.EDGE gives its cell to the room."""
    import rgn2area
    out = []
    for r in sorted({r for r, _ in world.opened}) if world.game == 'ds2' else ():
        a = world.areas[r]
        for kind in ('actors', 'doors', 'containers', 'regions'):
            for it in a.get(kind) or ():
                x, y = (int(v) // CELL for v in rgn2area.anchor(kind, it))
                cx, cy = x + a['crop'][0] // 16, y + a['crop'][1] // 16
                if (x, y) == (0, 0) or submaps.room_at(r, cx, cy) is not None:
                    continue                               # cell 0,0: World.place
                near = {submaps.room_at(r, cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - {None}
                if near and all((r, i) in world.opened for i in near):
                    out.append((world.name(r, MAIN), kind, it.get('name') or it.get('script_name') or it.get('oid'), min(near)))
    return out


PARTY = 4  # MaxPartySize (build_game.py)


def deserted(area):
    """Stop an idle area script where only dead companions remain. A body keeps the area running,
    so it can consume a GLOBAL request (e.g. DSTGCLK) before the party's area sees it. Let a list
    finish and keep running with Player1 here, even dead, since the scripts ask for him."""
    here = lambda k: f'!AreaCheckObject("{area}",Player{k})'
    return (f'// only the dead are left here\nIF\n  {here(1)}\n'
            + ''.join(f'  OR(2)\n    {here(k)}\n    StateCheck(Player{k},2048)\n' for k in range(2, PARTY + 1))
            + '  ActionListEmpty()\nTHEN\n  RESPONSE #100\n    NoAction()\nEND\n\n')


def guard_areas(areas, src):
    """Run last so the guard precedes lostpass blocks as well as room mail and region requests."""
    for area in areas:
        if not area.script:
            continue
        path = os.path.join(src, 'baf', area.script + '.baf')
        with open(path, encoding='utf-8') as f:
            text = f.read()
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(deserted(area.name) + text)


def write_rooms(subs, areas, src, game='ds2', by='submap_rooms.write_rooms', partial=False):
    """Make the rooms of submaps.open_rooms(game) areas of their own (World): actions that reach across rooms
    are mailed, dialogs and creature scripts get the room's coordinates, and each room gets its own copy of the
    region's area script and of its regions' scripts (D2RG4209 -> D2420209). The region area loses what stands in
    an open room, and the room's picture, ground, walls and doors (rgn2area.cut_parts; DS2: room_cut says where).
    by: the pass each copy's first line names. Returns the count of copies."""
    tag = 'D' + game[2]
    rooms = {(int(s.name[2:4], 16), int(s.name[4:])): s for s in subs}
    opened = submaps.open_rooms(game) & set(rooms)
    if not opened:
        named_cres(src, created_names(src))
        return 0
    read = lambda d, ext: {os.path.basename(f)[:-len(ext)]: text for f, text in
                           readahead.texts(sorted(glob.glob(os.path.join(src, d, '*' + ext))), newline=None)}
    world = World(areas, read('baf', '.baf'), read('dlg', '.d'), opened,
                  {k: next(e[1:3] for e in rooms[k].entrances if e[0] == 'Entry') for k in opened}, game)
    # translate_game has already written (or carried forward) the facts in src.
    facts = crossregion.load(src) if game == 'ds2' else None
    if partial and facts:
        crossregion.preload_rooms(world, facts)
    files, scripts = world.run()
    if facts and not partial:
        facts.update(crossregion.collect_rooms(world))
        crossregion.write(src, facts)
    woken = woken_names(world, files, scripts)
    for area, kind, name, i in edge_objects(world):
        print(f'  warning: {area}: {kind} {name} stands just outside open room {i}, where nobody gets (submaps.EDGE)')
    for (r, i), why in sorted(world.problems.items(), key=str):
        for kind, lines in why.items() if (r, i) in opened else ():
            print(f'  warning: {rooms[r, i].name} is open but {kind}: {len(lines)} ({sorted(lines)[0][:140]})')

    def write(name, text, ext='baf'):
        with open(os.path.join(src, 'dlg' if ext == 'd' else 'baf', f'{name}.{ext}'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    for n, text in files.items():
        write(n, text, 'd' if n in world.dlgs else 'baf')
    n = 0
    for (r, i), got in scripts.items():
        s = areas[r] if i is MAIN else rooms[r, i]
        for old, text in got.items():
            new = old if s is areas[r] else s.name + old[6:]
            head = '' if new == old else f'// {new}: {old} in the coordinates of sub-area {s.name} ({by})\n'
            if head and old != areas[r].script:            # the walk-in guard
                text = text.replace(f'AreaCheckObject("{old[:6]}",', f'AreaCheckObject("{s.name}",')
            if game == 'ds2' and r == 0x38 and old == areas[r].script:
                from translate import fans
                head += fans.picture_blocks(s)
            write(new, head + text)
            n += bool(head)
        if s is not areas[r]:
            for item in s.regions:
                if item.get('script') in got:
                    item['script'] = s.name + item['script'][6:]
            s.script = s.name + s.script[6:]
    import rgn2area
    for r in {r for r, _ in opened}:                       # each object stands in one area only
        a = areas[r]
        for k in ('actors', 'containers', 'regions') + (('doors',) if game == 'ds2' else ()):
            setattr(a, k, [x for x in getattr(a, k) if world.place(r, *rgn2area.anchor(k, x)) is MAIN])
        if game == 'ds2':
            left = {d['wed'] for d in a.doors}
            a.wed_spec = (*a.wed_spec[:2], [d for d in a.wed_spec[2] if d[0] in left])
            rgn2area.cut_parts(a, *room_cut(world, r, a.entrances))
        else:
            parts = {k: submaps.PARTS[r][k[1]] for k in sorted(opened) if k[0] == r}
            cut = [[q for p in parts.values() if not p.rooms for q in getattr(p, f)] for f in ('rects', 'walls', 'ground')]
            rgn2area.cut_parts(a, *cut, landings(world, r, lambda x, y: any(submaps._inside(q, (x, y)) for q in cut[0]), a.entrances))
            for k, p in parts.items():
                new = write_links(world, k, p.links, a, rooms[k])
                if p.rooms:                                   # a house on a street map; other parts have no doorways
                    new |= rgn2area.add_ways(a, rooms[k], p, sum(len(q.ways) for q in submaps.PARTS[r][:k[1]]))
                for name, text in new.items():
                    write(name, text)
                    n += 1
    named_cres(src, sorted(set(woken) | created_names(src)))
    print(f'  cross-room references written: {sum(world.refs.values())} '
          + ' '.join(f'{tag}RG{r:02X}:{k}' for r, k in sorted(world.refs.items())))
    return n


def woken_names(world, files, scripts):
    """The awake copies of a still object that is placed several times (doors.SLEEPERS) get names of their own in the
    texts of World.run, in place. A TRANSFORM gives them all the name of their CRE, DS260, and the one that turns them
    back reached one of them (region 3A's slaves; task ds2-slaves-gone-after-elder-brain). Copy k is made from a CRE of
    its own that carries the name (copy_cre): GemRB 0.9.6 stores an actor under the name of its CRE, so one renamed by
    SetScriptName is DS260 again once the party has been in another area (task ds2-slaves-gone-0-9-6). Only for
    creatures that turn back and that no trigger or other argument names: a test sees the one actor of that name.
    Returns the (object id, copy) whose CREs named_cres has to write."""
    if world.game != 'ds2':
        return []
    copies, made = collections.Counter(), []
    for r, still in doors.SLEEPERS.items():
        n = collections.Counter(x.get('oid') for x in world.areas[r]['actors']) if r in world.areas else {}
        for s in still:
            copies[s] = max(copies[s], n.get(s, 0))
    texts = {**world.bafs, **world.dlgs, **files}
    every = list(texts.values()) + [t for got in scripts.values() for t in got.values()]
    for s, n in sorted(copies.items()):
        c = s - 6000
        back = f'ActionOverride("DS{c}",CreateCreatureObjectOffset("D1C{s:05d}",Myself,[0.0]))'
        if n < 2 or not any(back in t for t in every):
            continue
        order = re.compile(rf'^ *(?:ActionOverride|ChangeEnemyAlly|ChangeSpecifics)\("DS{c}",(?!.*"DS{c}").*$')
        if any(not order.match(ln) for t in every if f'DS{c}"' in t for ln in t.split('\n') if f'DS{c}"' in ln):
            continue
        for name, t in texts.items():
            new = name_woken(t, c, s, n)
            if new != t:
                files[name] = new
        for got in scripts.values():
            for name, t in got.items():
                got[name] = name_woken(t, c, s, n)
        made += [(oid, k) for oid in (c, s) for k in range(2, n + 1)]
    return made


CREATED_COPY = re.compile(
    r'^( *CreateCreature(?:ObjectOffset|ImpassableAllowOverlap)?\(")D1C(\d{5})(".*)\n'
    r' *SetScriptName\("DS(\d+)","DS\4_(\d+)"\)$', re.M)


def created_names(src):
    """Give instances.name_created_copies' names to the CREs. Do this last: death forwarding, ring walks
    and the room pass all need to see the original create and rename together. Only fold adjacent pairs,
    never an independent rename (e.g. DS51 restoring its name)."""
    made = set()
    available = set(os.listdir(os.path.join(src, 'bin', 'override')))

    def replace(m):
        oid, k = int(m[4]), int(m[5])
        if int(m[2]) != oid or f'D1C{m[2]}.CRE' not in available:
            return m[0]  # no creature to copy, e.g. DS2 region 36's missing 552
        made.add((oid, k))
        return m[1] + copy_cre(oid, k) + m[3]

    for path, text in readahead.texts(glob.glob(os.path.join(src, 'baf', '*.baf')), newline=None):
        if 'SetScriptName' in text:
            new = CREATED_COPY.sub(replace, text)
            if new != text:
                with open(path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(new)
    return made


def copy_cre(oid, k):
    """The CRE resref of copy k (2-26) of object `oid`, script name DS<oid>_<k>: D1C06260 -> D1CB6260."""
    assert 2 <= k <= 26 and oid < 10000, (oid, k)
    return f'D1C{chr(ord("A") + k - 1)}{oid:04d}'


def named_cres(src, made):
    """Stage A: the CREs of woken and created copies: the object's own with the script name (0x280) of the copy, and its line
    in creatures/names.yaml."""
    if not made:
        return
    folder, names = os.path.join(src, 'bin', 'override'), os.path.join(src, 'creatures', 'names.yaml')
    with open(names, encoding='utf-8', newline='') as f:
        text = f.read()
    for oid, k in sorted(made):
        with open(os.path.join(folder, f'D1C{oid:05d}.CRE'), 'rb') as f:
            b = bytearray(f.read())
        assert b[0x280:0x2A0].rstrip(b'\0') == f'DS{oid}'.encode(), oid
        b[0x280:0x2A0] = f'DS{oid}_{k}'.encode().ljust(32, b'\0')
        with open(os.path.join(folder, copy_cre(oid, k) + '.CRE'), 'wb') as f:
            f.write(b)
        ref = re.search(rf'^D1C{oid:05d}: (.*)$', text, re.M)
        text += f'{copy_cre(oid, k)}: {ref[1]}\n'
    with open(names, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def name_woken(text, c, s, n):
    """BAF or D `text` with the n copies of creature c, awake, and of its still object s named one by one."""
    if f'"DS{c}"' not in text and f'"D1C{c:05d}"' not in text:
        return text
    wake = re.compile(rf'^( *ActionOverride\("DS{s}_(\d+)",CreateCreatureObjectOffset\(")D1C{c:05d}(",Myself,.*)$')
    order = re.compile(rf'^( *(?:ActionOverride|ChangeEnemyAlly|ChangeSpecifics)\("DS{c})(",.*)$')
    out = []
    for ln in text.split('\n'):
        if m := wake.match(ln):
            ln = f'{m[1]}{copy_cre(c, int(m[2]))}{m[3]}'
        out.append(ln)
        if m := order.match(ln):
            for k in range(2, n + 1):
                rest = m[2].replace(f'CreateCreatureObjectOffset("D1C{s:05d}",Myself,', f'CreateCreatureObjectOffset("{copy_cre(s, k)}",Myself,')
                out.append(f'{m[1]}_{k}{rest}')
    return '\n'.join(out)


def write_links(world, key, links, region, part):
    """The openings one walks through between a region area and its part `key` (submaps.Link): both areas get, at their
    end of each, an exit region to click (type 2, taken once the party is gathered) and a proximity region that takes
    the whole party as its leader steps in, as the exits between regions have (bafbuild: Exit<n>, Walk<n>). The
    proximity region starts with walk_in_guard, so nobody placed in it is sent back. The scripts are <area>X<n> and
    <area>P<n>: W<n> are the creatures' move handlers (bafbuild), which stay. Returns {script: text}."""
    from translate.bafbuild import walk_in_guard, TRAP_INVISIBLE, TRAP_RESET
    r, crop, out = key[0], world.areas[key[0]]['crop'], {}
    at = {id(region): (0, 0), id(part): world.frame(*key)[0]}

    def px(area, x, y):
        return (x - crop[0] // 16) * CELL - at[id(area)][0], (y - crop[1] // 16) * CELL - at[id(area)][1]
    for n, link in enumerate(links):
        for here, box, there, cell in ((region, link.out, part, link.to_part), (part, link.back, region, link.to_region)):
            (x0, y0), (x1, y1) = px(here, *box[:2]), px(here, box[0] + box[2], box[1] + box[3])
            x, y = (v + CELL // 2 for v in px(there, *cell))
            poly = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
            go = ''.join(f'    ActionOverride(Player{i},LeaveAreaLUA("{there.name}","",[{x}.{y}],0))\n' for i in range(1, 7))
            for kind, who, more, item in (
                    ('X', '[ANYONE]', '', {'name': f'PartExit{n}', 'type': 2, 'cursor': 30, 'poly': poly, 'dest_area': '', 'dest_entrance': ''}),
                    ('P', 'Player1', walk_in_guard(here.name, r),
                     {'name': f'PartWalk{n}', 'type': 0, 'poly': poly, 'trapped': 1, 'flags': TRAP_INVISIBLE | TRAP_RESET})):
                name = f'{here.name}{kind}{n:X}'
                assert name not in {x.get('script') for x in here.regions}, f'{name}: another region runs a script of that name'
                out[name] = (f'// {name}: opening {n} from {here.name} to {there.name} (submap_rooms.write_links)\n{more}'
                             + submaps.clear_for_travel([f'Entered({who})'])
                             + f'IF\n  Entered({who})\nTHEN\n  RESPONSE #100\n{go}END\n')
                here.regions.append(dict(item, script=name))
    return out


def walks(area_sr, table, crop):
    """{room: {other room: cells}}: where the ground the party stands on in a room (what its
    entry cells reach inside it) goes on past the room's edge on the search map. For the report only: DS2's camera
    border keeps the party from it (submaps.OPEN_ROOMS)."""
    import numpy as np
    import rgn2area
    h, w = area_sr.shape
    own = np.full((h, w), -1)
    rooms = sorted(range(len(table)), key=lambda i: -table[i].rect[2] * table[i].rect[3])
    for i in rooms:
        x, y, a, b = table[i].rect
        x0, y0 = (x - crop[0] // 16) * 3, (y - crop[1] // 16) * 4
        own[max(y0, 0):max(y0 + b * 4, 0), max(x0, 0):max(x0 + a * 3, 0)] = i
    own, free, out = own.tolist(), (~np.isin(area_sr, (0, rgn2area.FOG_FACE))).tolist(), {}
    for i in rooms:
        cells = {(y, x) for y in range(h) for x in range(w) if own[y][x] == i and free[y][x]}
        todo = [(y, x) for ex, ey in table[i].entries for y in range((ey - crop[1] // 16) * 4 - 2, (ey - crop[1] // 16) * 4 + 6)
                for x in range((ex - crop[0] // 16) * 3 - 2, (ex - crop[0] // 16) * 3 + 5) if (y, x) in cells] or list(cells)
        seen, edge = set(todo), collections.defaultdict(set)
        while todo:
            y, x = todo.pop()
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if q in seen or not (0 <= q[0] < h and 0 <= q[1] < w and free[q[0]][q[1]]):
                    continue
                if q in cells:
                    seen.add(q)
                    todo.append(q)
                elif own[q[0]][q[1]] < 0:                 # ground in no room: does it lead to another one?
                    seen.add(q)
                    todo.append(q)
                else:
                    edge[own[q[0]][q[1]]].add(q)
        out[i] = {k: len(v) for k, v in edge.items()}
    return out


def load(src):
    from plain import areasrc
    read = lambda d, ext: {os.path.basename(f)[:-len(ext)]: open(f, encoding='utf-8').read()
                           for f in sorted(glob.glob(os.path.join(src, d, '*' + ext)))}
    areas = {int(os.path.basename(f)[4:6], 16): areasrc.parse(open(f, encoding='utf-8').read(), f)
             for f in glob.glob(os.path.join(src, 'areas', 'D2RG??.yaml'))}
    for f in glob.glob(os.path.join(src, 'areas', 'D2[0-9A-F][0-9A-F][0-9][0-9].yaml')):    # the build moved the open rooms' objects there
        n = os.path.basename(f)
        r, s = int(n[2:4], 16), areasrc.parse(open(f, encoding='utf-8').read(), f)
        if r in areas:
            at = submaps.origin(submaps.box(submaps.table('ds2')[r][int(n[4:6])]), areas[r]['crop'])
            for k in ('doors', 'regions', 'actors', 'containers'):
                for x in s[k]:
                    x = dict(x, **{q: [[a + at[0], b + at[1]] for a, b in x[q]] for q in ('closed', 'open', 'poly') if x.get(q)})
                    areas[r][k].append(dict(x, x=x['x'] + at[0], y=x['y'] + at[1]) if k in ('actors', 'containers') else x)
    bafs = {n: t for n, t in read('baf', '.baf').items() if not re.match(r'D2[0-9A-F]{4}', n)}
    return areas, bafs, read('dlg', '.d')


def report(src):
    """Print every room with what keeps it in its region area, and the largest set that can be open together."""
    import numpy as np
    from PIL import Image
    areas, bafs, dlgs = load(src)
    T = submaps.table('ds2')
    why = collections.defaultdict(dict)
    for r in sorted(areas):
        if len(T.get(r, ())) < 2:
            continue
        idx, main = submaps.rooms(r), submaps.main_room(r)
        sr = np.array(Image.open(os.path.join(src, 'areas', f'D2RG{r:02X}_sr.png')))
        for i in idx:
            why[r, i] = {'main': ['the region area is this room']} if i == main else {}
        for i, to in walks(sr, T[r], areas[r]['crop']).items():
            if to and (r, i) in why and i != main:
                print(f'D2{r:02X}{i:02d}: its ground goes on past the border, to ' + ', '.join(f'room {j} ({n} search cells)' for j, n in to.items()))
    opened = {k for k, v in why.items() if not v}
    while True:
        w = World(areas, bafs, dlgs, opened)
        w.run()
        shut = {k for k in opened if w.problems.get(k)}
        print(f'try {len(opened)} rooms: {len(shut)} have problems', file=sys.stderr)
        if not shut:
            break
        for k in shut:
            why[k] = {a: sorted(b) for a, b in w.problems[k].items()}
        opened -= shut
    for (r, i), v in sorted(why.items()):
        print(f'D2{r:02X}{i:02d} {T[r][i].rect} ' + ('OPEN' if not v else '; '.join(f'{k} {len(x)} ({x[0][:150]})' for k, x in v.items())))
    print('arrivals', {f'{r:02X}': sorted(v) for r, v in w.arrivals.items() if v})
    print('references', dict(w.refs), 'mail', {f'{r:02X}{p}': len(m) for (r, p), m in w.mail.items()})
    rooms = collections.defaultdict(list)
    for r, i in sorted(opened):
        rooms[r].append(i)
    print('OPEN_ROOMS can be', '{' + ', '.join(f'0x{r:02X}: {tuple(v)}' for r, v in rooms.items()) + '}')
    print('not in submaps.OPEN_ROOMS:', sorted(opened - submaps.OPEN_ROOMS), 'open there but not fit:', sorted(submaps.OPEN_ROOMS - opened))


def selftest():
    either = ['OR(3)', 'NextTriggerObject("DS7")', '!Range("DS5",27)', '!InMyArea("DS5")', '!IsActive("DS5")', 'Global("PD2RG36","GLOBAL",33)']
    assert [len(c) for c in clauses(either)] == [3, 1] and unclause(clauses(either)) == either, clauses(either)
    at, size = submaps.origin((103, 40, 25, 19), (0, 0, 2048, 1568)), (1344, 960)
    assert at == (4800, 1920)
    for a, b in (('MoveToPoint([5736.2088])', 'MoveToPoint([936.168])'),
                 ('Exists(Player1[4848.0.6144.4704])', 'Exists(Player1[48.0.1344.960])'),
                 ('Exists(Player1[0.0.3696.4704])', 'Exists(Player1[0.0.1.1])'),          # outside the room
                 *((s, s) for s in ('LeaveAreaLUA("D2RG42","",[3864.2760],0)', 'MoveViewPoint([936.168],0)',
                                    'CreateCreatureObjectOffset("D1NAR000",Player1,[0.0])', 'FadeFromColor([20.0],0)'))):
        assert rebase(a, at, size) == b, (a, rebase(a, at, size))
    assert submaps.room_at(0x42, 119, 43) == 2 and submaps.room_at(0x42, 80, 57) == 0
    assert submaps.closed_reason(0x42, 33, 103040, 25019) is None and submaps.closed_reason(0x32, 34, 0, 0) is None
    # region 0x42, room 2 open: DS9 stands in it, DS8 outside; G0010001 is DS8's talk, G0020001 DS9's
    actor = lambda n, x, y, d: {'oid': n, 'x': x, 'y': y, 'dialog': d}
    area = {'crop': (0, 0, 2048, 1568), 'script': 'D2RG42', 'doors': [], 'containers': [], 'regions': [],
            'actors': [actor(9, 5736, 2088, 'G0020001'), actor(8, 3864, 2760, 'G0010001')]}
    talk = 'BEGIN ~X~\n\nIF ~True()~ THEN BEGIN s0\n  SAY @1\n  IF ~%s~ THEN DO ~%s~ EXIT\nEND\n'
    acts = '\n      '.join(['CreateCreature("D1C00007",[5736.2136],0)', 'ActionOverride("DS9",Attack(Player1))',
                            'ActionOverride("DS8",Attack(Player1))', 'ActionOverride("DS9",DestroySelf())'])
    init = ('IF\n  !Global("DS_AREA","GLOBAL",1066)\n  AreaCheckObject("D2RG42",Player1)\nTHEN\n  RESPONSE #100\n'
            '    CreateCreature("D1C00006",[5736.2136],0)\n    SetGlobal("DS_AREA","GLOBAL",1066)\nEND\n')
    w = World({0x42: area}, {'D2RG42': init}, {'G0010001': talk % ('InMyArea("DS9")', acts),
              'G0020001': talk % ('Exists(Player1[4848.0.6144.4704])', acts)}, {(0x42, 2)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    far, near = files['G0010001'], files['G0020001']
    assert '!Global("DSAT4202_DS9","GLOBAL",2)' in far and 'IncrementGlobal("DSK42_DS9","GLOBAL",1)' in far, far
    assert 'SetGlobal("DSQ4202_' in far and 'ActionOverride("DS8",Attack(Player1))' in far and 'CreateCreature' not in far, far
    assert 'CreateCreature("D1C00007",[936.216],0)' in near and 'SetGlobal("DSQ42M_' in near, near
    assert 'ActionOverride("DS9",DestroySelf())' in near and '[48.0.1344.960]' in near, near
    room, whole = scripts[0x42, 2]['D2RG42'], scripts[0x42, MAIN]['D2RG42']
    assert room.count('CreateCreature("D1C00006",[936.216],0)') == 1 and 'DS_AREA' not in room, room
    assert 'CreateCreature' not in whole and 'ActionOverride("DS8",Attack(Player1))' in whole, whole
    # DS9 in room 2 asks about two street rectangles in reverse lexical order.
    gates = ('[120.2280.312.2472]', '[1032.2184.1224.2376]')
    tests = [f'Exists("DS8"{box})' for box in gates]
    # Reuse the first option after the second box has been registered, as cached dialogs do.
    options = ''.join(f'  IF ~{test}~ THEN EXIT\n' for test in [*tests, tests[0]])
    dialog = 'BEGIN ~X~\n\nIF ~True()~ THEN BEGIN s0\n  SAY @1\n' + options + 'END\n'
    w = World({0x42: area}, {'D2RG42': init}, {'G0020001': dialog}, {(0x42, 2)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    reader = files['G0020001']
    assert re.findall(r'DSIN42M_DS8_(\d+)', reader) == ['0', '1', '0'], reader
    writers = scripts[0x42, MAIN]['D2RG42'].split('END\n')
    for i, test in enumerate(tests):
        for condition, value in ((test, 1), ('!' + test, 2)):
            write = f'SetGlobal("DSIN42M_DS8_{i}","GLOBAL",{value})'
            assert any(f'  {condition}\n' in b and write in b for b in writers), (condition, writers)
    # an invisible sensor's script is rewritten for where it stands. Whom it calls out of a room comes: the room makes
    # him global, and he is made here when the party has not been in that room (DS2 3533, who sees the shirt)
    sensor = 'IF\n  InMyArea("DS9")\nTHEN\n  RESPONSE #100\n    MoveGlobal("D2RG42","DS9",[960.960])\n    ActionOverride("DS9",MoveToObject(Player1))\nEND\n'
    seen = dict(area, actors=[dict(area['actors'][0], cre='D1C00009'), area['actors'][1], dict(actor(-5, 960, 960, None), cre='D2RG4200')])
    w = World({0x42: seen}, {'D2RG42': init, 'D2RG4200': sensor}, {}, {(0x42, 2)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    mine, room, whole = files['D2RG4200'], scripts[0x42, 2]['D2RG42'], scripts[0x42, MAIN]['D2RG42']
    assert '!Global("DSAT4202_DS9","GLOBAL",2)' in mine and 'MoveGlobal("D2RG42","DS9",[960.960])' in mine and 'DSQ42M_' in mine, mine
    assert 'ActionOverride("DS9",MakeGlobal())' in room and 'GlobalsGT("DSK42_DS9","DSK4202_DS9")' in room, room
    late = whole[whole.index('Global("DSG42_DS9","GLOBAL",0)'):]
    assert late.index('CreateCreature("D1C00009",[960.960],0)') < late.index('SetDialog("G0020001")') \
        < late.index('ActionOverride("DS9",MoveToObject(Player1))'), whole
    # in a block that goes on, the mail comes before its Continue(): behind it the pass ended there, and D2RG3B's init
    # ran no further than Masina's call (GPL 74; ds2-arrivals-one-pass)
    w = World({0x42: seen}, {'D2RG42': init, 'D2RG4200': sensor.replace('\nEND', '\n    Continue()\nEND')}, {}, {(0x42, 2)})
    mine = w.run()[0]['D2RG4200']
    assert 'DSQ42M_' in mine and mine.index('DSQ42M_') < mine.index('Continue()'), mine
    # who has copies in two places and is recalled where the same list makes a new one: the old one goes at once and
    # the place counts its turn as done, or its own script would recall the new one (Ptar's friends 140)
    fell = 'ActionOverride("DS5",DestroySelf())'
    w = World({0x42: area}, {'D2RG42': init}, {'G0010001': talk % ('True()', 'CreateCreature("D1C00005",[3864.2760],0)'),
              'G0020001': talk % ('True()', fell + '\n      CreateCreature("D1C00005",[5736.2136],0)')}, {(0x42, 2)})
    near = w.run()[0]['G0020001']
    steps = [near.index(x) for x in ('IncrementGlobal("DSK42_DS5","GLOBAL",1)', fell, 'IncrementGlobal("DSK4202_DS5","GLOBAL",1)',
                                     'CreateCreature("D1C00005",[936.216],0)')]
    assert steps == sorted(steps), near
    # so does a copy the list renames, and one that is counted leaves the counts first; one made elsewhere is only recalled
    counted = 'IF\n  Global("DSAL5","LOCALS",0)\nTHEN\n  RESPONSE #100\n    IncrementGlobal("DSAL5","MYAREA",1)\nEND\n'
    make = 'CreateCreature("D1C00005",[%s],0)'
    again = '\n      '.join([fell, fell.replace('DS5', 'DS5_2'), make % '5736.2136', make % '5736.2136', 'SetScriptName("DS5","DS5_2")', make % '3864.2760'])
    w = World({0x42: area}, {'D2RG42': init, 'DS5': counted}, {'G0010001': talk % ('True()', fell + '\n      ' + make % '5736.2136'),
              'G0020001': talk % ('True()', again)}, {(0x42, 2)})
    got = w.run()[0]
    near = got['G0020001']
    for n in ('DS5', 'DS5_2'):
        steps = [near.index(x) for x in (f'ActionOverride("{n}",GlobalSubGlobal("DSAL5","MYAREA","DSAL5","LOCALS"))',
                                         f'ActionOverride("{n}",SetGlobal("DSAL5","LOCALS",0))', f'ActionOverride("{n}",DestroySelf())',
                                         f'IncrementGlobal("DSK4202_{n}","GLOBAL",1)', 'CreateCreature("D1C00005",[936.216],0)')]
        assert steps == sorted(steps), near
    far = got['G0010001']
    assert '"DSK42_DS5"' in far and '"DSK42M_' not in far and fell not in far and 'DSQ4202_' in far, far
    # a walk by mail: his arrival handler goes on behind it, and is off before the mail is posted; not for one who
    # orders himself, nor for one who may stand here
    walk = '\n      '.join(['SetGlobal("OR9","GLOBAL",15)', 'ActionOverride("DS9",MoveToPoint([5736.2136]))', 'SetGlobal("TN9","GLOBAL",3)'])
    come = '\n      '.join(['MoveGlobal("D2RG42","DS9",[5736.2088])', 'ActionOverride("DS9",MoveToPoint([5736.2136]))', 'SetGlobal("TN9","GLOBAL",3)'])
    for acts, waits in ((walk, ()), (come, ('InMyArea("DS9")',))):
        w = World({0x42: area}, {'D2RG42': init}, {'G0010001': talk % ('True()', acts)}, {(0x42, 2)})
        got = w.run()[0]['G0010001']
        assert '"TN9","GLOBAL",3' not in got and got.index('SetGlobal("TN9","GLOBAL",0)') < got.index('SetGlobal("DSQ4202_'), got
        assert (*waits, 'ActionOverride("DS9",MoveToPoint([936.216]))', 'SetGlobal("TN9","GLOBAL",3)') in w.mail[0x42, 2], dict(w.mail)
    w = World({0x42: area}, {'D2RG42': init, 'DS9': f'IF\n  True()\nTHEN\n  RESPONSE #100\n    {walk}\nEND\n'}, {}, {(0x42, 2)})
    w.run()
    assert not any(ARMED.match(a) for box in w.mail.values() for acts in box for a in acts), dict(w.mail)
    # whom a talk sends to a room goes at once, and is global for that; mail only where the party may never have been,
    # not for one the talk found beside it
    trip = talk % ('%s', 'ActionOverride("DS8",JumpToPoint([5736.2136]))\n      ActionOverride(Player1,LeaveAreaLUA("D2RG42","",[5736.2136],0))')
    for test, mail in (('Range("DS8",27)', False), ('InMyArea("DS8")', True)):
        w = World({0x42: area}, {'D2RG42': init}, {'G0010001': trip % test}, {(0x42, 2)})
        files, scripts = w.run()
        got, whole = files['G0010001'], scripts[0x42, MAIN]['D2RG42']
        assert 'MoveGlobal("D24202","DS8",[936.216])' in got and ('DSQ42M_' in got) == mail, got
        assert 'ActionOverride("DS8",MakeGlobal())' in whole, whole
    # the names a copy wears for one call stay in the list that gives them back
    worn = [f'SetScriptName("{a}","{b}")' for a, b in (('DS9', 'DS9_P1'), ('DS9', 'DS9_P2'), ('DS9_P1', 'DS9'), ('DS9_P2', 'DS9'))]
    w = World({0x42: area}, {'D2RG42': init}, {'G0010001': talk % ('InMyArea("DS8")', '\n      '.join(worn))}, {(0x42, 2)})
    assert 'G0010001' not in w.run()[0], 'the list is left as it is'
    # a state of someone elsewhere is a flag of its place; who walks to whom does so where both can be; the view
    # goes only to one the tests find beside the party
    order = lambda *acts: '\n      '.join(acts)
    asks = talk % ('StateCheck("DS9",8)', order('ActionOverride("DS9",MoveToObject("DS7"))', 'ActionOverride("DS9",MoveToObject(Player1))'))
    sees = lambda test: talk % (test, order('MoveViewObject("DS9",0)'))
    crowd = dict(area, actors=area['actors'] + [actor(7, 5736, 2136, '')])
    w = World({0x42: crowd}, {'D2RG42': init}, {'G0010001': asks}, {(0x42, 2)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    far, room = files['G0010001'], scripts[0x42, 2]['D2RG42']
    assert 'Global("DSS84202_DS9","GLOBAL",1)' in far and 'MoveToObject' not in far and 'DSQ4202_' in far, far
    assert 'StateCheck("DS9",8)\n  !Global("DSS84202_DS9","GLOBAL",1)' in room, room
    assert 'ActionOverride("DS9",MoveToObject("DS7"))' in room and 'MoveToObject(Player1)' not in room, room
    # the wait before a walk to the party stays with the walk (narrator-blocks-go-party)
    pair = 'ActionOverride("DS9",SmallWait(20))', 'ActionOverride("DS9",MoveToObject(Player1))'
    w = World({0x42: crowd}, {'D2RG42': init}, {'G0010001': talk % ('True()', order(*pair, 'ActionOverride("DS9",Attack(Player1))'))}, {(0x42, 2)})
    files, scripts = w.run()
    room = scripts[0x42, 2]['D2RG42']
    for text in (files.get('G0010001', ''), room, scripts[0x42, MAIN]['D2RG42']):
        assert text.count('SmallWait(20)') == text.count('MoveToObject(Player1)'), text
    # X becomes Y where X stands (a TRANSFORM), also where X can be made anew beside someone; its mail is read before
    # the recall that destroys X (D2RG36's Halla never came)
    turn = talk % ('True()', order('ActionOverride("DS9",CreateCreatureObjectOffset("D1C00005",Myself,[0.0]))', 'ActionOverride("DS9",DestroySelf())'))
    back = 'IF\n  Global("X","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    ActionOverride("DS8",CreateCreatureObjectOffset("D1C00009",Myself,[0.0]))\nEND\n'
    for more in '', back:
        w = World({0x42: area}, {'D2RG42': init + '\n' + more}, {'G0010001': turn}, {(0x42, 2)})
        files, scripts = w.run()
        assert not w.problems, dict(w.problems)
        far, room = files['G0010001'], scripts[0x42, 2]['D2RG42']
        assert ('CreateCreature' in far) == bool(more) and far.index('DSQ4202_') < far.index('DSK42_DS9'), far
        assert 0 < room.index('ActionOverride("DS9",CreateCreatureObjectOffset("D1C00005"') < room.index('ActionOverride("DS9",DestroySelf())'), room
    # who is turned into someone and then taken out to the region area is made there, on his cell; the unseen host of a
    # still object (oid below 0) stands in the room under the object's name (D2RG01's Ptar)
    out =turn.replace('ActionOverride("DS9",DestroySelf())', 'MoveGlobal("D2RG42","DS5",[3864.2760])\n      ActionOverride("DS9",DestroySelf())')
    host = dict(actor(-9, 5736, 2088, ''), cre='D2RG4230')
    w = World({0x42: dict(area, actors=[host, area['actors'][1]])},
              {'D2RG42': init, 'D2RG4230': 'IF\n  Exists(Player1[4848.0.6144.4704])\nTHEN\n  RESPONSE #100\n    NoAction()\nEND\n'}, {'G0010001': out.replace('True()', 'InMyArea("DS9")')}, {(0x42, 2)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    far = files['G0010001']
    assert '!Global("DSAT4202_DS9","GLOBAL",2)' in far and 'SetGlobal("DSAT4202_DS9","GLOBAL",2)' in far and 'DSQ4202_' not in far, far
    assert far.index('ImpassableAllowOverlap("D1C00005",[5736.2088],0)') < far.index('MoveGlobal("D2RG42","DS5",[3864.2760])') < far.index('DSK42_DS9'), far
    assert '[48.0.1344.960]' in files['D2RG4230'], files['D2RG4230']
    whole = scripts[0x42, MAIN]['D2RG42']                 # not taken along after all: on to his room
    assert 'Exists("DS5"[4800.1920.6144.2880])' in whole and 'MoveGlobal("D24202","DS5",[936.168])' in whole, whole
    # an object that stands nowhere in the region keeps its transform
    w = World({0x42: area}, {'D2RG42': init + '\n' + back.replace('"DS8"', '"DS77"').replace('C00009', 'C00005')}, {}, {(0x42, 2)})
    whole = w.run()[1][0x42, MAIN]['D2RG42']
    assert 'ActionOverride("DS77",CreateCreatureObjectOffset("D1C00005"' in whole, whole
    for test, shut in (('True()', True), ('GlobalGT("DSRG9_147","MYAREA",0)', False), ('!Range("DS9",27)', True)):
        w = World({0x42: area}, {'D2RG42': init}, {'G0010001': sees(test)}, {(0x42, 2)})
        w.run()
        assert ('meets' in w.problems.get((0x42, 2), {})) == shut, (test, dict(w.problems))
    # the mail's numbers follow the dialogs' names, not the hash seed's order of a set (two builds must give one script)
    names = [f'G{k:03}0001' for k in range(9)]
    call = 'IF\n  Entered(Player1)\nTHEN\n  RESPONSE #100\n' + ''.join(
        f'    ActionOverride(Player1,StartDialogOverride("{n}","DS8"))\n' for n in names) + 'END\n'
    talks = {n: talk % ('True()', f'CreateCreature("D1C00007",[{5700 + k}.2136],0)') for k, n in enumerate(names)}
    for order in names, names[::-1]:                       # nor the order the disk lists the files
        w = World({0x42: dict(area, regions=[{'name': 'Move1', 'type': 0, 'script': 'D2RG4201', 'poly': [[3864, 2760]]}])},
                  {'D2RG42': init, 'D2RG4201': call}, {n: talks[n] for n in order}, {(0x42, 2)})
        files = w.run()[0]
        assert [re.findall(r'DSQ4202_\d+', files[n]) for n in names] == [[f'DSQ4202_{k}'] for k in range(9)], w.mail
    # a still object that another is turned into stays one with a place: the region area asks its flag
    far = 'IF\n  InMyArea("DS9")\nTHEN\n  RESPONSE #100\n    ActionOverride("DS7",CreateCreatureObjectOffset("D1C00009",Myself,[0.0]))\nEND\n'
    w = World({0x42: crowd}, {'D2RG42': init + '\n' + far}, {}, {(0x42, 2)})
    whole = w.run()[1][0x42, MAIN]['D2RG42']
    assert '!Global("DSAT4202_DS9","GLOBAL",2)' in whole and 'InMyArea("DS9")' not in whole, whole
    # a creature that moves itself out of its room goes on with its script there (D2RG01's Soothsurg)
    trip = ''.join(f'IF\n  {q}Exists(Myself[0.2640.6144.4704])\nTHEN\n  RESPONSE #100\n    {a}\nEND\n' for q, a in
                   (('!', 'MoveGlobal("D2RG42",Myself,[3864.2760])'), ('', 'MoveGlobal("D2RG42",Myself,[5736.2136])')))
    w = World({0x42: area}, {'D2RG42': init, 'DS9': trip}, {}, {(0x42, 2)})
    mine = w.run()[0]['DS9']
    assert 'MoveGlobal("D2RG42",Myself,[3864.2760])' in mine and 'MoveGlobal("D24202",Myself,[936.216])' in mine, mine
    assert 'Exists(Myself[0.2640.6144.4704])' in mine, mine
    # DS8 also lives in a region without rooms: there it asks for the DS9 beside it (the yuan-ti of D2RG37, who asked
    # for the halflings in region 01's rooms, and let them go without the scene)
    asks = 'IF\n  InMyArea("DS9")\n  !IsActive("DS9")\nTHEN\n  RESPONSE #100\n    SetGlobal("A","GLOBAL",1)\nEND\n'
    w = World({0x42: area, 0x37: dict(area, script='D2RG37')}, {'D2RG42': init, 'D2RG37': '', 'DS8': asks}, {}, {(0x42, 2)})
    away, beside = sorted(w.blocks(w.run()[0]['DS8'].lstrip('\n'))[-2:], key=lambda b: 'D2RG37' in b)
    assert not w.problems and 'DSAT4202_DS9' in away and 'AreaCheckObject("D2RG42",Myself)' in away, away
    assert '  InMyArea("DS9")\n  !IsActive("DS9")\n  AreaCheckObject("D2RG37",Myself)' in beside and 'DSA' not in beside, beside
    # the start states of a talk held in both regions: one test each, right in both (Matthias lost the kaisharga in the room)
    both = {'G0010001': talk.replace('True()', '\n  InMyArea("DS9")\n  Global("A","GLOBAL",1)\n') % ('True()', 'SetGlobal("A","GLOBAL",2)')}
    w = World({0x42: area, 0x37: dict(area, script='D2RG37')}, {'D2RG42': init, 'D2RG37': ''}, both, {(0x42, 2)})
    first = w.run()[0]['G0010001'].split('THEN BEGIN')[0]
    assert not w.problems and [ln.strip() for ln in first.split('\n')[3:-1]] == [
        'OR(2)', 'AreaCheckObject("D2RG42",Player1)', 'InMyArea("DS9")', 'Global("A","GLOBAL",1)',
        'OR(2)', 'AreaCheckObject("D2RG37",Player1)', '!Global("DSAT4202_DS9","GLOBAL",2)'], first
    # who is taken to a room gets his orders there after he has come (D2RG3B's jann stayed peaceful)
    take = talk % ('True()', '\n      '.join(('Activate("DS8")', 'ChangeEnemyAlly("DS8",255)', 'CreateCreature("D1C00007",[5736.2136],0)',
                                   'MoveGlobal("D2RG42","DS8",[5736.2136])')))
    w = World({0x42: area}, {'D2RG42': init}, {'G0020001': take}, {(0x42, 2)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    near, room = files['G0020001'], scripts[0x42, 2]['D2RG42']
    assert near.index('MoveGlobal("D24202","DS8",[936.216])') < near.index('Activate("DS8")') < near.index('ChangeEnemyAlly("DS8",255)'), near
    w = World({0x42: dict(area, regions=[{'name': 'Move1', 'type': 0, 'script': 'D2RG4201', 'poly': [[3864, 2760]]}])},
              {'D2RG42': init, 'D2RG4201': call.replace(names[0], 'G0020001')}, {'G0020001': take}, {(0x42, 2)})
    got = w.run()[1]
    room = got[0x42, 2]['D2RG42']
    assert 'ActionOverride("DS8",MakeGlobal())' in got[0x42, MAIN]['D2RG42'] and 'MakeGlobal' not in room, room
    assert not w.problems, dict(w.problems)
    gone = call.replace(names[0], 'G0020001').replace('END', '    ActionOverride("DS9",DestroySelf())\nEND')
    w = World({0x42: dict(area, regions=[{'name': 'Move1', 'type': 0, 'script': 'D2RG4201', 'poly': [[3864, 2760]]}])},
              {'D2RG42': init, 'D2RG4201': gone}, {}, {(0x42, 2)})
    assert 'SetGlobal("DSAT4202_DS9","GLOBAL",2)' in w.run()[1][0x42, MAIN]['D2RG4201']
    assert re.search(r'  InMyArea\("DS8"\)\nTHEN\n  RESPONSE #100\n    SetGlobal\("DSQ4202_\d+","GLOBAL",0\)\n    Activate\("DS8"\)\n    ChangeEnemyAlly', room), room
    # a pile of the region area (its variable has its name): only the area it lies in sees it emptied
    pick = ('IF\n  !Contains("DI00005","PK5_1")\n  Global("PK5_1","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
            '    SetGlobal("PK5_1","GLOBAL",1)\nEND\n')
    w = World({0x42: dict(area, containers=[{'name': 'PK5_1', 'x': 3864, 'y': 2760}])}, {'D2RG42': init + '\n' + pick}, {}, {(0x42, 2)})
    scripts = w.run()[1]
    assert not w.problems, dict(w.problems)
    room, whole = scripts[0x42, 2]['D2RG42'], scripts[0x42, MAIN]['D2RG42']
    assert '!Contains("DI00005","PK5_1")' in whole and 'SetGlobal("PK5_1","GLOBAL",1)' in whole, whole
    assert 'PK5_1' not in room, room
    # a creature kept as a still object (doors.SLEEPERS): woken from another room by mail, its end in the same mail;
    # put back where the script runs, and noted as there
    area3a = dict(area, script='D2RG3A', actors=[actor(6540, 1263, 267, ''), actor(8, 2600, 200, 'G0010001')])
    trip = [f'ActionOverride(Player{n},LeaveAreaLUA("D2RG3A","",[2600.900],0))' for n in (1, 2)]
    wake = '\n      '.join(['ActionOverride("DS540",CreateCreatureObjectOffset("D1C06540",Myself,[0.0]))',
                            'ActionOverride("DS6540",CreateCreatureObjectOffset("D1C00540",Myself,[0.0]))',
                            *trip, 'ActionOverride("DS540",DestroySelf())', 'ActionOverride("DS6540",DestroySelf())'])
    w = World({0x3A: area3a}, {'D2RG3A': init.replace('D2RG42', 'D2RG3A').replace('1066', '1058')},
              {'G0010001': talk % ('InMyArea("DS6540")', wake)}, {(0x3A, 0)})
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    far, room = files['G0010001'], scripts[0x3A, 0]['D2RG3A']
    assert '!Global("DSAT3A00_DS6540","GLOBAL",2)' in far and 'SetGlobal("DSAT3A00_DS6540","GLOBAL",1)' in far, far
    assert '"DS6540"' not in far and 'DSK3A' not in far and \
        far.index('D1C06540') < far.index('ActionOverride("DS540",DestroySelf())') < far.index('LeaveAreaLUA'), far
    assert room.index('ActionOverride("DS6540",CreateCreature') < room.index('ActionOverride("DS6540",DestroySelf())'), room
    # its copies wake with names of their own, so that all of them lie down again; not when a trigger asks for one
    twice = dict(area3a, actors=area3a['actors'] + [dict(actor(6540, 1400, 267, ''), script_name='DS6540_2')])
    w = World({0x3A: twice}, {}, {}, {(0x3A, 0)})
    down = '    ActionOverride("DS540",CreateCreatureObjectOffset("D1C06540",Myself,[0.0]))\n    ActionOverride("DS540",DestroySelf())\n'
    up = '    ActionOverride("DS6540_2",CreateCreatureObjectOffset("D1C00540",Myself,[0.0]))\n'
    for more, named in (('', True), ('  InMyArea("DS540")\n', False)):
        texts = {'G0010001': more + down + up}
        made = woken_names(w, texts, {})
        got = texts['G0010001']
        assert made == ([(540, 2), (6540, 2)] if named else []), made
        assert (got.count('"DS540_2"') == 2) == named and (got != more + down + up) == named, got
        assert not named or '"DS540_2",CreateCreatureObjectOffset("D1CB6540"' in got and \
            '"DS6540_2",CreateCreatureObjectOffset("D1CB0540"' in got and 'SetScriptName' not in got, got
    # a creature that can stand in two places turns its own side at once, and by mail for a copy in the other place
    pair = dict(area, script='D2RG3A', actors=[actor(8, 1263, 267, ''), actor(8, 2600, 200, '')])
    w = World({0x3A: pair}, {'D2RG3A': init.replace('D2RG42', 'D2RG3A').replace('1066', '1058'),
                             'DS8': 'IF\n  See(Player1)\nTHEN\n  RESPONSE #100\n    ChangeEnemyAlly("DS8",255)\nEND\n'}, {}, {(0x3A, 0)})
    own = w.run()[0]['DS8']
    assert own.index('ChangeEnemyAlly("DS8",255)') and own.count('SetGlobal("DSQ3A') == 2, own
    # two rooms side by side: ground between them joins them, a wall does not, nor its fog face (value 8)
    import numpy as np
    import rgn2area
    pair = [submaps.SubMap((0, 0, 2, 2), (), (), ((16, 16),), ()), submaps.SubMap((2, 0, 2, 2), (), (), ((48, 16),), ())]
    for v, joined in ((1, True), (0, False), (rgn2area.FOG_FACE, False)):
        sr = np.ones((8, 12), int)
        sr[:, 6] = v
        assert bool(walks(sr, pair, (0, 0, 64, 32))[0]) == joined, v
    # a region script that jumps the party to someone in a room: the area script takes it there
    pull = 'IF\n  Entered(Player1)\nTHEN\n  RESPONSE #100\n' + ''.join(f'    ActionOverride(Player{k},JumpToObject("DS9"))\n' for k in (1, 2)) + 'END\n'
    exits = {'name': 'Move1', 'type': 0, 'script': 'D2RG4200', 'poly': [[0, 96], [48, 96], [48, 144], [0, 144]]}
    w = World({0x42: dict(area, regions=[exits])}, {'D2RG42': init, 'D2RG4200': pull}, {}, {(0x42, 2)})
    whole = w.run()[1][0x42, MAIN]
    assert not w.problems and 'SetGlobal("DSJ42_DS9","GLOBAL",1)' in whole['D2RG4200'], whole['D2RG4200']
    assert 'ActionOverride(Player2,LeaveAreaLUA("D24202","",[936.168],0))' in whole['D2RG42'], whole['D2RG42']
    # orders to copies made in one list go where each copy was made
    two = init.replace('    SetGlobal(', '    CreateCreature("D1C00006",[3864.2760],0)\n    SetScriptName("DS6","DS6_2")\n    ChangeEnemyAlly("DS6",255)\n'
                       '    ChangeEnemyAlly("DS6_2",255)\n    SetGlobal(', 1)
    got = World({0x42: area}, {'D2RG42': two}, {}, {(0x42, 2)}).run()[1]
    room, whole = got[0x42, 2]['D2RG42'], got[0x42, MAIN]['D2RG42']
    assert 'ChangeEnemyAlly("DS6",255)' in room and '"DS6_2"' not in room and 'ChangeEnemyAlly("DS6_2",255)' in whole, (room, whole)
    # a list that renames someone it did not make (DS2's DS209: SetScriptName("DS3","DS3_GONE")) keeps the line
    gone = 'IF\n  True()\nTHEN\n  RESPONSE #100\n    SetScriptName("DS6","DS6_GONE")\nEND\n'
    w = World({0x42: area}, {'D2RG42': init, 'D2RG4200': gone}, {}, {(0x42, 2)})
    assert w.actions(['SetScriptName("DS6","DS6_GONE")'], {(0x42, 2)}, 'D2RG4200') == ['SetScriptName("DS6","DS6_GONE")']
    # a DS1 part of two rects: the corner of their box that neither holds is the region's, and its pad scripts divide
    assert [submaps.room_at(0x2B, x, y, 'ds1') for x, y in ((104, 20), (121, 91), (104, 60), (16, 5))] == [0, 0, None, None]
    move = lambda n, x, y: {'name': n, 'type': 0, 'script': 'D1RG2B0E', 'poly': [[x, y], [x + 48, y], [x + 48, y + 48], [x, y + 48]]}
    pad = '\n\n'.join('IF\n  Entered(Player1)\n  %sExists(LastTrigger[0.0.2400.4560])\nTHEN\n  RESPONSE #100\n'
                      '    ActionOverride(Player1,LeaveAreaLUA("D1RG2B","",[%s],0))\nEND' % q for q in (('', '5832.4248'), ('!', '792.264')))
    door = 'IF\n  Global("TQ1359","GLOBAL",1)\n  OpenState("DR1359",TRUE)\nTHEN\n  RESPONSE #100\n    CloseDoor("DR1359")\nEND\n'
    area = {'crop': (0, 48, 2048, 1568), 'script': 'D1RG2B', 'containers': [], 'regions': [move('Move15', 744, 96), move('Move16', 5808, 4320)],
            'actors': [actor(237, 5700, 351, '')], 'doors': [{'name': 'DR1359', 'open': [], 'closed': [[5565, 441], [5778, 585]]}]}
    w = World({0x2B: area}, {'D1RG2B': door, 'D1RG2B0E': pad}, {}, {(0x2B, 0)}, game='ds1')
    scripts = w.run()[1]
    assert not w.problems, dict(w.problems)
    room, whole = scripts[0x2B, 0], scripts[0x2B, MAIN]
    assert 'LeaveAreaLUA("D12B00","",[1032.4248],0)' in whole['D1RG2B0E'], whole['D1RG2B0E']
    assert 'D12B00' not in room['D1RG2B0E'] and 'LeaveAreaLUA("D1RG2B","",[792.264],0)' in room['D1RG2B0E'], room['D1RG2B0E']
    assert 'DR1359' in room['D1RG2B'] and 'DR1359' not in whole['D1RG2B'], whole['D1RG2B']
    # someone whose own script walks out of a house of a street map leaves by its doorway
    walk = 'IF\n  ActionListEmpty()\nTHEN\n  RESPONSE #100\n    ActionOverride("DS118",MoveToPoint([3144.3384]))\nEND\n'
    area = {'crop': (80, 0, 2048, 1568), 'script': 'D1RG03', 'containers': [], 'regions': [], 'doors': [], 'actors': [actor(118, 4440, 1617, '')]}
    w = World({3: area}, {'D1RG03': '', 'DS118': walk}, {}, {(3, 2)}, game='ds1')
    files, scripts = w.run()
    assert not w.problems and 'MoveToPoint([408.696])' in files['DS118'] and 'MoveToPoint([3144.3384])' in files['DS118'], files
    assert 'MoveGlobal("D1RG03","DS118",[4488.2376])' in scripts[3, 2]['D1RG03'], scripts[3, 2]
    # a part one walks into (1D's terrace): an order for a guard placed out there is mailed even in a list that makes
    # another copy, "in this region" holds in both areas, and the openings belong to the exits, not to go_on
    part, at = submaps.PARTS[0x1D][0], lambda x, y: ((x - 0) * CELL, (y - 1) * CELL)
    guard = lambda n, x, y: dict(actor(55, *at(x, y), ''), script_name=n)
    area = {'crop': (0, 16, 2048, 1568), 'script': 'D1RG1D', 'doors': [], 'containers': [], 'regions': [],
            'actors': [guard('', 5, 15), guard('DS55_6', 84, 60)]}
    hunt = ('IF\n  Global("X","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    CreateCreature("D1C00055",[2424.3816],0)\n'
            '    ActionOverride("DS55",Attack(Player1))\n    ActionOverride("DS55_6",Attack(Player1))\nEND\n')
    near = 'IF\n  See(Player1)\n  %sAreaCheckObject("D1RG1D",Player1)\nTHEN\n  RESPONSE #100\n    Enemy()\nEND\n'
    w = World({0x1D: area}, {'D1RG1D': hunt, 'DS55': near % '' + near % '!'}, {}, {(0x1D, 0)}, {(0x1D, 0): (100, 100)}, game='ds1')
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    assert list(w.mail[0x1D, 0]) == [('ActionOverride("DS55_6",Attack(Player1))',)], dict(w.mail)
    either = '  AreaCheckObject("D11D00",Player1)\n  AreaCheckObject("D1RG1D",Player1)\n'
    assert '  OR(2)\n' + either in files['DS55'] and either.replace('  A', '  !A') in files['DS55'], files['DS55']
    assert '!Exists(Player1[3792.1728.3984.1920])' in scripts[0x1D, MAIN]['D1RG1D'], scripts[0x1D, MAIN]['D1RG1D']
    # DS2's rooms alike: a creature script asks for its room and the region area; another region's test stays
    w = World({}, {}, {}, {(0x3E, 0)}, {}, game='ds2')
    test = 'IF\n  %sAreaCheckObject("D2RG3E",Player1)\nTHEN\n  RESPONSE #100\n    Enemy()\nEND\n'
    both, ways = {(0x3E, 0), (0x3E, MAIN)}, ('  AreaCheckObject("D23E00",Player1)\n', '  AreaCheckObject("D2RG3E",Player1)\n')
    assert w.script(test % '', both, 'DS124') == 'IF\n  OR(2)\n' + ''.join(ways) + test.split('\n', 2)[2], w.script(test % '', both, 'DS124')
    out = w.script(test % '!', both, 'DS124')
    assert ''.join(ways).replace('  A', '  !A') in out and 'OR(' not in out, out
    assert w.script(test % '', {(0x3D, MAIN)}, 'DS124') == test % ''
    # and a room's copy of the area script leaves out the init's blocks, not each block that asks for the region
    assert not w.of_init(0x3E, test % '') and not w.of_init(0x3E, test % '!')
    for tests in ('  !Global("DS_AREA","GLOBAL",1062)\n  ', '  Global("DS_AREA","GLOBAL",1062)\n  '):
        assert w.of_init(0x3E, (test % '').replace('IF\n  ', 'IF\n' + tests)), tests
    # a block that ends in its own False() works by its conditions (bafbuild.mirror_blocks): it stays, with a guard
    # before them where the places differ; one that gets a False() here goes
    quiet = 'IF\n%s  Global("V","LOCALS",0)\n  TriggerSetGlobal("LOCALSV",1)\n  False()\nTHEN\n  RESPONSE #100\n    NoAction()\nEND\n'
    w = World({0x1D: area}, {'D1RG1D': hunt, 'DS55': quiet % ''}, {}, {(0x1D, 0)}, {(0x1D, 0): (100, 100)}, game='ds1')
    out = w.script(quiet % '', {(0x1D, 0), (0x1D, MAIN)}, 'DS55')
    assert out == quiet % '', out
    boxed = quiet % '  Exists(Player1[4800.3000.5000.3500])\n'
    out = w.script(boxed, {(0x1D, 0)}, 'DS55')
    assert out.count('  False()\n') == 1 and 'TriggerSetGlobal' in out, out
    boxed = quiet % '  Exists(Player1[0.0.16.16])\n'
    assert w.script(boxed, {(0x1D, 0)}, 'DS55') == '', w.script(boxed, {(0x1D, 0)}, 'DS55')
    w.each = lambda work, ctx: [({c}, work(ctx)) for c in sorted(ctx, key=str)]
    out = w.script(quiet % '', {(0x1D, 0), (0x1D, MAIN)}, 'DS55')
    assert out.count('IF\n  AreaCheckObject("D1') == 2 and not re.search(r'False\(\)\n  A', out), out
    # a creature's move box (1D's Move8C) sees only who is in its own area, and its script outlives the exits' ones
    enter = ''.join(f'IF\n  Entered("{n}")\nTHEN\n  RESPONSE #100\n    SetGlobal("M{n}","LOCALS",1)\nEND\n' for n in ('DS55', 'DS55_6'))
    box = {'name': 'Move8C', 'type': 0, 'script': 'D1RG1DW1', 'poly': [[1584, 2016], [1680, 2016], [1680, 2064], [1584, 2064]]}
    w = World({0x1D: dict(area, regions=[box])}, {'D1RG1D': hunt, 'D1RG1DW1': enter}, {}, {(0x1D, 0)}, {(0x1D, 0): (100, 100)}, game='ds1')
    scripts = w.run()[1]
    assert not w.problems, dict(w.problems)
    assert scripts[0x1D, MAIN].get('D1RG1DW1', enter).split() == enter.split(), scripts[0x1D, MAIN]
    # a creature on the box in an opening (Move11C) that is ordered on to the terrace leaves the castle for it; one
    # that gets the order elsewhere in the castle stays. Two copies that cross before the party comes count as two
    step = 'IF\n  Global("MB55","LOCALS",1)\nTHEN\n  RESPONSE #100\n    ActionOverride("DS55",MoveToPoint([4824.3576]))\n    ForceAIScript("DSFLEE","DS55",7)\nEND\n'
    count = 'IF\n  Die()\nTHEN\n  RESPONSE #100\n    IncrementGlobal("DSAL55","MYAREA",-1)\nEND\n'
    door = {'name': 'Move11C', 'type': 0, 'script': 'D1RG1DW2', 'poly': [[3312, 3600], [3360, 3600], [3360, 3792], [3312, 3792]]}
    w = World({0x1D: dict(area, regions=[box, door])}, {'D1RG1D': hunt, 'D1RG1DW1': step, 'D1RG1DW2': step + step.replace('MB55', 'MB55_2').replace('"DS55"', '"DS55_2"'),
                                                        'DS55': count}, {},
              {(0x1D, 0)}, {(0x1D, 0): (100, 100)}, game='ds1')
    scripts = w.run()[1]
    assert not w.problems, dict(w.problems)
    out = scripts[0x1D, MAIN]['D1RG1DW2']
    assert 'MoveGlobal("D11D00","DS55",[1752.3576])' in out and 'IncrementGlobal("DSAL55","MYAREA",-1)' in out, out
    assert out.index('ForceAIScript("DSFLEE","DS55",7)') < out.index('MoveGlobal("D11D00","DS55",'), out     # while he is here
    assert ('IncrementGlobal("DSAL55","MYAREA",1)',) in w.mail[0x1D, 0], dict(w.mail)
    k = w.mail[0x1D, 0]['IncrementGlobal("DSAL55","MYAREA",1)',]
    assert 'MoveGlobal("D11D00","DS55_2",[1752.3576])' in out and out.count(f'IncrementGlobal("DSQ1D00_{k}","GLOBAL",1)') == 2, out
    office = w.post_office(0x1D, 0)
    assert f'GlobalGT("DSQ1D00_{k}","GLOBAL",0)' in office and f'IncrementGlobal("DSQ1D00_{k}","GLOBAL",-1)' in office, office
    assert f'SetGlobal("DSQ1D00_{k}"' not in office + out, office
    assert 'MoveGlobal(' not in scripts[0x1D, MAIN]['D1RG1DW1'], scripts[0x1D, MAIN]['D1RG1DW1']
    # "is another one left" asks for the copies of both places.
    # Who crosses or is recalled leaves the counts he is in
    near = 'IF\n  !Die()\nTHEN\n  RESPONSE #100\n    IncrementGlobal("DSAL55","MYAREA",1)\n    IncrementGlobal("DSRG55_57","MYAREA",1)\nEND\n'
    last = 'IF\n  Die()\n  %sGlobalGT("DSAL55","MYAREA",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("GF067","GLOBAL",0)\nEND\n'
    gone = 'IF\n  Global("Y","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    ActionOverride("DS55",DestroySelf())\n    ActionOverride("DS55_6",DestroySelf())\nEND\n'
    w = World({0x1D: dict(area, regions=[door])}, {'D1RG1D': hunt + gone, 'D1RG1DW2': step, 'DS55': near + last % '' + last % '!'},
              {}, {(0x1D, 0)}, {(0x1D, 0): (100, 100)}, game='ds1')
    files, scripts = w.run()
    assert not w.problems, dict(w.problems)
    # unread mail that makes one who is recalled since: marked before the recall, read before it, without his orders
    office, marks = w.post_office(0x1D, MAIN), 0
    for (_, p), mail in w.mail.items():
        for acts, k in mail.items():
            if any('C00055"' in a for a in acts):
                q, office = f'DSQ1D{"M" if p is MAIN else "00"}_{k}', w.post_office(0x1D, p)
                old = office.index(f'  GlobalGT("{q}","GLOBAL",1)\n')
                assert old < office.index('  GlobalsGT("DSK1D_DS55"') < office.index(f'  Global("{q}","GLOBAL",1)\n'), office
                assert 'CreateCreature("D1C00055"' in office[old:].split('END')[0] and 'Attack' not in office[old:].split('END')[0], office
                marks += scripts[0x1D, MAIN]['D1RG1D'].count(f'    GlobalShL("{q}","GLOBAL",1)\n')
    assert marks, scripts[0x1D, MAIN]['D1RG1D']
    assert '  OR(2)\n  GlobalGT("DSAL55","MYAREA",1)\n  GlobalGT("DSAO55","MYAREA",0)\n' in files['DS55'], files['DS55']
    assert '  !GlobalGT("DSAL55","MYAREA",1)\n  !GlobalGT("DSAO55","MYAREA",0)\n' in files['DS55'], files['DS55']
    for p, other in ((MAIN, '1D00'), (0, '1DM')):
        out = scripts[0x1D, p]['D1RG1D']
        assert f'  !Global("DSAL{other}_DS55","GLOBAL",2)\n  !Global("DSAO55","MYAREA",1)\n' in out, out     # as placed: there
        assert f'    SetGlobal("DSAL{other}_DS55","GLOBAL",2)\n    IncrementGlobal("DSK1D_DS55","GLOBAL",1)\n' in re.sub('    GlobalShL.*\n', '', out), out
        assert 'GlobalsGT("DSK1D_DS55_6",' in out and '  NextTriggerObject("DS55_6")\n  TriggerSetGlobal("LOCALSDSAL55",0)\n' in out, out
    out = scripts[0x1D, MAIN]['D1RG1DW2']
    assert out.index('TriggerSetGlobal("LOCALSDSRG55_57",2)') < out.index('MoveGlobal(') and 'LOCALSDSAL55' not in out, out
    assert 'SetGlobal("DSAL1D00_DS55","GLOBAL",1)' in out, out
    assert '  Global("DSRG55_57","LOCALS",2)\n' in scripts[0x1D, 0]['D1RG1D'], scripts[0x1D, 0]['D1RG1D']
    here, there = (types.SimpleNamespace(name=n, regions=list(q)) for n, q in (('D1RG1D', [box]), ('D11D00', [])))
    texts = write_links(w, (0x1D, 0), part.links, here, there)
    used = [x['script'] for x in here.regions + there.regions]
    assert len(texts) == 4 * len(part.links) and len(used) == len(set(used)) == len(texts) + 1, used
    for r, parts in submaps.PARTS.items():                 # nobody arrives in an exit, and each cell is ground there
        for p in parts:
            held = lambda q, cells: any(submaps._inside(c, q) for c in cells)
            for link in p.links:
                assert held(link.to_part, p.rects) and not held(link.to_region, p.rects), link
                assert not held(link.to_part, [k.back for k in p.links]) and not held(link.to_region, [k.out for k in p.links]), link
    # the cave mouth of D2RG41's main island lies in the border of room 4: who stands there is not taken to room 4
    w = World({0x41: {'crop': (0, 0, 2048, 1568), 'script': 'D2RG41', 'doors': [], 'containers': [], 'regions': [], 'actors': []}},
              {'D2RG41': init}, {}, {(0x41, 4)}, {(0x41, 4): (904, 882)})
    assert '  !Exists(Player1[3120.1392.3456.1920])\n' in w.go_on(0x41, 'D2RG41', ()), w.go_on(0x41, 'D2RG41', ())
    # what the region area loses: the open room's cells, but not the picture of a strip another room shares, nor the
    # ground where a party lands (an arrival, the room's Entry); what lies in no room goes too, but for the edge of a
    # room that stays
    area = {'crop': (0, 0, 2048, 1568), 'script': 'D2RG42', 'doors': [], 'containers': [], 'regions': [], 'actors': []}
    w = World({0x42: area}, {'D2RG42': init}, {}, {(0x42, 2)}, {(0x42, 2): (600, 600)})
    w.arrivals = {0x42: {(5736, 2088)}}
    rects, walls, _, stand = room_cut(w, 0x42, [('Entry', 3864, 2760, 0)])
    held = lambda c, cells: any(submaps._inside(q, c) for q in cells)
    at = lambda x, y: submaps.room_at(0x42, x, y)
    edge = lambda x, y: any(at(x + i, y + j) not in (None, 2) for i in (-1, 0, 1) for j in (-1, 0, 1))
    assert all(held((x, y), rects) == (at(x, y) == 2 or at(x, y) is None and not edge(x, y)) for x in range(128) for y in range(98)), rects
    assert sorted(stand) == [(110, 50, 5, 5), (117, 41, 5, 5)] and not walls, (stand, walls)
    w = World({0x39: dict(area, script='D2RG39')}, {}, {}, {k for k in submaps.OPEN_ROOMS if k[0] == 0x39})
    w.arrivals = {}
    rects, walls, _, stand = room_cut(w, 0x39)             # the corridor 0,31+128,20 keeps its lower wall, rows 49 and 50
    assert walls and all(y >= 49 and y + h <= 51 for _, y, _, h in walls) and not stand, walls
    # a DS1 part keeps the ground where the party lands too (the well of Teaquetzl leads to cell 120,7 of D1RG2D)
    w = World({0x2D: {'crop': (16, 32, 2000, 1568), 'script': 'D1RG2D', 'doors': [], 'containers': [], 'regions': [], 'actors': []}},
              {'D1RG2D': '', 'D1RG0B01': 'IF\n  True()\nTHEN\n  RESPONSE #100\n    ActionOverride(Player1,LeaveAreaLUA("D1RG2D","",[5736.264],0))\nEND\n'},
              {}, {(0x2D, 0)}, {(0x2D, 0): (552, 354)}, 'ds1')
    w.run()
    stand = landings(w, 0x2D, lambda x, y: any(submaps._inside(q, (x, y)) for q in submaps.PARTS[0x2D][0].rects))
    assert held((120, 7), stand) and not held((67, 49), stand), stand
    # the heart on the centre circle: Tynan (DS225), in the room, is not near
    w.homes[0x2D]['DS225'] = {0}
    got = w.apart([['NextTriggerObject("DS225")\n!Range(Player1,18)', 'StateCheck("DS225",2048)']], {(0x2D, MAIN)})
    assert got == [['NextTriggerObject("DS225")\n!Range(Player1,18)', 'StateCheck("DS225",2048)', '!InMyArea("DS225") ']], got
    far = 'IF\n  NextTriggerObject("DS225")\n  !Range(Player1,18)\nTHEN\n  RESPONSE #100\n%sEND\n'
    got = [w.script(far % act, {(0x2D, MAIN)}, 'D1RG2D') for act in ('    PlaySong(1)\n', '')]
    assert '!InMyArea("DS225")' in got[0] and '!InMyArea' not in got[1], got      # a block that does nothing holds nothing back
    for p, name in ((MAIN, 'D1RG2D'), (0, 'D12D00')):      # a dead companion's body alone runs no script
        w = World({0x2D: {'crop': (16, 32, 2000, 1568), 'script': 'D1RG2D', 'doors': [], 'containers': [], 'regions': [], 'actors': []}},
                  {'D1RG2D': 'IF\n  True()\nTHEN\n  RESPONSE #100\n    Continue()\nEND\n'}, {}, {(0x2D, 0)}, {(0x2D, 0): (552, 354)}, 'ds1')
        got = w.run()[1][0x2D, p]['D1RG2D']
        assert got.startswith(f'// only the dead are left here\nIF\n  !AreaCheckObject("{name}",Player1)\n  OR(2)\n') and \
            got.split('END')[0].count('StateCheck(Player') == 3, got
    print('submap_rooms selftest ok')


if __name__ == '__main__':
    args = sys.argv[1:]
    sys.exit(selftest() if args == ['--selftest'] else report(*args[:1] or [paths.DS2_SRCDIR]))
