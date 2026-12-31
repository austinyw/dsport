"""DS2's NPC day schedule (GPL 196/197, regions 61 and 62) as area blocks (task ds2-npc-schedule-gpl196).

GPL 197@0x0001 is the clock tick of regions 61/62: gnum[111] and gnum[109] count to 60, gnum[110] is the hour. Every
third hour GPL 196@0x005e gives eight NPCs a place for that hour; the place is kept in a gnum per NPC (NPCS):
  0 none, 900 + n on the way to place n, 100 * n at place n (GPL 196@0x0c14, their NOORDERS handler, on arrival),
  1000 taken off the schedule by the story.
An NPC in the party's region walks to its cell there, or to the way out when its place is in the other region (the exit
box's handler, GPL 218@0x05bd / 228@0x059d, stores whoever is not the party). Once per 60 ticks GPL 197@0x06bc brings in
one NPC that is on its way to a place in the party's region but not there: CLONE at the entrance, GOXY to its cell.

Walked statically this needs values the walker loses (lnum = gnum / 100, eight 8-way switches in a row), so the calls
only leave a request, and `area_blocks` of the two regions carry it out on the next script pass:
  DSNHR = the hour (a copy of gnum[110]): GPL 196@0x005e; -1: go on to the next hour with places (first_step)
  DSNIN = object id: GPL 197@0x06bc brings that NPC in
Only the area Player1 is in carries them out (`area_blocks`, `mine`).
The cells, places and regions are not written down here: `run` executes the GPL code itself with every input known
(region, hour, place, who is present), and the blocks are made of what it did.
"""
import re
import gplir
from translate import core as C

STEP = (196, 0x005e)                # the hour's places
TICK, TICK_HOURS = 197, 0x0129      # CALL_LOCAL in GPL 197: `for h in 3, 6 .. 24: if gnum[110] == h: 196@0x005e`
FIRST = (211, 0x1f3e, 0x1f52)       # after the meeting: hours go on until gnum[106] has a place (first_step)
NEXT_HOUR, WAITED = -1, 106
ENTER = 0x06bc                      # CALL_LOCAL in GPL 197: bring in object lnum[2]
ENTER_WHO = ('var', 'lnum', 2)
ON_ARRIVAL = (196, 0x0c14)          # the NPCs' NOORDERS handler
ARRIVED = (196, 0x0c1b)             # in it, after it took itself off
# An empty queue does not mean that the walk is over: the ActionOverride by which the area script notes the NPC's cell
# for his dialogs (DSCMX_*) drops MoveToPoint from it, and he walks on. 10 = the walking stance
STANDS = '!AnimState(Myself,10)'
HOUR = ('var', 'gnum', 110)
OLD_HALF = ('var', 'gflag', 442)    # region 61: which half the party is in
REGIONS = (61, 62)
HOURS = range(3, 25, 3)
# The clock's rate (task ds2-schedule-clock-rate). DS2 runs the tick handler once per pass of its unlimited main loop:
# 530-620 times a second at GOG's speed, about 7 seconds an hour. Here a run that ends a minute takes about that long,
# so every run is a minute's end. MINUTES of them are an hour, not 1: a walk that takes an NPC 3-4 seconds in DS2 takes
# 45-80 here, and the minutes bring the (up to eight) NPCs in one by one. In a shorter step (3 hours) they would be
# sent on before they reach their places. {address in GPL 197: (counter gnum, limit in DS, limit here)}
MINUTES = 5
CLOCK = {0x0004: (111, 60, 1), 0x0035: (109, 60, MINUTES)}
# Some walks need more (task ds2-schedule-hour-too-short: up to 140 seconds from the entrance, and the first step after
# the meeting has two hours, not three): the last STAY minutes before an hour with places do not begin while an NPC in the
# party's region is on its way, so it also stands at its place for a while. The clock waits HOLD minutes at most: an NPC
# held up for good must not stop the shops' orders. Ten were too few for the walk to cell 92,41 in the upper city's own
# area D23D00: it takes about 1080 ticks, ten held minutes there 520 (ds2-rooms-joined-ground).
STAY, HOLD = 2, 20
NPCS = {73: 102, 61: 104, 65: 105, 64: 106, 63: 103, 71: 107, 72: 108, 66: 100}    # object -> its place gnum
OFF = 1000                          # off the schedule
PLACES = range(1, 6)
VAR_HOUR, VAR_ENTER, VAR_HELD = 'DSNHR', 'DSNIN', 'DSNWT'
ROLLS = ((0.0, 0.66), (0.33, 0.0), (0.66, 0.99), (0.99, 0.33))    # samples of a random cell (two RANDs in a row)
STORE = 255
TOWNSFOLK = (128, 129, 130)


def place_var(oid):
    return C.var_name('gnum', NPCS[oid], None)


def leave_var(oid):
    return f'DSNGO{oid}'


def stored_var(oid):
    """1 once the NPC was stored: from then on it is fetched, not created again."""
    return f'DSNST{oid}'


def _fetch(acts, area, oid):
    """Entry actions `acts` with the stored creature brought back in place of a new one: a second creature of the name
    would leave the walk order (and every other use of the name) with the hidden first one."""
    out = []
    for a in acts:
        m = re.match(r'CreateCreature\("[^"]*",(\[[\d.]+\]),', a)
        name = C.obj_script_name(oid)
        out += [f'MoveGlobal("{area}","{name}",{m[1]})', f'Activate("{name}")'] if m else [a]
    return out


class Run:
    """GPL code executed with every input known. `events`: (what, oid, x, y) of GOXY / CLONE / NOORDERS."""

    def __init__(self, chunk, gnum, gname, gflag=None, lnum=None, present=(), roll=(0.0, 0.0)):
        self.ch, self.gnum, self.gname, self.gflag = chunk, dict(gnum), dict(gname), dict(gflag or {})
        self.lnum, self.lflag, self.present = dict(lnum or {}), {}, present
        self.roll, self.rolled, self.events = roll, 0, []

    def store(self, var):
        return {'gnum': self.gnum, 'gname': self.gname, 'gflag': self.gflag, 'lnum': self.lnum,
                'lflag': self.lflag}[var[1]]

    def value(self, e):
        t = e[0]
        if t == 'num':
            return e[1]
        if t == 'name':
            return abs(e[1])
        if t == 'accum':
            return self.accum
        if t == 'var':
            return self.store(e)[e[2]] if e[1] in ('gnum', 'gname', 'gflag') else self.store(e).get(e[2], 0)
        if t == 'call':
            ins = e[1]
            if ins.name == 'RAND':
                self.rolled += 1
                return int(self.roll[(self.rolled - 1) % 2] * (self.value(ins.args[0]) + 1))
            if ins.name in ('NAMETONUM', 'NUMTONAME'):
                return self.value(ins.args[0])
            if ins.name == 'RANGE':                      # its match becomes "other" (gname[8])
                self.gname[C.REG_OTHER] = self.value(ins.args[1])
                return 10 if self.gname[C.REG_OTHER] in self.present else 999
        if t == 'bin':
            items = e[1]
            v = self.value(items[0])
            for i in range(1, len(items), 2):
                w = self.value(items[i + 1])
                v = self.apply(v, items[i], w)
            return v
        raise ValueError(f'schedule: no value for {e}')

    @staticmethod
    def apply(a, op, b):
        return int({'+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b, '/': lambda: a // b,
                    '==': lambda: a == b, '!=': lambda: a != b, '<': lambda: a < b, '>': lambda: a > b,
                    '<=': lambda: a <= b, '>=': lambda: a >= b, '&&': lambda: bool(a) and bool(b),
                    '||': lambda: bool(a) or bool(b)}[op]())

    def run(self, addr):
        stack, cmp_ = [], None
        for _ in range(5000):
            ins = self.ch.ins[self.ch.index(addr)]
            n, addr = ins.name, addr + ins.size
            if n == 'ACCUM':
                self.accum = self.value(ins.args[0])
            elif n == 'IF':
                if not self.accum:
                    addr = gplir.addr_of(ins.args[0])
                    if self.ch.ins[self.ch.index(addr)].name == 'ELSE':
                        addr += self.ch.ins[self.ch.index(addr)].size
            elif n == 'ELSE':
                addr = gplir.addr_of(ins.args[0])
            elif n == 'COMPARE':
                cmp_ = [self.value(ins.args[0]), False]
            elif n == 'IFCOMPARE':
                if cmp_[1] or self.value(ins.args[0]) != cmp_[0]:
                    addr = gplir.addr_of(ins.args[1])
                else:
                    cmp_[1] = True
            elif n == 'SET':
                self.store(ins.args[0])[ins.args[0][2]] = self.value(ins.args[1])
            elif n in ('WORD/=', 'WORD*='):
                s = self.store(ins.args[0])
                s[ins.args[0][2]] = self.apply(s[ins.args[0][2]], n[4], self.value(ins.args[1]))
            elif n == 'GETXY':
                pass                                     # gname[1]/[2] are inputs
            elif n == 'GOXY':
                x, y, who = (self.value(a) for a in ins.args[:3])
                self.events.append(('GOXY', who, x, y))
            elif n == 'CLONE':
                who, _count, x, y = (self.value(a) for a in ins.args[:4])
                self.gname[C.REG_OTHER] = who
                self.events.append(('CLONE', who, x, y))
            elif n == 'CREATE_NOORDERS_TRIGGER':
                self.events.append(('NOORDERS', self.value(ins.args[2]), self.value(ins.args[0]),
                                    self.value(ins.args[1])))
            elif n == 'CALL_LOCAL':
                stack.append(addr); addr = gplir.addr_of(ins.args[0])
            elif n in ('LOCAL_RET', 'END_FUNCTION', 'EXIT_GPL'):
                if n != 'LOCAL_RET' or not stack:
                    return self
                addr = stack.pop()
            elif n not in ('ENDIF', 'CMPEND'):
                raise ValueError(f'schedule: {ins} is not part of the schedule')
        raise ValueError('schedule: endless')


def hour_step(chunk, region, hour, place=0, present=True, y=0):
    """GPL 196@0x005e at `hour` with the party in `region` -> (events by NPC for each roll, places after)."""
    out = []
    for roll in ROLLS:
        r = Run(chunk, {**{g: place for g in NPCS.values()}, HOUR[2]: hour},
                {C.REG_REGION: region, 2: y, 5: 0}, present=NPCS if present else (), roll=roll).run(STEP[1])
        out.append(r)
    ev = {o: [tuple(e for e in r.events if e[1] == o) for r in out] for o in NPCS}
    return ev, {o: out[0].gnum[g] for o, g in NPCS.items()}


def enter_step(chunk, region, oid, place, half):
    """GPL 197@0x06bc for NPC `oid` on its way to `place` -> events for each roll."""
    return [tuple(Run(chunk, {**{g: OFF for g in NPCS.values()}, NPCS[oid]: 900 + place}, {C.REG_REGION: region},
                      gflag={OLD_HALF[2]: half}, lnum={ENTER_WHO[2]: oid}, roll=roll).run(ENTER).events)
            for roll in ROLLS]


def active(ctx):
    return getattr(ctx, 'game', 'ds1') == 'ds2'


def clock(ch):
    """GPL 197 (a decoded chunk) with the port's limits in the tick handler's two counters; other chunks as they are."""
    if (ch.tag, ch.num) == ('GPL ', TICK) and C.GAME == 'ds2':
        for addr, (n, limit, here) in CLOCK.items():
            k = ch.index(addr)
            test = lambda lim: ('bin', (('var', 'gnum', n), '<', ('num', lim)))
            if k is None or ch.ins[k].name != 'ACCUM' or list(ch.ins[k].args) != [test(limit)]:
                raise ValueError(f'schedule: GPL {TICK}@{addr:#06x} is not the test of gnum[{n}]')
            ch.ins[k] = C._instr_like(ch.ins[k], 'ACCUM', [test(here)])
    return ch


def _written(env, chunk, *more):
    """The area blocks write these on the next pass: a read in this walk waits for them."""
    for g in (*NPCS.values(), *more):
        env[C.var_key(('var', 'gnum', g), chunk)] = C.STALE


def first_step(key, addr, env, chunk, ctx):
    """GPL 211@0x1f3e, `while gnum[106] == 0 { 196@0x005e; gnum[110]++ }`: the first places after the meeting. ->
    (actions, address after it), None: other code. One request, not a call per pass: an NPC's script may run it, and
    its next pass can come before the area script has taken the last request."""
    if not active(ctx) or (key, addr) != (('GPL ', FIRST[0]), FIRST[1]):
        return None
    _written(env, chunk, HOUR[2])
    return [f'SetGlobal("{VAR_HOUR}","GLOBAL",{NEXT_HOUR})'], FIRST[2]


def call(key, ins, env, chunk, ctx):
    """Actions for a call of the schedule at `ins` (GPL chunk `key`), None: another instruction."""
    if not active(ctx) or ins.name not in ('CALL_LOCAL', 'CALL_GLOBAL'):
        return None
    addr = gplir.addr_of(ins.args[0])
    if (ins.name == 'CALL_GLOBAL' and (C.static(ins.args[1], env, chunk), addr) == STEP
            or ins.name == 'CALL_LOCAL' and key == ('GPL ', TICK) and addr == TICK_HOURS):
        _written(env, chunk)
        # AddGlobals copies the hour as it is when the queue gets here; a request left while Player1 is away is replaced
        return [f'SetGlobal("{VAR_HOUR}","GLOBAL",0)',
                f'AddGlobals("{VAR_HOUR}","{C.var_name(HOUR[1], HOUR[2], chunk)}")']
    if ins.name == 'CALL_LOCAL' and key == ('GPL ', TICK) and addr == ENTER:
        oid = C.static(ENTER_WHO, env, chunk)            # NAMETONUM(name(-n)) is kept as ('name', n)
        oid = C.name_value(oid) if isinstance(oid, tuple) else oid
        if oid in NPCS:
            return [f'SetGlobal("{VAR_ENTER}","GLOBAL",{oid})']
    return None


def arrived(key, addr, owner, ctx):
    """GPL 196@0x0c1b in the script of NPC `owner`: [(place it was on its way to, place value now)], last
    (None, value otherwise); None: other code. gnum = (gnum % 100) * 100."""
    if not active(ctx) or (key, addr) != (('GPL ', ARRIVED[0]), ARRIVED[1]) or owner not in NPCS:
        return None
    return [(900 + n, 100 * n) for n in PLACES] + [(None, 0)]


def arrival_guard(ch, off, owner, ctx):
    """More triggers for the NOORDERS handler GPL ch@off of object `owner`: an NPC has arrived when he stands."""
    return [STANDS] if active(ctx) and (ch, off) == ON_ARRIVAL and owner in NPCS else []


def _block(cond, responses, comment=None, cont=True):
    out = (f'\n// {comment}\n' if comment else '\n') + 'IF\n' + ''.join(f'  {c}\n' for c in cond) + 'THEN\n'
    for acts in responses:
        out += '  RESPONSE #100\n' + ''.join(f'    {a}\n' for a in acts + (['Continue()'] if cont else []))
    return out + 'END\n'


def _lines(f):
    t = C.to_triggers(f)
    return [x.strip() for x in t.splitlines() if x.strip()] if t else []


def _groups(pairs):
    """[(key, value)] -> {value: [keys]}, in order."""
    out = {}
    for k, v in pairs:
        out.setdefault(v, []).append(k)
    return out


def _any(var, values):
    ls = [f'Global("{var}","GLOBAL",{v})' for v in values]
    return ls if len(ls) == 1 else [f'OR({len(ls)})'] + ls


def area_blocks(ctx, rid, env0):
    """The schedule's blocks of region rid's area script, above its init. env0: the walker's static environment of
    that area (its geometry and RANGE mirrors)."""
    if not active(ctx) or rid not in REGIONS:
        return ''
    from translate import actions as A
    ctx.region = rid
    env = dict(env0)
    c196, c197 = ctx.chunk(STEP[0]), ctx.chunk(TICK)
    for oid in NPCS:                                     # CLONEd in below: a creature, so it keeps a RANGE mirror
        ctx.creature(oid)

    def act(name, *args):
        acts, why = A.map_action(gplir.Instr(0, None, name, list(args)), env, STEP[0], ctx)
        if why:
            raise ValueError(f'schedule: {name}{args}: {why}')
        return list(acts)

    def orders(events, leave):
        out = []
        for what, who, a, b in events:
            who = ('name', who)
            if what == 'GOXY':
                out += act('GOXY', ('num', a), ('num', b), who)
            elif what == 'CLONE':
                out += act('CLONE', who, ('num', 1), ('num', a), ('num', b), ('num', 6), ('num', 0))
            else:
                out += act('CREATE_NOORDERS_TRIGGER', ('num', a), ('num', b), who)
        # the exit box stores it: leave_blocks, once it stands there
        return out + [f'SetGlobal("{leave_var(events[-1][1])}","GLOBAL",{int(leave)})']

    def here(oid):
        r = gplir.Instr(0, None, 'RANGE', [('var', 'gname', 5), ('name', oid)])
        # GPL 196 asks for 300; from core.REGION_REACH on that is a plain presence test, without the count present() sets
        return C.formula(('bin', (('call', r), '<=', ('num', C.REGION_REACH - 2))), dict(env), STEP[0])

    def count(oid):
        var = re.search(r'"(DSRG\w+)","MYAREA"', C.to_triggers(here(oid)))
        if not var:
            raise ValueError(f'schedule: object {oid} has no RANGE mirror')
        return var.group(1)

    def present(oid):
        """Counts an NPC that comes in as here at once: its own mirror block waits behind the walk, and until then
        every minute of the clock would bring in one more of it. leave_blocks sets the count back to 0."""
        return f'SetGlobal("{count(oid)}","MYAREA",1)'

    out = f'\n// GPL 196/197: the NPCs\' day schedule in region {rid} (tools/translate/schedule.py)\n'
    gn, first = C.var_name(HOUR[1], HOUR[2], None), f'Global("{VAR_HOUR}","GLOBAL",{NEXT_HOUR})'
    wait = f'Global("{C.var_name("gnum", WAITED, None)}","GLOBAL",0)'
    for h in HOURS:                                      # a pass of its own: gnum[110] ends one past the hour, as in DS
        out += _block([first, wait] + ([f'GlobalGT("{gn}","GLOBAL",{h - 3})'] if h > 3 else []) +
                      [f'GlobalLT("{gn}","GLOBAL",{h + 1})'],
                      [[f'SetGlobal("{VAR_HOUR}","GLOBAL",{h})', f'SetGlobal("{gn}","GLOBAL",{h + 1})']],
                      f'the first hour with places: {h}', cont=False)
    moves = ''
    # A dead companion's body keeps the script of the region's area running beside that of the room the party is in
    # (tools/submap_rooms.py names the room here). It would send the walks by mail, and the NPC, with no orders until the
    # mail is read, would count as arrived (TN<oid>) or be stored (DSNGO<oid>) where he stands; or it would send nobody
    # and end the request (task ds2-schedule-local-walk-arrival-early). Its clock misses the NPCs too, as they stand in the
    # room, and asks for one who is there: he is not brought in again, or his twin's script would note his arrivals
    mine = [f'AreaCheckObject("D2RG{rid:02X}",Player1)']
    for oid in NPCS:
        name, var = C.obj_script_name(oid), place_var(oid)
        # GPL 196@0x07d5 has no test for 1000: object 71 never leaves the schedule
        can_stop = hour_step(c196, rid, HOURS[0], OFF)[1][oid] == OFF
        on = [f'!Global("{var}","GLOBAL",{OFF})'] if can_stop else []
        places, by_y = [], {}
        for h in HOURS:
            n = hour_step(c196, rid, h)[1][oid] - 900
            if n not in PLACES or any(hour_step(c196, rid, h, p)[1][oid] != q for p, q in
                                      [(900 + n, 900 + n), (100 * n, 100 * n), (100 * (n % 5 + 1), 900 + n),
                                       (OFF, OFF if can_stop else 900 + n)]):
                raise ValueError(f'schedule: object {oid} at hour {h}: place {n} does not follow the pattern')
            places.append((h, n))
            low, high = (tuple(hour_step(c196, rid, h, y=y)[0][oid]) for y in (0, 99))
            by_y[h] = (low, high)
        for n, hs in _groups(places).items():
            out += _block(_any(VAR_HOUR, hs) + mine + on + [f'!Global("{var}","GLOBAL",{100 * n})'],
                          [[f'SetGlobal("{var}","GLOBAL",{900 + n})']], f'{name}: place {n}')
        for (low, high), hs in _groups(by_y.items()).items():
            sides = [(low, [])] if low == high else [
                (rolls, _lines(C.formula(('bin', (('var', 'gname', 2), op, ('num', 50))), _at(A, env, oid, ctx), STEP[0])))
                for rolls, op in ((low, '<='), (high, '>'))]
            for rolls, cond in sides:
                rolls = [r for r in dict.fromkeys(rolls) if r]
                if not rolls:                            # -65/-72: nothing when the place is in the other region
                    continue
                leave = not any(e[0] == 'NOORDERS' for e in rolls[0])
                moves += _block(_any(VAR_HOUR, hs) + mine + on + _lines(here(oid)) + cond,
                                [orders(r, leave) for r in rolls],
                                f'{name} walks ' + ('out of the region' if leave else 'to its place'))
    # places first: SetGlobal runs at once while nothing is queued, and GPL 211@0x1f3e waits for gnum[106]
    out += moves + _block([f'!Global("{VAR_HOUR}","GLOBAL",0)'] + mine, [[f'SetGlobal("{VAR_HOUR}","GLOBAL",0)',
                                                                           f'SetGlobal("{VAR_HELD}","GLOBAL",0)']],
                          'done', cont=False)
    minute = C.var_name('gnum', CLOCK[0x0035][0], None)
    for oid in NPCS:                                     # above the tick handler: it reads the minute after this
        out += _block([f'GlobalGT("{minute}","GLOBAL",{MINUTES - STAY})', f'GlobalLT("{minute}","GLOBAL",{MINUTES + 1})',
                       f'GlobalLT("{VAR_HELD}","GLOBAL",{HOLD})',
                       f'GlobalGT("{place_var(oid)}","GLOBAL",900)',
                       f'GlobalLT("{place_var(oid)}","GLOBAL",{900 + PLACES.stop})'] +
                      _lines(here(oid)) + _any(gn, [h - 1 for h in HOURS]),
                      [[f'SetGlobal("{minute}","GLOBAL",{MINUTES - STAY})', f'IncrementGlobal("{VAR_HELD}","GLOBAL",1)']],
                      f'{C.obj_script_name(oid)} is on its way: the hour with new places waits', cont=False)
    half = C.var_name(OLD_HALF[1], OLD_HALF[2], None)
    # GPL 197 already sets field 25 and arms the clone's NOORDERS. Run 196@0001 here:
    # an idle off-screen creature can miss the minute entirely. Match the shorter port hour.
    for oid in TOWNSFOLK:
        name, due = C.obj_script_name(oid), f'F25_{oid}'
        armed = [*mine, f'Global("TN{oid}","GLOBAL",1)', f'InMyArea("{name}")']
        out += _block(armed + [f'!GlobalLT("{due}","GLOBAL",{MINUTES})'],
                      [[f'IncrementGlobal("{due}","GLOBAL",{-MINUTES})']], cont=False)
        ready = armed + [f'GlobalsEqual("{due}","{minute}")', f'ObjectActionListEmpty("{name}")',
                         f'!AnimState("{name}",10)']
        gates = set()
        for side in ((0, 1) if rid == 61 else (0,)):
            cond = [('!' if side else '') + f'Global("{half}","GLOBAL",0)'] if rid == 61 else []
            walks = []
            for roll in ((0., 0.), (.99, 0.)) if rid == 62 else ((0., 0.),):
                events = Run(c196, {}, {4: rid, 6: oid}, {442: side}, roll=roll).run(0x1b).events
                walks.append([f'SetGlobal("TN{oid}","GLOBAL",0)'] + orders(events, True))
                # The exit box stores the passer-by. GPL 197 always CLONEs the next one,
                # so a hidden copy would take its orders. Remove only at an actual gate.
                _, x, y = ctx.point(rid, *events[0][2:])
                gates.add(f'Exists("{name}"[{max(0, x-96)}.{max(0, y-96)}.{x+96}.{y+96}])')
            out += _block(ready + cond, walks, f'GPL 196: {name} walks out at its chosen minute', cont=False)
        # submap_rooms.flag numbers watched rectangles in lexical order as it sees them.
        for gate in sorted(gates):
            out += _block([*mine, f'Global("{leave_var(oid)}","GLOBAL",1)', gate],
                          [[f'SetGlobal("{leave_var(oid)}","GLOBAL",0)',
                            f'ActionOverride("{name}",DestroySelf())']], cont=False)
    done = f'SetGlobal("{VAR_ENTER}","GLOBAL",0)'
    for oid in NPCS:
        valid = sorted({n for r in REGIONS for h in HOURS for n in [hour_step(c196, r, h)[1][oid] - 900]
                        if any(e[0] == 'NOORDERS' for e in hour_step(c196, rid, h)[0][oid][0])})
        for n in valid:
            sides = [tuple(dict.fromkeys(enter_step(c197, rid, oid, n, v))) for v in (0, 1)]
            for v, rolls in enumerate(sides if sides[0] != sides[1] else sides[:1]):
                cond = [] if sides[0] == sides[1] else [('!' if v else '') + f'Global("{half}","GLOBAL",0)']
                for stored in (0, 1):
                    acts = [[present(oid)] + orders(r, False) + [done] for r in rolls]
                    out += _block([f'Global("{VAR_ENTER}","GLOBAL",{oid})',
                                   *mine, f'Global("{count(oid)}","MYAREA",0)',
                                   f'Global("{place_var(oid)}","GLOBAL",{900 + n})',
                                   f'Global("{stored_var(oid)}","GLOBAL",{stored})'] + cond,
                                  [_fetch(a, f'D2RG{rid:02X}', oid) for a in acts] if stored else acts,
                                  f'{C.obj_script_name(oid)} comes {"back " if stored else ""}in for place {n}',
                                  cont=False)
    return out + _block([f'!Global("{VAR_ENTER}","GLOBAL",0)'] + mine, [[done]], cont=False) + '\n'


def mirrors(ctx, oid, text):
    """RANGE mirror blocks `text` of NPC oid, which count it only while it is not stored: a hidden creature's script
    still runs now and then, and GPL 197 brings in only an NPC that is not in the region."""
    if not active(ctx) or oid not in NPCS:
        return text
    return text.replace('  !Die()\n  Range(', f'  !Die()\n  IsActive("{C.obj_script_name(oid)}")\n  Range(')


def leave_blocks(ctx, oid, mirrors):
    """Blocks of NPC oid's own script: at the way out (DSNGO<oid> = 1, set behind its walk) it is stored, as the exit
    boxes' TELEPORT(gname[6], 255) does. First it takes itself off its RANGE mirrors `mirrors` (variable names),
    or it would count as present for good and never be brought in again."""
    from translate import actions as A
    acts, why = A.map_action(gplir.Instr(0, None, 'TELEPORT', [('name', oid)] + [('num', n) for n in (STORE, 99, 99, 0)]),
                             {}, STEP[0], ctx)
    if why:
        raise ValueError(f'schedule: storing object {oid}: {why}')
    me = f'ActionOverride("{C.obj_script_name(oid)}",'
    acts = [a[len(me):-1] if a.startswith(me) else a for a in acts]
    # SetGlobal runs at once on an empty queue; an IncrementGlobal would wait in it, and the script would run once more
    # and count the creature again. The schedule has one copy of each NPC, so the count left is 0
    off = [f'SetGlobal("{v}","{scope}",0)' for v in mirrors for scope in ('LOCALS', 'MYAREA')]
    return _block([f'Global("{leave_var(oid)}","GLOBAL",1)', 'ActionListEmpty()', STANDS],
                  [off + [f'SetGlobal("{leave_var(oid)}","GLOBAL",0)',
                          f'SetGlobal("{stored_var(oid)}","GLOBAL",1)'] + acts],
                  'GPL 196: stored at the way out of the region', cont=False)


def _at(A, env, oid, ctx):
    """env after GETXY(name(-oid))."""
    env = dict(env)
    A.map_action(gplir.Instr(0, None, 'GETXY', [('name', oid)]), env, STEP[0], ctx)
    return env
