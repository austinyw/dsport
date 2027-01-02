"""GPL -> IE translation core: naming, static evaluation, conditions -> triggers, ops -> actions.

Everything the translator cannot express is reported as a TODO (with the original GPL) so it can be
hand-ported; generated IE text stays readable and editable.
"""
import functools, itertools, math, os, re, sys
from collections import namedtuple
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import areaproj, gpl, gplir
import rules
from missilerange import REACH
from translate import gamelevel, partymenu

# An ARE door (rgn2area door group): script name DR<lowest oid>, region, GMAP cells of all leaves,
# toggle (worked by REQUEST 5), stuck (DS won't move it when used: written locked, see rgn2area.are_door).
DoorRef = namedtuple('DoorRef', 'name region cells toggle stuck')

# ------------------------------------------------------------------ naming
# Variables. All GLOBAL scope (IE names <= 32 chars). GPL locals are per-chunk -> prefixed by chunk.
_VAR_FORMATS = {
    'gflag': 'GF{0:03d}', 'gnum': 'GN{0:03d}', 'gbignum': 'GB{0:02d}',
    'lflag': 'L{1:03d}F{0:02d}', 'lnum': 'L{1:03d}N{0:02d}', 'lbignum': 'L{1:03d}B{0:02d}',
}


@functools.lru_cache(maxsize=1 << 16)          # DialogBuilder.widen asks ~500,000 times per big dialog
def var_name(kind, idx, chunk):
    f = _VAR_FORMATS.get(kind)
    return f.format(idx, chunk) if f else None


def token_name(kind, idx, chunk):
    return f'GS{idx:02d}' if kind == 'gstr' else f'L{chunk:03d}S{idx:02d}'


def obj_script_name(oid):
    return f'DS{oid}'              # CRE death variable / script name of object `oid`


def cre_name(oid):
    return f'D1C{oid:05d}'         # CRE of object `oid` (built by actors.ActorBuilder.build)


def drop_name(oid):
    return f'D1I{oid:05d}'         # CRE of the helper that lays a new item `oid` on the ground (actors.write_item_drops)


def roll_name(lo, n):
    """CRE and script of the helper that lays one of the items lo..lo+n-1 on a searched object, each as likely
    (actors.write_item_rolls). Not drop_name's: that one stays as a place mark where a script names its item, and the
    invisible mark takes the click on the pile."""
    if n == 1:
        return f'DR{lo:05d}'
    assert lo < 10000 and n < 100, (lo, n)
    return f'DR{lo:04d}{n:02d}'


def effect_name(oid):
    return f'D1E{oid:05d}'         # one-shot effect BAM of object `oid` (sprites.effect_bam, REQUEST 17)


def missile_name(oid):
    return f'D1M{oid:05d}'         # flight BAM of missile object `oid` (sprites.missile_bam, DS2 REQUEST 46)


def guard_call_region(dlg, chunk, entry):
    """City setup after the temple guard admits the party. The caller can
    recall the guard or leave his room before his script gets a turn."""
    if GAME == 'ds2' and dlg in ('G2070469', 'G2090001') and chunk == 210:
        if entry in (0x06ce, 0x06f5):  # road patrol and GPL 211 meeting
            return 0x3e
        if entry in (0x0714, 0x0886, 0x08e0, 0x0923, 0x093c):
            return 0x3d


def dlg_name(chunk, offset):
    return f'G{chunk:03d}{offset:04X}'


ITEMS = set()          # object ids of the item records that have an ITM (driver.Ctx fills it via tools/items.py)
ITEM_NAMES = {}        # item object id -> its name (for reply texts)


def item_res(oid):
    """Item object id -> its ITM resref (tools/items.py naming), or None if it is no converted item."""
    return f'DI{oid:05d}' if oid in ITEMS else None


def made_name(oid):
    """The CRE a script creates for a new object `oid` (CLONE/TRANSFORM)."""
    return drop_name(oid) if oid in ITEMS else cre_name(oid)


def unwrap(e):
    """Strip one-element parenthesis groups: ('bin', (x,)) -> x."""
    while e[0] == 'bin' and len(e[1]) == 1:
        e = e[1][0]
    return e


ALIAS = '// ALIAS'       # `// ALIAS "DS<N>" <obj>`: <obj> was renamed to N (actions.rename_actions)

# DS1 ids that exist only as the new name of a renamed creature (`obj.72 = name(-N)`: no OJFF record, or, 276, only
# the storage region's; no CLONE/TRANSFORM makes them) and that object triggers are registered for. The rename is a
# real one (SetScriptName) and the creature gets the script DS<N> with their handlers (actions.rename_actions, task
# gap-unplaced-object-triggers).
# Not 270: GPL 104@0x0838 gives it to the psurlon 237 that warned the party and to every 237 near it. They keep their
# names and carry 270 in the stat of the id only; translate/renameloop.py gives the group its orders.
RENAMED_IDS = frozenset({142, 144, 254, 273, 274, 275, 276})
# object -> the RENAMED_IDS its copies take: a copy so renamed no longer runs the old id's handlers.
RENAMED_FROM = {51: (144, 254), 64: (142,), 135: (144,), 150: (276,)}
# (trigger letter, object, GPL chunk) of handlers that open a dialog which renames gname[6], the copy whose handler
# ran. The dialog knows only the name DS<oid>, so that copy takes the name first (bafbuild.lead_blocks).
RENAMED_IN_DIALOG = frozenset({('L', 51, 204)})
# DS2's: GPL 198@0x19c3 CLONEs a 124 into region 3E and names it 287, the messenger GPL 209@0x13d4 waits for.
# GPL 89 singles out one kitchen slave for the soup run. Its NOORDERS belongs to 285 alone.
RENAMED_IDS_DS2 = frozenset({285, 287})
# DS2 {new id: old id}: a region's init renames every copy of the old id in a loop that ends when none is left
# (MAS 52@0x0095: `WHILE lflag[0] == 0 { if RANGE(gname[5], name(-369)) != 999 { other.id = name(-363) .. } else
# lflag[0] = 1 }`, the five defilers of region 34). A real rename as RENAMED_IDS, of all copies in one pass
# (DS369_3 becomes DS363_3: instances.expand_line), so the loop's own test sees that no 369 is left.
RENAMED_COPIES = {363: 369}
# DS2 {(region, placed scenery): (new id, DS cell the party arrives at)}: a region's init numbers the copies of an object
# in field 7 and renames each (MAS 57@0x04ba, the 14 signs of the mine: `WHILE lflag[0] == 0 { if RANGE(gname[5],
# name(-5803)) != 999 { REQUEST(49, gname[8], 7, lnum[0]); lnum[0]++; other.id = name(-5804) } else lflag[0] = 1 }`).
# RANGE takes the copy nearest the party, so the numbers follow from where it arrives on its first visit (GPL 79@0x11ac,
# the elevator): bafbuild.copy_numbers. Scenery has no name to change, so the new id's click handlers sit on the old
# id's placements, each of which writes its own number to F7_<new id> (task ds2-rg39-first-visit-loop).
NUMBERED_COPIES = {(57, 5803): (5804, (8, 3))}
# (region, object) of DS1 LOOK/USE registrations that can never fire: the region's MAS repeats another region's list,
# but the object is not in this region's ETAB and no script creates it (1211, 1222, 1223, 1337 have no OBJEX record
# at all; 2297 stands in 1E and 27, 1212 in 0B, 1219 in 1C).
ABSENT_CLICKS = frozenset({(0x05, 2297), (0x28, 1337), (0x29, 1211), (0x29, 1212), (0x29, 1219), (0x29, 1222),
                           (0x29, 1223)})
# (game, object) that a script's TRANSFORM makes only from fixed scenery, so no actor of that name ever stands anywhere:
# DS2's mirror in D2RG3C. Its last shard turns the broken one (2971, an info point here) into 2972, and 1911's handler
# (GPL 101@0x0225) turns 2972 back. A RANGE to 2972 as a creature would translate that second TRANSFORM, which makes 2971
# a creature: the placed mirror then loses its info point and takes no shard (task range-mirror-static-copies).
SCENERY_ONLY = frozenset({('ds2', 2972)})


def renamed_ids():
    return RENAMED_IDS if GAME == 'ds1' else RENAMED_IDS_DS2 | frozenset(RENAMED_COPIES)


def renamed_copies():
    """{new id: old id} of the ids that all copies of another one take (RENAMED_COPIES) in this game."""
    return RENAMED_COPIES if GAME == 'ds2' else {}


def numbered_copies(rid, new):
    """(old id, arrival cell) when region `rid` numbers its copies of an object and renames them `new`, else None."""
    if GAME != 'ds2':
        return None
    return next(((old, cell) for (r, old), (n, cell) in NUMBERED_COPIES.items() if (r, n) == (rid, new)), None)


def renamed_guard(oid):
    """Triggers that keep a renamed copy of `oid` from running oid's own handlers."""
    return [f'!Name("{obj_script_name(n)}",Myself)' for n in RENAMED_FROM.get(oid, ())] if GAME == 'ds1' else []


def away_name(oid):
    """Script name of the copy of `oid` that a rename loop sent away (actions.away_loop)."""
    return f'{obj_script_name(oid)}_AWAY'


def away_guard(oid, handlers):
    """Triggers that keep that copy from running the other handlers of `oid` (handlers: Ctx.handlers)."""
    from translate import actions
    # The rename protects the handoff before ActionOverride runs. Storage
    # restores the CRE name, but preserves the copy's no-orders registration.
    keys = [actions.own_key(ch, off) for ch, off, rng, *_ in handlers.get(('N', oid), ()) if rng == AWAY]
    if not keys:
        return []
    return [f'!Name("{away_name(oid)}",Myself)',
            *(f'!Global("{actions.own_var("N")}","LOCALS",{key})' for key in keys)]


def resolve_aliases(acts):
    """After an ALIAS marker, every action naming "DS<N>" is repeated for the renamed object; markers go."""
    out, alias = [], {}
    for a in acts:
        if a.startswith(ALIAS):
            name, obj = a[len(ALIAS):].split(None, 1)
            alias.setdefault(name, [])
            if obj not in alias[name]:
                alias[name].append(obj)
            continue
        out.append(a)
        if not a.lstrip().startswith('//'):
            for name, objs in alias.items():
                if name in a:
                    out.extend(a[len('ActionOverride("",') + len(name) - 2:-1] if o == 'Myself' and
                               a.startswith(f'ActionOverride({name},') else a.replace(name, o) for o in objs)
    return out


SELF_TRANSFORM_CREATE = 'CreateCreatureObjectOffset("'    # ...,Myself,[0.0]): what TRANSFORM of Myself leaves
AT_SENDER_FEET = 'CreateCreatureImpassableAllowOverlap("'  # ...,[-1.-1],0): a CLONE at the transformed sender's cell


def _clone_before_transform(acts):
    """A CLONE at the cell of the sender a TRANSFORM just replaced (actions._create_at, [-1.-1]) is made before
    the TRANSFORM's object: both stand on that cell, GemRB's click picks the first actor in Map::actors whose
    feet circle covers the point, and the TRANSFORM's object is scenery without a dialog (freed prisoner 319
    next to the stakes 2603: a click on him got the stakes, ds1-freed-prisoner-no-talk)."""
    first = next((i for i, a in enumerate(acts) if a.startswith(SELF_TRANSFORM_CREATE)
                  and a.endswith(',Myself,[0.0])')), None)
    if first is None:
        return acts
    clones = [a for a in acts[first + 1:] if a.startswith(AT_SENDER_FEET) and a.endswith(',[-1.-1],0)')]
    if not clones:
        return acts
    rest = [a for a in acts if a not in clones]
    return rest[:first] + clones + rest[first:]


# Ends the destroy action of a cull (actions.cull_routine): instances.reach_culled_copies takes it off and makes
# the cull reach every copy of the object, also CLONEs that share its script name.
CULLED = '@cull'
_CULL_OF = re.compile(r'^ActionOverride\("DS(\d+)",DestroySelf\(\)\)' + CULLED + '$')
_LEAVES = re.compile(r'^ActionOverride\("DS(\d+)",DestroySelf\(\)\)(?:' + CULLED + ')?$')


_CREATE_AT = re.compile(r'^CreateCreature\("D1C(\d{5})",\[(\d+)\.(\d+)\],(\d+)\)$')
_CREATE_BY = re.compile(r'^CreateCreatureObjectOffset\("D1C(\d{5})",(.+),\[(-?\d+)\.(-?\d+)\]\)$')
_HOSTILE = re.compile(r'^ChangeEnemyAlly\("DS(\d+)",255\)$')
_SENT = re.compile(r'^ActionOverride\("DS(\d+)",(?:Attack|MoveToObject|MoveToObjectFollow)\(.*\)\)$')
SPREAD_PX = 16
_SPREAD = sorted(((x, y) for x in range(-3, 4) for y in range(-3, 4)), key=lambda c: (c[0] ** 2 + c[1] ** 2, -c[0], -c[1]))


def spread_attackers(acts):
    """Creatures made at one point and turned hostile in the same list each get their own spot, SPREAD_PX apart; those
    made at one offset from an actor also when the list only sends them at someone (GPL 171's templars walk up to the
    party and turn on it in the dialog). GemRB moves copies off the point itself, but can leave
    two 6 px apart; the group then blocks each other's path searches and never leaves (the arena waves at 600,1416:
    about 1 in 3 stood at the gate for good; GPL 171's templars around the party: every run; none did 16 px apart).
    A group made on an actor's own spot ([0.0]) goes around it: the actor stands there, and the copy GemRB moves off it
    lands beside the others and holds them all (Dagolar's five slimes, GPL 48: every run)."""
    hostile, sent = ({int(m.group(1)) for a in acts for m in [p.match(a)] if m} for p in (_HOSTILE, _SENT))
    if not hostile and not sent:
        return acts
    on_actor = [m.group(2) for a in acts for m in [_CREATE_BY.match(a)] if m and (m.group(3), m.group(4)) == ('0', '0')]
    out, used = [], {(who, 0, 0) for who in on_actor if on_actor.count(who) > 1}
    for a in acts:
        at, by = _CREATE_AT.match(a), _CREATE_BY.match(a)
        if at or by:
            oid, who = int((at or by).group(1)), by.group(2) if by else None
            x, y = (int(v) for v in ((at.group(2), at.group(3)) if at else (by.group(3), by.group(4))))
            if (who, x, y) in used and (oid in hostile or by and oid in sent):
                free = ((x + dx * SPREAD_PX, y + dy * SPREAD_PX) for dx, dy in _SPREAD)
                x, y = next((p for p in free if (who, *p) not in used and (by or min(p) >= 0)), (x, y))
                a = f'CreateCreatureObjectOffset("D1C{oid:05d}",{who},[{x}.{y}])' if by else \
                    f'CreateCreature("D1C{oid:05d}",[{x}.{y}],{at.group(4)})'
            used.add((who, x, y))
        out.append(a)
    return out


_SHAKE = re.compile(r'^ScreenShake\(\[(\d+)\.(\d+)\],(\d+)\)$')


def merge_shakes(acts):
    """The ScreenShakes of one dialog action list as one, at the place of the first: the largest amplitude, all their
    steps together. SHAKE is a blocking blit loop in DS2, so GPL 24@0x0929 fades out over four of them; ScreenShake
    only sets the timer's counter and does not end the action pass (Scriptable::ProcessActions), so each one replaced
    the one before and only the last, weakest one showed. No wait can part them here: a dialog freezes the scripts."""
    found = [tuple(int(v) for v in m.groups()) for m in map(_SHAKE.match, acts) if m]
    if len(found) < 2:
        return acts
    x, y, steps = max(f[0] for f in found), max(f[1] for f in found), sum(f[2] for f in found)
    first = next(i for i, a in enumerate(acts) if _SHAKE.match(a))
    return acts[:first] + [f'ScreenShake([{x}.{y}],{steps})'] + [a for a in acts[first:] if not _SHAKE.match(a)]


def script_shakes(acts):
    """merge_shakes for a script's response: a wait ends a run of shakes, as no script goes on while the screen shakes
    (GlobalTimer::Update). No SmallWait between the shakes instead: the response would end its pass there, before the
    actions behind it that keep its own block from firing again (GPL 87@0x1d94 in D2RG3A: TP5095 goes last)."""
    if sum(1 for a in acts if _SHAKE.match(a)) < 2:
        return acts
    out, run = [], []
    for a in acts:
        run.append(a)
        if 'Wait(' in a:
            out += merge_shakes(run)
            run = []
    return out + merge_shakes(run)


_COPY_EA = re.compile(r'^SetGlobal\("((?:AL|FS)\d+)","GLOBAL",(\d+)\)$')


def is_copy_clear(a):
    """`a` clears a template's allegiance before a CLONE (actions.new_copy, patrol.fresh_group)."""
    m = _COPY_EA.match(a)
    return bool(m) and m.group(2) == '0'


def _clear_once(acts):
    """Each CLONE clears its template's AL/FS<oid> (actions.new_copy): in a row of CLONEs once is enough, and not
    after a SET_ALLEGIANCE in the same list: it is meant for the copies made next. DS2 GPL 183@0x02d1 makes Dmitri
    82 neutral, then MAS 51@0x01b1 CLONEs him (his record's side is 4)."""
    out, done = [], set()
    for a in acts:
        m = _COPY_EA.match(a)
        if m and (m.group(1) not in done or m.group(2) != '0'):
            done.add(m.group(1))
        elif m:
            continue
        out.append(a)
    return out


_PARTY_LEAVES = re.compile(r'^ActionOverride\(Player(\d),LeaveAreaLUA\((.*)\)\)$')
_GATHERS = re.compile(r'^ActionOverride\(Player(\d),JumpToObject\(Player1\)\)$')


def drop_idle_gathers(acts):
    """REQUEST 51 (everyone beside the leader) after a TELEPORT of the party to one cell does nothing more, and in
    GemRB it does harm: each member jumps as soon as its own move is over, and while Player1 has not moved yet, that
    is back to the cell the party left (GPL 124: three of four stood outside D2RG44's inner room again)."""
    went, out = {}, []
    for a in acts:
        m = _PARTY_LEAVES.match(a)
        if m:
            went[m[1]] = m[2]
        g = _GATHERS.match(a)
        if not (g and went.get('1') and went.get(g[1]) == went['1']):
            out.append(a)
    return out


def drop_lost_walk(acts):
    """A dialog's owner told to walk and removed in the same list does not walk. GOXY is an order and the script goes on
    at once, so the TELEPORT away behind it finds him where he stands (GPL 73@0x02de, then 58@0x0013: Zorani 145 turns
    into 470 on the spot). A MoveToPoint in his queue holds the rest until he arrives: 2.5 minutes, out of sight."""
    if 'DestroySelf()' not in acts:
        return acts
    end = len(acts) - 1 - acts[::-1].index('DestroySelf()')
    return [a for i, a in enumerate(acts) if i > end or not a.startswith('MoveToPoint(')]


def order_actions(acts):
    """DestroySelf() ends the actor's queue: nothing queued after it runs. Move it last. A CLONE at a
    transformed sender's cell goes before the TRANSFORM's object (_clone_before_transform). A cull followed by
    a CLONE of the culled object stays in place: moved behind it, its name would reach the new copy (GPL
    114@0x0272 replaces the worshippers 63: cull, then 11 CLONEs). So does a TELEPORT away of another object that
    a CLONE brings back (GPL 47@0x0d12: Goburnix 235 goes into the flames and comes out on the pressure plate):
    GemRB's name lookup takes the newest actor (Map::GetActor)."""
    acts = spread_attackers(_clone_before_transform(resolve_aliases(_clear_once(acts))))
    first, last = [], []
    for i, a in enumerate(acts):
        m = _LEAVES.match(a)
        stays = 'DestroySelf()' not in a or \
            m and any(b.startswith('CreateCreature') and f'"D1C{int(m.group(1)):05d}"' in b for b in acts[i + 1:])
        (first if stays else last).append(a)
    # Fields of Draj (GPL 60). Stop the following serf and remove him while
    # the party is still in the area. White Sands creates its own DS259.
    if GAME == 'ds1' and any(a.startswith('ActionOverride(Player1,LeaveAreaLUA("D1RG0A",') for a in first):
        for a in last:
            if a.removesuffix(CULLED) == 'ActionOverride("DS259",DestroySelf())':
                last.remove(a)
                return ['ClearActions("DS259")', a] + first + last
    return first + last


# Engine registers (gname[n], n = slot - 0x20). ASSUMPTIONS (yuan-ti dsun-exe-reference):
#  0 mode, 1-3 GETXY cell, 4 region, 5 active party member, 6/7 the trigger's object, 8 'other',
#  9 time, 10 money, 11 'thing', 12 search result.
GNAME_OBJECT = {5: 'LastTalkedToBy', 6: 'Myself', 7: 'Myself'}
# Object registers set by the script itself (ref/opends gff-data-reference): gname[12] (OTHER1, VM 0x361)
# by SET_OTHER; gname[8] (OTHER, VM 0x363) by CLONE (the copy) and also by GETPARTY, nearest-search and
# combat, so any other engine call forgets it. Tracked in env['_reg<k>'] as IE object text.
REG_OTHER, REG_OTHER1 = 8, 12
REG_THING = 11                    # SETTHING's item
# Every SET_OTHER also writes the object id (0: one the translator cannot name) to this global, read by an
# identity/field test of gname[12] that no static value reaches (task gap-cond-other1-runtime).
OTHER1_GLOBAL = 'DS_OTHER1'
REG_CLOBBERED_BY_CALLS = (REG_OTHER,)
# read state, convert names or move items: gname[8] stays (GPL 47@0x0021; GPL 183@0x0e77 gives to the OTHER
# that the RANGE before it found). BITSNOOP is computed in the VM (ref/opends gpl-opcodes, DS1 handler at file
# 0xa5a3: (a & b) == b into DGROUP 0x31b), so it cannot touch gname[8]. STAT_ROLL is not listed: its EXE body
# (7372:067D) is unread and no GPL site reads gname[8] after one.
REG_KEEPING_CALLS = {'READORDERS', 'RAND', 'ASK_YES_NO', 'NAMETONUM', 'NUMTONAME', 'GIVE', 'TAKE', 'BITSNOOP'}
# RANGE(a, b) / NEXTTO(a, b) / GET_LOS(a, b, r) make b's nearest match "other" (yuan-ti dsun-exe-reference, Queries)
REG_SETTING_CALLS = {'RANGE': 1, 'NEXTTO': 1, 'GET_LOS': 1}


# DS1 creatures whose own script asks for the nearest other copy of themselves (task get-los-own-kind): object id ->
# the CRE SPECIFIC value of all its copies (a byte; other DS1 CREs carry 0, or 1 from the demo's; DS2's are its factions,
# ds2_specific). An IDS object leaves out the script's own creature, the dead and those out of sight, nearest first.
KIND_MARKS = {215: 215}


def other_copy(ins, env):
    """GET_LOS(gname[7], name(-X), r) in creature X's own script: the IE object "nearest other copy of X in sight",
    which the call also leaves in gname[8]. None: not such a call, or X has no mark (KIND_MARKS)."""
    owner = env.get('_owner')
    if GAME != 'ds1' or ins.name != 'GET_LOS' or not (owner and owner[1]) or owner[0] not in KIND_MARKS:
        return None
    a, b = (unwrap(x) for x in ins.args[:2])
    if tuple(a[:3]) != ('var', 'gname', 7) or b[0] != 'name' or abs(b[1]) != owner[0]:
        return None
    return f'[0.0.0.0.{KIND_MARKS[owner[0]]}]'


def set_register(env, k, ref, oid=None):
    """gname[k] = object `ref` (IE object text; None: unknown), `oid` its DS object id when known."""
    env.pop(f'_regid{k}', None)
    env.pop(f'_reg{k}_party', None)
    env.pop(f'_reg{k}_near', None)
    env.pop(f'_reg{k}_slot', None)
    env.pop(f'_reg{k}_var', None)         # the variable that holds the id of the creature just made (actions CLONE)
    if ref:
        env[f'_reg{k}'] = ref
        if oid is not None:
            env[f'_regid{k}'] = oid
    else:
        env.pop(f'_reg{k}', None)


def refine_other1(e, env, truth):
    """The branch where `obj_special(0x2c).72 == name(-N)` holds (or `!=` fails) knows gname[12]: object N. GPL
    46@0x08f7 (`!= name(-128)`: SET_OTHER(128)) then orders gname[12] on both branches."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != ('==' if truth else '!=') or env.get(f'_reg{REG_OTHER1}'):
        return
    l, r = unwrap(e[1][0]), unwrap(e[1][2])
    if l[0] == 'field' and l[1] == ('special', 0x20 + REG_OTHER1) and fpath(l) == F_ID and r[0] == 'name':
        set_register(env, REG_OTHER1, f'"{obj_script_name(r[1])}"', r[1])


def uses_register(x, k):
    """Does instruction or expression `x` read gname[k] or obj_special(0x20+k)?"""
    return k in _registers_read(x)


# The registers an instruction or expression reads, by identity: dead_registers asks about the same instructions tens
# of millions of times (DS1 G2010001; translator-speed). An entry pins its object, so the id cannot be reused;
# decoded instructions and expressions are never changed.
_REGS_READ = {}
REGS_READ_MAX = 100000
_NO_REGS = frozenset()


def _registers_read(x):
    """Every k for which uses_register(x, k) holds."""
    if isinstance(x, (list, tuple)):
        parts = x
    elif hasattr(x, 'args'):
        parts = x.args
    else:
        return _NO_REGS
    hit = _REGS_READ.get(id(x))
    if hit is not None and hit[0] is x:
        return hit[1]
    regs = set()
    if parts is x and len(x) > 1:
        if x[0] == 'var' and x[1] == 'gname' and len(x) > 2:
            regs.add(x[2])
        elif x[0] == 'special' and isinstance(x[1], int):
            regs.add(x[1] - 0x20)
    for y in parts:
        regs |= _registers_read(y)
    regs = frozenset(regs) if regs else _NO_REGS
    if type(x) is not list:                                # a list may still grow
        if len(_REGS_READ) >= REGS_READ_MAX:
            _REGS_READ.clear()
        _REGS_READ[id(x)] = (x, regs)
    return regs


def has_call(x, pred):
    """Does instruction or expression `x` contain a call (or instruction) for which pred(call) holds? RANGE
    mostly sits inside an expression (ACCUM <= RANGE(...) > 3), not as an instruction."""
    if hasattr(x, 'args'):
        return pred(x) or any(has_call(a, pred) for a in x.args)
    if isinstance(x, (list, tuple)):
        return any(has_call(y, pred) for y in x)
    return False


def nextto_clicked(c, oid):
    """NEXTTO with the clicked object `oid` on one side, by name or as gname[6|7]: nextto_formula folds it."""
    return getattr(c, 'name', None) == 'NEXTTO' and any(
        e[:2] == ('name', oid) or tuple(e[:3]) in (('var', 'gname', 6), ('var', 'gname', 7))
        for e in map(unwrap, c.args[:2]))


def reads_mode(x):
    """Does instruction or expression `x` read gname[0], the mode register?"""
    if hasattr(x, 'args'):
        return reads_mode(x.args)
    if isinstance(x, (list, tuple)):
        return tuple(x[:3]) == ('var', 'gname', REG_MODE) or any(reads_mode(y) for y in x)
    return False


def click_range_call(c):
    """RANGE with the clicked object gname[7] on one side, which range_formula folds in a LOOK/USE handler
    (_click_gname7; bafbuild passes that flag into a script dialog only for a chunk holding such a call)."""
    return getattr(c, 'name', None) == 'RANGE' and any(
        tuple(unwrap(a)[:3]) == ('var', 'gname', 7) for a in c.args[:2])


def _reg_side(x):
    """k when `x` is gname[k] itself, else None."""
    x = unwrap(x)
    return x[2] if tuple(x[:2]) == ('var', 'gname') else None


def actor_range_tests(x):
    """{(op, n)} of the tests `RANGE(gname[6], gname[7]) op n` in instruction or expression `x`: how far the actor
    of the event stands from its object (range_formula, bafbuild.know_actor_range)."""
    if hasattr(x, 'args'):
        return actor_range_tests(x.args)
    if not isinstance(x, (list, tuple)):
        return set()
    if len(x) == 2 and x[0] == 'bin' and len(x[1]) == 3:
        c, n = unwrap(x[1][0]), unwrap(x[1][2])
        if c[0] == 'call' and c[1].name == 'RANGE' and n[0] == 'num' and {_reg_side(a) for a in c[1].args[:2]} == {6, 7}:
            return {(x[1][1], n[1])}
    return set().union(*(actor_range_tests(y) for y in x))


def _kills_register(ins, k):
    """Does executing `ins` unconditionally overwrite register `k` (checked only after `uses_register`)?"""
    if k != REG_OTHER:
        return False
    if ins.name == 'CLONE' or (ins.name == 'REQUEST' and ins.args and ins.args[0] == ('num', 9)):
        return True
    return _has_clobber(ins.args)


def _has_clobber(x):
    if isinstance(x, (list, tuple)):
        if len(x) > 1 and x[0] == 'call':
            return x[1].name not in REG_KEEPING_CALLS or any(_has_clobber(a) for a in x[1].args)
        return any(_has_clobber(y) for y in x)
    return False


def _chunk_reads_or_calls(ctx, cid, k):
    """Cached per-chunk summary: (uses_reg_directly, set of static CALL_GLOBAL target chunks, has_computed_call)."""
    info = getattr(ctx, '_reg_chunk_info', None)
    if info is None:
        info = ctx._reg_chunk_info = {}
    key = (cid, k)
    if key not in info:
        try:
            ch = ctx.chunk(cid)
        except Exception:
            info[key] = (True, (), True)
            return info[key]
        reads, calls, comp = False, set(), False
        for ins in ch.ins:
            if uses_register(ins, k):
                reads = True
            if ins.name == 'CALL_GLOBAL':
                if len(ins.args) >= 2 and ins.args[1][0] == 'num':
                    calls.add(ins.args[1][1])
                else:
                    comp = True
        info[key] = (reads, tuple(calls), comp)
    return info[key]


def _graph_reads_reg(ctx, cid, k):
    """Can GPL chunk `cid` or any chunk reachable from it via CALL_GLOBAL ever read register `k`?"""
    gcache = getattr(ctx, '_reg_graph_reads', None)
    if gcache is None:
        gcache = ctx._reg_graph_reads = {}
    key = (cid, k)
    if key not in gcache:
        todo, seen, ans = [cid], set(), False
        while todo:
            c = todo.pop()
            if c in seen:
                continue
            seen.add(c)
            reads, calls, comp = _chunk_reads_or_calls(ctx, c, k)
            if reads or comp:
                ans = True
                break
            todo.extend(calls)
        gcache[key] = ans
    return gcache[key]


def reads_reg_from(ctx, chunk, addr, k, stack=(), hit=None, kill=None):
    """_reads_reg_from, whose answers for a register are kept in ctx._reg_live: walk() keeps no result that met a
    call cycle, so a menu loop was walked again for every environment (DS1 G2010001: 70 of its 87 s;
    translator-speed)."""
    if hit is not None:
        return _reads_reg_from(ctx, chunk, addr, k, stack, hit, kill)
    cache = getattr(ctx, '_reg_live', None)
    if cache is None:
        cache = ctx._reg_live = {}
    key = (chunk, addr, k, tuple(stack))                   # walk()'s own keys have three parts
    ans = cache.get(key)
    if ans is None:
        ans = cache[key] = _reads_reg_from(ctx, chunk, addr, k, stack)
    return ans


def _reads_reg_from(ctx, chunk, addr, k, stack=(), hit=None, kill=None):
    """Can execution starting at GPL `(chunk, addr)` (returning through `stack`) read gname[k] or
    obj_special(0x20+k) before overwriting it? Memoized per `(ctx, chunk, addr, k)`.
    With `hit` (an instruction predicate) instead: can it reach an instruction `hit` accepts? `k` is then
    only the memo key (not a register number: pick one no other caller uses); `kill(chunk, ins)`: an instruction
    that ends the path."""
    if hit is None:
        if not _graph_reads_reg(ctx, chunk, k) and not any(_graph_reads_reg(ctx, rc, k) for rc, _ in stack):
            return False
    else:
        k = ('hit', k)
    uses = hit or (lambda ins: uses_register(ins, k))
    import gplir
    cache = getattr(ctx, '_reg_live', None)
    if cache is None:
        cache = ctx._reg_live = {}
    local = {}

    def walk(cid, start, active):
        ck = (cid, start, k)
        if ck in cache:
            r, ret = cache[ck]
            return r, ret, False
        if (cid, start) in local:
            return local[(cid, start)]
        if (cid, start) in active:
            return False, True, True
        try:
            ch = ctx.chunk(cid)
        except Exception:
            return True, False, False
        todo, seen, ret, cyc = [start], set(), False, False
        nxt_active = active | {(cid, start)}
        while todo:
            a = todo.pop()
            if a in seen:
                continue
            seen.add(a)
            idx = ch.index(a)
            if idx is None:
                ret = True
                continue
            ins = ch.ins[idx]
            n, nxt = ins.name, a + ins.size
            if uses(ins):
                cache[ck] = (True, False)
                local[(cid, start)] = (True, False, False)
                return True, False, False
            if _kills_register(ins, k) or kill and kill(cid, ins):
                continue
            if n in ('EXIT_GPL', 'SHOP', 'FIGHT'):
                continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                ret = True
                continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                todo.append(gplir.addr_of(ins.args[0]))
                continue
            if n in ('IF', 'WHILE'):
                todo.append(nxt); todo.append(ch.false_target(ins))
                continue
            if n == 'IFCOMPARE':
                todo.append(nxt); todo.append(gplir.addr_of(ins.args[1]))
                continue
            if n == 'ORELSE':
                todo.append(nxt); todo.append(gplir.addr_of(ins.args[0]))
                continue
            if n == 'CALL_LOCAL':
                cr, cret, ccyc = walk(cid, gplir.addr_of(ins.args[0]), nxt_active)
                if cr:
                    cache[ck] = (True, False)
                    local[(cid, start)] = (True, False, False)
                    return True, False, False
                cyc = cyc or ccyc
                if cret:
                    todo.append(nxt)
                continue
            if n == 'MENU' and ins.extra:
                # each reply calls its function like CALL_LOCAL and comes back after the menu (dlgbuild
                # menu replies): GPL 122@0x01f5's reply reaches 114@0x003e, which tests gname[6]/[7]
                back = False
                for text, func, cond in ins.extra['entries']:
                    if hit is None and (uses_register(text, k) or uses_register(cond, k)):
                        cache[ck] = (True, False)
                        local[(cid, start)] = (True, False, False)
                        return True, False, False
                    fa = gplir.addr_of(func)
                    if fa is None:
                        continue
                    cr, cret, ccyc = walk(cid, fa, nxt_active)
                    if cr:
                        cache[ck] = (True, False)
                        local[(cid, start)] = (True, False, False)
                        return True, False, False
                    cyc, back = cyc or ccyc, back or cret
                if back:
                    todo.append(nxt)
                continue
            if n == 'CALL_GLOBAL':
                if len(ins.args) < 2 or ins.args[1][0] != 'num':
                    cache[ck] = (True, False)
                    local[(cid, start)] = (True, False, False)
                    return True, False, False
                cr, cret, ccyc = walk(ins.args[1][1], call_entry(ins.args[1][1], gplir.addr_of(ins.args[0])),
                                      nxt_active)
                if cr:
                    cache[ck] = (True, False)
                    local[(cid, start)] = (True, False, False)
                    return True, False, False
                cyc = cyc or ccyc
                if cret:
                    todo.append(nxt)
                continue
            todo.append(nxt)
        res = (False, ret, cyc)
        local[(cid, start)] = res
        if not cyc:
            cache[ck] = (False, ret)
        return res

    try:
        r, ret, _ = walk(chunk, addr, frozenset())
        if r:
            return True
        for rc, ra in reversed(stack):
            if not ret:
                return False
            if rc is None:                # stack_bound's sentinel frame: returning at all is a hit
                return True
            r, ret, _ = walk(rc, ra, frozenset())
            if r:
                return True
        return False
    finally:
        del walk                 # frees the function <-> closure cell cycle now (see _clobber_walk)


_SEED_REG = re.compile(r'_reg(?:id)?(\d+)')


OTHER_KEYS = (f'_reg{REG_OTHER}', f'_regid{REG_OTHER}', f'_reg{REG_OTHER}_near')      # env entries on gname[8]
CELL_OF = '_getxy_of'           # the register whose object GETXY read, when only the game knows who that is (actions GETXY)
GETXY_KEYS = tuple(p + k for p in ('', '_reg_') for k in ('getxy', 'getxy_oid', 'getxy_near', 'getxy_at')) + (CELL_OF,)   # ... on gname[1..2]


def reads_cell_from(ctx, chunk, addr, stack=(), stop=None):
    """Can execution starting at GPL `(chunk, addr)` (returning through `stack`) read gname[1]/[2] before a GETXY puts
    another cell there (one of an object that never exists leaves them alone)? `stop`: an address in `chunk` where the
    code ends. For code that goes on in a unit of its own: a script's cut (bafbuild.cell_object), a dialog's call
    (dlgbuild.cell_seed). In _kills_register the rule also merged dialog states (dead_registers)."""
    at = None
    if stop is not None and (k := ctx.chunk(chunk).index(stop)) is not None:
        at = ctx.chunk(chunk).ins[k]

    def kill(cid, ins):
        if ins.name != 'GETXY':
            return ins is at
        who = unwrap(ins.args[0])
        return ins is at or not (who[0] == 'name' and who[1] in getattr(ctx, 'no_ojff', ()))
    return reads_reg_from(ctx, chunk, addr, 'getxy_cell' if at is None else ('getxy_cell', chunk, stop), stack,
                          hit=lambda ins: ins is not at and any(uses_register(ins, r) for r in AXIS),
                          kill=kill)


def dead_registers(ctx, chunk, addr, stack, env):
    """The entries of `env` about OTHER (gname[8]) and about GETXY's object (read only through gname[1|2]) that
    nothing reachable from `(chunk, addr, stack)` can read before overwriting them. RANGE/NEXTTO/GET_LOS and GETXY
    set them on every call, so dead ones split states that differ in nothing the dialog uses (S039F66F / S039F670)."""
    out = ()
    for keys, regs in ((OTHER_KEYS, (REG_OTHER,)), (GETXY_KEYS, tuple(AXIS))):
        have = tuple(k for k in keys if k in env)
        if not have or (keys is GETXY_KEYS and env.get('_cellvar')):       # a variable that holds GETXY's cell
            continue
        if any([reads_reg_from(ctx, chunk, addr, r, stack) for r in regs]):
            continue
        if any([uses_register(v, r) for key, v in env.items()
                if key == 'accum' or (type(key) is tuple and key[0] in ('cmp', 'cmpo')) for r in regs]):
            continue
        out += have
    if (REGION_KEY in env or REGION_NOT in env) and not reads_reg_from(ctx, chunk, addr, REG_REGION, stack):
        out += tuple(k for k in (REGION_KEY, REGION_NOT) if k in env)      # the text no longer depends on the region
    return out


def seed_registers(key):
    """The gname register whose object a script dialog's seed entry `key` is ('_reg12' / '_regid12' -> (12,)),
    else ()."""
    if not isinstance(key, str):
        return ()
    m = _SEED_REG.fullmatch(key)
    return (int(m.group(1)),) if m else ()


def stack_key(ctx, chunk, addr, stack):
    """What of the calls `stack` [(chunk, return addr)] a dialog built from GPL `(chunk, addr)` can depend on
    (task dialog-dedupe-stack-key): two starts with the same key build the same dialog.
    - () when the dialog never returns into the stack.
    - Else, from the inside out, each frame's return address followed through ELSE/JUMP/ENDIF to the code it runs
      next. A frame that just returns drops out; one whose code never returns (EXIT_GPL on every path) ends the
      dialog, so the frames outside it don't count.
    - But a frame stays as it is ('fold') when the dialog's code (or the callers' code it returns into) reaches an
      instruction right before its return address (any chunk): a call there pushes a frame the stack holds, and
      dlgbuild.push folds the stack back to it. Only that frame: the others are followed as above (GPL 125's
      three 79 MB dialogs were built 10 times for frames outside its menu loop; dialog-jobs-across-hosts)."""
    stack = tuple(stack)
    if not stack:
        return ()
    returns = lambda c, a: reads_reg_from(ctx, c, a, 'stack-ret', [(None, 0)], hit=lambda ins: False)
    folds = {ra for ra in {ra for _, ra in stack}
             if reads_reg_from(ctx, chunk, addr, ('stack', ra), stack, hit=lambda ins: ins.addr + ins.size == ra)}
    if not folds and not returns(chunk, addr):
        return ()
    import gplir
    out = []                              # innermost first
    for n, (rc, ra) in reversed(list(enumerate(stack))):
        a = ra
        if ra in folds:
            out.append((rc, ra, 'fold'))
        else:
            try:
                ch = ctx.chunk(rc)
            except Exception:
                return stack
            seen = set()
            while (idx := ch.index(a)) is not None and a not in seen and ch.ins[idx].name in ('ENDIF', 'ELSE', 'JUMP'):
                seen.add(a)
                ins = ch.ins[idx]
                a = a + ins.size if ins.name == 'ENDIF' else gplir.addr_of(ins.args[0])
            if idx is not None and ch.ins[idx].name in ('LOCAL_RET', 'END_FUNCTION'):
                continue                  # returns at once: the next frame's code runs
            if idx is not None and ch.ins[idx].name == 'EXIT_GPL':
                a = None                  # ends the dialog, wherever it is
            out.append((rc, a) if a is not None else ('exit',))
        if not any(o in folds for _, o in stack[:n]) and (a is None or not returns(rc, a)):
            break                         # nothing outside this frame runs, or is folded back to
    while out and out[-1] == ('exit',):
        out.pop()                         # like an empty stack
    return tuple(reversed(out))


def clobber_registers(e, env):
    """An engine call inside expression/args `e` (GETPARTY, RANGE, SEARCH, ...) may rewrite gname[8].
    RANGE(a, b) / GET_LOS(a, b, r) with b a fixed object (name(-id), or a register holding one) set it to b:
    the nearest of b's matches, which for an object placed once is that object. They return 999 / 0 and
    leave gname[8] alone when b has no match, but a script tests for that before it uses gname[8]."""
    _clobber_walk(e, env)


_CLOBBERS = {}           # as _REGS_READ


def _clobbers(x):
    """Is there anything in expression `x` that _clobber_walk acts on: an engine call or a field read?"""
    if type(x) is gplir.FieldRead or len(x) > 1 and x[0] == 'call':
        return True
    hit = _CLOBBERS.get(id(x))
    if hit is not None and hit[0] is x:
        return hit[1]
    r = False
    for y in x:
        if isinstance(y, (list, tuple)) and _clobbers(y):
            r = True
            break
    if type(x) is not list:
        if len(_CLOBBERS) >= REGS_READ_MAX:
            _CLOBBERS.clear()
        _CLOBBERS[id(x)] = (x, r)
    return r


# A recursive local function is a reference cycle (function <-> its closure cell) that only the cyclic GC
# frees: called ~100,000 times per big dialog build, they made GC passes ~18% of DS2 region 01's time
# (ds2-region01-dialog-cost). Recursive helpers on the dialog hot path are module-level or `del`ed after use.
def _clobber_walk(x, env):
    if not isinstance(x, (list, tuple)) or not _clobbers(x):
        return
    if type(x) is gplir.FieldRead:
        if x[1] != ('special', 0x20 + REG_OTHER) and env.get(f'_reg{REG_OTHER}') is not None:
            KEPT_OTHER.add(REG_OTHER)
            if not READ_KEEPS_OTHER:
                set_register(env, REG_OTHER, None)
        return
    if len(x) > 1 and x[0] == 'call':
        n, args = x[1].name, x[1].args
        for a in args:
            _clobber_walk(a, env)
        if n in REG_SETTING_CALLS and len(args) > REG_SETTING_CALLS[n]:
            b = unwrap(args[REG_SETTING_CALLS[n]])
            used = env.get('_usewith_item')
            if n == 'RANGE' and b[:3] == ('var', 'gname', 7) and used is not None \
                    and used != (env.get('_owner') or (None,))[0]:
                return      # the item used, in the pack: RANGE is 999 (range_formula) and OTHER stays the target
            oid = obj_id(b, env, None) if b[0] == 'name' or (b[0] == 'var' and b[1] == 'gname') else None
            if b[0] == 'call' and b[1].name == 'NUMTONAME' and b[1].args:
                # RANGE(gname[5], NUMTONAME(gnum[59])) (GPL 74@0x05ff): a global set from NAMETONUM(name(-n))
                u = unwrap(b[1].args[0])
                v = static(u, env, None) if u[0] == 'var' and u[1][:1] == 'g' and u[1] != 'gname' else None
                v = name_value(v) if isinstance(v, tuple) else v
                oid = v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else None
            ref = f'"{obj_script_name(oid)}"' if oid is not None else None
            # the match nearest to a (several placements of one scenery object: scenery_cell_formula)
            near = obj_ref(unwrap(args[0]), env, None) if oid is not None else None
            copy = other_copy(x[1], env)
            if copy:
                ref, near = copy, None
            set_register(env, REG_OTHER, ref if oid is not None else None, oid)
            if near and not _own_chest_point(env, oid):
                env[f'_reg{REG_OTHER}_near'] = near
        elif n not in REG_KEEPING_CALLS and not _condition_request(x[1]) and not _sleeper_field(x[1], env):
            for k in REG_CLOBBERED_BY_CALLS:
                set_register(env, k, None)
            if n == 'GETPARTY':             # gname[8] = the next party member: a loop over the party
                env[f'_reg{REG_OTHER}_party'] = True
        return
    for y in x:
        _clobber_walk(y, env)


def _condition_request(i):
    """DS2 REQUEST 21 (the difficulty), 23/24/40 (conditions), 45 (animation running; GPL 8@0x03fd) and
    50 (is there CD speech: a constant; GPL 146@0x025f, then GETXY of the creature found before) keep gname[8]: GPL 99@0x0979 tests REQUEST(24, gname[8], ..) and then
    removes the condition from that same gname[8] (task ds2-request-conditions)."""
    return (GAME == 'ds2' and i.name == 'REQUEST' and bool(i.args)
            and unwrap(i.args[0]) in (('num', gamelevel.CODE), ('num', 23), ('num', 24), ('num', 40), ('num', 45), ('num', 50)))


def _sleeper_field(i, env):
    """DS2 REQUEST 48 (GET_FIELD) of gname[8], a creature of doors.SLEEPERS or its still object, keeps gname[8]: GPL
    244@0x0874 keeps two fields of it, transforms it and writes them back. The same read elsewhere (GPL 98@0x1797,
    287@0x0409, @0x04a5) still loses it: task ds2-get-field-keeps-other."""
    if GAME != 'ds2' or i.name != 'REQUEST' or unwrap(i.args[0]) != ('num', 48) \
            or unwrap(i.args[1])[:3] != ('var', 'gname', REG_OTHER):
        return False
    import doors
    oid = env.get(f'_regid{REG_OTHER}')
    return any(oid in s or (oid or 0) + 6000 in s for s in doors.SLEEPERS.values())


GNAME_STATIC = {0: 0}             # mode register: 0 (exploration) whenever a dialog/trigger runs
HERE = [None, None]               # (chunk, address) of the statement being translated, an IF's or WHILE's being its
                                  # ACCUM's: the encoder asks byid.held what gname[8] is there (fields.register_id)
REG_MODE = 0
# Chunks whose click handlers ask the mode at runtime (bafbuild.know_mode): in combat GPL 49's organ looks for Dagolar
# near the player and may strike him, and skips the escort's warning. env['_mode'] is the answer on this path, for the
# dialogs too: 1 in combat.
MODE_CHUNKS = {('ds1', 49)}
# Single reads of gname[0] that ask at runtime in every kind of handler, as (game, chunk, address): the sites whose
# fight branch does more than refuse (all sites and the reasons: task combat-mode-register-sites).
MODE_SITES = {('ds1', 17, 0x09db),    # the hunter 160 or 260 at the end of his ground runs from the fight
              ('ds1', 93, 0x1221),    # One-Eye, called into a fight, goes back to his post
              ('ds2', 7, 0x0075),     # the beaten captive 200 gives up
              ('ds2', 8, 0x03ca)}     # the Lord Warrior is gone: his guards attack

# GPL reads with a spoken refusal (combat-mode-register-sites, "A line instead
# of the talk or the use"). Other reads in the same chunk can be silent exits.
MODE_REFUSALS = {
    'ds1': {
        (5, 0x03a6), (6, 0x001f), (15, 0x03ca), (17, 0x0853), (22, 0x00ce), (23, 0x0001),
        (25, 0x0001), (27, 0x0001), (29, 0x0001), (30, 0x00ec), (31, 0x0001), (32, 0x0001),
        (33, 0x0001), (33, 0x0059), (34, 0x0001), (35, 0x0001), (36, 0x0001), (49, 0x0026),
        (49, 0x004a), (52, 0x1f8a), (64, 0x0001), (66, 0x007c), (66, 0x0c35), (71, 0x0054),
        (72, 0x0005), (93, 0x0fb9), (94, 0x000c), (108, 0x0001), (108, 0x014e), (109, 0x0784),
        (116, 0x0050), (117, 0x0013), (119, 0x0013), (120, 0x000a), (121, 0x0014), (123, 0x000e),
        (124, 0x08e1), (124, 0x0ded), (126, 0x0001), (127, 0x0010), (128, 0x00e2), (128, 0x06f0),
        (132, 0x0045), (135, 0x000b), (137, 0x0168), (137, 0x029b), (137, 0x0df0), (142, 0x0012),
        (142, 0x10e7), (144, 0x0097), (144, 0x0c93), (151, 0x0001), (151, 0x019c), (153, 0x0063),
        (157, 0x0001), (160, 0x00d9), (168, 0x0012), (170, 0x0001), (170, 0x0067), (177, 0x059a),
        (187, 0x0198), (190, 0x0001), (192, 0x0001), (194, 0x00dc), (201, 0x0010), (205, 0x0724),
        (208, 0x00cc), (211, 0x0001),
    },
    'ds2': {
        (1, 0x00e8), (1, 0x04b6), (1, 0x0674), (2, 0x0001), (3, 0x0001), (6, 0x0001),
        (9, 0x03be), (10, 0x0005), (16, 0x005b), (16, 0x0669), (16, 0x0b96), (18, 0x0002),
        (20, 0x0001), (20, 0x012d), (20, 0x03d7), (26, 0x0002), (31, 0x0032), (34, 0x0004),
        (35, 0x000a), (36, 0x0004), (37, 0x0004), (37, 0x0a77), (40, 0x01c4), (41, 0x0004),
        (42, 0x0c57), (43, 0x001d), (43, 0x0834), (49, 0x0004), (51, 0x1712), (52, 0x09f6),
        (54, 0x1a1f), (54, 0x1a4b), (56, 0x0065), (56, 0x00f0), (56, 0x0a98), (57, 0x000c),
        (61, 0x0004), (64, 0x0004), (65, 0x0004), (68, 0x0008), (69, 0x001a), (71, 0x0004),
        (73, 0x0004), (73, 0x06b9), (73, 0x0ac9), (78, 0x00f1), (79, 0x07aa), (79, 0x0ab5),
        (79, 0x0ec7), (79, 0x129f), (80, 0x133e), (86, 0x0001), (86, 0x0fb4), (87, 0x0002),
        (91, 0x0048), (91, 0x0248), (92, 0x014e), (93, 0x033e), (94, 0x01bc), (104, 0x00da),
        (107, 0x0004), (112, 0x0016), (112, 0x0696), (112, 0x077f), (113, 0x0012), (118, 0x0004),
        (120, 0x0004), (121, 0x0004), (122, 0x0004), (124, 0x0001), (124, 0x004a), (124, 0x02c1),
        (125, 0x0001), (128, 0x0001), (131, 0x0001), (134, 0x0156), (136, 0x0004), (137, 0x05aa),
        (140, 0x0030), (143, 0x00c7), (145, 0x029a), (146, 0x053b), (148, 0x0097), (148, 0x028f),
        (148, 0x094c), (150, 0x0001), (155, 0x0051), (158, 0x0001), (159, 0x0001), (159, 0x0638),
        (159, 0x0b85), (161, 0x0001), (161, 0x006f), (163, 0x05f5), (163, 0x0fa0), (175, 0x021a),
        (184, 0x0001), (185, 0x0655), (188, 0x02ce), (200, 0x0e7f), (209, 0x0004), (226, 0x004e),
        (227, 0x1644), (240, 0x0007), (243, 0x13ec), (247, 0x0004), (248, 0x0008), (250, 0x001e),
        (251, 0x007c), (254, 0x0008), (257, 0x0004), (258, 0x0004), (268, 0x0ba6), (274, 0x018c),
        (275, 0x0001), (276, 0x000a), (279, 0x0001), (283, 0x0001), (284, 0x000a), (285, 0x000a),
        (297, 0x02f1), (300, 0x033d), (307, 0x005a), (313, 0x01e4), (313, 0x17c5), (323, 0x03c5),
        (324, 0x01fe), (324, 0x0969), (325, 0x01f0), (328, 0x1ae4), (330, 0x0004), (330, 0x1b75),
    },
}

REG_REGION = 4                    # gname[4],the current region: static while translating code that can only
                                  # run in one region (move-trigger handlers and the dialogs only they start)
REGION_HOSTS = ('region', 'area', 'sensor')  # script hosts that run only in their own area: a move box, the
                                  # area script, an area sensor (not 'actor': DS<oid> can follow the party)
GLOBAL_CONST = {}                 # var_key -> value for globals only ever assigned one constant (scan_constants)
# (chunk, n) -> the one constant GPL chunk `chunk` ever copies into lstr[n] (scan_constants). Only a fallback
# for text (print_text) when the path no longer knows the local: an unset token in a root state's reply shows
# nothing (G1160025 s21 'See you later.', task gap-cond-lflag-or-chain)
LOCAL_STR_CONST = {}
# (chunk, n) -> the literals GPL chunk `chunk` compares lstr[n] with, when it only ever copies literals into it
# (scan_constants). Such a string has a number at runtime (string_test_var): GPL 96's passage letters.
# DS1 GPL 91 only asks for "Drakath", which its dialog forgets when it grows (DialogBuilder.widen).
STRING_TESTS = {}


def string_test_var(n, chunk):
    """Global that holds which literal lstr[n] of `chunk` is (string_test_value), beside its text token, or None when
    no test needs it (STRING_TESTS). No trigger can read a token."""
    return f'L{chunk:03d}C{n:02d}' if (chunk, n) in STRING_TESTS else None


def string_test_value(n, chunk, text):
    """1-based index of `text` among the literals lstr[n] is compared with; 0 = unset or any other text."""
    lits = STRING_TESTS[chunk, n]
    return lits.index(text) + 1 if text in lits else 0


def _string_test(ins):
    """STRING_COMPARE(lstr[n], "literal"), either way round -> (n, literal), else None."""
    a, b = (unwrap(x) for x in ins.args[:2])
    if a[0] == 'str':
        a, b = b, a
    return (a[2], b[1]) if a[:2] == ('var', 'lstr') and b[0] == 'str' else None


def _string_tests(e):
    """Every _string_test inside expression `e`."""
    if not isinstance(e, tuple) or not e:
        return []
    if e[0] == 'call':
        t = _string_test(e[1]) if e[1].name == 'STRING_COMPARE' else None
        return [t] if t else []
    return [t for x in e for t in _string_tests(x)]


def note_string_tests(e, env, chunk):
    """A script tests a known lstr[n] (GPL 96@0x02e6: is it "x"?): remember the outcome under env['_strt<chunk>_<n>'],
    for the dialog a path starts later (string_test_seed). The text itself when it was equal, else the literals it is not."""
    for n, lit in _string_tests(e):
        v = env.get(('lstr', n, chunk))
        if (chunk, n) in STRING_TESTS and isinstance(v, str):
            k = f'_strt{chunk}_{n}'
            old = env.get(k, ())
            if not isinstance(old, str):
                env[k] = v if v == lit else tuple(sorted({*old, lit}))


def string_test_seed(env, chunks):
    """What a dialog of GPL `chunks` starts knowing about the strings its script tested (note_string_tests). Not the
    text of every string: the dialogs of GPL 96's eleven passages stay one, which reads string_test_var. Such a dialog
    also knows the chunk's lflags that are still 0: GPL 96@0x0298 tests lflag[0] (the region's own start, not a
    passage), and forking on it again after the text took the dialog over dlgbuild.MAX_TRANS."""
    out = {}
    for chunk, n in STRING_TESTS:
        v = env.get(f'_strt{chunk}_{n}') if chunk in chunks else None
        if v:
            out[('lstr', n, chunk) if isinstance(v, str) else f'_strt{chunk}_{n}'] = v
            out.update({k: 0 for k, x in env.items() if k[:1] == ('lflag',) and k[2] == chunk and type(x) is int
                        and x == 0})
    return out


def scan_constants(gpldata, field_types):
    """Find global strings assigned exactly one constant value anywhere in GPL/MAS code (e.g. the menu
    title gstr[1] = "What do you say?" set once in MAS 99) so they can be inlined at translation time."""
    import gplir
    seen, tests = {}, {}
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                for n, lit in (t for a in ins.args for t in _string_tests(a)) if tag == 'GPL ' else ():
                    tests.setdefault((num, n), set()).add(lit)
                if ins.name in ('STRING_COPY', 'SET') and ins.args and ins.args[0][0] == 'var' \
                        and ins.args[0][1] in ('gstr', 'lstr'):
                    src = ins.args[1]
                    key = ('gstr', ins.args[0][2]) if ins.args[0][1] == 'gstr' else (tag, num, ins.args[0][2])
                    seen.setdefault(key, set()).add(src[1] if src[0] == 'str' else object())
    one = {k: next(iter(v)) for k, v in seen.items() if len(v) == 1 and isinstance(next(iter(v)), str)}
    GLOBAL_CONST.clear()
    GLOBAL_CONST.update({k: v for k, v in one.items() if k[0] == 'gstr'})
    LOCAL_STR_CONST.clear()
    LOCAL_STR_CONST.update({(k[1], k[2]): v for k, v in one.items() if k[0] == 'GPL '})
    STRING_TESTS.clear()
    STRING_TESTS.update({(c, n): tuple(sorted(lits)) for (c, n), lits in sorted(tests.items())
                         if all(isinstance(v, str) for v in seen.get(('GPL ', c, n), {None}))})
    return dict(GLOBAL_CONST)


def scan_talkers(gpldata, field_types):
    """{object id: {(chunk, handler address)}} of the talk handlers objects get somewhere
    (CREATE_TALKTO_TRIGGER(off, chunk, name(-id)))."""
    import gplir
    out = {}
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name == 'CREATE_TALKTO_TRIGGER' and ins.args[2][0] == 'name':
                    out.setdefault(abs(ins.args[2][1]), set()).add((ins.args[1][1], ins.args[0][1]))
    return out


def renamed_speakers(talkers, chunk, off):
    """The speaker of a talk handler no placed actor has, when its one object is an id only renames make
    (RENAMED_IDS): one creature carries that name at a time (GPL 197@0x01c0, 144: the First who leads the party)."""
    who = [o for o, hs in talkers.items() if (chunk, off) in hs]
    return tuple(who) if len(who) == 1 and who[0] in renamed_ids() else GIVEN_TALKS.get((GAME, chunk, off), ())


# (game, chunk, address) of a talk handler no region's CREATE_TALKTO_TRIGGER sets -> the objects that get it: from another
# script (GPL 133@0x016b, 133@0x0300, 147@0x0144), or as creatures one clicks to USE (GPL 138@0x0167-0x01af)
GIVEN_TALKS = {('ds1', 132, 0x0042): (200,), ('ds1', 135, 0x0001): (202,), ('ds1', 147, 0x0435): (89,),
               ('ds1', 138, 0x0300): (2141, 2142), ('ds1', 138, 0x0331): (2143, 2144), ('ds1', 138, 0x0393): (2155, 2156),
               # made by a script, which registers the talk at once: GPL 100@0x0509, 145@0x061e, 256@0x04a3
               ('ds2', 105, 0x0001): (226,), ('ds2', 145, 0x0001): (326,), ('ds2', 256, 0x0001): (438,)}


def speakers_at(code, entry, addr, speakers):
    """Which of a talk handler's `speakers` can run its instruction at `addr`: the handler at `entry` picks a case by
    the speaker's id (COMPARE gname[6]/[7].72; GPL 216@0x0094) and `addr` lies in what those cases reach, else all
    of them. Follows every jump and local call, whatever its condition."""
    import gplir
    ins = code.ins
    cases, inside = {}, False          # index of an IFCOMPARE on the speaker's id -> (that id, where the case ends)
    for i, x in enumerate(ins):
        if x.name == 'COMPARE':
            e = unwrap(x.args[0])
            inside = e[0] == 'field' and e[1] in (('special', 0x26), ('special', 0x27)) and fpath(e) == F_ID
        elif x.name == 'CMPEND':
            inside = False
        elif x.name == 'IFCOMPARE' and inside and unwrap(x.args[0])[0] == 'name':
            cases[i] = (abs(unwrap(x.args[0])[1]), gplir.addr_of(x.args[1]))

    def reach(start, stop=None):
        seen, todo = set(), [start]
        while todo:
            i = todo.pop()
            if i is None or i >= len(ins) or i in seen or ins[i].addr == stop:
                continue
            seen.add(i)
            x = ins[i]
            if i in cases:
                todo.append(code.index(cases[i][1]))
                continue
            if x.name == 'MENU':
                to = [f for _t, f, _c in x.extra['entries']]
            elif x.name in ('IF', 'ELSE', 'WHILE', 'WEND', 'JUMP', 'CALL_LOCAL', 'ORELSE'):
                to = x.args[:1]
            else:
                to = x.args[1:2] if x.name == 'IFCOMPARE' else []
            todo += [code.index(gplir.addr_of(t)) for t in to if gplir.addr_of(t) is not None]
            if x.name not in ('LOCAL_RET', 'EXIT_GPL', 'END_FUNCTION', 'JUMP'):
                todo.append(i + 1)
        return {ins[i].addr for i in seen}
    if not cases or addr in reach(code.index(entry)):
        return tuple(speakers)
    who = {oid for i, (oid, end) in cases.items() if addr in reach(i + 1, end)}
    return tuple(s for s in speakers if s in who) or tuple(speakers)


def usewith_pair(a, b):
    """CREATE_USEWITH_TRIGGER(a, b, ..) means 'use a with b' either way round (Key <- Door, Door <- Slavepen
    key, Rock <- Geyser): -> (target, item), the item being the one that is a converted (carryable) item. Of two
    items, the one that stands in the region is the target (STANDING)."""
    return (b, a) if a in ITEMS and b not in ITEMS or (a, b) in STANDING else (a, b)


STANDING = set()         # {(a, b)}: USEWITHs of two items where only b is placed in the region whose master registers them


USE_HOSTS = {}           # (chunk, handler address) -> {oid} of the objects a CREATE_USE_TRIGGER puts it on


GLOBAL_MAS = 99          # the master chunk that is no region: what it registers holds in every region
USE_REGIONS = {}         # (object, chunk, handler address) -> {MAS id} of the masters registering that USE handler
GLOBAL_PAIRS = []        # [(target, item, chunk, handler address)]: GLOBAL_MAS's USEWITHs of two items (scan_usewith)


def scan_use_hosts(gpldata, field_types):
    """Fill USE_HOSTS from every CREATE_USE_TRIGGER(addr, chunk, name(-oid)) (MAS 41 puts GPL 138@0x0300 on
    both leaves 2141/2142 of one door): a USE handler's gname[7] is one of them (bitsnoop_formula)."""
    import gplir
    USE_HOSTS.clear()
    USE_REGIONS.clear()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name == 'CREATE_USE_TRIGGER' and len(ins.args) >= 3:
                    a, c, o = (unwrap(x) for x in ins.args[:3])
                    if a[0] == 'num' and c[0] == 'num' and o[0] == 'name':
                        USE_HOSTS.setdefault((c[1], a[1]), set()).add(abs(o[1]))
                        if tag == 'MAS ':
                            USE_REGIONS.setdefault((abs(o[1]), c[1], a[1]), set()).add(num)


def scan_usewith(gpldata, field_types, placed=None):
    """{target object id: {item ids}} of every CREATE_USEWITH_TRIGGER (see usewith_pair), and GLOBAL_PAIRS.
    Needs ITEMS. placed: {region: object ids placed there}, for STANDING (DS2's test tube 5059 and its rack 5089)."""
    import gplir
    out, pairs = {}, []
    GLOBAL_PAIRS.clear()
    STANDING.clear()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name == 'CREATE_USEWITH_TRIGGER' and ins.args[0][0] == 'name' and ins.args[1][0] == 'name':
                    a, b = abs(ins.args[0][1]), abs(ins.args[1][1])
                    here = (placed or {}).get(num, ()) if tag == 'MAS ' else ()
                    if a in ITEMS and b in ITEMS and b in here and a not in here:
                        STANDING.add((a, b))
                    pairs.append((tag, num, ins, a, b))
    for tag, num, ins, a, b in pairs:
        t, item = usewith_pair(a, b)
        out.setdefault(t, set()).add(item)
        if (tag, num) == ('MAS ', GLOBAL_MAS) and t in ITEMS and item in ITEMS:
            off, ch = (unwrap(x)[1] for x in ins.args[2:4])
            GLOBAL_PAIRS.append((t, item, ch, off))
    return out


SENSOR_TRIGGERS = ('CREATE_INLOS_TRIGGER', 'CREATE_NOTINLOS_TRIGGER', 'CREATE_ATTACK_TRIGGER')


def scan_sensed(gpldata, field_types):
    """Object ids with a literal sight or attack trigger (SENSOR_TRIGGERS, object = arg 2): a non-actor one gets
    an invisible sensor actor named DS<oid> (bafbuild, host 'sensor'), which a script can find and remove."""
    import gplir
    out = set()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name in SENSOR_TRIGGERS and len(ins.args) > 2:
                    out.add(_lit_oid(ins.args[2]))
    return out - {None}


def scan_allied(gpldata, field_types):
    """Object ids a SET_ALLEGIANCE (REQUEST 18) names literally."""
    import gplir
    out = set()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name == 'REQUEST' and len(ins.args) > 1 and tuple(ins.args[0]) == ('num', 18):
                    out.add(_lit_oid(ins.args[1]))
    return out - {None}


def scan_returning(gpldata, field_types):
    """Object ids some TELEPORT moves into a real region (not 255). Region 255 is DS's storage: an object sent
    there that never comes back is simply out of play."""
    import gplir
    out = set()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name == 'TELEPORT' and ins.args[0][0] == 'name' and ins.args[1] != ('num', 255):
                    out.add(abs(ins.args[0][1]))
    return out


def _lit_oid(e):
    """Literal object id of name(-N) or NAMETONUM(name(-N)), else None."""
    while e[0] == 'bin' and len(e[1]) == 1:
        e = e[1][0]
    if e[0] == 'call' and e[1].name == 'NAMETONUM' and e[1].args:
        return _lit_oid(e[1].args[0])
    return abs(e[1]) if e[0] == 'name' else None


def scan_transforms(gpldata, field_types):
    """(templates, replaced): CLONE sources + TRANSFORM results (scan_templates), and the objects a literal
    TRANSFORM replaces (its subject: it leaves the region, so it is no fixed scenery, bafbuild.scenery_ids)."""
    import gplir
    out, src = set(), set()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpldata.get(tag, num), field_types)
            except Exception:
                continue
            for ins in ins_list:
                if ins.name == 'CLONE':
                    out.add(_lit_oid(ins.args[0]))
                elif ins.name == 'REQUEST' and len(ins.args) > 2 and tuple(ins.args[0]) == ('num', 9):
                    out.add(_lit_oid(ins.args[2]))
                    src.add(_lit_oid(ins.args[1]))
    return out - {None}, src - {None}


def scan_templates(gpldata, field_types):
    """Object ids that TRANSFORM (REQUEST 9) or CLONE make copies of. The copies run the template's CRE
    script and answer to its script name, so an IE action on that name reaches only one of them."""
    return scan_transforms(gpldata, field_types)[0]


CREATED_VALUES = 4096    # scan_created: an expression that can take more values than this is given up
CREATED_BARE = 100       # ... a plain number below this in an operand's variable is a counter, not an object id


def _calls_in(e):
    """Every instruction called inside argument(s) `e`: ACCUM(CLONE(..)) > IF tests the CLONE's result."""
    if hasattr(e, 'args'):
        return [e] + _calls_in(e.args)
    return [c for x in e for c in _calls_in(x)] if isinstance(e, (tuple, list)) else []


def scan_created(gpldata, field_types, clones=False):
    """Object ids a CLONE, TRANSFORM (REQUEST 9) or TRAP (REQUEST 7) can make, also inside an expression, and
    with computed operands (NUMTONAME(lnum[1]), lnum[4] + 6000): every value the scripts SET to the operand's
    variables anywhere (locals per chunk). Which path runs is not looked at, so it can hold ids nothing makes
    (a variable's plain numbers below CREATED_BARE are left out: scripts write small ids as name(-N)), and it
    misses an operand read from the game's state (an object's field, a REQUEST's result). It depends on the GPL
    data alone, unlike driver.Ctx.creatures, which grows as scripts are translated (driver.range_mirror, task
    range-mirror-static-copies).
    clones: only what a computed or nested CLONE makes, where scan_transforms does not look, and only ids written as
    name(-N): plain numbers bring in ids nothing makes (DS1's 255, 595 SET_ALLEGIANCE sites)."""
    import gplir
    writes, steps, operands = {}, {}, []
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            cid = num if tag == 'GPL ' else 1000 + num
            for ins in ins_list:
                for c in _calls_in(ins):
                    if c.name == 'CLONE':
                        made = c.args[0]
                    elif c.name == 'REQUEST' and not clones and len(c.args) > 2 \
                            and tuple(c.args[0]) in (('num', 9), ('num', 7)):
                        made = c.args[2 if c.args[0][1] == 9 else 1]
                    else:
                        continue
                    if not clones or c is not ins or _lit_oid(made) is None:
                        operands.append((made, cid))
                t = ins.args[0] if ins.args else None
                if not (isinstance(t, tuple) and t[:1] == ('var',) and len(t) == 3):
                    continue
                if ins.name == 'SET':
                    writes.setdefault(var_key(t, cid), []).append((ins.args[1], cid))
                elif ins.name in _ADDS:
                    steps.setdefault(var_key(t, cid), []).append((ins.args[1], cid))

    def values(e, cid, seen):
        """{(value, True when a name(-N) is part of it)}"""
        e = unwrap(e)
        if e[0] in ('num', 'name'):
            return {(abs(e[1]), e[0] == 'name')} if isinstance(e[1], int) else set()
        if e[0] == 'call' and e[1].name in ('NAMETONUM', 'NUMTONAME') and e[1].args:
            return values(e[1].args[0], cid, seen)
        if e[0] == 'call' and e[1].name == 'RAND' and e[1].args and e[1].args[0][0] == 'num':
            n = e[1].args[0][1]
            return {(v, False) for v in range(n + 1)} if n < CREATED_VALUES else set()
        if e[0] == 'var':
            k = var_key(e, cid)
            if k in seen:
                return set()
            seen = seen | {k}
            out = set().union(*(values(v, c, seen) for v, c in writes.get(k, ())))
            for v, c in steps.get(k, ()):                             # v += c: once
                out |= add(out, values(v, c, seen), 1)
            return out
        if e[0] == 'bin' and all(o in ('+', '-') for o in e[1][1::2]):
            out = values(e[1][0], cid, seen)
            for o, x in zip(e[1][1::2], e[1][2::2]):
                out = add(out, values(x, cid, seen), 1 if o == '+' else -1)
            return out
        return set()

    def add(xs, ys, sign):
        if len(xs) * len(ys) > CREATED_VALUES:
            return set()
        return {(a + sign * b, m or n) for a, m in xs for b, n in ys}

    return {v for e, cid in operands for v, named in values(e, cid, frozenset())
            if v >= CREATED_BARE and not clones or named and v > 0}


# ------------------------------------------------------------------ static evaluation
UNKNOWN = None


class _Opaque:
    """Environment value of a variable the script assigned something the translation can't express
    (RANGE, GETPARTY, ...): the IE global was never written, so a runtime check on it would be wrong."""
    def __repr__(self):
        return 'OPAQUE'


OPAQUE = _Opaque()


class _Stale:
    """Environment value of a variable changed by a queued IncrementGlobal on a runtime value: a check in
    the same script pass would see the old value (scripts: cut and re-evaluate next tick)."""
    def __repr__(self):
        return 'STALE'


STALE = _Stale()
_ARITH = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b,
          '/': lambda a, b: int(a / b) if b else 0, '&': lambda a, b: a & b, '|': lambda a, b: a | b,
          '&~': lambda a, b: a & ~b, '==': lambda a, b: int(a == b), '!=': lambda a, b: int(a != b),
          '>': lambda a, b: int(a > b), '<': lambda a, b: int(a < b), '>=': lambda a, b: int(a >= b),
          '<=': lambda a, b: int(a <= b), '&&': lambda a, b: int(bool(a) and bool(b)),
          '||': lambda a, b: int(bool(a) or bool(b))}


def var_key(e, chunk):
    _, kind, idx = e
    if kind.startswith('l'):
        return (kind, idx, chunk)
    return (kind, idx)


_MARKERS = (('bits',), ('pc',), ('pcs',))      # what is known of a runtime value (bit_set_actions, partymenu)


def is_used_id(e):
    """Is `e` NAMETONUM(obj_special(0x27).0), the id of gname[7] (the object used) as a number?"""
    if e[0] != 'call' or e[1].name != 'NAMETONUM' or not e[1].args:
        return False
    a = unwrap(e[1].args[0])
    return a[0] == 'field' and a[1] == ('special', 0x27) and fpath(a) == F_ID


def static(e, env, chunk):
    """Value of expression if statically known, else UNKNOWN."""
    t = e[0]
    if t == 'num':
        return e[1]
    if t == 'str':
        return e[1]
    if t == 'name':
        return ('name', e[1])
    if t == 'accum':
        return env.get('accumv', UNKNOWN)
    if t == 'var':
        if e[1] == 'gname' and e[2] in GNAME_STATIC:
            return env['_mode'] if e[2] == REG_MODE and '_mode' in env else GNAME_STATIC[e[2]]
        k = var_key(e, chunk)
        v = env.get(k, GLOBAL_CONST.get(k, UNKNOWN))
        if v is UNKNOWN and chunk == 29 and '_owner_group' in env:      # the road group's talk (dlgbuild.build)
            v = dict(env['_owner_group']).get(k, UNKNOWN)
        return UNKNOWN if v is OPAQUE or v is STALE or (isinstance(v, tuple) and v[:1] in _MARKERS) else v
    if t == 'bin':
        items = e[1]
        acc = static(items[0], env, chunk)
        for i in range(1, len(items), 2):
            op, rhs = items[i], static(items[i + 1], env, chunk)
            if op == '&&' and (acc == 0 or rhs == 0):
                acc = 0; continue
            if op == '||' and ((acc not in (UNKNOWN, 0)) or (rhs not in (UNKNOWN, 0))):
                acc = 1; continue
            if acc is UNKNOWN or rhs is UNKNOWN:
                acc = UNKNOWN; continue
            try:
                acc = _ARITH[op](acc, rhs)
            except TypeError:
                acc = int(acc == rhs) if op == '==' else int(acc != rhs) if op == '!=' else UNKNOWN
        return acc
    # GPL 15's LOOK and GPL 1's nest reward call a talk with an info point as target.
    # GET_FIELD returns 0x270f for a field absent from the record (DS2 ovr35+0x2327).
    if GAME == 'ds2' and chunk == 24 and t == 'call' and e[1].name == 'REQUEST' and e[1].addr == 7 \
            and env.get('_click_owner') in (2994, 3308):
        return 9999
    if t == 'call' and e[1].name == 'NAMETONUM' and e[1].args:
        a = unwrap(e[1].args[0])                  # NAMETONUM(name): the object itself (its id as a number)
        if is_used_id(e) and env and env.get('_click_gname7') \
                and (env.get('_click_point') is not None or env.get('_click_owner') is not None):
            # a placed object's USE/LOOK: a plain number, as GPL 38@0x04e7 adds 6 to it (the berry bush 3519 becomes the
            # picked one, 3525). Without a placement of its own: the clicked object (3535 at GPL 38@0x01cb)
            return env['_click_point'] if env.get('_click_point') is not None else env['_click_owner']
        if a[0] == 'field' and a[1] == ('special', 0x27) and fpath(a) == F_ID and env and env.get('_carried_pair'):
            return ('name', env['_usewith_item'])     # two carried items (bafbuild): the berries of GPL 38@0x0506
        return ('name', a[1]) if a[0] == 'name' else UNKNOWN
    if t == 'call' and e[1].name == 'REQUEST' and env.get(gamelevel.KEY) is not None and gamelevel.is_level(e[1]):
        return env[gamelevel.KEY]
    if t == 'call' and e[1].name == 'REQUEST' and GAME == 'ds2' and e[1].args and e[1].args[0] == ('num', 50):
        return DS2_CD_SPEECH                      # `lnum[0] = REQUEST(50, ..)` before each of GPL 211's lines
    if t == 'field':                              # a USEWITH item's field 7: its record's charges
        c = usewith_field7(e, env, chunk)
        return UNKNOWN if c is None else c
    if t == 'call' and e[1].name == 'NUMTONAME' and e[1].args:
        v = static(unwrap(e[1].args[0]), env, chunk)  # NUMTONAME(v) of a known id (GPL 45@0x0c3c switches on it)
        v = v if name_value(v) is None else name_value(v)
        return ('name', v) if type(v) is int and v > 0 else UNKNOWN
    if t == 'toggle':                             # TOGGLE_ACCUM of the accumulator (actions.translate)
        v = static(e[1], env, chunk)
        return UNKNOWN if v is UNKNOWN else int(not v)
    return UNKNOWN


def name_value(v):
    """Static value ('name', id) of an object id held in a variable -> the int to store (the id), else None."""
    return v[1] if isinstance(v, tuple) and len(v) == 2 and v[0] == 'name' and isinstance(v[1], int) else None


RAND_FORK = 5        # SET v = RAND(m) with at most this many outcomes splits the path; more: SetGlobalRandom
SCRATCH_BITS = True  # and this: DS2 fields 25 and 33 as TODOs
SCRATCH_TESTS = set()  # which of the two this dialog build used (scratch_var): without any, that retry is no other try
# A REQUEST 48 (gplir.FieldRead) leaves gname[8] alone. The object known there splits states and widen never drops
# it, so the driver clears READ_KEEPS_OTHER for a too-big dialog that kept one that way (KEPT_OTHER): then the read
# forgets gname[8] like any other REQUEST (Acar's S1287AF9: 1452 states instead of 2128 at widen 1)
READ_KEEPS_OTHER = True
KEPT_OTHER = set()
RAND_CMP = True      # driver clears this on a TooBig retry before collapsing text-free IFs (DS2 S163EA68)
RAND_HIT = [False]   # RAND_CMP made a difference since the driver cleared this: without, that retry is no other try
PENDING_BITS = True   # driver clears this for one try before the collapse: a field value compared in a variable the
                      # same reply already set bits of is assumed true (_bit_test; the DS2 caravan S137850D)
PENDING_HIT = False   # such a test was translated since the driver cleared this
RAND_SWITCH_FORK = 24  # ... when a random switch (COMPARE v) follows at once (scripts: bafbuild.switch_follows)


def rand_linear(val, env, chunk):
    """RAND(m) or RAND(m) +/- constant -> (n_outcomes, base), representing uniform base..base+n-1, else None."""
    e = unwrap(val)
    n = _rand(e)
    if n:
        return n, 0
    if e[0] == 'bin' and len(e[1]) == 3:
        l, op, r = e[1]
        for a, b in ((l, r), (r, l)) if op == '+' else ((l, r),) if op == '-' else ():
            rl = rand_linear(a, env, chunk)       # nested: DS2 GPL 94@0x0bba RAND(2) + 2 + gnum[20]
            c = static(b, env, chunk) if rl else None
            if isinstance(c, int):
                return rl[0], rl[1] + (c if op == '+' else -c)
    return None


def rand_alternatives(val, env, chunk, last_true=False, fork=RAND_FORK):
    """RAND(m) (+/- c) with m + 1 <= fork outcomes -> [(formula, value)], else None."""
    rl = rand_linear(val, env, chunk)
    if rl and 1 < rl[0] <= fork:
        n, base = rl
        alts = [(('lit', f'RandomNum({n},{k + 1})'), base + k) for k in range(n)]
        if last_true:
            alts[-1] = (('const', True), base + n - 1)
        return alts
    return None


def toggle_alternatives(tgt, val, env, chunk):
    """SET flag = 1 - flag, the flag's value unknown -> [(it is set, 0), (it is not, 1)], else None. GPL 241's two
    passages in DS2 region 36: which cells open and shut follows from the new value (while-exit-on-else)."""
    if tgt[1] not in ('gflag', 'lflag') or unwrap(val) != ('bin', (('num', 1), '-', tgt)) \
            or static(tgt, env, chunk) is not UNKNOWN:
        return None
    f = formula(('bin', (tgt, '==', ('num', 1))), env, chunk)
    return [(f, 0), (('not', f), 1)]


def set_alternatives(val, env, chunk, last_true=False, fork=RAND_FORK):
    """SET v = val that is no static value but splits into cases -> [(formula, value)], or None.
    SEARCH (boolean): its trigger -> 1, else 0. RAND(m) + c, m + 1 <= fork outcomes: RandomNum(m+1, k+1) -> c + k.
    GemRB rolls RandomNumValue once per script pass (GameScript::Update), and every RandomNum of that pass
    reads it, so the cases are exact and exclusive; last_true leaves the last case unconditioned (dialogs:
    the fall-through, as in a random switch). Raises Untranslatable for a SEARCH it can't express."""
    levels = gamelevel.alternatives(val, env, chunk)
    if levels:                                        # DS2 REQUEST(21), the difficulty: one path per level
        return [(f, v) for f, v, _ in levels]
    e = unwrap(val)
    if e[0] == 'call' and e[1].name == 'SEARCH':
        f = search_formula(e[1], env, chunk)
        if f[0] == 'const':                       # an item that does not exist (GPL 69@0x0fba)
            return [(('const', True), int(f[1]))]
        return [(f, 1), (('not', f), 0)]
    return rand_alternatives(val, env, chunk, last_true, fork)   # RAND(m) (+/- c): DS2 `lnum = RAND(2) + 39`


def rand_global_set(name, val, env, chunk, key):
    """SET v = RAND(m) [+/- c] too wide to split on (DS1 GPL 137@0x0aaf `lnum[1] = RAND(30)`, `RAND(2) + 3`)
    -> SetGlobalRandom(name, lo, hi) into v's global, else None. The value is unknown here (OPAQUE). Later
    tests on v test the roll itself (`_randx<key>`, formula -> _subst_rand; call_var_set and += forget it), not
    the global: a test is often a trigger of the same block or reply whose actions run the SetGlobalRandom
    (S0564604: `GlobalGT(v,1)` beside `DO SetGlobalRandom(v,..)` read the old value). Every RandomNum* of one
    script pass reads one roll, so the tests on v agree with each other; the global is the value's other uses."""
    rl = rand_linear(val, env, chunk)
    if not name or rl is None or rl[1] < 0:      # GemRB stores the roll unsigned: no negative range
        return None
    n, base = rl
    env[key] = OPAQUE
    env[f'_randx{key}'] = unwrap(val)
    return f'SetGlobalRandom("{name}","GLOBAL",{base},{base + n - 1})'


# A saving throw: `lnum[2] = drinker.71.62; lnum[3] = RAND(19) + 1; if (lnum[3] > 3) lnum[3] -= 3;
# if (lnum[2] > lnum[3]) poisoned` (DS1 GPL 29@0x0761, Tobrian's wine, the only one). The five saves are fields
# 71.62-66 (character record), in GemRB's order; a throw below the save fails, as in GemRB.
SAVE_STAT = {(71, 62 + i): 9 + i for i in range(5)}      # -> IE_SAVEVSDEATH ..


def save_set(tgt, val, env, chunk):
    """SET v = the active member's saving throw -> True: v is unknown (OPAQUE), `_save<key>` names the stat for
    save_cmp_formula. The global is not written: nothing copies a stat into one."""
    e = unwrap(val)
    if tgt[0] != 'var' or tgt[1] == 'gname' or e[0] != 'field' or e[1] != ('special', 0x25) or fpath(e) not in SAVE_STAT:
        return False
    key = var_key(tgt, chunk)
    env[key] = OPAQUE
    env[f'_save{key}'] = SAVE_STAT[fpath(e)]
    return True


def shifted_roll(env, key, by):
    """The roll `_randx<key>` after `v += by` as RAND(m) +/- constant, None if there is none. Only where a saving
    throw waits for it (`_save*`): other tests of a changed roll stay untranslatable."""
    e = env.get(f'_randx{key}')
    if e is None or not isinstance(by, int) or not any(isinstance(k, str) and k.startswith('_save') for k in env):
        return None
    rl = rand_linear(e, env, None)
    return ('bin', (e if _rand(e) else next(x for x in e[1][::2] if _rand(unwrap(x))), '+', ('num', rl[1] + by)))


def save_cmp_formula(l, op, r, env, chunk):
    """`save > roll` (either side; roll = RAND(m) +/- c) -> formula, else None. No trigger compares a stat with a
    roll, so it is AND_t(save > t | roll < t), and its negation AND_t(save <= t | roll > t): both hold a clause per
    roll and no more (exclusive_cases). RandomNumLT/GT of one script pass read one roll, so the replies agree."""
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        a = unwrap(a)
        stat = env.get(f'_save{var_key(a, chunk)}') if a[0] == 'var' and a[1] != 'gname' else None
        if stat is None or o not in ('>', '<='):
            continue
        b = unwrap(b)
        rl = rand_linear(env.get(f'_randx{var_key(b, chunk)}', b) if b[0] == 'var' else b, env, chunk)
        if rl is None:
            return None
        n, base = rl
        who = GNAME_OBJECT[5]
        pos, neg = [], []
        for t in range(max(base, 0), base + n):            # a save is 1 or more: it beats every roll below 1
            over = ('lit', f'CheckStatGT({who},{t},{stat})') if t else ('const', True)
            pos.append(('or', [over, rand_test(n, '<', t - base)]))
            neg.append(('or', [('not', over), rand_test(n, '>', t - base)]))
        if not pos:
            return ('const', o == '>')
        f = exclusive_cases(('and', pos), ('and', neg))
        return f if o == '>' else simplify(('not', f))
    return None


def rand_range(val):
    """RAND(m) with a constant m -> m (values 0..m), else None."""
    n = _rand(unwrap(val))
    return n - 1 if n else None


def rand_bounds(val, env, chunk, _depth=0):
    """Inclusive integer bounds (lo, hi) of a RAND expression, a variable holding one (`_randx`),
    or an affine combination of one with constants, else None."""
    if _depth > 4:
        return None
    rl = rand_linear(val, env, chunk)
    if rl:
        n, base = rl
        return base, base + n - 1
    e = unwrap(val)
    if e[0] == 'var':
        rx = env.get(f'_randx{var_key(e, chunk)}')
        if rx is not None:
            return rand_bounds(rx, env, chunk, _depth + 1)
    if e[0] == 'bin' and len(e[1]) == 3:
        l, op, r = e[1]
        if op == '*':
            for a, b in ((l, r), (r, l)):
                c = static(b, env, chunk)
                if isinstance(c, int) and not isinstance(c, bool) and c > 0:
                    rb = rand_bounds(a, env, chunk, _depth + 1)
                    if rb:
                        return rb[0] * c, rb[1] * c
        elif op == '+':
            for a, b in ((l, r), (r, l)):
                c = static(b, env, chunk)
                if isinstance(c, int) and not isinstance(c, bool):
                    rb = rand_bounds(a, env, chunk, _depth + 1)
                    if rb:
                        return rb[0] + c, rb[1] + c
        elif op == '-':
            c = static(r, env, chunk)
            if isinstance(c, int) and not isinstance(c, bool):
                rb = rand_bounds(l, env, chunk, _depth + 1)
                if rb:
                    return rb[0] - c, rb[1] - c
            c = static(l, env, chunk)
            if isinstance(c, int) and not isinstance(c, bool):
                rb = rand_bounds(r, env, chunk, _depth + 1)
                if rb:
                    return c - rb[1], c - rb[0]
    return None


# ------------------------------------------------------------------ conditions -> trigger formulas
# formula: ('lit', 'Trigger(...)') | ('not', f) | ('and', [f]) | ('or', [f]) | ('const', bool)
class Untranslatable(Exception):
    pass


class NeedsCut(Untranslatable):
    """The condition reads a STALE variable (only scripts produce those)."""


def _cmp(var_e, op, c, chunk):
    n = var_name(var_e[1], var_e[2], chunk)
    if n is None:
        raise Untranslatable(f'compare on {var_e}')
    g = lambda trig, v: ('lit', f'{trig}("{n}","GLOBAL",{v})')
    return {'==': g('Global', c), '!=': ('not', g('Global', c)), '>': g('GlobalGT', c), '<': g('GlobalLT', c),
            '>=': ('not', g('GlobalLT', c)), '<=': ('not', g('GlobalGT', c))}[op]


def _bit_target(e, env, chunk):
    """A variable or a DS2 scratch field (obj.7, .25, .33) -> (IE global name, env key), or None."""
    if e[0] == 'var' and e[1] != 'gname':
        n = var_name(e[1], e[2], chunk)
        return (n, var_key(e, chunk)) if n is not None else None
    return scratch_var(e, env)


# An env value ('bits', set, clr[, name, key]) is a runtime value of which the bits in `set` are known 1 and those
# in `clr` known 0. The others are those of the value's own global, or, with a tail, of the scratch field global
# `name` (env key `key`) the variable was copied from (scratch_read_actions): the copy may still be queued when a
# trigger runs, the field's global is right either way until something writes it (_drop_copies).
def is_bits(v):
    return isinstance(v, tuple) and v[:1] == ('bits',)


# An env value ('flag', formula, keys) is a 0/1 variable loaded from scratch field bits without forking the dialog
# (flag_load): its global may still be queued, `formula` tests the same value now, until a field in `keys` changes.
def is_flag(v):
    return isinstance(v, tuple) and v[:1] == ('flag',)


def _flag_vars(e, env, chunk, out):
    if isinstance(e, (list, tuple)):
        if len(e) == 3 and e[0] == 'var':
            if is_flag(env.get(var_key(e, chunk))):
                out[var_key(e, chunk)] = env[var_key(e, chunk)]
        else:
            for x in e:
                _flag_vars(x, env, chunk, out)
    return out


def _subst_sums(e, env, chunk):
    """`e` with each variable that flag_sum_actions computed from global flags replaced by that sum, while those
    flags are unchanged (GPL 56@0x000c: `gnum[26] = gflag[100] + 2 * gflag[101]`, then COMPARE(gnum[26]))."""
    if not isinstance(e, (list, tuple)):
        return e
    if len(e) == 3 and e[0] == 'var':
        k = var_key(e, chunk)
        s = env.get(f'_sum{k}') if env.get(k) is OPAQUE else None
        return s[0] if isinstance(s, tuple) and all(env.get(x) == v for x, v in s[1]) else e
    return type(e)(_subst_sums(x, env, chunk) for x in e)


class _HashList(list):
    """The operand list of a formula kept in env: DialogBuilder's memo keys hash env's values."""
    def __hash__(self):
        return hash(tuple(self))


def hashable(f):
    """A formula with every list in it hashable (nothing changes a formula in place)."""
    if isinstance(f, list):
        return _HashList(hashable(x) for x in f)
    return tuple(hashable(x) for x in f) if isinstance(f, tuple) else f


def flag_formula(e, env, chunk, truth=bool):
    """`truth(value of e)` for an expression whose only runtime parts are flag_load variables -> formula (an OR over
    their values), or None: no such variable in it, more than 4, or another runtime part."""
    for v in env.values():
        if type(v) is tuple and v and v[0] == 'flag':
            break
    else:
        return None
    e = _subst_sums(e, env, chunk)
    fs = _flag_vars(e, env, chunk, {})
    if not fs or len(fs) > 4:
        return None
    keys, hits = list(fs), []
    for vals in itertools.product((0, 1), repeat=len(keys)):
        v = static(e, {**env, **dict(zip(keys, vals))}, chunk)
        if v is UNKNOWN or isinstance(v, tuple):
            return None
        if truth(v):
            hits.append(vals)
    if len(hits) in (0, 2 ** len(keys)):
        return ('const', bool(hits))
    if len(keys) == 1:
        f = fs[keys[0]][1]
        return f if hits == [(1,)] else simplify(('not', f))
    return simplify(('or', [('and', [fs[k][1] if x else ('not', fs[k][1]) for k, x in zip(keys, vals)])
                            for vals in hits]))


def flag_load(cond, sets, env, chunk):
    """DS2 `IF (obj.25 & 8) > 0: gflag[129] = 1 [ELSE gflag[129] = 0]` (GPL 57@0x12c0: the eight story flags an NPC
    keeps in its field 25) without a fork -> actions, or None. `sets`: [(variable, value, else value or None)].
    env: the flags become ('flag', ...)."""
    c = unwrap(cond)
    if c[0] != 'bin' or len(c[1]) != 3 or (c[1][1], unwrap(c[1][2])) not in ((('>'), ('num', 0)), (('!='), ('num', 0))):
        return None
    m = unwrap(c[1][0])
    if m[0] != 'bin' or len(m[1]) != 3 or m[1][1] != '&':
        return None
    s, k = unwrap(m[1][0]), static(m[1][2], env, chunk)
    bt = _bit_target(s, env, chunk)
    if bt is None or not isinstance(k, int) or k <= 0 or k & (k - 1):
        return None
    x = env.get(bt[1])
    key = x[4] if is_bits(x) and len(x) > 3 else bt[1] if s[0] == 'field' and (x is None or is_bits(x)) else None
    if key is None:
        return None
    f = formula(c, env, chunk)
    acts = []
    for tgt, on, off in sets:
        n, gk = var_name(tgt[1], tgt[2], chunk), var_key(tgt, chunk)
        old = env.get(gk)
        if on != 1 or off not in (0, None) or n is None or (off is None and old is OPAQUE):
            return None
    for tgt, on, off in sets:
        n, gk = var_name(tgt[1], tgt[2], chunk), var_key(tgt, chunk)
        old = env.get(gk)
        if off is None and old == 1:
            continue
        _written(env, gk)
        load = lambda t: [f'SetGlobal("{t}","GLOBAL",0)', f'AddGlobals("{t}","{bt[0]}")',
                          f'BitGlobal("{t}","GLOBAL",{k},{BIT_MODES["&"]})'] + (
                              [f'GlobalShR("{t}","GLOBAL",{k.bit_length() - 1})'] if k > 1 else [])
        if off == 0 or old == 0:
            acts += load(n)
            env[gk] = ('flag', hashable(f), (key,))
            continue
        acts += load(SCRATCH_TMP) + [f'GlobalBOrGlobal("{n}","GLOBAL","{SCRATCH_TMP}","GLOBAL")']
        was, keys = (old[1], old[2]) if is_flag(old) else (('not', ('lit', f'Global("{n}","GLOBAL",0)')), ())
        env[gk] = ('flag', hashable(simplify(('or', [f, was]))), tuple(sorted({key, *keys})))
    return acts


def flag_copy_actions(tgt, val, env, chunk):
    """`v = f` or `v = 1 - f` of a flag_load variable f (GPL 57@0x063e `lflag[2] = (1 - gflag[31])`) -> actions; v
    becomes such a flag too. None: another expression."""
    u = unwrap(val)
    neg = u[0] == 'bin' and len(u[1]) == 3 and u[1][0] == ('num', 1) and u[1][1] == '-'
    src = unwrap(u[1][2]) if neg else u
    if tgt[0] != 'var' or src[0] != 'var' or not is_flag(env.get(var_key(src, chunk))):
        return None
    n, m = var_name(tgt[1], tgt[2], chunk), var_name(src[1], src[2], chunk)
    if n is None or n == m:
        return None
    f, keys = env[var_key(src, chunk)][1:]
    forget(env, var_key(tgt, chunk))
    env[var_key(tgt, chunk)] = ('flag', hashable(simplify(('not', f)) if neg else f), keys)
    return ([f'SetGlobal("{n}","GLOBAL",1)', f'GlobalSubGlobal("{n}","GLOBAL","{m}","GLOBAL")'] if neg else
            [f'SetGlobal("{n}","GLOBAL",0)', f'AddGlobals("{n}","{m}")'])


def forget_bits(env, key):
    """A constant is added to variable `key`: its known bits (or the scratch field it was copied from) say nothing
    about the sum. `_sum<key>`: OPAQUE to tests, but its own global holds the value (IncrementGlobal)."""
    if is_bits(env.get(key)):
        env[key] = OPAQUE
        env[f'_sum{key}'] = True


def _drop_copies(env, key, unknown, keep=None):
    """The scratch field `key` changes: variables copied from it (but `keep`) no longer mirror its global."""
    for k, v in list(env.items()):
        if (is_bits(v) and len(v) > 3 and v[4] == key or is_flag(v) and key in v[2]) and k != keep:
            env[k] = unknown
            env[f'_sum{k}'] = True                 # its own global holds the old value (forget_bits)


def settled(env, stale, chunk):
    """env at a new dialog state: a variable read from a scratch field whose own global is not among the `stale`
    ones (written by the transition into the state, after its triggers) is read from that global from now on, so a
    later write of the field does not lose it. DS2: so is a copy `v = u` (copy_set), which a later write of u would
    lose (GPL 117@0x099c: the question about the sorceress was offered before the answer that raises it)."""
    gone = [k for k, v in env.items() if (is_flag(v) or is_bits(v) and len(v) > 3 or
                                          v is OPAQUE and (f'_sum{k}' in env or GAME == 'ds2' and f'_copyu{k}' in env))
            and var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) not in stale]
    if not gone:
        return env
    gone += [f'{p}{k}' for k in gone for p in (('_sum', '_copyu', '_callv') if GAME == 'ds2' else ('_sum',))]
    return {k: v for k, v in env.items() if k not in gone}


def settled_rolls(env, stale, chunk):
    """env at a new dialog state: a variable a RAND was rolled into (rand_global_set) whose global is not among the
    `stale` ones holds its roll there from now on. Testing the roll again would be a new roll on each page (Dagolar's
    prisoner, DS1 GPL 55@0x0238). Not while a saving throw waits for the roll (save_cmp_formula)."""
    if any(isinstance(k, str) and k.startswith('_save') for k in env):
        return env
    gone = {x for k, v in env.items() if v is OPAQUE and f'_randx{k}' in env
            and var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) not in stale for x in (k, f'_randx{k}')}
    return {k: v for k, v in env.items() if k not in gone} if gone else env


def mask_formula(n, x, k, op, rv):
    """`(v & k) op rv` with v the runtime value of global `n`, or the env value `x` = ('bits', ...) -> formula of
    BitChecks, or None when it would need too many of them."""
    if x is not None:
        # Pending BitGlobals in a dialog (not yet executed when the transition trigger runs): bits in `s` are
        # guaranteed 1, bits in `c` guaranteed 0; test only the remaining bits in the runtime global.
        s, c = x[1], x[2]
        n = x[3] if len(x) > 3 else n
        base, k = k & s, k & ~s & ~c
    else:
        base = 0
    if not k:
        return ('const', _CMP[op](base, rv))
    bit = lambda b: ('lit', f'BitCheck("{n}","GLOBAL",{b})')
    if op in ('>', '>=') and _CMP[op](base, rv):
        return ('const', True)                     # the known bits alone are enough
    if (op, rv) in (('>', base), ('!=', base), ('>=', base + 1)):
        return bit(k)                              # any bit of k set
    if (op, rv) in (('==', base), ('<=', base), ('<', base + 1)):
        return ('not', bit(k))
    if op in ('==', '!='):
        if rv < 0 or rv & ~(k | base) or base & ~rv:      # a bit outside the mask, or a known one missing
            return ('const', op == '!=')
        rv &= k
        if k & (k - 1) == 0:
            return bit(k) if op == '==' else ('not', bit(k))
        # exactly the bits of rv within k: all of several bits (GPL 20@0x057b `(gnum[27] & 15) == 15`) or a field
        # value (DS2 GPL 126@0x0622 `(gnum[26] & 3584) == 2048`, the ending): every bit of rv set, every other
        # bit of k clear
        every = ('and', [bit(1 << b) if rv >> b & 1 else ('not', bit(1 << b))
                         for b in range(k.bit_length()) if k >> b & 1])
        return every if op == '==' else ('not', every)
    if op == '<' or op == '<=':
        f = mask_formula(n, None if not base else ('bits', base, 0), base | k, '>=' if op == '<' else '>', rv)
        return None if f is None else ('const', not f[1]) if f[0] == 'const' else ('not', f)
    # `> rv`, `>= rv`: the lowest value reached, bit by bit from the top (DS2 `obj.25 > 127`)
    need = rv + 1 if op == '>' else rv             # v >= need
    if need > base + k:
        return ('const', False)
    if base:
        return None
    top = 1 << (k.bit_length() - 1)
    if need > top:                                 # the top bit and the rest
        f = mask_formula(n, None, k & ~top, '>=', need - top)
        return None if f is None else bit(top) if f == ('const', True) else ('and', [bit(top), f])
    f = mask_formula(n, None, k & ~top, '>=', need) if k & ~top else ('const', False)
    return None if f is None else bit(top) if f == ('const', False) else ('or', [bit(top), f])


def door_closed(v, env):
    """`v` is field 0 of a door, the item flags whose bit 1 is its state (doors.CLOSED) -> the literal "that ARE
    door is closed", else None. Not for toggled scenery (closed = flag 0x40). The object may be the handler's
    owner (gname[7] of a door's USE/talk handler, GPL 114@0x075d, 138@0x0461: ('id', oid)), the RANGE result in
    gname[8] (GPL 74@0x0615 after RANGE(gname[5], NUMTONAME(gnum[59])), whose callers set gnum[59] to a door) or
    SET_OTHER's (GPL 56@0x0657). In a dialog (no env['_door']) DIALOG_DOOR finds the door; OpenState is false for
    a door outside the area, where DS's RANGE guard before the test fails too."""
    if v[0] != 'field' or fpath(v) != F_FLAGS:
        return None
    fo = field_obj(v[1], env)
    ref = fo[1] if fo and fo[0] == 'ref' else (
        f'"{obj_script_name(fo[1])}"' if fo and fo[0] == 'id' and isinstance(fo[1], int) else None)
    door = door_of(ref, env)
    if door is None and '_door' not in env and DIALOG_DOOR is not None and ref:
        m = re.fullmatch(r'"DS(\d+)"', ref)
        if m:
            ds = [DIALOG_DOOR(int(m.group(1)))]
        else:   # gname[7] = Myself of a USE handler's dialog, set on both leaves of one door (GPL 138@0x0300)
            k7 = v[1][:2] == ('special', 0x27)
            hosts = sorted(USE_HOSTS.get(DIALOG_ENTRY, ())) if ref == 'Myself' and k7 else []
            ds = [DIALOG_DOOR(o) for o in hosts] or [None]
        d = ds[0] if all(x is not None and x.name == ds[0].name for x in ds) else None
        door = (d, True) if d else None
    if door is None or not door[1] or not door[0].cells:
        return None
    return ('lit', f'OpenState("{door[0].name}",FALSE)')


def _num_var(e):
    return e[0] == 'var' and e[1] in ('gnum', 'lnum', 'gbignum', 'lbignum', 'gflag', 'lflag')


def _bit_vec(e, env, chunk):
    """The value of a masked expression bit by bit: (c, ((pos, v, bit), ...)), i.e. the constant bits c plus, at
    each `pos`, bit `bit` of the variable (or DS2 obj.7) v. Covers `v & k`, shifts of it by a power of two
    (`(gnum[92] & 7) * 64`), sums of parts that share no bit (GPL 170@0x02a2 `(lnum[1] + lnum[2] + lnum[3]) & 56`)
    and a variable that was SET to such a value (env['_mask<key>'], note_mask). None: no such expression."""
    e = unwrap(e)
    k = static(e, env, chunk)
    if isinstance(k, int):
        return (int(k), ()) if k >= 0 else None
    if e[0] == 'var':
        vec = env.get(f'_mask{var_key(e, chunk)}') if e[1] != 'gname' else None
        # a source the engine computed since: the variable's own global still holds the value
        return None if vec is None or any(env.get(var_key(v, chunk)) is OPAQUE for _, v, _ in vec[1]) else vec
    if e[0] != 'bin' or len(e[1]) < 3:
        return None
    items = e[1]
    vec, rest = _bit_vec(items[0], env, chunk), list(zip(items[1::2], items[2::2]))
    if vec is None:                                # a plain variable: only its bits within a mask are few
        k = static(rest[0][1], env, chunk)
        if rest[0][0] != '&' or not isinstance(k, int) or isinstance(k, bool) or k < 0:
            return None
        v = unwrap(items[0])
        vec = (0, tuple((b, v, b) for b in range(k.bit_length()) if k >> b & 1))
        rest = rest[1:]
    for op, r in rest:
        c, bits = vec
        k = static(r, env, chunk)
        if op in ('|', '+'):
            w = _bit_vec(r, env, chunk)
            if w is None:
                return None
            if op == '|' and not w[1]:
                vec = (c | w[0], tuple(x for x in bits if not w[0] >> x[0] & 1))
                continue
            have = c | sum(1 << x[0] for x in bits)
            if have & (w[0] | sum(1 << x[0] for x in w[1])):
                return None
            vec = (c | w[0], tuple(sorted(bits + w[1], key=lambda x: x[0])))
            continue
        if not isinstance(k, int) or isinstance(k, bool) or k < 0:
            return None
        if op == '&':
            vec = (c & k, tuple(x for x in bits if k >> x[0] & 1))
        elif op == '&~':
            vec = (c & ~k, tuple(x for x in bits if not k >> x[0] & 1))
        elif op in ('*', '/') and k > 0 and k & (k - 1) == 0:
            n = (k.bit_length() - 1) * (1 if op == '*' else -1)
            vec = (c * k if n >= 0 else c // k, tuple((p + n, v, b) for p, v, b in bits if p + n >= 0))
        else:
            return None
    return vec


def forget(env, key):
    """The variable `key` is written: what later tests knew about its value, or about values copied from its
    bits (note_mask), no longer holds."""
    for x in ('_callv', '_randx', '_mask'):
        env.pop(f'{x}{key}', None)
    if (env.get(f'_cases{key}') or ())[:1] == ('cond',):
        del env[f'_cases{key}']                  # nor the condition it was assigned under (condstore)
    for x in [x for x, vec in env.items() if isinstance(x, str) and x.startswith('_mask')
              and any(var_key(v, None) == key for _, v, _ in vec[1])]:
        del env[x]


def note_mask(env, key, vec):
    """`key` was SET to the masked value `vec` of global variables (a local means another one in a called chunk):
    until one of them is written, a test on it is a test on their bits (_bit_vec), right even before the queued
    copy has run."""
    if vec is not None and all(_num_var(v) and v[1][0] == 'g' for _, v, _ in vec[1]):
        env[f'_mask{key}'] = vec


def _bit_test(l, op, rv, env, chunk):
    """`(v & k) op c` (k, c constants; GPL 137@0x0c30 `(gnum[84] & 1) > 0`, the DS2 Tyr caravan gate, or
    DS2 obj.7 bits like GPL 137@0x01eb `(obj_special(0x2c).7 & lnum[0]) > 0`) -> BitChecks (GemRB: v & k != 0),
    or None when `l` is no masked value (_bit_vec). `==` tests each bit, `<` / `>` compare from the highest bit
    down (MAS 51@0x00ad `(gnum[85] & 7) < 5`: not (bit 4 and (bit 1 or bit 2)))."""
    if not isinstance(rv, int):
        return None
    m = unwrap(l)
    k = static(m[1][2], env, chunk) if m[0] == 'bin' and len(m[1]) == 3 and m[1][1] == '&' else None
    fb = field25_bit(unwrap(m[1][0]), k, env, chunk) if isinstance(k, int) else None
    if fb:
        at0, at1 = _CMP[op](0, rv), _CMP[op](k, rv)
        if fb[1] in env or at0 == at1:
            return ('const', at1 if env.get(fb[1]) else at0)
        off = ('lit', f'Global("{fb[0]}","GLOBAL",0)')
        return off if at0 else ('not', off)
    if k == 1:
        closed = door_closed(unwrap(m[1][0]), env)
        if closed:                                 # `(door.0 & 1) > 0` (GPL 56@0x0657), `== 0` (GPL 51@0x0012)
            at0, at1 = _CMP[op](0, rv), _CMP[op](1, rv)
            return ('const', at0) if at0 == at1 else closed if at1 else ('not', closed)
    vec = _bit_vec(m, env, chunk)
    if vec is None:
        return None
    pending = any(is_bits(x) and len(x) == 3 for _, v, _ in vec[1] if v[0] == 'var'      # not a copy of a field
                  for x in [env.get(var_key(v, chunk))])
    if pending and op in ('==', '!=') and rv and len(vec[1]) > 1:
        if not PENDING_BITS:
            return None
        global PENDING_HIT
        PENDING_HIT = True
    one, bits = vec[0], {}                         # bits known to be 1; pos -> (IE global, its bit)
    for p, v, b in vec[1]:
        bt = _bit_target(v, env, chunk)
        if bt is None:
            return None
        x = env.get(bt[1], GLOBAL_CONST.get(bt[1]))
        if x is OPAQUE:
            raise Untranslatable(f'{gpl_text(v)} holds a value the engine computed')
        if x is STALE:
            raise NeedsCut(gpl_text(v))
        if is_flag(x):
            return None                            # flag_formula tests what it was loaded from
        if is_bits(x):
            # Pending BitGlobals in a dialog (not yet executed when the transition trigger runs): bits in x[1] are
            # guaranteed 1, bits in x[2] guaranteed 0; only the others are tested in the runtime global (a copy's:
            # that of the DS2 scratch field it was read from).
            if x[1] >> b & 1:
                one |= 1 << p
            elif not x[2] >> b & 1:
                bits[p] = (x[3] if len(x) > 3 else bt[0], 1 << b)
        elif isinstance(x, int):
            one |= (x >> b & 1) << p
        else:
            bits[p] = (bt[0], 1 << b)

    def some(ps):
        masks = {}
        for p in ps:
            masks[bits[p][0]] = masks.get(bits[p][0], 0) | bits[p][1]
        fs = [('lit', f'BitCheck("{n}","GLOBAL",{k})') for n, k in masks.items()]
        return ('or', fs) if len(fs) > 1 else fs[0] if fs else ('const', False)

    def at_least(t, p):
        """The bits p and below are worth t or more."""
        t &= (1 << p + 1) - 1
        if t == 0:
            return ('const', True)
        low = [q for q in sorted(bits) if q <= p]
        if not one & ((1 << p + 1) - 1) and low and t <= 1 << low[0]:
            return some(low)
        bit = ('const', True) if one >> p & 1 else some([p]) if p in bits else ('const', False)
        return ('and' if t >> p & 1 else 'or', [bit, at_least(t, p - 1)])

    if op in ('==', '!='):
        rest = rv ^ one if rv >= 0 else -1
        if rest < 0 or rest & ~sum(1 << p for p in bits):   # a bit no value has, or a set one missing in rv
            f = ('const', False)
        elif not rest:                                       # none set
            f = ('not', some(bits)) if bits else ('const', True)
        else:       # every bit of rv set, every other bit of the mask clear: GPL 20@0x057b `(gnum[27] & 15) == 15`,
            # DS2 GPL 126@0x0622 `(gnum[26] & 3584) == 2048` (the ending)
            f = [some([p]) if rest >> p & 1 else ('not', some([p])) for p in sorted(bits)]
            f = ('and', f) if len(f) > 1 else f[0]
        return f if op == '==' else simplify(('not', f))
    t = rv + (op in ('>', '<='))
    top = max([one.bit_length() - 1, *bits, 0])
    f = ('const', True) if t <= 0 else ('const', False) if t >> top + 1 else simplify(at_least(t, top))
    return f if op in ('>', '>=') else simplify(('not', f))


def _mask_formula(e, env, chunk):
    """`v`, `v & k`, `v op c` or `c op v` as a condition, v a masked copy (note_mask) -> formula, or None."""
    if e[0] == 'var' or len(e[1]) == 3 and e[1][1] == '&':
        return _bit_test(e, '!=', 0, env, chunk)
    if len(e[1]) != 3 or e[1][1] not in _FLIP:
        return None
    l, op, r = e[1]
    f = _bit_test(l, op, static(r, env, chunk), env, chunk)
    return f if f is not None else _bit_test(r, _FLIP[op], static(l, env, chunk), env, chunk)


def _mask_var_test(l, op, r, env, chunk):
    """`(v & w) op 0` and `(v & w) == w`, both variables only known at run time (DS2 GPL 293@0x006a
    `gnum[131] & lnum[0]`, the arena ladder's bit after a cut) -> GemRB's GlobalBAndGlobal[Exact], or None."""
    m, r = unwrap(l), unwrap(r)
    if m[0] != 'bin' or len(m[1]) != 3 or m[1][1] != '&':
        return None
    v, w = unwrap(m[1][0]), unwrap(m[1][2])
    if not _num_var(v) or not _num_var(w):
        return None
    if op in ('==', '!=') and r == w:
        trig, neg = 'GlobalBAndGlobalExact', op == '!='
    else:
        rv = static(r, env, chunk)
        if (op, rv) in (('>', 0), ('!=', 0), ('>=', 1)):
            trig, neg = 'GlobalBAndGlobal', False
        elif (op, rv) in (('==', 0), ('<=', 0), ('<', 1)):
            trig, neg = 'GlobalBAndGlobal', True
        else:
            return None
    for x in (v, w):
        k = env.get(var_key(x, chunk))
        if k is STALE:
            raise NeedsCut(gpl_text(x))
        if k is not None:                          # a known side was never stored, or its write is still queued
            return None
    f = ('lit', f'{trig}("{var_name(v[1], v[2], chunk)}","GLOBAL","{var_name(w[1], w[2], chunk)}","GLOBAL")')
    return ('not', f) if neg else f


# DS2 GPL 170's relic masks of gnum[92] (actions.mask_step). (chunk, variable) -> (u, bit): the variable is `bit` when
# u has it (found, not reported yet), and is never stored. LOST_BITS: it is u without the bits its global holds.
MASK_VARS = {(170, 'lnum', n): (('var', 'gnum', 92), 8 << n - 1) for n in (1, 2, 3)}
LOST_BITS = {(170, 'lnum', 0): ('var', 'gnum', 92)}


def mask_var_formula(e, env, chunk):
    """A test on those masks, on their source, else None: `v == bit`; `((v1 + v2 + v3) & bits) == 0` (0x02a2, no relic
    to report: the menu may close); `(v & bit) > 0` with v of LOST_BITS."""
    if GAME != 'ds2' or (chunk, 'lnum', 0) not in LOST_BITS or e[0] != 'bin' or len(e[1]) != 3:
        return None
    l, op, c = unwrap(e[1][0]), e[1][1], static(e[1][2], env, chunk)
    var = lambda x: MASK_VARS.get((chunk, *x[1:3])) if x[0] == 'var' else None
    if var(l) and (op, c) == ('==', var(l)[1]):
        u, bit = var(l)
        return _bit_test(('bin', (u, '&', ('num', bit))), '==', bit, env, chunk)
    if c != 0 or l[0] != 'bin' or len(l[1]) != 3 or l[1][1] != '&':
        return None
    s, k = unwrap(l[1][0]), static(l[1][2], env, chunk)
    if op == '>' and s[0] == 'var' and (chunk, *s[1:3]) in LOST_BITS:
        has = _bit_test(('bin', (LOST_BITS[chunk, s[1], s[2]], '&', ('num', k))), '>', 0, env, chunk)
        return simplify(('and', [has, ('not', _bit_test(l, '>', 0, env, chunk))]))
    vs = [var(unwrap(x)) for x in s[1][::2]] if s[0] == 'bin' and set(s[1][1::2]) == {'+'} else [None]
    if op != '==' or not all(vs) or sum(b for _, b in vs) != k:
        return None
    return _bit_test(('bin', (vs[0][0], '&', ('num', k))), '==', 0, env, chunk)


BIT_MODES = {'|': 2, '&~': 4, '&': 1}     # GemRB BitOp OR / NAND / AND (globals.h), for BitGlobal


def bit_set_actions(tgt, val, env, chunk, unknown):
    """`v = v | k` / `v = v &~ k` (k constant; GPL 137@0x0c26 `gnum[84] = gnum[84] | 1`, or DS2 obj.7) ->
    [BitGlobal(...)], or None. A known value of v stays known; in scripts (`unknown is STALE`) v becomes STALE
    so a later test cuts to a new block; in dialogs (`unknown is OPAQUE`) known set/cleared bits are tracked in
    `('bits', set_mask, clr_mask)` so a test before the queued BitGlobal runs still sees the right bits. So they are in
    an area init that is one pass (bafbuild.ONE_PASS)."""
    e = unwrap(val)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in BIT_MODES:
        return None
    if unwrap(e[1][0]) != tgt:
        return None
    bt = _bit_target(tgt, env, chunk)
    k = static(e[1][2], env, chunk)
    if bt is None or not isinstance(k, int) or isinstance(k, bool):
        return None
    n, key = bt
    op = e[1][1]
    old = env.get(key, GLOBAL_CONST.get(key))
    if isinstance(old, int) and not isinstance(old, bool):
        env[key] = old | k if op == '|' else old & ~k if op == '&~' else old & k
    elif (unknown is OPAQUE or '_one_pass' in env) and old is not OPAQUE and old is not STALE:
        s, c, tail = (old[1], old[2], old[3:]) if is_bits(old) else (0, 0, ())
        env[key] = (('bits', s | k, c & ~k) if op == '|' else ('bits', s & ~k, c | k) if op == '&~'
                    else ('bits', s & k, c | (~k & 0xFFFFFFFF))) + tail
    else:
        env[key] = unknown
    if tgt[0] == 'field':
        _drop_copies(env, key, unknown)
    return [f'BitGlobal("{n}","GLOBAL",{k},{BIT_MODES[op]})']


_BIT_OPS = ('&', '|', '&~')
MASK_TMP = 'DSBIT'                         # + depth: a part of a masked value while its parts are combined


def _has_bit_op(e):
    return e[0] == 'bin' and (any(o in _BIT_OPS for o in e[1][1::2]) or any(_has_bit_op(x) for x in e[1][::2]))


def _build_value(e, dst, env, chunk, depth):
    """Actions that leave the value of `e` (left to right, as GPL computes it) in the global `dst`, or None."""
    e = unwrap(e)
    v = static(e, env, chunk)
    if isinstance(v, int):
        return [f'SetGlobal("{dst}","GLOBAL",{int(v)})']
    if _num_var(e):
        src = var_name(e[1], e[2], chunk)
        if src is None or env.get(var_key(e, chunk)) is OPAQUE:    # its global may never have been written
            return None
        return [] if src == dst else [f'SetGlobal("{dst}","GLOBAL",0)', f'AddGlobals("{dst}","{src}")']
    if e[0] != 'bin' or len(e[1]) < 3:
        return None
    acts = _build_value(e[1][0], dst, env, chunk, depth)
    for op, r in zip(e[1][1::2], e[1][2::2]):
        if acts is None:
            return None
        r, k = unwrap(r), static(r, env, chunk)
        if isinstance(k, int):
            k = int(k)
            if op in BIT_MODES:
                acts.append(f'BitGlobal("{dst}","GLOBAL",{k},{BIT_MODES[op]})')
            elif op in ('+', '-'):
                acts.append(f'IncrementGlobal("{dst}","GLOBAL",{k if op == "+" else -k})')
            elif op in ('*', '/') and k > 0 and k & (k - 1) == 0:
                acts.append(f'{"GlobalShL" if op == "*" else "GlobalShR"}("{dst}","GLOBAL",{k.bit_length() - 1})')
            else:
                return None
            continue
        src = var_name(r[1], r[2], chunk) if _num_var(r) and env.get(var_key(r, chunk)) is not OPAQUE else None
        if src is None:
            src = f'{MASK_TMP}{depth}'
            part = _build_value(r, src, env, chunk, depth + 1)
            if part is None:
                return None
            acts += part
        if op == '+':
            acts.append(f'AddGlobals("{dst}","{src}")')
        elif op in ('-', '|', '&', '&~'):
            if op in ('|', '&~'):
                acts.append(f'GlobalBOrGlobal("{dst}","GLOBAL","{src}","GLOBAL")')
            if op == '&':
                acts.append(f'GlobalBAndGlobal("{dst}","GLOBAL","{src}","GLOBAL")')
            if op in ('-', '&~'):                      # a &~ b = (a | b) - b
                acts.append(f'GlobalSubGlobal("{dst}","GLOBAL","{src}","GLOBAL")')
        else:
            return None
    return acts


def masked_set_actions(tgt, val, env, chunk, unknown):
    """`v = <an expression with bit operators>` of variables known only at run time (DS2 MAS 51@0x04ad
    `lnum[1] = (gnum[92] & 7) * 64`, `gnum[92] = gnum[92] | lnum[1]`, GPL 170@0x02c7) -> the actions that compute
    it in v's global, or None. In scripts (`unknown is STALE`) a later test of v cuts; in dialogs it reads the
    global in a state after the write (dlgbuild.branch, separate_arithmetic_reads). A masked copy is tested on
    its source instead (note_mask), which needs neither."""
    val = unwrap(val)
    if not _num_var(tgt) or not _has_bit_op(val):
        return None
    name, key = var_name(tgt[1], tgt[2], chunk), var_key(tgt, chunk)
    if name is None:
        return None
    first = val
    while first[0] == 'bin':
        first = unwrap(first[1][0])
    own = sum(1 for x in _vars_in(val) if tuple(x[:3]) == tuple(tgt[:3])) - (tuple(first[:3]) == tuple(tgt[:3]))
    dst = f'{MASK_TMP}0' if own else name             # v is read again after its first write: build it aside
    acts = _build_value(val, dst, env, chunk, 1)
    if acts is None:
        return None
    if own:
        acts += [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{dst}")']
    vec = _bit_vec(val, env, chunk)
    forget(env, key)
    if unknown is STALE:
        env[key] = STALE
    elif any(a.startswith((f'AddGlobals("{name}"', 'GlobalB', 'GlobalS')) and a.split('"')[1] == name for a in acts):
        env.pop(key, None)
    else:                                             # no action dlgbuild.arithmetic_writes knows
        env[key] = OPAQUE
    if vec is not None and not any(tuple(v[:3]) == tuple(tgt[:3]) for _, v, _ in vec[1]):
        note_mask(env, key, vec)
    return acts


SCRATCH_TMP = 'DSSCR'        # scratch global: one term of a sum stored in a DS2 scratch field


def _scratch_sum(val, env, chunk):
    """`gflag[31] + (2 * gflag[93]) + 4` (a sum of variables, each times a constant) -> ([(global, factor)],
    constant), or None. Every variable's global must hold its value once the actions queued so far have run."""
    e = unwrap(val)
    c = static(e, env, chunk)
    if isinstance(c, int) and not isinstance(c, bool):
        return [], c
    if e[0] == 'var' and e[1] not in ('gname', 'gstr', 'lstr'):
        w = env.get(var_key(e, chunk))
        n = var_name(e[1], e[2], chunk)
        held = (f'_sum{var_key(e, chunk)}' in env if w is OPAQUE else
                is_bits(w) or is_flag(w) or not isinstance(w, tuple))
        return ([(n, 1)], 0) if n and held else None
    if e[0] != 'bin':
        return None
    items = e[1]
    if len(items) == 3 and items[1] == '*':
        for a, b in ((items[0], items[2]), (items[2], items[0])):
            k, r = static(a, env, chunk), _scratch_sum(b, env, chunk)
            if isinstance(k, int) and not isinstance(k, bool) and 0 < k <= 255 and r is not None:
                return [(n, f * k) for n, f in r[0]], r[1] * k
        return None
    if any(op != '+' for op in items[1::2]):
        return None
    terms, const = [], 0
    for x in items[::2]:
        r = _scratch_sum(x, env, chunk)
        if r is None:
            return None
        terms += r[0]; const += r[1]
    return terms, const


def _add_terms(n, terms):
    """Actions of `n += factor * global` for each term: SCRATCH_TMP doubles from the highest factor bit down, each
    step adding the globals whose factor has that bit (eight flags packed in a byte: 17 actions)."""
    if all(f == 1 for _, f in terms):
        return [f'AddGlobals("{n}","{src}")' for src, _ in terms]
    acts = [f'SetGlobal("{SCRATCH_TMP}","GLOBAL",0)']
    for b in range(max(f for _, f in terms).bit_length() - 1, -1, -1):
        if len(acts) > 1:
            acts.append(f'AddGlobals("{SCRATCH_TMP}","{SCRATCH_TMP}")')
        acts += [f'AddGlobals("{SCRATCH_TMP}","{src}")' for src, f in terms if f >> b & 1]
    return acts + [f'AddGlobals("{n}","{SCRATCH_TMP}")']


def _written(env, key):
    """Variable `key` gets a new value outside a plain SET: what env knew of the old one, and its copies, go."""
    for x in ('_cases', '_copyu', '_srch', '_count', '_counted'):
        env.pop(f'{x}{key}', None)
    forget(env, key)
    forget_copies(env, key)


def flag_sum_actions(tgt, val, env, chunk, unknown, add=False):
    """DS2 `v = gflag[31] + (2 * gflag[93]) + ...` (GPL 46@0x201b, 102@0x0908: flags packed for a scratch field's
    store; some may be known on this path), or `v += <such a sum>` (`add`) -> actions computing it in v's global,
    or None. Nothing but flags and constants, and no plain copy `v = flag`."""
    if GAME != 'ds2' or tgt[0] != 'var' or tgt[1] not in ('lnum', 'gnum', 'lbignum', 'gbignum'):
        return None
    n, key = var_name(tgt[1], tgt[2], chunk), var_key(tgt, chunk)
    r = _scratch_sum(val, env, chunk) if n else None
    copies = {var_name(k[0], k[1], k[2] if len(k) > 2 else chunk) for k, v in env.items()
              if is_bits(v) and len(v) > 3 and k != key}          # bits of the old value kept (GPL 61@0x1243)
    if r is None or not r[0] or not (add or unwrap(val)[0] == 'bin'):
        return None
    if not all(m in copies or re.match(r'GF|L\d+F', m) for m, _ in r[0]):
        return None
    old = env.get(key)
    if add and old is OPAQUE and f'_sum{key}' not in env:
        return None                                # v's global may never have been written
    _written(env, key)
    env[key] = unknown
    env[f'_sum{key}'] = True                       # OPAQUE to tests, but its global holds the sum
    fs = {} if add else _flag_vars(val, env, chunk, {})
    if fs and len(fs) == len(r[0]) <= 4 and all(k[0] == 'gflag' for k in fs):
        env[f'_sum{key}'] = (hashable(val), tuple(fs.items()))          # tests read the flags (_subst_sums)
    known = isinstance(old, int) and not isinstance(old, bool)
    pre = [] if add and not known else [f'SetGlobal("{n}","GLOBAL",{r[1] + (old if add else 0)})']
    if not pre and r[1]:
        pre = [f'IncrementGlobal("{n}","GLOBAL",{r[1]})']
    return pre + _add_terms(n, r[0])


def scratch_set_actions(tgt, val, env, chunk, unknown):
    """DS2 `obj.f = ...` of a scratch field (F_DS2_SCRATCH; SET, SETRECORD or REQUEST 49) -> actions, or None if
    `tgt` is no such field of a known object or the value has no expression: `obj.f | k`, `&~ k`, a constant, a
    variable or a sum of variables (GPL 46@0x201b), or `obj.f | <sum>` where the sum's bits are known clear (GPL
    35@0x13fd saves gflags 31 and 93 in the NPC's bits 0 and 1). `unknown`: see bit_set_actions."""
    e = unwrap(val)
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '|' and unwrap(e[1][0]) == tgt:
        fb = field25_bit(tgt, static(e[1][2], env, chunk), env, chunk)
        if fb:                                                # DS172's bits, one global each
            env[fb[1]] = 1
            return [f'SetGlobal("{fb[0]}","GLOBAL",1)']
    sv = scratch_var(tgt, env)
    if sv is None:
        return None
    n, key = sv
    acts = bit_set_actions(tgt, val, env, chunk, unknown)
    if acts is not None:
        return acts
    e, old = unwrap(val), env.get(key)
    v = static(val, env, chunk)
    if isinstance(v, int) and not isinstance(v, bool):
        v = v if key[0] in ('f7', 'f3') else v & 255                  # 25 and 33 are bytes
        env[key] = v
        _drop_copies(env, key, unknown)
        return [f'SetGlobal("{n}","GLOBAL",{v})']
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '|' and unwrap(e[1][0]) == tgt:
        r = _scratch_sum(e[1][2], env, chunk)
        clear = old[2] if is_bits(old) else ~old if isinstance(old, int) and not isinstance(old, bool) else 0
        flags = r is not None and all(re.match(r'GF|L\d+F', m) for m, _ in r[0])   # 0 or 1: one bit
        bits = [f for _, f in r[0]] if flags else []
        const = r[1] if flags else 0                           # flags known on this path
        if flags and len(set(bits)) == len(bits) and not const & sum(bits) and \
                all(f & (f - 1) == 0 and f & clear for f in bits):
            env[key] = (('bits', old[1] | const, old[2] & ~sum(bits) & ~const)
                        if is_bits(old) and unknown is OPAQUE else unknown)
            _drop_copies(env, key, unknown)
            pre = ([f'SetGlobal("{n}","GLOBAL",{old | const})'] if isinstance(old, int) else
                   [f'BitGlobal("{n}","GLOBAL",{const},{BIT_MODES["|"]})'] if const else [])
            return pre + _add_terms(n, r[0])
    r = _scratch_sum(val, env, chunk)
    w = env.get(var_key(e, chunk)) if e[0] == 'var' else None
    same = is_bits(w) and len(w) > 3 and w[4] == key          # read, changed and stored back: still that field
    env[key] = w[:3] if same and unknown is OPAQUE else unknown
    _drop_copies(env, key, unknown, keep=var_key(e, chunk) if same else None)
    return None if r is None else [f'SetGlobal("{n}","GLOBAL",{r[1]})'] + _add_terms(n, r[0])


def scratch_read_actions(tgt, val, env, chunk, unknown):
    """DS2 `v = obj.f` or `v = obj.f & k` of a scratch field (REQUEST 48 too, gplir.scratch_read) -> actions copying
    the field's global into v's, or None. Tests on v read the field's global while nothing writes it (is_bits)."""
    e, k = unwrap(val), None
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '&':
        e, k = unwrap(e[1][0]), static(e[1][2], env, chunk)
        if not isinstance(k, int) or isinstance(k, bool) or k < 0:
            return None
    if tgt[0] != 'var' or tgt[1] == 'gname':
        return None
    x = env.get(var_key(e, chunk)) if e[0] == 'var' and k is not None and e != tgt else None
    if is_bits(x) and len(x) > 3:                    # `lnum[1] = lnum[0] & 7`, lnum[0] such a copy (GPL 61@0x1239)
        n, m = var_name(tgt[1], tgt[2], chunk), var_name(e[1], e[2], chunk)
        forget(env, var_key(tgt, chunk))
        env[var_key(tgt, chunk)] = ('bits', x[1] & k, x[2] | (~k & 0xFFFFFFFF), *x[3:])
        return [f'SetGlobal("{n}","GLOBAL",0)', f'AddGlobals("{n}","{m}")',
                f'BitGlobal("{n}","GLOBAL",{k},{BIT_MODES["&"]})']
    sv = scratch_var(e, env)
    name = var_name(tgt[1], tgt[2], chunk) if sv else None
    if not name:
        return None
    (src, fkey), vk = sv, var_key(tgt, chunk)
    env.pop(f'_cases{vk}', None)
    forget(env, vk)
    cur = env.get(fkey)
    if isinstance(cur, int) and not isinstance(cur, bool):
        env[vk] = cur if k is None else cur & k
        return [f'SetGlobal("{name}","GLOBAL",{env[vk]})']
    if cur is OPAQUE or cur is STALE:
        env[vk] = unknown
        if unknown is OPAQUE and f'_lost{e[1:]}' not in env:
            env[f'_sum{vk}'] = True                  # the field's last write is in its global, so v's gets it
    else:
        s, c = cur[1:3] if is_bits(cur) else (0, 0)
        env[vk] = ('bits', s, c, src, fkey) if k is None else ('bits', s & k, c | (~k & 0xFFFFFFFF), src, fkey)
    return [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{src}")'] + (
        [f'BitGlobal("{name}","GLOBAL",{k},{BIT_MODES["&"]})'] if k is not None else [])


def scratch_formula(n, x, op, c, mask=0xFFFF):
    """`v op c` for a scratch field's global `n`, or a variable copied from one: `x` its env value (None or bits)."""
    if is_bits(x):
        n = x[3] if len(x) > 3 else n
        if x[1] or x[2]:
            return mask_formula(n, x, mask, op, c)
    g = lambda trig: ('lit', f'{trig}("{n}","GLOBAL",{c})')
    return {'==': g('Global'), '!=': ('not', g('Global')), '>': g('GlobalGT'), '<': g('GlobalLT'),
            '>=': ('not', g('GlobalLT')), '<=': ('not', g('GlobalGT'))}[op]


def copy_formula(e, env, chunk):
    """A test (`v`, `v op c`) of a variable copied from a scratch field (scratch_read_actions) -> formula, or
    None."""
    v, op, c = e, '!=', 0
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP:
        v, op, c = unwrap(e[1][0]), e[1][1], static(e[1][2], env, chunk)
        if v[0] != 'var':
            v, op, c = unwrap(e[1][2]), _FLIP[op], static(e[1][0], env, chunk)
    if v[0] != 'var' or not isinstance(c, int) or isinstance(c, bool):
        return None
    x = env.get(var_key(v, chunk))
    if not is_bits(x) or len(x) < 4:
        return None
    return scratch_formula(x[3], x, op, c, 0xFFFF if x[4][0] == 'f7' else 255)


def scratch_copy_actions(tgt, val, env, chunk, unknown):
    """DS2 REQUEST 49 on the item being used (its use counter, field 7): `obj.7 = var` / `var + k` of a value known
    only at run time, also one scratch_set_actions cannot vouch for -> actions copying the variable's global into
    the field's, or None."""
    sv = scratch_var(tgt, env)
    e, k = unwrap(val), 0
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in ('+', '-') and isinstance(static(e[1][2], env, chunk), int):
        e, k = unwrap(e[1][0]), static(e[1][2], env, chunk) * (1 if e[1][1] == '+' else -1)
    if sv is None or e[0] != 'var' or e[1] not in ('lnum', 'gnum'):
        return None
    name = var_name(e[1], e[2], chunk)
    if not name:
        return None
    n, key = sv
    env[key] = unknown
    return ([f'SetGlobal("{n}","GLOBAL",0)', f'AddGlobals("{n}","{name}")']
            + ([f'IncrementGlobal("{n}","GLOBAL",{k})'] if k else []))


def charged_copy_actions(tgt, val, env, chunk, unknown):
    """scratch_copy_actions for the font and the cup (GPL 165@0x055e: the cup cloned out of the font), else None."""
    if GAME != 'ds2' or tgt[0] != 'field' or fpath(tgt) != F_DS2_FIELD7 \
            or _field_oid(tgt[1], env) not in FIELD7_CHARGED:
        return None
    return scratch_copy_actions(tgt, val, env, chunk, unknown)


def field86_set_actions(tgt, val, env, chunk, unknown):
    """DS1 `obj.86 = val` (SET or SETRECORD) -> actions, or None if not a known object's field 86."""
    if tgt[0] != 'field' or fpath(tgt) != F_DS1_CHARGES:
        return None
    f86 = field86_var(tgt, env)
    if f86 is None:
        return None
    n, key, init_c = f86
    v = static(val, env, chunk)
    if isinstance(v, int) and not isinstance(v, bool):
        env[key] = v
        g = (init_c - v) if init_c > 0 else v
        return [f'SetGlobal("{n}","GLOBAL",{g})']
    rl = rand_linear(val, env, chunk)
    if rl is not None:
        count, base = rl
        if init_c == 0 and base >= 0:
            env[key] = unknown
            return [f'SetGlobalRandom("{n}","GLOBAL",{base},{base + count - 1})']
        if init_c > 0:
            lo, hi = init_c - (base + count - 1), init_c - base
            if lo >= 0:
                env[key] = unknown
                return [f'SetGlobalRandom("{n}","GLOBAL",{lo},{hi})']
    u = unwrap(val)
    if u[0] == 'var' and u[1] != 'gname':
        src = var_name(u[1], u[2], chunk)
        w = env.get(var_key(u, chunk))
        if src and w is not OPAQUE and not (isinstance(w, tuple) and w[:1] == ('bits',)):
            env[key] = unknown
            if init_c > 0:
                return [f'SetGlobal("{n}","GLOBAL",{init_c})',
                        f'GlobalSubGlobal("{n}","GLOBAL","{src}","GLOBAL")']
            return [f'SetGlobal("{n}","GLOBAL",0)', f'AddGlobals("{n}","{src}")']
    env[key] = unknown
    return None


def field86_read_actions(tgt, val, env, chunk):
    """DS1 `var = obj.86` -> actions copying `F86_<oid>` into `var`'s global, or None."""
    u = unwrap(val)
    if tgt[0] != 'var' or tgt[1] == 'gname' or u[0] != 'field' or fpath(u) != F_DS1_CHARGES:
        return None
    name = var_name(tgt[1], tgt[2], chunk)
    f86 = field86_var(u, env)
    if not name or f86 is None:
        return None
    src, fkey, init_c = f86
    vk = var_key(tgt, chunk)
    cur = env.get(fkey)
    if isinstance(cur, int) and not isinstance(cur, bool):
        env[vk] = cur
        return [f'SetGlobal("{name}","GLOBAL",{cur})']
    if cur is OPAQUE:
        return None
    env[vk] = STALE
    if init_c > 0:
        return [f'SetGlobal("{name}","GLOBAL",{init_c})',
                f'GlobalSubGlobal("{name}","GLOBAL","{src}","GLOBAL")']
    return [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{src}")']


_FLIP = {'==': '==', '!=': '!=', '>': '<', '<': '>', '>=': '<=', '<=': '>='}

SLAB_FAR = 100         # more cells than the stones' region 3F has between a stone and the party that steps on one
FAR = 128                  # DS cells: a region's width
RANGE_ABSENT = 900     # RANGE(a, b) is 999 when b is not in the area (dead or gone); scripts test < 999, < 900
TALKER_SIDE = ('LastTalkedToBy', 'Player1')
STATE_DEAD = 0x800     # GemRB state bit; the port ships no state.ids, so the number
STATE_STUNNED = 0x8    # GemRB state bit (ie_stats.h STATE_STUNNED)
# script names ('"DS<oid>"') of objects a TELEPORT to storage region 255 hides (Deactivate) and a later TELEPORT
# shows again (driver.Ctx sets it from scan_returning). GemRB finds a hidden actor by name, so InMyArea stays
# true; IsActive (Actor::Schedule with checkhide) is false while it is hidden.
STORED_NAMES = set()
# objects placed more than once in one area (driver.Ctx; a partial build adds main's, crossregion): "is another
# DS<oid> here" needs the living-copy count (alive_var), a name reaches one copy only
MULTI_COPY = set()


def here_formula(a):
    """Object `a` (a script name or object spec) is in the script's area: InMyArea, alive, and not hidden in
    storage (`STORED_NAMES`)."""
    parts = [('lit', f'InMyArea({a})'), ('not', ('lit', f'StateCheck({a},{STATE_DEAD})'))]
    if a in STORED_NAMES:
        parts.append(('lit', f'IsActive({a})'))
    return ('and', parts)


# objects always in the area a script runs in (the party's; LastTrigger: who entered the trigger region)
PARTY_SIDE = ('Myself', 'LastTrigger') + TALKER_SIDE


def door_of(ref, env):
    """IE object text '"DS<oid>"' of a DS door -> (doors.DoorRef, placed in this script's region), else None.
    Only in scripts: bafbuild sets env['_door']."""
    m = re.fullmatch(r'"DS(\d+)"', ref or '')
    return env['_door'](int(m.group(1))) if m and '_door' in env else None


def scenery_of(ref, env):
    """IE object text '"DS<oid>"' of an object placed in this script's region as scenery only (an ETAB object
    that is no actor anywhere: an info point, task ds2-info-point-object-guard) -> True, else False. No actor
    has its name, so InMyArea("DS<oid>") is always false; DS sees it in the region for good. Only in scripts:
    bafbuild sets env['_scenery']."""
    m = re.fullmatch(r'"DS(\d+)"', ref or '')
    return bool(m and '_scenery' in env and env['_scenery'](int(m.group(1))))


def dialog_door(ref, env):
    """In a dialog: IE object text '"DS<oid>"' is a door and no actor (InMyArea is always false). Taken as
    present: the state test after the guard (door_closed) and OpenDoor find nothing in another area. A door that
    is placed as an actor too (DIALOG_ACTOR: guard 281 of D1RG1D, doors that can be attacked: 1139, 2187) keeps
    its InMyArea test: its attack handler removes it."""
    m = re.fullmatch(r'"DS(\d+)"', ref or '')
    return bool(m and '_door' not in env and DIALOG_DOOR is not None
                and DIALOG_DOOR(int(m.group(1))) is not None
                and not (DIALOG_ACTOR is not None and DIALOG_ACTOR(int(m.group(1)))))


def presence_formula(a, b, env):
    """RANGE(a, b) != 999 in a script ("are both in this region"), where one side is the owner or the party
    and the other is not Myself: a door is placed in one region and never removed, so it is a constant;
    another object X is InMyArea(X) and alive. None: not such a test."""
    for x, y in ((a, b), (b, a)):
        if y is not None and y not in PARTY_SIDE and scenery_of(x, env) and not scenery_of(y, env):
            return here_formula(y)       # X is placed here for good: "both here" is "Y here" (MAS 51@0x0113)
    if b not in PARTY_SIDE:
        a, b = b, a
    if b not in PARTY_SIDE or a is None or a in PARTY_SIDE:
        return None
    door = door_of(a, env)
    if door is not None:
        return ('const', door[1])
    if scenery_of(a, env):
        return ('const', True)
    if b == 'Myself':
        return None                      # range_formula's own InMyArea case (and its area-host check)
    return here_formula(a)


def slab_of(ref):
    """IE object text '"DS<oid>"' of a stone that scripts take away and put back (doors.SLABS, DS2 only) -> its oid,
    else None."""
    import doors
    m = re.fullmatch(r'"DS(\d+)"', ref or '') if GAME == 'ds2' else None
    return int(m.group(1)) if m and any(int(m.group(1)) in s for s in doors.SLABS.values()) else None


def slab_there(oid):
    """The stone `oid` lies in the region: its door is open (rgn2area.add_slabs)."""
    import doors
    return ('lit', f'OpenState("{doors.slab_name(oid)}",TRUE)')


MIRROR_PARTY = ('Player1', 'LastTrigger', 'LastTalkedToBy')   # the party's side of a creature-measured RANGE


def mirror_var(oid, r, other=None):
    """RANGE mirror of creature `oid` at `r` search-map units (a creature with several copies, driver.range_mirror):
    MYAREA = how many of its copies in the area have Player1 (or creature `other`, task range-creature-pair)
    within r, LOCALS (same name, per copy) = this copy is counted (bafbuild.mirror_blocks)."""
    return f'DSRG{oid}_{r}' if other is None else f'DSRG{oid}_{r}_{other}'


def mirror_key_var(oid, key):
    """mirror_var for a driver.range_mirrors key: r (party) or (r, other)."""
    return mirror_var(oid, *key) if isinstance(key, tuple) else mirror_var(oid, key)


def nto_lit(x, trigger):
    """`trigger` evaluated with object `x` as its Sender: NextTriggerObject(x) on the line before it (GemRB #2616,
    due in GemRB 0.9.6, the port's minimum (README); stock 0.9.5 put x into the trigger's object instead). One literal: a negation
    goes on the trigger's line (_lit), and OR(n) does not count the NextTriggerObject line (ParseBCS merges it
    into the next trigger). If no x matches, the pair is false, negated or not (Trigger::Evaluate). Scripts
    only: a dialog's text triggers have no NextTriggerObject."""
    return ('lit', f'NextTriggerObject({x})\r\n{trigger}')


def alive_var(oid):
    """Alive-copy count of creature `oid` in the current area (MYAREA; LOCALS per copy = counted).
    Used when a script tests presence of a multi-copy object (e.g. DS1 arena wave-over check, GPL 3@0x004f):
    GemRB's name lookup returns only the newest copy, which can be a corpse while other copies still live."""
    return f'DSAL{oid}'


def mirror_formula(a, b, op, n, env, los=False):
    """RANGE(party, X) op n in a script whose owner is neither side, X a creature: measured from X with
    NextTriggerObject (task range-mirror-native-nto, replacing the mirror globals of task
    range-party-distance): X present and alive (here_formula; DS: 999 when it is not there) and
    `NextTriggerObject(X) Range(Player1, 3*cells)`. The party's side is measured as Player1 (the party moves
    as one; LastTrigger would be X's own once X is the Sender). RANGE(A, B) between two distinct creatures
    (task range-creature-pair) measures from B (or A when B makes no CRE) to the other, which must be
    present and alive too. env['_mirror'] (driver.range_mirror, set by bafbuild) gives the formula, None when
    X makes no creature (`los`, set for a GET_LOS: see there). Of several copies of X, GemRB's
    NextTriggerObject takes only the first match, so a
    creature with several copies keeps a mirror global that counts every copy (task range-nto-reland).
    None: not such a test."""
    if '_mirror' not in env or n >= RANGE_ABSENT or op not in ('<', '<=', '>', '>='):
        return None
    cells = n if op in ('<=', '>') else n - 1          # near = within `cells` DS cells
    p, x = (b, a) if b in MIRROR_PARTY else (a, b)
    m = re.fullmatch(r'"DS(\d+)"', x or '')
    if p in MIRROR_PARTY and m:
        pairs = [(int(m.group(1)), None)]
    else:
        ma, mb = (re.fullmatch(r'"DS(\d+)"', s or '') for s in (a, b))
        if not (ma and mb) or ma.group(1) == mb.group(1):
            return None
        oa, ob = int(ma.group(1)), int(mb.group(1))
        pairs = [(ob, oa), (oa, ob)]
    if cells < 0:
        return ('const', op == '>=')
    for oid, other in pairs:
        near = env['_mirror'](oid, (env.get('_geom') or areaproj.SHARED).range_units() * cells, other, los)
        if near is not None:
            return near if op in ('<', '<=') else ('not', near)
    return None


def disc_bounds(cell, r):
    """DS cells within distance r of `cell` (DSUN.EXE 0898:000C: the smallest d with d*d >= dx*dx + dy*dy, so
    d <= r is the plain circle) -> DNF of bounds: a few boxes [-w..w] x [-h..h] that hold the whole circle and
    nothing beyond r + 1 (r + 2 from 16 on: the exact steps, 13 boxes for r = 19, made "far from all three
    placements" too big for CNF)."""
    out, last, reach = [], -1, r + (1 if r < 16 else 2)
    for h in range(r, -1, -1):
        if math.isqrt(r * r - h * h) > last:               # a row of the circle no box holds yet
            last = min(r, math.isqrt(reach ** 2 - h * h))
            out.append([cell[0] - last, cell[0] + last, cell[1] - h, cell[1] + h])
    return out


# RANGE(gname[6], name(-X)) < n in creature gname[6]'s own handler, X scenery (no actor has its name): the creature stands
# in the circle round one of X's places. (game, GPL chunk, address of the RANGE). GPL 265: umber hulk 405 and the holes
# 5179 it digs through (task ds2-placed-hostiles-with-sight-scene)
OWNER_BY_SCENERY = {('ds2', 265, 0x0383), ('ds2', 265, 0x03b6)}


def scenery_range_formula(a, b, op, n, env):
    """RANGE(party, X) op n in the handler of an item used from the pack, X an object placed in its region as
    scenery (scenery_of: no actor has its name, so neither Range nor NextTriggerObject finds it) -> the party
    (Player1: it moves as one) stands in the circle round one of X's placements (DS measures to the nearest
    one), else None. DS1 GPL 17@0x0433, the bottle 30042 near 1106 (task ds1-item-30042-region-1d). Other
    scripts have the same test, most of them in DS2: task range-party-scenery-scripts."""
    if not env.get('_geom') or '_placed' not in env or n >= RANGE_ABSENT or op not in ('<', '<=', '>', '>='):
        return None
    owner = env.get('_owner') or (None, False)
    if owner[1] or env.get('_usewith_item') is None or env['_usewith_item'] != owner[0]:
        return None                                        # not bafbuild.item_use
    party, x = (b, a) if b in MIRROR_PARTY else (a, b)
    if party not in MIRROR_PARTY or not scenery_of(x, env):
        return None
    r = n if op in ('<=', '>') else n - 1
    cells = sorted(set(env['_placed'](int(re.fullmatch(r'"DS(\d+)"', x).group(1)))))
    if not cells or r < 0:
        return None
    near = in_boxes('Player1', [bnd for c in cells for bnd in disc_bounds(c, r)], env['_geom'])
    return near if op in ('<', '<=') else simplify(('not', near))


_COPY_REF = re.compile(r'"DS\d+"')


def copy_walk(e, env, chunk):
    """True if condition `e` is RANGE(other, name(-X)) op n with other a copy of X (_is_copy_walk; task
    range-copy-loop): DS measures from one copy to the nearest other copy and makes it "other", so a WHILE
    around it walks from copy to copy, renaming each (GPL 10@0x00f3, GPL 14@0x06eb). The body acts on every
    copy at once here, so one pass is the whole walk (bafbuild leaves the loop at its WEND)."""
    if e[0] != 'bin' or len(e[1]) != 3:
        return False
    s = unwrap(e[1][0])
    if s[0] == 'var' and s[1] != 'gname' and env.get(var_key(s, chunk)) is OPAQUE:
        s = env.get(f'_callv{var_key(s, chunk)}', s)       # lnum[0] = RANGE(..) first (GPL 203@0x01ad)
    return s[0] == 'call' and s[1].name == 'RANGE' and _is_copy_walk(s[1], env, chunk)


def _is_copy_walk(ins, env, chunk):
    """RANGE(gname[8], name(-X)) with "other" (gname[8]) a copy of X; the IR may already hold gname[8] as
    the name(-X) it was set to. Only that shape: two talk sides that resolve to one object
    (RANGE(gname[6], gname[7]), GPL 138) are not a walk."""
    x, y = (unwrap(v) for v in ins.args[:2])
    if y[0] != 'name' or not (tuple(x[:3]) == ('var', 'gname', 8) or tuple(x[:2]) == tuple(y[:2])):
        return False
    try:
        a, b = obj_ref(x, env, chunk), obj_ref(y, env, chunk)
    except Untranslatable:
        return False
    return a == b and bool(_COPY_REF.fullmatch(a or ''))


_RANGE_OPS = {'<': lambda d, n: d < n, '<=': lambda d, n: d <= n, '>': lambda d, n: d > n,
              '>=': lambda d, n: d >= n, '==': lambda d, n: d == n, '!=': lambda d, n: d != n}


REGION_REACH = 162      # DS cells: more than the diagonal of a region (128 x 98), so RANGE > n for n >= 161 means absent


def other_copies_formula(ins, op, n, env, oid):
    """RANGE(gname[7], name(-X)) op n in a handler of creature X itself (`oid`): DS measures to X's matches other
    than gname[7] (yuan-ti dsun-exe-reference "Queries"), so with n beyond any distance in a region (`> 200`,
    `== 999`) it asks "is another living X here?" (GPL 96@0x05b8: the last of ten 119 falls, task
    gap-range-other-copies). The copies may share one script name, which finds the newest one or a corpse, so
    X's own script counts the living ones (env['_other_copies'], driver.Ctx.other_copies). DS1 only.
    None: not such a test (a real distance to the nearest other copy stays untranslated)."""
    sides = [unwrap(x) for x in ins.args[:2]]
    if ins.name != 'RANGE' or '_other_copies' not in env or op not in _CMP or env.get('_sensor'):
        return None
    owner_reg = [tuple(s[:3]) == ('var', 'gname', 7) or (tuple(s[:3]) == ('var', 'gname', 6) and
                 env.get('_actor') == 'owner') for s in sides]        # gname[6] of an attack is the attacker
    if not any(r and tuple(o[:2]) == ('name', oid) for r, o in zip(owner_reg, reversed(sides))):
        return None
    at = {_CMP[op](d, n) for d in range(REGION_REACH)}
    absent = _CMP[op](999, n)
    if len(at) > 1:
        return None                       # depends on the distance
    here = at.pop()
    if here == absent:
        return ('const', here)
    # A resumed ATTACK handler ('attacked'): the DS1 sites asking there (GPL 41 and 173) test the creature's status > 2
    # first. It is dead, has left the count by now, and a survivor may run the rest: any living copy is another one.
    others = env['_other_copies'](oid, 0 if env.get('_actor') == 'attacked' else 1)
    return others if here else ('not', others)


def others_formula(ins, a, b, env):
    """RANGE(gname[7], name(-X)) as a presence test ("is a (nother) X still here", DS2 GPL 245@0x06c2: the
    yuan-ti are beaten when no 433, 434, 467, 432 and 6 is left) in the handler of creature gname[7], or in a
    dialog it started. `a`, `b`: the sides as object text. gname[7] itself is in the area, so only X is tested.
    X placed more than once, or gname[7]'s own kind (El's death asks for another El): its living-copy count (alive_var; instances.count_blocks keeps it), since a name
    finds one copy. DS's search skips the source, so when gname[7] is an X, its own copy does not count: in its
    script it is still in the count (even in the Die() pass, whose decrement is queued); by the time a dialog
    runs, the dead copy has left it, and so it has in a resume unit (env['_resumed']): the area script runs those of a
    dying copy (env['_dying'], bafbuild.dying_cut). In an item's USE handler gname[7] is the item (the conche, GPL 246@0x09eb): it is with the
    party and no copy of X, so only X is tested there too. None: not such a test."""
    sides = [unwrap(x) for x in ins.args[:2]]
    if tuple(sides[0][:3]) != ('var', 'gname', 7):
        sides, (a, b) = sides[::-1], (b, a)
    if tuple(sides[0][:3]) != ('var', 'gname', 7) or sides[1][0] != 'name':
        return None
    if env.get('_usewith_item') is not None:
        oid = abs(sides[1][1])
        if oid not in MINDS or oid == env['_usewith_item']:
            return None
        return ('lit', f'GlobalGT("{alive_var(oid)}","MYAREA",0)') if oid in MULTI_COPY \
            else here_formula(f'"{obj_script_name(oid)}"')
    if '_click_owner' in env:
        return None
    script = '_owner' in env or '_geom' in env
    if script and not (env.get('_owner') or (None, False))[1]:
        if not env.get('_dying'):
            return None                                    # an area host: gname[7] is no creature
        if abs(sides[1][1]) in MINDS and abs(sides[1][1]) not in MULTI_COPY and a != b:
            return here_formula(b)                         # its corpse stands for nothing: X alone is asked
    if a != 'Myself' and not _COPY_REF.fullmatch(a or '') and (script or a is not None):
        return None                                        # (a dialog an object started: gname[7] is None there)
    oid = abs(sides[1][1])
    if (oid in MULTI_COPY or a == b) and oid in MINDS:                 # a creature (MINDS: monsters.json), not scenery
        return ('lit', f'GlobalGT("{alive_var(oid)}","MYAREA",{int(script and a == b and not env.get('_resumed'))})')
    # scripts: range_formula's own InMyArea and scenery cases do (gname[7] is Myself there)
    return None if script or oid not in MINDS else here_formula(f'"{obj_script_name(oid)}"')


def _others_test(e):
    """RANGE(gname[7], name(-X)) op n as a presence test (others_formula)."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in _RANGE_OPS:
        return False
    r, n = unwrap(e[1][0]), unwrap(e[1][2])
    return (r[0] == 'call' and r[1].name == 'RANGE' and n[0] == 'num' and n[1] >= RANGE_ABSENT
            and tuple(unwrap(r[1].args[0])[:3]) == ('var', 'gname', 7) and unwrap(r[1].args[1])[0] == 'name')


def others_chain(e, ch, k, tgt, env):
    """`IF others gone { IF others gone { .. } }` (ch.ins[k] the first IF, `e` its condition, `tgt` its jump) with
    nothing between and every jump to the same place: one condition (DS2 GPL 245@0x06c2-0x070f, five deep). As
    five forks they used up a block's branches, and the rest was cut into a resume unit, which a dying creature
    (one script pass) never runs. -> (condition, address of the innermost body)."""
    def past(addr):
        j = ch.index(addr)
        while j is not None and j < len(ch.ins) and ch.ins[j].name == 'ENDIF':
            j += 1
        return j
    es, end = [e], past(tgt)
    while _others_test(es[-1]) and k + 2 < len(ch.ins) and ch.ins[k + 1].name == 'ACCUM' and ch.ins[k + 2].name == 'IF' \
            and _others_test(ch.ins[k + 1].args[0]) and past(gplir.addr_of(ch.ins[k + 2].args[0])) == end:
        es.append(ch.ins[k + 1].args[0]); k += 2
    if len(es) == 1:
        return e, ch.ins[k].addr + ch.ins[k].size
    set_register(env, REG_OTHER, None)
    return ('bin', [y for i, x in enumerate(es) for y in ((x,) if i == 0 else ('&&', x))]), ch.ins[k].addr + ch.ins[k].size


# Items that lie on the ground only where the party drops them (DS1): the genie's bottle, the smith's pliers, the wyvern
# hook. What the party drops becomes a pile GemRB makes, without a name: no trigger and no Python function finds one
# ("Items on the ground", item-conversion.md). A test for one near somebody is then false, as in DS while the party or its
# owner carries it (GPL 149@0x03b1: an item in a pack is 999 away). GPL 8@0x10d6 was taken as true: the guard 89 said
# "There it is!" with no pliers in sight (task ds1-untranslated-sites-rest)
# (DS2: the kreen egg 3018, handed to the party. GPL 122@0x21ae taken as true: Traxiss never asked for it; the bust 3220
# laid by hand on the pedestal's 3222, GPL 99@0x0079. The award for using one with the other, 101@0x053c, needs no pile: DS3220.baf)
DROPPED_ITEMS = {'ds1': {30029, 30032, 30039}, 'ds2': {3018, 3220}}


def _dropped_item(ins):
    return any(x[0] == 'name' and x[1] in DROPPED_ITEMS.get(GAME, ()) for x in map(unwrap, ins.args[:2]))


def talk_presence(ins, env):
    """RANGE(gname[7|12], name(-X)) farther than any region is wide, in a DS2 talk: the creature of the talk is here, so the
    question is whether X is (GPL 240@0x0cb1: is the patient 176 alive). Not measured at run time: the
    presence triggers also find X in another room of the region (submap_rooms), a cell only in this one. None: not
    such a test, or X is the register's own kind (another copy, GPL 297@0x019e)."""
    if GAME != 'ds2' or ins.name != 'RANGE':
        return None
    reg, x = (unwrap(e) for e in ins.args[:2])
    if reg[:3] not in (('var', 'gname', 7), ('var', 'gname', REG_OTHER1)) or x[0] != 'name' \
            or env.get(f'_regid{reg[2]}') == x[1]:
        return None
    ref = f'"{obj_script_name(x[1])}"'
    return ('const', True) if scenery_of(ref, env) or dialog_door(ref, env) else here_formula(ref)


def _own_chest_point(env, oid):
    # GPL 38's berry handler runs on three targets. Only 2202 runs on the single placed
    # point itself: RANGE finds that point and gname[8] needs no nearest-copy selector.
    return GAME == 'ds2' and oid == 2202 and env.get('_usewith_point') == oid


def range_formula(ins, op, n, env, chunk):
    """RANGE(a, b) op n (distance in DS cells; 999 = not in the area) -> Range / InMyArea triggers.
    IE's Range(o, r) measures from the script's owner (Myself) to o, true when within r search-map units
    (3 per DS cell, as the sight guards; 4 per DS cell for talker-side guards in dialogs so a vertical
    approach at 12 px/search-cell is never stricter than DS's 48x48 px cell). One side must be Myself,
    or (in a talk) the talker: the owner stands next to the talker, so the talker's distance to o is the
    owner's. In a script (bafbuild sets _owner/_geom) the owner must be one side (an area owner has no
    position, so only presence tests), or the sides are the party and a creature (mirror_formula)."""
    if _dropped_item(ins) and op in _RANGE_OPS:
        return ('const', _RANGE_OPS[op](999, n))
    script = '_owner' in env or '_geom' in env
    area_host = script and not (env.get('_owner') or (None, False))[1]
    if area_host and env.get('_usewith_item') is not None and env['_usewith_item'] == (env.get('_owner') or (None,))[0] \
            and [unwrap(x)[:3] for x in ins.args[:2]] == [('var', 'gname', 5), ('var', 'gname', 7)]:
        return ('const', _CMP[op](0, n))      # an item used from the pack (bafbuild.item_use) is with its user
    regs = [_reg_side(x) for x in ins.args[:2]] if ins.name == 'RANGE' else []
    if regs and regs[0] == 5 and op == '<' and n == RANGE_ABSENT and \
            _own_chest_point(env, obj_id(ins.args[1], env, chunk)):
        return ('const', True)       # 38@0x051f: the clicked chest is here, but has no actor for InMyArea
    if script and (GAME, chunk, ins.addr) == ('ds1', 137, 0x0f8e) and env.get('_actor') in ('attacker', 'attacked') \
            and env.get(f'_reg{REG_OTHER1}') == 'Myself':
        # The other conjunct requires a dead victim. Only the victim can measure
        # to the killer, so a dying cut carries the answer into the area script.
        if not area_host and (op, n) == ('>', 4):
            return alarm_far(env)
    if script and 7 in regs and op in _RANGE_OPS and env.get('_usewith_item') is not None \
            and env['_usewith_item'] != (env.get('_owner') or (None,))[0]:
        # USEWITH with the item first: gname[7] is the item in the pack, which stands nowhere in the region. GPL
        # 149@0x03b1 (the pick at the dig spots) says "too far away" when RANGE(gname[5], gname[7]) < 4, so DS
        # measures it as far away: 999, as any object that is not there (task range-gname6-actor-handlers). Not
        # "is an X still here" (others_formula): the conche's victory test (GPL 245@0x06c2) asks for the living X
        pres = others_formula(ins, None, None, env) if n >= RANGE_ABSENT else None
        if pres is not None:
            return pres if op in ('<', '<=', '!=') else ('not', pres)
        return ('const', _RANGE_OPS[op](999, n))
    actor_pair = set(regs) == {6, 7}
    if actor_pair and env.get('_actor_range', ())[:2] == (op, n):
        return ('const', env['_actor_range'][2])      # a dialog: its script measured (bafbuild.know_actor_range)
    a, b = (obj_ref(unwrap(x), env, chunk) for x in ins.args[:2])
    if (GAME, chunk, ins.addr) == ('ds2', 8, 0x03bd) and op == '!=' and n == 999:
        # TRANSFORM leaves the IE door in place. On the next idle pass its DS object is gone,
        # so GPL 8@0x042f retires the handler and sends all the guards after the party.
        return ('lit', 'Global("DS1343GONE","GLOBAL",0)')
    slab = next((s for s in map(slab_of, (a, b)) if s is not None), None)
    if slab is not None and op in _RANGE_OPS and n >= SLAB_FAR:
        # GPL 189@0x013e `RANGE(gname[5], NUMTONAME(lnum[0])) < 100`: is the stone there at all
        return slab_there(slab) if op in ('<', '<=', '!=') else ('not', slab_there(slab))
    owner = env.get('_owner')
    if script and owner and owner[1] and env.get('_actor') in ('pc', 'attacker', 'attacked'):
        # the creature the event is about stands in for gname[6], who used or hit it: GemRB measures from the script's
        # own creature only (gname[6] against gname[7] goes by the kind of event below)
        a, b = ('Myself' if _reg_side(x) == 6 else y for x, y in zip(ins.args[:2], (a, b)))
    if owner and owner[1]:               # an actor host's own name(-oid) is Myself (area hosts have no position)
        a, b = ('Myself' if x == f'"DS{owner[0]}"' else x for x in (a, b))
    if n >= RANGE_ABSENT and op in _RANGE_OPS:
        pres = others_formula(ins, a, b, env)
        if pres is not None:
            return pres if op in ('<', '<=', '!=') else ('not', pres)
    click_oid = env.get('_click_owner')
    g7 = env.get('_click_gname7')
    if (click_oid is not None or g7) and n < RANGE_ABSENT and op in ('<', '<=', '>', '>='):
        sides = [unwrap(x) for x in ins.args[:2]]
        # In a LOOK/USE handler (_click_gname7, bafbuild) gname[7] is the clicked object and gname[5] (active
        # PC) / gname[6] (the user) the party: RANGE(gname[5|6], gname[7]) > 3 etc. (range-gname7-area-handlers).
        # Not in USEWITH: GPL 149's dig handler says "too far away" when RANGE(gname[5], gname[7]) < 4.
        owner_side = [(click_oid is not None and e[0] == 'name' and e[1] == click_oid)
                      or (bool(g7) and tuple(e[:3]) == ('var', 'gname', 7))
                      or (click_oid is not None and charged_oid(e, env) == click_oid)                    # GPL 165's font
                      # SET_OTHER(gname[7]) before (GPL 16@0x0357, 163@0x0fb6)
                      or (click_oid is not None and tuple(e[:3]) == ('var', 'gname', REG_OTHER1)
                          and env.get(f'_regid{REG_OTHER1}') == click_oid) for e in sides]
        party_side = [x in MIRROR_PARTY or tuple(e[:3]) in (('var', 'gname', 5), ('var', 'gname', 6))
                      for x, e in zip((a, b), sides)]
        if any(owner_side) and owner_side != [True, True] and party_side[0 if owner_side[1] else 1]:
            # the PC walked up to the clicked object before the handler ran (nextto_formula): 0 or 1 DS cell
            at = [{'<': d < n, '<=': d <= n, '>': d > n, '>=': d >= n}[op] for d in (0, 1)]
            if at[0] == at[1]:
                return ('const', at[0])
    gone = env.get('_gone')
    if gone and (a in gone or b in gone) and op in _RANGE_OPS:
        # transformed earlier in this walk (actions TRANSFORM): DS's RANGE to a removed object is 999
        return ('const', _RANGE_OPS[op](999, n))
    made = env.get('_made') if n >= REGION_REACH and op in _RANGE_OPS else None
    if made and a != b and any(new in (a, b) for new, _ in made):
        # made earlier in this walk of a dialog (actions TRANSFORM): it is here, though not yet when the page's
        # triggers are tested (GPL 40@0x0496 after 47@0x0242: Ptar comes with his friends). Not
        # RANGE(it, its own kind): DS skips the source, so that asks for another one (GPL 30@0x04dc)
        return ('const', _RANGE_OPS[op](0, n))
    if script and owner and owner[1] and actor_pair and a == b == 'Myself' and n < RANGE_ABSENT and op in _CMP:
        # the actor of the event against its object, in a handler hosted by a creature (actor_formula's kinds)
        who, reach = env.get('_actor'), None
        if who == 'pc':
            reach = 1                     # the PC walked up to the object it used (as the click fold above)
        elif who == 'owner':
            # sight and no-orders scripts: the actor is the creature itself; DSUN.EXE writes no target
            # (creature_check_los 1A0A:1914), so gname[7] is left from the last event. The party stands in.
            a, reach = 'Player1', env.get('_sight_range')
        elif who in ('attacker', 'attacked'):
            a = '[PC]'                    # GemRB names no PC attacker (ATTACKER): the nearest party member
        if reach is not None:
            at = {_CMP[op](d, n) for d in range(reach + 1)}
            if len(at) == 1:
                return ('const', at.pop())
    if not script and a == b == 'Myself' and unwrap(ins.args[0]) != unwrap(ins.args[1]):
        a = 'LastTalkedToBy'             # gname[6] vs gname[7]: the two sides of the talk (GNAME_OBJECT)
    if not script and n > FAR and env.get('_regid6') is not None and a == env.get('_reg6') and b != a:
        a = 'Player1'                    # farther than any region is wide: is b here at all? Whoever asks (GPL
        #                                  217@0x02da, the creature in a move box: bafbuild.set_walker)
    if a == 'Myself' or (not script and b != 'Myself' and a in TALKER_SIDE):
        a, b = b, a
    if script and n >= REGION_REACH and op in _RANGE_OPS:
        # a handler the area runs: gname[6|7] is the object it hangs on, which is here (GPL 94@0x00fd, 177@0x05d5)
        sides = [('Player1' if x is None and r in (6, 7) else x) if area_host else x
                 for x, r in zip((a, b), regs or (None, None))]
        pres = presence_formula(*sides, env)
        if pres is not None:
            return pres if op in ('<', '<=', '!=') else ('not', pres)
    if script and owner and owner[1] and a == b == 'Myself':
        others = other_copies_formula(ins, op, n, env, owner[0])
        if others is not None:
            return others
    if n < RANGE_ABSENT and op in ('<', '<=', '>', '>=') and _is_copy_walk(ins, env, chunk):
        # RANGE(other, name(-X)) with other a copy of X: the nearest other copy (DS skips the source) becomes
        # "other"; the loop around it walks copy to copy (task range-copy-loop, copy_walk). Taken as true: the
        # body acts on every copy by name, a no-op on absent ones, and a presence test forked every path of
        # the area script (D1RG1D.baf 10k -> 19k lines). One pass: bafbuild (WEND), dlgbuild (passes).
        return ('const', op in ('<', '<='))
    if script and n >= RANGE_ABSENT and a == b and scenery_of(a, env):
        # RANGE(copy of X, name(-X)) for a placed scenery object X (MAS 51@0x0103, 1002 in D2RG33): X is in the
        # region for good, so a match is always found (task ds2-scenery-exists-rect)
        return ('const', op in ('<', '<=', '!='))
    if (GAME, chunk, ins.addr) in OWNER_BY_SCENERY and b == 'Myself' and op == '<' and env.get('_geom') and scenery_of(a, env):
        cells = sorted(set(env['_placed'](int(a[3:-1]))))
        return in_boxes('Myself', [bnd for c in cells for bnd in disc_bounds(c, n - 1)], env['_geom'])
    if b not in (('Myself',) if script else ('Myself',) + TALKER_SIDE) or a is None or a == b:
        mirror = mirror_formula(a, b, op, n, env, los=ins.name == 'GET_LOS')
        if mirror is None:
            mirror = scenery_range_formula(a, b, op, n, env)
        if mirror is not None:
            return mirror
        # a script's dialog names the creature that started it "DS<N>" (bafbuild.start_dialog), but Range only
        # measures from the narrator, who stands by the talk: it stands in for that creature (GPL 206@0x05d2)
        speaker = None if script else GNAME_OBJECT.get(6)
        refs = [obj_ref(unwrap(x), env, chunk) for x in ins.args[:2]] if speaker and regs else []
        other = next((refs[1 - i] for i, r in enumerate(refs) if r == speaker and regs[i] not in (None, 6, 7)), None)
        if other in (None, 'Myself'):
            if not script and n >= REGION_REACH and op in _RANGE_OPS:
                pres = talk_presence(ins, env)
                if pres is not None:
                    return pres if op in ('<', '<=', '!=') else ('not', pres)
            raise Untranslatable(f'RANGE between objects the owner is not one of: {instr_text(ins)}')
        a, b = other, 'Myself'
    if area_host and n < RANGE_ABSENT:
        raise Untranslatable(f'RANGE distance from an area script: {instr_text(ins)}')
    if a in TALKER_SIDE and b == 'Myself' and n >= RANGE_ABSENT:
        return ('const', op in ('<', '<=', '!='))      # the talker is always in the owner's area
    if n >= RANGE_ABSENT:
        here = ('const', True) if scenery_of(a, env) or dialog_door(a, env) else here_formula(a)
        if op in ('<', '<=', '!='):
            return here
        if op in ('==', '>=', '>'):
            return ('not', here)
    broad = (not script and a in TALKER_SIDE and b == 'Myself') or (a == '[PC]' and n == 1 and op in ('<=', '>'))
    unit = (env.get('_geom') or areaproj.SHARED).range_units(broad)
    near = lambda c: ('lit', f'Range({a},{unit * c})')        # distance <= unit*c search-map units
    if GAME == 'ds2' and chunk == 39 and script and a == '"DS1600"':
        # Dariya sees the pendant carried by the party (also tested by GPL 30@097c).
        # There is no DS1600 actor. Measure to the carrier as for party sight.
        near = lambda c: ('and', [('lit', 'PartyHasItem("DI01600")'), ('lit', f'Range(Player1,{unit * c})')])
    if op == '<':
        return near(n - 1) if n > 0 else ('const', False)
    if op == '<=':
        return near(n)
    if op == '>':
        return ('not', near(n))
    if op == '>=':
        return ('not', near(n - 1)) if n > 0 else ('const', True)
    raise Untranslatable(f'comparison of RANGE with {op} {n}')


def nextto_formula(ins, env, chunk):
    """NEXTTO(a, b) -> True if adjacent (<= 1 DS cell). For an info-point click handler (or a script dialog
    started by one), the PC walked up to the clicked object before the handler ran (GemRB way), so
    NEXTTO(party, clicked_obj) is True; otherwise translate as RANGE(a, b) <= 1."""
    click_oid = env.get('_click_owner')
    if click_oid is not None:
        a, b = (unwrap(x) for x in ins.args[:2])
        is_owner = lambda e: (e[0] == 'name' and e[1] == click_oid) or obj_ref(e, env, chunk) == 'Myself'
        is_party = lambda e: obj_ref(e, env, chunk) in ('Player1', 'LastTalkedToBy', 'LastTrigger')
        if (is_party(a) and is_owner(b)) or (is_owner(a) and is_party(b)):
            return ('const', True)
    return range_formula(ins, '<=', 1, env, chunk)


def alarm_far(env):
    """137@0f8e, four cells from the victim SET_OTHER saved at 0f34."""
    unit = (env.get('_geom') or areaproj.SHARED).range_units()
    return ('not', ('lit', f'Range({KILLER},{4 * unit})'))


def alarm_sight(ch, k, env, condition):
    """DS1 GPL 137@0f34. Return the distinct OTHER values reaching the alarm.

    The eager pair tests 88 then 37. Partition by the last hit, since a miss
    leaves OTHER alone. Only two misses fall through to the separate 90 IF.
    Save the selection across script joins and dialog register pruning because
    gpl.OBJECTS rewrites 10b0 to read the speaker for the other entry points.
    """
    test = ch.ins[k + 1]
    remaining = ('const', True)
    ways = []
    for call in reversed(_calls_in(ch.ins[k].args[0])):
        # A search excludes its source. There is just one templar in the
        # pens. Asking the runtime to measure DS37 against itself here would
        # cut the eager pair in half and lose the source of the 88 test.
        if env.get('_regid12') == 37 and obj_id(unwrap(call.args[1]), env, 137) == 37:
            continue
        hit = condition(('call', call), test)
        if hit is None:
            return None
        found = dict(env)
        clobber_registers(('call', call), found)
        found['_alarm_other'] = found['_regid8']
        ways.append((ch.false_target(test), found, simplify(('and', [remaining, hit]))))
        remaining = simplify(('and', [remaining, negate(hit)]))
        if remaining == ('const', False):
            break
    previous = env.get('_alarm_other', env.get('_regid8'))
    ways.append((test.addr + test.size, {**env, '_alarm_other': previous}, remaining))
    return [way for way in ways if way[2] != ('const', False)]


def get_los_formula(ins, env, chunk):
    """GET_LOS(a, b, r): 1 when a match of b is in clear sight of a within r DS cells (yuan-ti
    dsun-exe-reference "Queries", 1A0A:00B3; Bresenham over GMAP 0x80). The distance part is RANGE(a, b) <= r
    (range_formula: the owner or talker must be one side); a Range(X, n) result gets See(X) beside it, as
    the INLOS sight guards (bafbuild.dispatch_guard). A constant (the PC walked up to a clicked object) or a
    NextTriggerObject distance (neither side the owner) stays a distance test: GemRB has no sight test between two other
    objects, and DS's sight lines are mostly open where those scripts run."""
    if _dropped_item(ins):
        return ('const', False)
    r = static(ins.args[2], env, chunk) if len(ins.args) > 2 else None
    if not isinstance(r, int):
        raise Untranslatable(f'GET_LOS with a computed range: {instr_text(ins)}')
    copy = other_copy(ins, env)
    if copy:
        unit = (env.get('_geom') or areaproj.SHARED).range_units()
        return ('lit', f'Range({copy},{unit * r})')        # the object itself is only one in sight
    f = range_formula(ins, '<=', r, env, chunk)
    if '_owner' not in env and '_geom' not in env:
        # a dialog: the owner stands in for the talker (range_formula), so a See from it is not DS's sight
        # line, and it failed mid-talk where the greeting's had held (stat_roll_dagger, GPL 135@0x04a1)
        return f
    m = re.fullmatch(r'Range\((.+),\d+\)', f[1]) if f[0] == 'lit' else None
    if m and GAME == 'ds1':
        # no actor has the name of scenery, so See and Range never find it: computed from the region's cells
        # (runtime.query), or false where the region has none of it (GPL 206@0x01ac asks for 17 objects, 5 are there)
        if scenery_of(m.group(1), env):
            raise Untranslatable(f'GET_LOS of scenery: {instr_text(ins)}')
        oid = re.fullmatch(r'"DS(\d+)"', m.group(1))
        if oid and '_nowhere' in env and env['_nowhere'](int(oid.group(1))):
            return ('const', False)
    if m:
        return ('and', [('lit', f'See({m.group(1)})'), f])
    return f

# ------------------------------------------------------------------ positions (GETXY cell tests)
# GETXY(obj) puts obj's cell in gname[1] (x) / gname[2] (y). A comparison of those with a constant is a box
# of cells; in a BCS it becomes Exists(<obj>[l.t.r.b]) with an object rectangle (script.2da ADDITIONAL_RECT,
# area pixels, right/bottom exclusive). Needs env['_geom'] = the area's areaproj.Proj (bafbuild sets it;
# dialogs can't: the DLG text parser has no rectangles).
CELL_PX = 16
AXIS = {1: 0, 2: 1}                         # gname[1] = x, gname[2] = y


def axis_bounds(axis, op, c):
    """One comparison 'cell[axis] op c' -> DNF: list of bounds [xmin, xmax, ymin, ymax] (inclusive, None = open)."""
    def b(lo, hi):
        v = [None] * 4
        v[2 * axis], v[2 * axis + 1] = lo, hi
        return v
    return {'<': [b(None, c - 1)], '<=': [b(None, c)], '>': [b(c + 1, None)], '>=': [b(c, None)],
            '==': [b(c, c)], '!=': [b(None, c - 1), b(c + 1, None)]}[op]


def meet(a, b):
    """Intersection of two bounds."""
    out = []
    for k in range(4):
        x, y = a[k], b[k]
        out.append(y if x is None else x if y is None else (max(x, y) if k % 2 == 0 else min(x, y)))
    return out


def cell_rects(geom, bnd):
    """Bounds in DS cells -> area pixel rects (l, t, r, b) whose union is the bounds clamped to the crop (one
    rect in a ds-mode area, a few bands in an iso one: areaproj.Proj.rect_cover), [] if empty. geom: the
    area's areaproj.Proj."""
    x0, y0, x1, y1 = geom.crop

    def lo(c, a0, a1):
        return a0 if c is None else min(max(c * CELL_PX, a0), a1)

    def hi(c, a0, a1):
        return a1 if c is None else min(max((c + 1) * CELL_PX, a0), a1)
    l, r = lo(bnd[0], x0, x1), hi(bnd[1], x0, x1)
    t, b = lo(bnd[2], y0, y1), hi(bnd[3], y0, y1)
    return [] if l >= r or t >= b else geom.rect_cover(l, t, r, b)


def in_boxes(obj, dnf, geom):
    """Formula: obj stands in one of the boxes (a DNF list of bounds)."""
    lits = []
    for bnd in dnf:
        for r in cell_rects(geom, bnd):
            lits.append(('lit', 'Exists(%s[%d.%d.%d.%d])' % ((obj,) + r)))
    return simplify(('or', lits)) if lits else ('const', False)


class WalkBoxes:
    """The boxes that run one region script (bafbuild.translate_inits), env['_walk_box'] of its walk: the walker's
    cell is in the box that fired, so a cell test is decided at build time where every box answers the same. At run
    time it comes too late: a region script runs every 16 ticks, and one who walks straight through a one-cell strip
    is past it by then (move-box-cell-test-late). `boxes`: per ARE region a tuple of cell boxes [xmin, xmax, ymin,
    ymax] (inclusive). `split`: the tests the boxes answer differently ({test: answer per box}); bafbuild then gives
    each answer its own script. Where a test cuts a box in two, the run-time test stays, but open past the box's edge
    (in a box of cells 101-102, `x == 101` is x <= 101): one who has left the box counts as in its nearest cell
    (DS2 GPL 74@0x010c, the tents of D2RG3B). The plain run-time test stays for joined exit boxes that differ and for an
    `==` test that none of the handler's boxes (`every`) holds, except for DS1's entry cell (Player1). DSUN.EXE
    039D:0620 reads that cell from the same actor coordinates as the box check (GPL 205, row 55)."""
    WALKER = ('LastTrigger', 'Player1')              # the party moves as one figure

    @classmethod
    def walking(cls, env):
        """A creature's box says nothing about Player1 or any other creature in the handler."""
        if '_walk_creature' in env:
            return env.get('getxy') == env['_walk_creature']
        return env.get('getxy') in cls.WALKER

    def __init__(self, boxes, every=None):
        self.boxes, self.every, self.split = list(boxes), list(every or boxes), {}

    @staticmethod
    def answer(box, dnf):
        """Are the cells of `box` in one of the bounds `dnf`: True (all), False (none), the bounds of those that are,
        open at the box's edges (some), or None (the box's parts differ)."""
        got = set()
        for part in box:
            m = [x for x in (meet(part, bnd) for bnd in dnf) if x[0] <= x[1] and x[2] <= x[3]]
            got.add(True if part in m else tuple(tuple(None if v == p else v for v, p in zip(x, part)) for x in m) or False)
        return got.pop() if len(got) == 1 else None

    def test(self, dnf, op, walker):
        """The answer all boxes share to `cell[axis] op c` (bounds `dnf`; see `answer`), or None."""
        if (walker in self.WALKER and not (GAME == 'ds1' and walker == 'Player1') and op in ('==', '!=') and
                all(self.answer(b, dnf) == (op == '!=') for b in self.every)):
            return None
        got = tuple(self.answer(b, dnf) for b in self.boxes)
        if len(set(got)) == 1:
            return got[0]
        self.split[repr(dnf)] = got
        return None

    def groups(self):
        """The boxes grouped by their answers to `split`, in box order."""
        out = {}
        for i, b in enumerate(self.boxes):
            out.setdefault(tuple(got[i] for got in self.split.values()), []).append(b)
        return list(out.values())


# Dialogs (DIALOG_CELLS, set by DialogBuilder.build) take no object rectangle: a cell test of the party (the
# event cell of a talk or handler-started dialog, or GETXY(gname[5]) = the talker) reads a global DSC<axis>_<LT|GT|EQ>_<n> = 1 while Player1
# stands in that half-plane / line of cells. The area scripts of the regions the dialog is spoken in keep it
# current (driver.note_cells -> bafbuild.cell_blocks), so it holds when the dialog starts. The cell of another
# creature (gap-cond-dialog-cell-rest) is DSC<oid><axis>_..., and that of a talk dialog's own speaker (Myself: one
# dialog can have many speakers and copies) is DSCM<axis>_... in the speaker's LOCALS.
DIALOG_DOOR = None                   # in a dialog build: oid -> its ARE door (doors.DoorRef) or None (bitsnoop_formula)
DIALOG_ACTOR = None                  # in a dialog build: oid -> is it placed as an actor (dialog_door)
DIALOG_ENTRY = None                  # in a talk-handler dialog build: (chunk, handler address), for USE_HOSTS
DIALOG_CELLS = None                  # None outside dialogs; in one: True, or 'near' (the party's and the speaker's
                                     # cells only), 'party' or False when the builder fell back (driver._build_tries)
CELL_TESTS = set()                   # whose cells this dialog build tests: 'party', 'speaker', 'far' (_cell_test)
PARTY_CELL = ('Player1', 'LastTalkedToBy')   # the party moves as one: these stand in the party's (Player1's) cell
# group 1: whose cell (None = the party); 2-5: one comparison (cell_var); 6: a box xmin, xmax, ymin, ymax (_box_cmp)
CELL_VAR = re.compile(r'\bDSC(M|\d+)?(?:([XY])_(LT|GT|EQ)_(N?)(\d+)|B((?:_(?:N?\d+|O)){4}))\b')
_CELL_OPS = {'<': ('LT', 0), '<=': ('LT', 1), '>': ('GT', 0), '>=': ('GT', -1), '==': ('EQ', 0), '!=': ('EQ', 0)}


def cell_var(axis, op, c, who=''):
    """'cell[axis] op c' -> (global name, negated). who: '' the party, 'M' the speaker, or an object id."""
    k, d = _CELL_OPS[op]
    n = c + d
    return f'DSC{who}{"XY"[axis]}_{k}_{"N" if n < 0 else ""}{abs(n)}', op == '!='


def cell_var_bounds(name):
    """Global name from cell_var -> its box bounds [xmin, xmax, ymin, ymax] (None = open)."""
    m = CELL_VAR.fullmatch(name)
    if m.group(6):                                         # _box_cmp
        return [None if b == 'O' else -int(b[1:]) if b[0] == 'N' else int(b) for b in m.group(6)[1:].split('_')]
    axis, n ='XY'.index(m.group(2)), (-1 if m.group(4) else 1) * int(m.group(5))
    return axis_bounds(axis, {'LT': '<', 'GT': '>', 'EQ': '=='}[m.group(3)], n)[0]


def cell_owner(ref):
    """Whose cell a dialog's cell test reads, GETXY's object `ref` -> cell_var's `who`, or None (no global keeps it)."""
    if ref in PARTY_CELL or ref == 'LastTrigger':          # LastTrigger: who walked into a move trigger
        return ''
    if ref == 'Myself':                       # in a dialog a script starts, Myself is the narrator helper
        return 'M' if DIALOG_ENTRY and DIALOG_CELLS != 'party' else None
    m = re.fullmatch(r'"DS(\d+)"', ref or '')
    return m.group(1) if m and DIALOG_CELLS is True else None


_NEGATED = {'<': '>=', '<=': '>', '>': '<=', '>=': '<', '==': '!=', '!=': '=='}


def _box_cmp(items, env, chunk):
    """In a dialog, `x > a && x < b && y > c` (one box of cells) or its opposite `x != a || y != b` (outside a
    box: DS1 GPL 143@0x15dc, a guard more than a cell off its post) -> one global for the whole box, else None.
    A global per comparison forks 2^n transitions (S141525B grew from 1 to 33 MB)."""
    ops = set(items[1::2])
    if not DIALOG_CELLS or len(ops) != 1 or not ops <= {'&&', '||'} or env.get('_reg_getxy_at'):
        return None                                        # (a cell known by itself: _pos_cmp answers each comparison)
    who = cell_owner(env.get('getxy') or env.get('_reg_getxy'))
    if who is None:
        return None
    outside, box = ops == {'||'}, [None] * 4
    for t in map(unwrap, items[::2]):
        if t[0] != 'bin' or len(t[1]) != 3 or t[1][1] not in _FLIP:
            return None
        l, op, r = unwrap(t[1][0]), t[1][1], t[1][2]
        c = static(r, env, chunk)
        if l[:2] != ('var', 'gname') or l[2] not in AXIS or not isinstance(c, int):
            return None
        bounds = axis_bounds(AXIS[l[2]], _NEGATED[op] if outside else op, c)
        if len(bounds) != 1:
            return None
        box = meet(box, bounds[0])
    if any(box[k] is not None and box[k + 1] is not None and box[k] > box[k + 1] for k in (0, 2)):
        return ('const', outside)                          # no cell is in it (GPL 125@0x033b: y >= 87 and y <= 60)
    name = f'DSC{who}B_' + '_'.join('O' if b is None else f'N{-b}' if b < 0 else str(b) for b in box)
    return _cell_test(name, outside)


def _cell_test(name, neg):
    """The test of dialog cell global `name` (negated: neg) -> its literal."""
    who = CELL_VAR.fullmatch(name).group(1)
    CELL_TESTS.add({None: 'party', 'M': 'speaker'}.get(who, 'far'))
    lit = ('lit', f'Global("{name}","{"LOCALS" if who == "M" else "GLOBAL"}",1)')
    return ('not', lit) if neg else lit


def _cells_in(dnf):
    """The party's cell in one of the bounds `dnf` (WalkBoxes.answer), as tests of the dialog cell globals."""
    return simplify(('or', [('and', [_cell_test(*cell_var(k // 2, '<=' if k % 2 else '>=', v))
                                     for k, v in enumerate(bnd) if v is not None]) for bnd in dnf]))


def _in_bounds(cell, bnd):
    return all(bnd[2 * k] is None or cell[k] >= bnd[2 * k] for k in (0, 1)) and \
        all(bnd[2 * k + 1] is None or cell[k] <= bnd[2 * k + 1] for k in (0, 1))


def scenery_cell_formula(ref, dnf, env):
    """GETXY of a scenery object (scenery_of: an info point, no actor has its name, so Exists("DS<oid>"[rect])
    never matched; task ds2-scenery-exists-rect), its cell in one of the boxes `dnf` -> formula, else None.
    Its placements in this region (env['_placed'](oid): DS cells) are fixed: all in -> true, none -> false.
    Mixed: GETXY read the copy a RANGE(X, name(-oid)) found nearest to X (env['getxy_near']; D2RG33, a map
    drawn twice side by side, places 1002 at cells x 6 and 70 and MAS 51 tests "x > 60" to learn which half the
    party is in). When the copies differ along one axis only, the nearest copy is the one whose stretch
    between the midpoints holds X: X in those boxes. Otherwise None."""
    m = re.fullmatch(r'"DS(\d+)"', ref or '')
    cells = sorted(set(env['_placed'](int(m.group(1))))) if m and '_placed' in env else []
    if not cells:
        return None
    inside = [any(_in_bounds(c, bnd) for bnd in dnf) for c in cells]
    if all(inside) or not any(inside):
        return ('const', inside[0])
    near = env.get('getxy_near')
    if not near:
        return None
    near = 'Player1' if near in PARTY_SIDE else near      # an area script: the party moves as one
    for k in (0, 1):
        if len({c[1 - k] for c in cells}) != 1:
            continue
        xs = [c[k] for c in cells]                         # sorted, distinct along axis k
        boxes = []
        for i, x in enumerate(xs):
            if not inside[i]:
                continue
            lo = None if i == 0 else (xs[i - 1] + x) // 2 + 1
            hi = None if i == len(xs) - 1 else (x + xs[i + 1]) // 2
            b = [None] * 4
            b[2 * k], b[2 * k + 1] = lo, hi
            boxes.append(b)
        return in_boxes(near, boxes, env['_geom'])
    return None


def open_switch(env, level, at=None):
    """A COMPARE at call depth `level`: the switch it stands in, if any, waits in env['cmpo', level] with `at`, the
    address of its COMPARE. One state per depth lost it: the inner CMPEND left the outer switch as if no case had
    matched, and its ORELSE ran too (DS2 GPL 175@0x0028; task nested-switch-orelse)."""
    if ('cmp', level) in env:
        env['cmpo', level] = env.get(('cmpo', level), ()) + ((env['cmp', level], at),)


def close_switch(env, level):
    """The CMPEND at call depth `level` -> the address of the COMPARE that goes on, or None."""
    env.pop(('cmp', level), None)
    around = env.pop(('cmpo', level), ())
    if not around:
        return None
    if around[:-1]:
        env['cmpo', level] = around[:-1]
    env['cmp', level], at = around[-1]
    return at


BOX_CELLS = '_box_cells'     # a script dialog's env: (axis, op, constant, answer) of the box that started it
OWNER_BESIDE = {118}         # DS1 GPL chunks whose handler speaks once its creature stands beside the party


def _handler_owner(obj, chunk):
    """Is `obj` the creature whose handler started the dialog being built (gname[7], '"DS60"'), and does the party
    stand beside it (OWNER_BESIDE)? Then Player1's cell stands in for its cell in a half-plane test, not the
    creature's own (cell_owner): both guards start the same dialog, which names only the one it was built for. GPL
    118@0x0d23 `gname[1] > 65` tells the Tari's east gate (DS243) from the west one (DS60). Not for any chunk: the
    guard of GPL 14@0x0270 speaks from 42 cells away. Task gap-cond-pc-fields."""
    return GAME == 'ds1' and chunk in OWNER_BESIDE and bool(obj) and obj[0] == '"' and obj == GNAME_OBJECT.get(7)


def _pos_cmp(l, op, r, env, chunk):
    """gname[1|2] (after GETXY of a known object) compared with a constant -> formula, else None."""
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        if a[0] == 'var' and a[1] == 'gname' and a[2] in AXIS:
            c = static(b, env, chunk)
            if isinstance(c, int) and env.get('_geom') and env.get('getxy') and scenery_of(env['getxy'], env):
                f = scenery_cell_formula(env['getxy'], axis_bounds(AXIS[a[2]], o, c), env)
                if f is not None:
                    return f
            if isinstance(c, int) and env.get('_walk_box') and WalkBoxes.walking(env):
                hit = env['_walk_box'].test(axis_bounds(AXIS[a[2]], o, c), o, env['getxy'])
                if hit is not None:
                    return ('const', hit) if isinstance(hit, bool) else in_boxes(env['getxy'], hit, env['_geom'])
            if isinstance(c, int) and env.get('_geom') and env.get('getxy'):
                return in_boxes(env['getxy'], axis_bounds(AXIS[a[2]], o, c), env['_geom'])
            if isinstance(c, int) and env.get(BOX_CELLS) and (env.get('getxy') or env.get('_reg_getxy')) in WalkBoxes.WALKER:
                for *test, hit in env[BOX_CELLS]:          # a dialog a move box started (bafbuild.box_cells)
                    if test == [AXIS[a[2]], o, c]:
                        return ('const', hit) if isinstance(hit, bool) else _cells_in(hit)
            if isinstance(c, int) and DIALOG_CELLS:
                ref = env.get('getxy') or env.get('_reg_getxy')
                at = env.get('getxy_at') or env.get('_reg_getxy_at')   # just made there of another (actions GETXY)
                if isinstance(at, tuple):
                    return ('const', _CMP[o](at[AXIS[a[2]]], c))
                ref = at or ref
                who = '' if _handler_owner(ref, chunk) else cell_owner(ref)
                if who is not None:
                    return _cell_test(*cell_var(AXIS[a[2]], o, c, who))
    return None


# ------------------------------------------------------------------ the party's region (gname[4])
REGION_AREAS = {}                           # region id -> area resref (driver.Ctx)


# Set by DialogBuilder.build: off for the dialogs of NO_REGION_TESTS, whose tests a page of its own asks
# (DialogBuilder.computed). As triggers of its first page, DS2 G2120001 had not finished after 240 s with them.
REGION_IN_DIALOGS = True
NO_REGION_TESTS = frozenset({('ds2', 'G2120001')})
REGION_NOT = '_not_region'         # env of a dialog: regions this path knows it is not in
REGION_KEY = ('gname', REG_REGION)  # ... and the one it is in (static reads it)


def learn_region(e, env, truth):
    """On the branch of a dialog where condition `e` is `truth`: what it says about the region (gname[4]), which does
    not change while the dialog lasts."""
    e = unwrap(e)
    if DIALOG_CELLS is None or e[0] != 'bin' or len(e[1]) < 3:
        return
    if len(e[1]) == 3 and e[1][1] in ('==', '!='):
        for a, b in ((unwrap(e[1][0]), unwrap(e[1][2])), (unwrap(e[1][2]), unwrap(e[1][0]))):
            if a[:3] == ('var', 'gname', REG_REGION) and b[0] == 'num':
                if (e[1][1] == '==') == truth:
                    env[REGION_KEY] = b[1]
                    env.pop(REGION_NOT, None)
                else:
                    env[REGION_NOT] = env.get(REGION_NOT, frozenset()) | {b[1]}
    elif all(o == ('&&' if truth else '||') for o in e[1][1::2]):
        for x in e[1][::2]:
            learn_region(x, env, truth)


def _region_cmp(l, op, r, env, chunk):
    """gname[4] (not static: a script or dialog several regions run) ==/!= a constant region -> the party's
    area at run time, AreaCheckObject("<area>",Player1); else None. In a dialog the region's number instead, which
    every region's init stores (bafbuild.AREA_VAR): one value, so a second test on the same path folds
    (learn_region). Without that a dialog with several tests (DS2 G2120001, == 61 / == 62 at its top) forked its
    whole text at each, and merge_alts spent over 20 minutes on it (gap-cond-dialog-cell-rest)."""
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        if a[0] == 'var' and a[1] == 'gname' and a[2] == REG_REGION and o in ('==', '!='):
            c = static(b, env, chunk)
            if not isinstance(c, int):
                return None
            if DIALOG_CELLS is not None:
                if c in env.get(REGION_NOT, ()) or REGION_IN_DIALOGS and c not in REGION_AREAS:
                    return ('const', o == '!=')
                if not REGION_IN_DIALOGS:
                    return None                       # a page of its own tests it (DialogBuilder.computed)
                f = ('lit', f'Global("DS_AREA","GLOBAL",{1000 + c})')
                return f if o == '==' else ('not', f)
            area = REGION_AREAS.get(c)
            f = ('lit', f'AreaCheckObject("{area}",Player1)') if area else ('const', False)
            return f if o == '==' else ('not', f) if area else ('const', True)
    return None


# ------------------------------------------------------------------ party money (gname[10])
REG_MONEY = 10                              # gname[10]: the party's money; CHANGE_MONEY = Give/TakePartyGold
VAR_VALUES = {}                             # var_key -> frozenset of every constant it is ever SET to
                                            # (only variables written by constant SETs alone; scan_var_values)
STEP_VALUES = {}                            # lnum var_key -> frozenset of its SET constants plus every sum of its
                                            # few unguarded `+=`/`-=` constants, each run at most once (GPL 205's
                                            # charisma target: 14, menu entries that can be picked once add -2 or 2)
MAX_LOOSE_STEPS = 4
MAX_VAR_VALUES = 24                         # a computed money test branches on at most this many values
# (24: DS1 GPL 65 has 17, DS2 GPL 144 11; the negation stays linear through exclusive_cases)


_SCAN_KINDS = ('gnum', 'gbignum', 'lnum', 'lbignum')


def _arith_only(e):
    """e is numbers and variables joined by + - * / only (a derived SET scan_var_values can evaluate)."""
    e = unwrap(e)
    if e[0] in ('num', 'var'):
        return True
    if e[0] != 'bin':
        return False
    items = e[1]
    return all(_arith_only(x) for x in items[::2]) and all(o in ('+', '-', '*', '/') for o in items[1::2])


def batch_factor(ins, chunk):
    # GPL 229 selects a fresh unit price before each optional batch. Only this
    # audited site is one-shot: a multiplier in a loop needs a closure instead.
    if chunk == 229 and ins.name == 'LONG*=' and ins.addr == 0x1511 and \
            ins.args[0][:3] == ('var', 'lbignum', 0) and unwrap(ins.args[1]) == ('num', 5):
        return 5


OTHER1_IDS = {}     # chunk id -> ids that chunk's SET_OTHER(name(-n)) writes (scan_other1_ids)


def scan_other1_ids(gpldata, field_types):
    """OTHER1_IDS: for each GPL/MAS chunk the objects its SET_OTHER(name(-n)) calls (also inside ACCUM)
    put in gname[12]; a field test of gname[12] with no static value tries each (other1_formula)."""
    import gplir
    OTHER1_IDS.clear()

    def walk(x, ids):
        if hasattr(x, 'args'):
            a = unwrap(x.args[0]) if x.name == 'SET_OTHER' and x.args else None
            if a and a[0] == 'name' and a[1] > 0:
                ids.add(a[1])
            for y in x.args:
                walk(y, ids)
        elif isinstance(x, (list, tuple)):
            for y in x:
                walk(y, ids)
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            ids = set()
            walk(ins_list, ids)
            if ids:
                OTHER1_IDS[num if tag == 'GPL ' else 1000 + num] = ids


def drop_dead_other1(acts):
    """Keep only the last OTHER1_GLOBAL write of an action list: only a trigger or Python (runtime.view_other1) reads
    it, and neither before the list ends unless an action between starts a dialog, a script or Python (S1943EE6
    SET_OTHERs 7 objects in each of its 900 transitions)."""
    if not isinstance(acts, list):
        return acts
    pre = f'SetGlobal("{OTHER1_GLOBAL}",'
    out, later = [], False
    for a in reversed(acts):
        if a.startswith(pre):
            if later:
                continue
            later = True
        elif 'Dialog' in a or 'Script' in a or 'Execute' in a or a == 'FixEngineRoom()':
            later = False
        out.append(a)
    out.reverse()
    return out


def other1_formula(l, op, r, env, chunk):
    """A test of gname[12] (SET_OTHER's object) that no static value reaches: an earlier script set it
    (GPL 138's doors call GPL 137@0x11a9, which asks `!= name(-29)`). DSUN.EXE keeps gname[12] across
    handlers, the port in the global OTHER1_GLOBAL (actions SET_OTHER). An identity test reads the global;
    another field is tried for each object the chunk's SET_OTHERs name (OTHER1_IDS), else None."""
    v = (lambda i: ('lit', f'Global("{OTHER1_GLOBAL}","GLOBAL",{i})'))
    if fpath(l) == F_ID:
        r = unwrap(r)
        if r[0] != 'name' or op not in ('==', '!='):
            return None
        return v(r[1]) if op == '==' else ('not', v(r[1]))
    ids = sorted(OTHER1_IDS.get(chunk, ()))
    if not ids or len(ids) > 8:
        return None
    alts = []
    for i in ids:
        e2 = dict(env)
        set_register(e2, REG_OTHER1, f'"{obj_script_name(i)}"', i)
        alts.append(simplify(('and', [v(i), field_formula(l, op, r, e2, chunk)])))
    return simplify(('or', alts))


def scan_var_values(gpldata, field_types):
    """VAR_VALUES: for each gnum/gbignum/lnum/lbignum (locals per chunk) the set of constants SET to it
    anywhere, if every write is `SET(v, <number>)`; any other write (arithmetic, a call result, `+=`)
    drops the variable. 0 is always in the set (an unset global reads 0).
    Exception: `IF (v op K) { v += c }` / `-= c` (the IF's whole body; DS1 GPL 65@0x0b36 haggles 200 off while
    the price is > 1000) adds every value reachable by repeating the step while the test holds; a variable
    whose closure passes MAX_CLOSURE values is dropped. The step may sit anywhere at the IF body's own level,
    or in its ELSE part (negated test). `SET(v, arithmetic of one such variable u)` adds expr(u) for every
    value of u (task gap-cond-money-runtime-var)."""
    import gplir
    seen, bad, steps, derived = {}, set(), {}, {}
    batches = {}
    loose, loose_bad = {}, set()             # unguarded constant steps of locals (STEP_VALUES)
    FIELD7_WRITERS.clear()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            cid = num if tag == 'GPL ' else 1000 + num
            for i, ins in enumerate(ins_list):
                t = ins.args[0] if ins.args else None
                if isinstance(t, tuple) and t[:1] == ('field',) and fpath(t) == ('ds2', 7) \
                        and (ins.name in ('SET', 'SETRECORD') or ins.name.endswith(('=', '_INC', '_DEC'))):
                    FIELD7_WRITERS.add(cid)
                if ins.name == 'REQUEST' and [unwrap(x) for x in ins.args[:3]] == \
                        [('num', 49), ('var', 'gname', 7), ('num', 7)]:
                    FIELD7_WRITERS.add(cid)           # the used item's own counter (GPL 119@0x082e, 241@0x1408)
                if not (isinstance(t, tuple) and t[:1] == ('var',)
                        and t[1] in _SCAN_KINDS):
                    continue
                if ins.name == 'SET':
                    k = var_key(t, cid)
                    v = unwrap(ins.args[1])
                    srcs = {var_key(s, cid) for s in _vars_in(v)}
                    if v[0] == 'num':
                        seen.setdefault(k, {0}).add(v[1])
                    elif len(srcs) == 1 and all(s[1] in _SCAN_KINDS for s in _vars_in(v)) \
                            and _arith_only(v):
                        seen.setdefault(k, {0})
                        derived.setdefault(k, []).append((v, srcs.pop(), cid))
                    else:
                        bad.add(k)
                elif factor := batch_factor(ins, cid):
                    batches[var_key(t, cid)] = factor
                elif ins.name.endswith('='):
                    st = _guarded_step(ins_list, i, t)
                    k = var_key(t, cid)
                    if st:
                        steps.setdefault(k, []).append(st)
                    else:
                        c = unwrap(ins.args[1]) if len(ins.args) > 1 else ('?',)
                        if t[1] == 'lnum' and c[0] == 'num' and ins.name[-2:] in ('+=', '-=') and k not in bad:
                            loose.setdefault(k, []).append(c[1] if ins.name[-2] == '+' else -c[1])
                        else:
                            bad.add(k)
                elif ins.name.endswith(('_INC', '_DEC')):
                    loose_bad.add(var_key(t, cid))
    STEP_VALUES.clear()
    for k, ds in loose.items():
        if k in seen and not (k in bad or k in loose_bad or k in steps or k in derived or k in batches) \
                and len(ds) <= MAX_LOOSE_STEPS:
            vals = set(seen[k]) - {0}        # a handler's own local is SET before its steps
            for d in ds:
                vals |= {x + d for x in vals}
            STEP_VALUES[k] = frozenset(vals)
    bad.update(loose)
    # SET(v, expr of one variable u) (DS2 GPL 230@0x1624 price = lnum[5] * 6000): v also holds expr at every
    # value of u, once u's own set is final (u has no derived SETs or steps of its own left to resolve)
    for k, factor in batches.items():
        if k in derived or k in steps or k not in seen:
            bad.add(k)
        else:
            seen[k].update({x * factor for x in seen[k]})
    pending = set(derived)
    while pending:
        ready = [k for k in pending if all(u not in pending and u not in steps and u not in bad and u in seen
                                           for _, u, _ in derived[k])]
        if not ready:
            bad.update(pending); break
        for k in ready:
            pending.discard(k)
            for e, u, cid in derived[k]:
                for x in seen[u]:
                    y = static(e, {u: x}, cid)
                    if not isinstance(y, int):
                        bad.add(k); break
                    seen[k].add(y)
    for k, sts in steps.items():
        vals = seen.setdefault(k, {0})
        todo = list(vals)
        while todo and k not in bad:
            x = todo.pop()
            for d, op, lim in sts:
                if _CMP[op](x, lim) and x + d not in vals:
                    vals.add(x + d); todo.append(x + d)
            if len(vals) > MAX_CLOSURE:
                bad.add(k)
    VAR_VALUES.clear()
    VAR_VALUES.update({k: frozenset(v) for k, v in seen.items() if k not in bad})
    return dict(VAR_VALUES)


MAX_CLOSURE = 24                            # values a guarded `+=`/`-=` may add (scan_var_values)
_CMP = {'>': int.__gt__, '>=': int.__ge__, '<': int.__lt__, '<=': int.__le__, '!=': int.__ne__}


_NEG_CMP = {'>': '<=', '>=': '<', '<': '>=', '<=': '>', '!=': '=='}
_CMP['=='] = int.__eq__


def _guarded_step(ins_list, i, t):
    """(signed step, op, K) for a `t +=/-= c` anywhere in the body of `ACCUM (t op K); IF ... ENDIF`, at the
    IF's own level (not in a nested IF or loop); in its ELSE part the op is negated (DS2 GPL 54@0x1dab lends
    200 more while the debt is not > 1000). Else None."""
    ins = ins_list[i]
    if ins.name not in ('BYTE+=', 'WORD+=', 'LONG+=', 'BYTE-=', 'WORD-=', 'LONG-=') or len(ins.args) < 2:
        return None
    c = unwrap(ins.args[1])
    if c[0] != 'num':
        return None
    depth, in_else, j = 0, False, i - 1
    while j >= 1:
        n = ins_list[j].name
        if n == 'ENDIF':
            depth += 1
        elif n == 'IF' and depth:
            depth -= 1
        elif n == 'IF':
            break
        elif n == 'ELSE' and not depth:
            if in_else:
                return None
            in_else = True
        elif n in ('WHILE', 'WEND', 'LOCAL_RET', 'EXIT_GPL') or n.startswith('IFCOMPARE') or n == 'CMPEND':
            return None                         # a loop or another branch construct: not one guarded step
        j -= 1
    else:
        return None
    acc = ins_list[j - 1]
    e = unwrap(acc.args[0]) if acc.name == 'ACCUM' and acc.args else None
    if not (e and e[0] == 'bin' and len(e[1]) == 3 and e[1][0] == t and e[1][1] in _NEG_CMP
            and unwrap(e[1][2])[0] == 'num'):
        return None
    op = _NEG_CMP[e[1][1]] if in_else else e[1][1]
    return (c[1] if ins.name.endswith('+=') else -c[1]), op, unwrap(e[1][2])[1]


def static_test_vars(e, env, chunk):
    """The variables a WHILE test reads with their values, when the whole test is static; else () (the test is
    only assumed true, so counting its passes would never end the loop)."""
    if static(e, env, chunk) is UNKNOWN:
        return ()
    return tuple((v[1:], static(v, env, chunk)) for v in sorted(set(_vars_in(e))))


def _vars_in(e):
    if not isinstance(e, tuple):
        return []
    if e[:1] == ('var',):
        return [e]
    return [v for x in e for y in (x if isinstance(x, list) else [x]) for v in _vars_in(y)]


def _money_lit(o, c):
    lit = {'>': f'PartyGoldGT({c})', '>=': f'PartyGoldGT({c - 1})', '<': f'PartyGoldLT({c})',
           '<=': f'PartyGoldLT({c + 1})', '==': f'PartyGold({c})', '!=': f'PartyGold({c})'}[o]
    return ('not', ('lit', lit)) if o == '!=' else ('lit', lit)


def _money_cmp(l, op, r, env, chunk):
    """gname[10] compared with a constant -> PartyGold/GT/LT formula. Compared with an expression of one
    variable that only ever holds a few constants (VAR_VALUES, task gap-cond-money-computed): one
    `Global(var,v) PartyGold..(b at v)` case per value, ORed. Else None."""
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        if a[0] == 'var' and a[1] == 'gname' and a[2] == REG_MONEY:
            c = static(b, env, chunk)
            if isinstance(c, int):
                return _money_lit(o, c)
            vs = {var_key(v, chunk): v for v in _vars_in(b)}
            if len(vs) != 1:
                return None
            (k, v), = vs.items()
            vals = VAR_VALUES.get(k)
            if k in env or not vals or len(vals) > MAX_VAR_VALUES:
                return None                 # a path value (OPAQUE, STALE, ...) or no small constant set
            name = var_name(v[1], v[2], chunk)
            pos, neg = [], []
            for x in sorted(vals):
                c = static(b, {**env, k: x}, chunk)
                if not isinstance(c, int):
                    return None
                other = ('not', ('lit', f'Global("{name}","GLOBAL",{x})'))
                pos.append(('or', [other, _money_lit(o, c)]))
                neg.append(('or', [other, ('not', _money_lit(o, c))]))
            return exclusive_cases(('and', pos), ('and', neg))
    return None


COMPLEMENT = {}                             # frozenset of the clause texts of f -> simplified !f (exclusive_cases)


def exclusive_cases(pos, neg):
    """pos = AND_v(!Global(x,v) | p_v) over every value x can hold (it holds exactly one), neg the same with
    !p_v. Then !pos == neg, which simplify uses (also when pos is part of a bigger AND) instead of De Morgan,
    which gives OR_v(Global(x,v) & !p_v),
    2^n clauses in CNF (6 values made GPL 84's dialog test 'too big for CNF'; task gap-cond-money-computed)."""
    sp, sn = simplify(pos), simplify(neg)
    for f, g in ((sp, sn), (sn, sp)):
        if f[0] == 'and':
            COMPLEMENT[frozenset(formula_text(q) for q in f[1])] = g
    return sp


# ------------------------------------------------------------------ object fields (obj_special(n).f)
# obj_special(0x20 + k) is the object in register gname[k]: 0x25 the active member, 0x26 the actor, 0x27 the
# target, 0x28 "other", 0x2C SET_OTHER. Fields (GPLX 1, ref/opends gplx-field-map): 72 id, 73 status (> 2:
# down or dead), 74 allegiance (DS bit 1 = monsters' side), 71.21 sex (1 male, 2 female, as IE GENDER).
F_ID, F_STATUS, F_ALLEGIANCE, F_SEX = (72,), (73,), (74,), (71, 21)
# GPL 42@0x121e/0x154c read the sex off the combat record (`.21`), which has none; the port reads the sex the script
# means ("wo"man, "her"), as it does for the race (F_RACE).
F_SEX_BARE = (21,)
F_HP, F_MAX_HP = (67,), ((43,), (71, 43))        # current / most hit points
# DS2 numbers its fields differently (OBJEX.GFF FNFO 1-3, .okf reference ds2-field-map): every check below reads
# a path through fpath(), which gives a DS2 path its DS1 (GPLX 1) equivalent when the meaning is the same, else
# ('ds2', ...) so no DS1 meaning fires (DS2's 25 is the combat flags byte, not Con). driver.Ctx sets GAME.
GAME = 'ds1'
DS2_FIELD_DS1 = {(0,): (72,),                                        # id (combat +6, item +0, mini +0)
                 **{(26 + i,): (23 + i,) for i in range(6)},         # Str..Cha (combat +0x19..0x1E)
                 (34,): (19,),                                       # name (combat +0x21)
                 (8,): (0,),                                         # a door's state (item +0x10: 5 = closed | stuck)
                 (15, 42): (71, 21), (42,): (71, 21),                # sex (charrec +0x13; 15 = charrec pointer)
                 # Checked on DS2's shipped roster (CHARSAVE.GFF CHAR 34-43, ds2-field-codes): race codes are DS1's
                 # (1 human, 3 elf, 5 half-giant, 6 halfling, 7 mul, 8 thri-kreen; 9+ monsters, 16 mindflayer) and
                 # PC class bits too (0x600 ranger/thief, 0x580 preserver/psionicist/thief, 0x110 druid/psionicist).
                 (15, 41): (71, 20), (41,): (71, 20),                # race (charrec +0x12)
                 (15, 40): (71, 17), (40,): (71, 17),                # legal-class bits (charrec +0x10)
                 # DS2's DSUN.EXE keeps DS1's condition names (file 0x4E4E9: New, Okay, Stunned, Out Cold, Dying,
                 # ...), so `> 2` is down or dead as in DS1.
                 (22,): (73,)}                                       # status (combat +0x14)
# DS2's allegiance (combat +0x15 = 23, charrec +0x36 = 77, which scripts read off combat objects) is DS2's
# enum (DS2_ALLEGIANCE_EA), not DS1's bits: fpath leaves it ('ds2', n) and field_formula reads it so.
F_DS2_ALLEGIANCE = (('ds2', 23), ('ds2', 77))
# DS2 fields the scripts use as an object's own scratch bits, mapped to a per-object GLOBAL `F<field>_<oid>` when
# the object id is statically known (the copies a CLONE makes share it): 7 (item +0x0D, charges; a word: GPL 137's
# warded door 2974 in D2RG32), 25 (combat +0x18, mini +0x15) and 33 (combat +0x20, mini +0x16), bytes: an NPC's
# "already said that". The engine never touches +0x20; of +0x18 it uses bits 0x20 and 0x40 of the four party slots
# only (COMPUTER CONTROL IS ON / LOCKED, ovr29 file 0x78d42), and a party member is no known object here.
F_DS2_FIELD7 = ('ds2', 7)
F_DS2_SCRATCH = {F_DS2_FIELD7: 7, ('ds2', 25): 25, ('ds2', 33): 33, ('ds2', gplir.REQUEST_FIELD3): 3}
# DS2 field 25 (combat flags) as a creature's own bits, one global `F25_<oid>_<bit>` each: a SetGlobal runs before the
# next page's tests, a BitGlobal after them. Only in these audited chunks; these objects have no `F25_<oid>`
# (scratch_var), all others do.
# GPL 170: what DS172 has already said (8) and paid for the relics (2 the gythka, 4 the wand).
F_DS2_FIELD25 = ('ds2', 25)
FIELD25_CHUNKS = {170: {('special', 0x27): 172}}         # chunk -> the objects of its gname registers
# DS1 field 86 (item +0x0E, charges): per-object counter / scratch byte (Ruins 1642 = 3, Lava Domes = 1,
# Sewer Drains = 0, Nests = 0, Fungus traps 1278/1279 = 1, Wand 30120 = 25). Mapped to GLOBAL `F86_<oid>`.
# When initial charges > 0, `F86_<oid>` stores `init - value` so game start (0) equals `init` without seeding.
F_DS1_CHARGES = (86,)
ITEM_CHARGES = {}
ITEM_VALUES = {}         # object id -> its record's value (field 3)


def scratch_name(key):
    """Env key ('f25', oid) of a DS2 scratch field -> its global's name; None: no such key."""
    return f'{key[0].upper()}_{key[1]}' if len(key) == 2 and key[0] in ('f7', 'f25', 'f33') else None


# The Font 1002 and the Cup of Life 30002 (GPL 165) count their drinks in field 7 from the charges of their item
# record: the global script sets their F7_<oid> to ITEM_CHARGES once (bafbuild.charges_block), in old saves too.
# The ten fans of region 38 (translate/fans.py) keep the way they face there; in a save with the flag already set
# every fan not turned yet counts as facing north.
FIELD7_CHARGED = (1002, 30002, *range(1305, 1315))


def charged_oid(e, env):
    """The object id when gname[k] `e` is known to be the font or the cup (FIELD7_CHARGED), else None."""
    e = unwrap(e)
    oid = _field_oid(('special', 0x20 + e[2]), env) if GAME == 'ds2' and e[:2] == ('var', 'gname') else None
    return oid if oid in FIELD7_CHARGED else None


def field7_name(oid):
    return f'F7_{oid}'


def loot_name(oid):
    """Where the items lie that a dialog gives to the clicked copy of scenery `oid` (bafbuild.searched_copies)."""
    return f'LP_{oid}'


def field86_name(oid):
    return f'F86_{oid}'


def _field_oid(base, env):
    if base[0] == 'obj':
        return abs(base[1])
    if base[0] == 'special':
        k = base[1] - 0x20
        if env.get(f'_regid{k}') is not None:
            return env[f'_regid{k}'] or None
        fo = field_obj(base, env)
        if fo and fo[0] == 'id':
            return fo[1]
        if fo and fo[0] == 'ref':
            m = re.fullmatch(r'"DS(\d+)"', fo[1])
            if m:
                return int(m[1])
    return None


def field25_bit(ref, k, env, chunk):
    """Bit k of a DS2 `obj.25` in FIELD25_CHUNKS -> (global name, env key), else None."""
    if chunk not in FIELD25_CHUNKS or ref[0] != 'field' or fpath(ref) != F_DS2_FIELD25 \
            or not isinstance(k, int) or k <= 0 or k & (k - 1):
        return None
    oid = _field_oid(ref[1], env) or FIELD25_CHUNKS[chunk].get(ref[1])
    return (f'F25_{oid}_{k}', ('f25', oid, k)) if oid is not None else None


def scratch_var(ref, env):
    """DS2 `obj.7`, `.25`, `.33` -> (global name, env key) when the object id is known, else None."""
    f = F_DS2_SCRATCH.get(fpath(ref)) if ref[0] == 'field' else None
    if f is None or f != 7 and not SCRATCH_BITS:
        return None
    if f != 7:
        SCRATCH_TESTS.add(f)
    oid = _field_oid(ref[1], env)
    if oid is None and ref[1] in (('special', 0x26), ('special', 0x27)) and len(DIALOG_SPEAKERS) == 1 \
            and field_obj(ref[1], env) == ('ref', 'Myself'):
        oid = DIALOG_SPEAKERS[0]                   # a talk dialog only one actor has: the NPC itself
    if oid is None or f == 25 and any(abs(oid) in o.values() for o in FIELD25_CHUNKS.values()):
        return None
    key = (f'f{f}', abs(oid))
    if GAME == 'ds2' and f == 7 and oid == 5870 and ref[1] == ('special', 0x28):
        # GPL 319 calls the same routine with two different grates in OTHER.
        # The second one's REQUEST 49 must not overwrite the first one's mark.
        # GPL 313 also addresses the new grate through OTHER after TRANSFORM.
        if env.get('_reg8') in ('"DS5870_2"', '"DS5870_4"', '"DS5870_7"'):
            key = ('f7', env['_reg8'][3:-1])
    return scratch_name(key), key


# Chunks that write some object's field 7, or by REQUEST 49 that of gname[7], the item used (scan_var_values). A
# REQUEST 49 on another object does not count: GPL 98@0x17a9 stores into a new potion and still reads the charges.
FIELD7_WRITERS = set()


def usewith_field7(ref, env, chunk):
    """DS2 `obj.7` of the item a USEWITH handler was used with -> the charges of its item record, or None. The potion
    ingredients 4413-4419 carry their number 1-7 there (GPL 98@0x00a2 `obj_special(0x27).7 == (gnum[19] + 1)`, and
    0x14af puts it on the scale). Only in a chunk that writes no field 7, and only charges > 0: any other object's
    field 7 is its scratch global `F7_<oid>` (scratch_var), which starts at 0."""
    oid = env.get('_usewith_item')
    if GAME != 'ds2' or oid is None or chunk in FIELD7_WRITERS or fpath(ref) != ('ds2', 7) \
            or _field_oid(ref[1], env) != oid:
        return None
    return ITEM_CHARGES.get(oid) or None


def solve_linear(e, env, chunk):
    """`c op (v + k)`, `(v - k) op c`, ... with c, k known here and v a script variable -> `v op c'`; any other
    expression unchanged. GPL 98@0x00a2: `1 == (gnum[19] + 1)` -> `gnum[19] == 0`."""
    u = unwrap(e)
    if u[0] != 'bin' or len(u[1]) != 3 or u[1][1] not in _FLIP:
        return e
    l, op, r = u[1]
    known = lambda x: isinstance(x, int) and not isinstance(x, bool)
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        a, c = unwrap(a), static(b, env, chunk)
        if not known(c) or a[0] != 'bin' or len(a[1]) != 3 or a[1][1] not in ('+', '-'):
            continue
        x, s, y = a[1]
        for v, k, d in ((x, y, 1 if s == '+' else -1),) + (((y, x, 1),) if s == '+' else ()):
            v, k = unwrap(v), static(k, env, chunk)
            if v[0] == 'var' and v[1] in _SCAN_KINDS and known(k):
                return ('bin', (v, o, ('num', c - d * k)))
    return e


# DS1 instructions (chunk, address) that no translation follows and no player can miss: why (checked in the data).
NO_EFFECT = {
    (13, 0x0397): 'the one Wyvern Hook, which #5 carries, is with #6 by then, so there is none left to take',
    (81, 0x1143): "Balkazar's type 41 has no ability and no resistance in DSUN.EXE's tables (3E45:0000, 3E45:00A8), as "
                  '0 has none',
    (137, 0x0acc): 'object 1234 (Grate) is an item, without the combat record field 67 is in, and nothing reads it',
}


# ... and DS2's
NO_EFFECT_DS2 = {
    (23, 0x0028): 'the talk GPL 318@0x03b3 is started by the sight handler of 496, whose block has already taken that '
                  'trigger away (TL496 = 0)',
    (35, 0x1682): 'the two statements after it name their object, and nothing there reads gname[12]',
    (148, 0x0ebc): 'only the talk of the 158 in the north (148@0x028f) comes here without a number in lnum[0]: no merchant '
                   'has been made, so there is no stock to show',
    (148, 0x0ebf): 'no merchant has been made on this path, see 148@0x0ebc',
    (163, 0x0380): 'this case is for the fan used on the tapestry, which has a handler of its own (USEWITH); this is the '
                   'talk a click on the tapestry starts',
    (211, 0x0001): 'region 3E runs it on entry (MAS 62@0x037c): gname[6] is left from the region before, whose triggers are '
                   'gone',
    (244, 0x07ea): 'the hit points are only written to the sleeping figure (0x0816), an item record without such a field',
}


def why_noted(chunk, addr, why):
    """The note of an untranslated instruction, with NO_EFFECT's reason."""
    none = (NO_EFFECT if GAME == 'ds1' else NO_EFFECT_DS2).get((chunk, addr)) if '; no effect' not in why else None
    return f'{why}; no effect: {none}' if none else why


# The one creature whose click opens a dialog that reads its charges (field 86): the gems left in lava dome 2028. The
# other three objects with this handler (2007, 2026, 2027) are scenery, whose handlers know their object.
CHARGED_CLICKS = {(164, 0x0295): 2028}


def field86_var(ref, env):
    """DS1 `obj.86` -> (global name, env key, init charges) when the object id is known, else None."""
    if ref[0] != 'field' or fpath(ref) != F_DS1_CHARGES:
        return None
    oid = _field_oid(ref[1], env)
    if oid is None and ref[1] == ('special', 0x27) and GAME == 'ds1' and field_obj(ref[1], env) == ('ref', 'Myself'):
        oid = CHARGED_CLICKS.get(DIALOG_ENTRY)
    return (field86_name(oid), ('f86', oid), ITEM_CHARGES.get(oid, 0)) if oid is not None else None


# DS2 field 32 (combat +0x1F) and DS1 field 95 (combat +0x38): the walker's facing, 0-7 clockwise from north (DS2:
# the Tyr west gate GPL 137@0x0cd9 fires on `> 4`, SW/W/NW; GPL 20@0x0561's portal on `!= 2 && != 6`, not E/W.
# DS1: GPL 120@0x0b18 asks to climb "the wall to the south" for 3-5 only). Move-box handlers test it; while
# bafbuild translates one (or a sight handler: all 8), WALKER_FACING holds the directions the party can walk into its box
# (bafbuild.walk_in_facing), and a test that holds for all or none of them is constant; any other test there
# reads the walker's orientation at run time (walker_facing_formula). None elsewhere (the test stays TODO).
F_FACING = (('ds2', 32), (95,))
WALKER_FACING = None
CLICK_FACING = False   # WALKER_FACING is a USE/LOOK clicker's (bafbuild.click_facing) or a sight handler's: no
                       # dialog seed

def ds2_facing_of(orient):
    """GemRB orientation (0-15: 0 south, 4 west, 8 north, 12 east) -> DS2 facing (0-7 clockwise from north).
    An odd orientation lies halfway between two DS directions; it counts as the cardinal one (N/E/S/W), the
    directions DS move boxes mostly separate."""
    d = (orient - 8) % 16
    if d % 2 == 0:
        return d // 2
    lo, hi = d // 2, (d // 2 + 1) % 8
    return lo if lo % 2 == 0 else hi


def walker_facing_formula(obj, op, c):
    """Runtime `facing(obj) op c` (F_FACING) for a box whose shape cannot decide it: the GemRB orientations
    whose DS facing passes, as IsRotation(obj, o) ORs (trigger 0x40E8, tools/gen_ids.py)."""
    global FACING_FOLD
    FACING_FOLD = FACING_FOLD or GAME == 'ds1'       # DS1 combines two tests per box; DS2's scripts stay as they are
    hit = [o for o in range(16) if _CMP[op](ds2_facing_of(o), c)]
    if not hit or len(hit) == 16:
        return ('const', bool(hit))
    return ('or', [('lit', f'IsRotation({obj},{o})') for o in hit])


_CMP = {'==': lambda a, b: a == b, '!=': lambda a, b: a != b, '<': lambda a, b: a < b, '>': lambda a, b: a > b,
        '<=': lambda a, b: a <= b, '>=': lambda a, b: a >= b}
# DS2 SEARCH: criterion field 0 is the item id (DS1 72); range 16-18 spans combat words +8..+0xE, the ready,
# weapon and pack lists (fields 16, 17, 4), the whole inventory as DS1's 77-80. DSUN.EXE (DS1 0826:0344 and
# its caller 043D:08F8, the same bytes in DS2 at file 0xCE20 / 0xFF77) walks the words from the first field's
# offset up to, not including, the last field's (a last field 0 ends at 1, the object itself), so 16-17 is the
# ready list (+8) alone: the equipped items, 'ready'.
DS2_SEARCH_RANGE = {(16, 18): (77, 80), (16, 17): 'ready'}
# DS1's field 85 = the slot an item is worn in (6466:0854; 255 = in the pack): 8 neck, 13 feet, 2 the bow (only the
# archery target, GPL 178@0x03d4, shot_contest below; HasItemEquiped finds it in an unselected weapon slot too, as slot 2)
DS1_WORN_SLOTS = {('num', 2), ('num', 8), ('num', 13)}
DS2_SEARCH_FIELD = {0: 72, 1: 82}       # item id, quantity (DS1's SEARCH fields; dsun-exe-reference SEARCH)


def fpath(e):
    """A ('field', obj, path) node's path in DS1 numbering (see DS2_FIELD_DS1)."""
    p = (*e[2],)
    return p if GAME != 'ds2' else DS2_FIELD_DS1.get(p, ('ds2',) + p)

F_CLASS_BITS = (71, 17)
F_FLAGS = (0,)         # item flags (+0x0F); a door's state: doors.CLOSED 1, LOCKED 2, STUCK 4, SECRET 8
# GPLX 1 combat-record ability fields 23-28 (Str, Dex, Con, Int, Wis, Cha) -> GemRB ie_stats.h stat numbers
ABILITY_STAT = {(23,): 36, (24,): 40, (25,): 41, (26,): 38, (27,): 39, (28,): 42}
PC_SPECIAL = (('special', 0x25), ('special', 0x26))      # active party member / acting PC in handlers
PARTY_SLOTS = (1, 2, 3, 4)                                # DS1 MaxPartySize = 4
# DS1 character +0x12 usable-class bitmask (ref/opends gplx-field-map) -> GemRB class.ids (tools/rules.py)
# Race: character +0x18 (`.71.20`). DS1 scripts read `.20` off the combat record, which has no race (always 0;
# opends known-bugs 3.6.1, yuan-ti fix `fix.ds1.halfling-race`); the port reads the race the script means.
# DS race code (DSUN.EXE race index) -> GemRB race.ids, both from tools/rules.py RACES.
F_RACE = ((20,), (71, 20))
# Field 7 is an item's charges (ref/ds2-field-map); creatures have none. DS2 GPL 289@0x0017 picks the page of the
# scroll 30028 by it, off the register of who used the scroll. DS2 numbers its carried quest items from 30000
F_CHARGES = 7
DS2_ITEM_OIDS = 30000
RACE_IDS = {r[4]: r[2] for r in rules.RACES}
CLASS_BIT_IDS = ((0x00F, 3), (0x010, 11), (0x020, 2), (0x040, 2), (0x080, 1), (0x100, 22), (0x200, 12), (0x400, 4))
# DS1 REQUEST(3, who, skill, situation) -> GemRB stat. Dark Sun uses BG2-style rules (no IWD2 skillsta.2da,
# so CheckSkill always returns 0): thief skills are stats tested with CheckStatGT, paired with
# LevelInClassGT(PlayerK,0,4): DS gives every skill chance 0 without thief levels, and GemRB adds
# skilldex/skillrac bonuses to non-thieves too (Actor.cpp).
DS_SKILL_STAT = {
    0: 29,   # Pick Pockets -> IE_PICKPOCKET
    1: 26,   # Open Locks -> IE_LOCKPICKING
    2: 28,   # Find/Remove Traps -> IE_TRAPS
    3: 27,   # Move Silently -> IE_STEALTH
    4: 135,  # Hide in Shadows -> IE_HIDEINSHADOWS
    5: 28,   # Hear Noise -> IE_TRAPS (thief detection; BG2 has no Hear Noise)
    6: 27,   # Climb Walls -> IE_STEALTH (thief agility; BG2 has no Climb Walls)
    7: 25,   # Read Languages -> IE_LORE (no GPL site uses it)
}
# DSUN.EXE REQUEST 3 (yuan-ti dsun-exe-reference "Thief skills", 87B3:030B/04F5/0488): success when
# rand() % 100 < chance + situation, chance 0 without thief levels. The port passes when that is > 50%:
# skill stat >= SKILL_PASS - situation (a GemRB thief skill stat is a percentage chance like DS's).
# DSUN.EXE rolls a party check (32766) for slot 0 only (a search bug); the port takes the best thief.
SKILL_PASS = 51
STAT_ROLL_MOD = (5, 0, -5, -10)                           # STAT_ROLL difficulties 0..3 (yuan-ti CharacterRules)
STAT_ROLL_STAT = (36, 40, 41, 38, 39, 42)                 # STAT_ROLL ability 0..5: STR, DEX, CON, INT, WIS, CHA
PARTY_CHECK_WHO = (('num', 32766), ('var', 'gname', 5), ('var', 'gname', 6))
# Allegiance() trigger: EA range of a side. 4 is DS1's bystander (193 of its 269 creature records): neither side bit,
# so actions.allegiance_ea and the CREs make it NEUTRAL, as 0.
ALLEGIANCE_EA = {0: 'NEUTRAL', 1: 'GOODCUTOFF', 2: 'EVILCUTOFF', 4: 'NEUTRAL'}
DIALOG_PARTIES = ('Myself', 'LastTalkedToBy')   # only talk dialogs map registers to these (bafbuild: owner/LastTrigger)


def party_stat_ge(stat, k):
    """Formula: at least one party member (Player1..4) has GemRB stat `stat` >= k."""
    if k <= 0:
        return ('const', True)
    return ('or', [('lit', f'CheckStatGT(Player{p},{k - 1},{stat})') for p in PARTY_SLOTS])


def party_ability_formula(stat, op, c):
    """Formula: the party's best member passes `stat op c` (exact complement for `<`/`<=`)."""
    if op == '>':
        return party_stat_ge(stat, c + 1)
    if op == '>=':
        return party_stat_ge(stat, c)
    if op == '<':
        return ('not', party_stat_ge(stat, c))
    if op == '<=':
        return ('not', party_stat_ge(stat, c + 1))
    eq = ('or', [('lit', f'CheckStat(Player{p},{c},{stat})') for p in PARTY_SLOTS])
    return eq if op == '==' else ('not', eq)


def party_class_formula(mask):
    """Formula: at least one party member has a class matching DS1 class bitmask `mask`."""
    cids = list(dict.fromkeys(cid for bit, cid in CLASS_BIT_IDS if mask & bit))
    if not cids:
        return ('const', False)
    return ('or', [('lit', f'LevelInClassGT(Player{p},0,{cid})') for p in PARTY_SLOTS for cid in cids])


def party_race_formula(op, c, slots=PARTY_SLOTS):
    """Formula: the party passes `race op c` (DS1 sites: gpl031 `== 6` halfling, gpl080 `== 8` thri-kreen,
    gpl203 `< 8` not a kreen). The smaller side is tested: when the races passing `op` are fewer than those
    failing it, some member of `slots` is one of them (OR of `Race(PlayerK, id)`); else none is one of the
    failing races. So each op is the exact complement of its negation (`!= 6` = not `== 6`, `< 8` = not `>= 8`), as
    the ability tests are, and a trigger holds at most half the races."""
    test = {'==': c.__eq__, '!=': c.__ne__, '<': c.__gt__, '<=': c.__ge__, '>': c.__lt__, '>=': c.__le__}[op]
    codes = sorted(RACE_IDS)
    yes = [RACE_IDS[k] for k in codes if test(k)]
    no = [RACE_IDS[k] for k in codes if not test(k)]
    any_of = lambda ids: ('or', [('lit', f'Race(Player{p},{rid})') for p in slots for rid in ids]) \
        if ids else ('const', False)
    # a tie tests the side without the first code, so an op and its negation still pick the same side
    if len(yes) < len(no) or (len(yes) == len(no) and not test(codes[0])):
        return any_of(yes)
    return ('not', any_of(no))


def party_single_class_formula(mask):
    """Formula: a party member's DS1 class bits are exactly `mask` (`obj.71.17 == mask`, e.g. DS1
    gpl142@0x14b0 `== 128`): a single-class member, GemRB `Class(PlayerK, cid)`. Only masks that name one
    GemRB class are exact (fighter 0x20 and gladiator 0x40 share class 2); others raise Untranslatable."""
    ent = [(bit, cid) for bit, cid in CLASS_BIT_IDS if mask & bit]
    if len(ent) != 1 or mask & ~ent[0][0] or ent[0][1] == 2:
        raise Untranslatable(f'class bits == {mask}')
    return ('or', [('lit', f'Class(Player{p},{ent[0][1]})') for p in PARTY_SLOTS])


def _ability_linear(e, env, chunk):
    """`obj_special(0x25|0x26).<ability>` (+/- constant) -> (stat, offset), else None."""
    e = unwrap(e)
    if e[0] == 'field' and e[1] in PC_SPECIAL and fpath(e) in ABILITY_STAT:
        return ABILITY_STAT[fpath(e)], 0
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in ('+', '-'):
        l, op, r = unwrap(e[1][0]), e[1][1], unwrap(e[1][2])
        if l[0] == 'field' and l[1] in PC_SPECIAL and fpath(l) in ABILITY_STAT:
            c = static(r, env, chunk)
            if isinstance(c, int) and not isinstance(c, bool):
                return ABILITY_STAT[fpath(l)], c if op == '+' else -c
        if op == '+' and r[0] == 'field' and r[1] in PC_SPECIAL and fpath(r) in ABILITY_STAT:
            c = static(l, env, chunk)
            if isinstance(c, int) and not isinstance(c, bool):
                return ABILITY_STAT[fpath(r)], c
    return None


def _class_mask_cmp(l, op, r, env, chunk):
    """`(obj_special(0x25|0x26).71.17 & mask) op 0` -> party class formula, else None."""
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        a = unwrap(a)
        if a[0] == 'bin' and len(a[1]) == 3 and a[1][1] == '&':
            f, m = unwrap(a[1][0]), static(a[1][2], env, chunk)
            c = static(b, env, chunk)
            if (f[0] == 'field' and f[1] in PC_SPECIAL and fpath(f) == F_CLASS_BITS
                    and isinstance(m, int) and isinstance(c, int) and c == 0):
                cls = party_class_formula(m)
                if o in ('>', '!='):
                    return cls
                if o in ('==', '<='):
                    return ('not', cls)
    return None


def _subst_rand(e, env, chunk):
    """e with every variable rand_global_set left a roll for (`_randx<key>`) replaced by that RAND expression,
    or e itself if there is none."""
    if not isinstance(e, tuple):
        return e
    if e[:1] == ('var',) and e[1] != 'gname':
        return env.get(f'_randx{var_key(e, chunk)}', e)
    if e[:1] == ('call',):
        return e
    out = tuple(tuple(_subst_rand(x, env, chunk) for x in y) if isinstance(y, list) and e[0] == 'bin'
                else _subst_rand(y, env, chunk) for y in e)
    return out if out != e else e


# DS2 rolls whose median no character reaches, though DSUN.EXE lets the strongest pass now and then: by GPL chunk, the
# score of the best character there can be (a half-giant's STR, 20 + 4). 40@0x1910 `STR > 20 + RAND(10)`: only who snaps
# Magnolia's chain hears "Too late! Here he comes." and meets Ptar with her free (task ds2-present-after-transform)
# 38@0x0bdf: breaking door 3534 needs STR > 21 + RAND(10), median 26.
BEST_SCORE_PASSES = {('ds2', 38): 24, ('ds2', 40): 24}


def _ability_roll_cmp(l, op, r, env, chunk):
    """`(RAND(m) +/- b) op (obj_special(0x25|0x26).<ability> +/- c)` -> deterministic CheckStatGT at the
    distribution median (`base + (n - 1) // 2`), else None."""
    for a, o, b in ((l, op, r), (r, _FLIP[op], l)):
        ab = _ability_linear(a, env, chunk)
        rl = rand_linear(b, env, chunk) if ab else None
        if ab and rl:
            stat, off = ab
            n, base = rl
            mid = base + (n - 1) // 2
            best = BEST_SCORE_PASSES.get((GAME, chunk))
            if best is not None and base < best + off <= mid:
                mid = best + off - 1
            return party_ability_formula(stat, o, mid - off)
    return None


def has_condition_formula(ins, env, chunk):
    """DS2 REQUEST(24, who, a, 0): 1 if `who` has condition a -> StateCheck(who, bit), the state bit the
    condition's IE effect sets (spells.DS2_SCRIPT_COND)."""
    import spells
    a = static(ins.args[2], env, chunk)
    bit = spells.DS2_SCRIPT_COND.get(a, (0, 0, None))[2] if isinstance(a, int) else None
    if bit is None:
        raise Untranslatable(f'HAS_CONDITION {a}: no IE state for it ({instr_text(ins)})')
    if party_member_reg(ins.args[1], env):          # GPL 99's release loop: any member has it
        return ('or', [('lit', f'StateCheck(Player{p},{bit})') for p in PARTY_SLOTS])
    who = obj_ref(ins.args[1], env, chunk)
    if not who:
        raise Untranslatable(f'HAS_CONDITION {a} of a computed object ({instr_text(ins)})')
    return ('lit', f'StateCheck({who},{bit})')


PARTY_SLOT_KEY = '_getparty_n_'    # dlgbuild: the slot a GETPARTY name loop is at, per loop variable


def party_slots_of(env):
    """The GETPARTY name loops' slots in `env` (dlgbuild: a WHILE pass per slot)."""
    return tuple(sorted((k, v) for k, v in env.items() if isinstance(k, str) and k.startswith(PARTY_SLOT_KEY)))


def party_slot_ref(base, env):
    """obj_special(base) is gname[8] at a GETPARTY name loop's slot: its `PlayerN`, else None."""
    k = base[1] - 0x20 if base[0] == 'special' else None
    return env.get(f'_reg{k}') if k is not None and env.get(f'_reg{k}_slot') else None


def party_member_reg(e, env):
    """`e` is gname[8] right after GETPARTY set it: the loop's party member, one of Player1-6."""
    e = unwrap(e)
    return e == ('var', 'gname', REG_OTHER) and bool(env and env.get(f'_reg{REG_OTHER}_party'))


def skill_check_formula(ins, env, chunk):
    """REQUEST(3, who, skill, situation) -> party thief skill check (CheckStatGT + LevelInClassGT THIEF).
    DS2 REQUEST(24, who, a, 0) (HAS_CONDITION) -> StateCheck of the condition's state bit (has_condition_formula)."""
    if GAME == 'ds2' and len(ins.args) > 2 and static(ins.args[0], env, chunk) == 24:
        return has_condition_formula(ins, env, chunk)
    if GAME == 'ds2' and len(ins.args) > 2 and static(ins.args[0], env, chunk) == 45:
        return animation_running_formula(ins, env, chunk)
    if len(ins.args) < 4 or static(ins.args[0], env, chunk) != 3:
        raise Untranslatable(f'condition on command {ins.name}')
    who = unwrap(ins.args[1])
    skill = static(ins.args[2], env, chunk)
    sit = static(ins.args[3], env, chunk)
    if who not in PARTY_CHECK_WHO or not isinstance(skill, int) or skill not in DS_SKILL_STAT or not isinstance(sit, int):
        raise Untranslatable(f'skill check {instr_text(ins)}')
    stat = DS_SKILL_STAT[skill]
    if sit >= SKILL_PASS:                        # DS: even chance 0 rolls under the situation alone
        return ('const', True)
    dc = SKILL_PASS - sit
    return ('or', [('and', [('lit', f'LevelInClassGT(Player{p},0,4)'),
                            ('lit', f'CheckStatGT(Player{p},{dc - 1},{stat})')]) for p in PARTY_SLOTS])


def animation_running_formula(ins, env, chunk):
    """DS2 REQUEST(45, who, 0, 0): is the object's animation (or walk) running? DSUN.EXE ovr35+0x22fa (file 0x8e0ba): 1
    when the object's row (0x25 bytes at [67BB]) has a sprite (word +0x1B is not -1) and bit 0 of its first byte. Starting
    an SCMD sequence sets that bit (file 0x296e8), its stop record clears it (0x295ff, 0x29653).
    Scenery that asks about itself waits for the sequence that REQUEST 5 started. Those of the askers (the grates 3090
    and 3091 of GPL 9@0x00bc, the pedestal 3202 of GPL 101@0x0519) are one or two frames without a delay: over by the
    handler's next pass, so the answer is no.
    The other scenery checks also follow toggles. The port applies those changes synchronously.
    A walking actor stays busy until its move completes (see /tasks/ds2-request-45-animation-running.md)."""
    if (chunk, ins.addr) == (8, 0x0400):
        # Let the speech finish. By 3258's next idle pass the door's five undelayed frames
        # are over, and the area script has the placement needed to make guard 418.
        return ('const', DIALOG_CELLS is not None)
    if chunk == 324:
        # The inverse test consumes the start. Transform immediately instead of
        # playing out the crack as the completion handlers in 81 and 231 do.
        return ('const', True)
    owner = env.get('_owner')
    if chunk in (89, 265, 268, 287, 317) or (chunk in (9, 101) and owner and not owner[1]):
        return ('const', False)
    if DIALOG_CELLS is not None or not owner or not owner[1] or env.get('_sensor') \
            or obj_ref(unwrap(ins.args[1]), env, chunk) != 'Myself':
        raise Untranslatable('REQUEST 45 animation of another object')
    return negate(('lit', 'ActionListEmpty()'))


def stat_roll_formula(ins, env, chunk):
    """STAT_ROLL(who, difficulty, ability): DS rolls d20 (0-19) < ability + mod -> party CheckStatGT at >50%
    threshold (`11 - mod`: difficulty 0 -> 6, 1 -> 11, 2 -> 16, 3 -> 21)."""
    if len(ins.args) < 3:
        raise Untranslatable(f'STAT_ROLL {instr_text(ins)}')
    who = unwrap(ins.args[0])
    diff = static(ins.args[1], env, chunk)
    abil = static(ins.args[2], env, chunk)
    if (who not in PARTY_CHECK_WHO or not isinstance(diff, int) or not (0 <= diff < len(STAT_ROLL_MOD))
            or not isinstance(abil, int) or not (0 <= abil < len(STAT_ROLL_STAT))):
        raise Untranslatable(f'STAT_ROLL {instr_text(ins)}')
    return party_stat_ge(STAT_ROLL_STAT[abil], 11 - STAT_ROLL_MOD[diff])


def _snoop_mask_var(a, m, env, chunk):
    """BITSNOOP(v, m) with m a variable that only ever holds a few constants, still in its global: one case per value,
    0 included (never SET; no bit asked, true). DS1 GPL 187@0x0336 `BITSNOOP(gnum[118], lnum[1])`, one bit a sister."""
    vals = VAR_VALUES.get(var_key(m, chunk)) if m[0] == 'var' and m[1] in _SCAN_KINDS else None
    if not vals or len(vals) > MAX_VAR_VALUES or var_key(m, chunk) in env or min(vals) < 0:
        return None
    out = []
    for k in sorted({0, *vals}):
        f = _bit_test(('bin', (a, '&', ('num', k))), '==', k, env, chunk) if k else ('const', True)
        if f is None:
            return None
        out.append(('and', [_cmp(m, '==', k, chunk), f]))
    return simplify(('or', out))


def bitsnoop_formula(ins, env, chunk):
    """BITSNOOP(obj_special(0x25|0x26).71.17, mask) -> party class check; other BITSNOOPs stay Untranslatable."""
    if len(ins.args) >= 2:
        a, b = unwrap(ins.args[0]), static(ins.args[1], env, chunk)
        if a[0] == 'field' and a[1] in PC_SPECIAL and fpath(a) == F_CLASS_BITS and isinstance(b, int):
            return party_class_formula(b)
        # BITSNOOP(v, k) on a variable is `(v & k) == k` (all bits of k set; GPL 186's `BITSNOOP(gnum[72], 4)`,
        # the villages allied) -> BitCheck, an AND of BitChecks for several bits (task gap-cond-bitsnoop);
        # BITSNOOP(door.0, 1) is a door's state (door_closed): GPL 17@0x03cd opens a lever's door when closed,
        # else closes it
        if isinstance(b, int) and b == 0:
            return ('const', True)                 # no bit asked: (v & 0) == 0
        if isinstance(b, int) and not isinstance(b, bool) and b > 0:
            f = _bit_test(('bin', (ins.args[0], '&', ins.args[1])), '==', b, env, chunk)
            if f is not None:
                return f
        if b is None and (f := _snoop_mask_var(ins.args[0], unwrap(ins.args[1]), env, chunk)) is not None:
            return f
        if isinstance(b, int) and a[0] == 'field' and a[1] in PC_SPECIAL and GAME == 'ds1':
            path = fpath(a)
            if path == (F_CLASS_BITS[-1],):
                return party_class_formula(b)      # GPL 210@0x05fd: the class bits, read off the combat record by mistake
            if path[:1] == (71,) and path[-1] in (35, 36, 37) and len(path) == 2 and b > 255:
                return ('const', False)            # 0x060c..0x0638: a byte (GPLX 1: class code 1-17) has no bit 512
        # Constant first, `BITSNOOP(4, gnum[72])` (GPL 189@0x0ba4): `(4 & v) == v`, v has no bit outside 4,
        # so v is 0 or 4 (DS variables are never negative here)
        k = static(ins.args[0], env, chunk)
        bt = _bit_target(unwrap(ins.args[1]), env, chunk)
        if isinstance(k, int) and not isinstance(k, bool) and k > 0 and k & (k - 1) == 0 and bt is not None:
            x = env.get(bt[1])
            if x is OPAQUE:
                raise Untranslatable(f'{gpl_text(unwrap(ins.args[1]))} holds a value the engine computed')
            if x is STALE:
                raise NeedsCut(gpl_text(unwrap(ins.args[1])))
            if isinstance(x, int) and not isinstance(x, bool):
                return ('const', (k & x) == x)
            if x is None:
                return ('or', [('lit', f'Global("{bt[0]}","GLOBAL",{v})') for v in (0, k)])
    raise Untranslatable('condition on command BITSNOOP')


def field_obj(base, env):
    """obj_special(n) -> ('id', oid, is_creature) when a handler's owner is known (gname[6]/[7]), else
    ('ref', IE object text), else None."""
    if base[0] != 'special':
        return None
    k = base[1] - 0x20
    if k == 7 and env.get('_usewith_item') is not None:    # USEWITH: gname[7] is the item used (bafbuild)
        return ('id', env['_usewith_item'], False)
    own = env.get('_owner')
    if k == 6 and env.get('_reg6'):
        return ('ref', env['_reg6'])                      # who set the handler off (actor_formula)
    if k == 6 and (actor_unknown(env) or env.get('_regid6') == 0):
        return None                                       # an attacker nothing names: not the owner
    if k in (6, 7) and own:
        return ('id',) + own
    if k == 7 and env.get('_click_gname7') and env.get('_click_owner') is not None:
        return ('id', env['_click_owner'], False)         # LOOK/USE click: the clicked object, no creature
    if env.get(f'_reg{k}'):
        return ('ref', env[f'_reg{k}'])
    if k in GNAME_OBJECT:
        return ('ref', GNAME_OBJECT[k])
    return None


# The DS mind (field 75, combat record +0x1E; `.72.75` is the same object's). A write maps to ForceAIScript
# (actions.mind_actions), which nothing can read back, so it also stores mind + 1 in a variable: LOCALS
# "DSMIND" on Myself (each actor of a shared dialog keeps its own: GPL 42's two villagers), GLOBAL "MD<oid>"
# on a named object. 0 = never written: the read then falls back to the record's mind (MINDS).
F_MIND = ((75,), (72, 75))
# Combat/character-only fields (item offset -1 in GPLX 1 / DS2 FNFO): DSUN.EXE returns 0 when read on a
# non-creature (item/info-point) object (ref/opends gplx-field-map.md; DS2 25 = combat flags byte).
CREATURE_ONLY_FIELDS = {F_STATUS, F_ALLEGIANCE, F_SEX, F_CLASS_BITS, *F_RACE, *F_MIND, *ABILITY_STAT,
                        *F_DS2_ALLEGIANCE, ('ds2', 25)}
DEFENSE_CODES = {}       # oid -> special-defense code of its DS2 record (tools/defcode.py; driver.Ctx fills it)
MINDS = {}               # oid -> mind of its record (monsters.json; driver.Ctx fills it)
DIALOG_SPEAKERS = ()     # oids of the actors the talk dialog being built is set on (driver.drain)
OWN = 'own'              # range field of a handler (Ctx.handlers) registered on one copy of its object (actions._own_copy)
AWAY = 'away'            # the same, for the copy a rename loop sends away (actions.away_loop): it answers to away_name
OWN_COPY = None          # (letter, object) while such a handler is built: what it registers on gname[6] is its copy's


def mind_var(obj):
    """IE object text -> (variable, scope) that mirrors its mind, None if it has none."""
    if obj == 'Myself':
        return 'DSMIND', 'LOCALS'
    m = re.fullmatch(r'"DS(\d+)"', obj)
    return (f'MD{m[1]}', 'GLOBAL') if m else None


def mind_formula(o, obj, c, text):
    """obj.75 == c -> formula on the mirrored mind (mind_var), else Untranslatable."""
    if o[0] == 'id':
        obj = f'"{obj_script_name(o[1])}"'
    var = mind_var(obj)
    if var is None:
        raise Untranslatable(f'mind of {obj}: {text}')
    if obj == 'Myself':
        rec = {MINDS.get(s) for s in DIALOG_SPEAKERS} if DIALOG_SPEAKERS else {None}
        rec = rec.pop() if len(rec) == 1 else None
    else:
        rec = MINDS.get(int(var[0][2:]))
    if rec is None:
        raise Untranslatable(f'mind of {obj} (record unknown): {text}')
    name, scope = var
    stored = ('lit', f'Global("{name}","{scope}",{c + 1})')
    if rec != c:
        return stored
    return ('or', [stored, ('lit', f'Global("{name}","{scope}",0)')])


# DS2's allegiance enum (ref/opends object-formats.md 2.2, 2.6): 0 party, 1 placed-neutral (civilians, hostile-later
# villains), 4 friendly, 5 mercenaries, 6 a party-side ally, 7 hostile. Its symmetric hostility matrix (DS2 EXE
# 0x23821-0x23992; task ds2-faction-matrix-gaps): same allegiance never fights (0x23821 cmp); {0,4,5,6} vs {7..11}
# (0x0071 vs 0x0f80), {2,7,8} vs {3,4,6,10,11} (0x0184 vs 0x0c58), {3,9,10} vs {2,5,6,8,11} (0x0608 vs 0x0964);
# 1 fights nobody. IE has one ally/enemy axis, so: the party's side {0,4,5,6} -> GOODBUTBLUE, its foes 7..11 -> ENEMY,
# and 1, 2, 3 (neither fights the party nor is fought by it; 2/3 only join faction infighting) -> NEUTRAL.
# The party's side is GOODBUTBLUE (29), not ALLY (4): GemRB lets the player select and order every EA up to
# CONTROLLABLE (15) and selects them all on area entry (Map::SelectActors), so an ALLY NPC moved like a party member
# (task ds2-start-npc-controllable: the Preserver, allegiance 4, at DS2's start). 29 is still below GOODCUTOFF, so
# NearestEnemyOf, [GOODCUTOFF] and ENEMY's targets treat it as the party's side.
EA_PARTY_SIDE = 29
DS2_ALLEGIANCE_EA = {0: EA_PARTY_SIDE, 4: EA_PARTY_SIDE, 5: EA_PARTY_SIDE, 6: EA_PARTY_SIDE,
                     7: 255, 8: 255, 9: 255, 10: 255, 11: 255}
# Every fighting DS2 allegiance (2..11) carries its own value in CRE SPECIFIC (task ds2-faction-matrix-gaps;
# 0 party and 1 non-combatant carry 0), so DSCOMBAT's faction blocks (tools/dscombat.py FACTION_FOES) match the
# exact 12x12 EXE matrix by object specifier [0.0.0.0.<value>].
DS2_FACTIONS = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11)


def ds2_specific(a):
    """DS2 allegiance a -> the CRE SPECIFIC value that marks its faction (0: none)."""
    return a if a in DS2_FACTIONS else 0
_EA_SIDE = {EA_PARTY_SIDE: 'GOODCUTOFF', 128: 'NEUTRAL', 255: 'EVILCUTOFF'}


def ds2_allegiance_formula(obj, op, c, text):
    """DS2 `allegiance op c` -> Allegiance(obj, side): reads the IE side SET_ALLEGIANCE writes for a DS2 value
    (actions.allegiance_ea). `== a` / `!= a` test a's side, so `== 7` also holds for 8..11 (IE has one enemy
    side); an ordered test translates when the values it passes and fails fall on different sides (`> 6`)."""
    side = lambda v: _EA_SIDE[DS2_ALLEGIANCE_EA.get(v, 128)]
    if op in ('==', '!='):
        f = ('lit', f'Allegiance({obj},{side(c)})')
        return ('not', f) if op == '!=' else f
    test = {'<': c.__gt__, '<=': c.__ge__, '>': c.__lt__, '>=': c.__le__}[op]
    yes = {side(v) for v in range(12) if test(v)}
    no = {side(v) for v in range(12) if not test(v)}
    if yes & no:
        raise Untranslatable(f'allegiance test {text}')
    if not yes or not no:
        return ('const', bool(yes))
    return ('or', [('lit', f'Allegiance({obj},{s})') for s in sorted(yes)])


# Status codes (DSUN.EXE condition names, DS1 and DS2): 0 New, 1 Okay, 2 Stunned, > 2 down or dead. A status
# test splits them at 3 ('down': down or dead, else up) or at 2 ('hurt': not Okay = stunned, down or dead, else
# Okay). New is a creature not yet placed, never seen by a running script, so it counts as Okay: DS2's `!= 1`
# (215 tests of the handler's target or SET_OTHER) and DS1's `< 2` are the same split at 2.
_STATUS_TESTS = {('>', 2): ('down', True), ('>=', 3): ('down', True),
                 ('<', 3): ('down', False), ('<=', 2): ('down', False),
                 ('!=', 1): ('hurt', True), ('>', 1): ('hurt', True), ('>=', 2): ('hurt', True),
                 ('==', 1): ('hurt', False), ('<', 2): ('hurt', False), ('<=', 1): ('hurt', False)}


def status_formula(obj, op, c, talking=False):
    """'obj status op c' -> formula, else None. Below 1 hp is down or dead (GemRB has no 0-hp "down" state);
    not Okay adds GemRB's stun state. talking: obj is a dialog's speaker or listener."""
    kind, yes = _STATUS_TESTS.get((op, c), (None, None))
    if kind is None:
        return None
    if talking:
        return ('const', not yes)                     # a dialog's speaker and listener are up and not stunned
    f = ('lit', f'HPLT({obj},1)')
    if kind == 'hurt':
        f = ('or', [f, ('lit', f'StateCheck({obj},{STATE_STUNNED})')])
    return f if yes else ('not', f)


ATTACKED_BY_PC = 'AttackedBy([PC],0)'
KILLER = 'LastHitter(Myself)'            # who hurt the running creature last, by a weapon or a spell
KILLED_BY_PC = f'InParty({KILLER})'      # ATTACKED_BY_PC for the killing blow (bafbuild.death_paths)
ATTACKER = 'LastAttackerOf(Myself)'      # GemRB records no attack by a PC there: right only for the other attackers


def actor_test(e):
    """The operator ('==' / '!=') when `e` compares the actor with the active party member: `gname[6]` against
    `gname[5]`, as the registers or their ids; else None."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in ('==', '!='):
        return None
    return e[1][1] if {_register_id(e[1][0]), _register_id(e[1][2])} == {5, 6} else None


def _register_id(x):
    """k when `x` is gname[k] or the id of the object in it, else None."""
    x = unwrap(x)
    if x[0] == 'field' and x[1][0] == 'special' and fpath(x) == F_ID:
        return x[1][1] - 0x20
    return x[2] if x[0] == 'var' and x[1] == 'gname' else None


def reads_actor_test(x):
    """Does instruction or expression `x` hold an actor_test (MENU replies' texts and conditions count)? So does
    a case of COMPARE(gname[6]'s id) against the active member's (DS2 GPL 142@0x013a), the other way round too."""
    if hasattr(x, 'args'):
        if x.name == 'IFCOMPARE' and _register_id(x.args[0]) in (5, 6):
            return True
        return any(reads_actor_test(a) for a in x.args) or (x.name == 'MENU' and bool(x.extra) and any(
            reads_actor_test(t) or reads_actor_test(c) for t, _f, c in x.extra['entries']))
    if not isinstance(x, (list, tuple)):
        return False
    if len(x) == 2 and x[0] == 'bin' and (actor_test(x) or (actor_id_test(x) or ('',))[0] == 'party'):
        return True
    return any(reads_actor_test(y) for y in x)


def actor_unknown(env):
    """Is gname[6] an attacker the path has not told apart yet (actor_formula)? It is not the handler's owner then,
    so nothing may name it: bafbuild.fork_attacker splits the path first."""
    return bool(env) and env.get('_actor') in ('attacker', 'attacked') and not env.get('_reg6')


def actor_id_test(e):
    """A test of gname[6]'s id that names no register -> ('name', op, N) for `gname[6].id ==/!= name(-N)`, or
    ('party', op, None) for `gname[6].id < 17` / `> 16000` (DS1 GPL 152@0x0627, DS2 GPL 58@0x0262: the party's
    objects are 0-3, a creature's id is the word -N), op '==' when a true test means the party; else None."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3:
        return None
    l, op, r = unwrap(e[1][0]), e[1][1], unwrap(e[1][2])
    if _register_id(l) != 6:
        if op not in ('==', '!=') or _register_id(r) != 6:
            return None
        l, r = r, l
    if r[0] == 'name' and op in ('==', '!='):
        return 'name', op, abs(r[1])
    if r[0] == 'num' and 3 < r[1] < 0x8000 and op in ('<', '<=', '>', '>='):
        return 'party', '==' if op in ('<', '<=') else '!=', None
    return None


def actor_id_formula(e, env, text):
    """The formula of an actor_id_test `e` where the kind of event or the path tells who the actor is, else None."""
    t = actor_id_test(e)
    if t is None:
        return None
    kind, op, n = t
    if kind == 'party':
        return actor_formula(op, env, text)
    if env.get('_reg6') == 'Player1':
        f = ('const', False)
    elif env.get('_regid6') is not None:
        f = ('const', env['_regid6'] == n)                 # 0: none of the creatures the scripts name
    elif env.get('_reg6') == ATTACKER:
        f = ('lit', f'Name("{obj_script_name(n)}",{ATTACKER})')
    elif env.get('_actor') == 'attacker':
        f = ('lit', f'AttackedBy("{obj_script_name(n)}",0)')
    elif actor_unknown(env):
        raise Untranslatable(f'object identity {text}')
    else:
        return None
    return simplify(('not', f) if op == '!=' else f)


def reads_actor(x, tests=True):
    """Does instruction or expression `x` read gname[6]? Not RANGE(gname[6], gname[7]), which range_formula answers by
    the kind of event. tests=False: nor the identity tests (actor_test, actor_id_test), which need no known attacker."""
    if hasattr(x, 'args'):
        if x.name == 'RANGE' and {_reg_side(a) for a in x.args[:2]} == {6, 7}:
            return False
        if x.name == 'COMPARE' and not tests and _register_id(x.args[0]) == 6:
            return False                                   # its cases are the tests
        return any(reads_actor(a, tests) for a in x.args) or (x.name == 'MENU' and bool(x.extra) and any(
            reads_actor(t, tests) or reads_actor(c, tests) for t, _f, c in x.extra['entries']))
    if not isinstance(x, (list, tuple)):
        return False
    if tuple(x[:3]) == ('var', 'gname', 6) or tuple(x[:2]) == ('special', 0x26):
        return True
    if not tests and len(x) == 2 and x[0] == 'bin' and (actor_test(x) or actor_id_test(x)):
        return False
    return any(reads_actor(y, tests) for y in x)


def actor_names(x):
    """The creatures {N} that instruction or expression `x` compares gname[6] with (actor_id_test)."""
    if hasattr(x, 'args'):
        return actor_names(x.args) | (actor_names([(t, c) for t, _f, c in x.extra['entries']])
                                      if x.name == 'MENU' and x.extra else set())
    if not isinstance(x, (list, tuple)):
        return set()
    t = actor_id_test(x) if len(x) == 2 and x[0] == 'bin' else None
    return {t[2]} if t and t[0] == 'name' else set().union(*(actor_names(y) for y in x))


def actor_reads(chunk_of, key, addr, stack):
    """What the code from (key, addr) on, returning through `stack`, asks of gname[6] -> (does it read it at all,
    {N: a creature it compares it with}). `chunk_of(key)`: the decoded chunk; keys are bafbuild's ('GPL ', n)."""
    import gplir
    reads, names, seen = [False], set(), {}

    def walk(key, start):
        """Can the code return to its caller?"""
        if (key, start) in seen:
            return seen[(key, start)]
        seen[(key, start)] = True                          # a recursive call: taken to return
        ch, todo, done, ret = chunk_of(key), [start], set(), False
        subject = {}
        case = []
        for i in ch.ins:                                   # whose cases an IFCOMPARE is one of
            if i.name == 'COMPARE':
                case.append(i.args[0])
            elif i.name == 'CMPEND' and case:
                case.pop()
            elif i.name == 'IFCOMPARE' and case:
                subject[i.addr] = case[-1]
        while todo:
            a = todo.pop()
            k = ch.index(a)
            if a in done or k is None:
                continue
            done.add(a)
            i = ch.ins[k]; n = i.name; nxt = a + i.size
            reads[0] = reads[0] or reads_actor(i)
            names.update(actor_names(i))
            if n == 'IFCOMPARE' and a in subject:
                names.update(actor_names([('bin', (subject[a], '==', i.args[0]))]))
            if n == 'EXIT_GPL':
                continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                ret = True; continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                todo.append(gplir.addr_of(i.args[0])); continue
            if n in ('IF', 'WHILE', 'ORELSE'):
                t = gplir.addr_of(i.args[0]); ti = ch.index(t)
                todo.append(t + ch.ins[ti].size if n != 'ORELSE' and ti is not None and ch.ins[ti].name == 'ELSE' else t)
            elif n == 'IFCOMPARE':
                todo.append(gplir.addr_of(i.args[1]))
            elif n == 'CALL_LOCAL':
                if not walk(key, gplir.addr_of(i.args[0])):
                    continue
            elif n == 'CALL_GLOBAL' and i.args[1][0] == 'num':
                t = i.args[1][1]
                try:
                    back = walk(('GPL ', t), call_entry(t, gplir.addr_of(i.args[0])))
                except KeyError:                           # no such chunk
                    back = True
                if not back:
                    continue
            elif n == 'MENU' and i.extra:                  # a reply calls its function, then goes on after the menu
                back = [walk(key, f) for f in (gplir.addr_of(e[1]) for e in i.extra['entries']) if f is not None]
                if back and not any(back):
                    continue
            todo.append(nxt)
        seen[(key, start)] = ret
        return ret

    for k, a in ((key, addr), *reversed(stack)):
        if not walk(k, a):
            break
    return reads[0], frozenset(names)


def actor_formula(op, env, text):
    """Is the actor the active party member? DSUN.EXE sets gname[6] per event (yuan-ti dsun-exe-reference,
    "Trigger lists" and CREATE_INLOS_TRIGGER; env['_actor'], task gap-cond-object-identity):
    'owner'    sight and no-orders scripts: the creature that runs them, never the active member;
    'pc'       talk, look, use, pick up, move: the party member who did it;
    'attacker' attack triggers: who attacked. AttackedBy holds only in the tick the handler starts, so a resumed
               unit ('attacked') knows it only when the path tested it before (learn_attacker, `_reg6`)."""
    who, ref = env.get('_actor'), env.get('_reg6')
    if who in ('owner', 'pc'):
        f = ('const', who == 'pc')
    elif who and ref:
        f = ('const', ref == 'Player1')
    elif who == 'attacker':
        f = ('lit', ATTACKED_BY_PC)
    else:
        raise Untranslatable(f'object identity {text}')
    return simplify(('not', f) if op == '!=' else f)


def learn_attacker(e, env, truth):
    """On the branch of an attack handler where condition `e` is `truth`: gname[6] is the party (Player1 stands in)
    or LastAttackerOf (which GemRB sets for an attacker that is no PC)."""
    if env.get('_actor') not in ('attacker', 'attacked') or env.get('_reg6') not in (None, ATTACKER) \
            or env.get('_regid6') is not None:
        return
    e = unwrap(e)
    op, t = actor_test(e), actor_id_test(e)
    if t and t[0] == 'name':
        if (t[1] == '==') == truth:
            set_register(env, 6, f'"{obj_script_name(t[2])}"', t[2])
    elif env.get('_reg6') is None and (op or t):
        set_register(env, 6, 'Player1' if ((op or t[1]) == '==') == truth else ATTACKER)
    elif e[0] == 'bin' and len(e[1]) > 1 and all(o == ('&&' if truth else '||') for o in e[1][1::2]):
        for x in e[1][::2]:
            learn_attacker(x, env, truth)


def field_formula(l, op, r, env, chunk):
    """A comparison on an object field -> formula, else None (not a field comparison) or Untranslatable."""
    if l[0] != 'field' and r[0] == 'field':
        l, op, r = r, _FLIP[op], l
    if l[0] != 'field':
        return None
    item, own = env.get('_usewith_item'), env.get('_owner')
    if (l[1] == ('special', 0x26) and tuple(l[2]) == (F_CHARGES,) and env.get('_reg6') == 'Player1'
            and item is not None and item >= DS2_ITEM_OIDS and own in (None, (item, False))):
        l = (l[0], ('special', 0x27)) + tuple(l[2:])      # a used item's own counter, not its user's (item_use)
    text = gpl_text(('bin', [l, op, r]))
    if actor_test(('bin', [l, op, r])):
        return actor_formula(op, env, text)
    f = actor_id_formula(('bin', [l, op, r]), env, text)
    if f is not None:
        return f
    o, path = field_obj(l[1], env), fpath(l)
    slot = party_slot_ref(l[1], env)
    if slot:
        # gname[8] at a GETPARTY name loop's slot (dlgbuild.names_members): the slot holds a member only if
        # PlayerN exists. Names: PCs are told apart by object (DS1 GPL 26@0x0108: not the active member)
        if path == (PLAYER_NAME_FIELD,) and op in ('==', '!=') and r[0] == 'field' and fpath(r) == path:
            ro = field_obj(r[1], env)
            if ro is not None and ro[0] == 'ref' and ro[1] == slot:
                f = ('const', True)
            elif ro is not None and ro[0] == 'ref' and ro[1] == 'LastTalkedToBy':
                f = ('lit', f'IsGabber({slot})')       # the dialog's PC speaker (Triggers.cpp IsGabber)
            elif ro is not None and ro[0] == 'ref' and re.fullmatch(r'Player\d', ro[1]):
                f = ('const', False)
            else:
                raise Untranslatable(f'name comparison {text}')
            f = ('not', f) if op == '!=' else f
        else:
            f = field_formula(l, op, r, {k: v for k, v in env.items() if k != f'_reg{REG_OTHER}_slot'}, chunk)
            if f is None:
                return None
        return simplify(('and', [('lit', f'Exists({slot})'), f]))
    if l[1] in PC_SPECIAL and (path in ABILITY_STAT or path == F_CLASS_BITS or path in F_RACE):
        c = static(r, env, chunk)
        if isinstance(c, int) and not isinstance(c, bool):
            if path in F_RACE:
                # the party member who set the handler off is known: his race, not anybody's in the party
                acts = l[1] == ('special', 0x26) and env.get('_reg6') == 'Player1'
                return party_race_formula(op, c, (1,) if acts else PARTY_SLOTS)
            if path in ABILITY_STAT:
                return party_ability_formula(ABILITY_STAT[path], op, c)
            if op in ('==', '!=') and c > 0:
                f = party_single_class_formula(c)
                return f if op == '==' else ('not', f)
        u = unwrap(r)
        if path in ABILITY_STAT and op in _CMP and u[0] == 'var' and var_key(u, chunk) not in env:
            # `ability op v`, v a local that only ever holds a few values (STEP_VALUES): one case per value
            vals = STEP_VALUES.get(var_key(u, chunk))
            if vals:
                name = var_name(u[1], u[2], chunk)
                cases = [(('not', ('lit', f'Global("{name}","GLOBAL",{v})')),
                          party_ability_formula(ABILITY_STAT[path], op, v)) for v in sorted(vals)]
                return exclusive_cases(('and', [('or', [g, p]) for g, p in cases]),
                                       ('and', [('or', [g, ('not', p)]) for g, p in cases]))
    if path in F_FACING and l[1] in PC_SPECIAL:
        c = static(r, env, chunk)
        if WALKER_FACING and isinstance(c, int) and not isinstance(c, bool) and op in _CMP:
            hits = {_CMP[op](d, c) for d in WALKER_FACING}
            if len(hits) == 1:
                return ('const', hits.pop())
        if WALKER_FACING and o and o[0] == 'ref' and isinstance(c, int) and not isinstance(c, bool) and op in _CMP:
            return walker_facing_formula(o[1], op, c)
        raise Untranslatable(f'walker facing {text}')
    if path in F_DS2_SCRATCH:
        sv = scratch_var(l, env)
        c = static(r, env, chunk)
        if sv is None or not isinstance(c, int) or isinstance(c, bool):
            raise Untranslatable(f'field comparison {text}')
        n, key = sv
        x = env.get(key)
        if x is OPAQUE:
            raise Untranslatable(f'{gpl_text(l)} holds a value the engine computed')
        if x is STALE:
            raise NeedsCut(gpl_text(l))
        if isinstance(x, int) and not isinstance(x, bool):
            return ('const', _CMP[op](x, c))
        f = scratch_formula(n, x, op, c, 0xFFFF if key[0] == 'f7' else 255)
        if f is None:
            raise Untranslatable(f'field comparison {text}')
        return f
    if path == F_DS1_CHARGES:
        f86 = field86_var(l, env)
        c = static(r, env, chunk)
        if f86 is None or not isinstance(c, int) or isinstance(c, bool):
            raise Untranslatable(f'field comparison {text}')
        n, key, init_c = f86
        x = env.get(key)
        if x is OPAQUE:
            raise Untranslatable(f'{gpl_text(l)} holds a value the engine computed')
        if x is STALE:
            raise NeedsCut(gpl_text(l))
        if isinstance(x, int) and not isinstance(x, bool):
            return ('const', _CMP[op](x, c))
        if init_c > 0:
            op, c = _FLIP[op], init_c - c
        g = lambda trig, v: ('lit', f'{trig}("{n}","GLOBAL",{v})')
        return {'==': g('Global', c), '!=': ('not', g('Global', c)), '>': g('GlobalGT', c), '<': g('GlobalLT', c),
                '>=': ('not', g('GlobalLT', c)), '<=': ('not', g('GlobalGT', c))}[op]
    # Halla's talk selects her via SET_OTHER or a nearby lookup (240@20c3).
    # Surrakina's (254) reads OTHER1 without setting it. Use the speaker there.
    if GAME == 'ds2' and chunk in (240, 254) and l[1] == ('special', 0x20 + REG_OTHER1) \
            and path == ('ds2', 77) and op == '==' and r == ('num', 7):
        speaker = '"DS95"' if chunk == 240 else '"DS10"'
        return ('lit', f'Specifics({speaker},7)')
    if o is None and l[1] == ('special', 0x20 + REG_OTHER1):
        f = other1_formula(l, op, r, env, chunk)
        if f is not None:
            return f
    if o is None:
        raise Untranslatable(f'field of {gpl_text(("field", l[1], []))[:-1]}: {text}')
    obj = o[1] if o[0] == 'ref' else 'Myself'
    if path in (F_HP, ('ds2', 13)) and op in ('<', '>=') and r[0] == 'field' and r[1] == l[1] \
            and fpath(r) in (*F_MAX_HP, ('ds2', 37), ('ds2', 15, 37)) \
            and not (o[0] == 'id' and not o[2]):
        f = ('lit', f'HPPercentLT({obj},100)')        # hurt at all (GPL 117@0x1280 "I will heal quickly enough.")
        return f if op == '<' else ('not', f)
    if op not in ('==', '!=') and path != F_STATUS and path not in F_DS2_ALLEGIANCE:
        raise Untranslatable(f'field comparison {text}')
    neg = op == '!='
    if path == F_ID:
        r = unwrap(r)
        if r[0] == 'call' and r[1].name == 'NAMETONUM' and r[1].args and unwrap(r[1].args[0])[0] == 'name':
            r = unwrap(r[1].args[0])                  # obj.0 == NAMETONUM(name(-131)) (GPL 29@0x05b1)
        rid = env.get(f'_regid{l[1][1] - 0x20}') if l[1][0] == 'special' else None
        if r[0] == 'name' and o[0] == 'ref' and rid is not None:
            f = ('const', rid == r[1])                # a register holding a known object (GPL 47@0x067b)
        elif r[0] == 'name' and l[1] == ('special', 0x26) and env.get('_party_walker'):
            f = ('const', False)                      # a party member in a move box: bafbuild runs the creatures apart
        elif r[0] == 'name':
            f = ('const', o[1] == r[1]) if o[0] == 'id' else ('lit', f'Name("{obj_script_name(r[1])}",{obj})')
        elif r[0] == 'field' and fpath(r) == F_ID and field_obj(r[1], env) == o:
            f = ('const', True)                       # an object compared with itself
        elif r[0] == 'num' and 0 < r[1] < 0x8000:
            f = ('const', False)                      # ids are negative (name(-N)): GPL 3@0x03e5 `.72 != 2` always holds
        else:
            raise Untranslatable(f'object identity {text}')
        return simplify(('not', f) if neg else f)
    if o[0] == 'id' and not o[2]:
        if path in CREATURE_ONLY_FIELDS:
            c = static(r, env, chunk)
            if isinstance(c, int) and not isinstance(c, bool) and op in _CMP:
                return ('const', _CMP[op](0, c))
        # Non-creature item fields (e.g. DS1 .86 charges at item +0x0E) are not creature fields.
        raise Untranslatable(f'field comparison {text}')
    c = static(r, env, chunk)
    if not isinstance(c, int) or isinstance(c, bool):
        raise Untranslatable(f'field comparison {text}')
    if path == F_STATUS:
        f = status_formula(obj, op, c, talking=o[0] == 'ref' and obj in DIALOG_PARTIES and
                           not (obj == 'Myself' and (env.get('_owner') or (0, False))[1]))   # a creature's script
        if f is None:
            raise Untranslatable(f'status test {text}')
        return f
    if path in F_DS2_ALLEGIANCE:
        return ds2_allegiance_formula(obj, op, c, text)
    if path == F_ALLEGIANCE and c in ALLEGIANCE_EA:
        f = ('lit', f'Allegiance({obj},{ALLEGIANCE_EA[c]})')
    elif path in (F_SEX, F_SEX_BARE) and c in (1, 2):
        f = ('lit', f'Gender({obj},{c})')
    elif path in F_MIND:
        f = mind_formula(o, obj, c, text)
    else:
        raise Untranslatable(f'field comparison {text}')
    return ('not', f) if neg else f


# The DS clock, gname[9]: game seconds, +1 every 64 ticks of the 96 Hz timer on the map (1.5 a real second),
# +60 a combat round, PASS_TIME n +60 n (yuan-ti dsun-exe-reference, register 9). GemRB's GameTime runs
# Time.defaultTicksPerSec = 15 ticks a real second, so one DS second is 10 ticks at the same pace.
# Scripts store the time (`v = gname[9] / d + c`) and later compare (`(v + n) > gname[9] / d`). The port
# keeps one GemRB timer per (variable, offset K) a comparison uses (scan_clock): `v + n > now / d` is
# `v * d + n * d > now`, i.e. the timer <v>T<K> (K = n * d DS seconds) set to "stored time + K" has not
# expired. A SET writes every timer of its variable (clock_set). The DS variables are shared scratch
# (gbignum[1] in many scripts), and so are the timers, as in DS.
CLOCK = ('var', 'gname', 9)
CLOCK_TICKS = 10                  # GemRB ticks per DS second
TICKS_PER_SEC = 15                # SetGlobalTimer's unit: seconds of 15 ticks
# A GemRB rest adds 8 IE hours of 300 s (hardcoded: Game::RestParty, Interface Time.hour_sec), 36,000 ticks =
# 1 DS hour; a DS rest adds 8 DS hours (hours rested x 3,600 DS seconds). bafbuild.rest_baf moves the clock
# timers on by the difference after each rest.
IE_REST_TICKS = 8 * 300 * TICKS_PER_SEC
DS_REST_TICKS = 8 * 3600 * CLOCK_TICKS


MORE_VALUES = True                # dialogs: variables whose global holds a value no trigger may ask yet, and constants
                                  # assigned under a test Python computes. Every value known splits paths: a dialog too big
                                  # with them is built without (driver.build_tries; DS2 G1280001)
CLOCK_SCALED = set()              # variables compared with a fraction of the clock: they hold no plain seconds (scan_clock)
CLOCK_ZERO = set()                # variables tested `== 0` / `!= 0`: a SET from the clock marks their global 1 (clock_mark)


def clock_lin(e, env, chunk):
    """Linear form of an arithmetic expression over the clock -> (var or None, var coef, clock coef, const)
    (Fractions), else None. GPL arithmetic runs left to right (static); a division only scales the clock."""
    from fractions import Fraction as Fr
    t = e[0]
    if t == 'num':
        return (None, Fr(0), Fr(0), Fr(e[1]))
    if t == 'var':
        if e[:3] == CLOCK:
            return (None, Fr(0), Fr(1), Fr(0))
        if e[1] == 'gname':
            return None
        v = static(e, env, chunk)
        if isinstance(v, int):
            return (None, Fr(0), Fr(0), Fr(v))
        return (e[:3], Fr(1), Fr(0), Fr(0))
    if t != 'bin':
        return None
    items = e[1]
    acc = clock_lin(items[0], env, chunk)
    for i in range(1, len(items), 2):
        op, rhs = items[i], clock_lin(items[i + 1], env, chunk)
        if acc is None or rhs is None:
            return None
        (va, ka, na, ca), (vb, kb, nb, cb) = acc, rhs
        if op in ('+', '-'):
            s = 1 if op == '+' else -1
            if va is not None and vb is not None and va != vb:
                return None
            acc = (va or vb, ka + s * kb, na + s * nb, ca + s * cb)
        elif op == '*' and (vb is None and nb == 0 or va is None and na == 0):
            f, (v, k, n, c) = (cb, acc) if vb is None and nb == 0 else (ca, rhs)
            acc = (v, k * f, n * f, c * f)
        elif op == '/' and vb is None and nb == 0 and cb and va is None:
            acc = (None, Fr(0), na / cb, ca / cb if na else Fr(int(ca / cb)))
        else:
            return None
    return acc


def clock_offset(l, op, r, env, chunk):
    """Comparison `l op r` of a variable with the clock -> (variable, K DS seconds, op) meaning
    `v * d + K op now` (d: the clock's divisor), else None."""
    if op not in ('>', '<', '>=', '<='):
        return None
    a, b = clock_lin(l, env, chunk), clock_lin(r, env, chunk)
    if a is None or b is None:
        return None
    if a[0] is not None and b[0] is not None and a[0] != b[0]:
        return None
    var, k, n, c = a[0] or b[0], a[1] - b[1], a[2] - b[2], a[3] - b[3]   # k*v + n*now + c op 0
    if var is None or k not in (1, -1) or n == 0 or (k > 0) == (n > 0):
        return None
    if k < 0:
        k, n, c, op = -k, -n, -c, _FLIP[op]
    d = -1 / n                                    # v + c - now / d op 0  ->  v*d + c*d op now
    if d != 1:
        CLOCK_SCALED.add(var_name(var[1], var[2], chunk))
    return var, c * d, op


def clock_timer(name, K):
    """Global of variable `name`'s timer for offset K (DS seconds): GB04T300, GB01TM120."""
    K = round(K)
    return f'{name}T{"M" if K < 0 else ""}{abs(K)}'


def clock_formula(l, op, r, env, chunk):
    """A comparison with the clock -> formula on the variable's timer, or None (not a clock comparison).
    A value the same path stored (env '_clock<key>': its offset from now) folds to a constant."""
    tested = zero_tested(l, op, r)
    if tested is not None and f'_clock{var_key(tested, chunk)}' in env:
        return ('const', op == '!=')                  # just set from the clock, which is never 0
    co = clock_offset(l, op, r, env, chunk)
    if co is None:
        return None
    var, K, op = co
    name = var_name(var[1], var[2], chunk)
    if name is None:
        return None
    off = env.get(f'_clock{var_key(var, chunk)}')
    if off is not None:
        x = off + K                               # v*d + K - now, now being the time of the SET
        return ('const', bool({'>': x > 0, '>=': x >= 0, '<': x < 0, '<=': x <= 0}[op]))
    # unset (0): GlobalTimerNotExpired is false, as DS's `0 + K > now`; `0 < now` is true, so `<` is its negation
    nx = ('lit', f'GlobalTimerNotExpired("{clock_timer(name, K)}","GLOBAL")')
    return nx if op in ('>', '>=') else ('not', nx)


def zero_tested(l, op, r):
    """`v == 0` or `v != 0` -> v, else None."""
    if op in ('==', '!='):
        for x, y in ((unwrap(l), unwrap(r)), (unwrap(r), unwrap(l))):
            if x[0] == 'var' and x[1] != 'gname' and y == ('num', 0):
                return x
    return None


def clock_mark(name):
    """Actions for the global of a variable set from the clock. Its time lives in timers; a script that tests it for
    0 ("is it running?", DS1 GPL 120@0x0a36, DS2 GPL 147@0x0077) reads the global, which gets a 1 for "set"."""
    return [f'SetGlobal("{name}","GLOBAL",1)'] if name in CLOCK_ZERO else []


def clock_set(tgt, val, env, chunk, offsets):
    """SET v = gname[9] / d + c -> SetGlobalTimer actions for every offset K the game compares v with
    (offsets: scan_clock's map), or SetGlobalTimerRandom when the offset is a RAND expression (or var
    holding one), or None when val is not such a time. Marks v in env (clock_formula)."""
    if tgt[0] != 'var':
        return None
    name = var_name(tgt[1], tgt[2], chunk)
    if name is None:
        return None
    vk = var_key(tgt, chunk)
    lin = clock_lin(val, env, chunk)
    if GAME == 'ds1' and (uk := lin and lin[:3] == (unwrap(val)[:3], 1, 0) and var_key(unwrap(val), chunk)) \
            and f'_clockd{uk}' in env:
        # `gbignum[1] = gname[9] + 120; gbignum[4] = gbignum[1]` (GPL 99@0x0484, MAS 15@0x0013): the same time once more
        from fractions import Fraction
        n = 1 / Fraction(env[f'_clockd{uk}'])
        lin = (None, 0, n, n * Fraction(env[f'_clock{uk}']))
    if lin is not None and lin[0] is None and lin[2] > 0:
        off = lin[3] / lin[2]                         # v = now/d + c  ->  v*d = now + c*d
        env[vk] = OPAQUE
        env[f'_clock{vk}'] = off
        env[f'_clockd{vk}'] = 1.0 / lin[2]            # DS seconds per unit of v (for LONG+= on the clock var)
        acts = clock_mark(name)
        for K in sorted(offsets.get(name, ())):
            secs = max(0, round((off + K) * CLOCK_TICKS / TICKS_PER_SEC))   # in the past: expired at once
            acts.append(f'SetGlobalTimer("{clock_timer(name, K)}","GLOBAL",{secs})')
        return acts
    e = unwrap(val)
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in ('+', '-'):
        l, op, r = e[1]
        pairs = ((l, r, 1), (r, l, 1)) if op == '+' else ((l, r, -1),)
        for clk_e, rnd_e, sign in pairs:
            lin = clock_lin(clk_e, env, chunk)
            if lin is not None and lin[0] is None and lin[2] > 0:
                rb = rand_bounds(rnd_e, env, chunk)
                if rb:
                    off, unit = lin[3] / lin[2], 1.0 / lin[2]
                    d0, d1 = sign * rb[0], sign * rb[1]
                    lo, hi = off + min(d0, d1) * unit, off + max(d0, d1) * unit
                    env[vk] = OPAQUE
                    env.pop(f'_clock{vk}', None); env.pop(f'_clockd{vk}', None)
                    acts = clock_mark(name)
                    for K in sorted(offsets.get(name, ())):
                        s_lo = max(0, round((lo + K) * CLOCK_TICKS / TICKS_PER_SEC))
                        s_hi = max(0, round((hi + K) * CLOCK_TICKS / TICKS_PER_SEC))
                        t = clock_timer(name, K)
                        acts.append(f'SetGlobalTimer("{t}","GLOBAL",{s_lo})' if s_lo == s_hi
                                    else f'SetGlobalTimerRandom("{t}","GLOBAL",{s_lo},{s_hi})')
                    return acts
    return None


def clock_zero(name, v, env, vk, offsets):
    """SET v = 0 on a variable the game compares with the clock -> its timers end too: `now > v` holds at once.
    GPL 21@0x0393 (region 43) sends the patrol in now, whatever the clock set at the arrival still had to run."""
    if v != 0 or not offsets or name not in offsets:
        return []
    env.pop(f'_clock{vk}', None); env.pop(f'_clockd{vk}', None)
    return [f'SetGlobal("{clock_timer(name, K)}","GLOBAL",0)' for K in sorted(offsets[name])]


def clock_add(tgt, amt, sign, env, chunk, offsets):
    """LONG+= / -= on a variable just set from gname[9] (env '_clock<vk>', '_clockd<vk>'): update its
    GemRB timers with SetGlobalTimer (constant) or SetGlobalTimerRandom (RAND), else None."""
    if tgt[0] != 'var' or not offsets:
        return None
    name = var_name(tgt[1], tgt[2], chunk)
    vk = var_key(tgt, chunk)
    if not name or f'_clock{vk}' not in env or f'_clockd{vk}' not in env:
        return None
    off, unit = env[f'_clock{vk}'], env[f'_clockd{vk}']
    a = static(amt, env, chunk)
    if isinstance(a, int):
        new_off = off + sign * a * unit
        env[f'_clock{vk}'] = new_off
        return [f'SetGlobalTimer("{clock_timer(name, K)}","GLOBAL",{max(0, round((new_off + K) * CLOCK_TICKS / TICKS_PER_SEC))})'
                for K in sorted(offsets.get(name, ()))]
    rl = rand_linear(amt, env, chunk)
    if rl:
        n, base = rl
        d0, d1 = sign * base, sign * (base + n - 1)
        lo, hi = off + min(d0, d1) * unit, off + max(d0, d1) * unit
        env.pop(f'_clock{vk}', None); env.pop(f'_clockd{vk}', None)
        acts = []
        for K in sorted(offsets.get(name, ())):
            s_lo = max(0, round((lo + K) * CLOCK_TICKS / TICKS_PER_SEC))
            s_hi = max(0, round((hi + K) * CLOCK_TICKS / TICKS_PER_SEC))
            t = clock_timer(name, K)
            acts.append(f'SetGlobalTimer("{t}","GLOBAL",{s_lo})' if s_lo == s_hi
                        else f'SetGlobalTimerRandom("{t}","GLOBAL",{s_lo},{s_hi})')
        return acts
    return None


SEARCH_DAY = 69, 0x1232


def search_day(ins_list):
    """DS2 GPL 69@0x1232: the Sultan does not believe the party's report on Magnolia before it has 'been gone for a day',
    `gname[9] < gbignum[2] + 10 * 60`. DSUN.EXE works it out from left to right, (t + 10) * 60, so in the original he never
    does and the reply that goes on is never offered. Read as meant: ten minutes after he sent them. In place."""
    for i in ins_list:
        if i.addr == SEARCH_DAY[1] and i.name == 'ACCUM':
            i.args = _meant_sum(i.args)


def _meant_sum(x):
    if isinstance(x, tuple) and x[:1] == ('bin',) and len(x[1]) == 5 \
            and x[1][1:] == ('+', ('num', 10), '*', ('num', 60)):
        return ('bin', (x[1][0], '+', ('num', 600)))
    return type(x)(_meant_sum(y) for y in x) if isinstance(x, (list, tuple)) else x


FONT_CHUNK, DAY = 165, 86400


def font_days(ins_list):
    """DS2 GPL 165, the font that heals: gbignum[9] is the day it is full again, compared with a copy of the clock's day
    (lbignum[0]). The tests get the clock itself, which clock_formula knows. `gbignum[9] <= today - 2` (0x008f) can never
    hold, as it stands in the ELSE of `gbignum[9] <= today`; it is read as meant: one drink is back two days before the
    font is full. `gbignum[9] > 0` asks if a day is set at all (zero_tested). In place."""
    var, today = ('var', 'gbignum', 9), ('bin', (CLOCK, '/', ('num', DAY)))
    meant = {0x0060: ('bin', (var, '!=', ('num', 0))), 0x0079: ('bin', (var, '<=', today)),
             0x008F: ('bin', (var, '<=', ('bin', (CLOCK, '/', ('num', DAY), '+', ('num', 2)))))}
    for i in ins_list:
        if i.name == 'ACCUM' and i.addr in meant:
            i.args = [meant[i.addr]]


def scan_clock(gpldata, field_types):
    """{variable name: {K}} of every comparison with the clock in the game (clock_offset; see CLOCK). Fills CLOCK_ZERO."""
    import gplir
    out = {}
    CLOCK_ZERO.clear()

    def walk(x, cid):
        if not isinstance(x, (list, tuple)):
            return
        if x and x[0] == 'bin' and len(x[1]) == 3 and x[1][1] in _FLIP:
            co = clock_offset(x[1][0], x[1][1], x[1][2], {}, cid)
            name = co and var_name(co[0][1], co[0][2], cid)
            if name:
                out.setdefault(name, set()).add(round(co[1]))
            tested = zero_tested(*x[1])
            if tested:
                CLOCK_ZERO.add(var_name(tested[1], tested[2], cid))
        for y in x:
            walk(y, cid)
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            cid = num if tag == 'GPL ' else 1000 + num
            if GAME == 'ds1':
                clock_ages(ins_list)
            elif (tag, num) == ('GPL ', SEARCH_DAY[0]):
                search_day(ins_list)
            elif (tag, num) == ('GPL ', FONT_CHUNK):
                font_days(ins_list)
            for ins in ins_list:
                walk(ins.args, cid)
    return out


def scan_times(gpldata, field_types):
    """Names of the variables that hold a time anywhere in the game: set from the clock (gname[9]), compared with it
    (scan_clock lists only the comparisons whose offset is static: DS1 GPL 206@0x00d9 divides by lnum[4]), or copied
    from or to one. Times live in timers, so copy_set must not copy the global. An engine register other than the
    clock has no name (None) and links nothing: it once made 181 names of DS2 times (task ds2-copy-guard-clock-scan)."""
    import gplir
    times, copies = set(), []

    def names(x, cid):
        if not isinstance(x, (list, tuple)):
            return set()
        if len(x) == 3 and x[0] == 'var':
            return {CLOCK if x[:3] == CLOCK[:3] else var_name(x[1], x[2], cid)}
        return {n for y in x for n in names(y, cid)}

    def compared(x, cid):
        if isinstance(x, (list, tuple)):
            if x and x[0] == 'bin' and len(x[1]) == 3 and x[1][1] in _FLIP:
                yield names(x, cid)
            for y in x:
                yield from compared(y, cid)
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            cid = num if tag == 'GPL ' else 1000 + num
            for ins in ins_list:
                for found in compared(ins.args, cid):
                    if CLOCK in found:
                        times |= found
                if ins.name == 'SET' and unwrap(ins.args[0])[0] == 'var':
                    tgt, val = names(ins.args[0], cid), unwrap(ins.args[1])
                    if CLOCK in names(val, cid):
                        times |= tgt
                    elif val[0] == 'var':
                        copies.append((tgt | names(val, cid)) - {None})
    while any(c & times and not c <= times for c in copies):
        for c in copies:
            if c & times:
                times |= c
    return times - {CLOCK, None}


# Engine routines whose result the translation states as a formula instead of running them: (game, chunk,
# address) -> {variable: ((value, formula), ...)}, the cases being exclusive and complete. DS1 GPL 74@0x0588
# (called by the healers, GPL 12/37/40 before "Will you heal our wounds?") walks the party with GETPARTY and
# stops at the first member below full hp or with a status above Okay: gnum[27] = 1, else 255. DS2 GPL 27@0x0162, the
# same for its healers, is not one: other scripts read its gflag[74], so it runs in the game (onecall's member()).
def _party_hurt():
    return ('or', [('lit', f'HPPercentLT(Player{p},100)') for p in PARTY_SLOTS]
            + [('lit', f'StateCheck(Player{p},{STATE_STUNNED})') for p in PARTY_SLOTS])


# "Which fruit do you toss to the man?" (GPL 304@0x1396) and "Which gem do you trade for the mushroom?" (GPL 286@0x0d02)
# search the party for one id after the other: lflag[20..] = has that one, lflag[19] = has any of `every`.
def _carried(chunk, ids, every):
    has = {o: ('lit', f'PartyHasItem("{item_res(o)}")') for o in every if item_res(o)}
    flags = {19: ('or', list(has.values())), **{20 + n: has.get(o, ('const', False)) for n, o in enumerate(ids)}}
    return {('lflag', n, chunk): ((1, f), (0, ('not', f))) for n, f in flags.items()}


FRUIT = (31940, 31941, 31942, 31950, 31951, 31952, 31960, 31961, 31962, 31970, 31971, 31972, 31973, 31980, 31981, 31990)

KNOWN_ROUTINES = {('ds1', 74, 0x0588): lambda: {('gnum', 27): ((1, _party_hurt()), (255, ('not', _party_hurt())))},
                  ('ds2', 304, 0x1396): lambda: _carried(304, FRUIT, range(31940, 31991)),
                  ('ds2', 286, 0x0d02): lambda: _carried(286, range(951, 959), range(951, 959))}
# ... whose flags say what the party carries. The scripts clear one as its thing is given away: nothing to do then
CARRIED = {('ds2', 304, 0x1396), ('ds2', 286, 0x0d02)}
# ... those that no call runs, but a menu's answer: where the walk goes on
KNOWN_STRETCHES = {('ds2', 286, 0x0d02): 0x0db3}

# Engine routines the port runs as nothing: the callee is not walked and every variable keeps its static value.
# None now: DS1 GPL 74@0x016a, the cull loop, was one (task gap-cull-count-gnum62) until task
# ds1-cull-loop-runtime translated it (actions.cull_routine).
NOOP_ROUTINES = set()


# Global calls whose walk starts later in the callee: (game, chunk, address) -> the address walked instead.
# DS1 GPL 98@0x0001 is the region-entry random encounter: `IF RAND(99) < gnum[77]` picks monsters from a
# per-region table, counts and spawn cells with RANDs and CLONEs NUMTONAME(lnum[1]) in a retry WHILE. Forked
# statically it never reaches a CLONE (the monster is a runtime value), yet grew the region BAFs 6.7 -> 10.2 MB,
# spread the MAS inits over ~1,000 more ticks of resume units and set gflag[189] (monsters about) with none
# made (task ds1-region-random-encounters). Only its tail runs (0x0280: gnum[77], gflag[394], gflag[395] = 0);
# at the tail the walk leaves the chance in DS_ENCP and the area blocks of encounters.py roll and spawn at
# runtime ([ds1-encounter-runtime-form](/tasks/ds1-encounter-runtime-form.md)).
CALL_ENTRY = {('ds1', 98, 0x0001): 0x0280}


def call_entry(tchunk, addr):
    """Where the walk of CALL_GLOBAL(@addr, tchunk) starts (CALL_ENTRY), normally addr."""
    return CALL_ENTRY.get((GAME, tchunk, addr), addr)


def known_routine(tchunk, addr, env):
    """CALL_GLOBAL(@addr, tchunk) of a KNOWN_ROUTINES entry: the callee is not run; each variable it sets becomes
    OPAQUE (never written as an IE global) with its value cases under env['_cases<key>'] (cases_formula).
    A NOOP_ROUTINES call is skipped with env unchanged. -> True when handled."""
    rid = (GAME, tchunk, addr)
    if rid in NOOP_ROUTINES:
        return True
    if rid not in KNOWN_ROUTINES:
        return False
    for key in KNOWN_ROUTINES[rid]():
        forget(env, key)
        forget_copies(env, key)
        env[key] = OPAQUE
        env[f'_cases{key}'] = rid                 # hashable (envs are keys); cases_formula rebuilds the cases
    return True


MAX_SUM_FLAGS = 8


def _sum_flags(e, env, chunk):
    """The global flags a sum adds up, as ('var', kind, idx) refs: gflags, and variables set to such a sum before
    (flag_sum_set); None when anything else is in it. A menu's lflags are left out: a page that knows them is
    built per value, and one that does not would be split further."""
    out = []
    e = unwrap(e)
    terms = e[1][::2] if e[0] == 'bin' and all(op == '+' for op in e[1][1::2]) else (e,)
    for x in map(unwrap, terms):
        if x[0] == 'var' and x[1] == 'gflag':
            out.append(tuple(x[:3]))
        elif x[0] == 'var' and x[1] != 'gname' and env.get(var_key(x, chunk)) is OPAQUE \
                and (env.get(f'_cases{var_key(x, chunk)}') or ())[:1] == ('flagsum',):
            out += [f for f, _ in env[f'_cases{var_key(x, chunk)}'][1]]
        elif x[0] == 'bin' and len(terms) > 1:
            sub = _sum_flags(x, env, chunk)
            if sub is None:
                return None
            out += sub
        else:
            return None
    return out


def flag_sum_set(tgt, val, env, chunk):
    """`v = flag + flag + ...` (GPL 82@0x0f1b counts the active obelisks: lnum[0], lnum[1], then their sum in
    lnum[2]) -> the actions that add it up in v's global (PRINT_NUMBER shows it), or None. v becomes
    OPAQUE with the flags as its value cases: a test of it is a test of them (flag_sum_formula)."""
    name = var_name(tgt[1], tgt[2], chunk)
    if not name or unwrap(val)[0] != 'bin':
        return None
    flags = _sum_flags(val, env, chunk)
    if flags is None or not 2 <= len(flags) <= MAX_SUM_FLAGS or len(set(flags)) != len(flags):
        return None
    vals = [env.get(var_key(f, chunk)) for f in flags]
    names = [var_name(f[1], f[2], chunk) for f in flags]
    if not all(names) or any(v is OPAQUE or v is STALE or not (v is None or isinstance(v, int)) for v in vals):
        return None
    env[var_key(tgt, chunk)] = OPAQUE
    env[f'_cases{var_key(tgt, chunk)}'] = ('flagsum', tuple(zip(flags, vals)))
    if GAME == 'ds2':
        env[f'_sum{var_key(tgt, chunk)}'] = True       # its global holds the sum (flag_sum_actions, scratch fields)
    return [f'SetGlobal("{name}","GLOBAL",0)'] + [f'AddGlobals("{name}","{n}")' for n in names]


def flag_sum_formula(flags, op, c, env, chunk):
    """`sum of the flags op c`; each flag is 0 or 1. `at least k of n` is an AND of ORs over n-k+1 flags."""
    for f, v in flags:                            # written after the sum was taken: the flag no longer tells
        now = env.get(var_key(f, chunk))
        if now is not None and now is not v and now != v:
            raise Untranslatable(f'a sum of flags with {gpl_text(f)} changed since')
    n = len(flags)
    lits = [formula(f, env, chunk) for f, _ in flags]
    ge = {k: ('and', [('or', list(s)) if len(s) > 1 else s[0] for s in itertools.combinations(lits, n - k + 1)])
          for k in range(1, n + 1)}
    ge[0], ge[n + 1] = ('const', True), ('const', False)
    hits = [k for k in range(n + 1) if _CMP[op](k, c)]
    runs = [k for k in hits if k - 1 not in hits]             # each run of values: >= its first, not >= its end
    return simplify(('or', [('const', False)] + [
        ('and', [ge[k], ('not', ge[next(x for x in range(k, n + 2) if x not in hits)])]) for k in runs]))


def frozen(f):
    """A formula as a hashable value for an environment (thawed: back)."""
    return tuple(map(frozen, f)) if isinstance(f, (tuple, list)) else f


def thawed(f):
    if f[0] in ('and', 'or'):
        return (f[0], [thawed(x) for x in f[1]])
    return ('not', thawed(f[1])) if f[0] == 'not' else f


_GLOBAL_LIT = re.compile(r'(?:Global|GlobalGT|GlobalLT|BitCheck)\("(\w+)","GLOBAL",\d+\)$')


def formula_globals(f):
    """The variables a formula tests, None when it tests anything but them and the party's items."""
    if f[0] == 'const':
        return set()
    if f[0] == 'lit':
        m = _GLOBAL_LIT.match(f[1])
        return {m[1]} if m else set() if re.fullmatch(r'PartyHasItem\("\w+"\)', f[1]) else None
    out = set()
    for x in f[1] if f[0] in ('and', 'or') else (f[1],):
        names = formula_globals(x)
        if names is None:
            return None
        out |= names
    return out


def marked_flag_formula(e, env, chunk):
    """`flag`, `flag == c`, `flag != c` on a flag that a collapsed IF of a dialog sets (dlgbuild.flag_cases) -> the test
    of that IF while the flag's global holds its mark, else the flag itself; None for other tests."""
    e = unwrap(e)
    v, op, c = (e, '!=', 0) if e[0] == 'var' else (unwrap(e[1][0]), *e[1][1:]) if e[0] == 'bin' and len(e[1]) == 3 \
        else (None, None, None)
    if not v or v[0] != 'var' or v[1] != 'lflag' or f'_mark{var_key(v, chunk)}' not in env:
        return None
    key = var_key(v, chunk)
    now, c = env.get(key), c if e is v else static(c, env, chunk)
    if op not in ('==', '!=') or c not in (0, 1) or now not in (None, OPAQUE):
        return None
    mark, cases = env[f'_mark{key}']
    hits = [thawed(f) for val, f in cases if val]
    f = simplify(('or', hits)) if hits else ('const', False)
    if now is None:
        g = lambda n: ('lit', f'Global("{var_name(*key)}","GLOBAL",{n})')
        f = simplify(('or', [g(1), ('and', [g(mark), f])]))
    return f if (op == '!=') == (c == 0) else simplify(('not', f))


def cases_formula(e, env, chunk):
    """`v op c` or bare `v` (c static) on a variable with value cases (known_routine) -> formula, else None."""
    e = unwrap(e)
    if e[0] == 'var':
        v, op, c = e, '!=', 0
    elif e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP:
        v, op, r = unwrap(e[1][0]), e[1][1], unwrap(e[1][2])
        if v[0] != 'var' and r[0] == 'var':
            v, op, r = r, _FLIP[op], v
        c = static(r, env, chunk)
        if v[0] != 'var' or not isinstance(c, int) or isinstance(c, bool):
            return None
    else:
        return None
    key = var_key(v, chunk)
    rid = env.get(f'_cases{key}') if v[1] != 'gname' else None
    if rid is None or env.get(key, OPAQUE) is not OPAQUE:    # absent: dropped by dlgbuild.widen
        return None
    if rid[0] == 'flagsum':
        return flag_sum_formula(rid[1], op, c, env, chunk) if op in _CMP else None
    if rid[0] == 'cond':                          # assigned under a condition by this transition (condstore)
        from translate import condstore
        return condstore.cases_test(rid, op, c) if op in _CMP else None
    if rid[0] == 'cull':
        # a cull count (actions.cull_routine): > 0 when a culled object was here before the block's actions ran;
        # its exact size is not known (how many copies), so only comparisons with 0. In a dialog the objects are
        # taken as present: the test's fork at the end of every path of G1200001 (GPL 114@0x0a76 after GPL 125)
        # grew it 177 -> 455 MB of .d and GemRB hung loading the 360 MB .dlg. dlgbuild.cull_gate takes the usual
        # IF on it first (the standing copies run its body, actions.cull_overrides); this is what is left.
        if c != 0 or op not in _CMP:
            return None
        script = '_owner' in env or '_geom' in env
        here = ('or', [here_formula(w) for w in rid[1:]]) if script else ('const', True)
        return {'!=': here, '>': here, '==': ('not', here), '<=': ('not', here),
                '>=': ('const', True), '<': ('const', False)}[op]
    cases = KNOWN_ROUTINES[rid]()[key]
    hits = [f for val, f in cases if _CMP[op](val, c)]
    if len(hits) == len(cases):
        return ('const', True)
    return ('or', hits) if hits else ('const', False)


# A count of set flags kept in a local: `lnum[1] = lflag[1] + .. + lflag[3]; lnum[1] += lflag[7] + ..;
# ACCUM <= lnum[1] == 0` (DS1 GPL 70@0x0310: every menu entry used up, the talk ends). No action stores a sum a
# trigger of the same page could read, so the test reads the flags themselves: flag_sums rewrites the chunk once,
# when it is decoded, and flag_count_formula translates the comparison (tasks gap-local-flag-sum, ds2-flag-sums).
FLAG_COUNT_MAX = 4              # flags of unknown value a count other than "none set" is spelled out for
FLAG_COUNT_CLAUSES = 12         # ... and the ORs / ANDs a threshold (`< 2`, `> 1`) over more flags may take
# Tests of such a local further on, the flags unchanged since the sum: game -> (chunk, address of the ACCUM). DS1
# GPL 15's hook question (menu 0x0ce5, offered through the sum) runs no code that writes lflag[14] or lflag[5].
# DS2 GPL 50 sums in a routine (0x058b) and tests after the call; GPL 67 tests the same sum twice.
FLAG_SUM_LATER = {'ds1': {(15, 0x129a)}, 'ds2': {(50, 0x0553), (67, 0x0cdd)}}
_ADDS = ('BYTE+=', 'WORD+=', 'LONG+=')


def _flag_terms(e):
    """`flag + flag + ..` (lflag / gflag, two or more) -> its variables, else None."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) < 3 or any(o != '+' for o in e[1][1::2]):
        return None
    out = [unwrap(x) for x in e[1][::2]]
    return out if all(x[0] == 'var' and x[1] in ('lflag', 'gflag') for x in out) else None


def _subst_var(e, v, new):
    """`e` with every read of the variable `v` replaced by the expression `new`."""
    if not isinstance(e, tuple):
        return e
    return new if e == v else tuple(_subst_var(x, v, new) for x in e)


# The archery target 1314 (DS1 GPL 178, task ds1-archery-target-contest). A second after the shot its no-orders handler
# opens the dialog at 0x04ec: d = RANGE(active member, target); d < 5 is the bull's eye, else skill = dexterity - d/2
# (2 when d > dexterity), margin = skill - RAND(20): a hit above 0. No trigger tests that sum, and a dialog's pages must
# all read one roll. So the target's script measures d and the dexterity (shot_measure: instant blocks above the
# handler, last match wins), the block that opens the dialog adds up lnum[0] and lnum[6] (SHOT_ACTIONS), and the dialog
# only tests those two (shot_contest).
SHOT_TARGET, SHOT_CHUNK, SHOT_DIALOG = 1314, 178, 0x04ec
# DS's shot is over with its turn, and REQUEST 15 (0x0447) takes the pointer back to walking. A GemRB Attack order goes on
# until the target is dead: Player1 would never be idle for the dialog, and each arrow would start the contest again.
SHOT_STOP = 0x0447
# The shot's distance is scaled: a bow shoots from GemRB's sight at most (missilerange.REACH = 26 units of 16 px, 9 cells
# from centre to centre), and the prize asks for d = 14. So that reach counts as DS's Bow range, 17, and shorter shots in proportion.
# Range(n) counts from centre to centre and holds up to n + 1; weapon range counts from edge to edge, so the farthest
# shots come from 27 to 30 units off by Range: SHOT_BODIES more for d = 17 and up.
SHOT_BODIES = 3
SHOT_BOW = 17
SHOT_FAR = 26             # DS cells: beyond any dexterity (IE's maximum is 25), so all of them shoot with skill 2
SHOT_ACTIONS = ['AddGlobals("L178N00","SHOT_RANGE")', 'AddGlobals("L178N06","SHOT_SKILL")',
                'GlobalSubGlobal("L178N06","GLOBAL","SHOT_HALF","GLOBAL")',
                'GlobalSubGlobal("L178N06","GLOBAL","SHOT_ROLL","GLOBAL")', 'SetGlobal("SHOT_ROLL","GLOBAL",0)']


def shot_measure(guard):
    """The blocks that measure a shot for SHOT_ACTIONS. SHOT_ROLL = RAND(20) + 1, so that 0 means "not rolled yet" (a
    scenario sets it before the shot), and SHOT_SKILL is 1 more than skill + d/2 to make up for it."""
    def block(tests, acts):
        return '\n'.join(['IF', *('  ' + t for t in [*guard, *tests]), 'THEN', '  RESPONSE #100',
                          *('    ' + a for a in acts), '    Continue()', 'END', ''])
    put = lambda **kw: [f'SetGlobal("SHOT_{k.upper()}","GLOBAL",{v})' for k, v in kw.items()]
    out = [block(['Global("SHOT_ROLL","GLOBAL",0)'], ['SetGlobalRandom("SHOT_ROLL","GLOBAL",1,21)'])]
    out += [block([f'Range(Player1,{d * REACH // SHOT_BOW + (SHOT_BODIES if d >= SHOT_BOW else 0)})'] if d < SHOT_FAR else [], put(range=d, half=d // 2, skill=2 + d // 2 + 1))
            for d in range(SHOT_FAR, -1, -1)]
    out += [block([f'CheckStatGT(Player1,{x - 1},{ABILITY_STAT[(24,)]})', f'GlobalLT("SHOT_RANGE","GLOBAL",{x + 1})'],
                  put(skill=x + 1)) for x in range(3, SHOT_FAR)]
    return '// the shot at the archery target: range, dexterity, roll (core.shot_measure)\n' + '\n'.join(out)


def shot_contest(ch):
    """Rewrite GPL 178's contest to read what the script computed (above). The attack handler's lnum[0] (0x03ca) is a
    distance tested once: the test measures it."""
    at = {x.addr: i for i, x in enumerate(ch.ins)}
    num, d = lambda n: ('num', n), ('var', 'lnum', 0)

    def put(addr, name, args):
        ch.ins[at[addr]] = _instr_like(ch.ins[at[addr]], name, args)
    first = ch.ins[at[0x041a]]
    put(0x041a, 'ACCUM', [_subst_var(tuple(first.args), d, ch.ins[at[0x03ca]].args[1])[0]])
    put(0x0555, 'ACCUM', [('bin', (num(1), '==', num(1)))])          # both branches only set lnum[5]
    put(0x0581, 'ACCUM', [('bin', (('var', 'lnum', 6), '>', num(0)))])     # lnum[4] < lnum[5]
    for addr in (0x03ca, 0x04f4, 0x0561, 0x0569, 0x057a, 0x05c4):
        put(addr, 'SOURCE_TRACE', [])


TRACK_CHUNK = 210


def track_roll(ch):
    """DS1 GPL 210, the ranger who reads the tracks around region 8's bodies, as the writers meant it (user, 2026-12-25;
    ref/opends ds1-patch/fixes/004-tracking-chain.md). The original looks for the ranger's bit in class codes, so his
    level never counts, and `lnum[4] < RAND(20)` succeeds the easier the lower his Wisdom is. Here lnum[4] starts as the
    Wisdom of the party's best ranger plus 1 above level 2, 5 and 8 (DSExpr.Track), and the roll must not beat it."""
    at = {x.addr: i for i, x in enumerate(ch.ins)}
    score, roll = ('var', 'lnum', 4), ('var', 'lnum', 6)           # nothing else uses lnum[6]
    first = _instr_like(ch.ins[at[0x060c]], 'SET', [score, ('track',)])
    first.size = 0x06b1 - 0x060c                                   # past the class and level tests
    ch.ins[at[0x060c]] = first
    award, shown = ch.ins[at[0x06df]], ch.ins[at[0x06f1]]          # the number shown first: the award waits
    ch.ins[at[0x06df]], ch.ins[at[0x06f1]] = (_instr_like(a, b.name, b.args) for a, b in ((award, shown), (shown, award)))
    test = ch.ins[at[0x06cc]]
    die = gplir.Instr(test.addr, test.op, 'SET', [roll, ('call', gplir.Instr(test.addr, test.op, 'RAND', [('num', 20)]))])
    ask = gplir.Instr(test.addr + 1, test.op, 'ACCUM', [('bin', (score, '>=', roll))])
    die.size, ask.size = 1, test.size - 1
    ch.ins[at[0x06cc]:at[0x06cc] + 1] = [die, ask]
    ch.at = {x.addr: i for i, x in enumerate(ch.ins)}


def charge_tests(ins):
    """`lnum[1] = obj.86; IF lnum[1] > 0` (DS1 GPL 164@0x0295, the gems in a lava dome): the test asks the object
    itself, so a dialog knows it before it opens."""
    for k, (a, b) in enumerate(zip(ins, ins[1:])):
        if a.name == 'SET' and b.name == 'ACCUM' and a.args[0][:2] == ('var', 'lnum') \
                and (f := unwrap(a.args[1]))[0] == 'field' and fpath(f) == F_DS1_CHARGES:
            ins[k + 1] = _instr_like(b, 'ACCUM', [_subst_var(tuple(b.args), a.args[0], f)[0]])


def clock_ages(ins):
    """Rewrite a local that holds how long ago something was, `lbignum[0] = gname[9] - gbignum[4]` (DS1 GPL
    149@0x0196), in the list `ins`: its tests get the difference itself, which clock_formula knows, and the SET becomes
    a no-op when nothing else reads it."""
    read = lambda i, v: repr(v) in repr((i.args[1:] if i.name == 'SET' else i.args, i.extra))
    for k, first in enumerate(ins):
        if first.name != 'SET' or first.args[0][:2] != ('var', 'lbignum'):
            continue
        v, age = first.args[0], unwrap(first.args[1])
        if age[0] != 'bin' or len(age[1]) != 3 or age[1][:2] != (CLOCK, '-') or age[1][2][:2] != ('var', 'gbignum'):
            continue
        uses = [i for i, x in enumerate(ins) if i != k and read(x, v)]
        stop = next((i for i in range(k + 1, len(ins)) if ins[i].name in ('EXIT_GPL', 'LOCAL_RET', 'END_FUNCTION')
                     or ins[i].args and ins[i].args[0] in (v, age[1][2])), len(ins))
        if not uses or any(not k < i < stop or ins[i].name != 'ACCUM' for i in uses):
            continue
        for i in uses:
            ins[i] = _instr_like(ins[i], 'ACCUM', [_subst_var(tuple(ins[i].args), v, age)[0]])
        ins[k] = _instr_like(first, 'SOURCE_TRACE', [])


def flag_sums(ch):
    """Rewrite `ch` (a decoded chunk) where a local holds a sum of flags tested right after it: the tests get the
    sum in place of the local, and the assignments become no-ops when nothing else reads it. A sum that starts a
    loop's counter (DS2 GPL 109@0x067a: `lnum[1] = 15 flags; while lnum[1] < 5 { ..; lnum[1]++ }`) keeps its
    variable: one SET of the whole sum, which flag_sum_store adds up at run time. -> ch"""
    if ch.tag != 'GPL ':
        return ch
    if GAME == 'ds1':
        clock_ages(ch.ins)
        charge_tests(ch.ins)
        if ch.num == SHOT_CHUNK:
            shot_contest(ch)
        if ch.num == TRACK_CHUNK:
            track_roll(ch)
    else:
        from translate import loops
        loops.pack_ifs(ch)
        loops.same_object(ch)
        loops.all_money(ch)
        loops.known_cells(ch)
        loops.alcove(ch)
        loops.gift_limit(ch)
        if ch.num == SEARCH_DAY[0]:
            search_day(ch.ins)
        if ch.num == FONT_CHUNK:
            font_days(ch.ins)
    later = FLAG_SUM_LATER.get(GAME, ())
    for k, first in enumerate(ch.ins):
        if first.name != 'SET' or first.args[0][:2] != ('var', 'lnum') or not (terms := _flag_terms(first.args[1])):
            continue
        v, j = first.args[0], k + 1
        while ch.ins[j].name in _ADDS and ch.ins[j].args[0] == v and (more := _flag_terms(ch.ins[j].args[1])):
            terms, j = terms + more, j + 1
        read = lambda i: repr(v) in repr((i.args[1:] if i.name == 'SET' else i.args, i.extra))
        total = ('bin', (('bin', tuple(y for t in terms for y in ('+', t))[1:]),))
        tests = [i for i, x in enumerate(ch.ins) if (ch.num, x.addr) in later and read(x)]
        if ch.ins[j].name == 'ACCUM' and read(ch.ins[j]) and ch.ins[j + 1].name != 'WHILE':
            tests.insert(0, j)
        if GAME == 'ds2' and j > k + 1 and any(read(x) for i, x in enumerate(ch.ins) if not k <= i < j and i not in tests):
            ch.ins[k] = _instr_like(first, 'SET', [v, total])
            for i in range(k + 1, j):
                ch.ins[i] = _instr_like(ch.ins[i], 'SOURCE_TRACE', [])
        for i in tests:
            ch.ins[i] = _instr_like(ch.ins[i], 'ACCUM', [_subst_var(tuple(ch.ins[i].args), v, total)[0]])
        if not any(read(x) for i, x in enumerate(ch.ins) if not k <= i < j):
            for i in range(k, j):
                ch.ins[i] = _instr_like(ch.ins[i], 'SOURCE_TRACE', [])
    return ch


def _instr_like(ins, name, args):
    """An instruction at the place of `ins` (its address and size)."""
    new = gplir.Instr(ins.addr, ins.op, name, args)
    new.size = ins.size
    return new


def flag_count_formula(terms, op, c, env, chunk):
    """`(flag + flag + ..) op c`, flags being 0 or 1 -> formula over the flags not known here, else None."""
    known = [static(t, env, chunk) for t in terms]
    base = sum(bool(x) for x in known if x is not UNKNOWN)
    hit = [_CMP[op](base + n, c) for n in range(known.count(UNKNOWN) + 1)]
    if len(set(hit)) == 1:          # the known ones settle it (GPL 186@0x0194: 2 set, `< 2`), whatever the rest hold
        return ('const', hit[0])
    left = [formula(t, env, chunk) for t, x in zip(terms, known) if x is UNKNOWN]
    if len(left) > FLAG_COUNT_MAX:
        return _threshold(left, hit)
    hits = []
    for bits in range(1 << len(left)):
        if _CMP[op](base + bin(bits).count('1'), c):
            hits.append(('and', [f if bits >> i & 1 else ('not', f) for i, f in enumerate(left)]))
    return simplify(('or', hits))


def _threshold(lits, hit):
    """The formula "hit[number of true lits]" when hit (not constant) changes once (at least / at most k of them) and the ORs or
    ANDs that spell it out are few (FLAG_COUNT_CLAUSES), else None."""
    n = len(lits)
    k = hit.index(not hit[0])
    if len(set(hit[k:])) != 1:
        return None
    if hit[0]:                                    # fewer than k are true: at least n-k+1 are false
        lits, k = [('not', f) for f in lits], n - k + 1
    for size, inner, outer in ((n - k + 1, 'or', 'and'), (k, 'and', 'or')):
        groups = list(itertools.islice(itertools.combinations(lits, size), FLAG_COUNT_CLAUSES + 1))
        if len(groups) <= FLAG_COUNT_CLAUSES:
            return simplify((outer, [(inner, list(g)) if size > 1 else g[0] for g in groups]))
    return None


def flag_sum_store(tgt, val, env, chunk):
    """`lnum = flag + flag + ...` (lflags too, any number) -> the actions that add it up in the local's global, for
    the script that runs the loop it counts (flag_sums), or None. No test here may use it: it stays OPAQUE."""
    terms = _flag_terms(val) if GAME == 'ds2' and tgt[1] == 'lnum' else None
    if not terms:
        return None
    if any(env.get(var_key(t, chunk)) in (OPAQUE, STALE) for t in terms):
        return None
    known = [static(t, env, chunk) for t in terms]
    name = var_name(tgt[1], tgt[2], chunk)
    env[var_key(tgt, chunk)] = OPAQUE
    return [f'SetGlobal("{name}","GLOBAL",{sum(bool(x) for x in known if x is not UNKNOWN)})'] + [
        f'AddGlobals("{name}","{var_name(t[1], t[2], chunk)}")' for t, x in zip(terms, known) if x is UNKNOWN]


# Engine calls whose result a script may keep in a variable and test later: `lnum[0] = RANGE(gname[5],
# name(-10))`, then `(gflag[449] == 1) || (lnum[0] == 999)` (DS1 GPL 116@0x0163). The test is translated as
# the same comparison on the call itself (its IE trigger, read when the condition runs). Only calls whose
# arguments the handler cannot change in between: constants, names and the handler's own objects
# (gname[5] party member, gname[6]/[7] the trigger's objects); not gname[8] (OTHER), which the call itself
# rewrites, nor NUMTONAME(v) of a v not known here. A known one is its object already (known_objects).
# Task gap-cond-engine-lnum.
# GET_STATUS(name(-n)) too (DS1 GPL 7@0x247b, 216@0x0072: `lnum = GET_STATUS(..)`, then `lnum > 2`).
CALL_VARS = ('RANGE', 'READORDERS', 'GET_STATUS')
_CALL_VAR_GNAMES = (5, 6, 7)


def _stable_arg(a):
    a = unwrap(a)
    if a[0] in ('num', 'name', 'str'):
        return True
    if a[0] == 'var':
        return a[1] == 'gname' and a[2] in _CALL_VAR_GNAMES
    return False


# DS2's loops over the slaver camp's creatures (GPL 27@0x0006, 162@0x0065/0x0683/0x06fe, 183@0x026d): `gnum[34]` runs
# from one object id to `gnum[35]`, RANGE(gname[5], NUMTONAME(gnum[34])) asks for that object. Every caller sets both
# to constants just before the loop, so a cut carries them (bafbuild.loop_counter): each pass is a resume point that
# knows its object, and loops of two scripts that run at once don't move each other's counter. Task
# ds2-gn034-loops-in-handlers.
OBJECT_COUNTER, OBJECT_LAST = ('var', 'gnum', 34), ('var', 'gnum', 35)
OBJECT_PASS = ', a pass of an object loop'   # marks its resume points in the BAF: instances.pass_copies


def object_number(var, v):
    """`v` (NAMETONUM(name(-164)): ('name', 164)) put into OBJECT_COUNTER or OBJECT_LAST: its number, to count from."""
    return name_value(v) if GAME == 'ds2' and var in (OBJECT_COUNTER, OBJECT_LAST) and name_value(v) is not None else v


def object_counter(env):
    """{variable key: value} of OBJECT_COUNTER and OBJECT_LAST where this path knows both, else {}."""
    if GAME != 'ds2':
        return {}
    held = {k: object_number(v, env.get(k)) for v in (OBJECT_COUNTER, OBJECT_LAST) for k in (var_key(v, None),)}
    return held if all(type(v) is int for v in held.values()) else {}


def range_object_vars(val):
    """The v of every NUMTONAME(v) argument of val = RANGE(..), else []."""
    u = unwrap(val)
    if u[0] != 'call' or u[1].name != 'RANGE':
        return []
    xs = [unwrap(a) for a in u[1].args]
    return [unwrap(x[1].args[0]) for x in xs if x[0] == 'call' and x[1].name == 'NUMTONAME' and x[1].args]


def object_operands(x):
    """The expressions in instruction or expression `x` that say which object it works on, how often and where: a
    CLONE's object, count and cell, the v of NUMTONAME(v) and of GETPARTY(v)."""
    if hasattr(x, 'args'):
        own = list(x.args[:4]) if x.name == 'CLONE' else \
            list(x.args[:1]) if x.name in ('NUMTONAME', 'GETPARTY') else []
        return own + [y for a in x.args for y in object_operands(a)]
    if isinstance(x, (list, tuple)):
        return [y for p in x for y in object_operands(p)]
    return []


def numtoname_cmp(l, op, r):
    """NUMTONAME(v) == name(-n), an object's id in a variable (GPL 99@0x054d) -> the test v == n, else None."""
    l, r = unwrap(l), unwrap(r)
    if l[0] == 'name':
        l, r = r, l
    if op in ('==', '!=') and r[0] == 'name' and isinstance(r[1], int) and r[1] > 0 \
            and l[0] == 'call' and l[1].name == 'NUMTONAME' and unwrap(l[1].args[0])[0] == 'var':
        return ('bin', (unwrap(l[1].args[0]), op, ('num', r[1])))
    return None


def known_objects(val, env, chunk):
    """val = RANGE(a, NUMTONAME(v)) with v known on this path -> the RANGE of the object v holds now (a later
    write to v can't change it), else val. The GPL 74@0x05ff/0x0634 door routines (gnum[59]), the wheels of
    GPL 124@0x0fef (lnum[6]) and GPL 119@0x1007 (lnum[0]) get their object in a variable set just before the
    call. Task gap-cond-lnum-range-global-obj."""
    if not range_object_vars(val):
        u = unwrap(val)
        if u[0] == 'call' and u[1].name == 'READORDERS' and unwrap(u[1].args[0])[:2] == ('var', 'gname') \
                and (oid := obj_id(u[1].args[0], env, chunk)) is not None:
            # READORDERS(gname[8]) after RANGE(gname[5], name(-4)): of that object, also once the register has moved on
            # (GPL 100@0x02d5)
            new = gplir.Instr(u[1].addr, u[1].op, u[1].name, [('name', oid)], u[1].extra)
            new.size = u[1].size
            return ('call', new)
        return val
    ins, args = unwrap(val)[1], []
    for a in ins.args:
        x = unwrap(a)
        v = static(x, env, chunk) if x[0] == 'call' and x[1].name == 'NUMTONAME' else None
        args.append(a if name_value(v) is None else v)
    if args == list(ins.args):
        return val
    new = gplir.Instr(ins.addr, ins.op, ins.name, args, ins.extra)
    new.size = ins.size
    return ('call', new)


def call_var_set(tgt, val, env, chunk):
    """SET tgt = val: remember a CALL_VARS call (env['_callv<key>']) for call_var_formula; any other value
    forgets it. Call it on every SET of a variable, before the value is stored."""
    if tgt[0] != 'var':
        return
    key = var_key(tgt, chunk)
    forget(env, key)
    env.pop(f'_copyu{key}', None)
    env.pop(f'_save{key}', None)
    env.pop(f'_count{key}', None)
    env.pop(f'_counted{key}', None)
    env.pop(f'_lin{key}', None)
    forget_copies(env, key)
    if f'_srch{key}' in env and not isinstance(static(val, env, chunk), int):
        env.pop(f'_srch{key}')                   # a constant keeps it: other paths' global still means it
    u = unwrap(val)
    if f'_sum{key}' in env and not (u[0] == 'bin' and len(u[1]) == 3 and u[1][1] in BIT_MODES
                                    and unwrap(u[1][0]) == tgt and isinstance(static(u[1][2], env, chunk), int)):
        env.pop(f'_sum{key}')                    # `v = v | k` (BitGlobal) keeps what v's global holds
    if tgt[1] == 'gname' or u[0] != 'call' or u[1].name not in CALL_VARS:
        return
    if all(_stable_arg(a) for a in u[1].args):
        env[f'_callv{key}'] = u
    elif u[1].name == 'RANGE' and (_is_copy_walk(u[1], env, chunk) or
                                   unwrap(u[1].args[0])[:3] == ('var', 'gname', REG_OTHER)
                                   and unwrap(u[1].args[1])[0] == 'name' and not env.get(f'_reg{REG_OTHER}')):
        # GPL 203@0x01ad `lnum[0] = RANGE(gname[8], name(-147))`, then `lnum[0] < 35`: the call makes the next
        # copy "other", so keep it by name. A dialog call starts at the loop, where gname[8] is not known: the
        # dialog's RANGE(gname[5], name(-147)) set it to the first copy. Task gap-cond-lnum-range-global-obj.
        import gplir
        i, x = u[1], unwrap(u[1].args[1])
        new = gplir.Instr(i.addr, i.op, i.name, [x, x], i.extra)
        new.size = i.size
        env[f'_callv{key}'] = ('call', new)


_ONLY_TESTED = {}


def call_var_only_tested(tgt, env, chunk, ins):
    """The local variable `tgt`, just set from a CALL_VARS call (call_var_set), is read nowhere in its chunk's
    instructions `ins` but in conditions: each test is translated on the call itself (call_var_formula) or notes
    its own gap, so the SET leaves nothing untranslated (DS2 GPL 245@0x0596 lnum[2..4] = RANGE(..))."""
    if tgt[0] != 'var' or tgt[1] not in ('lnum', 'lbignum', 'lflag') or f'_callv{var_key(tgt, chunk)}' not in env:
        return False
    var = tuple(tgt[:3])

    def reads(x):
        if hasattr(x, 'args'):
            return any(reads(a) for a in x.args)
        if isinstance(x, dict):
            return any(reads(y) for y in x.values())
        return isinstance(x, (list, tuple)) and (tuple(x[:3]) == var or any(reads(y) for y in x))
    key = (chunk, len(ins), var)                           # one chunk list per game data
    if key not in _ONLY_TESTED:
        _ONLY_TESTED[key] = not any(reads(i.args[1:] if i.name == 'SET' else (i.args, i.extra))
                                    for i in ins if i.name != 'ACCUM')
    return _ONLY_TESTED[key]


COPY_KINDS = {'lflag': ('lflag', 'gflag'), 'gflag': ('lflag', 'gflag')}     # a number copied to a flag is cut to a bit
_COPY_NUMS = ('lnum', 'gnum', 'lbignum', 'gbignum', 'lflag', 'gflag')


ID_LOCALS = set()    # (chunk, key) of every local scan_sum_guards finds; the driver fills it
CLAMPS = set()       # (chunk, {key, key}): variables one test compares with each other
USED_LOCALS = set()  # (chunk, var_key) of each local that holds the id of the object used: NAMETONUM(obj_special(0x27).0)


def scan_sum_guards(gpldata, field_types):
    """Sums copy_set must leave alone.
    CLAMPS: `IF v > u: v = u - 1` (DS2 GPL 127@0x25c7). Two variables cannot be compared, so the test is assumed true
    and the clamp would run every time: the ranger's question count jumped to its limit.
    ID_LOCALS: locals set from the id of an object only the engine knows (NAMETONUM of anything but a name),
    and those computed from them. That SET stays a TODO, so a sum of such a local would be a confident wrong number:
    DS2 GPL 79 `lnum[0] = NAMETONUM(obj_special(0x27).0)`, the fan used, would be 0 for every fan."""
    import gplir

    def compared(x, cid):
        if isinstance(x, (list, tuple)):
            if len(x) == 2 and x[0] == 'bin' and len(x[1]) == 3 and x[1][1] in _FLIP:
                a, b = unwrap(x[1][0]), unwrap(x[1][2])
                if a[0] == b[0] == 'var':
                    CLAMPS.add((cid, frozenset((tuple(a[1:]), tuple(b[1:])))))
            for y in x:
                compared(y, cid)

    def mentions(x, cid):
        if not isinstance(x, (list, tuple)):
            return False
        if len(x) == 2 and x[0] == 'call':
            args = x[1].args
            return x[1].name == 'NAMETONUM' and bool(args) and unwrap(args[0])[0] != 'name' or mentions(args, cid)
        if len(x) == 3 and x[0] == 'var':
            return (cid, tuple(x[1:])) in ID_LOCALS
        return any(mentions(y, cid) for y in x)
    ID_LOCALS.clear()
    CLAMPS.clear()
    USED_LOCALS.clear()
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                ins_list = gplir.decode(gpl.chunk(gpldata, tag, num), field_types)
            except Exception:
                continue
            cid = num if tag == 'GPL ' else 1000 + num
            for i in ins_list:
                compared(i.args, cid)
            sets = [(unwrap(i.args[0]), unwrap(i.args[1])) for i in ins_list if i.name == 'SET']
            sets = [(t, v) for t, v in sets if t[0] == 'var' and t[1] in ('lnum', 'lbignum')]
            USED_LOCALS.update((cid, var_key(t, cid)) for t, v in sets if is_used_id(v))
            size = -1
            while size != len(ID_LOCALS):
                size = len(ID_LOCALS)
                ID_LOCALS.update((cid, tuple(t[1:])) for t, v in sets if mentions(v, cid))


def offset_sum(val, env, chunk):
    """`u`, `u + k`, `u - k`, `RAND(m) + k + u`, ...: one variable, constants known here and at most one RAND
    -> (u, k, n), the value being u + k + 0..n-1 (n = 1 without a RAND), else None."""
    e = unwrap(val)
    if e[0] == 'var':
        return (e, 0, 1) if e[1] in _COPY_NUMS else None
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in ('+', '-'):
        return None
    l, op, r = e[1]
    for a, b in ((l, r), (r, l)) if op == '+' else ((l, r),):
        s = offset_sum(a, env, chunk)
        if s is None:
            continue
        u, k, n = s
        c = static(b, env, chunk)
        if isinstance(c, int) and not isinstance(c, bool):
            return u, k + (c if op == '+' else -c), n
        rl = rand_linear(b, env, chunk) if n == 1 else None
        if rl:                                    # - (base + 0..m-1) is -(base + m - 1) + 0..m-1
            return u, k + (rl[1] if op == '+' else -(rl[1] + rl[0] - 1)), rl[0]
    return None


@functools.lru_cache(None)
def _roll(m):
    """The expression RAND(m), one object per m: an environment holding it must compare equal on every pass."""
    import gplir
    return ('call', gplir.Instr(0, 0, 'RAND', [('num', m)]))


def offset_expr(u, k, n):
    """The expression offset_sum takes apart: what copy_set's `_callv` holds for `v = u + k`."""
    e = ('bin', (u, '+', ('num', k))) if k or n > 1 else u
    return ('bin', (e, '+', _roll(n - 1))) if n > 1 else e


def copy_set(tgt, val, env, chunk, unknown, clocks):
    """SET v = u [+ k] [+ RAND(m)] (offset_sum), u a variable not known here -> `SetGlobal(v,k)`, `AddGlobals(v,u)`
    [and a roll added], or None. (IE scripts have no variable-to-variable copy; in dialogs all of them are instant.)
    The copy runs with the block's other actions,
    so a test of v before that reads u instead (`_callv`, call_var_formula) until u changes (forget_copies).
    `unknown`: what v is to later tests that can't: STALE in scripts (cut to a new block), OPAQUE in dialogs.
    None when u's global may not hold its value: OPAQUE (its own SET was not translated), known bits only, or a
    time (`clocks`, scan_times: those live in timers)."""
    s = offset_sum(val, env, chunk) if tgt[0] == 'var' and tgt[1] in _COPY_NUMS else None
    if s is None or s[0][1] not in COPY_KINDS.get(tgt[1], _COPY_NUMS):
        return None
    u, k, n = s
    if (k or n > 1) and (tgt[1] in COPY_KINDS                       # a sum cut to a bit
                         or (chunk, tuple(u[1:])) in ID_LOCALS
                         or (chunk, frozenset((tuple(tgt[1:]), tuple(u[1:])))) in CLAMPS):
        return None
    name, src = var_name(tgt[1], tgt[2], chunk), var_name(u[1], u[2], chunk)
    if not name or not src or name == src or name in (clocks or ()) or src in (clocks or ()):
        return None
    key, uk = var_key(tgt, chunk), var_key(u, chunk)
    if f'_clock{key}' in env or f'_clock{uk}' in env or f'_srch{uk}' in env:
        return None
    w = env.get(uk)
    if w is STALE:
        env[key] = STALE
    elif w is None or (w is OPAQUE and f'_copyu{uk}' in env):
        env[key] = unknown
        if w is None and (tgt[1].startswith('l') or u[1].startswith('g')):      # a local means one chunk's
            env[key] = OPAQUE
            env[f'_callv{key}'], env[f'_copyu{key}'] = offset_expr(u, k, n), unknown
    else:
        return None
    return ([f'SetGlobal("{name}","GLOBAL",{k})', f'AddGlobals("{name}","{src}")']
            + ([f'SetGlobalRandom("DSRND","GLOBAL",0,{n - 1})', f'AddGlobals("{name}","DSRND")'] if n > 1 else []))


def copy_plus_roll(env, key, amt, chunk):
    """`v += RAND(m) [+ c]` right after `v = u + k` (GPL 2@0x1919): the marker of the new sum, for tests of v, or
    None. One RAND at most and no constants, so a loop stepping v makes no new environment per pass."""
    if f'_copyu{key}' not in env or f'_callv{key}' not in env or env.get(key) is not OPAQUE:
        return None
    s, rl = offset_sum(env[f'_callv{key}'], env, chunk), rand_linear(amt, env, chunk)
    return offset_expr(s[0], s[1] + rl[1], rl[0]) if s and s[2] == 1 and rl else None


def offset_formula(u, k, n, op, c, env, chunk):
    """`u + k + 0..n-1 op c` -> a test of u, else None. The roll runs with the actions, too late for a trigger: a
    test it can decide (u within n-1 of the limit) counts as met. For a cap (GPL 2@0x1923, `v > 20` -> v = 20) v is
    then at most n-1 off, and paths whose own limits on u exclude that stay exact and unsplit."""
    if n > 1 and op in ('==', '!='):
        return None
    r = n - 1 if op in ('>', '>=') else 0
    return formula(('bin', (u, op, ('num', c - k - r))), env, chunk)


def forget_copies(env, key):
    """The variable `key` changes: tests of its copies (copy_set) can't read it any more."""
    for k in [k for k in env if isinstance(k, tuple) and k[0] in _COPY_NUMS and f'_copyu{k}' in env]:
        u = env.get(f'_callv{k}')
        s = u is not None and offset_sum(u, {}, k[2] if len(k) > 2 else None)
        if s and var_key(s[0], k[2] if len(k) > 2 else None) == key:
            env.pop(f'_callv{k}')
            if env[k] is OPAQUE:
                env[k] = env[f'_copyu{k}']


def search_mark(call):
    """What the global of a flag holds while it still means "what this SEARCH says" (search_flag_set): never 0 or 1."""
    return call.addr + 2


def search_flag_set(tgt, val, env, chunk):
    """Dialogs too big to fork on `flag = SEARCH(..)` (15 fruits: 2^15 paths, DS1 GPL 213@0x0216): the flag's
    global gets the search's mark and every test of the flag runs the search itself (search_flag_formula); a later
    `flag = 0` or 1 is stored as usual. Before a script the dialog calls runs, its host turns the marks into 1 or 0
    (bafbuild.search_mark_blocks). Only a chunk's locals (no other script reads the global). -> actions, or None."""
    e = unwrap(val)
    if tgt[0] != 'var' or tgt[1] != 'lflag' or e[0] != 'call' or e[1].name != 'SEARCH' \
            or not _stable_arg(e[1].args[0]):
        return None
    try:
        search_formula(e[1], env, chunk)
    except Untranslatable:
        return None
    key = var_key(tgt, chunk)
    env[key], env[f'_srch{key}'] = OPAQUE, e
    return [f'SetGlobal("{var_name(tgt[1], tgt[2], chunk)}","GLOBAL",{search_mark(e[1])})']


def search_flag_formula(e, env, chunk):
    """`v op c` or bare `v` (c static) on a flag set by search_flag_set -> formula, else None. Right after the SET
    the search; where the path to here is not known (dlgbuild.widen dropped v) the global tells which it is."""
    e = unwrap(e)
    if e[0] == 'var':
        v, op, c = e, '!=', 0
    elif e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in _CMP:
        v, op, c = unwrap(e[1][0]), e[1][1], static(e[1][2], env, chunk)
        if v[0] != 'var' or not isinstance(c, int) or isinstance(c, bool):
            return None
    else:
        return None
    key = var_key(v, chunk)
    call = env.get(f'_srch{key}')
    if call is None or env.get(key, OPAQUE) is not OPAQUE:
        return None
    on = search_formula(call[1], env, chunk)
    if key not in env:
        on = ('or', [_cmp(v, '==', 1, chunk), ('and', [_cmp(v, '==', search_mark(call[1]), chunk), on])])
    at0, at1 = _CMP[op](0, c), _CMP[op](1, c)
    return ('const', at0) if at0 == at1 else simplify(on if at1 else ('not', on))


def call_var_formula(e, env, chunk):
    """`v op c` or bare `v` (c static) on a variable last set from a CALL_VARS call (call_var_set) or copied from
    another one (copy_set), and not changed since (still OPAQUE) -> the same test on the call or source, else None."""
    e = unwrap(e)
    if e[0] == 'var':
        v, op, c = e, '!=', 0
    elif e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP:
        v, op, r = unwrap(e[1][0]), e[1][1], unwrap(e[1][2])
        if v[0] != 'var' and r[0] == 'var':
            v, op, r = r, _FLIP[op], v
        c = static(r, env, chunk)
        if v[0] != 'var' or not isinstance(c, int) or isinstance(c, bool):
            return None
    else:
        return None
    if v[1] == 'gname':
        return None
    key = var_key(v, chunk)
    call = env.get(f'_callv{key}')
    if call is None or env.get(key) is not OPAQUE:
        return None
    s = offset_sum(call, env, chunk) if f'_copyu{key}' in env else None
    if s and (s[1] or s[2] > 1):
        return offset_formula(*s, op, c, env, chunk)
    return formula(('bin', (call, op, ('num', c))), env, chunk)


def placed_cell_formula(e, env, chunk):
    """`gname[1|2] op v` after GETXY of a door or scenery (a fixed cell), v the party's own coordinate kept in a
    variable (actions.cell_var) -> "the party stands on that side of the object", else None. The wheels of GPL
    124@0x0fe2 keep the user's cell in lnum[7]/[8] and turn the door only from its side (`gname[2] > lnum[8]`).
    Task gap-cond-lnum-range-global-obj."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in _FLIP or not env.get('_geom') or '_placed' not in env:
        return None
    l, op, r = unwrap(e[1][0]), e[1][1], unwrap(e[1][2])
    for a, o, v in ((l, op, r), (r, _FLIP[op], l)):
        if a[:2] != ('var', 'gname') or a[2] not in AXIS or v[0] != 'var' or v[1] == 'gname':
            continue
        key = var_key(v, chunk)
        kept = env.get('_cellvar', {}).get(key)
        m = re.fullmatch(r'"DS(\d+)"', env.get('getxy') or '')
        if not kept or env.get(key) is not OPAQUE or not m or not (door_of(m.group(0), env) or scenery_of(m.group(0), env)):
            return None                                    # (a creature leaves the cell it was placed at)
        k, off, who = kept
        at = {c[AXIS[a[2]]] for c in env['_placed'](int(m.group(1)))}
        if who not in PARTY_SIDE or k != AXIS[a[2]] or len(at) != 1:
            return None
        # cell o (party + off)  <=>  party flip(o) (cell - off); the party moves as one (Player1)
        return in_boxes('Player1', axis_bounds(k, _FLIP[o], at.pop() - off), env['_geom'])
    return None


def kept_cell_formula(e, env, chunk):
    """`v op n` in a script, v a coordinate of a cell GETXY read and a variable keeps (actions.cell_var): of the running
    creature -> it stands on that side, of a placed object -> known. Else None. GPL 149@0x02ea asks which of four dig
    spots the sand pile it removes is on, `(lnum[0] == 53) && (lnum[1] == 69)`."""
    e = unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in _FLIP or not env.get('_geom'):
        return None
    v, op, n = unwrap(e[1][0]), e[1][1], static(e[1][2], env, chunk)
    if v[0] != 'var' or v[1] == 'gname' or type(n) is not int or env.get(var_key(v, chunk)) is not OPAQUE:
        return None
    kept, owner = env.get('_cellvar', {}).get(var_key(v, chunk)), env.get('_owner')
    if not kept or not owner:
        return None
    k, off, who = kept
    if owner[1] and who in ('Myself', f'"{obj_script_name(owner[0])}"'):
        return in_boxes('Myself', axis_bounds(k, op, n - off), env['_geom'])
    if not owner[1] and '_placed' in env and who == f'"{obj_script_name(owner[0])}"':
        at = {c[k] for c in env['_placed'](owner[0])}
        if len(at) == 1:
            return ('const', _CMP[op](at.pop() + off, n))
    return None


def formula(e, env, chunk):
    """Boolean formula for 'e is true' after substituting statically known values."""
    f = mask_var_formula(e, env, chunk)
    if f is not None:
        return f
    v = static(e, env, chunk)
    if v is not UNKNOWN:
        return ('const', bool(v) if not isinstance(v, tuple) else True)
    if GAME == 'ds2' and chunk == 45:             # GPL 45@0x0d3d: the road group is gone
        from translate import patrol
        f = patrol.gone_formula(e, env, chunk)
        if f is not None:
            return f
    f = gamelevel.formula(e, env, chunk)
    if f is not None:
        return f
    e = solve_linear(e, env, chunk)
    t = e[0]
    if t == 'toggle':
        return simplify(('not', formula(e[1], env, chunk)))
    if t == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP:
        f = clock_formula(e[1][0], e[1][1], e[1][2], env, chunk)
        if f is not None:
            return f
    f = marked_flag_formula(e, env, chunk) or partymenu.formula(e, env, chunk) or cases_formula(e, env, chunk)
    if f is not None:
        return f
    f = call_var_formula(e, env, chunk) or placed_cell_formula(e, env, chunk) or kept_cell_formula(e, env, chunk)
    if f is None:
        f = search_flag_formula(e, env, chunk)
    if f is not None:
        return f
    f = count_var_formula(e, env, chunk)
    if f is None and t == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP:
        f = save_cmp_formula(*e[1], env, chunk)
    if f is not None:
        return f
    if GAME == 'ds2':
        if t == 'field' and scratch_var(e, env):               # a bare DS2 scratch field: any bit set
            return formula(('bin', (e, '!=', ('num', 0))), env, chunk)
        f = copy_formula(e, env, chunk)
        if f is None and not (t == 'bin' and e[1][1:2] in (('&&',), ('||',))):
            f = flag_formula(e, env, chunk)
        if f is not None:
            return f
    for x in ([e] if t == 'var' else [y for y in e[1] if isinstance(y, tuple)] if t == 'bin' else []):
        if x[0] == 'var':
            v = env.get(var_key(x, chunk))
            if is_bits(v) and len(v) > 3 and t == 'bin' and e[1][1] in ('&&', '||'):
                continue                                       # copy_formula takes it in the chain below
            if RAND_CMP and v is OPAQUE and f'_randx{var_key(x, chunk)}' in env:
                RAND_HIT[0] = True
                return formula(_subst_rand(e, env, chunk), env, chunk)   # v = RAND (rand_global_set): its roll
            if f'_mask{var_key(x, chunk)}' in env:      # v = a masked value (note_mask): the same test on its source
                f = _mask_formula(e, env, chunk)
                if f is not None:
                    return f
            if v is OPAQUE or is_bits(v) or (is_flag(v) and e[1][1] not in ('&&', '||')):
                raise Untranslatable(f'{gpl_text(x)} holds a value the engine computed')
            if v is STALE:
                raise NeedsCut(gpl_text(x))
    if t == 'var':
        if e[1] == 'gname':
            raise Untranslatable(f'engine register gname[{e[2]}] as condition')
        return ('not', _cmp(e, '==', 0, chunk))
    if t == 'bin':
        items = e[1]
        if len(items) > 3 and items[1] in _FLIP and all(op in ('&&', '||') for op in items[3::2]):
            # `a > b && (c)`, no parentheses round the first test (GPL 197@0x0192): left to right, it is (a > b) && (c)
            items = (('bin', items[:3]),) + items[3:]
        box = _box_cmp(items, env, chunk)
        if box is not None:
            return box
        if len(items) > 5 and items[1] in _FLIP and items[3] in ('&&', '||'):
            items = (('bin', items[:3]),) + items[3:]          # `a == 10 && b < 3`: (a == 10) first (_truth_cmp)
        if len(items) == 3 and items[1] in _FLIP:
            l, op, r = items
            named = numtoname_cmp(l, op, r)
            if named is not None:
                return formula(named, env, chunk)
            pos = _pos_cmp(l, op, r, env, chunk)
            if pos is not None:
                return pos
            money = _money_cmp(l, op, r, env, chunk)
            if money is not None:
                return money
            reg = _region_cmp(l, op, r, env, chunk)
            if reg is not None:
                return reg
            cls = _class_mask_cmp(l, op, r, env, chunk)
            if cls is not None:
                return cls
            abr = _ability_roll_cmp(l, op, r, env, chunk)
            if abr is not None:
                return abr
            if actor_test(('bin', items)):                # gname[6] != gname[5], the registers themselves
                return actor_formula(op, env, gpl_text(('bin', items)))
            fld = field_formula(unwrap(l), op, unwrap(r), env, chunk)
            if fld is not None:
                return fld
            lv, rv = static(l, env, chunk), static(r, env, chunk)
            bit = _bit_test(l, op, rv, env, chunk)
            if bit is None:
                bit = _mask_var_test(l, op, r, env, chunk)
            if bit is not None:
                return bit
            if l[0] == 'var' and isinstance(rv, int) and l[1] != 'gname':
                return _cmp(l, op, rv, chunk)
            if r[0] == 'var' and isinstance(lv, int) and r[1] != 'gname':
                return _cmp(r, _FLIP[op], lv, chunk)
            s = unwrap(l)
            if isinstance(rv, int) and is_count_search(s):
                return search_count_formula(s[1], op, rv, env, chunk)
            if (GAME == 'ds2' and s[0] == 'call' and s[1].name == 'REQUEST' and isinstance(rv, int) and op in _CMP
                    and s[1].args and static(s[1].args[0], env, chunk) == 50):
                return ('const', _CMP[op](DS2_CD_SPEECH, rv))            # CD_SPEECH: the port has the voice lines
            if s[0] == 'call' and s[1].name in BOOL_CALLS and isinstance(rv, int):
                f = BOOL_CALLS[s[1].name](s[1], env, chunk)     # boolean SEARCH / SET_OTHER: 0 or 1
                if (op, rv) in (('==', 1), ('!=', 0), ('>', 0), ('>=', 1)):
                    return f
                if (op, rv) in (('==', 0), ('<', 1), ('<=', 0), ('!=', 1)):
                    return ('not', f)
                if s[1].name == 'SEARCH' and _CMP[op](0, rv) == _CMP[op](1, rv):
                    return ('const', bool(_CMP[op](0, rv)))     # "any equal" or'ed over the party: never > 1
                raise Untranslatable(f'comparison {gpl_text(e)}')
            if (s[0] == 'bin' and len(s[1]) >= 3 and isinstance(rv, int)
                    and all(s[1][i] in ('&&', '||') for i in range(1, len(s[1]), 2))):
                # `(a || b || c) == 0`: a && / || chain is 0 or 1 (static's ops), so the comparison is the
                # chain itself, its negation or a constant (rgn05 GPL 88@0x034b, task gap-cond-lflag-or-chain)
                at0, at1 = _CMP[op](0, rv), _CMP[op](1, rv)
                if at0 == at1:
                    return ('const', at0)
                f = formula(s, env, chunk)
                return f if at1 else simplify(('not', f))
            if (s[0] == 'bin' and len(s[1]) >= 3 and rv == 0 and op in ('==', '!=', '>')
                    and all(s[1][i] == '+' for i in range(1, len(s[1]), 2))
                    and all(_never_negative(unwrap(x)) for x in s[1][::2])):
                # `(lflag[2] + lflag[3] + ...) == 0`: flags are 0 or 1, so the sum is 0 when none is set
                # (GPL 134@0x0270); so are DS2's `(classes & 1536) + SEARCH(gname[5], .., boots)` (GPL 39@0x020b)
                f = formula(('bin', [y for i, x in enumerate(s[1][::2]) for y in ((x,) if i == 0 else ('||', x))]),
                            env, chunk)
                return simplify(('not', f)) if op == '==' else f
            if isinstance(rv, int) and (terms := _flag_terms(s)):
                f = flag_count_formula(terms, op, rv, env, chunk)
                if f is not None:
                    return f
            if s[0] == 'call' and s[1].name == 'READORDERS' and isinstance(rv, int):
                return orders_formula(s[1], op, rv, env, chunk)
            if s[0] == 'call' and s[1].name == 'RANGE' and isinstance(rv, int):
                return range_formula(s[1], op, rv, env, chunk)
            if s[0] == 'call' and s[1].name == 'GET_STATUS' and isinstance(rv, int):
                st = status_cmp_formula(s, op, rv, env, chunk)
                if st is not None:
                    return st
            rf = rand_cmp_formula(l, op, r, env, chunk)
            if rf is not None:
                return rf
            rl = rand_linear(l, env, chunk) if isinstance(rv, int) and op == '==' else None
            if rl:                          # `RAND(m) + k == c` (GPL 20@0x0182 `(RAND(18) + 1) == 1`)
                return rand_test(rl[0], '==', rv - rl[1])
            raise Untranslatable(f'comparison {gpl_text(e)}')
        if len(items) > 3 and items[1] in _FLIP:
            # `a > b / 2`, no parentheses: left to right, the comparison's 0/1 goes on through constant
            # arithmetic (GPL 59@0x05b1 `(gbignum[4] + 1) > gname[9] / (60 / 30)` is always 0)
            tail = [(items[i], static(items[i + 1], env, chunk)) for i in range(3, len(items), 2)]
            if all(op in _ARITH and isinstance(v, int) for op, v in tail):
                truth = []
                for acc in (0, 1):
                    for op, v in tail:
                        acc = _ARITH[op](acc, v)
                    truth.append(bool(acc))
                if truth[0] == truth[1]:
                    return ('const', truth[0])
                f = formula(('bin', items[:3]), env, chunk)
                return f if truth[1] else ('not', f)
        # a bare `flag + flag + ..` (GPL 186@0x0aad, Dmitri on Humbleton): true when any of them is set
        if _flag_terms(e):
            return simplify(('or', [formula(x, env, chunk) for x in items[::2]]))
        if items[1] == '&':     # `gnum[131] & lnum[0]` as a truth value; `gnum[99] & 64 > 0` is `(gnum[99] & 64) > 0`
            m = ('bin', tuple(items[:3]))
            if len(items) > 3:
                return formula(('bin', (m, *items[3:])), env, chunk)
            f = _bit_test(m, '!=', 0, env, chunk) or _mask_var_test(m, '!=', ('num', 0), env, chunk)
            if f is not None:
                return f
        at = next((i for i in range(3, len(items), 2) if items[i] in _FLIP), None)
        if at and all(op in ('+', '-', '*', '/') for op in items[1:at:2]):     # `a + b < 6`: (a + b) < 6
            return formula(('bin', (('bin', tuple(items[:at])), *items[at:])), env, chunk)
        # left-to-right chain of && / || (GPL has no precedence)
        f = formula(items[0], env, chunk)
        for i in range(1, len(items), 2):
            op = items[i]
            if op in _FLIP and i > 1 and (h := _truth_cmp(f, op, items[i + 1], env, chunk)) is not None:
                f = h; continue
            g = formula(items[i + 1], env, chunk)
            if op == '&&':
                f = ('and', [f, g])
            elif op == '||':
                f = ('or', [f, g])
            else:
                raise Untranslatable(f'operator {op} in condition {gpl_text(e)}')
        return simplify(f)
    if t == 'call':
        if e[1].name in BOOL_CALLS:
            return BOOL_CALLS[e[1].name](e[1], env, chunk)
        if e[1].name == 'RAND' and (f := _rand_of_test(e[1], env, chunk)) is not None:
            return f
        rnd = _rand(e) if RAND_CMP else None
        if rnd:
            RAND_HIT[0] = True                # bare RAND(m): any roll but 0 (GPL 5@0x070f)
            return rand_test(rnd, '>', 0)
        if e[1].name == 'RANGE':
            # bare RANGE(a, b): the distance, 999 when b is not in the area, so never 0 between two objects
            # (GPL 124@0x037f: the fourth relic's +150000 xp is always given)
            return ('const', True)
        raise Untranslatable(f'condition on command {e[1].name}')
    raise Untranslatable(f'condition {gpl_text(e)}')


# Variables that only ever hold an ability score, with its field (DS1 GPL 138@0x0563, its one write, reads 23, Str)
RAND_ABILITIES = {('ds1', 138): {('var', 'lnum', 3): (23,)}}


def _rand_of_test(ins, env, chunk):
    """`IF RAND((9 < 3))`: a misplaced bracket of the original for `RAND(9) < 3`. Its engine reads the whole expression
    as the argument (ref/opends gpl-vm.md section 3), so it rolls 0..0 or 0..1 and the scene never comes, or at other
    odds. The port rolls as the writers meant (user, 2026-12-25). DS1 GPL 84@0x19a9, 164@0x0266, 215@0x04ae,
    138@0x056b, 5@0x0705; None for a plain RAND(n)."""
    a = unwrap(ins.args[0]) if ins.args else ('num', 0)
    if a[0] != 'bin' or len(a[1]) != 3 or a[1][1] not in _CMP:
        return None
    n, op, r = unwrap(a[1][0]), a[1][1], unwrap(a[1][2])
    if n[0] != 'num':
        raise Untranslatable(f'RAND of a comparison: {gpl_text(a)}')
    ability = RAND_ABILITIES.get((GAME, chunk), {}).get(r)
    if ability:                                    # at the roll's median, as _ability_roll_cmp
        return party_ability_formula(ABILITY_STAT[ability], _FLIP[op], n[1] // 2)
    c = static(r, env, chunk)
    if not isinstance(c, int):
        raise Untranslatable(f'RAND of a comparison: {gpl_text(a)}')
    return rand_test(n[1] + 1, op, c)


def _truth_cmp(f, op, r, env, chunk):
    """`a || b < 10` without parentheses: the engine computes left to right (ref/opends gpl-vm.md section 3), so it
    compares the 0 or 1 of `a || b`, whose formula is `f`, with r (DS1 GPL 52@0x22f3 `.. || gflag[229] == 1`: the chain
    itself; GPL 66@0x006d `gname[4] == 10 && gnum[49] < 3`: always true) -> formula, or None for an r not known."""
    c = static(r, env, chunk)
    if not isinstance(c, int):
        return None
    at0, at1 = _CMP[op](0, c), _CMP[op](1, c)
    return ('const', at0) if at0 == at1 else f if at1 else simplify(('not', f))


def _never_negative(e):
    """A term of a sum that is a flag, a boolean SEARCH or `x & constant`: true exactly when it is above 0."""
    if e[0] == 'var':
        return e[1] in ('lflag', 'gflag')
    if e[0] == 'call':
        return e[1].name == 'SEARCH' and not is_count_search(e)
    return e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '&' and unwrap(e[1][2])[0] == 'num'


def set_other_formula(ins, env, chunk):
    """SET_OTHER(obj) succeeds (1) when an object matches: a named object must exist (Exists), the
    handler's own objects always do."""
    a = unwrap(ins.args[0])
    if a[0] == 'name':
        return ('lit', f'Exists("{obj_script_name(a[1])}")')
    if obj_ref(a, env, chunk) in ('Myself', 'LastTalkedToBy', 'LastTrigger', 'Player1'):
        return ('const', True)
    raise Untranslatable(f'condition on SET_OTHER of a computed object')


# DS orders (ref/opends gpl-vm.md: the kind code each order opcode enqueues; READORDERS reads it back):
ORDER_KIND = {'FLEE': 1, 'FETCH': 10, 'FOLLOW': 11, 'GO': 13, 'GOXY': 15, 'HUNT': 18}


def order_var(oid):
    """Global holding the DS order kind (ORDER_KIND) the port last gave object `oid`; 0 = none. Written by
    the order actions that set it (see order_set), read by READORDERS tests. Copies of one object share it."""
    return f'OR{oid}'


def walk_point(oid):
    """Global with the computed point (y << 16 | x) object `oid` walks to after a dialog (COMPUTED_POINT)."""
    return f'WP{oid}'


def walk_var(oid):
    """Global a dialog sets to k (1-based index into Ctx.dialog_walks[oid]) to have object `oid` walk to that
    point once the dialog ends (bafbuild.walk_blocks); its script resets it to 0."""
    return f'WK{oid}'


# as dialog walks (Ctx.dialog_walks), no points: the creature that spoke flees from / goes to Player1, or
# (TRANSFORM_X, oid) becomes object `oid`
FLEE_POINT, GO_POINT, TRANSFORM_X = (-1, -1), (-2, -2), -3
COMPUTED_POINT = (-5, -5)      # GOXY to a computed cell: the point is in walk_point(oid)
USED = 'DSUSED'                # LOCALS: 1 on the placed copy an item was used on (bafbuild._use_replies)
PARTY_POINT = (-4, -4)         # GO(gname[5], object) in a dialog an item use opens: the object walks to Player1
SPOKE = 'DSSPOKE'              # LOCALS: 1 on the copy whose script started the dialog (bafbuild.start_dialog)


def speaker_order(ins):
    """FLEE(gname[n]) -> FLEE_POINT, GO(gname[5], gname[n]) -> GO_POINT, TRANSFORM(gname[12], oid, 0) ->
    (TRANSFORM_X, oid), else None. gname[n] is one creature, which may be one of several copies. (A TRANSFORM of
    gname[6|7], GPL 5@0x0107, or with b = 1, GPL 148@0x0821, is of a single object in mid-talk, and the pages after
    it address the new one: it stays in the page.)"""
    if ins.name == 'FLEE' and unwrap(ins.args[0])[:2] == ('var', 'gname'):
        return FLEE_POINT
    if ins.name == 'GO' and unwrap(ins.args[0])[:3] == ('var', 'gname', 5) and unwrap(ins.args[1])[:2] == ('var', 'gname'):
        return GO_POINT
    if ins.name == 'REQUEST' and static(ins.args[0], {}, None) == 9 and \
            unwrap(ins.args[1])[:3] == ('var', 'gname', REG_OTHER1) and static(ins.args[3], {}, None) == 0:
        oid = name_value(static(ins.args[2], {}, None))
        if isinstance(oid, int) and oid > 0:
            return TRANSFORM_X, oid
    return None


FOLLOWS_ALONE = 'DSALONE'       # LOCALS of the one copy that FOLLOW was given to (actions._follow_nearest)
ONE_FOLLOWS = 'one:'            # ... in front of its target in Ctx.followers


def follow_var(oid):
    """Global holding which target object `oid` follows (index into Ctx.followers[oid]; 0 = Player1)."""
    return f'OF{oid}'


def follow_walk(tgt, *, walking=False):
    """Walk one leg of FOLLOW toward the leader. On 0.9.6 a moving
    target makes MoveToObjectFollow repath every other tick, taking the walker
    back to the centre of its own cell at corners. MoveToObjectCore with
    int0=1 releases the action after one request, leaving the path running.
    Leave a walking actor on its path through a corner. A stationary actor
    already spent ticks setting up passage and may need a fresh attempt
    on the next script pass if the sampled destination was blocked."""
    # Start two search cells east of the occupied centre to avoid a full
    # map search. Renewals need the exact target to get around corners.
    offset = '[0.0]' if walking else '[32.0]'
    return f'MoveToObjectOffset({tgt},{offset},1)\n    SmallWait({20 if walking else 4})'


def follow_walk_var(oid):
    """Global that is 1 while object `oid`'s FOLLOW walk is on (bafbuild.follow_blocks), so the walk's block keeps
    matching first and no handler block that matches meanwhile cancels the walk (GameScript Stop on a new block)."""
    return f'FW{oid}'


def order_set(oid, kind):
    """Action recording that object `oid` was given order `kind` (an ORDER_KIND key)."""
    return f'SetGlobal("{order_var(oid)}","GLOBAL",{ORDER_KIND[kind]})'


MAX_SPEAKER_CASES = 8           # speakers of one dialog a test takes one by one


def orders_formula(ins, op, c, env, chunk):
    """READORDERS(obj) op c -> a test of obj's order variable (order_var)."""
    oid = obj_id(ins.args[0], env, chunk)

    def test(oid):
        g = lambda trig, v: ('lit', f'{trig}("{order_var(oid)}","GLOBAL",{v})')
        return {'==': g('Global', c), '!=': ('not', g('Global', c)), '>': g('GlobalGT', c), '<': g('GlobalLT', c),
                '>=': ('not', g('GlobalLT', c)), '<=': ('not', g('GlobalGT', c))}[op]
    if oid is None and obj_ref(ins.args[0], env, chunk) == 'Myself' and len(DIALOG_SPEAKERS) == 1:
        oid = DIALOG_SPEAKERS[0]
    if oid is None and obj_ref(ins.args[0], env, chunk) == 'Myself' and 1 < len(DIALOG_SPEAKERS) <= MAX_SPEAKER_CASES:
        # a talk dialog of several creatures (GPL 117@0x0590): whoever speaks, his own
        who = lambda s: ('lit', f'Name("{obj_script_name(s)}",Myself)')
        return exclusive_cases(('and', [('or', [('not', who(s)), test(s)]) for s in DIALOG_SPEAKERS]),
                               ('and', [('or', [('not', who(s)), ('not', test(s))]) for s in DIALOG_SPEAKERS]))
    if oid is None and GAME == 'ds2' and (obj_ref(ins.args[0], env, chunk) or '').startswith(('Player', 'LastTrigger')) \
            or oid is None and GAME == 'ds2' and chunk == 134:
        # the active member who stepped on a box (GPL 142@0x013a calls 134@0x0156, 121's talk): he has no order, 0
        return ('const', {'==': c == 0, '!=': c != 0, '>': 0 > c, '<': 0 < c, '>=': 0 >= c, '<=': 0 <= c}[op])
    if oid is None:
        raise Untranslatable(f'READORDERS of a computed object: {instr_text(ins)}')
    return test(oid)


# DS2 REQUEST 50 (CD_SPEECH, ovr35+0x6a0): 1 when DSUN.EXE found CD audio with speech ([14E3] and [14E4], set
# together at startup), 2 CD audio only, 0 none. The port ships the SPCH lines (build_ds2.speech_lines): 1.
DS2_CD_SPEECH = 1
SPEAKER_NAME = '<name>'            # the value of a string variable that holds the active member's name (is_speaker_name)


def is_speaker_name(e):
    return e[0] == 'field' and e[1] == ('special', 0x25) and fpath(e) == (PLAYER_NAME_FIELD,)


def string_compare_formula(ins, env, chunk):
    """STRING_COMPARE(a, b): 1 when the strings are equal (opends gpl-vm.md, opcode 0x5A). Folded when both are
    known strings: DS2 GPL 96 copies a literal into lstr[0] (STRING_COPY(lstr[0], "x")) before CALL_LOCAL and the
    called routine tests it against literals (GPL 96@0x02e6, @0x09c7). Strings that differ only in case stay
    untranslatable (the exe's case rule is not traced). A dialog that does not know the string tests the global
    its script set beside the token (string_test_var; GPL 96@0x09bf, ds2-rg3a-passage-destinations)."""
    a, b = (static(x, env, chunk) for x in ins.args[:2])
    if a == SPEAKER_NAME and isinstance(b, str) and b != SPEAKER_NAME:
        # The active member's name (DS2 GPL 184@0x005f "Rajak", 91@0x1477 "Ixeichiackka", who can join): anyone here
        return ('or', [('lit', f'CharName("{b}",Player{p})') for p in PARTY_SLOTS])
    if isinstance(a, str) and isinstance(b, str) and SPEAKER_NAME not in (a, b):
        if a == b:
            return ('const', True)
        if a.lower() != b.lower():
            return ('const', False)
    t = _string_test(ins)
    if t and (var := string_test_var(t[0], chunk)) and not isinstance(env.get(('lstr', t[0], chunk)), str):
        if t[1] in env.get(f'_strt{chunk}_{t[0]}', ()):
            return ('const', False)
        return ('lit', f'Global("{var}","GLOBAL",{string_test_value(t[0], chunk, t[1])})')
    raise Untranslatable('condition on command STRING_COMPARE')


BOOL_CALLS = {'SEARCH': lambda i, env, chunk: search_formula(i, env, chunk), 'SET_OTHER': set_other_formula,
              'REQUEST': skill_check_formula, 'STAT_ROLL': stat_roll_formula, 'BITSNOOP': bitsnoop_formula,
              'NEXTTO': nextto_formula, 'GET_LOS': get_los_formula, 'STRING_COMPARE': string_compare_formula}
PARTY_WHO = {('num', 32766), ('var', 'gname', 5)}    # SEARCH over the party / the active member


def search_formula(ins, env, chunk):
    """Boolean SEARCH (one criterion: field 72 = an object id, op 4 'any equal'; dsun-exe-reference SEARCH)
    -> trigger formula. Range 77-80 = the inventory: has the item; range 0-0 = the member itself and everything
    linked to it (0826:040B): has the item, or for an id that is no item, is in the party;
    DS2's range 16-17 = the ready list: has it equipped, as a second criterion on DS1's field 85 says."""
    who, lo_hi, crit = _search_parts(ins)
    if crit == [(72, 3, None)]:                    # GPL 153@0x03d8: does the merchant need restocking?
        raise Untranslatable('SEARCH counting every item someone carries: no trigger counts an inventory')
    if lo_hi == (77, 80) and len(crit) == 2 and crit[0][0] == 72 and crit[1][:2] == (85, 4) \
            and unwrap(crit[1][2]) in DS1_WORN_SLOTS:
        # "wears the Serpent Boots" (GPL 17@0x0137). An item fits one kind of slot, so its number adds nothing
        lo_hi, crit = 'ready', crit[:1]
    if len(crit) != 1 or crit[0][0] != 72 or crit[0][1] != 4 or crit[0][2] is None:
        raise Untranslatable(f'SEARCH with criteria {crit}')
    if GAME == 'ds2' and chunk == 24 and who == ('var', 'gname', REG_OTHER):
        # GPL 24@0x0957 (the tracking roll): "does the tracker wear the Boots". Every caller of its entry 0x0949
        # (GPL 39, 187, 234, 236, 238, 245) rolls for the active member, most by SET_OTHER(gname[5]) just before
        who = ('var', 'gname', 5)
    if GAME == 'ds2' and unwrap(crit[0][2])[0] == 'call' and unwrap(crit[0][2])[1].name == 'NUMTONAME':
        v = static(unwrap(crit[0][2])[1].args[0], env, chunk)           # rolled on this path (GPL 153@0x0482)
        v = name_value(v) or v
        if isinstance(v, int) and not isinstance(v, bool) and item_res(v):
            crit = [(*crit[0][:2], ('name', v))]
    if unwrap(crit[0][2])[0] != 'name' and who not in PARTY_WHO:
        # GPL 153@0x048e, 54@0x1ae9: does the merchant still have one of its wares? Those are in its STO here
        raise Untranslatable(f"SEARCH of another's stock for a computed object: {gpl_text(unwrap(crit[0][2]))}")
    oid = _search_oid(crit[0][2], env, chunk)
    if lo_hi != (0, 0) and _no_such_item(oid):
        return ('const', False)
    if lo_hi == (0, 0):
        if who == ('num', 32766):
            if item_res(oid):      # GPL 156@0x01ee: does the party bring Notaku the terror bloom (1553)?
                return ('lit', f'PartyHasItem("{item_res(oid)}")')
            return ('lit', f'InParty("{obj_script_name(oid)}")')
        raise Untranslatable('SEARCH of one object for itself')
    if lo_hi not in ((77, 80), 'ready'):
        raise Untranslatable(f'SEARCH over words {lo_hi}')
    res = _search_res(oid)
    if lo_hi == 'ready':
        if who in PARTY_WHO:
            return ('or', [('lit', f'HasItemEquiped("{res}",Player{p})') for p in PARTY_SLOTS])
        return ('lit', f'HasItemEquiped("{res}",{_search_who(who, env, chunk)})')
    if who in PARTY_WHO:
        return ('lit', f'PartyHasItem("{res}")')
    return ('lit', f'HasItem("{res}",{_search_who(who, env, chunk)})')


def _search_parts(ins):
    """SEARCH -> (who, range, criteria) in DS1 numbering: range a tuple or 'ready', criteria [(field, op, value)]."""
    lo_hi, crit = tuple(ins.extra['range']), ins.extra['crit']
    if GAME == 'ds2':
        crit = [(DS2_SEARCH_FIELD.get(k, ('ds2', k)), *rest) for k, *rest in crit]
        lo_hi = DS2_SEARCH_RANGE.get(lo_hi, ('ds2', *lo_hi))
    return unwrap(ins.args[0]), lo_hi, crit


def _search_oid(value, env, chunk):
    """The object id a SEARCH criterion names: name(-n), or NUMTONAME(v) / v of an id known here."""
    target = unwrap(value)
    if target[0] != 'name':
        v = static(target, env, chunk)
        v = v if name_value(v) is None else name_value(v)
        if type(v) is not int or v <= 0:
            raise Untranslatable(f'SEARCH for a computed object: {gpl_text(target)}')
        return v
    return target[1]


def _no_such_item(oid):
    """No item record has this id (DS2 1707, GPL 69@0x0fba): nobody ever carries one, in the original either."""
    return bool(ITEM_NAMES) and oid not in ITEM_NAMES


def _search_res(oid):
    res = item_res(oid)
    if res is None:
        raise Untranslatable(f'SEARCH for object {oid}, which is no converted item')
    return res


def _search_who(who, env, chunk):
    o = obj_ref(who, env, chunk)
    if o is None:
        raise Untranslatable('SEARCH of a computed object')
    return o


def is_count_search(e):
    """SEARCH(who, inventory, [id == item, total quantity]) or DS2's [id == item, how many objects match]
    (`[72 == id, 72 op 3]`; the items asked for, 681, 1700 and 30042, never stack): how many of an item
    someone carries. DS1's four of the second form (GPL 157@0x0bc1, Notaku's components) name no word range."""
    if not (e[0] == 'call' and e[1].name == 'SEARCH'):
        return False
    _, lo_hi, crit = _search_parts(e[1])
    return ((lo_hi == (77, 80) or GAME == 'ds1' and lo_hi == (0, 0))
            and len(crit) == 2 and crit[0][0] == 72 and crit[0][2] is not None
            and (crit[1][0] == 82 and crit[1][1] in (2, 3) or crit[1][:2] == (72, 3)))


def search_count_formula(ins, op, c, env, chunk):
    """Quantity SEARCH (is_count_search) `op` c -> NumItems / NumItemsParty (GemRB counts stacks, as the
    exe sums field 82 over the matching items; dsun-exe-reference SEARCH)."""
    return count_formula(_count_terms(ins, env, chunk), op, c)


def _count_terms(ins, env, chunk):
    """Quantity SEARCH -> ((holder, ITM resref),): holder None for the party, else an object specifier; ()
    for an item that does not exist."""
    who, _, crit = _search_parts(ins)
    oid = _search_oid(crit[0][2], env, chunk)
    if _no_such_item(oid):
        return ()
    return ((None if who in PARTY_WHO else _search_who(who, env, chunk), _search_res(oid), None),)


def count_formula(terms, op, c):
    """(sum of the item totals `terms`, see _count_terms) `op` c -> formula. A sum of several totals only
    against 0: no trigger adds two items up. A term with a mark (COUNT_VARS) counts only while that global is set."""
    if op in ('>=', '<='):
        op, c = ('>', c - 1) if op == '>=' else ('<', c + 1)
    if not terms:
        return ('const', _CMP[op](0, c))
    if len(terms) == 1:
        (who, res, mark), = terms
        t = lambda sfx: ('lit', f'NumItemsParty{sfx}("{res}",{c})' if who is None else
                         f'NumItems{sfx}("{res}",{who},{c})')
        f = {'==': t(''), '!=': ('not', t('')), '>': t('GT'), '<': t('LT')}[op]
        if mark:
            unset = ('lit', f'Global("{mark}","GLOBAL",0)')
            f = ('or', [unset, f]) if _CMP[op](0, c) else ('and', [('not', unset), f])
        return f
    some = ('or', [count_formula((x,), '>', 0) for x in terms])      # totals are never negative
    if (op, c) in (('>', 0), ('!=', 0)):
        return some
    if (op, c) in (('==', 0), ('<', 1)):
        return ('not', some)
    raise Untranslatable('sum of several item totals compared with a number other than 0')


# v = the total of an item (`lnum[2] = SEARCH(32766, inventory, [id, total])`, DS2 GPL 145, 150). No IE action
# reads a count into a variable, so v's global never holds the number: env['_count<key>'] keeps what v counts
# (_count_terms) and a test of v tests the live total (count_var_formula). That is the stored one until the
# script moves the item: GemRB tests a transition before running its actions, so the total stays good up to the
# next page (count_moved, drop_moved_counts).
# A variable of COUNT_VARS only ever holds one total or 0, so its global is a mark: 1 = "holds the total". A test
# that no longer knows the path (DialogBuilder.widen) reads mark and total. Without it G1500001 (GPL 150, five
# totals, each 0 once sold) was too big: every combination was a state of its own.
COUNT_VARS = {}       # var_key -> the count SEARCHes (Instr) whose sum it holds
# Notaku counts the components the party carries in gnum[60..62] and gnum[4] (GPL 157@0x0bc1) and sells them in
# GPL 159. Other scripts use these globals for other things, so they are marks only inside these two chunks.
# The sale needs the number itself (price * count, `gnum[97] += gnum[60]`): `lnum[0] = gnum[60]`, run as the player
# picks what to sell, splits into one case per count, which stores it in both globals (count_copy_cases).
COUNT_GLOBALS = {}    # var_key -> the same, valid in COUNT_GLOBAL_CHUNKS (DS1)
COUNT_GLOBAL_CHUNKS = (157, 159)
# (chunk, address) -> the highest count told apart; a larger one is paid as that many. A sand howler leaves 2 to 4
# eyes, the others 1 part each (GPL 154), and only while Notaku's order (13 eyes, 11 tongues, 6 wings) is open.
COUNT_COPIES = {(159, 0x0114): 40, (159, 0x0165): 25, (159, 0x01bc): 10, (159, 0x020a): 25}


def count_calls(key, chunk):
    """The count SEARCHes whose sum the variable holds while its global is not 0, else None."""
    return COUNT_VARS.get(key) or (COUNT_GLOBALS.get(key) if chunk in COUNT_GLOBAL_CHUNKS else None)


def count_copy_cases(ins, env, chunk):
    """`SET v = u` of COUNT_COPIES, u an item total above 0 -> [(formula total == k, k)], the last one for more;
    else None."""
    top = COUNT_COPIES.get((chunk, ins.addr)) if GAME == 'ds1' else None
    held = _held_counts(ins.args[1], env, chunk) if top else None
    if held is None or held[1] != 0 or len(held[0]) != 1:
        return None
    (who, res, _), = held[0]                    # the menu offers the sale only with u's mark set
    terms = ((who, res, None),)
    return [(count_formula(terms, '==', k), k) for k in range(1, top + 1)] + [(count_formula(terms, '>', top), top)]


def scan_count_vars(gpldata, field_types):
    """COUNT_VARS: the local variables whose every write is 0 or the same item total (plus a `+=` of a second
    total right after it: GPL 150@0x01c3 both kinds of snake egg). COUNT_GLOBALS: GPL 157's."""
    COUNT_VARS.clear(); COUNT_GLOBALS.clear(); PRINTED_VARS.clear()
    if GAME == 'ds1':
        for ins in gplir.decode(gpl.chunk(gpldata, 'GPL ', 157), field_types):
            if ins.name == 'SET' and ins.args[0][:2] == ('var', 'gnum') and is_count_search(unwrap(ins.args[1])):
                COUNT_GLOBALS[var_key(ins.args[0], 157)] = [unwrap(ins.args[1])[1]]
    for num in sorted(gpldata.types.get('GPL ', {})):
        try:
            code = gplir.decode(gpl.chunk(gpldata, 'GPL ', num), field_types)
        except Exception:
            continue
        found, bad, added = {}, set(), set()
        for i, ins in enumerate(code):
            v = ins.args[0] if ins.args else None
            if ins.name == 'PRINT_NUMBER' and unwrap(ins.args[-1])[0] == 'var':
                PRINTED_VARS.add(var_key(unwrap(ins.args[-1]), num))
            if not (isinstance(v, tuple) and v[:1] == ('var',) and v[1] in ('lnum', 'lbignum')) or \
                    not (ins.name.endswith('=') or ins.name.endswith(('_INC', '_DEC')) or ins.name == 'SET'):
                continue
            if i in added or ins.name == 'SET' and unwrap(ins.args[1]) == ('num', 0):
                continue
            sums = [unwrap(ins.args[1])] if ins.name == 'SET' else []
            nx = code[i + 1] if i + 1 < len(code) else None
            if sums and nx and nx.name.endswith('+=') and nx.args[0] == v:
                sums.append(unwrap(nx.args[1])); added.add(i + 1)
            if not sums or not all(is_count_search(s) for s in sums):
                bad.add(v); continue
            text = repr([_search_parts(s[1]) for s in sums])
            if found.setdefault(v, (text, [s[1] for s in sums]))[0] != text:
                bad.add(v)
        COUNT_VARS.update({var_key(v, num): calls for v, (_, calls) in found.items() if v not in bad})


def widen_counts(ctx, chunk, addr, stack, env):
    """env without the stored totals nothing reachable from here reads before the next write (GPL 150's copies
    lnum[7] and lnum[9]): dead ones would split states that differ in nothing."""
    gone = set()
    for k in env:
        v = _COUNT_KEYS.get(k)
        if v is None:
            continue
        var = ('var', v[0], v[1])

        def reads(ins):
            if any(var in _vars_in(a) for a in ins.args[1 if ins.name == 'SET' and ins.args[0] == var else 0:]
                   if isinstance(a, tuple)):
                return True
            return ins.name == 'MENU' and bool(ins.extra) and \
                any(var in _vars_in(c) for _t, _f, c in ins.extra['entries'] if isinstance(c, tuple))

        def kills(cid, ins):
            return cid in (v[2:] or (cid,)) and ins.name == 'SET' and ins.args[0] == var
        if not any(var in _vars_in(env[a]) for a in env
                   if a == 'accum' or isinstance(a, tuple) and a[0] in ('cmp', 'cmpo')) \
                and not reads_reg_from(ctx, chunk, addr, ('count', v), stack, hit=reads, kill=kills):
            gone |= {k, f'_counted{v}', v}
    return {k: x for k, x in env.items() if k not in gone} if gone else env


_COUNT_KEYS = {}      # '_count<key>' or '_lin<key>' -> key


def mark_count(k):
    """Is env key `k` a stored total that its variable's global marks too (COUNT_VARS, COUNT_GLOBALS)?"""
    return not k.startswith('_lin') and (_COUNT_KEYS.get(k) in COUNT_VARS or _COUNT_KEYS.get(k) in COUNT_GLOBALS)


def count_var_set(tgt, val, env, chunk):
    """SET tgt = an item's total, or a copy or sum of variables holding some (GPL 150@0x03e2 `lnum[7] = lnum[3] +
    lnum[4]`): remember it; True if tgt now holds one. Raises Untranslatable."""
    e = unwrap(val)
    if tgt[0] != 'var' or tgt[1] == 'gname':
        return False
    key, moved = var_key(tgt, chunk), False
    if is_count_search(e):
        terms = _count_terms(e[1], env, chunk)
    else:
        held = _held_counts(e, env, chunk)
        if held is None or held[1] != 0:
            return False
        terms = held[0]
        moved = any(f'_counted{var_key(v, chunk)}' in env for v in _vars_in(e))
    env[f'_count{key}'] = terms
    _COUNT_KEYS[f'_count{key}'] = key
    env.pop(f'_counted{key}', None)
    if moved:
        env[f'_counted{key}'] = True
    env[key] = OPAQUE
    return True


def _held_counts(e, env, chunk):
    """`v` or `v + w + ...`, each term a stored item total or a static number, at least one a total ->
    (terms, the numbers' sum), else None."""
    e = unwrap(e)
    parts = [e]
    if e[0] == 'bin' and len(e[1]) >= 3 and all(o == '+' for o in e[1][1::2]):
        parts = [unwrap(x) for x in e[1][::2]]
        if GAME == 'ds1' and chunk in COUNT_GLOBAL_CHUNKS:
            parts = [unwrap(y) for x in parts for y in
                     (x[1][::2] if x[0] == 'bin' and all(o == '+' for o in x[1][1::2]) else (x,))]
    terms, n, found = (), 0, False
    for x in parts:
        key = var_key(x, chunk) if x[0] == 'var' and x[1] != 'gname' else None
        held = env.get(f'_count{key}') if key else None
        if held is None and key and key not in env and count_calls(key, chunk):       # path forgotten: by its mark
            name = var_name(x[1], x[2], chunk)
            held = tuple((who, res, name) for i in count_calls(key, chunk) for who, res, _ in _count_terms(i, env, chunk))
        if held is not None:
            terms, found = terms + held, True
            continue
        v = static(x, env, chunk)
        if type(v) is not int:
            return None
        n += v
    return (terms, n) if found else None


def count_var_add(tgt, amt, terms, env, chunk):
    """tgt += another total (GPL 150@0x01d4: both kinds of snake egg), tgt holding `terms`: True if mapped.
    GPL 157@0x0c05: `lnum[0]`, 0 so far (no terms), += each of Notaku's four counts."""
    e = unwrap(amt)
    if chunk in COUNT_GLOBAL_CHUNKS and e[0] == 'var' and var_key(e, chunk) in COUNT_GLOBALS:
        held, key = _held_counts(e, env, chunk), var_key(tgt, chunk)
        if held is None:
            return False
        env[f'_count{key}'], env[key] = terms + held[0], OPAQUE
        _COUNT_KEYS[f'_count{key}'] = key
        return True
    if not terms or not is_count_search(e):
        return False
    try:
        more = _count_terms(e[1], env, chunk)
    except Untranslatable:
        return False
    env[f'_count{var_key(tgt, chunk)}'] = terms + more
    return True


def count_var_formula(e, env, chunk):
    """`v op c`, bare `v`, or `(v + w + ...) op c` with c static and each term a stored item total or a static
    number (GPL 150@0x06be: nothing to sell) -> formula, else None."""
    e = unwrap(e)
    if GAME == 'ds2' and e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP and \
            (f := amount_formula(*e[1], env, chunk)) is not None:
        return f
    if e[0] == 'bin' and len(e[1]) == 5 and e[1][1] == '+' and e[1][3] in _FLIP \
            and GAME == 'ds1' and chunk in COUNT_GLOBAL_CHUNKS:        # 159@0x00e1 `(a + b) + (c + d) == 0`
        e = ('bin', [('bin', e[1][:3]), *e[1][3:]])
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in _FLIP:
        l, op, c = unwrap(e[1][0]), e[1][1], static(e[1][2], env, chunk)
        if type(c) is not int:
            l, op, c = unwrap(e[1][2]), _FLIP[op], static(e[1][0], env, chunk)
    else:
        l, op, c = e, '!=', 0
    if type(c) is not int:
        return None
    held = _held_counts(l, env, chunk)
    return count_formula(held[0], op, c - held[1]) if held else None


def count_moved(env, acts):
    """`acts` (GIVE/TAKE/DROP) change what someone carries: totals of those items are stale from the next page."""
    text = ' '.join(acts)
    for k, terms in list(env.items()):
        if isinstance(k, str) and k.startswith('_count(') and \
                any(f'"{res}"' in text or 'DropInventory' in text for _, res, _ in terms):
            env[f'_counted{k[6:]}'] = True


def drop_moved_counts(env):
    """env at the start of a page, without the totals count_moved marked: their variables stay OPAQUE."""
    gone = [k[8:] for k in env if isinstance(k, str) and k.startswith('_counted')]
    out = {k: v for k, v in env.items()
           if k not in {p + g for g in gone for p in ('_count', '_counted')}} if gone else env
    if GAME != 'ds2':
        return out
    dead = [k for k in out if isinstance(k, str) and k.startswith('_lin') and _COUNT_KEYS[k] not in PRINTED_VARS]
    out = {k: v for k, v in out.items() if k not in dead} if dead else out
    for g in gone:                               # the page still names what was sold (GPL 130@0x0770)
        key = _COUNT_KEYS.get(f'_count{g}')
        f = _total_form(env[f'_count{g}'], 0) if key in PRINTED_VARS and f'_count{g}' in env else None
        if f and amount_name(f):
            keep_amount(out, key, f)
    return out


# Totals used as amounts (DS2: `lbignum[0] = 1200 * lnum[5]`, the price of what the party hands over). No IE action
# counts items, so the counting is done in Python: as a dialog opens, DSCounts.py reads dscount.2da (write_counts) and
# sets one global per row here to mult * (the party's total of the items) + add. The dialog prints and pays these
# globals. They hold the amount as the dialog opened, as the GPL variable keeps its number after the TAKE.
# env['_lin<key>'] = (items, mult, add): the variable holds this amount. An amount without a row stays a TODO.
ORE, VOUCHER, SKULL, TEETH, EGGS = ('DI02962',), ('DI02960',), ('DI03016',), ('DI03017',), ('DI03013', 'DI03018')
COUNT_AMOUNTS = [
    *((ORE, k, 0) for k in (1, 2, 10, 20)),                   # GPL 76: Melody weighs it, 10 vouchers each (20)
    (ORE, 10, -1), (ORE, 20, -1),                             # the vouchers after the first, which the CLONE makes
    *((ORE, k, 0) for k in (250, 400, 500, 700)),             # GPL 130
    *((VOUCHER, k, 0) for k in (1, 100, 60, 40, 50, 70, 30)),  # GPL 143, 144 (the city's share, the rest), 145 (40)
    (SKULL, 1000, 0), (EGGS, 1200, 0),                        # GPL 150
    (TEETH, 200, 0), (TEETH, 200, -2000), (TEETH, 200, 20000),
    (('DI03019',), 1000, 0), (('DI03335',), 1000, 0)]
# No more than this: `if gnum[3] > 32000: gnum[3] = 32000` (GPL 150@0x160b, the experience for the feyr teeth). DSCounts
# caps the number, so the test is never true; left to run time it doubled the pages behind it (G1500001 too big).
AMOUNT_CAPS = {(TEETH, 200, 20000): 32000}
PRINTED_VARS = set()  # var_key of each variable a PRINT_NUMBER shows


def amount_name(form):
    """The global that holds the amount (items, mult, add), or None: it has no row in COUNT_AMOUNTS."""
    items, k, c = form
    if form not in COUNT_AMOUNTS:
        return None
    return 'DSN' + '_'.join(i[3:] for i in items) + f'X{k}' + (f'P{c}' if c > 0 else f'M{-c}' if c else '')


def write_counts(ovr):
    """dscount.2da, read by GUIScripts/darksun/DSCounts.py: a row per amount of COUNT_AMOUNTS."""
    rows = ['2DA V1.0', '0', ' ' * 24 + 'MULT      ADD       MAX       ITEMS']
    rows += [f'{amount_name(f):<24}{f[1]:<10}{f[2]:<10}{AMOUNT_CAPS.get(f, "-"):<10}{",".join(f[0])}'
             for f in COUNT_AMOUNTS]
    with open(os.path.join(ovr, 'dscount.2da'), 'w', encoding='utf-8', newline='\n') as out:
        out.write('\n'.join(rows) + '\n')


def keep_amount(env, key, form):
    env[f'_lin{key}'], env[key] = form, OPAQUE
    _COUNT_KEYS[f'_lin{key}'] = key


def _total_form(terms, add):
    """Item totals `terms` + add -> (items, 1, add), or None: not the party's."""
    if not terms or any(who is not None for who, _, _ in terms):
        return None
    return tuple(sorted({res for _, res, _ in terms})), 1, add


def amount_form(e, env, chunk):
    """DS2: an expression whose value is mult * (the party's total of some items) + add -> (items, mult, add), items ()
    for a plain number; else None."""
    if GAME != 'ds2':
        return None
    e = unwrap(e)
    v = static(e, env, chunk)
    if type(v) is int:
        return (), 0, v
    if e[0] == 'var' and e[1] != 'gname':
        if f'_lin{var_key(e, chunk)}' in env:
            return env[f'_lin{var_key(e, chunk)}']
        held = _held_counts(e, env, chunk)
        return _total_form(*held) if held else None
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in ('+', '-', '*', '/'):
        return None
    a, b = amount_form(e[1][0], env, chunk), amount_form(e[1][2], env, chunk)
    if a is None or b is None:
        return None
    op, (ia, ka, ca), (ib, kb, cb) = e[1][1], a, b
    if op in '+-' and (not ia or not ib or ia == ib):
        s = 1 if op == '+' else -1
        return ia or ib, ka + s * kb, ca + s * cb
    if op == '*' and not (ia and ib):
        (ia, ka, ca), m = (a, cb) if ia else (b, ca)
        return ia, ka * m, ca * m
    if op == '/' and not ib and cb and ka % cb == 0 and ca % cb == 0:
        return ia, ka // cb, ca // cb
    return None


def amount_var(e, env, chunk):
    """The global holding the amount `e` (COUNT_AMOUNTS), or None."""
    f = amount_form(e, env, chunk)
    return amount_name(f) if f and f[0] else None


def amount_set(tgt, form, env, chunk):
    """SET tgt = an amount (amount_form) -> actions, or None: no row for it. A local that a page prints lives in env
    only; any other variable is copied to its own global, which later pages and scripts read."""
    if not form or not form[0] or tgt[0] != 'var' or tgt[1] == 'gname':
        return None
    key, name = var_key(tgt, chunk), var_name(tgt[1], tgt[2], chunk)
    row = amount_name(form)
    if key in PRINTED_VARS and len(key) == 3:
        keep_amount(env, key, form)          # an amount on the way to another (GPL 143@0x0c5c) needs no row
        return []
    if not row or not name:
        return None
    keep_amount(env, key, form)
    env.pop(key)
    return [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{row}")']


def amount_step(ins, env, chunk):
    """`v *= k`, `v += k`, `v -= k` of a variable that holds an amount: True if env says all (its global is never
    written), else False: the caller writes the global too."""
    sign = {'+=': '+', '-=': '-', '*=': '*'}.get(ins.name[-2:])
    key = var_key(ins.args[0], chunk)
    if GAME != 'ds2' or not sign or not (f'_lin{key}' in env or key in PRINTED_VARS and f'_count{key}' in env):
        return False
    form = amount_form(('bin', [ins.args[0], sign, ins.args[1]]), env, chunk)
    env.pop(f'_lin{key}', None)
    if not form or not form[0]:
        return False
    if key in PRINTED_VARS and len(key) == 3:
        env.pop(f'_count{key}', None); env.pop(f'_counted{key}', None)
        keep_amount(env, key, form)
        return True
    if sign != '*':
        env[f'_lin{key}'] = form
    return False


def amount_formula(l, op, r, env, chunk):
    """`v op c`, v holding an amount with a row -> a test of its global, else None."""
    l, r = unwrap(l), unwrap(r)
    if l[0] != 'var':
        l, op, r = r, _FLIP[op], l
    if l[0] != 'var' or l[1] == 'gname' or f'_lin{var_key(l, chunk)}' not in env:
        return None
    c, name = static(r, env, chunk), amount_var(l, env, chunk)
    if type(c) is not int or not name:
        return None
    if op == '>' and c >= AMOUNT_CAPS.get(env[f'_lin{var_key(l, chunk)}'], c + 1):
        return 'const', False
    if op in ('>=', '<='):
        op, c = ('>', c - 1) if op == '>=' else ('<', c + 1)
    t = ('lit', f'Global{ {">": "GT", "<": "LT"}.get(op, "")}("{name}","GLOBAL",{c})')
    return ('not', t) if op == '!=' else t


COUNT_FORK = 4       # a script's SET v = item total splits into at most this many exact values, then "more"


def count_alternatives(val, env, chunk, uses):
    """SET v = item total in a script -> [(formula, value)], one case per number the code after it can tell
    apart, or None. uses: the constants v is compared with, plus 'value' where its amount matters (GIVE(v, ..)):
    then COUNT_FORK + 1 stands for more. A later dialog reads v's global, so the cases write it."""
    e = unwrap(val)
    if not is_count_search(e) or not uses:
        return None
    top = max([COUNT_FORK if u == 'value' else u for u in uses])
    if top > COUNT_FORK or min([0 if u == 'value' else u for u in uses]) < 0:
        return None
    terms = _count_terms(e[1], env, chunk)
    if not terms:
        return [(('const', True), 0)]
    return [(count_formula(terms, '==', n), n) for n in range(top + 1)] + [(count_formula(terms, '>', top), top + 1)]


def count_uses(ch, ins):
    """How the code after `ins` (SET v = item total), up to the next write of v by address, uses v: the set of
    constants it is compared with, plus 'value' for a GIVE of v items; None: another use (arithmetic, text)."""
    v, uses = ins.args[0], set()

    def walk(e):
        e = unwrap(e) if isinstance(e, tuple) and e and isinstance(e[0], str) else e
        if e == v:
            uses.add(0)                              # bare `v` as a condition
            return True
        if not isinstance(e, (tuple, list)):
            return True
        if isinstance(e, tuple) and e[:1] == ('bin',) and len(e[1]) == 3 and e[1][1] in _FLIP:
            l, op, r = unwrap(e[1][0]), e[1][1], unwrap(e[1][2])
            if r == v:
                l, op, r = r, _FLIP[op], l
            if l == v:
                if r[0] != 'num':
                    return False
                uses.add(r[1] - 1 if op in ('<', '>=') else r[1])
                return True
        if isinstance(e, tuple) and e[:1] == ('bin',):
            return all(walk(x) for x in e[1][::2]) if set(e[1][1::2]) <= {'&&', '||'} else v not in _vars_in(e)
        if isinstance(e, tuple) and e[:1] == ('call',):
            return all(v not in _vars_in(a) for a in e[1].args)
        return v not in _vars_in(tuple(e))

    for i in ch.ins:
        if i.addr <= ins.addr or not i.args:
            continue
        if i.name == 'SET' and i.args[0] == v:
            return uses if v not in _vars_in(i.args[1]) else None
        if i.name == 'GIVE' and unwrap(i.args[0]) == v:
            uses.add('value')
        elif i.name in ('ACCUM', 'IF', 'WHILE', 'MENU'):
            if not all(walk(a) for a in i.args if isinstance(a, tuple)):
                return None
        elif any(v in _vars_in(a) for a in i.args if isinstance(a, tuple)):
            return None
    return uses


COUNT_AMOUNT = "an item's total used as a number: no action reads a count into a variable"


def self_set_reason(tgt, val):
    """`obj.43 = obj.43` (DS1 GPL 66@0x0d32, the wish that heals the allies: it copies the most hit points onto itself)."""
    return 'assignment; no effect: a field set to its own value' if tgt[0] == 'field' and unwrap(val) == tgt else None


def search_set_reason(val, env, chunk):
    """Why SET v = val is not expressible, when val is a SEARCH; else None."""
    e = unwrap(val)
    if e[0] != 'call' or e[1].name != 'SEARCH':
        return None
    if is_count_search(e):
        return COUNT_AMOUNT
    _, _, crit = _search_parts(e[1])
    if len(crit) == 2 and crit[1] == (('ds2', 3), 2, None):
        return "SEARCH total of the items' value (field 3): no trigger reads an item's price"
    try:
        search_formula(e[1], env, chunk)
    except Untranslatable as why:
        return str(why)
    return None


def _rand(e):
    """RAND(n) -> number of outcomes (GPL RAND n = 0..n inclusive, yuan-ti BorlandRandom.Range)."""
    if e[0] == 'call' and e[1].name == 'RAND' and e[1].args and e[1].args[0][0] == 'num':
        return e[1].args[0][1] + 1
    return None


def case_test(value, case, env, chunk):
    """The test of one case of a switch, `value == case`. The last value of a RAND is always true: a switch reaches it
    only if all others failed. A lone IF does not (DS1 GPL 55@0x02f4), so formula() knows nothing of this."""
    e, c = unwrap(value), static(case, env, chunk)
    if RAND_CMP and e[0] == 'var' and e[1] != 'gname' and env.get(var_key(e, chunk)) is OPAQUE:
        e = unwrap(env.get(f'_randx{var_key(e, chunk)}', e))
    n = _rand(e)
    if (GAME, chunk) in COMPUTED_ROLL_SWITCH and e[0] == 'call' and e[1].name == 'RAND' and isinstance(c, int) and c > 0 \
            and not isinstance(static(e[1].args[0], env, chunk), int):
        left = ('call', gplir.Instr(e[1].addr, e[1].op, 'RAND', [('bin', (e[1].args[0], '-', ('num', c)))]))
        return ('bin', (left, '==', ('num', 0)))
    return ('num', 1) if n and isinstance(c, int) and c >= n - 1 else ('bin', (value, '==', case))


# A switch on RAND(v), v known only to the game, rolls anew for each case. Its cases are 0, 1, ..: once 0..c-1 have failed,
# the roll is c with chance 1 in v-c+1, which is RAND(v-c) == 0. The only one in both games: what comes out of the grave
# mouth (DS2 GPL 311@0x00be). Until 2026-12-28 nobody came in one of four first visits, where RAND(1) has to be 0 or 1.
COMPUTED_ROLL_SWITCH = {('ds2', 311)}


def rand_test(n, op, c):
    """`r op c` for r uniform on 0..n-1 (one RAND roll) -> RandomNum / RandomNumGT / RandomNumLT, or a
    constant where every outcome agrees. RandomNumGT(n,k) is `roll % n > k - 1`, RandomNumLT(n,k) `< k - 1`
    (GameScript::RandomNumGT/LT), so `r < c` is RandomNumLT(n, c + 1) and `r > c` RandomNumGT(n, c + 1)."""
    if op == '<=':
        op, c = '<', c + 1
    elif op == '>=':
        op, c = '>', c - 1
    if op == '<':
        return ('const', False) if c <= 0 else ('const', True) if c >= n else ('lit', f'RandomNumLT({n},{c + 1})')
    if op == '>':
        return ('const', True) if c < 0 else ('const', False) if c >= n - 1 else ('lit', f'RandomNumGT({n},{c + 1})')
    eq = ('const', False) if not 0 <= c < n else ('lit', f'RandomNum({n},{c + 1})')
    return eq if op == '==' else simplify(('not', eq))


def rand_cmp_formula(l, op, r, env, chunk):
    """`RAND(m) [+/- k] op x` (either side) with x a static number, or a variable whose every value is known
    (VAR_VALUES: DS1 GPL 98@0x000b `RAND(99) < gnum[77]`, the encounter chance each MAS sets) -> formula,
    else None. `==` is formula()'s."""
    if not RAND_CMP:
        return None
    rl = rand_linear(l, env, chunk)
    if rl is None:
        rl = rand_linear(r, env, chunk)
        if rl is None:
            return None
        l, op, r = r, _FLIP[op], l
    n, base = rl
    if op == '==' or n < 2:
        return None
    RAND_HIT[0] = True
    c = static(r, env, chunk)
    if isinstance(c, int) and not isinstance(c, bool):
        return rand_test(n, op, c - base)
    u = unwrap(r)
    vals = VAR_VALUES.get(var_key(u, chunk)) if u[0] == 'var' and u[1] in _SCAN_KINDS else None
    if not vals or len(vals) > MAX_VAR_VALUES or env.get(var_key(u, chunk)) is OPAQUE:
        return None
    return simplify(('or', [('and', [_cmp(u, '==', v, chunk), rand_test(n, op, v - base)]) for v in sorted(vals)]))


# GET_STATUS(obj): the object's condition. Every DS1 use compares it with 2/3 (`> 2` where the text says
# the NPC was killed, `< 3` where it still acts: GPL 76@0x0100 "Thank you for ... killing Dakaren", GPL 203
# "Loyal subjects! Kill these miserable adventurers!"), so 3 and up is dead. The port's creatures are only
# alive or dead: alive reads as 0, dead as 3.
STATUS_ALIVE, STATUS_DEAD = 0, 3


def status_cmp_formula(s, op, c, env, chunk):
    """GET_STATUS(obj) op c (c static) -> Dead(obj) / !Dead(obj) / a constant, else None."""
    o = obj_ref(s[1].args[0], env, chunk) if s[1].args else None
    if o is None:
        return None
    alive, dead = _CMP[op](STATUS_ALIVE, c), _CMP[op](STATUS_DEAD, c)
    if alive == dead:
        return ('const', alive)
    f = ('lit', f'Dead({o})')
    return f if dead else ('not', f)


class _Simple(tuple):
    """A formula node simplify() already returned: equal to, hashed and printed like the plain tuple, and
    returned as is when simplified again. Path conditions are built as simplify(('and', [path, g])) over and
    over, and re-walking the simplified path each time was most of the build's time (faster-builds)."""
    __slots__ = ()


# RandomNum(n,k) is `RandomNumValue % n == k - 1`, and GemRB rolls RandomNumValue once per script pass, so
# within one conjunction it is an equality fact on the variable "roll mod n" (key: the bare n, never quoted
# like a Global's key): RandomNum(n,k) implies !RandomNum(n,j), and RandomNum(n,j) & RandomNum(n,k) is
# false (dialog-random-negation-prune). Different n stay separate variables.
_RANGE_LIT = re.compile(r'(Global|GlobalGT|GlobalLT|RandomNum)\(("[^"]*","[^"]*"|\d+),(-?\d+)\)$')
_RANGE_OP = {'Global': '==', 'GlobalGT': '>', 'GlobalLT': '<', 'RandomNum': '=='}
_RANGE_NOT = {'==': '!=', '!=': '==', '>': '<=', '<=': '>', '<': '>=', '>=': '<'}
_range_cache = {}


def _range_fact(p):
    """Literal -> (var key, op, int) for a (negated) Global/GlobalGT/GlobalLT/RandomNum trigger, else None."""
    neg = p[0] == 'not'
    if neg:
        p = p[1]
    if p[0] != 'lit':
        return None
    t = p[1]
    r = _range_cache.get(t, 0)
    if r == 0:
        m = _RANGE_LIT.match(t)
        r = _range_cache[t] = (m[2], _RANGE_OP[m[1]], int(m[3])) if m else None
    if r is None or not neg:
        return r
    return (r[0], _RANGE_NOT[r[1]], r[2])


def _range_dom(facts):
    """[(op, c)] on one integer var -> (lo, hi, excluded) with None for an open end, or None if empty."""
    lo = hi = None
    excl = set()
    for op, c in facts:
        if op == '!=':
            excl.add(c)
            continue
        if op in ('==', '>', '>='):
            v = c + 1 if op == '>' else c
            lo = v if lo is None else max(lo, v)
        if op in ('==', '<', '<='):
            v = c - 1 if op == '<' else c
            hi = v if hi is None else min(hi, v)
    while lo is not None and lo in excl:
        lo += 1
    while hi is not None and hi in excl:
        hi -= 1
    if lo is not None and hi is not None and lo > hi:
        return None
    return lo, hi, excl


def _range_holds(dom, op, c):
    """Every value of dom satisfies `v op c`."""
    lo, hi, excl = dom
    if op == '==':
        return lo == hi == c
    if op == '!=':
        return c in excl or (lo is not None and c < lo) or (hi is not None and c > hi)
    if op in ('<', '<='):
        return hi is not None and (hi < c if op == '<' else hi <= c)
    return lo is not None and (lo > c if op == '>' else lo >= c)


def _fold_ranges(parts):
    """Conjunction parts -> parts without the Global/GlobalGT/GlobalLT literals (and OR members) that the other
    literals on the same variable decide; None when they contradict. Returns `parts` itself if nothing changes
    (range-condition-folding)."""
    facts = {}                                # var key -> [(index, op, c)] of the single-literal parts
    ors = False
    for i, p in enumerate(parts):
        r = _range_fact(p)
        if r:
            facts.setdefault(r[0], []).append((i, r[1], r[2]))
        elif p[0] == 'or':
            ors = True
    if not facts or not ors and len(facts) == len(parts):     # one fact per variable: nothing decides another
        return parts
    drop = set()
    doms = {}
    for key, fs in facts.items():
        if len(fs) == 1 and not ors:
            continue
        dom = _range_dom([(op, c) for _, op, c in fs])
        if dom is None:
            return None
        for i, op, c in fs:                   # greedy: each drop keeps the conjunction equivalent
            rest = [(o, v) for j, o, v in fs if j != i and j not in drop]
            if rest and _range_holds(_range_dom(rest), op, c):
                drop.add(i)
        doms[key] = dom
    out = []
    for i, p in enumerate(parts):
        if i in drop:
            continue
        if p[0] == 'or':
            members = []
            for q in p[1]:
                r = _range_fact(q)
                if r and r[0] in doms:
                    if _range_holds(doms[r[0]], r[1], r[2]):
                        break                 # one member always true: the OR is
                    if _range_holds(doms[r[0]], _RANGE_NOT[r[1]], r[2]):
                        continue              # always false: drop the member
                members.append(q)
            else:
                if not members:
                    return None
                if len(members) != len(p[1]):
                    drop.add(i)
                    out.append(members[0] if len(members) == 1 else ('or', members))
                    continue
                out.append(p)
                continue
            drop.add(i)
            continue
        out.append(p)
    return out if drop else parts


def simplify(f):
    if type(f) is _Simple:
        return f
    if f[0] in ('and', 'or'):                              # path conditions: see _FORMULA_CACHE
        parts = f[1]
        if len(parts) != 2:
            t = formula_text(f)
            return _cached(('simplify', t), lambda: _simplify_kept(f, t))
        a, b = parts                                       # mostly `path and test`: see _PAIR_CACHE
        key = (f[0], id(a), id(b))
        hit = _PAIR_CACHE.get(key)
        if hit is not None:
            return hit[2]
        r = _join(a, b) if f[0] == 'and' and not FACING_FOLD else None
        if r is None:
            t = formula_text(f)
            r = _cached(('simplify', t), lambda: _simplify_kept(f, t))
        elif len(_PAIR_CACHE) >= 2 * FORMULA_CACHE_MAX:
            _FORMULA_CACHE.clear()
            _PAIR_CACHE.clear()
        _PAIR_CACHE[key] = (a, b, r)
        return r
    return _simplify(f)


# What _join needs to know of a simplified condition, by identity (the entry pins it): (it, bit masks of its conjuncts,
# of their negations, of the variables its one-literal conjuncts fix, of those and the ones OR members test, any cell
# test). _BITS numbers the conjuncts' texts and the variables.
_CONJUNCTS = {}
_BITS = {}
BITS_MAX = 4096


def _bit(x):
    return 1 << _BITS.setdefault(x, len(_BITS))


def _conjuncts(f):
    hit = _CONJUNCTS.get(id(f))
    if hit is not None and hit[0] is f:
        return hit
    k = f[0]
    if k == 'const' or k != 'lit' and type(f) is not _Simple:
        return None
    keys = negs = facts = tested = 0
    cell = False
    for p in f[1] if k == 'and' else (f,):
        keys |= _bit(formula_text(p))
        negs |= _bit(formula_text(p[1]) if p[0] == 'not' else f"('not', {formula_text(p)})")
        if p[0] == 'or':
            for r in map(_range_fact, p[1]):
                if r:
                    tested |= _bit((r[0],))
            continue
        r = _range_fact(p)
        if r:
            facts |= _bit((r[0],))
        lit = p[1] if p[0] == 'not' else p
        cell = cell or lit[0] == 'lit' and lit[1].startswith('Global("DSC')
    hit = _CONJUNCTS[id(f)] = f, keys, negs, facts, tested | facts, cell
    return hit


def _join(a, b):
    """simplify(('and', [a, b])) of two simplified conditions that say nothing about each other: no conjunct in both,
    none negated in the other, no variable that one fixes and the other tests, no cell test in both. _simplify then
    folds nothing, for neither had anything left to fold. None: they may meet (or one is a constant). Path conditions
    grow by one such test at a time, and simplifying them whole took over half of DS2 GPL 137's build."""
    if len(_CONJUNCTS) >= FORMULA_CACHE_MAX or len(_BITS) >= BITS_MAX:       # keeps the masks short
        _CONJUNCTS.clear()
        _BITS.clear()
    x, y = _conjuncts(a), _conjuncts(b)
    if x is None or y is None:
        return None
    _, keys, negs, facts, tested, cell = x
    _, keys2, negs2, facts2, tested2, cell2 = y
    if cell and cell2 or facts & tested2 or facts2 & tested or keys & keys2 or negs & keys2:
        return None
    f = _Simple(('and', (a[1] if a[0] == 'and' else [a]) + (b[1] if b[0] == 'and' else [b])))
    ta, tb = formula_text(a), formula_text(b)
    if len(_TEXT_CACHE) >= FORMULA_CACHE_MAX:
        _TEXT_CACHE.clear()
    _TEXT_CACHE[id(f)] = (f, f"('and', [{ta[9:-2] if a[0] == 'and' else ta}, {tb[9:-2] if b[0] == 'and' else tb}])")
    _CONJUNCTS[id(f)] = f, keys | keys2, negs | negs2, facts | facts2, tested | tested2, cell or cell2
    return f


# simplify results by formula text that survive _FORMULA_CACHE's clears: a big dialog has a few hundred thousand
# distinct path conditions, so at FORMULA_CACHE_MAX the clears made it simplify each one ~10 times (DS2 S137DD86:
# 3.35 M misses for 346 k texts; ds2-huge-dialog-build-time). Used only while COMPLEMENT is empty: simplify is then
# a pure function of the text, so a kept result equals the recomputed one. COMPLEMENT only grows within a
# formula_scope, so once it has an entry the kept results are dropped and no longer used.
_SIMPLIFY_KEPT = {}
SIMPLIFY_KEPT_MAX = 2000000


def _simplify_kept(f, t):
    if COMPLEMENT:
        _SIMPLIFY_KEPT.clear()
        return _simplify(f)
    r = _SIMPLIFY_KEPT.get(t)
    if r is None:
        r = _simplify(f)
        if len(_SIMPLIFY_KEPT) >= SIMPLIFY_KEPT_MAX:
            _SIMPLIFY_KEPT.clear()
        _SIMPLIFY_KEPT[t] = r
    return r


FACING_FOLD = False      # set with the first DS1 facing test (walker_facing_formula): no formula has one before it
_ALL_ORIENT = frozenset(range(16))
_ORIENT_LIT = re.compile(r'IsRotation\((.*),(\d+)\)')


def _orient_set(f):
    """A formula of IsRotation tests of one object only -> (object, the orientations that pass it), else None."""
    if f[0] == 'lit':
        m = _ORIENT_LIT.fullmatch(f[1])
        return (m[1], frozenset((int(m[2]),))) if m else None
    if f[0] == 'not':
        s = _orient_set(f[1])
        return s and (s[0], _ALL_ORIENT - s[1])
    if f[0] in ('and', 'or'):
        sets = []
        for q in f[1]:
            s = _orient_set(q)
            if s is None or sets and s[0] != sets[0][0]:
                return None
            sets.append(s)
        vals = [s[1] for s in sets]
        return sets[0][0], (frozenset.union if f[0] == 'or' else frozenset.intersection)(*vals)
    return None


def _fold_facing(k, parts):
    """The IsRotation tests of one object among the parts of an and/or as one test (GPL 28@0x06bc
    `facing < 4 || facing > 0` holds always; its ELSE and the paths behind it were 16 runtime tests each and
    used up the branch budget) -> parts, or None: an `and` that never, an `or` that always holds."""
    sets, at = {}, {}
    for i, p in enumerate(parts):
        s = _orient_set(p)
        if s:
            at.setdefault(s[0], []).append(i)
            old = sets.get(s[0])
            sets[s[0]] = s[1] if old is None else (old & s[1] if k == 'and' else old | s[1])
    out, drop = {}, set()
    for obj, idx in at.items():
        if len(idx) < 2:
            continue
        hit = sets[obj]
        if hit == (frozenset() if k == 'and' else _ALL_ORIENT):
            return None
        lits = lambda ns: [('lit', f'IsRotation({obj},{o})') for o in sorted(ns)]
        if k == 'or':
            new = lits(hit)
        elif len(hit) > 8:
            new = [('not', q) for q in lits(_ALL_ORIENT - hit)]
        else:
            new = lits(hit) if len(hit) == 1 else [_Simple(('or', lits(hit)))]
        out[idx[0]] = new
        drop.update(idx)
    if not out:
        return parts
    return [q for i, p in enumerate(parts) for q in out.get(i, () if i in drop else (p,))]


CELL_LIT = re.compile(r'Global\("(DSC(M|\d+)?[XYB]_\w+)","(?:GLOBAL|LOCALS)",1\)')


def _covers(a, b):
    """Every cell of bounds `b` is in bounds `a`."""
    return all(a[k] is None or b[k] is not None and (b[k] >= a[k] if k % 2 == 0 else b[k] <= a[k]) for k in range(4))


def _apart(a, b):
    """No cell is in both bounds."""
    m = meet(a, b)
    return any(m[k] is not None and m[k + 1] is not None and m[k] > m[k + 1] for k in (0, 2))


def _fold_cells(parts, is_or):
    """The dialog cell tests (CELL_VAR literals) among the parts of an 'and' (is_or: of an 'or', folded as the
    'and' of the negated parts): one creature stands in one cell, so inside two boxes that share no cell is false
    (-> None), and a test another one implies is dropped. The same list when nothing changes."""
    cells = {}                                             # whose cell -> [(index, inside, bounds)]
    for i, p in enumerate(parts):
        lit, inside = (p[1], is_or) if p[0] == 'not' else (p, not is_or)
        if lit[0] == 'lit' and lit[1].startswith('Global("DSC'):
            m = CELL_LIT.fullmatch(lit[1])
            if m and CELL_VAR.fullmatch(m.group(1)):
                cells.setdefault(m.group(2), []).append((i, inside, cell_var_bounds(m.group(1))))
    drop = set()
    for tests in cells.values():
        for n, (i, inside, b) in enumerate(tests):
            for j, inside2, b2 in tests[n + 1:]:
                if inside and inside2:
                    if _apart(b, b2):
                        return None
                    if _covers(b, b2) or _covers(b2, b):
                        drop.add(i if _covers(b, b2) else j)
                elif not inside and not inside2:
                    if _covers(b, b2) or _covers(b2, b):
                        drop.add(j if _covers(b, b2) else i)
                else:
                    (within, _), (out, k) = ((b, i), (b2, j)) if inside else ((b2, j), (b, i))
                    if _covers(out, within):
                        return None
                    if _apart(out, within):
                        drop.add(k)
    return [p for i, p in enumerate(parts) if i not in drop] if drop else parts


def _simplify(f):
    k = f[0]
    if k in ('and', 'or'):
        parts = []
        for p in map(simplify, f[1]):
            if p[0] == 'const':
                if (k == 'and') != p[1]:      # and+False / or+True short-circuit
                    return _Simple(('const', k == 'or'))
                continue
            parts.extend(p[1] if p[0] == k else [p])
        uniq = []
        for p in parts:                   # dedupe (order kept)
            if p not in uniq:
                uniq.append(p)
        parts = uniq
        for p in parts:                   # x & !x -> False ; x | !x -> True
            if p[0] == 'not' and p[1] in parts:
                return _Simple(('const', k == 'or'))
        if len(parts) > 1:
            folded = _fold_cells(parts, k == 'or')
            if folded is None:
                return _Simple(('const', k == 'or'))
            if folded is not parts:
                return simplify((k, folded))
        if k == 'and' and len(parts) > 1:
            folded = _fold_ranges(parts)
            if folded is None:
                return _Simple(('const', False))
            if folded is not parts:
                return simplify(('and', folded))
        if FACING_FOLD and len(parts) > 1:
            parts = _fold_facing(k, parts)
            if parts is None:
                return _Simple(('const', k == 'or'))
        if not parts:
            return _Simple(('const', k == 'and'))
        return simplify(parts[0]) if len(parts) == 1 else _Simple((k, parts))
    if k == 'not':
        p = simplify(f[1])
        if p[0] == 'const':
            return _Simple(('const', not p[1]))
        if p[0] == 'not':
            return simplify(p[1])
        if p[0] == 'and' and COMPLEMENT:
            texts = [formula_text(q) for q in p[1]]
            have = set(texts)
            for group, comp in COMPLEMENT.items():
                if group <= have:          # !(rest & group) == !rest | comp (exclusive_cases)
                    rest = [q for q, t in zip(p[1], texts) if t not in group]
                    return simplify(('or', [('not', ('and', rest)), comp]) if rest else comp)
        if p[0] in ('and', 'or'):         # De Morgan
            return simplify(('or' if p[0] == 'and' else 'and', [('not', q) for q in p[1]]))
        return _Simple(('not', p))
    return f


def to_triggers(f):
    """Formula -> IE trigger text (CNF with OR(n)); None for 'always'; raises if 'never'.
    Cached by formula text: writing a big dialog asks for the same few conditions ~100,000 times."""
    failed, r = _cached(('triggers', formula_text(f)), lambda: _try_triggers(f))
    if failed:
        raise Untranslatable(*r)
    return r


def _try_triggers(f):
    try:
        return False, _to_triggers(f)
    except Untranslatable as e:
        return True, e.args


def _to_triggers(f):
    f = simplify(f)
    if f[0] == 'const':
        if f[1]:
            return None
        raise Untranslatable('condition is statically false')
    clauses = cnf(f)
    if FACING_FOLD:                               # a clause every orientation passes (see _fold_facing) says nothing
        clauses = [c for c in clauses if len(c) < 2 or not any(map(_orient_set, c))
                   or simplify(('or', list(c))) != ('const', True)]
    if clauses == []:
        return None
    lines = []
    for c in clauses:
        lits = [_lit(x) for x in c]
        if len(lits) > 1:
            lines.append(f'OR({len(lits)})')
        lines.extend(lits)
    return '\r\n'.join(lines)


MAX_CLAUSES = 64


class CnfBudget(Exception):
    """cnf() did more than CNF_WORK's limit of work (clause length squared, summed over norm() calls) (DialogBuilder.merge_alts on dialog cell tests)."""


CNF_WORK = [0, None]              # [work, limit or None]: set around one cnf_ok() by merge_alts


# cnf() works on numbered literals: a literal's id is even and its negation's the next odd one, a clause is
# (length, ids in order, their bit mask, the mask of their negations). Subsets and `x | !x` are then integer tests,
# where tuples of formulas had to be hashed and compared (DS2 G2090001: 41 of 65 s; translator-speed).
_CNF_CACHE = {}                   # formula text -> (clauses, None | the Untranslatable's args, its work)
_LIT_IDS = {}                     # literal formula -> id
_LITS = []                        # id -> literal formula
_LIT_VALUES = []                  # id -> (variable in upper case, value) of a `Global(..)` literal, else None


def _lit_id(f):
    i = _LIT_IDS.get(f)
    if i is None:
        base = f[1] if f[0] == 'not' else f
        i = len(_LITS)
        for x in (base, ('not', base)):
            m = x[0] == 'lit' and _GLOBAL_EQ.match(x[1])
            _LIT_IDS[x] = len(_LITS)
            _LITS.append(x)
            _LIT_VALUES.append((m[1].upper(), int(m[2])) if m else None)
        i = _LIT_IDS[f]
    return i


LITS_MAX = 4096


def _limit_lits():
    """Outside formula_scope (scripts) the numbers grow with the whole build: start again before the masks get long.
    Only between conversions: a running one holds numbers."""
    if len(_LITS) > LITS_MAX:
        for x in (_CNF_CACHE, _LIT_IDS, _LITS, _LIT_VALUES):
            x.clear()


def cnf(f):
    """Simplified formula -> CNF clauses [[literal formula]] (OR over AND distributed; tautologies and
    subsumed clauses dropped). [] = always true; raises Untranslatable when it grows too big."""
    _limit_lits()
    return [[_LITS[i] for i in c[1]] for c in _clauses(f)]


def _clauses(f):
    """cnf(f) in numbered literals. The result is shared (cached): callers must not mutate it.
    And/or nodes are cached by formula text with the CNF_WORK they cost (merge_alts on DS2 G2090001 converts
    the same sub-formulas millions of times; ds2-huge-dialog-build-time). A hit adds that work again, so a
    budget is exceeded exactly where the uncached conversion would have exceeded it."""
    k = f[0]
    if k not in ('and', 'or'):
        if k == 'const':
            if f[1]:
                return []
            raise Untranslatable('condition is statically false')
        i = _lit_id(f)
        return [(1, (i,), 1 << i, 1 << (i ^ 1))]
    key = formula_text(f)
    hit = _CNF_CACHE.get(key)
    if hit is None:
        start = CNF_WORK[0]
        try:
            hit = (_cnf_and(f[1]) if k == 'and' else _cnf_or(f[1]), None)
        except Untranslatable as ex:
            hit = (None, ex.args)
        hit += (CNF_WORK[0] - start,)                      # CnfBudget is not cached: it propagates
        if len(_CNF_CACHE) >= FORMULA_CACHE_MAX:
            _CNF_CACHE.clear()
        _CNF_CACHE[key] = hit
    else:
        _cnf_work(hit[2])
    if hit[1] is not None:
        raise Untranslatable(*hit[1])
    return hit[0]


def _cnf_work(n):
    CNF_WORK[0] += n
    if CNF_WORK[1] is not None and CNF_WORK[0] > CNF_WORK[1]:
        raise CnfBudget()


def _clause_len(c):
    return c[0]


def _norm(clauses):
    """`clauses` (none with x | !x), shortest first, without those that contain another one."""
    kept, masks, units = [], [], 0                         # units: all the one-literal clauses' masks in one
    for c in sorted(clauses, key=_clause_len):
        s = c[2]
        if s & units:
            continue
        if c[0] == 1:
            units |= s
            kept.append(c)
            continue
        for m in masks:
            if m & s == m:
                break
        else:
            kept.append(c)
            masks.append(s)
    if len(kept) > MAX_CLAUSES:
        raise Untranslatable('condition too big for CNF')
    return kept


def _cnf_and(parts):
    clauses = [c for p in parts for c in _clauses(p)]
    _cnf_work(sum([c[0] * c[0] for c in clauses]) + 1)
    return _norm(clauses)


def _cnf_or(parts):
    acc = [(0, (), 0, 0)]
    for p in parts:
        pc = _clauses(p)
        if not pc:
            return []                                      # one disjunct always true
        la, lc = [a[0] for a in acc], [c[0] for c in pc]
        # the clause lengths squared over all pairs
        _cnf_work(len(pc) * sum([n * n for n in la]) + 2 * sum(la) * sum(lc) + len(acc) * sum([n * n for n in lc]) + 1)
        out = []
        for a in acc:
            _, ids, mask, neg = a
            for c in pc:
                if mask & c[3]:
                    continue                               # x | !x
                if mask & c[2]:
                    new = ids + tuple([i for i in c[1] if not mask >> i & 1])
                else:
                    new = ids + c[1]
                out.append((len(new), new, mask | c[2], neg | c[3]))
        acc = _norm(out)
        if len(acc) * max(1, len(pc)) > MAX_CLAUSES * 4:
            raise Untranslatable('condition too big for CNF')
    return acc


def unsat(f, txt=None):
    """True if the CNF of f has a clause whose literals all contradict its one-literal clauses
    (`!A & !B & (A | B)`). A unit `Global(X,S,a)` also falsifies `Global(X,S,b)` for b != a, so
    `Global(X,S,2) & Global(X,S,0)` is caught. Unit resolution only: False means 'not shown
    contradictory'.
    `txt`: repr(f), when the caller has it already."""
    return _cached(('unsat', txt or formula_text(f)), lambda: _unsat(f))


def cnf_ok(f):
    """cnf(f) does not raise Untranslatable."""
    return _cached(('cnf_ok', formula_text(f)), lambda: _cnf_ok(f))


# unsat / cnf_ok results by formula text: DialogBuilder.merge_alts asks about the same few thousand path
# conditions hundreds of thousands of times per dialog (DS2 S0465BEF: 288,838 unsat calls, 2,291 distinct;
# ds2-region01-dialog-cost). simplify depends on COMPLEMENT too, so each dialog job gets its own (formula_scope).
_FORMULA_CACHE = {}
FORMULA_CACHE_MAX = 200000
# simplify(('and'|'or', [a, b])) by the identity of a and b: the entry pins both, so their ids cannot be reused.
# It spares building the text (98 of 100 calls in DS2 G0460001). Cleared with _FORMULA_CACHE, so a hit is a result
# that cache still holds: with COMPLEMENT a later one could differ.
_PAIR_CACHE = {}


def _cached(key, compute):
    r = _FORMULA_CACHE.get(key)
    if r is None:
        if len(_FORMULA_CACHE) >= FORMULA_CACHE_MAX or len(_PAIR_CACHE) >= 2 * FORMULA_CACHE_MAX:
            _FORMULA_CACHE.clear()
            _PAIR_CACHE.clear()
        r = _FORMULA_CACHE[key] = compute()
    return r


# repr(f) by object identity: the simplify cache hands back the same object for equal path conditions, so
# merge_alts sees the same few thousand objects again and again. The entry pins f, so its id cannot be reused.
_TEXT_CACHE = {}


def formula_text(f):
    """repr(f), cached by identity (formulas are never mutated once built)."""
    e = _TEXT_CACHE.get(id(f))
    if e is not None and e[0] is f:
        return e[1]
    if len(f) == 2 and f[0] in ('and', 'or') and type(f[1]) is list:
        # a fresh and/or of known parts (cond_of, merge_alts): the same text as repr, from the parts' texts
        texts, get = [], _TEXT_CACHE.get
        for x in f[1]:
            e = get(id(x))
            texts.append(e[1] if e is not None and e[0] is x else formula_text(x))
        t = f"('{f[0]}', [{', '.join(texts)}])"
    else:
        t = repr(f)
    if len(_TEXT_CACHE) >= FORMULA_CACHE_MAX:
        _TEXT_CACHE.clear()
    _TEXT_CACHE[id(f)] = (f, t)
    return t


def reset_formulas():
    """Empty formula state (formula_scope): for a dialog job, and for each try of one (driver._start_try)."""
    global COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE, _CNF_CACHE, _SIMPLIFY_KEPT, _LIT_IDS, _LITS, _LIT_VALUES, \
        _PAIR_CACHE, _CONJUNCTS, _BITS
    COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE, _CNF_CACHE, _SIMPLIFY_KEPT = {}, {}, {}, {}, {}
    _LIT_IDS, _LITS, _LIT_VALUES = {}, [], []              # numbered per try: short bit masks
    _PAIR_CACHE, _CONJUNCTS, _BITS = {}, {}, {}


class formula_scope:
    """`with formula_scope():` one dialog job (driver._build_one_serial, driver._worker_build_dialog) runs on
    empty COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE and _CNF_CACHE, and the caller's are back afterwards. COMPLEMENT
    (exclusive_cases) changes what simplify returns and _FORMULA_CACHE keeps those results; a cached cnf_ok
    also skips dlgbuild's MAX_CELL_CNF budget. Shared, they carried facts from one dialog into the next ones
    in that process, so a pool worker and the serial build saw different ones (dialog-job-recording-gaps)."""
    def __enter__(self):
        global COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE, _CNF_CACHE, _SIMPLIFY_KEPT, _LIT_IDS, _LITS, _LIT_VALUES, \
            _PAIR_CACHE, _CONJUNCTS, _BITS
        self.saved = (COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE, _CNF_CACHE, _SIMPLIFY_KEPT, _LIT_IDS, _LITS,
                      _LIT_VALUES, _PAIR_CACHE, _CONJUNCTS, _BITS)
        reset_formulas()
        return self

    def __exit__(self, *exc):
        global COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE, _CNF_CACHE, _SIMPLIFY_KEPT, _LIT_IDS, _LITS, _LIT_VALUES, \
            _PAIR_CACHE, _CONJUNCTS, _BITS
        (COMPLEMENT, _FORMULA_CACHE, _TEXT_CACHE, _CNF_CACHE, _SIMPLIFY_KEPT, _LIT_IDS, _LITS,
         _LIT_VALUES, _PAIR_CACHE, _CONJUNCTS, _BITS) = self.saved
        return False


def _unsat(f):
    _limit_lits()
    try:
        clauses = _clauses(simplify(f))
    except Untranslatable as e:
        return str(e) == 'condition is statically false'
    false = 0                                              # the literals a unit contradicts
    value = {}                                             # (var, scope) -> value forced by a unit
    for c in clauses:
        if c[0] == 1:
            if c[2] & false:
                return True
            false |= c[3]
            v = _LIT_VALUES[c[1][0]]
            if v and value.setdefault(v[0], v[1]) != v[1]:
                return True                                # two units want different values
    for c in clauses:
        if c[0] == 1:
            continue
        left = c[2] & ~false
        if not left:
            return True
        if value:
            for i in c[1]:
                if left >> i & 1:
                    v = _LIT_VALUES[i]
                    if not v or value.get(v[0], v[1]) == v[1]:
                        break
            else:
                return True
    return False

_GLOBAL_EQ = re.compile(r'Global\(("[^"]*","[^"]*"),(-?\d+)\)$')


def _cnf_ok(f):
    _limit_lits()
    try:
        _clauses(f)
    except Untranslatable:
        return False
    return True


def _lit(f):
    if f[0] == 'lit':
        return f[1]
    if f[0] == 'not' and f[1][0] == 'lit':
        pre, _, t = f[1][1].rpartition('\r\n')       # nto_lit: the negation goes on the trigger, not its prefix
        return pre + '\r\n!' + t if pre else '!' + t
    raise Untranslatable('condition too complex for CNF')


def negate(f):
    return simplify(('not', f))


# ------------------------------------------------------------------ text helpers
def gpl_text(e):
    t = e[0]
    if t == 'num':
        return str(e[1])
    if t == 'str':
        return repr(e[1])
    if t == 'accum':
        return 'accum'
    if t == 'var':
        return f'{e[1]}[{e[2]}]'
    if t == 'name':
        return f'name(-{e[1]})'
    if t == 'field':
        return f'{e[1]}.{".".join(map(str, e[2]))}'
    if t == 'call':
        return f'{e[1].name}({", ".join(gpl_text(a) for a in e[1].args)})'
    if t == 'bin':
        return '(' + ' '.join(x if isinstance(x, str) else gpl_text(x) for x in e[1]) + ')'
    return str(e)


TEXT_CONTROLS = ('END', 'CLOSE', 'BOOK')     # text-window control strings (dlgbuild.control)
PLAYER_NAME_FIELD = 19             # obj_special(0x25) = gname[5] (active member); field 19 = its name


def print_text(e, env, chunk):
    """A PRINT_STRING argument -> text piece (unstripped). Names become <CHARNAME>, string variables tokens."""
    v = static(e, env, chunk)
    if isinstance(v, str):
        return '<CHARNAME>' if v == '<name>' else v
    if e[0] == 'var' and partymenu.is_member(env.get(var_key(e, chunk))):
        return f'<{PARTY_NAME_TOKEN}{env[var_key(e, chunk)][1]}>'      # a menu entry of GPL 165's party menu
    if e[0] == 'var' and e[1] == 'lstr' and (chunk, e[2]) in LOCAL_STR_CONST:
        return LOCAL_STR_CONST[(chunk, e[2])]
    if e[0] == 'var' and e[1] in ('gstr', 'lstr'):
        return '<' + token_name(e[1], e[2], chunk) + '>'
    if e[0] == 'field' and fpath(e) == (PLAYER_NAME_FIELD,) and (
            e[1] == ('special', 0x25) or e[1] == ('special', 0x26) and env.get('_reg6') == 'Player1'):
        return '<CHARNAME>'                    # the active member, or the member who set the handler off
    slot = party_slot_ref(e[1], env) if e[0] == 'field' and fpath(e) == (PLAYER_NAME_FIELD,) else None
    if slot:
        return f'<{PARTY_NAME_TOKEN}{slot[6:]}>'      # a GETPARTY loop's member: dlgbuild.party_name_tokens
    return '...'


PARTY_NAME_TOKEN = 'DSPCNAME'      # <DSPCNAMEn> = PlayerN's name, set by SetTokenObject (dlginst.ids 248)


def print_number(e, env, chunk):
    """A PRINT_NUMBER argument -> (text piece, token_var_or_None), or (None, None) when untranslatable.
    Static ints inline directly; mirrored variables become <VARNAME> backed by SetTokenGlobal."""
    e = unwrap(e)
    v = static(e, env, chunk)
    if isinstance(v, int) and not isinstance(v, bool):
        return str(v), None
    if e[0] == 'var':
        name = var_name(e[1], e[2], chunk)
        if name:
            return '<' + name + '>', name
    return None, None


def join_text(pieces):
    """DS text-window buffer: pieces appended as is (PRINT_NEWLINE pieces are '\\n'); trailing spaces of a
    line dropped."""
    text = ''.join(pieces)
    return '\n'.join(line.rstrip() for line in text.split('\n')).strip()


def instr_text(i):
    return f'{i.name}({", ".join(gpl_text(a) for a in i.args)})'


def obj_id(e, env, chunk):
    """GPL object expression -> its DS object id when statically known, else None."""
    e = unwrap(e)
    if e[0] == 'name':
        return e[1]
    if e[0] == 'var' and e[1] == 'gname':
        if env and env.get(f'_regid{e[2]}') is not None:
            return env[f'_regid{e[2]}'] or None            # 0: an attacker nothing names
        if e[2] == 6 and actor_unknown(env):
            return None
        if env and env.get(f'_reg{e[2]}'):
            return None                                # a register holding an object we only know as text
        if e[2] == 7 and env and env.get('_usewith_item') is not None:
            return env['_usewith_item']
        if e[2] in (6, 7) and env and env.get('_owner'):
            return env['_owner'][0]
        if e[2] == 7 and env and env.get('_click_gname7') and env.get('_click_owner') is not None:
            return env['_click_owner']                 # LOOK/USE click handler: the clicked object (bafbuild)
    return None


def obj_ref(e, env, chunk):
    """GPL object expression -> IE object specifier text, or None."""
    if e[0] == 'name':
        if env and env.get('_self_id') == e[1]:            # the owner took this id on this path (rename_actions)
            return 'Myself'
        return f'"{obj_script_name(e[1])}"'
    if e[0] == 'num' and e[1] == 32766:
        return 'Player1'
    if e[0] == 'var' and e[1] == 'gname':
        if env and env.get(f'_reg{e[2]}'):
            return env[f'_reg{e[2]}']
        if e[2] == 6 and (actor_unknown(env) or env and env.get('_regid6') == 0):
            return None                                    # an attacker nothing names: not the owner
        if e[2] in GNAME_OBJECT:
            return GNAME_OBJECT[e[2]]
    if e[0] == 'var' or (e[0] == 'call' and e[1].name == 'NAMETONUM'):
        oid = name_value(static(e, env or {}, chunk))     # a variable set from NAMETONUM(name): that object
        if oid is not None:
            return f'"{obj_script_name(oid)}"'
    # obj_special(0x20 + k).72 (the id of the object in gname[k]) used as an object: that object
    if e[0] == 'field' and e[1][0] == 'special' and fpath(e) == F_ID:
        return obj_ref(('var', 'gname', e[1][1] - 0x20), env, chunk)
    return None
