"""REQUEST 5 (TOGGLE_STATE) of scenery (task gpl-sites-ds2-requests).

Toggled scenery is a hidden ARE door per placed copy (doors.region_doors; copy k of object N is door DR<N + k * 32768>).
A response cannot test a door's state, so it sets a GLOBAL and the area script does the toggle:
  TQ<door> = 1          toggle that copy (a name stands for every copy: DS runs the request for each match)
  TQ<door> = 3          put it in its toggled state (a loop that passes the statement once per object, see LOOPS)
  DSTGCLK = 1           toggle the copy the party clicked last: DSCLK = its door number, set by the first block of
                        every toggled object's info point (and of the hidden actor that hosts its ATTACK)
  DSTN<who>_<object> = 1  toggle the copy nearest to creature <who> (P: Player1), what RANGE makes gname[8] (near)
Scenery whose trigger an actor hosts (a coffer that can be attacked) is an actor, toggled by its animation (actions).
"""
import re

import doors
from translate import core as C

CLICK, CLICKED = 'DSTGCLK', 'DSCLK'
MARK = 'CLICK'                          # in ctx.toggles: some script asks for the clicked copy

# (game, chunk, address) -> the objects whose click handlers reach the statement, where it means gname[7] (or gname[12]
# after SET_OTHER(gname[7])) and one dialog serves them all. From the CREATE_USE/LOOK/ATTACK_TRIGGER lines of the game:
# 101: USE 1017 of 3201, USE 1155 of 3202; 326: USE 142 of 5514; 38: USE 475 of 3511; 137: LOOK 1 of 2974 (4 elemental
# items); 16: USE 855 of the sarcophagi; 9: LOOK 958 of the statues; 313: the coffers' USE and ATTACK handlers;
# 267: the mine's lamps; 124: the relic statues; 87: USE 1 of the safes; 79: the fans; 303: LOOK 102 and USE 470 of 5874;
# 93: LOOK 830 of the chest 3145; 92: USE 1 of the chest 3143; 1: USE 2175 of 3307 and 3311 (GPL 1@0x00cf); 321: LOOK 1
# of 5863, which GPL 321@0x00f4 `RANGE(gname[5], name(-5863))` makes gname[8] just before. All are placed scenery with two
# resting pictures (doors.scenery_frames).
CLICK_SITES = {
    ('ds2', 101, 0x0461): (3201,), ('ds2', 101, 0x04f1): (3202,), ('ds2', 326, 0x0119): (5514,),
    ('ds2', 38, 0x023b): (3511,), ('ds2', 137, 0x0131): (2974,), ('ds2', 16, 0x059f): (1344, 3026),
    ('ds2', 9, 0x031c): (3090, 3091), ('ds2', 267, 0x0899): (5847,), ('ds2', 124, 0x0457): (3093, 3094, 3095, 3096),
    ('ds2', 303, 0x01fd): (5874,), ('ds2', 93, 0x03d3): (3145,), ('ds2', 92, 0x009d): (3143,),
    ('ds2', 1, 0x091a): (3307, 3311), ('ds2', 321, 0x0120): (5863,), ('ds2', 321, 0x0142): (5863,),
    ('ds2', 87, 0x0dbe): (5083, 5084), ('ds2', 79, 0x030d): tuple(range(1305, 1315)),
    **{('ds2', 313, a): (5866, 5867, 5868, 5869, 5870, 5871) for a in (0x09dc, 0x14a1, 0x14bb, 0x175c)}}

# (game, chunk, address) -> row of NEAR: gname[8] is what the RANGE or GET_LOS before the statement found, where the
# translator does not know the object by itself. Row: (creature, objects, DS cells it is looked for in; None: the nearest at any distance)
NEAR = [(277, (5829,), None),                       # GPL 287@0x010c RANGE(gname[6], name(-5829)): the ore cart worker
        (277, (5829,), 3),                          # GPL 295@0x00cf the same, only when RANGE < 3
        # GPL 206@0x01ac / 0x02c0: GET_LOS(gname[6], .., 6) of these: the curious creature opens and shuts a chest
        (116, (1220, 1221, 1222, 1223, 1212, 1217, 1218, 1219, 1211, 1191, 1192, 1193, 1194, 1195, 1196, 1197), 6),
        (116, (1233,), 6)]
NEAR_SITES = {('ds2', 287, 0x0112): 0, ('ds2', 295, 0x00df): 1,
              ('ds1', 206, 0x04b9): 2, ('ds1', 206, 0x04e7): 2, ('ds1', 206, 0x0576): 3}

# ... and GO to it
GO_NEAR = {('ds1', 206, 0x0507): 2, ('ds1', 206, 0x0591): 3}

# RANGE(gname[6], ..) in a creature's handler: near its owner, not near the party. GPL 265@0x00fd
NEAR_OWNER = {('ds2', 265, 0x011c)}

# GPL 94@0x02d3: lnum[3] runs from 5069 to 5071, always all three, and nothing else toggles them. The loop is one
# block per pass here, so each pass asks for the end state of all three.
LOOPS = {('ds2', 94, 0x02eb): (5069, 5070, 5071)}

# (game, chunk, address) -> why the statement changes nothing the player can see
NOTHING = {
    ('ds2', 89, 0x16bd): 'gnum[68] counts from 0 to 4 (GPL 89@0x1252, reset at 0x11c0), each with its own pot; no other '
                         'value reaches the statement'}
# GPL 28 looks (GET_LOS) for 1006-1012, 1940 and 2209-2215 only. 1006-1012 and 1940 are in no region and no script makes
# them; 2209-2215 stand in 33 and 34, and 67 is made or sent (GPL 191@0x1f3a, 210@0x0886, 200@0x0c32) in 3D, 3E only.
for _a in (0x0397, 0x03c5, 0x0454, 0x03e5, 0x046f):     # the last two: GO to what it found
    NOTHING['ds2', 28, _a] = ('creature 67 walks regions 3D and 3E, and none of the objects it looks for (1006-1012, 1940, '
                              '2209-2215) is there')


def ids(game):
    """Every object of the tables above, for doors.toggled_ids."""
    out = {o for k, v in {**CLICK_SITES, **LOOPS}.items() if k[0] == game for o in v}
    return out | {o for k, row in NEAR_SITES.items() if k[0] == game for o in NEAR[row][1]}


def _ref(name):
    return C.DoorRef(name, None, [], True, False)


def door_of(oid, k=0):
    return _ref(f'DR{doors.copy_oid(oid, k)}')


def var(door):
    from translate.actions import toggle_var
    return toggle_var(door)


def object_at(ins, chunk):
    """The object of a statement whose handlers all belong to one object, else None."""
    site = CLICK_SITES.get((C.GAME, chunk, ins.addr), ())
    return site[0] if len(site) == 1 else None


def found(ins, chunk, ctx):
    """The actions of a statement of LOOPS or NEAR_SITES, else None."""
    key = (C.GAME, chunk, ins.addr)
    if key in LOOPS:
        for o in LOOPS[key]:
            ctx.toggle(door_of(o))
        return [f'SetGlobal("{var(door_of(o))}","GLOBAL",3)' for o in LOOPS[key]]
    if key in NEAR_SITES:
        return near(ctx, *NEAR[NEAR_SITES[key]])
    return None


def _near_scope(who):
    return 'MYAREA' if C.GAME == 'ds1' and str(who) == '116' else 'GLOBAL'


def near(ctx, who, objects, reach):
    """Toggle the copy of one of `objects` nearest to `who`, at most `reach` DS cells away (None: anywhere)."""
    name = f'DSTN{who}_{objects[0]}'
    ctx.toggle(_ref(':'.join([name, str(who), str(reach or 0), *map(str, objects)])))     # blocks() reads it back
    return [f'SetGlobal("{name}","{_near_scope(who)}",1)']


def request(ins, chunk, ctx):
    """A statement on an object the path does not know -> (actions, note), else None."""
    key = (C.GAME, chunk, ins.addr)
    if key in NOTHING:
        return [], f'TOGGLE_STATE of a computed object; no effect: {NOTHING[key]}'
    if key in CLICK_SITES:
        pics = [o for o in CLICK_SITES[key] if o in ctx.toggle_sets()[0]]
        if not pics:
            return [], None                 # no second resting picture, see TOGGLE_STATE in actions.py
        if C.obj_ref(ins.args[1], {}, chunk) == 'Myself' and not any(ctx.door(o) for o in pics):
            for o in pics:                  # the speaker is one of them, an actor
                ctx.toggle_actor(o)
            from translate.actions import ANIMATION_ID_STAT, TOGGLE_ANIM_ADD
            return [f'ChangeStat(Myself,{ANIMATION_ID_STAT},{TOGGLE_ANIM_ADD},1)'], None
        return clicked(ctx), None
    return None


def clicked(ctx):
    ctx.toggle(_ref(MARK))
    return [f'SetGlobal("{CLICK}","GLOBAL",1)']


def of_door(ins, chunk, oid, door, ctx, env):
    """REQUEST 5 of object `oid`, toggled scenery with door `door`: every copy, or for a register one of them. gname[8]
    is the copy a RANGE before it found, unless it is the clicked object itself."""
    from translate.actions import owner_id
    copies = doors.copies_of(oid, ctx._doors)
    if len(copies) < 2:
        ctx.toggle(door)
        return [f'SetGlobal("{var(door)}","GLOBAL",1)']
    ref = C.unwrap(ins.args[1])
    if ref[0] == 'var':
        me = owner_id(('var', 'gname', 6), ctx)           # no env: the handler's owner, not who used it
        if ref[2] != 8 or oid in (me, env.get('_click_owner')):
            return clicked(ctx)
        return near(ctx, me if (C.GAME, chunk, ins.addr) in NEAR_OWNER and me else 'P', (oid,), None)
    refs = [ctx.door(o) for o in copies]
    for d in refs:
        ctx.toggle(d)
    return [f'SetGlobal("{var(d)}","GLOBAL",1)' for d in refs]


def _scenery(area):
    """{object: number of copies} of the toggled scenery in `area`."""
    out = {}
    for _w, grp, _t in getattr(area, 'door_groups', []):
        if grp[0].scenery:
            out[grp[0].oid % 32768] = out.get(grp[0].oid % 32768, 0) + 1
    return out


def tracks_click(ctx, area, oid):
    """Must the info points of `oid` in `area` tell which copy was clicked?"""
    return MARK in getattr(ctx, 'toggles', ()) and oid in _scenery(area)


def click_block(oid, k):
    """Top block of the info point of copy `k` of toggled scenery `oid`."""
    n = doors.copy_oid(oid, k)
    return (f'// copy {k} of object {oid} was clicked (toggles.py)\nIF\n  WalkedToTrigger([ANYONE])\nTHEN\n'
            f'  RESPONSE #100\n    SetGlobal("{CLICKED}","GLOBAL",{n})\n    Continue()\nEND\n\n')


def attack_blocks(ctx, area, oid):
    """The same for the hidden actors that take the ATTACKs on `oid` (one script for all copies)."""
    if not tracks_click(ctx, area, oid):
        return ''
    out = ''
    for k, r in enumerate(_boxes(ctx, area, oid, 3)):
        out += (f'// copy {k} of object {oid} was attacked (toggles.py)\nIF\n  AttackedBy([ANYONE],DEFAULT)\n'
                f'  Exists(Myself[{r}])\nTHEN\n'
                f'  RESPONSE #100\n    SetGlobal("{CLICKED}","GLOBAL",{doors.copy_oid(oid, k)})\n    Continue()\nEND\n\n')
    return out


def _boxes(ctx, area, oid, cells):
    """Area rectangles `cells` DS cells around each copy of `oid`, in ETAB order."""
    import areaproj
    P, d = areaproj.of(area, ctx.scale), cells * 16 * ctx.scale
    W, H = P.size()
    for x, y, _z, _fl, o in area.region.etab:
        if abs(o) == oid:
            px, py = P.to_px(x, y)
            yield '%d.%d.%d.%d' % (max(0, px - d), max(0, py - d), min(W, px + d), min(H, py + d))


def blocks(ctx, area):
    """The area script's blocks (after its own ones)."""
    asked = getattr(ctx, 'toggles', set())
    here, out, names = _scenery(area), '', set()

    def ask(o, k, cond, scope='GLOBAL'):
        names.add(f'DR{doors.copy_oid(o, k)}')
        return (f'IF\n{cond}THEN\n  RESPONSE #100\n    SetGlobal("{var(door_of(o, k))}","GLOBAL",1)\n'
                f'    SetGlobal("{{}}","{scope}",0)\nEND\n')
    if MARK in asked and here:
        out += '\n// REQUEST 5 (TOGGLE_STATE) of the scenery that was clicked (toggles.py)\n'
        for o in sorted(here):
            for k in range(here[o]):
                out += ask(o, k, f'  Global("{CLICK}","GLOBAL",1)\n'
                                 f'  Global("{CLICKED}","GLOBAL",{doors.copy_oid(o, k)})\n').format(CLICK)
        out += f'IF\n  Global("{CLICK}","GLOBAL",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("{CLICK}","GLOBAL",0)\nEND\n'
    for q, who, reach, *objects in sorted(n.split(':') for n in asked if n.startswith('DSTN')):
        objects = [int(o) for o in objects if int(o) in here]
        if not objects:
            continue
        out += f'\n// REQUEST 5 (TOGGLE_STATE) of the scenery next to {who} (toggles.py)\n'
        whom = 'Player1' if who == 'P' else f'"{C.obj_script_name(int(who))}"'
        scope = _near_scope(who)
        pending = f'  Global("{q}","{scope}",1)\n'
        checks = [f'  Exists({whom}[']
        if scope == 'MYAREA':
            # GPL 206 runs on the DSONE copy. Test its own box so room splitting
            # rebases the rectangle without polling DSIN flags from other houses.
            checks = []
            for actor in area.actors:
                if actor.get('oid') == int(who):
                    target = f'  NextTriggerObject("{actor.get("script_name") or C.obj_script_name(int(who))}")\n'
                    checks.append(target + '  Global("DSONE","LOCALS",1)\n' + target + '  Exists(Myself[')
        for cells in (n for n in (1, 2, 3, 6, 12, 24, 128) if int(reach) == 0 or n <= int(reach)):
            for o in objects:
                for k, r in enumerate(_boxes(ctx, area, o, cells)):
                    for check in checks:
                        out += ask(o, k, pending + check + f'{r}])\n', scope).format(q)
        out += f'IF\n{pending}THEN\n  RESPONSE #100\n    SetGlobal("{q}","{scope}",0)\nEND\n'
    for name in sorted({d['name'] for d in area.doors} & (asked | names)):
        q = var(_ref(name))
        out += f'\n// REQUEST 5 (TOGGLE_STATE) of scenery door {name}\n'
        for is_open, act in ((True, 'CloseDoor'), (False, 'OpenDoor')):
            out += (f'IF\n  Global("{q}","GLOBAL",1)\n  OpenState("{name}",{"TRUE" if is_open else "FALSE"})\n'
                    f'THEN\n  RESPONSE #100\n    SetGlobal("{q}","GLOBAL",0)\n    {act}("{name}")\nEND\n')
        if any(name == f'DR{o}' for k, v in LOOPS.items() if k[0] == C.GAME for o in v):
            out += (f'IF\n  Global("{q}","GLOBAL",3)\nTHEN\n  RESPONSE #100\n    SetGlobal("{q}","GLOBAL",0)\n'
                    f'    CloseDoor("{name}")\nEND\n')
    return out
