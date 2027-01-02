"""Stage A for scripts: GPL region init (MAS chunk) -> plaintext area script <src>/baf/<AREA>.baf.
Stage B (tools/plain/baf.py compile_dir) turns those into BCS.

Model
- DS runs a region's MAS chunk when the region is loaded: variable resets, trigger registration,
  calls into GPL functions. Here it becomes the first block(s) of the area script, guarded so it runs
  once per entry: !Global("DS_AREA","GLOBAL",1000+rid) & AreaCheckObject("<area>",Player1); the
  block sets DS_AREA. (OnCreation is not enough: GemRB keeps master areas loaded, so their
  OnCreation does not fire again on re-entry.)
- The code is executed symbolically (static environment, like dlgbuild). Each dynamic IF splits the
  path; every complete path becomes one block with the path condition (the conditions are mutually
  exclusive, so exactly one block runs). Conditions read the values from before the init, which is
  right: a variable written earlier on the path is in the static environment, and GemRB queues
  SetGlobal, so a runtime check in the same pass would see the old value anyway.
- Dynamic WHILE loops and untranslatable conditions are not run (TODO); untranslatable statements
  stay in the script as `// TODO` comments at their position, and go to todo/todo_rgnXX.txt.
- CREATE_TALKTO_TRIGGER for an actor placed in the region is already the ARE actor's dialog.

Move triggers (session 4)
- CREATE_MOVE_TILE_TRIGGER(x, y, off, chunk, gate) / CREATE_MOVE_BOX_TRIGGER(x, y, w, h, off, chunk, gate)
  seen while running the init are collected (also from called GPL functions). DS fires the handler
  when a party member steps onto a cell of the box. Each becomes an ARE proximity region (trapped,
  TRAP_RESET, invisible) whose script is the handler: `Entered(Player1)` + path condition.
  GemRB fires Entered once per entry into the polygon (IF_INTRAP), DS once per step: same for a
  one-cell trigger, fewer firings for a box walked across.
- Handlers that exits.py turned into travel regions (party TELEPORT elsewhere) become those regions' scripts
  and the regions lose their destination: GemRB then runs the script when the gathered party uses the exit.
- In a handler, gname[5..7] (active member / trigger object) -> LastTrigger. Text pages ->
  DisplayStringNoName(Myself,@id). A MENU needs a dialog: TODO, the path ends there.
"""
import collections, copy, itertools, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import areaproj, buildslots, gpl, gplir, exits, notes, objid, sidejob
from translate import core as C
from translate import actions as A
from translate import encounters as E
from translate import hostilesight
from translate import schedule as S
from translate import arith, byid, ds2req, endless, gamelevel, idvars, loops, metalwand, movelatch, onecall, partymenu, patrol, presence, \
    renameloop, toggles, tryhints
from translate import runtime as R
from translate.instances import alive_blocks
from translate.loops import INCDEC, cell_loop
from translate.dlgportraits import HELPER_LEAVES, default_pic, walk_after_helper, wrap_file

NOOP = {'SHOW_PIC', 'CLEAR_PIC', 'SOURCE_TRACE', 'SOURCE_LINE', 'LOG', 'LOCAL_SUB_TRACE', 'ENDIF',
        'WAIT', 'CONTINUE', 'STRING_END'}
MAX_STEPS = 4000
MAX_PATHS = 32
MAX_SWITCH_PATHS = 160  # ... of a unit that starts with a wide random switch (one path per case and more)
MAX_DEPTH = 5           # nested splits in one block (more: cut, continue next tick)
MAX_UNITS = 400         # resume points per script
MAX_CALLS = 12          # GPL call depth (recursive GPL functions)
# DS2 calls that never run inside themselves, (chunk, address) -> (chunk, return address) of the call that must not be on
# the stack. The walk could not tell and nested them to MAX_CALLS.
# GPL 123: 0x0117 sets gflag[67] first, and 0x00df calls it only while that is 0.
# GPL 245@0x0680 calls 256@0x037d while creature 562 is near; that transforms 562 (0x03ff), then calls 245 again.
NEVER_NESTED = {(123, 0x00DF): (123, 0x00E2), (245, 0x0680): (256, 0x04B0)}
DEAD_OWNER = '_dying'        # in a resume point's locals: the area script runs it for a dead owner (dying_cut)
GETXY_STATE = C.GETXY_KEYS   # actions GETXY
MAX_LOCAL_VARIANTS = 4  # resume points per address that differ only in carried lflag values (cut)
MAX_OBJECT_VARIANTS = 8 # ... in the objects a GPL picked before the cut (object_locals)
SAME_UNIT = object()     # cut's answer when the page would only resume at itself: the walk goes on
CELLS = '_cells'         # a resume point's entry with what an instruction ahead works on (cut, teleport_locals)
# Code whose cuts carry the creature of teleport_locals and not the numbers, which the script reads when it runs: GPL 197
# draws one of nine cells for the townsman it made (CLONE @0x0530) and sends him there (GOXY @0x0682). The evening's four filled
# MAX_LOCAL_VARIANTS, and by day the creature was lost with the numbers: he stood at the edge of the map
CELL_WHEN_IT_RUNS = {('ds2', 197): (0x0541, 0x06BA)}
CARRIED_REGS = (C.REG_OTHER, C.REG_OTHER1)
FIXED_REF = re.compile(r'(?:"[^"]+"|Player\d)$')     # an object that a later tick's script still means the same by
MAX_CELLS = 8           # InitBuilder.cell_choices: cells of one TELEPORT, a block each
PREFIX_MIN = 2          # InitBuilder.prefix: actions before a split that may become a block of their own
JOIN_FROM = 400_000     # InitBuilder.pick_joins: estimated BCS bytes of a handler/init from which joins are tried
JOIN_MAX = 10           # ... joins tried per handler (each kept one costs its paths a tick)
JOIN_GAIN = 0.9         # ... a join is kept only when the estimate drops below this share of the best so far
JOIN_BIG = 600_000      # ... while the best estimate is above this, JOIN_BIG_GAIN and up to JOIN_BIG_MAX tries
JOIN_BIG_GAIN = 0.99    #     (D2RG3E's init: after its first joins most save 1-5%)
JOIN_BIG_MAX = 60
# inits that must be over soon: no joins, whatever the size, and deeper splits. Each join or cut costs a pass, and D2RG33 took
# up to eight of them behind its loops (task ds2-rg33-init-slow)
FEW_PASSES = {'PD2RG33'}
FEW_DEPTH, FEW_PATHS = 9, 128
# inits whose IFs all run beside the path (InitBuilder.side_branch), so one pass does the work of the six that the
# branch budget cut them into: the screen is black until the last (task ds2-d2rg01-arrival-black-longer)
ONE_PASS = {'PD2RG01', 'PD2RG32', 'PD2RG36', 'PD2RG3B', 'PD2RG3D', 'PD2RG3E'}
# ... and what is known of an object, a register or a cell behind such an IF is forgotten there, as at a cut
ONE_SCRATCH = ('_reg', 'getxy', 'cell_ops', '_clock', '_sum', '_callv', '_copyu', '_randx', '_either')
ONE_PATHS = 512
MAX_WAYS = 8            # values of a variable behind such IFs (InitBuilder.ways)
# (game, chunk, address of the loop's test) -> loops over object ids whose passes all run at once (InitBuilder.sweep)
SWEEPS = {('ds2', 162, 0x0065)}


# InitBuilder.side_body: instructions an IF body that becomes a side block may not hold (control flow, static
# writes, text, calls, registrations the walk itself handles)
SIDE_STOP = {'IF', 'WHILE', 'ELSE', 'WEND', 'JUMP', 'CALL_LOCAL', 'CALL_GLOBAL', 'LOCAL_RET', 'END_FUNCTION',
             'EXIT_GPL', 'COMPARE', 'IFCOMPARE', 'ORELSE', 'CMPEND', 'SET', 'ACCUM', 'PRINT_STRING', 'PRINT_NEWLINE', 'PRINT_NUMBER',
             'MENU', 'CREATE_MOVE_TILE_TRIGGER', 'CREATE_MOVE_BOX_TRIGGER', 'CREATE_TALKTO_TRIGGER', 'FIGHT'} | INCDEC
# GemRB runs a Continue() block's instant actions (gemrb/override/scrinst.ids) at once, before it tests the
# blocks below; queued ones run after the pass. Of the instant ones these change what a trigger tests.
_INSTANT_VAR = re.compile(r'\s*SetGlobal(?:Timer|Random)?\("([^"]+)"')
_INSTANT_OBJ = re.compile(r'\s*Change(?:EnemyAlly|Specifics)\("([^"]+)"')
_TESTED_VAR = re.compile(r'(?:\w*Global\w*\(|BitCheck\w*\(|(?<="GLOBAL",))"([^"]+)"')   # both of GlobalBAndGlobal
_TESTED_OBJ = re.compile(r'(?:Allegiance|Specifics|General|InParty)\("([^"]+)"')


def tested_names(conds):
    """(variables, objects) that the triggers in `conds` (formulas or BAF text) test, for instant_hits."""
    text = repr(conds)
    return set(_TESTED_VAR.findall(text)), set(_TESTED_OBJ.findall(text))


# Variable arithmetic a script queues (not in scrinst.ids; arith.py): a SetGlobal of the same name after it must wait
_QUEUED_VAR = ('AddGlobals(', 'GlobalSubGlobal(', 'GlobalBOrGlobal(', 'GlobalBAndGlobal(', 'GlobalShL(', 'GlobalShR(',
               'BitGlobal(')


def instant_hits(conds, acts, tested=None):
    """True when an instant action in `acts` writes a variable (or an object's allegiance) that a trigger in
    `conds` (formulas or BAF text) tests: as a Continue() block, its write would change which of the blocks
    below match in the same pass. Baseline-regression-2026-12-11-1: D1RG1D11's lever prefix set GF095 = 1,
    and the close path (!GF095 == 0) then matched as well and shut the door again (set_door); D1RG1E's init
    set GN095 = 26 before its side-called GPL 200 blocks, all guarded by GN095 == 255 (count_creatures_cap)."""
    vars_, objs = tested_names(conds) if tested is None else tested      # `tested`: known already, one scan per unit
    queued = set()                  # names a queued _QUEUED_VAR action before here reads or writes
    for a in acts:
        m = _INSTANT_VAR.match(a)
        if m and (m.group(1) in vars_ or m.group(1) in queued):
            return True             # ... in `queued`: the write would run before the copy it follows (core.copy_set)
        if a.startswith(_QUEUED_VAR):
            queued.update(re.findall(r'"(\w+)"', a))
        m = _INSTANT_OBJ.match(a)
        if m and re.sub(r'_\d+$', '', m.group(1)) in {re.sub(r'_\d+$', '', o) for o in objs}:
            return True
    return False
CONTINUE = 'Continue()'
AREA_VAR = 'DS_AREA'
# MAS 11 has one uninterrupted group of eight CREATEs after GPL 177.
# An EXIT_GPL in that call stops the MAS. Keep the result across split rooms.
MOVE_GROUP = {('ds1', 0x0B): (0x0167, 'DSMV0B_MAS')}
TRAP_INVISIBLE, TRAP_RESET = 1, 2
TRAP_NPC = 64                    # the region fires for actors outside the party only (InfoPoint::Entered)
WALKER_ANY = 2                   # a move box's gate (its highest *who*): creatures set it off too
# MAS 28 reaches all ten CREATEs together unless GPL 15@03c3 ends init.
MOVE_GROUP['ds1', 0x1C] = (0x0139, 'DSMV1C')
DIALOG_START = 'ActionOverride(Player1,StartDialogOverride("{}",Player1))'
# A script dialog's owner is the one GemRB shows (its portrait and name, DialogHandler/DisplayStringName), so
# narrator_dialogs() gives each one a helper owner: D1NAR<id> (actors.write_narrators: no name, invisible,
# DS portrait <id>; 000 = narration, no face), created at Player1 just before the dialog starts.
NARRATOR_CRE, NARRATOR_NAME = 'D1NAR{:03d}', 'DSNAR{:03d}'
# behind a DIALOG_START: the PORT id the script shows as it starts the dialog (its last SHOW_PIC, 0 after CLEAR_PIC),
# which its first page has. `@<n>` until the walk is over: what the paths into resume point n show (resolve_faces)
START_FACE = '  // face: {}'
_FACE_LATER = re.compile(r'  // face: @(\d+)$')
# A clicked exit marks the party as using it (IF_USEEXIT) until their next movement command, and while it is
# set GemRB runs a scripted exit again on every tick they stand in it: after a 'No' the prompt would reopen.
# MoveToObjectFollow(Myself) clears the mark (MoveNearerTo -> Actor::UseExit(0)) and walks nowhere.
EXIT_RELEASE = tuple(f'ActionOverride(Player{i},MoveToObjectFollow(Myself))' for i in range(1, 7))


def walk_in_guard(area, rid):
    """Leading blocks of a walk-in region's script: only a real crossing reaches the exit handler. GemRB also
    raises Entered(Player1) for a party placed inside the box: an arrival, or any loaded save (it does not save
    who stands in a trap). So the region keeps DS_OUTSIDE running while Player1 stands outside its outline and an
    Entered without it is dropped. Region scripts run every 16 ticks and the timer lasts 45: one pass may miss. From a
    touching move region the Entered comes a tick late (GemRB holds an actor in one trap at a time), so a pass in
    between finds him inside without it, and the next is 32 ticks after the timer's last start: with 30 ticks the exit
    did nothing then (task walk-in-exit-touches-move-box). It is a LOCALS timer
    because GemRB does not save an infopoint's locals: a loaded game starts without it. Dropping comes first, and
    without Continue(), or the queued Entered would live on until Player1 steps out and starts the timer."""
    return ('IF\n  Entered(Player1)\n  OR(2)\n'
            f'    !Global("{AREA_VAR}","GLOBAL",{area_value(rid)})\n'
            '    !GlobalTimerNotExpired("DS_OUTSIDE","LOCALS")\n'
            'THEN\n  RESPONSE #100\n    NoAction()\nEND\n\n'
            f'IF\n  AreaCheckObject("{area}",Player1)\n  !IsOverMe(Player1)\n'
            'THEN\n  RESPONSE #100\n    SetGlobalTimer("DS_OUTSIDE","LOCALS",3)\n    Continue()\nEND\n\n')


INIT_HOLD, INIT_HOLD_SECS = 'DSINIT', 10


def init_hold(area, rid, pc, text):
    """Leading blocks of a DS2 area script whose init `text` turns creatures neutral or friendly: a timer, INIT_HOLD,
    runs from the arrival until the init is over, and DSCOMBAT starts no fight meanwhile (dscombat.py PARTY_GATE).
    DS runs the whole init before any creature acts; here it takes a script pass (16 ticks) per resume point, and a
    creature whose CRE is hostile (Jerrid, DS478 in D2RG3B) saw the party first and attacked it, also after the init
    had made him neutral (ds2-jerrid-attacks-on-arrival). An area just loaded runs its script before its creatures'.
    The timer ends the hold of an init that never finishes. It starts whatever an older init left in it, in the pass
    that also starts this one (`pc` = 0; that sets AREA_VAR, so it starts once). An init the party left half done
    resumes at `pc` > 0 with AREA_VAR still another's: then only a cleared timer starts, as an init stuck there would
    otherwise start it again and again. Both blocks name the region area, so a room's copy of
    the script leaves them out (submap_rooms). '' for an init that makes nobody neutral."""
    if not re.search(r'ChangeEnemyAlly\([^\n]*,(?!255\))\d+\)', text):
        return ''
    here = f'  AreaCheckObject("{area}",Player1)\n'
    return (f'IF\n  !Global("{AREA_VAR}","GLOBAL",{area_value(rid)})\n{here}'
            f'  OR(2)\n    Global("{pc}","GLOBAL",0)\n    Global("{INIT_HOLD}","GLOBAL",0)\n'
            f'THEN\n  RESPONSE #100\n    SetGlobalTimer("{INIT_HOLD}","GLOBAL",{INIT_HOLD_SECS})\n    Continue()\nEND\n\n'
            f'IF\n  Global("{AREA_VAR}","GLOBAL",{area_value(rid)})\n{here}  Global("{pc}","GLOBAL",0)\n'
            f'  !Global("{INIT_HOLD}","GLOBAL",0)\n'
            f'THEN\n  RESPONSE #100\n    SetGlobal("{INIT_HOLD}","GLOBAL",0)\n    Continue()\nEND\n\n')


def arrival_block(area, rid, pc, units):
    """Leading block of an area script whose init has resume points: the party is back while the init of an earlier
    stay is still at `pc` > 0. That one goes on first, and only then does this arrival's init start and set AREA_VAR.
    Until then AREA_VAR named the region the party came from, which took no notice of the party when it went back
    there at once: no init (area-init-left-half-done). So AREA_VAR is 0, no region's, from the first pass here on. It
    is not this region's number yet: that would skip the init here, and submap_rooms moves the party on by it.
    A room's copy of the script leaves the block out, as init_hold's."""
    if len(units) < 2:
        return ''
    return (f'IF\n  !Global("{AREA_VAR}","GLOBAL",{area_value(rid)})\n  AreaCheckObject("{area}",Player1)\n'
            f'  !Global("{pc}","GLOBAL",0)\n  !Global("{AREA_VAR}","GLOBAL",0)\n'
            f'THEN\n  RESPONSE #100\n    SetGlobal("{AREA_VAR}","GLOBAL",0)\n    Continue()\nEND\n\n')


def in_poly(poly, x, y):
    """Point (x, y) inside polygon `poly` (even-odd rule; a point on the top or left edge counts)."""
    inside = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 <= y) != (y1 <= y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def merge_boxes(polys):
    """Polygons with the boxes that touch or overlap joined into one outline (vertex order as the input boxes:
    top-left, top-right, bottom-right, bottom-left). Only axis-aligned rectangles are joined; any other
    polygon, and a group whose union has a hole or a pinch point, is returned unchanged."""
    def rect(p):
        xs, ys = sorted({x for x, _ in p}), sorted({y for _, y in p})
        return (xs[0], ys[0], xs[1], ys[1]) if len(p) == 4 and len(xs) == 2 and len(ys) == 2 else None
    rects = [(rect(p), p) for p in polys]
    out = [p for r, p in rects if not r]
    rects = [(r, p) for r, p in rects if r]
    # groups of rectangles that touch (union-find on overlapping closed boxes)
    group = list(range(len(rects)))

    def find(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i
    for i, j in itertools.combinations(range(len(rects)), 2):
        (a0, b0, a1, b1), (c0, d0, c1, d1) = rects[i][0], rects[j][0]
        if a0 < c1 and c0 < a1 and b0 <= d1 and d0 <= b1 or b0 < d1 and d0 < b1 and a0 <= c1 and c0 <= a1:
            group[find(i)] = find(j)
    members = collections.defaultdict(list)
    for i in range(len(rects)):
        members[find(i)].append(i)
    for idx in sorted(members.values()):
        if len(idx) == 1:
            out.append(rects[idx[0]][1])
            continue
        rs = [rects[i][0] for i in idx]
        xs = sorted({v for r in rs for v in (r[0], r[2])})
        ys = sorted({v for r in rs for v in (r[1], r[3])})
        cell = {(i, j) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
                if any(r[0] <= xs[i] and xs[i + 1] <= r[2] and r[1] <= ys[j] and ys[j + 1] <= r[3] for r in rs)}
        # clockwise on screen (y down) boundary edges of the covered cells, start -> end
        nxt = {}
        for i, j in cell:
            x0, y0, x1, y1 = xs[i], ys[j], xs[i + 1], ys[j + 1]
            for n, e in (((i, j - 1), ((x0, y0), (x1, y0))), ((i + 1, j), ((x1, y0), (x1, y1))),
                         ((i, j + 1), ((x1, y1), (x0, y1))), ((i - 1, j), ((x0, y1), (x0, y0)))):
                if n not in cell:
                    if e[0] in nxt:
                        nxt = None
                        break
                    nxt[e[0]] = e[1]
            if nxt is None:
                break
        loop = []
        if nxt:
            p = min(nxt, key=lambda q: (q[1], q[0]))        # top-left corner first, as the boxes
            while p not in loop:
                loop.append(p)
                p = nxt[p]
        if not nxt or len(loop) != len(nxt):                # a pinch point or a hole: keep the boxes
            out += [rects[i][1] for i in idx]
            continue
        # drop the points in the middle of a straight side
        out.append([q for k, q in enumerate(loop)
                    if not (loop[k - 1][0] == q[0] == loop[(k + 1) % len(loop)][0]
                            or loop[k - 1][1] == q[1] == loop[(k + 1) % len(loop)][1])])
    return out


# Invisible host actors for placed non-actor objects with INLOS/NOTINLOS/ATTACK triggers: reuse NARRATOR_ANIM
# (1x1 transparent BAM written by actors.write_narrators), off the search map, wide visual range so See(Player1)
# covers DS sight distances (up to 30 DS cells = 90 search-map units).
IE_VISUALRANGE = 147
SENSOR_RANGE = 100


# actions that move the party out of the box its handler runs for (InitBuilder.cut)
PARTY_MOVED = re.compile(r'(?:LeaveAreaLUA|JumpToPoint|JumpToObject|MoveToPoint|MoveToObject|MoveBetweenAreas)\w*\(')


def carriers(area, ctx, rid, handlers, texts):
    """Regions that only run a script, for the handlers whose box groups (translate_inits, box_scripts) stand in several
    rooms that are areas of their own (submaps.open_rooms). handlers: the names of each handler's scripts. A handler
    that moves the party to another room goes on there from its resume point (DS2 GPL 15@0x0446: level 6 of D2RG43
    is filled in D24305). One script for all boxes stood in both rooms; a group's stands only where its boxes are. So
    each room with a box of the handler gets the other groups' scripts too, on an info region (type 1: GemRB runs its
    script each round but never sees anyone step in) of two pixels in that box. A script whose every block tests Entered
    would never do anything there and is left out (D2RG38's 29 letters, 25 rooms). texts: script name -> its BAF."""
    if len(area.crop) != 4 or not any(len(names) > 1 for names in handlers):
        return []
    from translate import submaps
    rooms, cell = submaps.open_rooms(ctx.game), 16 * ctx.scale
    goes_on = {n for names in handlers for n in names
               if any('\nIF\n' in '\n' + b and 'Entered(' not in b for b in texts[n].split('\nEND\n'))}
    out = []
    for names in handlers:
        at = {}                                           # room (None = the region area) -> (a box's middle, its scripts)
        for r in area.regions if len(names) > 1 else ():
            if r.get('script') in names:
                x, y = ((min(v) + max(v)) // 2 for v in zip(*r['poly']))
                i = submaps.room_at(rid, x // cell + area.crop[0] // 16, y // cell + area.crop[1] // 16, ctx.game)
                at.setdefault(i if (rid, i) in rooms else None, ((x, y), set()))[1].add(r['script'])
        for (x, y), here in at.values():
            out += [{'name': f'Go{name[6:]}_{x}_{y}', 'type': 1, 'poly': [[x, y], [x + 2, y], [x, y + 2]], 'trapped': 1,
                     'flags': TRAP_INVISIBLE | TRAP_RESET, 'script': name} for name in sorted((names & goes_on) - here)]
    return out


def cell_box(area, box):
    """Tile box (x, y, w, h) -> its cells inside the area's crop [xmin, xmax, ymin, ymax] (inclusive; a box outside
    the crop as it is: the region is a sliver at the edge, box_poly)."""
    x0, y0, x1, y1 = area.crop
    x, y, w, h = box
    b = [max(x, x0 // 16), min(x + max(w, 1) - 1, (x1 - 1) // 16),
         max(y, y0 // 16), min(y + max(h, 1) - 1, (y1 - 1) // 16)]
    return b if b[0] <= b[1] and b[2] <= b[3] else [x, x + max(w, 1) - 1, y, y + max(h, 1) - 1]


def gname_maps(host, owner):
    """Engine object registers for a handler hosted by `host` -> (in its script, in a dialog it starts).
    gname[5] = active party member, gname[6]/[7] = the object the trigger belongs to. A script-started
    dialog is Player1 talking to itself, so Myself there is Player1."""
    if host == 'region':                      # proximity region (move trigger): the one who stepped on it
        return {5: 'LastTrigger', 6: 'LastTrigger', 7: 'LastTrigger'}, {5: 'Player1', 6: 'Player1', 7: 'Player1'}
    if host in ('actor', 'sensor'):
        me = C.obj_script_name(owner)
        return {5: 'Player1', 6: 'Myself', 7: 'Myself'}, {5: 'Player1', 6: f'"{me}"', 7: f'"{me}"'}
    return {5: 'Player1'}, {5: 'Player1'}     # area-hosted (object not an actor): no object for it


def click_next_blocks(point, oid, guard):
    """The info point of placed object `point` once its USE made creature `oid` of it (actions, TRANSFORM): a click
    starts the creature's click dialog while the creature is there, and switches the point off after that (the berry
    bush 3535, picked once: 3538; picked twice: the bare 3541)."""
    who, made = C.obj_script_name(oid), f'Global("{A.click_next_var(point)}","GLOBAL",1)'
    return f'// clicks on object {point} after its USE made creature {oid} of it\n\n' + '\n'.join(
        'IF\n' + ''.join(f'  {t}\n' for t in [*guard, made, there]) + f'THEN\n  RESPONSE #100\n    {act}\nEND\n'
        for there, act in ((f'Exists("{who}")', f'ActionOverride("{who}",StartDialogNoSet(Player1))'),
                           (f'!Exists("{who}")', 'TriggerActivation(Myself,0)')))


def point_off_set(pc):
    """The action of an info point whose handler `pc` still has resume points to run: it is switched off after them."""
    return f'SetGlobal("{pc}_OFF","LOCALS",1)'


def point_off_block(pc, scope):
    """The info point is switched off once its handler `pc` has ended: GemRB runs no script of a switched-off point, so
    the resume points after a TriggerActivation(Myself,0) never ran (the award for the bust 3204)."""
    return (f'// the info point is switched off when its handler has ended\nIF\n  Global("{pc}_OFF","LOCALS",1)\n'
            f'  Global("{pc}","{scope}",0)\nTHEN\n  RESPONSE #100\n    SetGlobal("{pc}_OFF","LOCALS",0)\n'
            f'    {A.POINT_OFF}\nEND\n\n')


CLICKED_COPY = 'DSCOPY'         # LOCALS of an info point: its click started the dialog


def clicked_copy_block(oid):
    """The copy of scenery `oid` whose click started a dialog that made a creature of it takes no more clicks."""
    gone = A.clicked_gone_var(oid)
    return (f'// a dialog made a creature of the clicked copy of object {oid}\nIF\n  Global("{gone}","GLOBAL",1)\n'
            f'  Global("{CLICKED_COPY}","LOCALS",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("{gone}","GLOBAL",0)\n'
            f'    SetGlobal("{CLICKED_COPY}","LOCALS",0)\n    TriggerActivation(Myself,0)\nEND\n\n')


# Scenery placed several times whose sight handlers follow each other: INLOS, then NOTINLOS of the same object, then INLOS
# (DS2 GPL 311, the grave mouth 5860 of region 34). The copies share the trigger's variable, so only the copy the party came
# to may find that they have left: for the others they are out of sight all the time
SEEN_BY_COPY = {('ds2', 5860)}
SEEN = 'DSSEEN'                 # LOCALS of its sensor: 1 the party came to this copy, 2 its NOTINLOS handler runs


def seen_by_copy(kind, var, guard):
    """-> (the guard of a sight handler of such scenery, the block before it, the block behind it or None)."""
    def block(checks, value, more=''):
        return ('IF\n' + ''.join(f'  {t}\n' for t in checks)
                + f'THEN\n  RESPONSE #100\n    SetGlobal("{SEEN}","LOCALS",{value})\n{more}END\n\n')
    go = '    Continue()\n'
    if kind == 'CREATE_INLOS_TRIGGER':
        return guard, block([var] + guard, 1, go), None
    return (guard + [f'Global("{SEEN}","LOCALS",2)'], block([var] + guard + [f'Global("{SEEN}","LOCALS",1)'], 2, go),
            block([f'Global("{SEEN}","LOCALS",2)', f'!{var}'], 0, go))


def names_used_item(ctx, chunk, addr):
    """Does the USEWITH handler at (chunk, addr) use gname[7] as the item in hand: its id (`obj_special(0x27).0`), or a
    TAKE of it? DSUN.EXE always puts the item there ([179E], the slot of the item in hand; 039D:033F), also when the
    registration names the target first (DS2 GPL 38@0x0506, the berries on a chest). Handlers of that kind that act on
    gname[7] as the thing in the region instead (the plant 4420 that GPL 63@0x08c3 TRANSFORMs) keep the target."""
    def names(x):
        if hasattr(x, 'args'):
            return x.name == 'TAKE' and len(x.args) > 1 and C.unwrap(x.args[1]) == ('var', 'gname', 7) \
                or any(names(a) for a in x.args)
        if isinstance(x, (list, tuple)):
            return len(x) == 3 and x[0] == 'field' and x[1] == ('special', 0x27) and C.fpath(x) == C.F_ID \
                or any(names(y) for y in x)
        return False
    return any(names(i) for i in ctx.chunk(chunk).ins) and \
        C.reads_reg_from(ctx, chunk, addr, 'names_used_item', hit=names)


def makes_creature(ctx, chunk, addr):
    """Does the USE/LOOK handler at (chunk, addr) TRANSFORM the clicked object into a creature (the body of a robbed
    grave, GPL 324@0x0269)?"""
    def hit(i):
        oid = A._object_id(i.args[2]) if _transform_clicked_ins(i) and len(i.args) > 2 else None
        return oid is not None and A.becomes_creature(oid, ctx)
    return any(hit(i) for i in ctx.chunk(chunk).ins) and C.reads_reg_from(ctx, chunk, addr, 'makes_creature', hit=hit)


def niche_blocks(ctx):
    """The niche's point shows the picture with the stones the party has put in (actions.NICHE), instead of the last one."""
    ids = range(A.NICHE_POINT + 1, A.NICHE_POINT + 8)
    return '// GPL 91@0x0a65: the niche with the stones put in\n\n' + '\n'.join(
        f'IF\n  Global("{A.NICHE}","GLOBAL",{new})\nTHEN\n  RESPONSE #100\n    SetGlobal("{A.NICHE}","GLOBAL",0)\n'
        + ''.join(f'    ActionOverride("{C.obj_script_name(o)}",DestroySelf())\n' for o in ids if o != new)
        + f'    CreateCreatureImpassableAllowOverlap("{ctx.creature(new)}",[-1.-1],0)\nEND\n' for new in ids)


def point_turn_blocks(oid, made, ctx, rid):
    """The info point of placed object `oid` once a dialog turned it into one of `made` (actions.point_turns). Of several
    placed ones it is the one Player1 stands at: he used the item there (usewith_entry's reach is 5)."""
    import doors
    v = A.turn_var(oid)
    hide = (f'AmbientActivate("{doors.picture_name(oid)}",0)\n    '
            if ctx.game == 'ds2' and oid in doors.PICTURES.get(rid, ()) else '')
    return f'// TRANSFORM of object {oid} in a dialog: this point becomes the new object\n\n' + '\n'.join(
        f'IF\n  Global("{v}","GLOBAL",{new})\n  Range(Player1,8)\nTHEN\n  RESPONSE #100\n    SetGlobal("{v}","GLOBAL",0)\n'
        f'    CreateCreatureImpassableAllowOverlap("{ctx.creature(new)}",[-1.-1],0)\n    {hide}TriggerActivation(Myself,0)\nEND\n'
        for new in made)


def _transform_clicked_ins(i):
    """REQUEST(9, gname[6|7], ..): a TRANSFORM of the clicked object (actions._transform_clicked)."""
    return (i.name == 'REQUEST' and len(i.args) > 1 and A._unwrap(i.args[0])[:2] == ('num', 9)
            and (A._unwrap(i.args[1])[:3] in (('var', 'gname', 6), ('var', 'gname', 7)) or A.opens_clicked(i)))


def _owner_read(x):
    """Does instruction or expression `x` read the identity (`.72`) of gname[6|7]? start_dialog seeds the
    owner only for those, the tests it folds (GPL 114@0x004a, 122@0x025a): for a creature field of the
    non-creature owner (still a TODO) or a plain object use (REQUEST(16, gname[7], ..) in GPL 137@0x1eaa) it
    only made identical copies per owner (19 dialogs; S137A2F8 -> S137A2F9 broke usewith_infopoint).
    MENU replies' texts and conditions count too, and a clear of its own trigger, CREATE_*_TRIGGER(0, 0, gname[6])
    (GPL 89@0x11b9: the mind flayers' dinner started over after the dialog that poisons them)."""
    if hasattr(x, 'args') and x.name in A.ENTITY and x.name != 'CREATE_USEWITH_TRIGGER' \
            and x.args[1] == ('num', 0) and A._unwrap(x.args[2])[:3] == ('var', 'gname', 6):
        return True
    if hasattr(x, 'args'):
        return any(_owner_read(a) for a in x.args) or (x.name == 'MENU' and bool(x.extra) and any(
            _owner_read(t) or _owner_read(c) for t, _f, c in x.extra['entries']))
    if not isinstance(x, (list, tuple)):
        return False
    if len(x) == 3 and x[0] == 'field' and isinstance(x[1], tuple) and tuple(x[1][:2]) in (('special', 0x26),
                                                                                         ('special', 0x27)):
        return C.fpath(x) in (C.F_ID, C.F_DS1_CHARGES) or C.fpath(x) in C.F_DS2_SCRATCH
    return any(_owner_read(y) for y in x)


class _SideAbort(Exception):
    """InitBuilder.side_call: the callee cannot run as side blocks (a path cut, ended or started a dialog)."""


def _vars(x):
    """Every variable ('var', type, number) in the arguments `x`."""
    if isinstance(x, tuple) and x[:1] == ('var',):
        return {x[:3]}
    if isinstance(x, tuple) and x[:1] == ('call',):
        x = x[1].args
    return set().union(*map(_vars, x)) if isinstance(x, (tuple, list)) else set()


def area_value(rid):
    return 1000 + rid            # 1042 <-> mas042 (MAS listings are numbered in decimal)


class InitBuilder:
    def __init__(self, ctx, rid, area, placed, handler=False, host='region', owner=None, pc='PC', scope='GLOBAL',
                 gname=None, click_owner=None):
        self.ctx, self.rid, self.area, self.placed = ctx, rid, area, placed
        self._mas_talkers = None
        self.handler = handler   # translating a trigger handler (not the region init)
        self.host, self.owner = host, owner
        self.click_owner = click_owner   # non-actor info point oid when translating a click handler
        self.pc = pc             # resume variable of this script unit (0 = idle)
        self.scope = scope       # its scope: GLOBAL, or LOCALS for a call that a talk dialog makes (per speaker)
        self.point_off_later = False     # a path switches its info point off and goes on (point_off_block)
        self.dying = False       # walking a unit the area script runs for a creature that died (dying_cut)
        self.stop = None         # build_call: (key, addr) where the called code ends (at the caller's stack)
        self.seed = {}           # build_call: static values every unit starts from
        self.walk_box = None     # region script: core.WalkBoxes, the boxes it runs for
        self.tail = False        # build_call of a reply tail (dlgbuild.reply_tail_call): cuts carry lnum too
        self.actor_seen = {}     # actor_reads
        self.resets = set()      # handler entry: SetGlobal(local, 0) actions (fresh_locals)
        self.dlg_code = set()    # (chunk key, address) the dialogs of this walk start at and return to (start_dialog)
        self.gname, self.dlg_gname = gname_maps(host, owner)
        self.actor = 'pc' if host == 'region' else None   # who gname[6] is (core.actor_formula; ACTOR_KIND)
        if gname is not None:
            self.gname = dict(gname)
        self.walker = None       # a move box set off by creature `walker` (set_walker): gname[6]'s object id
        self.party_walker = False    # ... by the party, of a box that creatures set off too: gname[6] is none of them
        self.after = {}          # (chunk key, address) -> what the code from there on reads and writes (code_after)
        self.cells = {}          # (chunk key, address) -> the locals an instruction ahead works on (teleport_reads)
        self.operands = {}       # chunk key -> {address: the locals the instruction there works on} (operand_reads)
        self.reg_reads = {}      # (chunk key, address, k) -> is gname[k] read from there on (reads_register)
        self.paths = []          # (formula, [action or '// TODO ...'])
        self.sight, self.wide, self.opens_doors = False, False, False    # open_doors_only (sight: LOS handlers only)
        self.max_paths = MAX_PATHS   # branch budget of the current unit (a random switch's is larger)
        self.prefixes = []           # shared prefixes of the current unit (prefix, resolve_prefixes)
        self.max_depth = MAX_DEPTH
        self.sight_range = None      # an INLOS handler's range in DS cells (core.range_formula)
        self.moves = []          # init only: (box (x,y,w,h), offset, chunk, gate, path formula)
        self.todo = []           # (where, instr text, reason)
        self.side_ifs = True     # side blocks for straight-line IF bodies (run: side_body) and calls (side_call)
        self.side_from = None    # ONE_PASS: where the innermost side_walk began (its own IF parts there)
        self.side_outer = ()     # ONE_PASS: the side_ret of the side_walks around this one
        self.side_ret = None     # side_call: the call stack its callee returns to (walking the callee)
        self.still, self.split_at = False, None     # _run: is a join cut at an instruction that only split the path?
        self.joins = frozenset() # pick_joins: (key, addr, stack) points where a walk cuts so the tail is one unit
        self.trail, self.visits, self.below = [], collections.Counter(), collections.Counter()
        self.cands = {}          # chunk key -> addresses where control flow can meet (join_points)

    def set_walker(self, oid):
        """This move-box handler runs for creature `oid` (walker_ids): it is gname[6], the active member stays
        Player1 (DSUN.EXE sets gname[6] per event), and gname[7] goes with gname[6] as for the party."""
        me = f'"{C.obj_script_name(oid)}"'
        self.walker, self.actor = oid, 'owner'
        self.gname = {5: 'Player1', 6: me, 7: me}
        self.dlg_gname = {**self.dlg_gname, 7: me}

    # chunk keys: ('MAS ', n) / ('GPL ', n); GPL locals are named per chunk number, MAS locals 1000+n
    def chunk(self, key):
        chunks, k = self.ctx._chunks, ('script',) + key       # decoded once for all builders: none changes them
        if k not in chunks:
            chunks[k] = S.clock(C.flag_sums(gplir.Chunk(self.ctx.g, key[0], key[1], self.ctx.ft)))
        return chunks[k]

    @staticmethod
    def cid(key):
        return key[1] if key[0] == 'GPL ' else 1000 + key[1]

    @staticmethod
    def site(key, ins):
        return f'{key[0].strip()}{key[1]}@{ins.addr:#06x}' if ins else f'{key[0].strip()}{key[1]}'

    def note(self, key, ins, why, actions=None):
        why = C.why_noted(self.cid(key), ins.addr if ins else -1, why)
        where = self.site(key, ins)
        text = C.instr_text(ins) if ins else ''
        self.todo.append((where, text, why))
        if actions is not None:
            actions.append(f'// TODO {where} {text}  -- {why}')

    def know_dead(self, f):
        """Formula `f` in a unit that runs for a dead owner: it is down (status_formula)."""
        if not self.dying:
            return f
        lit = ('lit', f'HPLT("{C.obj_script_name(self.owner)}",1)')

        def sub(x):
            if x == lit:
                return ('const', True)
            if x[0] == 'not':
                return ('not', sub(x[1]))
            return (x[0], [sub(y) for y in x[1]]) if x[0] in ('and', 'or') else x
        return sub(f)

    EITHER = '_either'                                # + repr(variable key): side_walk's (path, value) of each way

    def eithers(self, x, env, cid):
        """The variables read in `x` whose value depends on the way a side_walk took (EITHER), of those still so."""
        from translate.dlgbuild import DialogBuilder
        if self.pc not in ONE_PASS:
            return []
        reads = set()
        DialogBuilder._reads(x, cid, reads)
        return sorted((k for k in reads if env.get(k) is C.STALE and f'{self.EITHER}{k}' in env), key=repr)

    @staticmethod
    def with_value(env, k, v):
        """env with variable k known to be v (None: what it was when the pass began, so a trigger reads it)."""
        env = {x: y for x, y in env.items() if x not in (k, f'{InitBuilder.EITHER}{k}')}
        return env if v is None else {**env, k: v}

    def either_formula(self, e, env, cid):
        """core.formula; a variable that the ways through an earlier IF left different (ONE_PASS) is tested once per way:
        `way & test(its value there)`. All of them hold or fail on what the pass found when it began (holds_instants)."""
        try:
            return C.formula(e, env, cid)
        except C.NeedsCut:
            ks = self.eithers(e, env, cid)
            if not ks:
                raise
            return C.simplify(('or', [C.simplify(('and', [f, self.either_formula(e, self.with_value(env, ks[0], v), cid)]))
                                      for f, v in env[f'{self.EITHER}{ks[0]}']]))

    def cond(self, e, env, key, ins, actions):
        if self.dying and '_alarm_far' in env and key == ('GPL ', 137) and ins is not None and ins.addr == 0x0f98:
            # STATUS(OTHER1) > 2 is true in this pass. The saved Myself
            # would otherwise be treated as a living dialog participant.
            return ('const', env['_alarm_far'])
        done = self.computed_result(env, key, ins)
        if C.GAME == 'ds1' and key == ('GPL ', 17) and ins is not None and ins.addr == 0x0253:
            # Lever 2243 (also pulled by 108). A converted wyvern can be
            # the only living 160. Test the count saved before the cut.
            if done is not None:
                return ('or', [done, C.here_formula('"DS160"')])
            if self.side_ret is not None:
                raise _SideAbort
            self.flush(env, actions)
            actions.extend(renameloop.wyvern_alarm(self.ctx))
            target = R.test_name(17, ins.addr)
            actions.extend([f'SetGlobal("{target}","GLOBAL",0)', f'AddGlobals("{target}","DSOV")'])
            env['_rt'] = (key, ins.addr)
            return None
        if done is not None:
            return done
        try:
            return C.simplify(self.know_dead(self.either_formula(e, env, self.cid(key))))
        except C.NeedsCut:
            return None                               # caller cuts: re-evaluate next tick
        except C.Untranslatable as ex:
            f = self.computed(e, env, key, ins, actions)
            if f is not False:
                return f
            if getattr(self, 'call_stack', None) is not None and ins is not None and ins.name in ('IF', 'WHILE'):
                # a reply's rest run by a script (dlgbuild.reply_tail_call): the dialog's convention
                # (DialogBuilder.cond_of), so the script does what the dialog's transitions did
                from translate.dlgbuild import GUARD_STOP
                ch = self.chunk(key); k = ch.index(ins.addr + ins.size); guard = False
                while k is not None and k < len(ch.ins) and ch.ins[k].name not in GUARD_STOP:
                    if ch.ins[k].name == 'EXIT_GPL':
                        guard = True; break
                    k += 1
                self.note(key, ins, f'condition: {ex}; assumed {"false (exit guard)" if guard else "true"}', actions)
                return ('const', not guard)
            known = self.known_exit(e, env, key, ins)
            if known is not None:
                self.note(key, ins, f'condition: {ex}; left out of the OR that ends a loop', actions)
                return known
            self.note(key, ins, f'condition: {ex}; body skipped', actions)
            return ('const', False)

    def computed_result(self, env, key, ins):
        """The test of the condition at `ins` when its value was computed before the cut this unit resumes from
        (computed), else None. Asked before core.formula: what made the condition untranslatable (core.OPAQUE,
        object registers) is not carried by a cut, so the formula could now read a global that was never written."""
        if ins is None or env.get('_rt') != (key, ins.addr):
            return None
        del env['_rt']
        return ('not', ('lit', f'Global("{R.test_name(self.cid(key), ins.addr)}","GLOBAL",0)'))

    def computed(self, e, env, key, ins, actions):
        """A condition no trigger expresses, computed at run time (translate/runtime.py): adds the call to `actions`
        and returns None (the caller cuts; computed_result is the test when it resumes). False: it can't be computed
        either. env['_rt'] (cut carries it) marks the resume point whose call has run."""
        if ins is None:
            return False
        at = (key, ins.addr)
        got = R.test(e, env, self.cid(key), ins.addr, self.ctx, self.chunk(key).ins)
        if got is None:
            return False
        if self.side_ret is not None:                 # an IF run beside the path can't wait a tick
            raise _SideAbort
        self.flush(env, actions)
        actions.extend(got[0]); env['_rt'] = at
        return None

    def known_exit(self, e, env, key, ins):
        """The IF at ins ends a loop on `a || b` and one operand can't be translated -> the formula of the others,
        else None. Its body must only set constants, one of them a variable the enclosing WHILE tests. Skipping
        the body made the loop endless: `(lnum[5] > 900) || (lnum[6] > 9)`, a RANGE or a pass counter, kept the
        init of D2RG36 in GPL 244@0x0869 (task ds2-rg36-init-loop). Without the operand the loop may only run
        longer, up to what the others allow."""
        if ins is None or ins.name != 'IF' or e[0] != 'bin' or any(op != '||' for op in e[1][1::2]):
            return None
        ch = self.chunk(key); cid = self.cid(key); end = gplir.addr_of(ins.args[0])
        body = [i for i in ch.ins if ins.addr < i.addr < end and i.name not in ('ELSE', 'ENDIF')]
        if not body or any(i.name != 'SET' or i.args[0][0] != 'var' or i.args[1][0] != 'num' for i in body):
            return None
        sets = {C.var_key(i.args[0], cid) for i in body}
        if not any(w.name == 'WHILE' and w.addr < ins.addr < gplir.addr_of(w.args[0]) and a.name == 'ACCUM'
                   and any(C.var_key(v, cid) in sets for v in C._vars_in(a.args[0]))
                   for a, w in zip(ch.ins, ch.ins[1:])):
            return None
        known = []
        for x in e[1][::2]:
            try:
                known.append(C.simplify(C.formula(x, env, cid)))
            except C.NeedsCut:
                return None                               # as before: no exit from values this tick can't read
            except C.Untranslatable:
                pass
        f = C.simplify(('or', known)) if known else ('const', False)
        return None if f == ('const', False) else f

    @staticmethod
    def refine(e, env, cid, truth):
        e = C.solve_linear(e, env, cid)
        if truth and e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '&&' and \
                all(C.kept_cell_formula(x, env, cid) for x in e[1][::2]):
            for x in e[1][::2]:                       # (v == 53) && (w == 69) of a cell: both known (GPL 149@0x02ea)
                InitBuilder.refine(x, env, cid, True)
            return
        if truth and e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '==':
            l, _, r = e[1]
            if l[0] == 'var' and r[0] == 'num' and l[1] != 'gname':
                env[C.var_key(l, cid)] = r[1]

    def build(self, mas):
        """-> [(unit id, paths)]; unit 0 is the init proper. gname[5], the active party member, is Player1 as in
        area-hosted handlers (gname_maps): an area script has no LastTalkedToBy, so every test of its cell was
        false (MAS 60 always set up mission 4; task ds2-region60-mission-cell)."""
        saved = dict(C.GNAME_OBJECT)
        C.GNAME_OBJECT[5] = 'Player1'
        try:
            return self.build_units(('MAS ', mas), 0)
        finally:
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(saved)

    def build_handler(self, chunk, off, stop=None, seed=None):
        """A trigger handler from GPL (chunk, off) -> units. With `stop` (an address in that chunk) it is a
        call from a dialog instead (text-free code the dialog can't branch on, task dialog-code-to-bcs): it
        starts at resume point 1 (the dialog sets PC = 1), ends at `stop` (PC = 0), and every unit starts
        from the static values `seed` (what the dialog knew and the code does not write)."""
        saved, saved_owner, saved_static = dict(C.GNAME_OBJECT), self.ctx.owner, dict(C.GNAME_STATIC)
        C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(self.gname)
        self.ctx.owner = self.owner
        if self.host in C.REGION_HOSTS:           # runs only in its own region: gname[4] (region) known
            C.GNAME_STATIC[C.REG_REGION] = self.rid
        self.tail = False
        try:
            if stop is None:
                ntodo = len(self.todo)
                units = self.build_units(('GPL ', chunk), off)
                return self.open_doors_only(('GPL ', chunk), off, units, ntodo) if self.sight else units
            if isinstance(stop, tuple):
                # ('tail', dialog stack): a reply's whole text-free rest (dlgbuild.reply_tail_call) runs to the
                # handler's end, returning through the dialog's GPL calls; no stop address
                self.call_stack = tuple((('GPL ', c), a) for c, a in stop[1])
                stop, self.tail = -1, True
            self.stop, self.seed = (('GPL ', chunk), stop), dict(seed or {})
            return self.build_units(('GPL ', chunk), off, first=1)
        finally:
            C.GNAME_OBJECT.clear(); C.GNAME_OBJECT.update(saved)
            C.GNAME_STATIC.clear(); C.GNAME_STATIC.update(saved_static)
            self.ctx.owner = saved_owner

    def know_actor_range(self, key, addr, stack, env):
        """A dialog this handler is about to start tests RANGE(gname[6], gname[7]) (one test in its chunk): a dialog
        cannot measure it, the event is over and Player1 talks to itself, so the script does. -> (test, formula)
        to fork on (the answer goes into the dialog's seed, env['_actor_range']), or None."""
        if not self.handler or key[0] != 'GPL ' or self.side_ret is not None or '_actor_range' in env \
                or self.host not in ('actor', 'sensor'):
            return None
        chunk, seen = self.chunk(key), vars(self.ctx).setdefault('_range_tests', {})
        known = seen.get(key)                             # per chunk: every text of a handler asks (translator-speed)
        if known is None or known[0] is not chunk:
            known = seen[key] = chunk, frozenset().union(*(C.actor_range_tests(i) for i in chunk.ins))
        tests = known[1]
        if len(tests) != 1 or not C.reads_reg_from(self.ctx, key[1], addr, 'actor_range', [(k[1], a) for k, a in stack],
                                                   hit=C.actor_range_tests):
            return None
        op, n = test = next(iter(tests))
        call = gplir.Instr(addr, 0, 'RANGE', [('var', 'gname', 6), ('var', 'gname', 7)])
        try:
            return test, C.simplify(C.range_formula(call, op, n, env, self.cid(key)))
        except C.Untranslatable:
            return None                               # the dialog notes it

    def know_mode(self, key, ins, env):
        """Is `ins` the first to read gname[0], the mode, of a click handler in core.MODE_CHUNKS or at one of
        core.MODE_SITES? The script forks on it: a dialog cannot tell, the fight's counter may run out while the text
        is open. Not in a sight handler: it only runs outside a fight (dispatch_guard)."""
        if '_mode' in env or not self.handler or self.side_ret is not None or not C.reads_mode(ins):
            return False
        return (self.click_owner is not None and (C.GAME, key[1]) in C.MODE_CHUNKS) \
            or (not self.sight and ((C.GAME, key[1], ins.addr) in C.MODE_SITES
                                   or (key[0] == 'GPL ' and (key[1], ins.addr) in C.MODE_REFUSALS[C.GAME])))

    def actor_reads(self, key, addr, stack):
        """core.actor_reads of the code from here on, once per place."""
        k = (key, addr, stack)
        if k not in self.actor_seen:
            self.actor_seen[k] = C.actor_reads(self.chunk, key, addr, stack)
        return self.actor_seen[k]

    def fork_attacker(self, env, names=()):
        """An attack handler is about to need its attacker (gname[6]): an action on him, or a dialog or a resume
        point, where AttackedBy no longer tells. -> [(formula, env)], the cases to split the path into: a party
        member, each creature of `names` (what the code ahead compares him with), any other; [] when known."""
        ref = env.get('_reg6')
        if env.get('_actor') not in ('attacker', 'attacked') or env.get('_regid6') is not None \
                or ref not in (None, C.ATTACKER) or (ref is None and env['_actor'] != 'attacker') or (ref and not names):
            return []
        cases = [] if ref else [(('lit', C.ATTACKED_BY_PC), 'Player1', None)]
        cases += [(('lit', f'Name("{C.obj_script_name(n)}",{C.ATTACKER})'), f'"{C.obj_script_name(n)}"', n)
                  for n in sorted(names)]
        out, rest = [], []
        for f, who, oid in cases + [(None, C.ATTACKER, 0 if names else None)]:
            e = dict(env)
            C.set_register(e, 6, who, oid)
            out.append((C.simplify(('and', rest + ([f] if f else []))), e))
            if f:
                rest = rest + [('not', f)]
        return out

    def opens_dialog(self, key, ins, stack, env):
        """Will this text or menu start a dialog (start_dialog), rather than be a DisplayString or a control mark?"""
        return self.handler and self.side_ret is None and key[0] == 'GPL ' and all(k[0] == 'GPL ' for k, _ in stack) \
            and not (ins.name == 'PRINT_STRING' and C.static(ins.args[1], env, self.cid(key)) in C.TEXT_CONTROLS)

    def told_aloud(self, key, addr, stack, env):
        """A creature attacked this one and the code after the text gives that attacker orders or measures from him (DS1
        GPL 137@0x1065): a dialog cannot name him (start_dialog), this script can. Without a menu ahead the text goes
        over the head instead, and the script goes on."""
        # The debris message is followed by two RANGE checks from the collapsing rock.
        # A narrator dialog loses that origin and damages distant enemies too.
        if (self.ctx.game, key) == ('ds2', ('GPL ', 188)) and 0x0515 <= addr < 0x0562:
            return True
        if env.get('_reg6') != C.ATTACKER or env.get('_regid6') is not None:
            return False
        calls = [(k[1], a) for k, a in stack]
        if not env.get('_aloud'):
            env['_aloud'] = C.reads_reg_from(self.ctx, key[1], addr, 'attacker_used', calls,
                                             hit=lambda ins: C.reads_actor(ins, tests=False)) and \
                not C.reads_reg_from(self.ctx, key[1], addr, 'menu_ahead', calls, hit=lambda ins: ins.name == 'MENU')
        return env['_aloud']

    def start_dialog(self, key, addr, stack, env, actions):
        """Text or a menu in a handler: the rest of this path is a dialog (Player1 with itself) that starts
        here, inside the current GPL calls. False if it can't (MAS frames: init text stays DisplayString)."""
        if not self.handler or key[0] != 'GPL ' or any(k[0] != 'GPL ' for k, _ in stack):
            return False
        if self.side_ret is not None:
            raise _SideAbort
        if self.told_aloud(key, addr, stack, env):
            return False
        self.flush(env, actions)
        # the known object registers too (GPL 47: the zombie a CLONE made is OTHER when the text returns)
        # as the dialog names them: Myself is the narrator there (narrator_dialogs), so a register on this script's
        # creature must say "DS<N>" (GPL 92@0x01be: FLEE(gname[12]) made Player1 run, not the guard who spoke)
        regs = {k: v for k, v in env.items() if isinstance(k, str) and k.startswith('_reg')}
        me = self.dlg_gname.get(6) if self.host in ('actor', 'sensor') else None
        if me:
            regs = {k: me if v == 'Myself' else v for k, v in regs.items()}
        if self.host == 'actor' and not self.dying and C.reads_reg_from(self.ctx, key[1], addr, 'speaker_order',
                                                     [(k[1], a) for k, a in stack], hit=C.speaker_order):
            regs['_regspeaker'] = self.owner             # its FLEE/GO/TRANSFORM: this copy only (walk_blocks)
            actions.append(f'SetGlobal("{C.SPOKE}","LOCALS",1)')
        ins = self.chunk(key).ins
        # NEXTTO tests the clicked object; a TRANSFORM of it (actions._transform_clicked) needs to know which.
        # Only when the dialog can reach that REQUEST(9, gname[6|7], ..): seeding it otherwise makes one
        # identical dialog copy per clicked object (DS1: S137A2F8 became S137A2F9 and usewith_infopoint
        # failed; GPL 8@0x0b22 / 0x0b48 / 0x01e1 got a copy per wardrobe and chest info point).
        if '_click_owner' in env:
            path = [(k[1], a) for k, a in stack]
            empties = any(A.empties_clicked(i, key[1]) for i in ins) and C.reads_reg_from(
                self.ctx, key[1], addr, 'empties_clicked', path, hit=lambda i: A.empties_clicked(i, key[1]))
            nextto = C.reads_reg_from(
                self.ctx, key[1], addr, f"nextto_{env['_click_owner']}", path,
                hit=lambda i: C.has_call(i, lambda c: C.nextto_clicked(c, env['_click_owner'])))
            if empties or nextto or (any(_transform_clicked_ins(i) for i in ins) and C.reads_reg_from(
                    self.ctx, key[1], addr, 'transform_clicked', path, hit=_transform_clicked_ins)):
                regs['_click_owner'] = src = env['_click_owner']
                if C.GAME == 'ds2':                      # which copy, for a creature made of it
                    actions += [f'SaveObjectLocation("GLOBAL{A.clicked_at_var(src)}","",Myself)',
                                f'SetGlobal("{CLICKED_COPY}","LOCALS",1)']
                    self.tells_copy = True
        if env.get('_click_gname7') and any(C.has_call(i, C.click_range_call) for i in ins):
            regs['_click_gname7'] = True
        # The nest's reward page calls GPL 3 and then GPL 24 with the clicked object still in gname[7].
        if C.GAME == 'ds2' and env.get('_click_owner') == 3308 and key[1] == 1:
            regs['_click_owner'] = 3308
        if env.get('_click_owner') in C.FIELD7_CHARGED:     # GPL 165's font counts its drinks in the dialog
            regs.update({k: env[k] for k in ('_click_owner', '_click_gname7') if k in env})
        if env.get('_usewith_item') is not None:     # the item used stays gname[7] in the dialog's code
            regs['_usewith_item'] = env['_usewith_item']
        # an area-hosted handler (an item's PICKUP, GPL 122@0x01b6) has no IE object for gname[6]/[7] in the
        # dialog (gname_maps): its owner's id stays them, so identity tests fold (GPL 114@0x004a, 122@0x025a).
        # Only when the dialog can read its identity or the object itself: a creature field of the (non-creature)
        # owner stays a TODO anyway, and a copy per owner for it made 19 dialogs (S137A2F9: usewith_infopoint)
        if env.get('_owner') and 7 not in self.dlg_gname and C.reads_reg_from(
                self.ctx, key[1], addr, 'owner_read', [(c[1], a) for c, a in stack], hit=_owner_read):
            regs['_owner'] = env['_owner']
        if self.host == 'actor' and '_reg6' not in env and '_reg7' not in env and self.walker is None and \
                (self.ctx.times_placed(self.rid, self.owner) > 1 or self.ctx.is_made(self.owner)) and C.reads_reg_from(
                self.ctx, key[1], addr, 'speaker_query', [(c[1], a) for c, a in stack], hit=R.speaker_query):
            regs['_spoke_at'] = True                 # which of the copies started the talk: its place (runtime.objects)
            actions.append(f'SaveObjectLocation("GLOBAL{R.SPOKE_AT}","",Myself)')
        if env.get('_owner') and not env['_owner'][1] and 7 not in self.dlg_gname and env.get('_usewith_item') is None and \
                C.reads_reg_from(self.ctx, key[1], addr, 'click_host', [(c[1], a) for c, a in stack], hit=R.clicked_place):
            regs['_click_host'] = src = env['_owner'][0]      # gname[7], scenery: its place in the region
            if self.click_owner == src and self.ctx.times_placed(self.rid, src) > 1:     # ... that of the clicked copy
                regs['_click_at'] = A.clicked_at_var(src)
                actions.append(f'SaveObjectLocation("GLOBAL{A.clicked_at_var(src)}","",Myself)')
        if env.get('_owner') and not env['_owner'][1] and self.pc.startswith(('PN', 'PL')) and '_reg6' not in env and \
                6 not in self.dlg_gname and C.reads_reg_from(
                self.ctx, key[1], addr, 'idle_host', [(c[1], a) for c, a in stack], hit=byid.on_actor):
            regs['_idle_host'] = env['_owner'][0]    # gname[6], the scenery whose idle or sight handler this is
        if getattr(self, 'dead', False) and self.gname.get(6) and '_reg6' not in env and C.reads_reg_from(
                self.ctx, key[1], addr, 'corpse_cell', [(c[1], a) for c, a in stack],
                hit=lambda i: i.name == 'GETXY' and C.unwrap(i.args[0])[:3] == ('var', 'gname', 6)):
            regs['_reg6'], regs['_regid6'] = self.gname[6], self.owner      # who died, by name: it lies there still
        # whose event this is, only when the dialog tests it (core.actor_formula); an attacker the path does not
        # know stays a TODO there: the attack is over when the dialog runs. A known one is the party member ('pc')
        # or not ('owner'); LastAttackerOf("DS<N>") can't name it there (GemRB's text parser takes no name inside)
        attacker = regs.get('_reg6')
        if attacker and not self.actor_reads(key, addr, stack)[0]:
            regs.pop('_reg6'); regs.pop('_regid6', None)     # seeded only where it is read: no copies per actor
        elif attacker == C.ATTACKER:
            del regs['_reg6']
            regs['_regid6'] = 0                              # none of the creatures the dialog asks about
        who = ('pc' if attacker == 'Player1' else 'owner') if attacker else env.get('_actor')
        if who in ('owner', 'pc') and C.reads_reg_from(
                self.ctx, key[1], addr, 'actor_test', [(c[1], a) for c, a in stack], hit=C.reads_actor_test):
            regs['_actor'] = who
        if '_mode' in env:                           # know_mode
            regs['_mode'] = env['_mode']
        if '_actor_range' in env:                    # know_actor_range
            regs['_actor_range'] = env['_actor_range']
        if (C.GAME, key[1], addr) in SEED_FLAGS:
            regs.update({k: v for k, v in env.items() if k[:1] == ('lflag',) and k[2] == key[1] and type(v) is int})
        seed = {**self.dialog_seed(key[1], stack, env), **partymenu.seeds(env), **regs,
                **C.string_test_seed(env, {key[1]} | {k[1] for k, _ in stack}),
                **self.matched_switches(key, addr, stack, env)}
        actions.extend(partymenu.token_actions(seed))
        self.dlg_code |= {(key, addr), *stack}
        seed.update(self.box_cells(key, addr, stack, env))
        name = self.ctx.script_dialog(key[1], addr, [(k[1], a) for k, a in stack], self.dlg_gname,
                                      host=(self.host, self.owner, self.rid), seed=seed)
        # Refresh any runtime PRINT_NUMBER tokens used in the dialog's opening page before StartDialogNoSet. The
        # dialog knows only `seed`: a number static on this path is still a token there (GPL 124@0x0408 lbignum[0]).
        ch, a = self.chunk(key), addr
        seen_tok = set()
        while (k2 := ch.index(a)) is not None:
            i2 = ch.ins[k2]; n2 = i2.name
            if n2 == 'PRINT_STRING':
                if C.static(i2.args[1], env, key[1]) in C.TEXT_CONTROLS:
                    break
            elif n2 == 'PRINT_NUMBER':
                _, tok = C.print_number(i2.args[1] if len(i2.args) > 1 else i2.args[0], seed, key[1])
                if tok and tok not in seen_tok:
                    seen_tok.add(tok)
                    actions.append(f'SetTokenGlobal("{tok}","GLOBAL","{tok}")')
            elif n2 not in ('PRINT_NEWLINE', 'ENDIF', 'SHOW_PIC', 'CLEAR_PIC', 'SOURCE_TRACE', 'SOURCE_LINE', 'LOG'):
                break
            a += i2.size
        if C.GAME == 'ds1' and (key[1], addr) == (C.SHOT_CHUNK, C.SHOT_DIALOG):
            actions += C.SHOT_ACTIONS
        face = env.get('_face')
        actions.append(DIALOG_START.format(name) + ('' if face is None else START_FACE.format(face)))
        return True

    def box_cells(self, key, addr, stack, env):
        """{core.BOX_CELLS: ((axis, op, constant, answer), ...)}: what the move or exit box that fired answers to the
        cell tests of the dialog a region script starts. Its DSC globals tell where Player1 is by then: one who walked
        straight through a one-cell strip got the wrong page (task move-box-dialog-cell-late). Boxes that answer
        differently get a script each (core.WalkBoxes.split), and so a dialog of their own."""
        if self.walk_box is None or self.walker is not None or env.get('getxy') not in C.WalkBoxes.WALKER:
            return {}
        out = []
        for axis, op, c in sorted(self.cell_tests([(key, addr), *stack])):
            hit = self.walk_box.test(C.axis_bounds(axis, op, c), op, env['getxy'])
            if hit is not None:                            # a test that cuts the box: its bounds, open at the box's edge
                out.append((axis, op, c, hit))
        return {C.BOX_CELLS: tuple(out)} if out else {}

    @staticmethod
    def switch_cases(ch, i):
        """The constants of the IFCOMPAREs that belong to the COMPARE at index i."""
        depth, out = 0, []
        for ins in ch.ins[i + 1:]:
            if ins.name == 'COMPARE':
                depth += 1
            elif ins.name == 'CMPEND':
                if not depth:
                    break
                depth -= 1
            elif ins.name == 'IFCOMPARE' and not depth:
                out.append(ins.args[0])
        return out

    def cell_tests(self, starts):
        """The tests {(axis, op, constant)} of gname[1]/[2] that code running from `starts` can reach."""
        todo, seen, out = list(starts), set(), set()

        def find(e):
            if isinstance(e, tuple) and e and e[0] == 'bin' and isinstance(e[1], (list, tuple)):
                parts = [C.unwrap(x) if isinstance(x, tuple) else x for x in e[1]]
                for l, op, r in zip(parts, parts[1:], parts[2:]):
                    for a, o, b in ((l, op, r), (r, C._FLIP.get(op), l)):
                        if o in C._FLIP and isinstance(a, tuple) and a[:2] == ('var', 'gname') and a[2] in C.AXIS and \
                                isinstance(b, tuple) and b[0] == 'num':
                            out.add((C.AXIS[a[2]], o, b[1]))
            if isinstance(e, (list, tuple)):
                for x in e:
                    find(x)
        while todo:
            key, a = todo.pop()
            if (key, a) in seen:
                continue
            seen.add((key, a))
            try:
                ch = self.chunk(key)
            except Exception:                              # a call into a chunk the game lacks
                continue
            i = ch.index(a)
            if i is None:
                continue
            ins = ch.ins[i]
            find(self.read_args(ins))
            if ins.name == 'COMPARE':
                find([('bin', (ins.args[0], '==', c)) for c in self.switch_cases(ch, i)])
            todo.extend((key, t) for t in self.next_code(ch, ins))
            if ins.name == 'CALL_GLOBAL':
                t = C.static(ins.args[1], {}, self.cid(key))
                if isinstance(t, int):
                    todo.append((('GPL ', t), C.call_entry(t, gplir.addr_of(ins.args[0]))))
        return out

    def dialog_seed(self, chunk, stack, env):
        """The static values on this path that a TELEPORT of the dialog's code may read (in its chunk and the
        chunks it returns into): e.g. GPL 195@0x03d8 sets gnum[120..122] to a destination, then opens a
        dialog that ends in TELEPORT(32766, gnum[120], gnum[121], gnum[122]). The script set them before
        the dialog opens, so they hold at its start. Only TELEPORT arguments: seeding every variable the
        code reads made a copy per path (script dialogs 960 -> 1528, states 38k -> 98k); and award loop counters
        (actions.award_counters); and the id of the object used (core.USED_LOCALS: GPL 79's fan, one dialog each)."""
        from translate.dlgbuild import DialogBuilder
        reads = set()
        for c in {chunk} | {k[1] for k, _ in stack}:
            reads |= A.award_counters(self.ctx, c) | A.view_vars(self.ctx, c) \
                | {k for n, k in C.USED_LOCALS if n == c}
            for ins in self.ctx.chunk(c).ins:
                if ins.name == 'TELEPORT':
                    DialogBuilder._reads(ins.args, c, reads)
                elif ins.name == 'SET' and len(ins.args) == 2:
                    e = C.unwrap(ins.args[1])
                    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] in C.BIT_MODES and C.unwrap(e[1][0]) == ins.args[0]:
                        DialogBuilder._reads(e[1][2], c, reads)
        return {k: v for k, v in env.items() if k in reads and type(v) in (int, str)}

    def matched_switches(self, key, addr, stack, env):
        """The COMPAREs around a dialog's start or a resume point whose case was already found, {('cmp', call
        depth): state} as dlgbuild keeps it, so the ORELSE behind them stays skipped: the Tari gate guard (GPL
        118@0x0642) asked again in his ORELSE case after `case 243` had asked. Only one whose rest still has an
        ORELSE (or a case 0, which an empty switch would match): carrying the others would only make copies.
        DS2 too: the overheard talk of GPL 299@0x019f played a second one, scenario ds2_overheard_talk_once."""
        out = {}
        for d, (k, a) in enumerate(tuple(stack) + ((key, addr),)):
            if not env.get(('cmp', d), (None, False))[1]:
                continue
            ch, depth = self.chunk(k), 0
            for ins in ch.ins[ch.index(a):]:
                if ins.name == 'COMPARE':
                    depth += 1
                elif ins.name == 'CMPEND':
                    depth -= 1
                    if depth < 0:
                        break
                elif not depth and (ins.name == 'ORELSE' or ins.name == 'IFCOMPARE' and ins.args[0] == ('num', 0)):
                    out['cmp', d] = (('num', 0), True)
                    break
        return out

    def text_of(self, e, env, cid):
        return C.print_text(e, env, cid)

    def mas_talkers(self):
        """Objects the region's own MAS gives a talk handler: their ARE actors carry the dialog."""
        if self._mas_talkers is None:
            from translate import driver
            self._mas_talkers = {o for o, _c, _a in driver.talk_triggers(self.ctx.g, self.rid)}
        return self._mas_talkers

    def redials(self, oid, ins, env, cid):
        """A handler's CREATE_TALKTO_TRIGGER for a placed object must be written: its ARE dialog need not be this one,
        because the game's scripts give it several (DS2 GPL 288@0x0063: the miners 274 to 276 once their gate opened).
        In DS1 handle GPL 19 (Loweman and Nnamdi). Other handlers need their own talk checks."""
        if self.ctx.game == 'ds1' and cid != 19:
            return False
        from translate import driver
        o, c = C.static(ins.args[0], env, cid), C.static(ins.args[1], env, cid)
        if oid not in self.mas_talkers() or not isinstance(o, int) or not isinstance(c, int) \
                or len(driver.talk_choices(self.ctx.g, oid)) < 2:
            return False
        self.ctx.later_dialogs.setdefault(oid, set()).add(C.dlg_name(c, o))
        return True

    def flush(self, env, actions):
        t = C.join_text([env.pop('text', '')])
        if t:
            actions.append(f'DisplayStringNoName(Myself,{self.ctx.string_ref(t)})')

    def record_move(self, key, ins, env, path, actions):
        cid = self.cid(key)
        v = [C.static(a, env, cid) for a in ins.args]
        if not all(isinstance(x, int) for x in v):
            self.note(key, ins, 'move trigger with computed arguments', actions); return
        if ins.name == 'CREATE_MOVE_TILE_TRIGGER':
            box, (off, ch, gate) = (v[0], v[1], 1, 1), v[2:5]
        else:
            box, (off, ch, gate) = tuple(v[0:4]), v[4:7]
        group = MOVE_GROUP.get((self.ctx.game, self.rid))
        if group:
            if ins.addr == group[0]:
                actions.append(f'SetGlobal("{group[1]}","GLOBAL",1)')
        elif (box, off, ch, gate) in movelatch.boxes(self.ctx.g, self.ctx.game, self.rid):
            actions.append(f'SetGlobal("{movelatch.var(self.rid, ch, off)}","GLOBAL",1)')
        elif C.simplify(path) != ('const', True):
            self.note(key, ins, 'move trigger registered under a condition; registered always', actions)
        self.moves.append((box, off, ch, gate))

    # ---------------------------------------------------------------- resumable units
    # A script runs one block per tick. A unit is everything reachable from an entry point within one block
    # (path splitting with a static environment). Where that stops being exact or affordable, the path is
    # cut: it sets the PC variable to a resume point, and the next tick continues there from the real
    # (now written) globals. Unit 0 starts from the trigger (PC = 0); unit n runs while PC = n.
    def open_doors_only(self, key, addr, units, ntodo):
        """A sight handler whose only effect is to open closed doors (GPL 56@0x0605: a follower opens the door in
        whose x column it stands) -> one unit with just the paths that open one, `self.opens_doors` set; any other
        handler: `units` unchanged. Each path tests OpenState(door,FALSE), so its block stops matching once the door is
        open, and it may go before the FOLLOW walk (follow_blocks), which starved it. The paths that do nothing must
        go: their blocks would match on every pass and Stop() the walk. So must the writes of GPL locals, which
        no other run reads (fresh_locals), and the branch budget's cut, whose block matches just as often: a handler
        cut into several units is walked again with a larger budget (a resumed unit also loses SET_OTHER's door and
        GETXY's object). `ntodo`: where this handler's TODOs start in self.todo."""
        def gaps(us):
            return any(a.startswith('//') and 'TODO' in a for _, ps in us for _, acts in ps for a in acts)
        def opened(paths):
            out = []
            other1 = f'SetGlobal("{C.OTHER1_GLOBAL}",'
            for f, acts in paths:
                # SET_OTHER(door) also writes DS_OTHER1 (0: a door has no object id): kept on the paths that
                # open a door, but no effect of its own (a path that only writes it is one that does nothing)
                real = [a for a in acts if not a.startswith('//') and not _LOCAL_SET.match(a)
                        and not a.startswith(f'SetGlobal("{self.pc}"') and not a.startswith(other1)]
                doors = [m.group(1) for a in real for m in [re.match(r'OpenDoor\("(\w+)"\)$', a)] if m]
                if any(not re.match(r'(OpenDoor|Unlock)\("', a) for a in real) or (real and not doors):
                    return None
                both = f[1] if f[0] == 'and' else [f]
                if any(('lit', f'OpenState("{d}",FALSE)') not in both for d in doors):
                    return None
                if real:
                    out.append((f, [a for a in acts if a.startswith('//') or a in real or a.startswith(other1)]))
            return out
        got = [opened(ps) for _, ps in units]
        if None in got or not any(got) or len(units) == 1 and gaps(units):
            return units
        if len(units) > 1:
            todo, moves, snap = list(self.todo), list(self.moves), self.ctx_snapshot()
            del self.todo[ntodo:]
            self.wide = True
            try:
                wide = self.walk_units(key, addr)
            finally:
                self.wide = False
            got = [opened(wide[0][1])]
            if len(wide) > 1 or not got[0] or gaps(wide):
                self.todo[:], self.moves[:] = todo, moves
                self.ctx_restore(snap); self.units = units
                return units
        self.opens_doors = True
        self.units = [(0, got[0])]
        return self.units

    def build_units(self, key, addr, first=0):
        """Task ds2-bcs-shared-tail-units: every resume unit (and every split path inside one) that reaches the same
        point walks the rest of the code again with its own splits (DS438: GPL 245's tail after each WHILE loop
        iteration). For a big handler or init (estimate over JOIN_FROM), the walk is retried with a join at the
        point that would save the most (the blocks below it, times 1 - 1/visits): a path that reaches it cuts
        there (`resume: join`), so the code below is one resume unit. A join is kept only when the estimate drops
        below JOIN_GAIN of the best so far, no TODO is added and no site loses its last translated copy (a resumed unit loses the walk's static values:
        an object register, a computed TELEPORT). It costs the paths through it one tick."""
        ntodo, nmoves = len(self.todo), len(self.moves)
        snap = self.ctx_snapshot()
        size = lambda us: sum(bcs_estimate(ps) for _, ps in us)
        job = (key, addr, first, self.rid, self.host, self.owner, self.pc, self.gname, getattr(self, 'stop', None),
               getattr(self, 'seed', None))
        if self.pc in FEW_PASSES | ONE_PASS:
            return self.walk_units(key, addr, first)
        hint = tryhints.find_joins(self.ctx.game, job)
        if hint:
            self.joins = frozenset(hint[0])
            units = self.walk_units(key, addr, first)
            self.joins = frozenset()
            lost, fits = {w for w, _t, _y in self.todo[ntodo:]} - self.done, size(units) == hint[1]
            if fits and not (lost and hint[0]):
                return units
            if fits:                                   # does the plain walk translate one of these?
                got = units, self.todo[ntodo:], self.moves[nmoves:], self.ctx_snapshot(), self.dying_units
                del self.todo[ntodo:]; del self.moves[nmoves:]; self.ctx_restore(snap)
                self.walk_units(key, addr, first)
                fits = not lost & self.done
            else:
                tryhints.stale(f'script {self.pc}', 'joins', self.ctx.game, tryhints._join_key(job))
            del self.todo[ntodo:]; del self.moves[nmoves:]; self.ctx_restore(snap)
            if fits:
                self.units, self.dying_units = units, got[4]
                self.todo.extend(got[1]); self.moves.extend(got[2]); self.ctx_restore(got[3])
                return units
        units = self.walk_units(key, addr, first)
        if not self.side_ifs or sum(len(ps) for _, ps in units) < 32:
            return units
        est = size(units)
        if est < JOIN_FROM:
            return units
        est0 = est
        best = (est, units, self.todo[ntodo:], self.moves[nmoves:], self.ctx_snapshot(), self.visits, self.below,
                self.dying_units)
        n_todo, kept, tried, done = len(set(self.todo[ntodo:])), frozenset(), set(), self.done
        dialogs = set(getattr(self.ctx, 'script_dialogs', ()))
        for i in range(JOIN_BIG_MAX):
            big = best[0] > JOIN_BIG
            if i >= JOIN_MAX and not big:
                break
            p = self.pick_join(best[5], best[6], kept | tried)
            if p is None:
                break
            tried.add(p)
            del self.todo[ntodo:]; del self.moves[nmoves:]; self.ctx_restore(snap)
            self.joins = kept | {p}
            units = self.walk_units(key, addr, first)
            est = size(units)
            # and the same dialog copies as the plain walk: a resumed unit starts a dialog with fewer seed values
            # (driver.script_dialog), a new copy that may have lost a known TELEPORT destination, or another
            # existing copy instead of the plain walk's (DS1 D1RG2A lost S002DEFB / S00283F9, verifier fail 1)
            new_todo = len(set(self.todo[ntodo:])) - n_todo
            new_dlg = len(set(getattr(self.ctx, 'script_dialogs', ())) ^ dialogs)
            lost = self.lost_sites(done, ntodo)
            if os.environ.get('DS_JOIN_LOG'):
                print(f'  join try {key[0].strip()}{key[1]}@{addr:#06x} at {p[0][0].strip()}{p[0][1]}@{p[1]:#06x} '
                      f'depth {len(p[2]) if len(p) > 2 else "any"}: {best[0]} -> {est}, todo {new_todo:+d}, new dialogs {new_dlg}'
                      f'{", LOST " + " ".join(sorted(lost)) if lost else ""}', flush=True)
            if est < best[0] * (JOIN_BIG_GAIN if big else JOIN_GAIN) and new_todo <= 0 and not new_dlg \
                    and not lost:
                kept = self.joins
                best = (est, units, self.todo[ntodo:], self.moves[nmoves:], self.ctx_snapshot(), self.visits,
                        self.below, self.dying_units)
        if kept and os.environ.get('DS_JOIN_LOG'):
            print(f'  joins {key[0].strip()}{key[1]}@{addr:#06x}: {len(kept)} kept of {len(tried)}, estimate '
                  f'{est0} -> {best[0]}', flush=True)
        tryhints.note_joins(self.ctx.game, job, kept, best[0], len(tried))
        self.joins = frozenset()
        self.units, self.dying_units = best[1], best[7]
        del self.todo[ntodo:]; del self.moves[nmoves:]
        self.todo.extend(best[2]); self.moves.extend(best[3]); self.ctx_restore(best[4])
        return self.units

    def lost_sites(self, done, ntodo):
        """The sites of `done` (the plain walk's) that no path of the last walk translates and one leaves as a TODO. A
        site that one path translates and another does not has its TODO text in both walks, so the count of texts
        cannot show the loss (D2RG36's sleepers, GPL 244@0x0892; task join-drops-translated-site)."""
        return done & {where for where, _text, _why in self.todo[ntodo:]} - self.done

    def ctx_snapshot(self):
        """The script dialogs and object trigger handlers a walk registered (driver.script_dialog,
        entity_handler), to undo a rejected join walk's. A rejected walk's handler stayed registered and
        shifted the numbers of later ones: DS2 object 1318 got a GPL 17 NOORDERS handler 1 that nothing
        sets, so the ending's TN1318 became 2 (task bafbuild-switch-cut-self-loop, ds2_ending_movie)."""
        c = self.ctx
        hs = handlers = getattr(c, 'handlers', None)
        if hasattr(c, '_log'):
            # a dialog worker's recording ctx (driver._RecordCtx) replays its log into the real ctx, rejected walks'
            # registrations included: undoing them here only would number the later handlers differently there
            hs = None
        elif isinstance(handlers, dict):
            hs = ({k: list(v) for k, v in handlers.items()},
                  {k: list(v) for k, v in getattr(c, 'handler_regions', {}).items()})
        toggles = {k: set(getattr(c, k, ())) for k in ('toggles', 'toggle_actors')} if hs is not None else None
        if not hasattr(c, 'script_dialogs'):
            return (None, hs, toggles)
        return ((dict(c.script_dialogs), set(c.requested), type(c.queue)(c.queue),
                 {k: set(v) for k, v in c.dialog_hosts.items()},
                 {k: (n, set(s)) for k, (n, s) in getattr(c, 'dialog_jobs', {}).items()},
                 dict(c.dialog_leaders), dict(c.dialog_followers)), hs, toggles)

    def ctx_restore(self, snap):
        snap, hs, toggles = snap
        c = self.ctx
        for k, v in (toggles or {}).items():      # a door only a rejected walk toggles got blocks nothing starts
            if hasattr(c, k):
                setattr(c, k, set(v))
        if isinstance(hs, tuple):                 # in place: the handler lists are the ctx's own
            hs, regions = hs
            if hasattr(c, 'handler_regions'):
                c.handler_regions = {k: list(v) for k, v in regions.items()}
            for k in [k for k in c.handlers if k not in hs]:
                del c.handlers[k]
            for k, v in hs.items():
                c.handlers.setdefault(k, [])[:] = v
        if snap is not None:
            c.script_dialogs, c.requested, c.queue = dict(snap[0]), set(snap[1]), type(snap[2])(snap[2])
            c.dialog_hosts = {k: set(v) for k, v in snap[3].items()}
            c.dialog_jobs = {k: (n, set(s)) for k, (n, s) in snap[4].items()}
            c.dialog_leaders, c.dialog_followers = dict(snap[5]), dict(snap[6])

    @staticmethod
    def pick_join(visits, below, skip):
        """The point a join saves the most at: the estimated bytes of the blocks below it, times 1 - 1/visits."""
        gain = {p: b * (1 - 1 / visits[p]) for p, b in below.items() if visits[p] >= 2 and p not in skip}
        # a (chunk key, address) group joins that point under every call stack at once (GPL 196's runner
        # subroutines are called from several sites, 245 <-> 256 recurse): one try instead of one per stack
        groups, size = collections.Counter(), collections.Counter()
        for p, g in gain.items():
            groups[p[:2]] += g; size[p[:2]] += 1
        gain.update((q, g) for q, g in groups.items() if size[q] >= 2 and q not in skip)
        return max(gain, key=lambda p: (gain[p], repr(p))) if gain else None

    def join_points(self, key):
        """Addresses in a chunk where control flow can meet: forward jump targets and call returns."""
        if key not in self.cands:
            pts = set()
            for ins in self.chunk(key).ins:
                n, nxt = ins.name, ins.addr + ins.size
                if n in ('IF', 'WHILE'):
                    pts.add(self.chunk(key).false_target(ins))
                elif n in ('ELSE', 'JUMP', 'ORELSE', 'IFCOMPARE'):
                    t = gplir.addr_of(ins.args[0] if n != 'IFCOMPARE' else ins.args[1])
                    if t > ins.addr:
                        pts.add(t)
                elif n in ('CALL_LOCAL', 'CALL_GLOBAL'):
                    pts.add(nxt)
            self.cands[key] = pts
        return self.cands[key]

    def walk_units(self, key, addr, first=0):
        self.trail, self.visits, self.below = [], collections.Counter(), collections.Counter()
        self.done = set()                                  # the sites a path of this walk translates (lost_sites)
        self.dying_units = {}                              # the units the area script runs (dying_cut): id -> living twin
        st0 = getattr(self, 'call_stack', ())
        self.units, self.resume_ids, self.pending = [], {}, [(first, key, addr, st0, ())]
        self.faces = collections.defaultdict(set)     # resume point -> the '_face' of each path into it
        self.draws, self.kept = {}, {}                # kept: resume point -> its first actions (runtime.keep_locals)
        if first:
            self.resume_ids[(key, addr, st0, ())] = first
        ar = self.ctx.areas.get(self.rid)
        env0 = {'_geom': areaproj.of(ar, self.ctx.scale)} if ar is not None and hasattr(ar, 'crop') else {}
        if self.handler:
            # before a handler runs, DSUN.EXE puts the acting party member's cell in gname[1]/[2] (1A0A:0256, as
            # GETXY; yuan-ti dsun-exe-reference "Object"): scripts compare and use it without a GETXY of their own
            # (gap-cond-event-cell-region). The party moves as one: Player1 stands in.
            env0['getxy'] = env0['_reg_getxy'] = 'Player1'
        if self.handler and self.owner is not None and self.host != 'region':
            env0['_owner'] = (self.owner, self.host in ('actor', 'sensor'))  # gname[6]/[7]: id + Range (core)
            if self.host == 'sensor':
                env0['_sensor'] = True
            if getattr(self, 'dead', False):
                env0['_dead'] = self.owner    # DS2 death handler: gname[6]/[7] is a corpse (actions.GIVE)
        if getattr(self, 'usewith_item', None) is not None:
            env0['_usewith_item'] = self.usewith_item  # USEWITH: gname[7] is the item used (GPL 124@0x02c1)
            if getattr(self, 'carried_pair', False):
                env0['_carried_pair'] = True           # NAMETONUM(gname[7]) is its id (core.static)
            if self.owner is not None:
                # USEWITH: gname[8] (OTHER) is the target object (GPL 137@0x01e8 SET_OTHER(gname[8])). Of several
                # copies it is this one (the sand piles GPL 149@0x0366 digs away one at a time)
                C.set_register(env0, C.REG_OTHER, 'Myself' if self.host == 'actor' else
                               f'"{C.obj_script_name(self.owner)}"', self.owner)
        elif getattr(self, 'other_is_owner', False) and self.owner is not None:
            # object triggers (USE/LOOK/ATTACK/PICKUP) and USEWITH: before the handler, DSUN.EXE puts the target in
            # 37B7:0003 = gname[8] (yuan-ti dsun-exe-reference "Trigger lists"); GPL 124@0x0e35 SET_OTHER(gname[8])
            # then switches on gname[12] over the 15 objects the handler is registered on
            C.set_register(env0, C.REG_OTHER, f'"{C.obj_script_name(self.owner)}"', self.owner)
        if getattr(self, 'no_field7', False):
            # GET_FIELD(gname[8], 7): DS2's EXE (ovr35+0x2327) knows field 7 of an item record only and answers else
            # 9999, so GPL 31@0x0e73 `> 0` always revives Cleave (GPL 241@0x157f Donno)
            env0['f7', abs(self.owner)] = 9999
        if getattr(self, 'usewith_point', False) and self.owner is not None:
            env0['_usewith_point'] = self.owner         # an info point, no actor (actions: TRANSFORM)
        if self.click_owner is not None:
            env0['_click_owner'] = self.click_owner
            env0['_click_here'] = self.click_owner         # not passed on to dialogs: Myself is the clicked copy here
            if getattr(self, 'click_point', False):        # not passed on to dialogs: Myself is the info point here
                env0['_click_point'] = self.click_owner
            if getattr(self, 'click_gname7', False):
                env0['_click_gname7'] = True
        if self.handler and self.actor:
            env0['_actor'] = self.actor
            if self.actor == 'pc' and self.host != 'region':
                # USE, LOOK, USEWITH, PICKUP: gname[6] is the party member who did it (DSUN.EXE writes the actor before
                # the script, dsun-exe-reference "Trigger lists"), not the object: GPL 165@0x0040 hurts the one who
                # touched the trap. An area-hosted one had no gname[6], a creature's took the creature
                C.set_register(env0, 6, 'Player1')
            if self.actor == 'attacker' and self.owner in getattr(self.ctx, 'scenery_actors', ()):
                C.set_register(env0, 6, 'Player1')         # no creature attacks a door (GPL 138: who breaks it down)
        if self.walker is not None:
            env0['_walk_creature'] = self.gname[6]
            C.set_register(env0, 6, f'"{C.obj_script_name(self.walker)}"', self.walker)
        elif self.party_walker:
            env0['_party_walker'] = True               # core.field_formula: no name(-N) is gname[6]
        here = {d.oid for _w, grp, _t in getattr(ar, 'door_groups', []) for d in grp}
        # core.door_of: object id -> (its ARE door, placed in this region), or None
        env0['_door'] = lambda oid: (lambda ref: ref and (ref, oid in here))(self.ctx.door(oid))
        env0['_scenery'] = lambda oid: oid in scenery_ids(self.ctx, self.rid)   # core.scenery_of
        env0['_nowhere'] = lambda oid: not (self.ctx.times_placed(self.rid, oid) or self.ctx.placed_actor(oid)
                                            or self.ctx.is_made(oid))           # core.get_los_formula
        env0['_placed'] = lambda oid: placed_cells(ar, oid)                     # core.scenery_cell_formula
        env0['_mirror'] = self.ctx.range_mirror      # core.mirror_formula: party-to-creature RANGE
        env0['_other_copies'] = self.ctx.other_copies                           # core.other_copies_formula
        if self.walk_box is not None:
            env0['_walk_box'] = self.walk_box
        if self.pc in ONE_PASS:
            env0['_one_pass'] = True                       # core.bit_set_actions
        env0.update(self.seed)
        if self.handler and self.host == 'actor':
            env0.update(patrol.group_ids(self.ctx.game, key, self.owner))   # a road soldier's gnum[31] / gnum[12]
        if getattr(self, 'speaker', None) is not None:
            env0['_speaker'] = self.speaker            # a talk dialog's call: whose script it is (actions: HUNT)
        self.start_cell = {k: env0.get(k) for k in GETXY_STATE}
        fresh, resets = {}, []
        if not first and (self.handler and key[0] == 'GPL ' or key[0] == 'MAS '):
            fresh, resets = self.fresh_locals(self.cid(key))
        self.resets, self.dlg_code = set(resets), set()
        while self.pending:
            uid, k, a, st, locs = self.pending.pop(0)
            self.unit, self.paths, self.max_depth = uid, [], FEW_DEPTH if self.pc in FEW_PASSES | ONE_PASS else MAX_DEPTH
            self.dying = (DEAD_OWNER, True) in locs
            if self.dying:                                 # hosted on the area: the owner is no longer Myself
                self.dying_units[uid] = None
                C.GNAME_OBJECT[6] = C.GNAME_OBJECT[7] = f'"{C.obj_script_name(self.owner)}"'
            self.max_paths = MAX_SWITCH_PATHS if self.wide and self.pc not in ONE_PASS else FEW_PATHS if self.pc in FEW_PASSES else ONE_PATHS if self.pc in ONE_PASS else MAX_PATHS
            self.prefixes = []
            env = dict(env0); env.update(fresh if uid == 0 else locs)
            env.update(env.pop(CELLS, ()))                 # the cells a TELEPORT ahead reads (teleport_locals)
            if self.dying:
                env['_owner'] = (self.owner, False)
            if uid:
                env['_resumed'] = True                    # core.others_formula: who runs this unit
                env['_face'] = f'@{uid}'
            if uid and env.get('_actor') == 'attacker':
                env['_actor'] = 'attacked'                 # AttackedBy no longer holds (core.actor_formula)
            if not uid and self.sight_range is not None:
                env['_sight_range'] = self.sight_range     # the party is within it now (dispatch_guard)
            self.run(k, a, st, env, ('const', True), list(resets) if uid == 0 else list(self.kept.get(uid, ())))
            self.resolve_prefixes()
            self.units.append((uid, self.paths))
            if self.dying:
                self.dying = False
                C.GNAME_OBJECT.update({k: v for k, v in self.gname.items() if k in (6, 7)})
            if len(self.units) > MAX_UNITS:
                self.note(k, None, f'more than {MAX_UNITS} resume points; rest not translated')
                break
        for (k, a, st, locs), uid in self.resume_ids.items():
            if uid in self.dying_units:
                self.dying_units[uid] = self.resume_ids.get((k, a, st, tuple(x for x in locs if x[0] != DEAD_OWNER)))
        self.resolve_faces()
        if resets:
            self.keep_read_resets(self.cid(key), resets)
        return self.units

    def resolve_faces(self):
        """Write the picture on show in the resume points' dialog starts (START_FACE), where all paths into the point
        agree on it. The points are not split by it: that would number them differently."""
        def shown(uid, seen):
            out = set()
            for f in self.faces.get(uid, (None,)):
                if isinstance(f, str):
                    n = int(f[1:])
                    if n not in seen:
                        seen.add(n); out |= shown(n, seen)
                else:
                    out.add(f)
            return out

        def face(m):
            got = shown(int(m[1]), {int(m[1])})
            return START_FACE.format(*got) if len(got) == 1 and None not in got else ''
        for _uid, paths in self.units:
            for _f, acts in paths:
                acts[:] = [_FACE_LATER.sub(face, a) for a in acts]

    @staticmethod
    def is_local(k):
        return isinstance(k, tuple) and len(k) == 3 and k[0] in ('lflag', 'lnum', 'lbignum')

    def fresh_locals(self, chunk):
        """GPL locals (lflag/lnum/lbignum) are per-call stack state that start at 0 (GPL semantics), but they
        are GLOBALs here (core.var_name): an earlier run of the handler leaves its values. A handler's entry
        (unit 0, never a resume) starts with its chunk's locals at 0, statically and at runtime (resets).
        GPL 47@0x02fb: the random switch sets lflag[1] or [2]; the stale other flag made impossible paths.
        So do the locals of the chunks it calls (CALL_GLOBAL, transitively), as in DialogBuilder.fresh_locals (task
        script-dialog-called-chunk-locals: Acar's GPL 128 runs GPL 129's menu, whose exit flag L129F04 = 1 from
        the first talk closed his questions for good); of those only the ones some code reads.
        And of a region's init (MAS): on a second arrival GPL 119's room loop saw its end flag still set, never
        looked for the party's room and left GN012 at 0 (DS2 D2RG41, task init-locals-stale-on-return)."""
        from translate.dlgbuild import DialogBuilder
        keys = set()
        chunks = self.called_chunks(chunk)
        for c, code in chunks.items():
            for ins in code:
                DialogBuilder._reads(ins.args if c == chunk else self.read_args(ins), c, keys)
        keys = sorted((k for k in keys if self.is_local(k) and k[2] in chunks), key=lambda k: (k[2] != chunk, k[2], k))
        # a tested string starts empty (core.string_test_var)
        strs = [(n, c) for c, n in C.STRING_TESTS if c in chunks]
        return ({**{k: 0 for k in keys}, **{('lstr', n, c): '' for n, c in strs}},
                [f'SetGlobal("{v}","GLOBAL",0)' for v in
                 [C.var_name(*k) for k in keys] + [C.string_test_var(n, c) for n, c in strs]])

    def called_chunks(self, chunk):
        from translate.dlgbuild import called_chunks
        mas = self.rid is not None and chunk == self.cid(('MAS ', self.rid))      # a region's init
        return called_chunks(lambda c: self.chunk(('MAS ', self.rid) if mas and c == chunk else ('GPL ', c)), chunk)

    def keep_read_resets(self, chunk, resets):
        """Drop the entry resets of locals that nothing reads at runtime (every read folded statically). A
        dialog the handler starts reads locals at runtime: then all resets of the handler's own chunk stay, and
        those of the called chunks' locals that the code from the dialog's start on reads. No others: other
        handlers share these GLOBALs (the region 29 handlers that call GPL 137 cleared the flag its water jug
        dialog S1379593 was about to test)."""
        paths = [p for _, ps in self.units for p in ps]
        live, own = set(), f'L{chunk:03d}'
        if any(a.startswith(DIALOG_START[:40]) for _, acts in paths for a in acts):
            live = self.dialog_reads() | {n for r in resets if (n := r.split(chr(34))[1]).startswith(own)}
        text = repr([f for f, _ in paths]) + repr([[a for a in acts if a not in resets] for _, acts in paths])
        names = {r: r.split(chr(34))[1] for r in resets}
        live = live | R.read_names(a for _, acts in paths for a in acts)
        keep = [r for r in resets if f'"{names[r]}"' in text or names[r] in live]
        drop = set(resets) - set(keep)
        if drop:
            self.units = [(uid, [(f, [a for a in acts if a not in drop]) for f, acts in ps])
                          for uid, ps in self.units]

    @staticmethod
    def read_args(ins):
        """What an instruction reads: its arguments without a SET's target, and a menu's texts and conditions."""
        out = list(ins.args[1:] if ins.name == 'SET' else ins.args)
        if ins.name == 'MENU' and ins.extra:
            out += [x for text, _func, cond in ins.extra['entries'] for x in (text, cond)]
        return out

    @staticmethod
    def next_code(ch, ins):
        """The addresses in chunk `ch` that can run right after `ins`, its local calls and menu replies included."""
        n, out = ins.name, []
        if n in ('IF', 'WHILE'):                           # a false IF jumps to its ELSE and runs what is behind that
            out.append(ch.false_target(ins))
        elif n in ('ELSE', 'WEND', 'JUMP', 'ORELSE', 'CALL_LOCAL'):
            out.append(gplir.addr_of(ins.args[0]))
        elif n == 'MENU' and ins.extra:                    # a reply calls its function and comes back
            out.extend(gplir.addr_of(f) for _text, f, _cond in ins.extra['entries'])
        elif n == 'IFCOMPARE':
            out.append(gplir.addr_of(ins.args[1]))
        if n not in ('ELSE', 'WEND', 'JUMP', 'EXIT_GPL', 'LOCAL_RET', 'END_FUNCTION'):
            out.append(ins.addr + ins.size)
        return out

    def dialog_reads(self):
        """The names of the locals that the code of this walk's dialogs reads: from each start and return address
        (dlg_code) on, the chunks it calls included."""
        from translate.dlgbuild import DialogBuilder
        todo, seen, keys, names = list(self.dlg_code), set(), set(), set()
        while todo:
            key, a = todo.pop()
            if (key, a) in seen:
                continue
            seen.add((key, a))
            try:
                ch = self.chunk(key)
            except Exception:                              # a call into a chunk the game lacks
                continue
            i = ch.index(a)
            if i is None:
                continue
            ins, cid = ch.ins[i], self.cid(key); n = ins.name
            names |= {C.string_test_var(k, c) for c, k in C.STRING_TESTS if c == cid}
            DialogBuilder._reads(self.read_args(ins), cid, keys)
            todo.extend((key, t) for t in self.next_code(ch, ins))
            if n == 'CALL_GLOBAL':
                t = C.static(ins.args[1], {}, cid)
                if isinstance(t, int):
                    todo.append((('GPL ', t), C.call_entry(t, gplir.addr_of(ins.args[0]))))
        return names | {C.var_name(*k) for k in keys if self.is_local(k)}

    def code_after(self, key, addr):
        """(variable keys read, variable keys written, whether gname[12] is read) by the code of this chunk that
        can run from `addr` on, its CALL_LOCALs included."""
        if (key, addr) in self.after:
            return self.after[key, addr]
        from translate.dlgbuild import DialogBuilder
        ch, cid = self.chunk(key), self.cid(key)
        todo, seen, reads, writes, other1 = [addr], set(), set(), set(), False
        while todo:
            a = todo.pop()
            i = ch.index(a)
            if a in seen or i is None:
                continue
            seen.add(a)
            ins = ch.ins[i]; n = ins.name
            other1 = other1 or C.uses_register(ins, C.REG_OTHER1)
            tgt = C.unwrap(ins.args[0]) if ins.args and (n == 'SET' or n in INCDEC or n.endswith('=')) else None
            if tgt is not None and tgt[0] == 'var':
                writes.add(C.var_key(tgt, cid))
            DialogBuilder._reads(self.read_args(ins), cid, reads)
            if n == 'SET':                      # v = RANGE(a, NUMTONAME(lnum[0])) reads the object (known_objects)
                DialogBuilder._reads(C.range_object_vars(ins.args[1]), cid, reads)
            todo.extend(self.next_code(ch, ins))
        self.after[key, addr] = reads, writes, other1
        return self.after[key, addr]

    def object_locals(self, key, addr, env):
        """Static values a cut to (key, addr) must carry because the script picked an object before it: DS2 GPL
        45@0x0aa8 rolls which soldiers appear (`lnum[15] = NAMETONUM(name(-131))`), CLONEs their escort in a WHILE
        and then switches on NUMTONAME(lnum[15]). Each pick is its own resume point. {} when no local that holds an
        object is read after the cut; else those, the numbers read with them (the CLONE's cell) and gname[12] (the
        leader the copies FOLLOW). A local the later code writes stays out: a loop counter would unroll the loop."""
        cid = self.cid(key)
        held = {k: v for k, v in env.items() if self.is_local(k) and k[2] == cid
                and (type(v) is int or C.name_value(v) is not None)}
        if all(type(v) is int for v in held.values()):
            return {}
        reads, writes, other1 = self.code_after(key, addr)
        held = {k: v for k, v in held.items() if k in reads and k not in writes}
        if all(type(v) is int for v in held.values()):
            return {}
        return {**held, **(self.known_other1(env) if other1 else {})}

    def sleeper(self, key, addr, env):
        """gname[8] for a cut to (key, addr), when it holds a still object of doors.SLEEPERS that the code from there on
        transforms: DS2 GPL 244@0x083e finds the sleeper with RANGE, then its WHILE at 0x0869 transforms it. When
        the area's init grew past JOIN_FROM, a join cut between the two and the TRANSFORM was lost: nobody woke up in
        D2RG36 (suite-fix-ds2-older-failures). Not one this walk has transformed: the next pass made it again."""
        if self.held_sleeper(env) is None or self.sleeper_gone(env) or not self.transforms_other(key, addr):
            return ()
        return tuple((k, env[k]) for k in C.OTHER_KEYS if env.get(k) is not None)

    def held_sleeper(self, env):
        """The object id in gname[8], when it is a still object of this region's doors.SLEEPERS; else None."""
        import doors
        oid = env.get(f'_regid{C.REG_OTHER}')
        return oid if C.GAME == 'ds2' and oid in doors.SLEEPERS.get(self.rid, ()) else None

    def sleeper_gone(self, env):
        """Has this walk transformed the sleeper gname[8] names? One pass transforms every placement of it
        (instances.py), so the loop's next RANGE is 999 in DS and the loop is over: GPL 244@0x0168-0x0209."""
        oid = self.held_sleeper(env)
        return oid is not None and f'"{C.obj_script_name(oid)}"' in env.get('_gone', ())

    def transforms_other(self, key, addr):
        """Can code of this chunk that runs from `addr` on reach a TRANSFORM (REQUEST 9) of gname[8]?"""
        ch, todo, seen = self.chunk(key), [addr], set()
        while todo:
            a = todo.pop()
            i = ch.index(a)
            if a in seen or i is None:
                continue
            seen.add(a)
            ins = ch.ins[i]; n = ins.name
            if n == 'REQUEST' and C.unwrap(ins.args[0]) == ('num', 9) and C.uses_register(ins.args[1], C.REG_OTHER):
                return True
            todo.extend(self.next_code(ch, ins))
        return False

    @staticmethod
    def party_step(ins, env, cid):
        """`v = GETPARTY(v)`, v known: the next party slot -> (v's key, slot, or None when there is no further one).
        DSUN.EXE's GETPARTY yields the members in order, sets gname[8] to each, then returns 9999."""
        tgt, val = ins.args[0], C.unwrap(ins.args[1])
        if tgt[0] != 'var' or val[0] != 'call' or val[1].name != 'GETPARTY' or not val[1].args:
            return None
        at = C.static(val[1].args[0], env, cid)
        if at not in (9999, *C.PARTY_SLOTS):               # 9999 starts the walk
            return None
        slot = C.PARTY_SLOTS[0] if at == 9999 else at + 1
        return C.var_key(tgt, cid), slot if slot in C.PARTY_SLOTS else None

    @staticmethod
    def party_lost(ins, env, cid):
        """`v = GETPARTY(v)` whose v a cut inside the loop's body lost: the variable, else None. Its global has it, since
        party_step writes each slot there."""
        tgt, val = ins.args[0], C.unwrap(ins.args[1])
        if tgt[0] != 'var' or tgt[1] not in ('lnum', 'gnum') or val[0] != 'call' or val[1].name != 'GETPARTY' \
                or list(val[1].args) != [tgt] or env.get(C.var_key(tgt, cid)) is C.OPAQUE \
                or C.static(tgt, env, cid) is not None:
            return None
        return tgt

    @staticmethod
    def party_loop(ch, start, wend, env, cid):
        """Is start..wend a walk over the party (`WHILE ..: v = GETPARTY(v)`, v known)? DS does it in one go, so its
        passes, five at most, follow each other in one response as far as the branch budget lets them."""
        return any(i.name == 'SET' and C.unwrap(i.args[1])[0] == 'call' and C.unwrap(i.args[1])[1].name == 'GETPARTY'
                   and C.unwrap(i.args[0])[0] == 'var' and type(env.get(C.var_key(i.args[0], cid))) is int
                   for i in ch.ins[ch.at[start]:ch.at[wend] + 1])

    def cell_choices(self, key, ins, env):
        """The party's TELEPORT (or an `ACCUM <= CLONE(name(-n), ..)`, DS2 GPL 162@0x0735) to a cell in locals that
        this path lost: the values the chunk gives them, as [{variable: constant}] of each stretch of code that sets
        them all; [] when known, or not such a set."""
        made = C.unwrap(ins.args[0]) if ins.name == 'ACCUM' else ()
        if made[:1] == ('call',) and made[1].name == 'CLONE' and C.unwrap(made[1].args[0])[0] == 'name':
            cell = made[1].args[2:4]
        elif ins.name == 'TELEPORT' and C.obj_ref(ins.args[0], env, self.cid(key)) == 'Player1':
            cell = ins.args[1:4]
        else:
            return []
        from translate.dlgbuild import DialogBuilder
        cid, reads = self.cid(key), set()
        DialogBuilder._reads(cell, cid, reads)
        if not reads or not all(self.is_local(k) and k[2] == cid for k in reads) \
                or all(type(env.get(k)) is int for k in reads):
            return []
        out, now = [], {}
        for i in self.chunk(key).ins:
            if i.name != 'SET':
                now = {}
                continue
            tgt = C.unwrap(i.args[0])
            if tgt[0] == 'var' and C.var_key(tgt, cid) in reads:
                now[C.var_key(tgt, cid)] = C.static(i.args[1], {}, cid)
                if len(now) == len(reads) and all(type(v) is int for v in now.values()) and now not in out:
                    out.append(dict(now))
        out = [c for c in out if all(type(env.get(k)) is not int or env[k] == v for k, v in c.items())]
        return out if len(out) <= MAX_CELLS else []

    def fork_cells(self, cells, key, addr, stack, env, path, actions, depth):
        """The instruction at `addr` with each of its cell_choices `cells`: one resume point for every path that comes
        here (None: this path is cut), then a block per cell; the last one goes on, in `env`, under the path returned.
        Carrying the cell through the whole handler (teleport_locals) walked GPL 124@0x05c9 once per cell: its BAF
        0.4 -> 1.4 MB."""
        if depth or self.paths or path != ('const', True) or any(not a.startswith('//') for a in actions):
            return self.cut(key, addr, stack, env, path, actions, 'teleport cell')
        for c in cells[:-1]:
            f = ('and', [('lit', f'Global("{C.var_name(*k)}","GLOBAL",{v})') for k, v in sorted(c.items())])
            self.run(key, addr, stack, {**env, **c}, C.simplify(('and', [path, f])), actions, depth + 1)
            path = C.simplify(('and', [path, C.negate(f)]))
        env.update(cells[-1])                     # the only one left: the locals hold one of them
        return path

    def operand_reads(self, key):
        """{address: the locals of this chunk that name what the instruction there works on}: a TELEPORT's region and
        cell (but one cell_choices finds), a CLONE's object, count and cell, the v of any NUMTONAME(v). In the last two
        not a counter the chunk steps: each of its values would be a resume point."""
        if key in self.operands:
            return self.operands[key]
        from translate.dlgbuild import DialogBuilder
        ch, cid, out = self.chunk(key), self.cid(key), {}
        steps = {C.var_key(C.unwrap(i.args[0]), cid) for i in ch.ins if i.name in INCDEC and i.args
                 and C.unwrap(i.args[0])[0] == 'var'}
        for ins in ch.ins:
            reads, named = set(), set()
            if ins.name == 'TELEPORT' and not self.cell_choices(key, ins, {}):
                DialogBuilder._reads(ins.args[1:4], cid, reads)
            for x in C.object_operands(ins):
                DialogBuilder._reads([x], cid, named)
            reads |= named - steps
            if reads:
                out[ins.addr] = {k for k in reads if self.is_local(k) and k[2] == cid}
        self.operands[key] = out
        return out

    def teleport_reads(self, key, addr):
        """The locals of this chunk whose value at `addr` an instruction that can run from there on works on
        (operand_reads): one the code sets again on the way is not among them."""
        if (key, addr) in self.cells:
            return self.cells[key, addr]
        from translate.dlgbuild import DialogBuilder
        ch, cid, tele = self.chunk(key), self.cid(key), self.operand_reads(key)
        live = set()
        for var in set().union(*tele.values()):
            todo, seen = [addr], set()
            while todo:
                a = todo.pop()
                i = ch.index(a)
                if a in seen or i is None:
                    continue
                seen.add(a)
                ins = ch.ins[i]; n = ins.name
                if var in tele.get(a, ()):
                    live.add(var)
                    break
                if n == 'SET' and C.unwrap(ins.args[0])[0] == 'var' and C.var_key(C.unwrap(ins.args[0]), cid) == var:
                    reads = set()
                    DialogBuilder._reads(ins.args[1:], cid, reads)
                    if var not in reads:
                        continue
                todo.extend(self.next_code(ch, ins))
        self.cells[key, addr] = live
        return live

    def teleport_locals(self, key, addr, stack, env):
        """What a cut to (key, addr, stack) must carry because an instruction still ahead, here or in the code it returns
        to, works on it. Static values of locals: DS2 GPL 124@0x05c9 (the doors of D2RG44) picks a cell by the party's
        position, then moves its followers there (TELEPORT(name(-425), 68, lnum[6], lnum[7])), over several resume
        points. And the object in gname[8] / gname[12] (`_reg<k>`): the handler runs in one go in DS, so it is still the
        one this path set. Only an object with a name of its own, which reaches it a tick later too."""
        reads, regs = set(), set(CARRIED_REGS)
        for k, a in ((key, addr), *stack):
            reads |= self.teleport_reads(k, a)
        out = {k: env[k] for k in sorted(reads, key=repr) if type(env.get(k)) is int or C.name_value(env.get(k)) is not None}
        for r in regs:
            ref = env.get(f'_reg{r}')
            if ref and FIXED_REF.match(ref) and any(self.reads_register(k, a, r) for k, a in ((key, addr), *stack)):
                out.update({x: env[x] for x in (f'_reg{r}', f'_regid{r}', f'_reg{r}_near') if env.get(x) is not None})
        return out

    def reads_register(self, key, addr, reg):
        """Can code of this chunk that runs from `addr` on read gname[reg] before an instruction that surely sets it?"""
        at = (key, addr, reg)
        if at in self.reg_reads:
            return self.reg_reads[at]
        ch, todo, seen, found = self.chunk(key), [addr], set(), False
        while todo and not found:
            a = todo.pop()
            i = ch.index(a)
            if a in seen or i is None:
                continue
            seen.add(a)
            ins = ch.ins[i]; n = ins.name
            found = C.uses_register(ins, reg)
            if n == ('SET_OTHER' if reg == C.REG_OTHER1 else 'CLONE'):
                continue
            todo.extend(self.next_code(ch, ins))
        self.reg_reads[at] = found
        return found

    def reads_first(self, key, addr, sets, reads):
        """Can code of this chunk that runs from `addr` on reach an instruction `reads` holds for before one `sets`
        holds for?"""
        ch, todo, seen = self.chunk(key), [addr], set()
        while todo:
            a = todo.pop()
            i = ch.index(a)
            if a in seen or i is None:
                continue
            seen.add(a)
            ins = ch.ins[i]; n = ins.name
            if sets(ins):
                continue
            if reads(ins):
                return True
            todo.extend(self.next_code(ch, ins))
        return False

    @staticmethod
    def counts_out(ch, tgt, env, cid):
        """Is the test of the WHILE that a back edge returns to (`ACCUM <test>` at tgt) known here? Its counter then goes
        from constant to constant (GPL 74@0x10d5: objects 3265..3292), and all passes go into this one (ONE_PASS)."""
        k = ch.index(tgt)
        return k is not None and ch.ins[k].name == 'ACCUM' and ch.ins[k + 1].name == 'WHILE' and \
            type(C.static(ch.ins[k].args[0], env, cid)) in (int, bool)

    def loop_counter(self, key, addr, env, held):
        """The counter and last object of a loop over the camp's creatures (core.OBJECT_COUNTER), for a cut inside it:
        those two, the loop's flag lflag[0], which ends it, and the known locals that only the code after it reads (the
        cell lnum[7] of GPL 162@0x0735's CLONE), less what `held` carries already."""
        got = C.object_counter(env)
        if not got or not self.reads_counter(key, addr):
            return ()
        flag = C.var_key(('var', 'lflag', 0), self.cid(key))
        reads, writes, _ = self.code_after(key, addr)
        got.update({k: env[k] for k in {flag} | {k for k in reads - writes if self.is_local(k) and k[2] == flag[2]}
                    if type(env.get(k)) is int})
        return tuple(sorted((k, v) for k, v in got.items() if k not in held))

    def counting(self):
        """The resume points inside such a loop. They don't wait for an empty action queue: the loop orders its own
        host to attack too (Matthias, object 172, in GPL 162@0x01e2), and an Attack lasts as long as the fight, so the
        rest of the loop and what follows it came too late or never. DS runs the loop in one go."""
        key = C.var_key(C.OBJECT_COUNTER, None)
        return {uid for (_key, _addr, _stack, locs), uid in self.resume_ids.items() if any(k == key for k, *_ in locs)}

    def reads_counter(self, key, addr):
        """Can code of this chunk that runs from `addr` on read core.OBJECT_COUNTER before it sets it?"""
        return self.reads_first(key, addr, lambda ins: ins.name == 'SET' and C.unwrap(ins.args[0]) == C.OBJECT_COUNTER,
                                lambda ins: C.OBJECT_COUNTER in _vars(ins.args))

    @staticmethod
    def known_other1(env):
        ref, oid = f'_reg{C.REG_OTHER1}', f'_regid{C.REG_OTHER1}'
        return {ref: env[ref], oid: env[oid]} if ref in env and oid in env else {}

    def cell_object(self, key, addr, stack, env):
        """Whose cell gname[1]/[2] hold, for a cut to (key, addr, stack): the object of the path's last GETXY, when
        it is not the one every unit starts with (the event cell) and the code from there on reads the cell before
        a GETXY of its own. Otherwise (): DS14's loop over copies would get a second, equal resume unit.
        DS2 GPL 119@0x05d7 reads the party's cell once, then its WHILE compares it with one map section per pass:
        without the object the loop never ended (ds2-rg41-init-loop).
        A region script's LastTrigger is not carried either: its handler starts on Entered(Player1), but on a later
        tick a member who stepped in after the leader is LastTrigger (every Entered sets it, svtriobj.ids). The
        event cell (Player1) stays the walker's."""
        held = tuple((k, env.get(k)) for k in GETXY_STATE)
        if all(v == self.start_cell.get(k) for k, v in held):
            return ()
        if env.get('getxy') == 'LastTrigger' and self.start_cell.get('getxy') == 'Player1':
            return ()
        cid = lambda k: k[1] if k[0] == 'GPL ' else k
        calls = [(cid(k), a) for k, a in stack]
        switches = (env[k][0] for k in self.open_switches(key, addr, stack, env) if k != 'cmp_at' and not env[k][1])
        if any(C.uses_register(expr, r) for expr in switches for r in C.AXIS) or \
                C.reads_cell_from(self.ctx, cid(key), addr, calls):
            return held
        return ()

    def in_switch(self, key, addr, around=0):
        """Is addr inside a COMPARE .. CMPEND (its CMPEND comes before any other switch opened from here on), with
        `around` more switches around it?"""
        ch, depth = self.chunk(key), around
        k = ch.index(addr)
        for ins in ch.ins[k:] if k is not None else ():
            if ins.name == 'COMPARE':
                depth += 1
            elif ins.name == 'CMPEND':
                if not depth:
                    return True
                depth -= 1
        return False

    def open_switches(self, key, addr, stack, env):
        """The env keys of the switches (COMPARE) a resume at addr goes on in, in this routine and its callers.
        Without them each later IFCOMPARE compares 0 and is dropped, with no TODO: GPL 21's cases 4-11 were gone
        after a join in case 3 (DS2 region 43, ds2-packed-global-bits)."""
        at = [*stack, (key, addr)]                 # call depth -> where that routine goes on
        keys = tuple(('cmp', n) for n, p in enumerate(at) if ('cmp', n) in env and self.in_switch(*p))
        return keys + (('cmp_at',) if ('cmp', len(stack)) in keys else ())

    def switch_state(self, key, addr, stack, env):
        """((env key, value), ...) of the open switches for a resume at addr: one still looking for its case goes on
        with its expression (left_draw), one that found it only keeps its ORELSE skipped (matched_switches)."""
        here, out = ('cmp', len(stack)), []
        done = self.matched_switches(key, addr, stack, env)
        for k in self.open_switches(key, addr, stack, env):
            if k == 'cmp_at':
                if not env[here][1] and k in env:
                    out.append((k, env[k]))
            elif env[k][1]:
                if k in done:
                    out.append((k, done[k] + (False,)))
            else:
                out.append((k, self.left_draw(key, addr, env, *env[k]) if k == here else env[k]))
        for d, p in enumerate([*stack, (key, addr)]):      # the switches around those, in the same routine
            if ('cmpo', d) in env and self.in_switch(*p, 1):
                out.append((('cmpo', d), env['cmpo', d]))
        return tuple(out)

    def left_draw(self, key, addr, env, expr, matched, skipped):
        """The state of a switch on RAND at a resume point: the next pass rolls again, so the draw narrows to the
        values no case before addr took (they were tested and failed). With the full range again the first cases'
        values drew nobody, or all of them fell to the last case, which has no test of its own (DS1's arena,
        GPL 2@0x1934 `COMPARE(RAND(29))`: foe 293 came ten times too often)."""
        rl = None if matched else C.rand_linear(expr, env, self.cid(key))
        if not rl:
            return expr, matched, skipped
        n, base = rl
        ch, seen, depth = self.chunk(key), set(), 0
        for ins in ch.ins[ch.index(env['cmp_at']) + 1:ch.index(addr)]:
            depth += (ins.name == 'COMPARE') - (ins.name == 'CMPEND')
            if ins.name == 'IFCOMPARE' and not depth and ins.args[0][0] == 'num':
                seen.add(ins.args[0][1])
        k = 0
        while base + k in seen:
            k += 1
        if not 0 < k < n:
            return expr, matched, skipped
        rk = (key, env['cmp_at'], n - k, base + k)     # one object per draw: resume points compare by it
        if rk not in self.draws:
            e = C.unwrap(expr)
            ins = copy.copy(next(x for x in map(C.unwrap, (e,) if e[0] == 'call' else (e[1][0], e[1][2])) if C._rand(x))[1])
            ins.args = [('num', n - k - 1)]
            self.draws[rk] = ('bin', (('call', ins), '+', ('num', base + k)))
        return self.draws[rk], matched, skipped

    def cut(self, key, addr, stack, env, path, actions, why):
        """End this path here; the next tick resumes at (key, addr, stack). The static values of GPL locals
        go with it (part of the resume point): they are per-call state, and the runtime GLOBALs may have
        been changed by another run of the same chunk meanwhile."""
        if self.side_ret is not None and self.pc not in ONE_PASS:
            raise _SideAbort
        if self.pc == 'PD2RG33' and C.simplify(path) == ('const', False):
            # a never-true path gets no block (finish), so no resume point either: D2RG33's MAS 51 took GPL 183's
            # bit-16384-clear branch under a bit-16384-set test, and its resume points 2, 9 and 13 were walked
            # and written though nothing could enter them (task ds2-rg33-resume-9-unreachable)
            return
        if C.actor_unknown(env) and self.actor_reads(key, addr, stack)[0]:
            cases = self.fork_attacker(env)
            if cases:
                actions = self.prefix(path, actions)
                for f, e in cases:
                    self.cut(key, addr, stack, e, C.simplify(('and', [path, f])), list(actions), why)
                return
        self.flush(env, actions)
        actions.extend(R.save_cells(env, self.ctx))
        for dying, path, actions in self.dying_cut(path, actions):
            # DS90 needs a fresh pass to search its own kind. Other victims
            # can run out of branch budget at the following distance test.
            if dying and not self.dying and (self.ctx.game, key) == ('ds1', ('GPL ', 137)) \
                    and addr in (0x0f6d, 0x0f7f) and env.get('_reg12') == 'Myself':
                far = C.alarm_far(env)
                for value, test in ((True, far), (False, C.negate(far))):
                    branch = C.simplify(('and', [path, test]))
                    self.cut_to(key, addr, stack, {**env, '_alarm_far': value}, branch, list(actions), why, dying)
                continue
            if self.cut_to(key, addr, stack, env, path, actions, why, dying) is SAME_UNIT:
                return SAME_UNIT

    def dying_cut(self, path, actions):
        """The cuts one cut makes -> [(dying, path, actions)]. A creature that dies gets one script pass, so in its
        attack handler the rest of a dying path (`HPLT(Myself,1)`) goes to units of their own, which the area script
        runs (dying_pc; translate_inits). Until 2026-12-23 a dead creature's rest never ran, or a living copy
        ran it (task ds2-dying-handler-resume). The handler's first unit knows which it is at every cut; a
        resumed one is split only where the path tests it."""
        if self.dying:
            return [(True, path, actions)]
        if self.actor != 'attacker' or self.host != 'actor' or self.rid not in self.ctx.areas:
            return [(False, path, actions)]
        dead = C.simplify(('and', [path, DEAD]))
        live = C.simplify(('and', [path, C.negate(DEAD)]))
        if live == ('const', False):
            return [(True, path, actions)]
        if dead == ('const', False) or self.unit:
            return [(False, path, actions)]
        # the living one first: it keeps the number it had without the split (scenarios set PA<oid>_1 = 1)
        return [(False, live, list(actions)), (True, dead, actions)]

    @property
    def dying_pc(self):
        """The resume variable of the units the area script runs for a dead owner."""
        return f'{self.pc}D'

    def cut_to(self, key, addr, stack, env, path, actions, why, dying):
        """cut() to a resume point of the living owner, or of a dying one (dying_cut)."""
        # not across a loop's back edge: a counter would unroll the loop (BAF 6 -> 241 MB), and only flags:
        # carried lnum counters split one handler's resume points 28 -> 165. A reply tail carries lnum too: its
        # cuts come from the branch budget, not a loop, and its end uses them (the caravan's TELEPORT(32766,
        # lnum[5], lnum[6], lnum[7]) after 13 cuts; MAX_LOCAL_VARIANTS still bounds the split)
        kinds = ('lflag', 'lnum', 'lbignum') if self.tail else ('lflag',)
        locs = () if why == 'loop' else tuple(sorted(
            (k, v) for k, v in env.items() if self.is_local(k) and type(v) is int
            and (k[0] in kinds or k in A.award_counters(self.ctx, k[2]))))
        # the points here so far, without the TELEPORT cells they carry: those have a bound of their own (below)
        here = [r for r in self.resume_ids if r[:3] == (key, addr, stack) and ((DEAD_OWNER, True) in r[3]) == dying]
        known = {tuple(x for x in r[3] if x[0] not in (CELLS, DEAD_OWNER)) for r in here}
        variants = len(known)
        objs = self.object_locals(key, addr, env)
        with_objs = tuple(sorted({**dict(locs), **objs}.items(), key=repr))
        if objs and (with_objs in known or variants < MAX_OBJECT_VARIANTS):
            locs = with_objs
        elif locs and locs not in known and variants >= MAX_LOCAL_VARIANTS:
            locs = ()
        if env.get('_gone'):
            # objects this path transformed stay gone in the resumed unit (actions TRANSFORM): without it each
            # resume re-entered DS438's 245 -> 256 -> 245 recursion one level deeper, up to MAX_CALLS.
            # Where the code works on an object it holds in a local, only that one: GPL 119@0x0ff2 replaces every
            # copy of lnum[0], called for six objects in turn, and each set of gone ones was a resume point of its
            # own (63 units). The others are tested when the unit runs, and are gone then.
            gone = env['_gone']
            held = {f'"{C.obj_script_name(C.name_value(v))}"' for k, v in locs if C.name_value(v) is not None}
            if held:
                gone &= held
            if gone:
                locs += (('_gone', gone),)
        if env.get(partymenu.PICKED):                      # the party member it chose stays gname[12]
            locs += tuple((k, env[k]) for k in (partymenu.PICKED, f'_reg{C.REG_OTHER1}') if k in env)
        if env.get('_actor') in ('attacker', 'attacked') and env.get('_reg6'):
            locs += tuple((k, env[k]) for k in ('_reg6', '_regid6') if k in env)   # the attacker this path knows
        locs += self.loop_counter(key, addr, env, dict(locs))
        keep_owner = ((self.ctx.game, key[1]) == ('ds1', 137) and 0x0f37 <= addr < 0x0fa5
                      or (self.ctx.game, key) == ('ds2', ('GPL ', 188)) and 0x050e <= addr < 0x05ae)
        if keep_owner and env.get(f'_reg{C.REG_OTHER1}') == 'Myself':
            if '_alarm_far' in env:
                locs += (('_alarm_far', env['_alarm_far']),)
            locs += tuple((k, env[k]) for k in (f'_reg{C.REG_OTHER1}', f'_regid{C.REG_OTHER1}') if k in env)   # SET_OTHER(gname[7])
        locs += self.sleeper(key, addr, env)
        if '_alarm_other' in env:
            locs += (('_alarm_other', env['_alarm_other']),)
        locs += self.cell_object(key, addr, stack, env)
        locs += self.switch_state(key, addr, stack, env)   # walk state the resume point needs
        if env.get('_rt'):
            locs += (('_rt', env['_rt']),)                 # its condition is computed (computed)
        locs += tuple(sorted((k, v) for k, v in env.items() if isinstance(k, str) and k.startswith('_tried')))   # idvars.pick
        if self.walk_box is not None and (env.get('_walk_box') is None or any(PARTY_MOVED.search(a) for a in actions)):
            locs += (('_walk_box', None),)                 # the walker has left the box that fired
        carried = dict(locs)
        cells = self.teleport_locals(key, addr, stack, env)
        if why == 'loop':                                  # what no pass of the loop changes: DS2 GPL 183's count
            fixed = self.code_after(key, addr)[1]
            cells = {k: v for k, v in cells.items() if isinstance(k, tuple) and k not in fixed}
        cells = tuple(sorted(((k, v) for k, v in cells.items() if k not in carried), key=repr))
        first, last = CELL_WHEN_IT_RUNS.get((self.ctx.game, key[1]), (0, 0)) if key[0] == 'GPL ' else (0, 0)
        if first <= addr < last:
            cells = tuple(x for x in cells if isinstance(x[0], str))
        if cells:
            seen = {x[1] for r in here for x in r[3] if x[0] == CELLS}
            if cells in seen or len(seen) < MAX_LOCAL_VARIANTS:
                locs += ((CELLS, cells),)
        if dying:
            locs += ((DEAD_OWNER, True),)
        rk = (key, addr, stack, locs)
        if why == 'join' and self.still and self.resume_ids.get(rk) == self.unit:
            return SAME_UNIT                               # it would resume at itself for ever (GPL 197@0x0500)
        if rk not in self.resume_ids:
            self.resume_ids[rk] = len(self.resume_ids) + 1
            self.pending.append((self.resume_ids[rk], key, addr, stack, locs))
        self.faces[self.resume_ids[rk]].add(env.get('_face'))
        pc, scope = (self.dying_pc, 'GLOBAL') if dying else (self.pc, self.scope)
        if env.get('_rt'):
            carried = dict(locs)
            keys = sorted({k for p in ((key, addr), *stack) for k in self.code_after(*p)[0]
                           if self.is_local(k) and k[0] != 'lflag' and k not in carried})
            own = self.pc if self.scope == 'GLOBAL' else f'{self.pc}{self.owner}'
            save, self.kept[self.resume_ids[rk]] = R.keep_locals(keys, own)
            actions.extend(save)
        if A.POINT_OFF in actions:                         # it would stop this script: point_off_block
            actions[:] = [point_off_set(self.pc) if x == A.POINT_OFF else x for x in actions]
            self.point_off_later = True
        actions.append(f'SetGlobal("{pc}","{scope}",{self.resume_ids[rk]})  // resume: {why}')
        self.finish(path, actions, reset=False)

    def finish(self, path, actions, reset=True, cont=False):
        if self.side_ret is not None and self.pc not in ONE_PASS:   # a callee path ended before returning: no side call
            raise _SideAbort                          # (ONE_PASS: side_walk parts the paths that end from those that go on)
        if reset and self.unit:
            pc, scope = (self.dying_pc, 'GLOBAL') if self.dying else (self.pc, self.scope)
            actions.append(f'SetGlobal("{pc}","{scope}",0)')
        actions = idle_copies(actions)
        f = C.simplify(path)
        if f != ('const', False):
            self.paths.append((f, C.order_actions(actions) + ([CONTINUE] if cont else [])))
            if self.trail:                                # pick_join: what the points this path passed have below
                cost = bcs_estimate(self.paths[-1:])      # (its triggers too: DS2 conditions are wide)
                for p in set(self.trail):
                    self.below[p] += cost

    PREFIX = '\x00prefix '                            # + id: a placeholder for a shared prefix's actions

    def prefix(self, path, actions):
        """Task ds2-bcs-size-remaining: at a split, the path's actions so far become one prefix (a placeholder),
        instead of being copied into every block below the split (D2RG3E's init: 46 of a unit's 27 + side
        blocks repeated the same ActionOverride/Activate lines). `resolve_prefixes` decides after the walk.
        DestroySelf lines normally stay with the path. A removal before a replacement must travel with it."""
        if not self.side_ifs or self.side_ret is not None or self.pc in ONE_PASS:   # side_walk parts what a path has done
            return actions
        # instances.py expands multi-instance Attack/DestroySelf overrides, ChangeEnemyAlly/Specifics and doors
        # and shares them across blocks, but not in Continue() blocks (DS562 1.3 -> 3.0 MB when they went into
        # prefixes): they stay with the path, as it may move them anyway (atom blocks), unless they name a
        # variable or object an action of the prefix names (their order matters then)
        from translate.instances import DEFER_DIRECT, DEFER_OVERRIDE
        # a handler's local resets stay too: shared_resets puts them in one entry block (DS214 23 -> 44 KB when
        # they went into prefixes)
        stay = [a.startswith(('//', self.PREFIX)) or not (a in self.resets or 'DestroySelf()' in a
                                                           or DEFER_DIRECT.match(a) or DEFER_OVERRIDE.match(a))
                for a in actions]
        # GPL 211@0192 removes the old Verini before cloning the hall guards.
        # Leaving the removals below the GF460 split lets instances.py sweep
        # the new guards on the next pass. Keep the pair visible to order_actions.
        if self.ctx.game == 'ds2' and self.rid == 0x3E:
            for oid in (128, 129):
                removal = f'ActionOverride("DS{oid}",DestroySelf())'
                if removal in actions:
                    i = actions.index(removal)
                    if any(b.startswith(f'CreateCreature("D1C{oid:05d}",') for b in actions[i + 1:]):
                        stay[i] = True
        def named(a):
            return set(re.findall(r'"([^"]+)"', a)) - {'GLOBAL', 'LOCALS', 'MYAREA'}
        names = set()
        while True:
            for i, a in enumerate(actions):
                if stay[i]:
                    names |= named(a)
            more = [i for i, a in enumerate(actions) if not stay[i] and 'DestroySelf()' not in a
                    and names & named(a)]
            if not more:
                break
            for i in more:
                stay[i] = True
        if sum(s and not a.startswith(('//', self.PREFIX)) and a not in self.resets and not C.is_copy_clear(a)
               for s, a in zip(stay, actions)) < PREFIX_MIN:
            return actions
        kept = [a for s, a in zip(stay, actions) if s]
        if idle_copies(kept) is not kept:                 # copies into locals alone: `finish` must see them
            return actions
        pid = f'{self.PREFIX}{len(self.prefixes)}'
        out = [a for s, a in zip(stay, actions) if not s]
        self.prefixes.append((pid, len(self.paths), path, [a for s, a in zip(stay, actions) if s], out, list(actions)))
        return [pid] + out

    def resolve_prefixes(self):
        """A prefix used by two or more blocks becomes a Continue() block (condition: the path at the split) at
        its place in walk order (blocks_baf keeps Continue() blocks first, in order: before the side and prefix
        blocks below it), as side blocks are: GemRB tests every block's triggers before the queued actions run.
        It goes back inline when a block below it starts a dialog (with dlg_guard that block also waits for
        Player1 to be idle: the prefix would run every tick meanwhile) or when one block uses it."""
        if not self.prefixes:
            return
        body = {pid: acts for pid, _, _, acts, _, _ in self.prefixes}
        outs = {pid: out for pid, _, _, _, out, _ in self.prefixes}
        full = {pid: acts for pid, _, _, _, _, acts in self.prefixes}
        users = collections.defaultdict(list)                       # pid -> action lists that contain it
        for acts in [a for _, a in self.paths] + list(body.values()):
            for a in acts:
                if a.startswith(self.PREFIX):
                    users[a].append(acts)
        # a prefix list that contains pid is a deeper prefix: its own users count as pid's users too
        def below(pid):
            out = []
            for acts in users[pid]:
                deeper = [p for p, b in body.items() if b is acts]
                if deeper:
                    out += below(deeper[0])
                else:
                    out.append(acts)
            return out

        def inline(acts, good):
            """The actions with each prefix not in `good` back in place: its actions as they were at the split
            (the ones that stayed with the path, right after the placeholder, are taken out again)."""
            acts, out, i = list(acts), [], 0
            while i < len(acts):
                a = acts[i]
                if not a.startswith(self.PREFIX):
                    out.append(a); i += 1; continue
                rest = acts[i + 1:]
                if a not in good:
                    for x in outs[a]:
                        if x in rest:
                            rest.remove(x)
                    rest = full[a] + rest
                acts = rest; i = 0
            return out

        def flat(acts):
            return tuple(inline(acts, ()))

        def lits(f):
            return 1 if f[0] == 'lit' else lits(f[1]) if f[0] == 'not' else \
                sum(map(lits, f[1])) if f[0] in ('and', 'or') else 0

        where = {pid: f for pid, _, f, _, _, _ in self.prefixes}
        # a prefix whose instant actions write what a trigger of the unit tests goes back inline (instant_hits)
        conds = [f for f, _ in self.paths] + list(where.values())
        tested = tested_names(conds) if body else None
        good = set()
        for pid in body:
            if instant_hits(conds, inline(body[pid], ()), tested):
                continue
            finals = below(pid)
            # blocks with the same actions merge (blocks_baf): only distinct ones repeat the prefix. Worth a block
            # of its own (guard + its condition, ~25 bytes a trigger) only when that saves more (DS562: six
            # SetGlobals under 14 triggers)
            saved = (len({flat(acts) for acts in finals}) - 1) * sum(len(a) + 5 for a in body[pid]
                                                                      if not a.startswith(('//', self.PREFIX))
                                                                      and not C.is_copy_clear(a))
            # an earlier prefix in its body that goes back inline: so does this one (its actions that stayed with
            # the path are below this one's placeholder, not in this block)
            inner_ok = all(a in good for a in body[pid] if a.startswith(self.PREFIX))
            if inner_ok and saved > 25 * lits(C.simplify(where[pid])) + 80 and not any(a.startswith(DIALOG_START[:40]) or 'StartDialog' in a
                                            for acts in finals for a in acts):
                good.add(pid)

        def expand(acts):
            out = inline(acts, good)
            cont = out[-1:] == [CONTINUE]
            return C.order_actions(out[:-1] if cont else out) + ([CONTINUE] if cont else [])

        def build():
            at = collections.defaultdict(list)
            for pid, pos, f, acts, _, _ in self.prefixes:
                if pid in good:
                    at[pos].append((C.simplify(f), expand(acts) + [CONTINUE]))
            paths = []
            for i, (f, acts) in enumerate(self.paths):
                paths += at.pop(i, [])
                paths.append((f, expand(acts) if any(a.startswith(self.PREFIX) for a in acts) else acts))
            for i in sorted(at):
                paths += at[i]
            return [(f, acts) for f, acts in paths if f != ('const', False)]

        shared = build() if good else None
        good = set()
        alone = build()
        # the prefix blocks keep more paths apart and the paths left merge (OR-ed conditions) differently: keep
        # them only when the unit's BCS estimate is smaller (DS562: BAF 1.28 -> 1.20 MB but BCS 2.62 -> 3.37 MB,
        # the BAF saving was mostly TODO comments)
        self.paths = shared if shared is not None and bcs_estimate(shared) < bcs_estimate(alone) else alone

    def side_next(self, key, end):
        """The ACCUM address of a plain IF (no ELSE, body without SIDE_STOP instructions) right after `end`
        (NOOPs skipped), or None: side blocks pay only in a run of such IFs (a lone one would split its path into
        Continue() blocks that, unlike whole paths, never merge: DS438 grew 10.1 -> 11.0 MB)."""
        ch = self.chunk(key)
        k = ch.index(end)
        while k is not None and k < len(ch.ins) and ch.ins[k].name in NOOP:
            k += 1
        if k is None or k + 1 >= len(ch.ins) or ch.ins[k].name != 'ACCUM' or ch.ins[k + 1].name != 'IF':
            return None
        at, ins = ch.ins[k].addr, ch.ins[k + 1]
        tgt = gplir.addr_of(ins.args[0])
        if ch.false_target(ins) != tgt or tgt <= ins.addr:
            return None
        j = k + 2
        while j < len(ch.ins) and ch.ins[j].addr < tgt:
            if ch.ins[j].name in SIDE_STOP:
                return None
            j += 1
        return at

    def side_body(self, key, nxt, end, stack, env, cid):
        """Task ds2-bafbuild-sequential-if-unroll: the actions of an IF body [nxt, end) that can run as a side
        block (`path & cond`, Continue()) instead of splitting the path in two, or None. N such IFs in a row
        (GPL 123@0x0117: 7 x `IF RANGE(gname[5], name(-4xx)) < 20: REQUEST, HUNT`) then make N blocks, not 2^N.
        Only straight-line bodies whose actions leave the static values alone (the walk goes on after the IF
        with the values of the false side), end nothing and start no dialog: GemRB tests every block's
        triggers before the queued actions run, so splitting the path tested the same values."""
        if self.stop is not None and not stack and self.stop[0] == key and nxt <= self.stop[1] < end:
            return None
        ch = self.chunk(key); t_env = dict(env); acts, notes = [], []; a = nxt
        while a < end:
            k = ch.index(a)
            if k is None:
                return None
            ins = ch.ins[k]
            if ins.name not in NOOP:
                if ins.name in SIDE_STOP or (C.actor_unknown(env) and C.reads_actor(ins)):
                    return None
                if self.cell_choices(key, ins, t_env):
                    return None
                got, why = A.map_action(ins, t_env, cid, self.ctx)
                if A.ends_handler(ins, t_env, cid, self.ctx) or \
                        any('DestroySelf' in x or 'StartDialog' in x for x in got):
                    return None
                acts.extend(got)
                if why:
                    notes.append((ins, why, len(acts)))
            a += ins.size
        if a != end or t_env != env:
            return None
        for ins, why, at in reversed(notes):         # the TODO after the actions it came with, as run() puts it
            self.note(key, ins, why)
            w = self.todo[-1]
            acts.insert(at, f'// TODO {w[0]} {w[1]}  -- {w[2]}')
        return acts

    # env keys besides variables a callee may leave different on its paths (side_call): ACCUM state is checked
    # as 'accum' by dead_after, the rest is walk bookkeeping the caller sets again before it reads it
    SIDE_SCRATCH = {'accum', 'accumv', 'accum_at', 'cmp_at', '_side_next', '_side', '_face'}

    def side_call(self, key, ins, nxt, stack, env, path, actions):
        """Task ds2-bcs-size-remaining: a call whose callee splits into paths that all return (no cut, end, text,
        dialog or DestroySelf) runs as side blocks, one Continue() block per callee path under `path & its
        condition`, and the walk goes on after the call once, under `path`, instead of once per callee path.
        GPL 196@0x005e (DS73, DS156, DS194x) calls 8 runner subroutines in a row, each splitting 2-4 ways;
        DS438's GPL 246 calls GPL 245 in a CLONE loop. As for side IFs, GemRB tests every block's triggers
        before the queued actions run, so each side block tests what the split path tested. Values the callee
        paths leave different become STALE (a read cuts, next tick reads the written globals); only when no
        later read can come before a write (dead_after) does the call go this way. -> (env, actions) or None."""
        cid = self.cid(key)
        if ins.name == 'CALL_GLOBAL':
            t = C.static(ins.args[1], env, cid)
            if not isinstance(t, int):
                return None
            tkey = ('GPL ', t)
        else:
            tkey = key
        ret = stack + ((key, nxt),)
        start = gplir.addr_of(ins.args[0])
        return self.side_walk(ret, tkey, C.call_entry(t, start) if ins.name == 'CALL_GLOBAL' else start, ret,
                              key, nxt, stack, env, path, actions)

    def side_branch(self, key, ins, at, stack, env, path, actions):
        """side_call for a whole IF .. ENDIF, its ELSE and what is nested in it (ONE_PASS): the walk goes on behind it
        once. side_body takes only runs of straight-line bodies that leave the static values alone."""
        ch = self.chunk(key); end = gplir.addr_of(ins.args[0]); k = ch.index(end)
        if k is not None and ch.ins[k].name == 'ELSE':
            end = gplir.addr_of(ch.ins[k].args[0])
        if end <= at:
            return None
        return self.side_walk(('branch', key, end, stack), key, at, stack, key, end, stack, env, path, actions)

    def holds_instants(self, conds, acts):
        """No instant write of this pass changes what a later block of it tests (ONE_PASS): a queued action stands before
        it, the init's FadeToColor or the NoAction of queue_holds, and GemRB lets the instants behind one wait for the
        pass to end. queue_holds looks at variables only, so not where `acts` turns a creature whose side `conds` test."""
        if self.pc not in ONE_PASS:
            return False
        copy = lambda o: re.sub(r'_\d+$', '', o)
        turned = {copy(m.group(1)) for a in acts if (m := _INSTANT_OBJ.match(a))}
        return not turned or not turned & set(map(copy, tested_names(conds)[1]))

    def side_walk(self, ret, at_key, at, at_stack, key, nxt, stack, env, path, actions):
        """side_call / side_branch: walk from (at_key, at, at_stack) until `ret`, then go on at (key, nxt, stack).
        -> (env, actions, path) there, or None: no side blocks. In ONE_PASS some ways may end the script or cut (a
        loop): they get blocks that end the pass, and the walk goes on under `path & none of them`. So do ways that leave
        the code around it (side_outer). An IF in an IF gets a side_walk of its own, whose blocks come in `sides`."""
        saved = self.paths, self.side_ret, self.side_outer, self.side_from
        saved_paths, saved_ret, saved_outer, _ = saved
        ntodo, nmoves = len(self.todo), len(self.moves)
        points = dict(self.resume_ids), list(self.pending), dict(self.kept)
        one = self.pc in ONE_PASS
        self.paths, self.side_ret, self.side_outer = [], ret, (*saved_outer, saved_ret) if saved_ret else ()
        self.side_from = (at_key, at, at_stack)
        sides, ends, rets = [], [], []
        try:
            self.run(at_key, at, at_stack, dict(env), path, [])
            for p in self.paths:
                (sides if len(p) == 2 and p[1][-1:] == [CONTINUE] else rets if p[3:] == (ret,) else ends).append(p)
            rets = [p[:3] for p in rets]
        except _SideAbort:
            rets = []
        finally:
            self.paths, self.side_ret, self.side_outer, self.side_from = saved
        ok = len(rets) >= (1 if one else 2) and len(self.paths) + len(sides) + len(rets) + len(ends) + 2 < self.max_paths
        if ok:
            # ONE_PASS: an area script sends others away, never itself
            ok = not any('DestroySelf' in a and not (one and a.startswith('ActionOverride("DS'))
                         or a.startswith(DIALOG_START[:40]) for acts in [p[1] for p in rets + sides] for a in acts)
        merged, differ, none = dict(rets[0][2]) if ok else {}, set(), object()
        either = {}
        if ok:
            for _, _, e in rets[1:]:
                for k in set(merged) | set(e):
                    x, y = merged.get(k, none), e.get(k, none)
                    if x is not y and (type(x) is not type(y) or x != y):
                        differ.add(k)
            scratch = self.SIDE_SCRATCH | {k for k in differ if isinstance(k, str) and k.startswith('_mask')}
            if one:                                     # what a cut there would lose too
                scratch |= {k for k in differ if isinstance(k, str) and k.startswith(ONE_SCRATCH)}
                scratch |= {k for k in differ if isinstance(k, tuple) and k and re.match(r'f\d', str(k[0]))}
                # a value a path only learned from a test (refine), not wrote: forgotten, so a later test reads the variable
                text = '\n'.join(a for p in rets + sides for a in p[1])
                learned = {k for k in differ if isinstance(k, tuple) and k[0] in ('gflag', 'gnum') and k not in env
                           and f'"{C._VAR_FORMATS[k[0]].format(k[1])}"' not in text}
                differ -= learned
                for k in learned:
                    merged.pop(k, None)
            vars_ = {k for k in differ - scratch if isinstance(k, tuple) and k and isinstance(k[0], str) and k[0] != 'cmp'}
            ok = differ - vars_ <= scratch
            if ok and not self.dead_after(vars_ | ({'accum'} & differ), key, nxt, stack):
                ok = one and self.dead_after({'accum'} & differ, key, nxt, stack)
                for k in sorted(vars_, key=repr) if ok else ():
                    if not self.dead_after({k}, key, nxt, stack):
                        either[k] = self.ways(k, rets)
                ok = ok and None not in either.values()
        # the caller's actions so far and each callee path become Continue() blocks tested in one pass: an instant
        # write there to what the path or a callee condition tests would change which of them match (instant_hits)
        if ok:
            conds = [path] + [p[0] for p in rets + sides + ends]
            acts = list(actions) + [a for p in rets + sides for a in p[1]]
            ok = self.holds_instants(conds, acts) or not (ends or instant_hits(conds, acts))
        if not ok:
            del self.todo[ntodo:]; del self.moves[nmoves:]
            self.resume_ids, self.pending, self.kept = points
            return None
        for k in sorted(differ, key=repr):
            if k in scratch:
                merged.pop(k, None)
            else:
                merged[k] = C.STALE
        for k in [k for k in merged if isinstance(k, str) and k.startswith(self.EITHER)]:
            if any(e.get(k) != merged[k] for _, _, e in rets):
                del merged[k]
        merged.update((f'{self.EITHER}{k}', v) for k, v in either.items())
        self.flush(env, actions)
        if len(rets) == 1 and not ends and not sides:         # one way through, no split: as if walked in place
            for k in ('text', '_side'):
                if k in env and k not in merged:
                    merged[k] = env[k]
            return merged, actions + rets[0][1], rets[0][0]
        # ONE_PASS: removals stay with the path (instances.py's atoms), or go before the blocks that end the pass
        gone = [a for a in actions if 'DestroySelf' in a] if not ends else []
        actions = [a for a in actions if a not in gone]
        if any(not a.startswith('//') for a in actions):
            self.finish(path, actions, reset=False, cont=True)
            actions = []
        actions += gone
        acted = bool(sides)
        self.paths.extend(sides)
        if len(rets) == 1:                                    # the only way that goes on: the path itself
            path, acts, _ = rets[0]
            actions += acts
        else:
            for p, acts, _ in rets:
                if any(not a.startswith('//') for a in acts):
                    self.finish(p, acts, reset=False, cont=True); acted = True
                else:
                    actions.extend(acts)                      # TODOs only: keep them with the caller
            if ends:
                path = C.simplify(('and', [path] + [C.negate(p[0]) for p in ends]))
        self.paths.extend(ends)
        if acted or ends:
            merged['_side'] = True
        for k in ('text', '_side'):
            if k in env and k not in merged:
                merged[k] = env[k]
        return merged, actions, path

    def ways(self, k, rets):
        """What variable k holds behind an IF, for EITHER: ((path, value), ...), None as a value: not written. None: too
        many. A value no trigger can test (STALE, OPAQUE) cuts or is noted when the path that has it reads it."""
        out = []
        for p, _, e in rets:
            v = e.get(k)
            if v is C.STALE and f'{self.EITHER}{k}' in e:
                out += [(C.simplify(('and', [p, f])), w) for f, w in e[f'{self.EITHER}{k}']]
            else:
                out.append((p, v))
        return tuple((f, v) for f, v in out if f != ('const', False)) if len(out) <= MAX_WAYS else None

    def sweep(self, key, addr, env):
        """Task ds2-rg33-camp-alarm-slow: the passes of a loop of SWEEPS as side blocks of one resume point, one
        `<the object is here>` -> its orders, Continue() per object from OBJECT_COUNTER to OBJECT_LAST. With a resume
        point per pass (loop_counter) the camp turned on the party one by one, about one a second. The loop is
            x = RANGE(gname[5], NUMTONAME(gnum[34])); IF x < 999: CALL_LOCAL; gnum[34]++; IF gnum[34] > gnum[35]: flag = 0
        No test of a block reads what the blocks above it write. An object that is not here gets no block.
        -> (env, actions, address) behind the loop, or None: walk it pass by pass."""
        ch, cid = self.chunk(key), self.cid(key)
        k = ch.index(addr)
        body = ch.ins[k:k + 11]
        if [i.name for i in body] != ['ACCUM', 'WHILE', 'SET', 'ACCUM', 'IF', 'CALL_LOCAL', 'ENDIF', 'WORD_INC', 'ACCUM',
                                      'IF', 'SET']:
            return None
        counter, last = (C.var_key(v, None) for v in (C.OBJECT_COUNTER, C.OBJECT_LAST))
        held = C.object_counter(env)
        _, loop, find, test, _, call, _, _, _, _, stop = body
        start, back = gplir.addr_of(call.args[0]), ((key, call.addr + call.size),)
        saved, ntodo, found = self.paths, len(self.todo), []
        for oid in range(held[counter], held[last] + 1):
            here = {**env, counter: oid}
            sets = []
            self.do_set(find, here, sets, key)
            f = self.cond(test.args[0], here, key, None, sets)
            self.paths, self.side_ret = [], back
            try:
                self.run(key, start, back, here, ('const', True), [])
                got = self.paths
            except _SideAbort:
                got = []
            finally:
                self.paths, self.side_ret = saved, None
            if f is None or any(not a.startswith('SetGlobal(') for a in sets) or len(got) != 1 or got[0][0] != ('const', True) \
                    or instant_hits([x for x, _ in found] + [f], sets + got[0][1]):
                del self.todo[ntodo:]
                return None
            if f != ('const', False):
                found.append((f, sets + got[0][1]))
        for f, acts in found:
            self.finish(f, acts, reset=False, cont=True)
        flag = C.var_key(stop.args[0], cid)
        env = {**env, counter: held[last] + 1, flag: 0, C.var_key(find.args[0], cid): C.STALE}
        C.set_register(env, C.REG_OTHER, None)
        C.set_register(env, C.REG_OTHER1, None)
        return env, [f'SetGlobal("{C.var_name(*C.OBJECT_COUNTER[1:], cid)}","GLOBAL",{held[last] + 1})',
                     f'SetGlobal("{C.var_name(*flag)}","GLOBAL",0)'], ch.false_target(loop)

    def dead_after(self, keys, key, addr, stack, limit=6000):
        """True if no walk from (key, addr, stack) reads one of `keys` (variable keys, or 'accum' for the ACCUM an
        IF/WHILE tests) before writing it. Text or a menu reads everything (a dialog reads locals at runtime)."""
        from translate.dlgbuild import DialogBuilder
        todo, seen = [(key, addr, stack, frozenset(keys))], set()
        while todo:
            st = todo.pop()
            if st in seen or not st[3]:
                continue
            seen.add(st)
            if len(seen) > limit:
                return False
            k, a, stk, live = st
            if self.stop is not None and not stk and (k, a) == self.stop:
                continue
            ch = self.chunk(k); i = ch.index(a)
            if i is None:
                return False
            ins = ch.ins[i]; n = ins.name; nx = a + ins.size; cid = self.cid(k)
            if n in ('PRINT_STRING', 'PRINT_NUMBER', 'MENU'):
                return False
            reads, writes = set(), set()
            tgt = C.unwrap(ins.args[0]) if n == 'SET' and ins.args else None
            if tgt is not None and tgt[0] == 'var':
                DialogBuilder._reads(ins.args[1:], cid, reads); writes.add(C.var_key(tgt, cid))
            else:
                DialogBuilder._reads(ins.args, cid, reads)
                if n == 'ACCUM':
                    writes.add('accum')
                elif n in ('IF', 'WHILE'):
                    reads.add('accum')
            if reads & live:
                return False
            live = live - writes
            if n in ('IF', 'WHILE'):
                succ = [(k, nx, stk), (k, ch.false_target(ins), stk)]
            elif n in ('ELSE', 'WEND', 'JUMP'):
                succ = [(k, gplir.addr_of(ins.args[0]), stk)]
            elif n == 'IFCOMPARE':
                succ = [(k, nx, stk), (k, gplir.addr_of(ins.args[1]), stk)]
            elif n == 'ORELSE':
                succ = [(k, nx, stk), (k, gplir.addr_of(ins.args[0]), stk)]
            elif n in ('CALL_LOCAL', 'CALL_GLOBAL'):
                if len(stk) >= MAX_CALLS:
                    return False
                t = k
                if n == 'CALL_GLOBAL':
                    v = C.static(ins.args[1], {}, cid)
                    if not isinstance(v, int):
                        return False
                    t = ('GPL ', v)
                start = gplir.addr_of(ins.args[0])
                succ = [(t, C.call_entry(v, start) if n == 'CALL_GLOBAL' else start, stk + ((k, nx),))]
            elif n in ('LOCAL_RET', 'END_FUNCTION'):
                succ = [(*stk[-1], stk[:-1])] if stk else []
            elif n == 'EXIT_GPL':
                succ = []
            else:
                succ = [(k, nx, stk)]
            todo.extend((sk, sa, sst, live) for sk, sa, sst in succ)
        return True

    def run(self, key, addr, stack, env, path, actions, depth=0):
        mark = len(self.trail)                            # the join points this walk passed (build_units)
        try:
            return self._run(key, addr, stack, env, path, actions, depth)
        finally:
            del self.trail[mark:]

    def _run(self, key, addr, stack, env, path, actions, depth=0):
        env = dict(env); actions = list(actions)
        steps, last = 0, None
        while True:
            steps += 1
            if steps > MAX_STEPS:
                return self.cut(key, addr, stack, env, path, actions, 'step limit')
            if self.stop is not None and not stack and (key, addr) == self.stop:
                break                                     # end of the code a dialog called
            if self.side_ret and (ret := ('branch', key, addr, stack)) in (*self.side_outer, self.side_ret):
                if env.get('text'):                           # side_branch: this path has left the IF (or one around it)
                    raise _SideAbort
                self.paths.append((path, actions, env, ret))
                return
            ch = self.chunk(key); k = ch.index(addr)
            if k is None:
                self.note(key, None, f'jump into the middle of an instruction at {addr:#x}', actions)
                break
            if self.side_ret is None and addr in self.join_points(key):
                p = (key, addr, stack)
                if (p in self.joins or p[:2] in self.joins) and (steps > 1 or depth) and not any('DestroySelf' in a for a in actions):
                    # `still`: idvars.pick split the path at this instruction, which has not run yet
                    self.still = p in (last, self.split_at if steps == 1 else None) and not C.actor_unknown(env)
                    got = self.cut(key, addr, stack, env, path, actions, 'join')    # build_units
                    if got is not SAME_UNIT:
                        return got
                self.trail.append(p); self.visits[p] += 1
            last, self.split_at = (key, addr, stack), None
            ins = ch.ins[k]; nxt = addr + ins.size; n = ins.name; cid = self.cid(key)
            if n not in ('IF', 'WHILE'):
                C.HERE[:] = cid, addr
            if addr == E.TAIL and key == ('GPL ', E.CHUNK):   # DS1 GPL 98's tail: the encounter's area blocks
                mas = any(k == ('MAS ', self.rid) for k, _ in stack)   # from the region's MAS: its region
                acts, why = E.start_actions(env, cid, self.ctx, self.rid if mas else None)
                actions.extend(acts)
                if why:
                    self.note(key, ins, why, actions)
                if E.RESOLVE_ACT in acts:       # chance and gflag[394] read at runtime: the area block resets them
                    for v in E.RESOLVED:
                        env[C.var_key(v, cid)] = 0
                    addr = E.TAIL_RESOLVED; continue
            if self.ctx.game == 'ds2' and self.rid == 0x34 and key == ('GPL ', 319) and self.walk_box:
                # MAS 52's two entry boxes each have a single nearest grate throughout.
                # Bind OTHER before GETXY and the toggle subroutine, even for the first
                # copy (instances would otherwise expand the toggle to all six).
                if addr == 0x49:
                    box = self.walk_box.boxes[0][0]
                    grate = {(40, 2): '"DS5870"', (70, 5): '"DS5870_4"'}[box[0], box[2]]
                    C.set_register(env, C.REG_OTHER, grate, 5870)
                    addr = nxt; continue
                if addr == 0x76:
                    # OTHER is now the last clone at (56,3). Grate two at (57,1)
                    # always wins and is within ten cells. Testing a pre-spawn
                    # 406 here would instead miss REQUEST 49 and its second call.
                    C.set_register(env, C.REG_OTHER, '"DS5870_2"', 5870)
                    addr = 0x86; continue
            if self.ctx.game == 'ds2' and key == ('GPL ', patrol.ATTACKED) and addr == patrol.HEIR \
                    and patrol.group_of(self.owner):          # a dead leader's escorts walk on without it
                actions.extend(patrol.promote(self.owner)); addr = patrol.HEIR_END; continue
            if self.ctx.game == 'ds2' and key == ('GPL ', patrol.CHUNK) and addr == patrol.SPAWN:
                actions.extend(patrol.fresh_group(env))       # and on to its CLONE
            if self.ctx.game == 'ds2' and key == ('GPL ', patrol.CHUNK):
                actions.extend(patrol.count_new(addr, env))
            if onecall.starts(key, addr, self.ctx) and self.side_ret is None:
                if not self.unit:                         # not in the arrival's pass: no object is found by its id yet
                    return self.cut(key, addr, stack, env, path, actions, 'one call')
                self.flush(env, actions)
                got = onecall.translate(key, addr, env, self.ctx)
                if got is not None:                       # a stretch with loops: the game runs it at once
                    actions.extend(got[0])
                    for where, i, why in got[1]:
                        self.note(('GPL ', where), i, why, actions)
                    addr = got[2]; continue
            if (self.ctx.game, key[1], addr) in SWEEPS and key[0] == 'GPL ' and self.side_ret is None and C.object_counter(env):
                if not self.unit or path != ('const', True) or actions:      # a resume point of its own
                    return self.cut(key, addr, stack, env, path, actions, 'object loop')
                got = self.sweep(key, addr, env)
                if got is not None:
                    return self.cut(key, got[2], stack, got[0], path, got[1], 'loop')
            if key[0] == 'GPL ' and self.side_ret is None and (got := onecall.party_walk(ch, k, env, cid, self.ctx)) is not None:
                self.flush(env, actions)
                actions.extend(got[0])
                addr = got[1]; continue
            way = idvars.pick(ins, env, cid, ch)
            if way is not None:                               # an object id in a variable: one path per value
                if way[0] == ('num', 1):                      # only one object it can be
                    env = idvars.split(env, way[1]); continue
                if self.side_ret is not None:
                    raise _SideAbort
                f = self.cond(way[0], env, key, None, actions)
                if f is None:
                    return self.cut(key, addr, stack, env, path, actions, 'fresh values')
                if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                    return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                actions = self.prefix(path, actions)
                self.split_at = (key, addr, stack)
                self.run(key, addr, stack, idvars.split(env, way[1]), C.simplify(('and', [path, f])), actions, depth + 1)
                env = idvars.split(env, way[2])
                path = C.simplify(('and', [path, C.negate(f)])); continue
            sched = S.call(key, ins, env, cid, self.ctx)      # DS2's NPC day schedule: the region's area blocks run it
            if sched is not None:
                self.flush(env, actions)
                actions.extend(sched); addr = nxt; continue
            first = S.first_step(key, addr, env, cid, self.ctx)
            if first is not None:
                self.flush(env, actions)
                actions.extend(first[0]); addr = first[1]; continue
            places = S.arrived(key, addr, self.owner, self.ctx)
            if places and self.side_ret is None:              # one block per place the NPC was on its way to
                var = S.place_var(self.owner)
                for at, now in places:
                    sets = actions + [f'SetGlobal("{var}","GLOBAL",{now})']
                    if at is None:
                        return self.finish(path, sets)
                    f = ('lit', f'Global("{var}","GLOBAL",{at})')
                    self.finish(('and', [path, f]), sets)
                    path = C.simplify(('and', [path, C.negate(f)]))
            if (self.ctx.game == 'ds1' and key == ('GPL ', 3) and addr == 0x004f and self.side_ret is None):
                # DS1 arena wave-over check (GPL 3@0x004f-0x014a, task ds1-arena-wave-over-check): for each non-zero
                # gnum[5..11], RANGE(gname[5], NUMTONAME(gnum[k])) != 999 -> EXIT_GPL. Emit one block per wave
                # monster id (in its own resume unit so 0x014b's Continue() prefixes never hoist above them): if any
                # copy is alive in the area (newest copy alive, or MYAREA alive-copy count DSAL<oid> > 0 for
                # multi-copy waves where the newest copy died first), reset PC and exit; else cut to 0x014b.
                if self.unit == 0 or path != ('const', True) or actions:
                    return self.cut(key, addr, stack, env, path, actions, 'wave check')
                for oid in _arena_wave_ids(self):
                    name = C.obj_script_name(oid)
                    v = self.ctx.alive_mirror(oid)
                    f_alive = ('and', [
                        ('or', [('lit', f'Global("GN0{g:02d}","GLOBAL",{oid})') for g in range(5, 12)]),
                        ('lit', f'InMyArea("{name}")'),
                        ('or', [('not', ('lit', f'StateCheck("{name}",{C.STATE_DEAD})')),
                                ('lit', f'GlobalGT("{v}","MYAREA",0)')]),
                    ])
                    self.finish(f_alive, [f'SetGlobal("{self.pc}","GLOBAL",0)'], reset=False)
                return self.cut(key, 0x014b, stack, env, path, [], 'wave over')
            if n in NOOP:
                if n == 'SHOW_PIC':                        # a dialog the script starts opens with it (START_FACE)
                    v = C.static(ins.args[0], env, cid)
                    env['_face'] = v if type(v) is int and v > 0 else None
                elif n == 'CLEAR_PIC':
                    env['_face'] = 0
                addr = nxt; continue
            if self.know_mode(key, ins, env):
                if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                    return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                calm = ('lit', 'CombatCounter(0)')
                actions = self.prefix(path, actions)
                self.run(key, addr, stack, {**env, '_mode': 1}, C.simplify(('and', [path, C.negate(calm)])), actions,
                         depth + 1)
                env['_mode'] = 0
                path = C.simplify(('and', [path, calm]))
            if env.get('_actor') in ('attacker', 'attacked'):
                reads, names = self.actor_reads(key, addr, stack) if n in ('PRINT_STRING', 'PRINT_NUMBER', 'MENU') \
                    and self.opens_dialog(key, ins, stack, env) else \
                    (C.actor_unknown(env) and C.reads_actor(ins, tests=False), ())
                cases = self.fork_attacker(env, names) if reads else []
                if cases:
                    if len(self.paths) + len(cases) >= self.max_paths or depth >= self.max_depth:
                        return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                    actions = self.prefix(path, actions)
                    for f, e in cases[:-1]:
                        self.run(key, addr, stack, e, C.simplify(('and', [path, f])), actions, depth + 1)
                    f, env = cases[-1]
                    path = C.simplify(('and', [path, f]))
            if n not in ('IF', 'WHILE') and (n != 'ACCUM' or 'CLONE' in repr(ins.args)) and (ks := self.eithers(ins.args, env, cid)):
                k = ks[0]                                     # used here, or changed from what it was: a path per value
                ways = env[f'{self.EITHER}{k}']
                if n == 'SET' and ins.args[0][0] == 'var' and C.var_key(ins.args[0], cid) == k and \
                        k not in self.eithers(ins.args[1:], env, cid):
                    env = {x: y for x, y in env.items() if x != f'{self.EITHER}{k}'}
                else:
                    ways = [(f, v) for f, v in ((C.simplify(('and', [path, f])), v) for f, v in ways) if f != ('const', False)]
                    if len(self.paths) + len(ways) >= self.max_paths or depth >= self.max_depth or not ways:
                        return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                    for f, v in ways[:-1]:
                        self.run(key, addr, stack, self.with_value(env, k, v), f, actions, depth + 1)
                    path, env = ways[-1][0], self.with_value(env, k, ways[-1][1])
                    continue
            if n == 'ACCUM':
                if (self.ctx.game, key) == ('ds1', ('GPL ', 137)) and addr in (0x0f4c, 0x0f6d):
                    ways = C.alarm_sight(ch, k, env, lambda e, test: self.cond(e, env, key, test, actions))
                    if ways is None:
                        return self.cut(key, addr, stack, env, path, actions, 'fresh values')
                    for target, found, f in ways:
                        self.run(key, target, stack, found, C.simplify(('and', [path, f])), actions, depth + 1)
                    return
                if key == ('GPL ', 137) and addr == 0x10b0 and '_alarm_other' in env:
                    env['accum'] = ('num', int(env.pop('_alarm_other') == 37))
                    env['accum_at'] = addr; env.pop('accumv', None); addr = nxt
                    continue
                if (cells := self.cell_choices(key, ins, env)) and \
                        (path := self.fork_cells(cells, key, addr, stack, env, path, actions, depth)) is None:
                    return
                e, acts, whys = A.accum_effects(ins.args[0], env, cid, self.ctx)
                C.note_string_tests(e, env, cid)
                actions.extend(acts)
                for why in whys:
                    self.note(key, ins, why, actions)
                env['accum'] = e; env['accum_at'] = addr; env.pop('accumv', None); addr = nxt; continue
            if n in ('IF', 'WHILE'):
                tgt = ch.false_target(ins)
                e = env.get('accum', ('num', 0))
                if (self.ctx.game, key, addr) == ('ds2', ('GPL ', 188), 0x057e):
                    # RANGE < 4 and DAMAGE(gname[8],17) are one selection. The
                    # rock's fixed cell survives the handoff to the area on Die().
                    from actors import instance_name
                    placed = self.ctx.times_placed(self.rid, 211)
                    names = [instance_name(211, i) for i in range(1, placed + 1)]
                    cases = {i: [f'ApplyDamage("{name}",17,0)'] for i, name in enumerate(names)}
                    hit = R.nearest(self.owner, names, cases, env, cid, self.ctx, limit=4)
                    if hit:
                        self.flush(env, actions)
                        actions.extend(hit)
                        addr = tgt
                        continue
                if n == 'IF' and env.get('_rt') != (key, ins.addr) and self.clock_wait(e, env, key, nxt):
                    # `IF <time not up> EXIT_GPL` with a time test core.clock_formula can't express: keep waiting
                    # rather than act at once (GPL 96@0x00ce: 248 attacks only after 30 minutes). The unit that resumes
                    # here has the result (cond reads it): computing it again would wait for ever (GPL 206@0x00e9)
                    if self.computed(e, env, key, ins, actions) is None:
                        return self.cut(key, env.get('accum_at', addr), stack, env, path, actions, 'fresh values')
                    self.note(key, ins, 'condition on the time (gname[9]) before EXIT_GPL; assumed true '
                              '(waits forever)', actions)
                    if self.side_ret is not None:
                        raise _SideAbort
                    if env.get('_side') or any(not a.startswith('//') and a not in self.resets for a in idle_copies(actions)):
                        break                             # (after side blocks: the path's last block ends them)
                    return                                # nothing done yet: no block (an empty true block
                                                          # would fire every pass and starve the later ones)
                if n == 'WHILE' and (C.GAME, cid, addr) == ('ds1', 203, 0x01aa):
                    # Keep the dialog cut. DS40 runs the walk once the dialog releases the actors.
                    self.flush(env, actions)
                    actions.extend(renameloop.spiders(ch, env, self.ctx))
                    addr = tgt
                    continue
                if n == 'WHILE' and (got := renameloop.translate(ch, k, env, cid, self.ctx)) is not None:
                    self.flush(env, actions); actions.extend(got); addr = tgt; continue
                if n == 'WHILE' and self.rename_loop(ch, nxt):
                    self.note(key, ins, 'loop that renames each copy it finds (names are fixed here, so it would '
                              'never end); left out', actions)
                    addr = tgt; continue
                if n == 'WHILE' and (count := self.numbering_loop(ch, k)) is not None:
                    for var, v in ((ch.ins[k + 7].args[0], 1), (ch.ins[k + 4].args[0], count)):   # what the loop leaves
                        env[C.var_key(var, cid)] = v
                        actions.append(f'SetGlobal("{C.var_name(var[1], var[2], cid)}","GLOBAL",{v})')
                    addr = tgt; continue
                if n == 'IF':
                    e, nxt = C.others_chain(e, ch, k, tgt, env)
                if n == 'WHILE' and C.GAME == 'ds1' and (got := loops.pack_step(ch, k, env, cid, self.ctx, C.STALE)) is not None:
                    actions.extend(got[0]); addr = got[1]; continue
                if n == 'WHILE' and (got := A.near_cull(e, ch.ins[k + 1:k + 3], env, cid, self.ctx)) is not None:
                    actions.extend(got); addr = tgt; continue
                if n == 'WHILE' and (got := ds2req.fading_shake(ch, k, env, cid)) is not None:
                    actions.extend(got); addr = tgt; continue
                walk = n == 'WHILE' and loops.party(ch, k, cid)
                f = ('const', True) if walk else self.cond(e, env, key, ins, actions)      # its first test holds
                if f is None:                             # reads a value written earlier in this block
                    return self.cut(key, env.get('accum_at', addr), stack, env, path, actions, 'fresh values')
                menu = partymenu.step(ch, k, env, cid, self.ctx) if n == 'WHILE' and f == ('const', True) else None
                if menu:                                  # DS2's "Who will drink?": the loops of a party menu
                    actions.extend(menu[0]); addr = menu[1]
                    continue
                if n == 'WHILE' and f == ('const', True) and env.get('_geom'):
                    scan = self.party_scan(key, addr, tgt, cid)
                    if scan:                              # loop over the party testing cells: one rect check
                        sets, it, done = scan
                        env[C.var_key(it, cid)] = 9999
                        env[C.var_key(done[0], cid)] = done[1]
                        var, val, dnf = sets
                        g = C.in_boxes('[PC]', dnf, env['_geom'])
                        name = C.var_name(var[1], var[2], cid)
                        if g == ('const', False):
                            addr = tgt; continue
                        if g == ('const', True):
                            env[C.var_key(var, cid)] = val
                            actions.append(f'SetGlobal("{name}","GLOBAL",{val})'); addr = tgt; continue
                        if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                            return self.cut(key, env.get('accum_at', addr), stack, env, path, actions,
                                            'branch budget')
                        t_env = dict(env); t_env[C.var_key(var, cid)] = val
                        actions = self.prefix(path, actions)
                        self.run(key, tgt, stack, t_env, C.simplify(('and', [path, g])),
                                 actions + [f'SetGlobal("{name}","GLOBAL",{val})'], depth + 1)
                        path = C.simplify(('and', [path, C.negate(g)])); addr = tgt; continue
                if walk and (got := loops.step(ch, k, env, cid, self.ctx, C.STALE)) is not None:
                    actions.extend(got[0]); addr = got[1]; continue
                if f[0] == 'const':
                    if f[1] and C.copy_walk(e, env, cid):
                        env['_copy_walk'] = True          # the next WEND leaves the loop (copy_walk)
                    addr = nxt if f[1] else tgt; continue
                raw_tgt = gplir.addr_of(ins.args[0])
                body = None
                if n == 'IF' and self.side_ifs and self.side_ret is None and tgt == raw_tgt > nxt and len(self.paths) + 2 < self.max_paths \
                        and not any('DestroySelf' in a for a in actions) \
                        and (env.get('_side_next') == (key, env.get('accum_at')) or self.side_next(key, tgt)):
                    body = self.side_body(key, nxt, tgt, stack, env, cid)
                if body is not None:
                    if any(x.name in ('SHOW_PIC', 'CLEAR_PIC') for x in ch.ins[ch.index(nxt):ch.index(tgt)]):
                        env.pop('_face', None)            # the paths meet again with different pictures on show
                    # the path so far ends in a Continue() block (its actions queue first), the body is a side block
                    # under `path & f`, and the walk goes on under `path` with no actions yet (blocks_baf keeps
                    # Continue() blocks in this order, above the rest)
                    self.flush(env, actions)
                    if any(not a.startswith('//') for a in body):
                        if any(not a.startswith('//') for a in actions):
                            self.finish(path, actions, reset=False, cont=True)
                            actions = []
                        self.finish(('and', [path, f]), body, reset=False, cont=True)
                        env['_side'] = True               # this path's last block must end the tick (clock_wait)
                    else:
                        actions.extend(body)              # only TODOs: nothing to run either way
                    env['_side_next'] = (key, self.side_next(key, tgt))   # the run goes on at that IF
                    addr = tgt; continue
                if n == 'IF' and self.pc in ONE_PASS and (key, ins.addr, stack) != self.side_from:
                    got = self.side_branch(key, ins, addr, stack, env, path, actions)
                    if got is not None:
                        env, actions, path = got; addr = gplir.addr_of(ins.args[0])
                        if (j := ch.index(addr)) is not None and ch.ins[j].name == 'ELSE':
                            addr = gplir.addr_of(ch.ins[j].args[0])
                        continue
                if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                    return self.cut(key, env.get('accum_at', addr), stack, env, path, actions, 'branch budget')
                t_env = dict(env); self.refine(e, t_env, cid, True)
                C.learn_attacker(e, t_env, True); C.refine_other1(e, t_env, True)
                actions = self.prefix(path, actions)
                self.run(key, nxt, stack, t_env, C.simplify(('and', [path, f])), actions, depth + 1)
                # GPL 114@0a76. A dead DS156 can hide a living clone or placed slime.
                # On the failed name test let each survivor set the flag before leaving,
                # as in dlgbuild.cull_gate. GN085 starts at zero here (no subtraction).
                if C.GAME == 'ds1' and cid == 114 and n == 'IF' and A.cull_present_test(e, env, cid) == ('"DS156"',):
                    counted = A.cull_overrides(actions, ('"DS156"',), ['IncrementGlobal("GF429","GLOBAL",1)'])
                    if counted is not None:
                        actions = counted + ['SetGlobal("DSWAIT156","GLOBAL",1)']
                C.learn_attacker(e, env, False); C.refine_other1(e, env, False)
                path = C.simplify(('and', [path, C.negate(f)])); addr = tgt; continue
            if n in ('ELSE', 'WEND', 'JUMP'):
                tgt = gplir.addr_of(ins.args[0])
                if tgt <= addr and n == 'WEND' and env.pop('_copy_walk', False):
                    # a walk over copies: the pass acted on all of them; resume after the loop next tick, as any
                    # loop does (going on inline grew D1RG1D.baf from 10k to 16k lines)
                    return self.cut(key, nxt, stack, env, path, actions, 'loop')
                if tgt <= addr and cell_loop(ch, tgt, addr, env, cid):
                    addr = tgt; continue                  # a few cells to block or free: all in this response
                if tgt <= addr and self.party_loop(ch, tgt, addr, env, cid):
                    addr = tgt; continue
                if tgt <= addr and self.sleeper_gone(env):    # every sleeper of that id is awake: no next pass
                    return self.cut(key, nxt, stack, env, path, actions, 'loop')
                if tgt <= addr and self.pc in ONE_PASS and self.counts_out(ch, tgt, env, cid):
                    addr = tgt; continue
                if tgt <= addr:                           # a loop: one iteration per tick
                    return self.cut(key, tgt, stack, env, path, actions, 'loop')
                addr = tgt; continue
            got = A.cull_routine(C.static(ins.args[1], env, cid), gplir.addr_of(ins.args[0]), env, cid, self.ctx) \
                if n == 'CALL_GLOBAL' else None
            if got is not None:                           # the cull loop (actions.cull_routine)
                if got[0]:
                    self.flush(env, actions)
                actions.extend(got[0])
                if got[1]:
                    self.note(key, ins, got[1], actions)
                addr = nxt; continue
            if n == 'CALL_GLOBAL' and C.known_routine(C.static(ins.args[1], env, cid), gplir.addr_of(ins.args[0]),
                                                      env):
                addr = nxt; continue
            if n == 'CALL_LOCAL':
                if renameloop.chain_first(cid, addr):
                    addr = nxt; continue
                from translate import runtime
                got = runtime.pick_routine(gplir.addr_of(ins.args[0]), env, cid, self.ctx)
                if got is not None:                       # a search loop that Python runs (runtime.PICKERS)
                    self.flush(env, actions)
                    actions.extend(got)
                    addr = nxt; continue
            if C.GAME == 'ds2' and (inner := NEVER_NESTED.get((key[1], ins.addr))) and \
                    any(k == ('GPL ', inner[0]) and at == inner[1] for k, at in stack):
                addr = nxt; continue
            if n in ('CALL_LOCAL', 'CALL_GLOBAL') and self.side_ifs and (self.side_ret is None or self.pc in ONE_PASS) \
                    and len(stack) < MAX_CALLS and (self.pc in ONE_PASS or not any('DestroySelf' in a for a in actions)):
                got = self.side_call(key, ins, nxt, stack, env, path, actions)
                if got is not None:
                    env, actions, path = got; addr = nxt; continue
            if n == 'CALL_LOCAL':
                if len(stack) >= MAX_CALLS:
                    self.note(key, ins, 'call depth limit', actions); addr = nxt; continue
                stack = stack + ((key, nxt),); addr = gplir.addr_of(ins.args[0]); continue
            if n == 'CALL_GLOBAL':
                t = C.static(ins.args[1], env, cid)
                if not isinstance(t, int):
                    self.note(key, ins, 'computed global call', actions); addr = nxt; continue
                if len(stack) >= MAX_CALLS:
                    self.note(key, ins, 'call depth limit', actions); addr = nxt; continue
                stack = stack + ((key, nxt),); key = ('GPL ', t); addr = C.call_entry(t, gplir.addr_of(ins.args[0]))
                continue
            if n in ('LOCAL_RET', 'END_FUNCTION'):
                if not stack:
                    break
                if stack == self.side_ret or stack in self.side_outer:    # side_call: this callee path is done
                    if env.get('text'):
                        raise _SideAbort
                    self.paths.append((path, actions, env, stack))
                    return
                (key, addr), stack = stack[-1], stack[:-1]; continue
            if n == 'EXIT_GPL':
                break
            if n == 'COMPARE':
                C.open_switch(env, len(stack), env.get('cmp_at'))
                env[('cmp', len(stack))] = (ins.args[0], False, False); env['cmp_at'] = addr; addr = nxt; continue
            if n == 'IFCOMPARE':
                ck = ('cmp', len(stack))
                cexpr, matched, skipped = env.get(ck, (('num', 0), False, False))
                nxt_case = gplir.addr_of(ins.args[1])
                if matched:
                    addr = nxt_case; continue
                test = C.case_test(cexpr, ins.args[0], env, cid)
                try:
                    f = self.computed_result(env, key, ins) or C.simplify(self.know_dead(C.formula(test, env, self.cid(key))))
                except C.NeedsCut:
                    return self.cut(key, env.get('cmp_at', addr), stack, env, path, actions, 'fresh values')
                except C.Untranslatable as ex:
                    why, f = str(ex), self.computed(test, env, key, ins, actions)
                    if f is None:                         # resume at this case, with the switch's state
                        return self.cut(key, addr, stack, env, path, actions, 'computed value')
                if f is False:
                    if getattr(self, 'call_stack', None) is not None:     # reply tail: as DialogBuilder.cond_of
                        self.note(key, ins, f'condition: {why}; assumed true', actions)
                        env[ck] = (cexpr, True, skipped); addr = nxt; continue
                    self.note(key, ins, f'condition: {why}; body skipped', actions)
                    env[ck] = (cexpr, False, True)
                    addr = nxt_case; continue
                if f[0] == 'const':
                    if f[1]:
                        env[ck] = (cexpr, True, skipped); addr = nxt
                    else:
                        addr = nxt_case
                    continue
                if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                    # resume at this case, with the switch's state (open_switches): re-run from COMPARE, the first
                    # cases took the whole budget again and the unit resumed at itself (S096's GN070 switch: unit
                    # 13 -> 13 forever, so cases 2..10 and their removals never ran; the same in handlers: DS2
                    # D2RG3D, DS1 D1RG2A, task bafbuild-switch-cut-self-loop)
                    return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                t_env = dict(env); t_env[ck] = (cexpr, True, skipped); self.refine(test, t_env, cid, True)
                C.learn_attacker(test, t_env, True)
                actions = self.prefix(path, actions)
                self.run(key, nxt, stack, t_env, C.simplify(('and', [path, f])), actions, depth + 1)
                C.learn_attacker(test, env, False)
                path = C.simplify(('and', [path, C.negate(f)])); addr = nxt_case; continue
            if n == 'ORELSE':
                _, matched, skipped = env.get(('cmp', len(stack)), (None, False, False))
                if matched:
                    addr = gplir.addr_of(ins.args[0]); continue
                if skipped:
                    self.note(key, ins, 'ORELSE skipped after untranslatable IFCOMPARE', actions)
                    addr = gplir.addr_of(ins.args[0]); continue
                addr = nxt; continue
            if n == 'CMPEND':
                at = C.close_switch(env, len(stack))
                if at is not None:
                    env['cmp_at'] = at
                addr = nxt; continue
            if n == 'SET' and (lost := self.party_lost(ins, env, cid)):      # a path per slot the walk can be at
                if self.side_ret is not None:
                    raise _SideAbort
                if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                    return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                vk = C.var_key(lost, cid)
                here = [self.cond(('bin', (lost, '==', ('num', slot))), env, key, None, actions) for slot in C.PARTY_SLOTS]
                if None in here:
                    return self.cut(key, addr, stack, env, path, actions, 'fresh values')
                actions = self.prefix(path, actions)
                for slot, f in zip(C.PARTY_SLOTS, here):
                    self.run(key, addr, stack, {**env, vk: slot}, C.simplify(('and', [path, f])), list(actions), depth + 1)
                    path = C.simplify(('and', [path, C.negate(f)]))
                env[vk] = 9999; continue                  # the walk starts
            if n == 'SET' and (step := self.party_step(ins, env, cid)):
                vk, slot = step
                name = C.var_name(ins.args[0][1], ins.args[0][2], cid)
                if slot is not None and slot > 1:         # is there a member in this slot? If not, the walk is over
                    if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                        return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                    here = ('lit', f'Exists(Player{slot})')
                    t_env = {**env, vk: slot}
                    C.set_register(t_env, C.REG_OTHER, f'Player{slot}')
                    actions = self.prefix(path, actions)
                    self.run(key, nxt, stack, t_env, C.simplify(('and', [path, here])),
                             actions + [f'SetGlobal("{name}","GLOBAL",{slot})'], depth + 1)
                    path, slot = C.simplify(('and', [path, ('not', here)])), None
                if slot is None:
                    C.set_register(env, C.REG_OTHER, None)
                else:
                    C.set_register(env, C.REG_OTHER, f'Player{slot}')
                env[vk] = slot or 9999
                actions.append(f'SetGlobal("{name}","GLOBAL",{env[vk]})'); addr = nxt; continue
            if n == 'SET':
                alts = self.set_forks(ins, env, cid, key, nxt)
                if alts:                                  # SEARCH / RAND: one path per value
                    if len(self.paths) + len(alts) >= self.max_paths or depth >= self.max_depth:
                        return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                    if len(alts) > C.RAND_FORK and (self.paths or depth) and self.pc not in ONE_PASS:
                        # a wide random switch gets a unit of its own: its cases branch further, and a
                        # budget cut inside a case would lose what the case knows (the GETXY cell of a CLONE)
                        return self.cut(key, addr, stack, env, path, actions, 'random switch')
                    if len(alts) > C.RAND_FORK:
                        self.max_paths, self.max_depth = MAX_SWITCH_PATHS, MAX_DEPTH + 3
                    C.clobber_registers(ins.args[1], env)
                    vk, name = C.var_key(ins.args[0], cid), C.var_name(ins.args[0][1], ins.args[0][2], cid)
                    C.forget(env, vk); C.forget_copies(env, vk)
                    actions = self.prefix(path, actions)
                    for i, (f, v) in enumerate(alts[:-1]):
                        t_env = {**env, vk: v, **gamelevel.known(ins.args[1], env, i)}
                        self.run(key, nxt, stack, t_env, C.simplify(('and', [path, f])),
                                 actions + [f'SetGlobal("{name}","GLOBAL",{v})'], depth + 1)
                    f, v = alts[-1]
                    env.update(gamelevel.known(ins.args[1], env, len(alts) - 1))
                    path = C.simplify(('and', [path, f])); env[vk] = v
                    actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); addr = nxt; continue
                noted = len(self.todo)
                self.do_set(ins, env, actions, key); addr = nxt
                if len(self.todo) == noted:
                    self.done.add(self.site(key, ins))
                continue
            if n in ('PRINT_STRING', 'PRINT_NUMBER', 'MENU') and (know := self.know_actor_range(key, addr, stack, env)):
                (op, rn), f = know
                if f[0] == 'const':
                    env['_actor_range'] = (op, rn, f[1])
                else:
                    if len(self.paths) + 1 >= self.max_paths or depth >= self.max_depth:
                        return self.cut(key, addr, stack, env, path, actions, 'branch budget')
                    t_env = dict(env); t_env['_actor_range'] = (op, rn, True)
                    actions = self.prefix(path, actions)
                    self.run(key, addr, stack, t_env, C.simplify(('and', [path, f])), actions, depth + 1)
                    env['_actor_range'] = (op, rn, False)
                    path = C.simplify(('and', [path, C.negate(f)]))
            if n == 'PRINT_STRING':
                v = C.static(ins.args[1], env, cid)
                if v == 'BOOK':                           # DS2: the note sheet, no text (dlgbuild.control)
                    pass
                elif v in C.TEXT_CONTROLS:                # text-window control markers (gstr 2/3)
                    self.flush(env, actions)
                elif self.start_dialog(key, addr, stack, env, actions):
                    break
                else:
                    env['text'] = env.get('text', '') + self.text_of(ins.args[1], env, cid)
                addr = nxt; continue
            if n == 'PRINT_NEWLINE':
                env['text'] = env.get('text', '') + '\n'; addr = nxt; continue
            if n == 'PRINT_NUMBER':
                t, tok = C.print_number(ins.args[1] if len(ins.args) > 1 else ins.args[0], env, cid)
                if t is not None:
                    if self.start_dialog(key, addr, stack, env, actions):
                        break
                    if tok:
                        actions.append(f'SetTokenGlobal("{tok}","GLOBAL","{tok}")')
                    env['text'] = env.get('text', '') + t
                    addr = nxt; continue
            if n == 'MENU':
                if self.start_dialog(key, addr, stack, env, actions):
                    break
                self.flush(env, actions)
                self.note(key, ins, 'menu in a script (needs a dialog); path ends here', actions)
                break
            if n in ('CREATE_MOVE_TILE_TRIGGER', 'CREATE_MOVE_BOX_TRIGGER'):
                if self.handler:
                    acts, why = movelatch.sets(self.ctx, key[1], ins.addr, ins) if key[0] == 'GPL ' \
                        else ([], 'move trigger registered by a handler')
                    actions.extend(acts)
                    if why:
                        self.note(key, ins, why, actions)
                else:
                    self.record_move(key, ins, env, path, actions)
                addr = nxt; continue
            if n == 'CREATE_TALKTO_TRIGGER':
                who = ins.args[2]
                if who[0] == 'name' and who[1] in self.placed and not (
                        key[0] != 'MAS ' and not self.handler and who[1] not in self.mas_talkers()):
                    if not (self.handler and self.redials(who[1], ins, env, cid)):
                        addr = nxt; continue          # the ARE actor's dialog field already has it
                if not self.handler:
                    o, c = C.static(ins.args[0], env, cid), C.static(ins.args[1], env, cid)
                    talk_cre = getattr(self.ctx, 'talk_cre', {})
                    if who[0] == 'name' and isinstance(o, int) and isinstance(c, int) \
                            and who[1] in talk_cre and talk_cre[who[1]] == C.dlg_name(c, o):
                        addr = nxt; continue          # the script-created CRE's dialog field has it (talk_cre)
                    if key[0] == 'MAS ' and who[0] == 'name' and (self.ctx.region, who[1]) in self.ctx.copy_talk:
                        addr = nxt; continue          # each copy's own script sets it (copy_talk_blocks)
                    if key[0] == 'MAS ':
                        self.note(key, ins, COPY_TALK_TODO, actions)
                        addr = nxt; continue
                    # a GPL the init calls registers it, as a handler would (SetDialog, actions.map_action)
            if (cells := self.cell_choices(key, ins, env)) and \
                    (path := self.fork_cells(cells, key, addr, stack, env, path, actions, depth)) is None:
                return
            stale = None
            if n in INCDEC and ins.args and ins.args[0][0] == 'var':
                vk = C.var_key(ins.args[0], cid)
                if not isinstance(env.get(vk, C.GLOBAL_CONST.get(vk)), int):
                    stale = vk                            # IncrementGlobal on a runtime value: not readable until next tick
            acts, why = A.map_action(ins, env, cid, self.ctx)      # object triggers -> T<k><oid> (actions.ENTITY)
            if acts:
                self.flush(env, actions)                  # text shown before what follows it
            actions.extend(acts)
            if stale and acts:
                env[stale] = C.STALE
            if why:
                self.note(key, ins, why, actions)
            elif acts:
                self.done.add(self.site(key, ins))
            if n == 'FIGHT' or (acts and A.ends_handler(ins, env, cid, self.ctx)):
                break
            addr = nxt
        self.flush(env, actions)
        self.finish(path, actions)

    # ---------------------------------------------------------------- party position scans
    # DS idiom (GPL 2@0x2bd and others): walk the party, flag if some member stands in a cell box.
    #   it = 9999; done = 0
    #   WHILE done == 0:  it = GETPARTY(it);  IF it != 9999: GETXY(gname[8]); IF <x/y tests>: flag = v
    #                                          ELSE done = 1
    # -> flag = v if Exists([PC][rect]) for one of the boxes (the same member must satisfy one conjunction,
    #    so each conjunction is one rectangle).
    @staticmethod
    def rename_loop(ch, addr):
        """The WHILE body at addr only renames objects (GPL 96@0x0dcb: `WHILE RANGE(party, name(-5152)) < 15`
        { other.id = name(-5154) }): in DS each pass takes one copy out of the condition."""
        k, seen = ch.index(addr), False
        while k is not None and k < len(ch.ins) and ch.ins[k].name != 'WEND':
            ins = ch.ins[k]
            if ins.name not in ('SET', 'SETRECORD') or ins.args[0][0] != 'field' or C.fpath(ins.args[0]) != C.F_ID:
                return False
            k, seen = k + 1, True
        return seen

    def numbering_loop(self, ch, k):
        """The WHILE at ch.ins[k] numbers and renames the copies of a placed object (core.NUMBERED_COPIES) -> how many
        there are, else None. Their info points know their numbers (number_block), so nothing is left to do."""
        names = ['ACCUM', 'IF', 'REQUEST', 'WORD_INC', 'SET', 'ELSE', 'SET', 'ENDIF', 'WEND']
        body = ch.ins[k + 1:k + 1 + len(names)]
        if [x.name for x in body] != names or body[4].args[0][0] != 'field' or C.fpath(body[4].args[0]) != C.F_ID:
            return None
        new = A._object_id(body[4].args[1])
        got = C.numbered_copies(self.rid, abs(new)) if new is not None else None
        return len(placed_cells(self.ctx.areas.get(self.rid), got[0])) if got else None

    def party_scan(self, key, addr, end, cid):
        """WHILE at addr (loop exit at end) -> ((flag var, value, DNF of bounds), iterator var, (done var, value))
        or None if the loop is not exactly that idiom."""
        ch = self.chunk(key)

        def at(a):
            k = ch.index(a)
            return ch.ins[k] if k is not None else None

        class Fail(Exception):
            pass

        def dnf(e):
            if e[0] != 'bin':
                raise Fail
            items = e[1]
            if len(items) == 3 and items[1] in C._FLIP:
                l, op, r = items
                for a, o, b in ((l, op, r), (r, C._FLIP[op], l)):
                    if a[0] == 'var' and a[1] == 'gname' and a[2] in C.AXIS and b[0] == 'num':
                        return C.axis_bounds(C.AXIS[a[2]], o, b[1])
                raise Fail
            acc = dnf(items[0])
            for i in range(1, len(items), 2):
                rhs = dnf(items[i + 1])
                if items[i] == '&&':
                    acc = [C.meet(x, y) for x in acc for y in rhs]
                elif items[i] == '||':
                    acc = acc + rhs
                else:
                    raise Fail
            return acc

        def walk(a, b, conj, seen, out):
            acc = None
            while a < b:
                i = at(a)
                if i is None:
                    raise Fail
                if i.name in NOOP:
                    pass
                elif i.name == 'GETXY' and i.args[0] == ('var', 'gname', 8):
                    seen = True
                elif i.name == 'ACCUM':
                    acc = i.args[0]
                elif i.name == 'IF':
                    t = gplir.addr_of(i.args[0])
                    if not seen or acc is None or t > b or (at(t) and at(t).name == 'ELSE'):
                        raise Fail
                    walk(a + i.size, t, [C.meet(x, y) for x in conj for y in dnf(acc)], seen, out)
                    a = t; continue
                elif i.name == 'SET' and i.args[0][0] == 'var' and i.args[1][0] == 'num' and seen:
                    out.append((i.args[0], i.args[1][1], conj))
                else:
                    raise Fail
                a += i.size

        try:
            w = at(addr); s = at(addr + w.size)
            if not (s and s.name == 'SET' and s.args[1][0] == 'call' and s.args[1][1].name == 'GETPARTY'):
                return None
            it = s.args[0]
            a = addr + w.size + s.size
            acc = at(a)
            if not (acc and acc.name == 'ACCUM' and acc.args[0] == ('bin', (it, '!=', ('num', 9999)))):
                return None
            iff = at(a + acc.size)
            t = gplir.addr_of(iff.args[0]) if iff and iff.name == 'IF' else None
            els = at(t) if t else None
            if not (els and els.name == 'ELSE'):
                return None
            out = []
            walk(a + acc.size + iff.size, t, [[None] * 4], False, out)
            e_end = gplir.addr_of(els.args[0])
            done = [i for i in (at(x) for x in range(t + els.size, e_end)) if i and i.name not in NOOP]
            if not (len(done) == 1 and done[0].name == 'SET' and done[0].args[1][0] == 'num'):
                return None
            q = e_end
            while q < end:                                 # only ENDIF / WEND back to the loop test remain
                i = at(q)
                if i is None or i.name not in ('ENDIF', 'WEND'):
                    return None
                q += i.size
            flags = {(v[1], v[2]) for v, _, _ in out}
            vals = {val for _, val, _ in out}
            if len(flags) != 1 or len(vals) != 1 or not C.var_name(out[0][0][1], out[0][0][2], cid):
                return None
            return (out[0][0], out[0][1], [b for _, _, c in out for b in c]), it, (done[0].args[0], done[0].args[1][1])
        except (Fail, AttributeError, IndexError, TypeError):
            return None

    def set_forks(self, ins, env, cid, key=None, nxt=None):
        """SET of a variable to SEARCH / a small RAND -> [(formula, value)] (core.set_alternatives), else None.
        A wider RAND splits too when a random switch on the variable follows (`switch_follows`)."""
        tgt, val = ins.args
        if tgt[0] != 'var' or tgt[1] == 'gname' or not C.var_name(tgt[1], tgt[2], cid):
            return None
        fork = C.RAND_SWITCH_FORK if key is not None and self.switch_follows(key, nxt, tgt) else C.RAND_FORK
        try:
            if C.is_count_search(C.unwrap(val)):      # v = an item's total: one case per number the code tells apart
                return C.count_alternatives(val, env, cid, C.count_uses(self.chunk(key), ins)) if key else None
            return C.toggle_alternatives(tgt, val, env, cid) or C.set_alternatives(val, env, cid, fork=fork)
        except C.Untranslatable:
            return None

    def clock_wait(self, e, env, key, then_addr):
        """The condition reads the time (gname[9]), is not translatable, and its THEN body is just EXIT_GPL."""
        def clock(x):
            if isinstance(x, (list, tuple)):
                return tuple(x[:3]) == C.CLOCK or any(clock(y) for y in x)
            return False
        ch = self.chunk(key); k = ch.index(then_addr)
        if not (clock(e) and k is not None and ch.ins[k].name == 'EXIT_GPL'):
            return False
        try:
            C.formula(e, env, self.cid(key))
        except C.NeedsCut:
            return False
        except C.Untranslatable:
            return True
        return False

    SWITCH_GAP = NOOP | {'GETXY', 'SOUND'}     # may sit between `v = RAND(m)` and `COMPARE(v)`

    def switch_follows(self, key, addr, var):
        """`COMPARE(var)` comes next (after at most 3 GETXY/SOUND/no-ops): the RAND picks one case of a switch
        (GPL 47@0x02fb: RAND(20) picks what the zombie powder does). Each case then folds statically (its
        CLONE, the copy in gname[8]), while SetGlobalRandom would leave the cases unreadable this pass."""
        ch = self.chunk(key)
        for _ in range(4):
            k = ch.index(addr)
            if k is None:
                return False
            ins = ch.ins[k]
            if ins.name == 'COMPARE':
                return C.unwrap(ins.args[0]) == var
            if ins.name == 'REQUEST' and len(ins.args) > 3 and C.unwrap(ins.args[0]) == ('num', 39):
                return C.unwrap(ins.args[3]) == var   # DS2 TRANSITION_LINE: one PlaySoundNotRanged per line (GPL 313)
            if ins.name not in self.SWITCH_GAP:
                return False
            addr += ins.size
        return False

    def counted(self, ch, val, cid):
        """val = RANGE(a, NUMTONAME(v)) with v a counter this chunk steps: DS2 GPL 174@0x0134 walks the slavers
        204..213 in lnum[0]. Only the start value is known here, so the test would hold for the first object of the
        range alone: it stays untranslated as before (DS1 has no such loop left). Not so in the loops over
        core.OBJECT_COUNTER, whose resume points know the object of each pass (loop_counter)."""
        steps = {C.var_key(C.unwrap(i.args[0]), cid) for i in ch.ins if i.name in INCDEC and i.args
                 and C.unwrap(i.args[0])[0] == 'var'} if C.GAME == 'ds2' else ()
        return any(v[0] == 'var' and v != C.OBJECT_COUNTER and C.var_key(v, cid) in steps
                   for v in C.range_object_vars(val))

    def do_set(self, ins, env, actions, key):
        tgt, val = ins.args
        cid = self.cid(key)
        if not self.counted(self.chunk(key), val, cid):
            val = C.known_objects(val, env, cid)
        # `lnum[1] = REQUEST(49, gname[7], 25, lnum[1])`: the store reads the old lnum[1]
        sc = A.set_call(val, env, cid, self.ctx) if A.stores_field(val, env, cid) else None
        C.call_var_set(tgt, val, env, cid)
        sc = sc or A.set_call(val, env, cid, self.ctx)
        if sc:                                        # v = CLONE(..): make the copy, v = "made"
            v, acts, why = sc
            if acts:
                self.flush(env, actions)
            actions.extend(acts)
            if why:
                self.note(key, ins, why, actions)
            name = C.var_name(tgt[1], tgt[2], cid) if tgt[0] == 'var' else None
            if name and v is not None:
                actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); env[C.var_key(tgt, cid)] = v
            elif tgt[0] == 'var':
                env[C.var_key(tgt, cid)] = C.OPAQUE
            return
        C.clobber_registers(val, env)
        v = C.static(val, env, cid)
        if tgt[0] == 'var':
            name = C.var_name(tgt[1], tgt[2], cid)
            vk = C.var_key(tgt, cid)
            env.pop(f'_cases{vk}', None)              # a known routine's result is overwritten
            if vk in env.get('_cellvar', {}):         # x = x +- k moves the cell; any other value forgets it
                A._cell_shift(env, tgt, cid, A._cell_offset(val, tuple(C.unwrap(tgt)[:3])))
            cell = A.cell_var(val, env)
            if cell is not None and tgt[1] == 'lnum' and not isinstance(v, int):   # a global is read elsewhere
                # v = gname[1|2] +- n: the GETXY cell plus a constant, read back where a cell is used
                # (GPL 1@0x1057 lnum[1] = gname[2] + 2, then CLONE(51, 1, gname[1], lnum[1]))
                env['_cellvar'] = {**env.get('_cellvar', {}), vk: cell}
                env[vk] = C.OPAQUE; return
            if name and isinstance(v, int):
                actions.append(f'SetGlobal("{name}","GLOBAL",{v})'); env[vk] = v
                actions.extend(C.clock_zero(name, v, env, vk, self.ctx.clock)); return
            if name and C.name_value(v) is not None:  # NAMETONUM(name): the id, and the object for later uses
                actions.append(f'SetGlobal("{name}","GLOBAL",{C.name_value(v)})')
                env[vk] = C.object_number(tgt[:3], v); return
            a = C.rand_global_set(name, val, env, cid, vk)
            if a is not None:                         # a RAND too wide to split on: a random value, in its global
                actions.append(a); return
            acts = C.clock_set(tgt, val, env, cid, self.ctx.clock)
            if acts is not None:                      # v = the time: its timers (core.CLOCK)
                actions.extend(acts); return
            acts = A.mask_step(ins, env, cid)
            if acts is None:
                acts = C.bit_set_actions(tgt, val, env, cid, C.STALE)
            if acts is None:                          # v = obj.25 [& k], v = <a copy of it> & k (DS2 scratch bits)
                acts = C.scratch_read_actions(tgt, val, env, cid, C.STALE)
            if acts is None:                          # v = w & k, v = v | w: computed in the globals
                acts = C.masked_set_actions(tgt, val, env, cid, C.STALE)
            if acts is not None:                      # v = v | k, v = v &~ k: BitGlobal
                actions.extend(acts); return
            acts = C.field86_read_actions(tgt, val, env, cid)
            if acts is not None:                      # v = obj.86: copy charges global
                actions.extend(acts); return
            acts = (C.flag_sum_set(tgt, val, env, cid) or C.flag_sum_actions(tgt, val, env, cid, C.STALE)
                    or C.flag_sum_store(tgt, val, env, cid))
            if acts is not None:                      # v = a count of flags (GPL 119@0x0982), flags packed for a scratch field
                actions.extend(acts); return
            acts = C.copy_set(tgt, val, env, cid, C.STALE, self.ctx.times)
            if acts is not None:                      # v = u at run time
                actions.extend(acts); return
            u = C.unwrap(val)
            if name and u[0] == 'bin' and len(u[1]) == 3 and u[1][1] in ('+', '-') \
                    and tuple(C.unwrap(u[1][0])[:3]) == tuple(tgt[:3]) and isinstance(C.static(u[1][2], env, cid), int):
                # x = x +/- k with x unknown here (GPL 124@0x0377 lnum[1] + 14 after a fresh resume): its variable
                d = C.static(u[1][2], env, cid) * (1 if u[1][1] == '+' else -1)
                actions.append(f'IncrementGlobal("{name}","GLOBAL",{d})')
                env[vk] = C.OPAQUE if env.get(vk) is C.OPAQUE else C.STALE; return      # what it held was its value
            acts = arith.store(tgt, val, env, cid, self.ctx, C.STALE)
            if acts is not None:                    # v = u * 5 + w: computed in its global
                actions.extend(acts); return
            if not C.call_var_only_tested(tgt, env, cid, self.chunk(key).ins):
                acts = R.assign(tgt, val, env, cid, self.ctx, C.STALE)
                if acts is not None:                  # v = <engine values>: computed by Python in the game
                    actions.extend(acts); return
            env[vk] = C.OPAQUE                      # later conditions on it are untranslatable
            if tgt[1] in ('gstr', 'lstr') and isinstance(v, str):
                env[vk] = v; return
        acts = C.scratch_set_actions(tgt, val, env, cid, C.STALE)
        if acts is not None:
            actions.extend(acts); return
        acts = C.charged_copy_actions(tgt, val, env, cid, C.STALE)
        if acts is not None:                          # the cup out of the font has the font's counter
            actions.extend(acts); return
        acts = C.field86_set_actions(tgt, val, env, cid, C.STALE)
        if acts is not None:
            actions.extend(acts); return
        if C.GAME == 'ds2' and cid == 324 and ins.addr in renameloop.SIGHT_CALLERS:
            # Stamp the actual caller even when another copy shares its name.
            # objid.write also needs this literal in the BAF to build the recruits' spell.
            actions.append(A._stamp(renameloop.SIGHT_CALLERS[ins.addr], 'Myself'))
            return
        r = A.rename_actions(tgt, val, env, cid)  # obj.72 = name(-N): the object is renamed
        if r is not None:
            actions.extend(r[0])
            if (C.GAME, cid, ins.addr) == ('ds1', 17, 0x0350):
                # The alias fans the 03fb orders out to all copies. Stamp the
                # numbered ones too and end the walk or RANGE finds DS260 forever.
                actions.extend(A._stamp(160, f'"{name}"') for name in renameloop.WYVERNS[1:])
                actions.append('SetGlobal("L017F00","GLOBAL",0)')
            if r[1]:
                self.note(key, ins, r[1], actions)
            return
        r = (A.mind_actions(tgt, val, env, cid)      # obj.75 = v: the AI disposition
             or A.allegiance_field_actions(tgt, val, env, cid, self.ctx))      # obj.74 = a: the allegiance
        if r is not None:
            actions.extend(r[0])
            if r[1]:
                self.note(key, ins, r[1], actions)
            return
        from translate import fields
        acts = fields.write(tgt, val, env, cid, self.ctx, C.STALE)
        if acts is not None:                          # a field of an object, or a value, only the game knows
            actions.extend(acts); return
        if patrol.gone_set(tgt, cid):             # read by the presence test alone (patrol.gone_formula)
            return
        if not C.call_var_only_tested(tgt, env, cid, self.chunk(key).ins):
            self.note(key, ins, C.self_set_reason(tgt, val) or C.search_set_reason(val, env, cid)
                      or fields.why_not(tgt, val, env, cid), actions)


def bcs_estimate(paths):
    """Rough BCS bytes of a unit's blocks (InitBuilder.resolve_prefixes): Continue() blocks stand alone, the
    others merge (merge_paths); a trigger is ~83 bytes in a BCS, an action ~128, a block's guard and frame ~300.
    A new copy's allegiance clears (C.is_copy_clear) count nothing: they are instant and few, but with them D1RG1D's
    init took other joins, and its lever answered 3 s later (task allegiance-template-carryover, lever_guards)."""
    paths = [(f, [a for a in acts if not C.is_copy_clear(a)]) for f, acts in paths]
    def triggers(f):
        try:
            t = C.to_triggers(f)
        except C.Untranslatable:
            return 2 * len(repr(f)) // 20
        return len(t.split('\r\n')) if t else 0
    from translate.instances import _is_deferrable
    blocks = merge_paths([p for p in paths if p[1][-1:] != [CONTINUE]]) + \
        [p for p in paths if p[1][-1:] == [CONTINUE]]

    def action(a, cont):
        # instances.py factors the deferrable actions of blocks without Continue() into a few atom blocks: there
        # they cost next to nothing (DS562's repeated SetGlobal("AL<n>")/("FS<n>") lines)
        return 0 if a.startswith('//') else 128 if cont or not _is_deferrable(a, ()) else 64
    return sum(300 + 83 * triggers(f) + sum(action(a, acts[-1:] == [CONTINUE]) for a in acts) for f, acts in blocks)


def merge_paths(paths):
    """Paths with the same actions (they may differ only in TODO comments) -> one path, conditions OR-ed.
    Comments are kept, anchored before the real action they preceded."""
    groups = []
    for f, acts in paths:
        real = tuple(a for a in acts if not a.startswith('//'))
        anchored = {}
        i = 0
        for a in acts:
            if a.startswith('//'):
                anchored.setdefault(i, []).append(a)
            else:
                i += 1
        for g in groups:
            if g['real'] == real:
                g['f'] = C.simplify(('or', [g['f'], f]))
                for k, cs in anchored.items():
                    g['notes'].setdefault(k, [])
                    g['notes'][k] += [c for c in cs if c not in g['notes'][k]]
                break
        else:
            groups.append({'f': f, 'real': real, 'notes': anchored})
    out = []
    for g in groups:
        acts = []
        for k in range(len(g['real']) + 1):
            acts += g['notes'].get(k, [])
            if k < len(g['real']):
                acts.append(g['real'][k])
        out.append((g['f'], acts))
    return out


# BitGlobal (a USEWITH registration's bit, actions.usewith_bit) is a write too: it reads only its own variable
_SET = re.compile(r'(Set|Increment|Bit)Global\("([^"]+)","([^"]+)",-?\d+(?:,\d+)?\)')
_LOCAL_ROLL = re.compile(r'SetGlobalRandom\("(L\d{3}[FNB]\d{2})","GLOBAL",-?\d+,-?\d+\)$')


def drop_dead_sets(acts):
    """Drop a SetGlobal that a later SetGlobal of the same variable overwrites, when only writes of other
    variables (or comments) come between: no action can read the first value. An init path re-arms the same
    trigger handlers once per registration: D1RG0B set 1996 of its 12184 actions twice."""
    def overwritten(i, m):
        for b in acts[i + 1:]:
            if b.startswith('//'):
                continue
            if n := _SET.match(b):
                if n.group(2, 3) == m.group(2, 3):
                    return n[1] == 'Set'
            elif _RESET.match(acts[i]) and (roll := _LOCAL_ROLL.match(b)):
                # GPL 27 body loot. A constant-range roll reads no local. Keep the roll itself.
                if roll[1] == m[2]:
                    return True
            else:
                return False
        return False

    out = []
    for i, a in enumerate(acts):
        m = _SET.match(a)
        if m and m[1] == 'Set' and overwritten(i, m):
            continue
        out.append(a)
    return C.drop_dead_other1(out)


# a trigger arm: SetGlobal, or a USEWITH registration's bit OR (actions.usewith_bit: BitGlobal mode 2)
_ARM = re.compile(r'(?:SetGlobal\("(T[A-Z]\d+)","GLOBAL",-?\d+\)|BitGlobal\("(T[A-Z]\d+)","GLOBAL",\d+,2\))$')


def _arm_var(a):
    m = _ARM.match(a)
    return m.group(1) or m.group(2)
MIN_ARMS = 4            # trigger arms a path must set before they move into a shared arm set (ArmSets)
# actions that finish within the tick they are queued in: an arm block on the next tick interrupts nothing
ONE_TICK = {'SetGlobal', 'IncrementGlobal', 'SetGlobalTimer', 'SetGlobalRandom', 'SetGlobalTimerRandom',
            'AddGlobals', 'GlobalSubGlobal', 'BitGlobal', 'GlobalBOrGlobal', 'GlobalBAndGlobal', 'GlobalShL', 'GlobalShR',
            'ActionOverride', 'CreateCreature', 'CreateCreatureObjectOffset', 'ChangeEnemyAlly',
            'PlaySound', 'PlaySong', 'SetToken', 'SetTokenGlobal', 'CreateVisualEffect', 'CreateVisualEffectObject', 'OpenDoor',
            'CloseDoor', 'Lock', 'Unlock'}
# ... and the others of an attack handler's later steps (units_baf fights=True)
FIGHT_TICK = ONE_TICK | {'FixEngineRoom', 'GetStat', 'SaveObjectLocation', 'DisplayStringNoName', 'AddXP2DA', 'AddXPObject',
                         'GiveItemCreate', 'DestroyItem', 'DestroyPartyItem', 'ApplyDamage', 'ForceAIScript', 'NoAction',
                         'Activate', 'Deactivate', 'ChangeSpecifics', 'SetScriptName', 'AddJournalEntry'}


class ArmSets:
    """Shared trigger arms of one script (task init-shared-tail). Nearly every path of an area init arms the
    same handlers (D1RG0B: 12,188 actions, 146 distinct; TA115 set in 280 of 345 blocks), in no common order,
    so no shared tail exists to cut at. Instead the arms are grouped into atoms (arms that occur in exactly the
    same paths: 6-10 per area), a path sets `var` to the bitmask of its atoms, and at the top of the script
    one block per atom (`BitCheck`) sets its arms and a last one clears `var`. They run at the start of the
    next tick and end in Continue(): GemRB then goes on to the next matching block in the same tick, so the
    resume block a cut path set up still runs on that tick (no tick is lost).
    Moved only where that delay is safe: the arm's variable appears in no other action of the path, the
    path starts no dialog (it freezes scripts, and the dialog's own writes would be overwritten), and either
    the path cuts to a resume point (a block runs on the next tick anyway) or all its actions finish in one
    tick (a new block would Stop() a longer queued action)."""
    BITS = 31

    def __init__(self, var, pc):
        self.var, self.pc, self.paths = var, pc, []   # paths: [arms moved out of path i]

    def apply(self, acts):
        real = [a for a in acts if not a.startswith('//')]
        if any('StartDialog' in a for a in real):
            return acts
        cuts = any(re.match(rf'SetGlobal\("{re.escape(self.pc)}","GLOBAL",[1-9]', a) for a in real)
        if not cuts and any(a.split('(')[0] not in ONE_TICK for a in real):
            return acts
        arms = [a for a in real if _ARM.match(a)]
        rest = '\n'.join(a for a in real if not _ARM.match(a))
        names = collections.Counter(_arm_var(a) for a in arms)
        # bit ORs on one variable commute, so several may move; a SetGlobal must be the variable's only write
        ors = {_arm_var(a) for a in arms if a.startswith('BitGlobal')}
        sets = {_arm_var(a) for a in arms if a.startswith('SetGlobal')}
        arms = [a for a in arms if (names[_arm_var(a)] == 1 or _arm_var(a) not in sets)
                and not (_arm_var(a) in ors and _arm_var(a) in sets)
                and f'"{_arm_var(a)}"' not in rest
                and not a.endswith(',"GLOBAL",0)')]     # off means now: DS2 GPL 124@0x08eb ends the fight-over handler
        # before gnum[26] = 1024 lets it speak, and the area script runs before the next tick's arm blocks
        if len(arms) < MIN_ARMS:
            return acts
        self.paths.append(arms)
        moved, out = set(arms), []
        for a in acts:
            if a in moved:
                if a == arms[0]:
                    out.append(f'SetGlobal("{self.var}","GLOBAL",@{len(self.paths) - 1})')   # resolve()
                continue
            out.append(a)
        return out

    def resolve(self, text):
        """Placeholders -> masks (+ the arms of atoms left out, inline); arm blocks first."""
        blocks, text = self.split(text)
        return blocks + text

    def split(self, text, guard=()):
        """resolve() as (arm blocks, script text): a dispatch script puts the arm blocks of all its handlers at
        its top, above every block that could match without Continue() and hold them off."""
        occ = {}
        for i, arms in enumerate(self.paths):
            for a in arms:
                occ.setdefault(a, set()).add(i)
        atoms = {}
        for a, ps in occ.items():
            atoms.setdefault(frozenset(ps), []).append(a)
        # an atom saves one action per arm in each of its paths but costs a block (its arms + 2)
        gain = {ps: len(arms) * (len(ps) - 1) - 2 for ps, arms in atoms.items()}
        kept = sorted((ps for ps in atoms if gain[ps] > 0), key=lambda ps: -gain[ps])[:self.BITS]
        kept.sort(key=lambda ps: min(ps))
        bit = {ps: 1 << b for b, ps in enumerate(kept)}

        def sub(m):
            i = int(m.group(2))
            mask = sum(b for ps, b in bit.items() if i in ps)
            lines = [f'SetGlobal("{self.var}","GLOBAL",{mask})'] if mask else []
            lines += [a for a in self.paths[i] if not any(i in ps and a in atoms[ps] for ps in kept)]
            return '\n'.join(m.group(1) + x for x in lines)
        text = re.sub(rf'^( *)SetGlobal\("{re.escape(self.var)}","GLOBAL",@(\d+)\)$', sub, text, flags=re.M)
        if not kept:
            return '', text
        out = [f'// trigger arms of {self.pc} (bafbuild ArmSets): a path sets the bits of its arm groups in '
               f'{self.var}; they are armed at the start of the next tick']
        for ps in kept:
            out += ['', 'IF', f'  BitCheck("{self.var}","GLOBAL",{bit[ps]})', *guard, 'THEN', '  RESPONSE #100']
            out += ['    ' + a for a in atoms[ps]] + ['    Continue()', 'END']
        out += ['', 'IF', f'  !Global("{self.var}","GLOBAL",0)', *guard, 'THEN', '  RESPONSE #100',
                f'    SetGlobal("{self.var}","GLOBAL",0)', '    Continue()', 'END', '']
        return '\n'.join(out) + '\n', text


# a dialog that an attack handler started: 1 = in Player1's queue, 2 = started, 3 = ended a script pass ago, 0 = done
# (attack_dialog_block)
ATTACK_DLG = 'DSATTDLG'
# the same count for a dialog that a script of several move boxes started, and which script (box_dialog_id)
BOX_DLG, BOX_DLG_OF = 'DSBOXDLG', 'DSBOXOF'


def dialog_wait(dlg_guard=True):
    """blocks_baf dlg_guard: the extra trigger lines of a block that starts a dialog. An attack handler
    (dlg_guard 'attack') does not wait for an idle Player1, who is busy for a whole fight; it waits only while
    another attack handler's dialog is pending. DS runs the text inside the handler, so the next one sees what
    it changed; here it sits in Player1's queue for seconds, and D2RG37's yuan-ti 434 and 467 both queued their
    copy of the prisoners' escape, 10000 xp each (task ds2-prisoner-escape-twice)."""
    if dlg_guard == 'attack':
        return [f'Global("{ATTACK_DLG}","GLOBAL",0)']
    return ['ObjectActionListEmpty(Player1)', f'!Global("{A.BOUT_VAR}","GLOBAL",1)']


def mark_dialog(acts, var=ATTACK_DLG):
    """The actions of a block with `var` = 1 behind each dialog start; Player1 sets it to 2 from its own queue,
    behind the dialog's start action (attack_dialog_block counts it down)."""
    out = []
    for a in acts:
        out.append(a)
        if a.startswith(DIALOG_START[:40]):
            out += [f'SetGlobal("{var}","GLOBAL",1)',
                    f'ActionOverride(Player1,SetGlobal("{var}","GLOBAL",2))']
    return out


def one_box_dialog(units, rid, name):
    """(units, leading block) of the script `name` that several move boxes share, when it starts a dialog; else the
    units as they are and ''. The dialog waits in Player1's queue while he walks on, and a step into the next box is
    a new Entered: D2RG3F's last stone paid its 10,000 xp twice and lost the ambush (task
    ds2-two-boxes-one-handler). DS runs the handler and its text on the spot, and the stone's teleport takes the party
    off the second box. So an Entered is dropped while the script's own dialog is pending (BOX_DLG). Dropped, not
    held back: a held Entered would run the handler when the dialog is over. Boxes whose handler answers them
    differently have scripts of their own (box_scripts) and still run one after the other."""
    if not any(a.startswith(DIALOG_START[:40]) for _uid, paths in units for _f, acts in paths for a in acts):
        return units, ''
    who = rid << 8 | int(name[-2:], 16)
    of = f'SetGlobal("{BOX_DLG_OF}","GLOBAL",{who})'
    units = [(uid, [(f, [x for a in mark_dialog(acts, BOX_DLG)
                         for x in ([of, a] if a.startswith(f'SetGlobal("{BOX_DLG}"') else [a])])
                    for f, acts in paths]) for uid, paths in units]
    return units, ('// a second box of this handler, entered before its dialog is over (bafbuild.one_box_dialog)\n'
                   f'IF\n  Entered(Player1)\n  !Global("{BOX_DLG}","GLOBAL",0)\n'
                   f'  Global("{BOX_DLG_OF}","GLOBAL",{who})\nTHEN\n  RESPONSE #100\n    NoAction()\nEND\n\n')


def attack_dialog_block():
    """Global-script blocks counting ATTACK_DLG and BOX_DLG down to 0, one step per pass (last step first). Scripts stand still
    while a dialog is open, but the actions of its last page (GF138 = 1, the xp) run on its owner's queue only after
    it closed: cleared at once, the next handler still read the old GF138 and opened its copy. 1 with an idle
    Player1: a new order cleared the queue and the dialog never opened."""
    out = []
    for var, what in ((ATTACK_DLG, "an attack handler's dialog has ended (bafbuild.dialog_wait)"),
                      (BOX_DLG, "a move box's dialog has ended (bafbuild.one_box_dialog)")):
        out.append(f'// {what}\n')
        for old, new, trigger in ((3, 0, ''), (2, 3, ''), (1, 3, '  ObjectActionListEmpty(Player1)\n')):
            out.append(f'IF\n  Global("{var}","GLOBAL",{old})\n{trigger}THEN\n  RESPONSE #100\n'
                       f'    SetGlobal("{var}","GLOBAL",{new})\n    Continue()\nEND\n')
    return '\n'.join(out)


_LOCAL_SET = re.compile(r'SetGlobal\("L\d{3}[FNB]\d{2}","GLOBAL",-?\d+\)$')
_RESET = re.compile(r'SetGlobal\("L\d{3}[FNB]\d{2}","GLOBAL",0\)$')
_ROLL = re.compile(r'SetGlobalRandom\("DSRND","GLOBAL",0,\d+\)$')
_LOCAL_COPY = re.compile(r'AddGlobals\("(L\d{3}[FNB]\d{2})","\w+"\)$')


def idle_copies(acts):
    """The actions of a path that ends its handler, without its copies into locals (core.copy_set) when it does nothing
    but those and resets: the locals die with it, and its block would match every pass and starve the ones below it
    (DS116's wait at GPL 206@0x00e9)."""
    copied = {m[1] for a in acts if (m := _LOCAL_COPY.match(a))}
    # the SetGlobal(v,k) copy_set writes right before its copy
    starts = {i for i, a in enumerate(acts[:-1]) if _LOCAL_SET.match(a) and (m := _LOCAL_COPY.match(acts[i + 1]))
              and a.startswith(f'SetGlobal("{m[1]}",')}
    if not copied or not all(a.startswith('//') or _RESET.match(a) or _LOCAL_COPY.match(a) or _ROLL.match(a)
                             or i in starts for i, a in enumerate(acts)):
        return acts
    out = []
    for i, a in enumerate(acts):
        # `v += w` (actions.py) and the second flag of a flag sum have no such SetGlobal: only the copy goes
        if i not in starts and not _LOCAL_COPY.match(a) and not _ROLL.match(a):
            out.append(a)
    return out


MAX_COVER_LITS = 12     # shared_resets: a truth table has at most 2^12 rows
_GLOBAL_LIT = re.compile(r'(Global|GlobalGT|GlobalLT)\("([^"]+)","GLOBAL",(-?\d+)\)')


def _eval(f, val):
    k = f[0]
    if k == 'const':
        return f[1]
    if k == 'lit':
        return val[f[1]]
    if k == 'not':
        return not _eval(f[1], val)
    return (all if k == 'and' else any)(_eval(p, val) for p in f[1])


def _lits(f, out):
    if f[0] == 'lit':
        out.add(f[1])
    elif f[0] == 'not':
        _lits(f[1], out)
    elif f[0] in ('and', 'or'):
        for p in f[1]:
            _lits(p, out)
    return out


def covers(fs):
    """Is OR(fs) true for every value of its literals (literals taken as independent)? False when unsure."""
    f = C.simplify(('or', list(fs)))
    if f[0] == 'const':
        return f[1]
    lits = sorted(_lits(f, set()))
    free, cmp = [], {}                      # cmp: variable -> [(literal, op, constant)]
    for x in lits:
        m = _GLOBAL_LIT.fullmatch(x)
        if m:
            cmp.setdefault(m.group(2), []).append((x, m.group(1), int(m.group(3))))
        else:
            free.append(x)
    # a variable's literals hold the same truth for every value between two of its constants, so the constants
    # and their neighbours stand for all its values
    doms = [sorted({c + d for _x, _op, c in cs for d in (-1, 0, 1)}) for cs in cmp.values()]
    rows = 2 ** len(free)
    for d in doms:
        rows *= len(d)
    if rows > 2 ** MAX_COVER_LITS:
        return False
    for vals in itertools.product(*doms):
        val = {}
        for v, cs in zip(vals, cmp.values()):
            for x, op, c in cs:
                val[x] = v == c if op == 'Global' else v > c if op == 'GlobalGT' else v < c
        for bits in itertools.product((False, True), repeat=len(free)):
            val.update(zip(free, bits))
            if not _eval(f, val):
                return False
    return True


def any_path(paths, dlg_guard):
    """Trigger lines that hold exactly when one of the blocks of `paths` matches (one that starts a dialog waits for
    dialog_wait too), or None when they can't be written (e.g. the CNF of the OR grows too big)."""
    def waits(acts):
        return dlg_guard and any('StartDialogOverride' in a for a in acts)
    wait = ('and', [('not', ('lit', x[1:])) if x.startswith('!') else ('lit', x) for x in dialog_wait(dlg_guard)])
    nowait = [f for f, acts in paths if not waits(acts)]
    if covers(f for f, _acts in paths):     # a path matches whenever the wait holds or a non-waiting path does
        f = ('const', True) if len(nowait) == len(paths) else ('or', [wait] + nowait)
    else:
        f = ('or', [('and', [f, wait]) if waits(acts) else f for f, acts in paths])
    try:
        cond = C.to_triggers(f)
    except C.Untranslatable:
        return None
    return cond.split('\r\n') if cond else []


def shared_resets(paths, guard_len, dlg_guard):
    """Task handler-local-resets: the GPL local resets (InitBuilder.fresh_locals) that lead every path of a
    handler's unit 0 (D1RG28 object 1309: 46 per path, 3 paths), to move into one entry block (units_baf).
    The entry block has the paths' guard and ends in Continue(): GemRB queues its SetGlobals (only IWD2 runs
    them at once, GameScript.cpp Response::Execute) and the next matching block's actions go behind them on
    the same queue, so the order (resets, then the path) and the tick stay. The entry block must match exactly
    when one of the path blocks does (else it queues resets on ticks no path runs, and ActionListEmpty() fails):
    its condition is the OR of the path conditions, with the dialog wait (dlg_guard) of the paths that start a
    dialog; when the paths cover every case (`covers`) that is just the wait, or nothing (task
    handler-local-resets-rest). Returns (resets, entry trigger lines); ([], []) when nothing is shared."""
    lead = []
    for _f, acts in paths:
        n = 0
        while n < len(acts) and _RESET.match(acts[n]):
            n += 1
        lead.append(acts[:n])
    common = [a for a in (lead[0] if lead else []) if all(a in r for r in lead[1:])]
    blocks = len(merge_paths(paths))
    if len(common) * (blocks - 1) <= guard_len + 4:          # the entry block's own cost
        return [], []
    try:
        for f, _acts in paths:
            C.to_triggers(f)
    except C.Untranslatable:
        return [], []

    cond = any_path(paths, dlg_guard)
    if cond is None:
        return [], []
    if len(common) * (blocks - 1) <= guard_len + 4 + len(cond):
        return [], []
    return common, cond


HOLD = 'NoAction()'
_INSTANT_SET = re.compile(r'(?:SetGlobal|SetGlobalTimer|SetGlobalRandom)\("([^"]+)","([^"]+)"')
_ORDER = re.compile(r'(?:ActionOverride\([^,]+,Attack|ChangeEnemyAlly|ChangeSpecifics)\(')
_VAR_READ = re.compile(r'"([^"]+)","(GLOBAL|LOCALS|MYAREA)"', re.I)


ATTACKED = 'AttackedBy([ANYONE],0)'          # an attack handler's start (dispatch_guard)
DYING = ['Die()', f'Exists({C.KILLER})']    # its start in the dying pass (death_paths)
DEAD, DIES = ('lit', 'HPLT(Myself,1)'), ('lit', 'Die()')      # DEAD: core.status_formula


def _with_lit(f, lit, by):
    """Formula `f` with the formula `by` in place of the literal `lit`."""
    if f[0] in ('and', 'or'):
        return (f[0], [_with_lit(x, lit, by) for x in f[1]])
    if f[0] == 'not':
        return ('not', _with_lit(f[1], lit, by))
    return by if tuple(f) == lit else f


def death_paths(paths):
    """The start paths of an attack handler, with those of the killing blow split off: `Die()` and the condition.
    DSUN.EXE runs the handler behind the damage of a swing (612E:188E) or of a harmful spell (7D80:04C2), so it
    sees the creature dead. GemRB sets AttackedBy when the swing is rolled, and a script pass before the damage uses
    it up. Die() holds in exactly one pass of every creature that dies (task
    attack-handler-misses-killing-blow). So a path that is true because the creature is down runs in that pass, for
    one that somebody has hurt (a script's Kill is no attack); a path that holds for a living creature too has had
    its turn with AttackedBy, and keeps it."""
    out = []
    for f, acts in paths:
        f0 = C.simplify(f)
        if DEAD not in _lit_set(f0):
            out.append((f, acts))
            continue
        down, up = (C.simplify(_with_lit(f0, DEAD, ('const', v))) for v in (True, False))
        if up != ('const', False):              # the part that holds without the death
            out.append((f0 if down == ('const', False) else C.simplify(('and', [f0, up])), acts))
            if all(_RESET.match(a) or a.startswith('//') for a in acts):
                continue
        f = C.simplify(('and', [_by_killer(x) for x in (down, ('not', up))]))
        if f != ('const', False):
            out.append((('and', [DIES, f]), [a.replace(C.ATTACKER, C.KILLER) for a in acts]))
    return out


_BLOCK = re.compile(r'^IF\n(?:(?!END\n).*\n)*?END\n', re.M)
_EITHER = '  OR(2)\n    AttackedBy([ANYONE],0)\n    Die()\n'       # start of the resets that both starts share (shared_resets)
DYING_HEAD = '// blocks of the pass in which the creature dies (bafbuild.dying_first)\n'


def dying_first(text):
    """Creature script `text` with the blocks that need Die() on top, in their order. A dead creature gets one
    script pass (Scriptable::TickScripting), and the first matching block without Continue() ends it. While an
    ActionOverride's attack runs, the script gets no pass at all (Scriptable::ExecuteScript), so what became due in
    the fight, its new side (allegiance_blocks) first of all, was still waiting in the dying pass and took it: no
    kill reward, no copy off the living count (task attack-handler-missed-kill). Die() is false in every other pass,
    so nothing changes there. The GPL local resets that a handler's living and dying blocks share stay where they
    are; the dying blocks get their own copy in front."""
    dying = []

    def take(m):
        cond = m[0].split('THEN\n')[0]
        if _EITHER in cond:
            dying.append(m[0].replace(_EITHER, '  Die()\n', 1))
        if '\n  Die()\n' not in cond:
            return m[0]
        dying.append(m[0])
        return ''
    rest = _BLOCK.sub(take, text)
    if not dying:
        return text
    return DYING_HEAD + '\n'.join(dying) + '\n' + re.sub(r'\n{3,}', '\n\n', rest)


_ATTACKED_BY_ONE = re.compile(r'AttackedBy\(("[^"]+"),0\)$')


def _by_killer(f):
    """Formula `f` with its tests of who attacked asked of who dealt the killing blow: in the dying pass AttackedBy
    and LastAttackerOf may be used up or another creature's (death_paths)."""
    if f[0] in ('and', 'or'):
        return (f[0], [_by_killer(x) for x in f[1]])
    if f[0] == 'not':
        return ('not', _by_killer(f[1]))
    if f[0] != 'lit':
        return f
    if f[1] == C.ATTACKED_BY_PC:
        return ('lit', C.KILLED_BY_PC)
    m = _ATTACKED_BY_ONE.match(f[1])                      # core.actor_id_formula
    return ('lit', f'Name({m[1]},{C.KILLER})' if m else f[1].replace(C.ATTACKER, C.KILLER))


def _lit_set(f):
    """The literals of formula `f`, as formulas."""
    if f[0] in ('and', 'or'):
        return set().union(*map(_lit_set, f[1]))
    return _lit_set(f[1]) if f[0] == 'not' else {tuple(f)}


IDLE = 'ActionListEmpty()'
IDLE_VAR = 'DSIDLE'
_NOT_QUEUED = re.compile(r'(?:SetGlobal|SetGlobalTimer|SetGlobalRandom|ChangeEnemyAlly|ChangeSpecifics|SetToken)\(|//')


def idle_lead(blocks, guard, paths, dlg_guard):
    """What keeps a unit whose guard waits for an idle creature (ActionListEmpty) in one script pass -> (lead block
    text, guard of the unit's blocks, first actions of a Continue() block, of a last block, closing block text), or
    None when no Continue() block (side, prefix) of it queues an action. Such an action sits in the queue while the
    pass goes on, so ActionListEmpty() is false for every block below: the last one, which moves the resume point on,
    never matched, and the Continue() block ran again each time the queue was empty (GPL 28's ambush made three more
    creatures every pass; 545 blocks in DS1, 313 in DS2). So the lead block tests it once and notes it in IDLE_VAR,
    which the unit's blocks test instead. The note is gone before the queue's first real action runs: the next pass
    may find that one still going. The lead has the condition of the last blocks: a Continue() block must not run in a
    pass that none of them ends."""
    if IDLE not in guard or not any(side and any(not _NOT_QUEUED.match(a) for a in acts if a != CONTINUE) for _, acts, side in blocks):
        return None
    note = f'Global("{IDLE_VAR}","LOCALS",1)'
    clear = f'SetGlobal("{IDLE_VAR}","LOCALS",0)'

    def block(cond, act):
        return ['', 'IF', *(f'  {c}' for c in cond), 'THEN', '  RESPONSE #100', f'    {act}', '    Continue()', 'END']
    cond = paths and any_path(paths, dlg_guard) or []
    lead = block(guard + (cond if len(cond) <= 60 else []), f'SetGlobal("{IDLE_VAR}","LOCALS",1)')
    return lead, [note if g == IDLE else g for g in guard], [HOLD, clear], [clear], block([note], clear)


def queue_holds(blocks, guard):
    """For each (cond, acts, side) block: True when it is a Continue() block that sets, with an instant action
    (scrinst.ids: SetGlobal, SetGlobalTimer, SetGlobalRandom), a variable that a later block's condition reads.
    GemRB runs an instant action at once when the queue is empty (`Scriptable::AddAction`), so such a block run
    first in a pass changed the variable before the later blocks were tested: D1RG1E's init side block set
    GN095 = 26 and its spawn blocks (`Global("GN095","GLOBAL",255)`) never matched (task
    init-queue-lost-on-arrival). A leading non-instant `NoAction()` (HOLD) is queued instead, and every action
    behind it waits in the queue until the pass is over, as the side and prefix blocks assume."""
    def key(m):
        return (m.group(1).upper(), m.group(2).upper())
    reads = []
    for cond, _, _ in blocks:
        reads.append({key(m) for m in _VAR_READ.finditer(cond or '')})
    gread = {key(m) for m in _VAR_READ.finditer('\n'.join(guard))}
    out = []
    for i, (_, acts, side) in enumerate(blocks):
        later = set(gread).union(*reads[i + 1:]) if side else set()
        out.append(side and any(key(m) in later for a in acts for m in [_INSTANT_SET.match(a)] if m))
    return out


def attack_last(acts, side=False):
    """The creature's own Attack holds its action queue until Player1 is dead, or until the next response clears it, so
    an action behind it comes late or never; DS's HUNT only sets the order, and the script goes on (task
    orders-behind-own-attack). So the Attack goes last. side: the acts of a Continue() block, whose pass goes on to
    another block. There it is an ActionOverride on the creature itself: GemRB takes that off the queue at once and
    puts the attack behind all that the pass has queued (HandleActionOverride)."""
    own = 'Attack(Player1)'
    if own not in acts:
        return acts
    rest = [a for a in acts if a not in (own, CONTINUE)]
    return rest + ([f'ActionOverride(Myself,{own})', CONTINUE] if side else [own])


_SUM_ROLL = re.compile(r'SetGlobalRandom\("DSRND","GLOBAL",(\d+),(\d+)\)$')


def independent_rolls(acts):
    """Repeated RAND additions in one response share RandomNumValue in the four-argument form.
    Use Roll(1, width, -1) for a fresh zero-based die (Plus=0 selects the shared form),
    then restore the lower bound before AddGlobals consumes DSRND."""
    rolls = {i: m for i, a in enumerate(acts) if (m := _SUM_ROLL.match(a))}
    if len(rolls) < 2:
        return acts
    out = []
    for i, a in enumerate(acts):
        if i not in rolls:
            out.append(a)
            continue
        lo, hi = map(int, rolls[i].groups())
        out.append(f'SetGlobalRandom("DSRND","GLOBAL",1,{hi - lo + 1},-1)')
        if lo:
            out.append(f'IncrementGlobal("DSRND","GLOBAL",{lo})')
    return out


def blocks_baf(paths, guard, tail=(), header='', dlg_guard=False, head=(), arms=None, chain=(), orders=None, go_on=False,
               busy=None, idle_on=False, travel_joins=()):
    """Paths -> BAF text: one block per (merged) path; `guard` trigger lines first, `head` actions first,
    `tail` actions last; `arms` (ArmSets) moves shared trigger arms out of the paths.
    dlg_guard: a block that starts a dialog also waits for Player1 to be idle (scripts that run every
    tick would otherwise queue the dialog again before it opens; an open dialog freezes scripts), and for
    the end of an arena bout (DS's ARENA_BOUT holds the script that ran it: GPL 2 would start its next line
    at once; actions.arena_bout). 'attack': it waits for another attack handler's dialog instead (dialog_wait).
    busy: a line of `guard` that the paths of the dying pass do not wait for (units_baf).
    chain: writes of the resume point after which a block goes on to that step in the same pass, when it only sets
    variables and gives orders (units_baf: a dying creature gets no second pass). `orders`, a list, takes the orders of
    such a block and the block notes their place in it (units_baf writes them). go_on: every block ends in Continue().
    idle_on: so does a block with nothing to do (units_baf)."""
    if ATTACKED in guard:           # the paths of the dying pass have a guard of their own (death_paths)
        dying = [(f[1][1], acts) for f, acts in paths if f[0] == 'and' and f[1][0] == DIES]
        if dying:
            i = guard.index(ATTACKED)
            # first: AttackedBy may hold in the dying pass too, and a death spell leaves hit points (!HPLT)
            return blocks_baf(dying, [g for g in guard[:i] + DYING + guard[i + 1:] if g != busy], tail, header, dlg_guard, head, arms, chain, orders, go_on,
                              idle_on=idle_on) + \
                blocks_baf([(f, acts) for f, acts in paths if not (f[0] == 'and' and f[1][0] == DIES)], guard, tail,
                           '', dlg_guard, head, arms, chain, orders, go_on, idle_on=idle_on)
    out = [f'// {line}' for line in header.splitlines()]
    # side blocks (InitBuilder.run, side_body) end in Continue(): first, in walk order and never merged (a path's
    # Continue() blocks queue in program order, and the one non-Continue block of its path ends the tick). They
    # get no head, tail or shared arms: the path's last block has those, once per tick.
    blocks = []
    for f, acts in paths:
        if acts and acts[-1] == CONTINUE:
            try:
                blocks.append((C.to_triggers(f), acts, True))
            except C.Untranslatable as e:
                if C.simplify(f) != ('const', False):
                    out.append(f'// TODO path condition not expressible: {e}; block left out')
    paths = [(f, acts) for f, acts in paths if not (acts and acts[-1] == CONTINUE)]
    for f, acts in merge_paths(paths):
        # a merged block whose OR grows too big for CNF goes back to one block per path (the paths are
        # mutually exclusive, so this matches the same ticks; task ds1-translator-gaps). Not for a path that
        # only resets handler locals: it does nothing, and its block (no Continue) would match every tick and
        # starve the blocks below it (area_object_sight's well under D1RG29's TN2264 idle paths).
        real = [a for a in acts if not a.startswith('//')]
        parts = [] if all(_RESET.match(a) for a in real) else \
            [pf for pf, pa in paths if [a for a in pa if not a.startswith('//')] == real]
        for i, pf in enumerate([f] + (parts if len(parts) > 1 else [])):
            try:
                blocks.append((C.to_triggers(pf), acts, False))
            except C.Untranslatable as e:
                if i == 0 and len(parts) > 1:
                    continue
                if C.simplify(pf) != ('const', False):     # a never-true path just has no block
                    out.append(f'// TODO path condition not expressible: {e}; block left out')
                continue
            if i == 0:
                break
    hold = queue_holds(blocks, guard)
    lead, guard, first, last, close = idle_lead(blocks, guard, paths, dlg_guard) or ([], guard, None, [], [])
    out += lead
    for (cond, acts, side), held in zip(blocks, hold):
        g = list(guard)
        if dlg_guard and any('StartDialogOverride' in a for a in acts):
            g += [x for x in dialog_wait(dlg_guard) if x not in g]
        tests = g + (cond.split('\r\n') if cond else [])
        # A walk-in teleport can also leave a second attack ahead of the move.
        # Only repeat entry and variable tests, which clearing orders cannot change.
        if any(t.startswith('Entered(') for t in g) and any(a.startswith('ActionOverride(Player1,LeaveAreaLUA(') for a in acts) \
                and all(t.lstrip('!').startswith(('Entered(', 'Global(', 'GlobalLT(', 'GlobalGT(', 'OR(')) for t in tests):
            from translate import submaps
            out.append('\n' + submaps.clear_for_travel(tests).rstrip())
        out += ['', 'IF'] + ['  ' + x for x in tests]
        out += ['THEN', '  RESPONSE #100']
        acts = independent_rolls(C.script_shakes(list(acts)))
        if side:
            out += ['    ' + a for a in (first or ([HOLD] if held else [])) + attack_last(C.drop_idle_gathers(drop_dead_sets(list(acts))), True)]
        else:
            acts = last + attack_last(C.drop_idle_gathers(drop_dead_sets(list(head) + list(acts) + list(tail))))
            if dlg_guard == 'attack':
                acts = mark_dialog(acts)
            acts = arms.apply(acts) if arms else acts
            if any(a.startswith(c) for a in acts for c in chain) and not any(s for _, _, s in blocks) and \
                    all(a.startswith('//') or _INSTANT_SET.match(a) or _ORDER.match(a) for a in acts):
                given = [a for a in acts if _ORDER.match(a)]
                acts = [a for a in acts if not _ORDER.match(a)]
                if given:
                    if given not in orders[1]:
                        orders[1].append(given)
                    acts.append(f'SetGlobal("{orders[0]}","LOCALS",{orders[1].index(given) + 1})')
                acts.append(CONTINUE)
            elif travel_joins and any(a in travel_joins for a in acts) and all(
                    a.startswith('SetGlobal(') for a in acts):
                acts = acts + [CONTINUE]
            elif go_on and acts[-1:] != [CONTINUE]:
                acts = acts + [CONTINUE]
            elif acts and all(a.startswith('//') for a in acts):
                # only a note of what is not translated: it changes nothing, so it would match on every pass and hold off
                # everything below it (GPL 9@0x00cc, the grate of D2RG43 after a failed disarm)
                acts = acts + [CONTINUE]
            elif idle_on and all(a.startswith('//') or _RESET.match(a) for a in acts):
                # a handler that waits (its timer runs, the party is not there yet) holds off no later handler
                # A random exit (DS2 GPL 25) must still stop this handler. Each later branch rolls again.
                if idle_on != 'actor' or not any(t.lstrip('!').startswith('RandomNum') for t in tests):
                    acts = acts + [CONTINUE]
            out += ['    ' + a for a in acts]
        out += ['END']
    return '\n'.join(out + close) + '\n'


def walker_ids(ctx, ch, off):
    """The objects a move-box handler (GPL ch, off) and the routines it calls compare gname[6], who stepped in, with
    (`obj_special(0x26).72 ==/!= name(-N)`, COMPARE cases): the creatures that set off a box of gate WALKER_ANY to
    any effect of their own."""
    found, seen, todo = [], set(), [(ch, off, ())]

    def names(e):
        if isinstance(e, (list, tuple)):
            if len(e) == 2 and e[0] == 'bin':
                t = [C.unwrap(x) if isinstance(x, tuple) else x for x in e[1]]
                for l, op, r in zip(t, t[1:], t[2:]):
                    for x, y in ((l, r), (r, l)):
                        if op in ('==', '!=') and C._register_id(x) == 6 and y[0] == 'name':
                            found.append(y[1])
            for x in e:
                names(x)
        elif hasattr(e, 'args'):
            names(e.args)
    while todo:
        c, a, cmps = todo.pop()                        # cmps: per open COMPARE, is it on gname[6]?
        code = ctx.chunk(c)
        i = code.index(a)
        if (c, a, cmps) in seen or i is None:
            continue
        seen.add((c, a, cmps))
        ins = code.ins[i]; n = ins.name
        names(ins.args)
        nxt = cmps
        if n == 'COMPARE':
            nxt = cmps + (C._register_id(ins.args[0]) == 6,)
        elif n == 'CMPEND':
            nxt = cmps[:-1]
        elif n == 'IFCOMPARE':
            if cmps and cmps[-1] and C.unwrap(ins.args[0])[0] == 'name':
                found.append(C.unwrap(ins.args[0])[1])
            todo.append((c, gplir.addr_of(ins.args[1]), cmps))
        elif n in ('IF', 'WHILE', 'ELSE', 'WEND', 'JUMP', 'ORELSE'):
            todo.append((c, code.false_target(ins), cmps))   # a false IF goes on inside its ELSE
        elif n == 'CALL_LOCAL':
            todo.append((c, gplir.addr_of(ins.args[0]), ()))
        elif n == 'CALL_GLOBAL':
            t = C.static(ins.args[1], {}, c)
            if isinstance(t, int) and t in ctx.g.types.get('GPL ', {}):
                todo.append((t, C.call_entry(t, gplir.addr_of(ins.args[0])), ()))
        if n not in ('ELSE', 'WEND', 'JUMP', 'EXIT_GPL', 'FIGHT', 'LOCAL_RET', 'END_FUNCTION'):
            todo.append((c, a + ins.size, nxt))
    return sorted({o for o in found if o > 0})


def walker_latch(oid):
    """(variable, block) that notes creature `oid` stepping into a move box: one script pass handles one of the
    creatures that entered since the last, and a finished block clears every queued Entered. The headers `DS<n>
    enters` / `DS<n> steps in` mark the parts instances.walker_copies repeats for each copy of the creature."""
    var = f'MB{oid}'
    return var, (f'// {C.obj_script_name(oid)} enters\nIF\n  Entered("{C.obj_script_name(oid)}")\nTHEN\n  RESPONSE #100\n'
                 f'    SetGlobal("{var}","LOCALS",1)\n    Continue()\nEND\n')


def box_poly(area, scale, box):
    """Tile box (x, y, w, h) -> area pixel polygon (clamped to the crop like the exits)."""
    x0, y0, x1, y1 = area.crop
    bx, by, bw, bh = box
    cl = lambda v, a0, a1: min(max(v, a0), a1)
    ax, ay, bx1, by1 = cl(bx * 16, x0, x1), cl(by * 16, y0, y1), cl((bx + bw) * 16, x0, x1), cl((by + bh) * 16, y0, y1)
    # a box (partly) outside the crop clamps to a sliver: keep at least one cell inside the map
    if bx1 - ax < 16:
        ax = min(ax, x1 - 16); bx1 = ax + 16
    if by1 - ay < 16:
        ay = min(ay, y1 - 16); by1 = ay + 16
    return areaproj.of(area, scale).rect_to_poly(ax, ay, bx1, by1)


ALL_FACINGS = frozenset(range(8))
FACING_EDGE = 192        # pixels: a box this close to a map edge is walked into toward that edge


FACING_OVERRIDE = {
    # D2RG39's Old Digs passage (D2RG390B, ds2-rg39-passage-facing): a mid-map N/S strip whose handler fires for
    # every facing but south; the body is a yes/no prompt ("Go down?"), so north stands in
    (269, 0x0187): frozenset({0}),
}


def walk_in_facing(area, scale, polys, handler=None):
    """Move boxes test the walker's facing (DS2 field 32, DS1 95, 0-7 clockwise from north: core.F_FACING) to fire
    for one walking direction only. GemRB has no facing trigger, so the directions a party can walk into the box
    stand in: a strip wider than tall is crossed north or south, a taller one east or west, and one at a map
    edge only toward that edge (the Tyr west gate, GPL 137@0x0cd9 `> 4`). Diagonal walks count as the nearest
    of those. All of `polys` (one handler's boxes) together -> frozenset of directions (all 8 for a squarish
    box: a test the directions do not decide becomes a runtime IsRotation test, core.walker_facing_formula), or
    None (no box). `handler` (chunk, offset) in FACING_OVERRIDE wins over the shape.
    DS1 folds by shape only when one direction is left (a strip at a map edge). Its handlers ask for a direction with
    two tests (GPL 193@0x02e8 `facing > 6 || facing < 2`): with {0, 4} the shape decided the first (false) and left
    the second to run time, so a party walking in north-west (7) was lost."""
    if handler in FACING_OVERRIDE:
        return FACING_OVERRIDE[handler]
    W, H = areaproj.of(area, scale).size()
    dirs = set()
    for p in polys:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        l, t, r, b = min(xs), min(ys), max(xs), max(ys)
        if r - l >= 2 * (b - t):
            d = {0} if t < FACING_EDGE else {4} if b > H - FACING_EDGE else {0, 4}
        elif b - t >= 2 * (r - l):
            d = {6} if l < FACING_EDGE else {2} if r > W - FACING_EDGE else {2, 6}
        else:
            return ALL_FACINGS
        dirs |= d
    if C.GAME == 'ds1' and len(dirs) > 1:
        return ALL_FACINGS
    return frozenset(dirs) or None


def click_facing(area, polys):
    """DS2 USE/LOOK handlers can test the clicker's facing too (field 32; GPL 218@0x0a1d, the D2RG3E tapestry,
    exits unless it faces N/NE/NW). A click walks the clicker to the info point's use point (use_point), and it
    acts facing the object: the direction (0-7 clockwise from north) from each box's use point to the box's
    centre, all of `polys` together -> frozenset, or None (no box, or DS1, which has no facing field)."""
    if C.GAME != 'ds2' or not polys:
        return None
    dirs = set()
    for p in polys:
        ux, uy = use_point(area, p)
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        dx, dy = (min(xs) + max(xs)) / 2 - ux, (min(ys) + max(ys)) / 2 - uy
        if dx or dy:
            dirs.add(round(math.degrees(math.atan2(dx, -dy)) / 45) % 8)
    return frozenset(dirs) or None


def lead_blocks(oid, copies, guard):
    """Blocks above a handler: the copy of `oid` that is about to run it swaps names with the first one, so that the
    dialog it opens reaches it as "DS<oid>" (core.RENAMED_IN_DIALOG). The copies share script and CRE."""
    name = C.obj_script_name(oid)
    out = [f'// the copy of object {oid} that runs the handler below is "{name}" for its dialog']
    for k in range(2, copies + 1):
        mine = f'{name}_{k}'
        out += ['', 'IF'] + ['  ' + g for g in guard + [f'Name("{mine}",Myself)']] + [
            'THEN', '  RESPONSE #100', f'    SetScriptName("{name}","{mine}")', f'    SetScriptName(Myself,"{name}")',
            '    Continue()', 'END']
    return '\n'.join(out) + '\n'


def beside_party(units, oid):
    """The units the area script runs for a dead creature `oid` (dying_cut), with what they CLONE beside it made beside
    Player1. An action's name lookup passes over the dead, and CreateCreatureObjectOffset then counts from its sender:
    the area, so the newcomer stood in the map's corner (creature 2200, the look-alike DS174 of DS2's camp, GPL 162@0x0001). The party has
    just killed the creature, so it is near, and on the map the player sees."""
    at = re.compile(rf'^(CreateCreatureObjectOffset\("D1C\d{{5}}",)"DS{oid}"(?=,)')
    return [(uid, [(f, [at.sub(r'\1Player1', a) for a in acts]) for f, acts in paths]) for uid, paths in units]


def at_corpse(units, oid, pc, ctx):
    """The units the area script runs for a dead creature `oid` (dying_cut), with the items they lay or put on it laid at the
    corpse -> (units, used). `"DS<oid>"` finds one copy of an object placed more than once, dead or alive (item 2011 of the
    Ssurrans, GPL 88@0x0e2b), and what a corpse is given later never drops: GemRB empties its pack once, after the dying
    pass. So the dying pass notes where the creature lies (note_corpse), and the item helpers appear there. Read by DSExpr:
    CreateCreatureAtLocation takes a point's x for its y (SaveObjectLocation writes it the other way round)."""
    from translate import runtime as R
    make = re.compile(rf'CreateCreatureObjectOffset\("(D1I\d{{5}})","DS{oid}",\[0\.0\]\)')
    give = re.compile(rf'GiveItemCreate\("DI(\d{{5}})","DS{oid}",0,0,0\)')
    used = False

    def lay(a):
        nonlocal used
        if m := make.fullmatch(a):
            cre = m[1]
        elif m := give.fullmatch(a):
            cre = C.roll_name(int(m[1]), 1)
        else:
            return [a]
        used = True
        return R._call([], f'g({corpse_var(pc)})|CreateCreatureImpassableAllowOverlap("{cre}",[@],0)', ctx)
    units = [(uid, [(f, [x for a in acts for x in lay(a)]) for f, acts in paths]) for uid, paths in units]
    return units, used


def corpse_var(pc):
    """Where the creature lies whose rest the units of `pc` (dying_pc) are."""
    return f'{pc}L'


def note_corpse(text, pc):
    """A creature's handler blocks `text`: wherever its dying pass leaves the rest to the area script, it notes its place first."""
    return re.sub(rf'^( *)(?=SetGlobal\("{pc}","GLOBAL",[1-9])',
                  rf'\1SaveObjectLocation("GLOBAL{corpse_var(pc)}","",Myself)\n\1', text, flags=re.M)


def handover_baf(h, oid):
    """AttackedBy holds from the swing on, the damage lands some ticks later: the killing blow may have started
    the handler while its target still lived, and the start of the dying pass then finds what that wrote (GPL 173's
    gflag[265], the alarm is raised) and does nothing. In its dying pass the creature hands a living resume point
    to its dying twin, which the area script runs. With another copy alive it does not: that one goes on with it
    (PA is one global, and the point may be its own)."""
    twins = sorted((live, uid) for uid, live in h.dying_units.items() if live)
    if not twins:
        return ''
    last = ''
    if oid in C.MULTI_COPY:
        count = h.ctx.alive_mirror(oid)
        last = f'  !GlobalGT("{count}","MYAREA",1)\n'     # still counts this one (core.others_formula)
    return f'\n// it dies before the rest of its handler ran: the area script goes on ({h.dying_pc})\n' + ''.join(
        f'IF\n  Die()\n  Global("{h.pc}","{h.scope}",{live})\n{last}THEN\n  RESPONSE #100\n'
        f'    SetGlobal("{h.dying_pc}","GLOBAL",{uid})\n    SetGlobal("{h.pc}","{h.scope}",0)\nEND\n\n'
        for live, uid in twins)


def forget_block(clears, guard, pc):
    """The block above an init that forgets the region's latched move triggers (movelatch.clears). Not the first
    actions of its paths: a side block (Continue) of the init that registers such a trigger runs before them, and
    the clear would undo it (MAS 57@0x03e6, D2RG39's way down)."""
    if not clears:
        return ''
    return '\n'.join(['// the move triggers that handlers registered are gone', 'IF', *(f'  {g}' for g in guard),
                      f'  Global("{pc}","GLOBAL",0)', 'THEN', '  RESPONSE #100', *(f'    {c}' for c in clears),
                      '    Continue()', 'END', '', ''])


def units_baf(units, pc, start_guard, header='', start_tail=(), resume_guard=(), dlg_guard=False, start_head=(),
              arm_sets=False, arm_out=None, fights=False, handover='', counting=(), idle_on=False):
    """Units -> BAF: unit 0 under `start_guard` while PC = 0 (its paths also get `start_head` / `start_tail`),
    unit n while PC = n (+ `resume_guard`; the units `counting` don't wait for ActionListEmpty: InitBuilder.counting). `arm_sets`: shared trigger arms (ArmSets), blocks first; with
    `arm_out` (a list) the arm blocks are appended to it instead (the caller puts them at the script's top).
    `fights`: an ATTACK handler. Its creature fights back, and an Attack holds its queue until the fight is over: a
    later step that waited for an empty one (ActionListEmpty) stood there for good and kept the handler shut, for
    every copy (the oasis guards of DS1 GPL 92: no speech and no xp for the last one). A step whose actions all end
    in their tick does not wait, and runs in the same pass when the step before it only set variables or gave orders.
    Those orders come last, in blocks of their own: they go to every copy, the creature itself too, and an ActionOverride
    clears its target's queue (GameScript.cpp HandleActionOverride), with the write that ends the handler; nor does
    GemRB run the script of a creature that carries one out.
    The killing blow (death_paths) starts unit 0 also while PC is not 0: an earlier hit's units run on for some ticks
    (or another copy's do: PC is one global), and the dying creature has this one pass. `handover` (handover_baf)
    follows unit 0: a pass that starts the handler does not go on with an older one.
    `idle_on`: the area or actor host of a no-orders handler. Its guard is a state that lasts, so a path with nothing to do
    (guard 1378's talk while the party is not near him) matches on every pass. In Dark Sun the handlers do not wait for
    each other: that block ends in Continue(), or every handler below it would stand still until the wait is over."""
    arms = ArmSets(f'{pc}_ARM', pc) if arm_sets else None
    idle = f'Global("{pc}","GLOBAL",0)'
    guard_start = list(start_guard) + [idle]
    busy = idle if len(units) > 1 else None

    def held(paths):
        """An attack unit with both side blocks and a dialog waits as a whole: its Continue() blocks would run
        again on every tick the dialog's block waits."""
        return dialog_wait(dlg_guard) if dlg_guard == 'attack' and any(a[-1:] == [CONTINUE] for _, a in paths) \
            and any('StartDialogOverride' in x for _, a in paths for x in a) else []

    def quick(paths):
        return fights and all(a.startswith('//') or a.split('(')[0] in FIGHT_TICK for _, acts in paths for a in acts)
    chain = tuple(f'SetGlobal("{pc}","GLOBAL",{uid})' for uid, paths in units if uid and quick(paths))
    orders = (f'{pc}_ORD', [])

    def start(paths):
        """Unit 0, its shared local resets (shared_resets) first in one entry block. Only the blocks that end the
        tick count: a Continue() block (side, prefix) runs only together with one of them, which it precedes."""
        last = [p for p in paths if p[1][-1:] != [CONTINUE]]
        guard0 = guard_start + held(paths)
        resets, cond = shared_resets(last, len(guard0), dlg_guard)
        attack = ATTACKED in guard0
        split = death_paths if attack else list
        if not resets or attack and C.ATTACKED_BY_PC in [x.strip() for x in cond]:
            return blocks_baf(split(paths), guard0, start_tail, header, dlg_guard, start_head, arms, chain, orders,
                              busy=busy, idle_on=idle_on)
        drop = set(resets)
        paths = [(f, acts) if acts[-1:] == [CONTINUE] else (f, [a for a in acts[:n] if a not in drop] + acts[n:])
                 for f, acts in paths
                 for n in [next((i for i, a in enumerate(acts) if not _RESET.match(a)), len(acts))]]
        g = guard0 + cond
        if attack and any(DEAD in _lit_set(C.simplify(f)) for f, _acts in last):
            i = g.index(ATTACKED)
            g[i:i + 1] = ['OR(2)', '  ' + ATTACKED, '  Die()']
            if busy:
                i = g.index(busy)
                g[i:i + 1] = ['OR(2)', '  ' + busy, '  Die()']
        entry = [f'// {line}' for line in header.splitlines()]
        entry += ['', '// GPL local resets shared by the blocks below (bafbuild shared_resets)', 'IF']
        entry += ['  ' + x for x in g] + ['THEN', '  RESPONSE #100'] + ['    ' + a for a in resets]
        entry += ['    Continue()', 'END', '']
        return '\n'.join(entry) + blocks_baf(split(paths), guard0, start_tail, '', dlg_guard, start_head, arms, chain, orders,
                                              busy=busy, idle_on=idle_on)

    def resume(paths):
        return [g for g in resume_guard if not (quick(paths) and g == IDLE)]
    # Kovar's stair (DS2 GPL 15@0446) spends passes under black resetting flags
    # and setting the next PC. Follow forward cuts on the way to a transfer only
    # for instant assignments. Keep loops, fresh-value barriers and orders separate.
    travel_joins = {}
    if pc == 'PD2RG4301':
        onward = set()
        for uid, paths in reversed(units):
            travel_joins[uid] = onward.copy()
            if any('LeaveAreaLUA(' in act or act in onward for _, acts in paths for act in acts):
                for why in ('join', 'branch budget'):
                    onward.add(f'SetGlobal("{pc}","GLOBAL",{uid})  // resume: {why}')

    out = [start(paths) + handover
           if uid == 0 else
           blocks_baf(paths, [f'Global("{pc}","GLOBAL",{uid})'] + [g for g in resume(paths) if uid not in counting or g != IDLE] + held(paths), (),
                      f'resume point {uid} of {pc}{C.OBJECT_PASS if uid in counting else ""}', dlg_guard, arms=arms, chain=chain, orders=orders, go_on=bool(quick(paths)),
                      idle_on=idle_on, travel_joins=travel_joins.get(uid, ()))
           for uid, paths in units]
    for k, given in enumerate(orders[1], 1):
        out.append('\n'.join(['IF', f'  Global("{orders[0]}","LOCALS",{k})', 'THEN', '  RESPONSE #100',
                              f'    SetGlobal("{orders[0]}","LOCALS",0)', *('    ' + a for a in given), 'END', '']))
    if fights and chain and not arms and all(quick(paths) for uid, paths in units if uid):
        # no step of it waits, so its resume point is each copy's own: a copy that dies between two steps would keep
        # the others out of the handler for good (the oasis guards of DS1: the last one's death then goes unnoticed)
        out = [t.replace(f'"{pc}","GLOBAL"', f'"{pc}","LOCALS"') for t in out]
    if not arms:
        return '\n'.join(out)
    # Deferred trigger registrations belong to the same area as the no-orders step that set them.
    blocks, text = arms.split('\n'.join(out), ['  ' + g for g in resume_guard] if idle_on else ())
    if arm_out is None:
        return blocks + text
    if blocks:
        arm_out.append(blocks)
    return text


# DS1's villagers 116 (GPL 206): the first that has a free moment (gflag[311] = 0) takes the scene, and all its triggers
# hang on that one (gname[6]). The port's triggers and resume points are one for all copies.
ONE_COPY = {116: 'GF311'}
_LATER = re.compile(r'  Global\("(?:TL116","GLOBAL",3|TN116","GLOBAL",1|(?:PL116_[15]|PN116_1)","GLOBAL",[1-9]\d*)\)')


def one_copy(oid, text):
    """The DS<oid> script `text` with the blocks of a scene that one copy plays kept to that copy: DSONE in its LOCALS,
    set where it takes the scene, gone once the scene is free again and none of its resume points is due. Without it the
    villager at the chest looked for it through the eyes of another one at the far end of the map."""
    flag = ONE_COPY.get(oid) if C.GAME == 'ds1' else None
    if flag is None:
        return text
    due = sorted(set(re.findall(r'"(P[LN]116_\d+)","GLOBAL",[1-9]', text)))
    mine, take = 'Global("DSONE","LOCALS",1)', f'    SetGlobal("{flag}","GLOBAL",1)'
    out = ['// the copy that plays the scene (bafbuild.one_copy)', 'IF', f'  {mine}', f'  Global("{flag}","GLOBAL",0)',
           *(f'  Global("{v}","GLOBAL",0)' for v in due), 'THEN', '  RESPONSE #100', '    SetGlobal("DSONE","LOCALS",0)',
           '    Continue()', 'END', '']
    for line in text.split('\n'):
        out.append(line)
        if _LATER.fullmatch(line):
            out.append(f'  {mine}')
        elif line == take:
            out.append('    SetGlobal("DSONE","LOCALS",1)')
    return '\n'.join(out)


def _write(bdir, name, text):
    with open(os.path.join(bdir, name + '.baf'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


# Sight handlers that send their creature somewhere and leave the rest to its no-orders handler, but do not clear
# themselves: (game, object, chunk, address). While the creature has the party in sight the first would run on every pass and
# the second never. GPL 265@0x0380: umber hulk 405 walks to its hole and digs there (task ds2-placed-hostiles-with-sight-scene)
WALKS_THEN_IDLE = {('ds2', 405, 265, 0x0380)}
# Sight handlers whose talk sends its speaker off (walk_blocks) and leaves the sight trigger set: (game, object, chunk,
# address). DSUN.EXE (creature_check_los) runs such a handler again on every map update while the party is in sight, but the
# walk order stays, so the speaker is a step further each time and soon out of range. Here the handler's next response stops
# the walk, and it came before the first step: the talk began again for ever. So the handler waits WALK_SECS after the walk
# began. GPL 261@0x0001: the leader of the beasthead giants takes the party's surrender
# (task ds2-sight-talk-restarts-after-yield)
# Fayina's repeat ("Don't talk to me!", GPL 138@0x00dc) gives no new order.
RESUMES_AFTER_TALK = {('ds2', 59, 138, 0x0001)}
WALKS_BETWEEN_TALKS = {('ds2', 195, 261, 0x0001)} | RESUMES_AFTER_TALK
WALK_TIMER, WALK_SECS = 'DSWALKS', 2          # LOCALS of the speaker; he walks a DS cell (48 px) in 1.5 s


# object-trigger dispatch: (letter, kind) -> (guard lines for an actor host, for an area host or None)
def dispatch_guard(letter, kind, rng, host, armed_hostile=False, geom=areaproj.SHARED):
    if letter == 'N':                         # no orders: the creature is idle (an area runs blocks only when idle)
        return ['ActionListEmpty()'] if host == 'actor' else []
    if host not in ('actor', 'sensor'):
        return None
    if letter == 'L':                         # range in DS cells (16 px) -> search-map units (16 px of the 3x map)
        r = geom.range_units() * max(rng or 0, 0)
        # DS runs sight scripts from the map update outside a fight only (they re-run while the sight
        # holds, and the handlers that start one -- HUNT, FIGHT -- just exit): not in combat, not hostile
        calm = ['CombatCounter(0)', '!Allegiance(Myself,ENEMY)']
        if kind == 'CREATE_INLOS_TRIGGER':
            if armed_hostile:
                # registered on a creature its script had already made hostile (hostilesight.armed_hostile): the
                # scene before the fight. Its foes attack as soon as they see the party, so no calm to wait for;
                # it runs once, so it cannot restart in the fight (Wyrmias, task teaquetzl-wyrmias-scene)
                calm = []
            return calm + ['See(Player1)', f'Range(Player1,{r})']
        # NOTINLOS: out of sight, but on this map. DS runs sight scripts on the party's map only; GemRB keeps
        # running the old area while a party member is still in it, so a PC that just travelled away "left
        # the sight" there and D1RG08's prisoners (DS95) opened their "the magera moving off" dialog in
        # D1RG2D, which then never ended (task d1rg08-rope-spot-dialog-stuck)
        return calm + ['InMyArea(Player1)', 'OR(2)', '!See(Player1)', f'!Range(Player1,{r})']
    if letter == 'A':
        return [ATTACKED]
    return None                               # LOOK / USE / USEWITH / PICKUP: no GemRB event mapped yet


OWN_WALK = re.compile(r'    MoveToPoint(?:NoInterrupt)?\(\[\d+\.\d+\]\)$')
COUNT_UP = re.compile(r'    IncrementGlobal\("(\w+)","GLOBAL",1\)$')


def count_before_walk(text):
    """The copies of an object that take turns on a counter their handler tests (GPL 200@0x091b: 51's four become 254, 135,
    254, and the last stays): GOXY is an order and the count behind it goes up at once, but MoveToPoint holds the rest of
    the list until its walker is there, and by then all four had read the old count. So the count goes before the walk."""
    out, test, walk = [], set(), None
    for ln in text.split('\n'):
        if ln == 'IF':
            test, walk = set(), None
        elif walk is None and (m := re.match(r'  !?Global\("(\w+)","GLOBAL",\d+\)$', ln)):
            test.add(m[1])
        elif walk is None and OWN_WALK.match(ln):
            walk = len(out)
        elif walk is not None and (m := COUNT_UP.match(ln)) and m[1] in test:
            out.insert(walk, ln)
            walk += 1
            continue
        out.append(ln)
    return '\n'.join(out)


def slave_hunt(text, count):
    """GPL 216@147f hunts with the current 129s. A guide still has its placement name.
    Test each target in the attack pass, before queuing either hostility or Attack."""
    from actors import instance_name
    start, actions = text.split('  RESPONSE #100\n')
    header, triggers = start.split('\nIF\n')
    blocks = [header]
    for k in range(1, count + 1):
        target = instance_name(129, k)
        check = f'  CheckStat("{target}",129,{objid.STAT})\n'
        blocks.append('\nIF\n' + triggers.replace('THEN\n', check + 'THEN\n') +
                      '  RESPONSE #100\n'
                      f'    ChangeEnemyAlly("{target}",255) // current copy\n'
                      f'    ActionOverride("{target}",Attack(Player1)) // current copy\n'
                      '    Continue()\nEND\n')
    # Consume the event even when the running actor is the last 129.
    order, = (line for line in actions.splitlines() if 'SetGlobal("OR129"' in line)
    return ''.join(blocks) + '\nIF\n' + triggers + '  RESPONSE #100\n' + order + '\nEND\n\n'


def own_hunt_block(oid):
    """HUNT of an object with a scene before the fight (hostilesight.armed_hostile): it goes after the party by its own
    script. GemRB runs no script of an actor whose current action came by ActionOverride, so its sight block would
    not be tested until the party lay dead. The HUNT may come in the same response as the registration, in an earlier
    one or in an earlier dialog answer: actions.map_action leaves those in ctx.own_hunts to this block."""
    return (f'// HUNT of object {oid}\n'
            f'IF\n  Global("{C.order_var(oid)}","GLOBAL",{C.ORDER_KIND["HUNT"]})\n  Allegiance(Myself,ENEMY)\n'
            f'  ActionListEmpty()\n  !StateCheck(Player1,2080)\nTHEN\n  RESPONSE #100\n    Attack(Player1)\nEND\n')


def loop_hunt(oid, bl):
    """[(order, text)] for the blocks `bl` of object oid's script: own_hunt_block, after its sight handlers, when an
    object loop in them (core.OBJECT_PASS) may give the object itself the HUNT (actions.map_action leaves it to its
    own script there) and no scene before a fight has added the block."""
    text = ''.join(t for _o, t in bl)
    if C.OBJECT_PASS not in text or C.order_set(oid, 'HUNT') not in text or f'// HUNT of object {oid}\n' in text:
        return []
    return [(DISPATCH_ORDER.index('L') + 0.5, own_hunt_block(oid))]


DISPATCH_ORDER = 'APLN'                        # first true block wins: events, then sight, then idle

# DS2 event pseudo-objects: OBJEX records placed in no region but the test region 0xFF, whose USE handlers DS2
# runs on a game event (ds2-unplaced-use-triggers). 2975 "Olive Branch": the fight is over (registered just
# before FIGHT: GPL 324@0x08cc, GPL 272@0x0132, GPL 58@0x0379). 2976 "Tombstone": a creature died, gname[6]
# (obj_special(0x26)) the dead one (GPL 123@0x02a9 drops its loot at GETXY(gname[6]); GPL 272@0x0025).
DS2_FIGHT_OVER, DS2_DEATH = 2975, 2976
def fight_seen(rid):
    """1 = a fight ran in region `rid` while a fight-over handler was registered. One per region, so a latch
    left by fleeing a fight cannot fire another region's fight-over handler on arrival."""
    return f'DSFIGHT{rid:02X}'


def fight_over_blocks(tv, rid):
    """Area blocks around the fight-over handlers (trigger variable `tv`) of region `rid`: a latch at the top
    that notes the fight (Continue(), so it holds nothing off), and a reset at the bottom for a fight that ended
    while no handler of this area was armed."""
    seen = fight_seen(rid)
    latch = (f'// DS2 fight-over (object {DS2_FIGHT_OVER}): a fight runs while a handler is registered\n'
             f'IF\n  GlobalGT("{tv}","GLOBAL",0)\n  CombatCounterGT(0)\n  Global("{seen}","GLOBAL",0)\n'
             f'THEN\n  RESPONSE #100\n    SetGlobal("{seen}","GLOBAL",1)\n    Continue()\nEND\n')
    reset = (f'// DS2 fight-over: the fight ended and no handler here took it\n'
             f'IF\n  CombatCounter(0)\n  Global("{seen}","GLOBAL",1)\n'
             f'THEN\n  RESPONSE #100\n    SetGlobal("{seen}","GLOBAL",0)\nEND\n')
    return latch, reset


# DS2 no-orders handlers of an unseen object, registered just before FIGHT to run once it is over: the arena of the
# mind flayers (region 3A) checks the round there and starts the next one (GPL 94@0x0e7f). An area is idle in a
# fight too, so without a wait every round came on top of the one before.
AFTER_FIGHT = {(94, 0x0fdf)}

# No-orders handlers that run in the area script of every region that registers them, not only the first (second_hosts):
# {game: {(object, chunk, offset)}}. DS1's object 1357 is the clock of the castle alarm: MAS 28 (region 1C) and MAS 29
# (1D) both register GPL 10@0x012d, which brings Tara where the party is. Both area scripts can be running (GemRB keeps
# an area going while any party member is in it), so its blocks run only where Player1 is. While the clock runs there is nothing
# to do: such a path gets no block, which without a Continue() would hold back the rest of the script for two minutes.
REGION_CLOCKS = {'ds1': {(1357, 10, 0x012d)}}


def after_fight_latch(tv, i):
    """(latch variable, area block): notes a fight while handler `i` of trigger variable `tv` is registered."""
    seen = f'DSFIGHT{tv}'
    return seen, (f'// {tv} = {i} runs when the fight that follows its registration is over\n'
                  f'IF\n  Global("{tv}","GLOBAL",{i})\n  InMyArea(Player1)\n  CombatCounterGT(0)\n  Global("{seen}","GLOBAL",0)\n'
                  f'THEN\n  RESPONSE #100\n    SetGlobal("{seen}","GLOBAL",1)\n    Continue()\nEND\n')


def iu_var(oid):
    """Item `oid` was used from the inventory: an area variable (MYAREA) that the item's [Use] button sets
    (GUIINV.py) and that a USE handler of the item in this area's script takes (gap-area-object-triggers)."""
    return f'IU{oid}'


def item_use_reset(oid):
    """Area block after the handlers: an inventory use of item `oid` that no registered handler took does
    nothing (DS: no message), and must not fire a handler that this area registers later."""
    v = iu_var(oid)
    return (f'// inventory use of item {oid} that no handler here took\n'
            f'IF\n  Global("{v}","MYAREA",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("{v}","MYAREA",0)\nEND\n')


ITEM_USE_LABEL = '@USE@'           # itemdial.2da's button label; Stage B (compile_game) puts the "Use" strref in


def write_item_uses(ctx, bin_override):
    """itemdial.2da: an item with a USE handler gets a [Use] button in its info window (GemRB's
    InventoryCommon.DisplayItem shows the DIALOG column's button labelled by STRREF). The DIALOG value is the
    IU<oid> variable name, which GUIINV.py's DialogItemWindow sets instead of starting a dialog."""
    uses = sorted(getattr(ctx, 'item_uses', ()))
    path = os.path.join(bin_override, 'itemdial.2da')
    if not uses:
        if os.path.exists(path):
            os.remove(path)
        return 0
    rows = ['2DA V1.0', '*', ' ' * 10 + 'STRREF     DIALOG']
    rows += [f'{C.item_res(o):<10}{ITEM_USE_LABEL:<11}{iu_var(o)}' for o in uses]
    os.makedirs(bin_override, exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(rows) + '\n')
    return len(uses)


def death_sync_block(tv, i, dead, dh):
    """While death handler `i` (trigger variable `tv`) is not registered, its handled-deaths count `dh` follows
    the deaths `dead` (SPRITE_IS_DEAD<name>), so a death before the registration (or while another handler
    was registered) does not fire it later. One death per pass; Continue(), so it holds nothing off."""
    return (f'// DS2 death handler {i + 1} not registered: deaths so far are not its own\n'
            f'IF\n  !Global("{tv}","GLOBAL",{i + 1})\n  GlobalsGT("{dead}","{dh}")\n'
            f'THEN\n  RESPONSE #100\n    IncrementGlobal("{dh}","GLOBAL",1)\n    Continue()\nEND\n')


def death_names(area, oid):
    """The script names whose deaths are deaths of object `oid` in `area`: DS<oid>, which creatures made by scripts bear
    too (instances.forward_copy_deaths adds the renamed ones to it), and those of its further placed copies (DS<oid>_2)."""
    name = C.obj_script_name(oid)
    return list(dict.fromkeys([name] + [act.get('script_name') or name for act in area.actors if act.get('oid') == oid]))


def death_compared(chunk, off):
    """Objects a death handler at `off` compares obj_special(0x26) (the dead creature) with, up to its first
    EXIT_GPL: COMPARE(obj_special(0x26).id) arms and `obj_special(0x26).id == name(-n)` tests. After
    SET_OTHER(gname[6]) the dead one is obj_special(0x2c) too (DS2 GPL 5@0x01b7)."""
    dead = [('special', 0x26)]

    def is_dead(e):
        return e[0] == 'field' and e[1] in dead and C.fpath(e) == C.F_ID

    def names(e, out):
        if isinstance(e, tuple):
            if e and e[0] == 'bin':
                t = e[1]
                for k in range(1, len(t), 2):
                    if t[k] == '==':
                        l, r = C.unwrap(t[k - 1]), C.unwrap(t[k + 1])
                        for x, y in ((l, r), (r, l)):
                            if is_dead(x) and y[0] == 'name':
                                out.append(y[1])
            for x in e:
                names(x, out)
        return out
    out, cmp_dead, k, depth = [], [], chunk.index(off), 0
    for ins in chunk.ins[k:] if k is not None else []:
        if ins.name == 'EXIT_GPL' and depth == 0:     # an early EXIT_GPL inside an IF (GPL 325@0x0cc4) or a
            break                                      # COMPARE arm goes on to the later arms
        depth += {'IF': 1, 'ENDIF': -1, 'COMPARE': 1, 'CMPEND': -1}.get(ins.name, 0)
        if ins.name == 'SET_OTHER' and C.GAME == 'ds2':
            dead[1:] = [('special', 0x2C)] if C.unwrap(ins.args[0]) == ('var', 'gname', 6) else []
        if ins.name == 'COMPARE':
            cmp_dead.append(is_dead(C.unwrap(ins.args[0])))
        elif ins.name == 'CMPEND' and cmp_dead:
            cmp_dead.pop()
        elif ins.name == 'IFCOMPARE' and cmp_dead and cmp_dead[-1] and ins.args[0][0] == 'name':
            out.append(ins.args[0][1])
        for a in ins.args:
            names(a, out)
    return list(dict.fromkeys(n for n in out if n > 0))


def pk_var(oid):
    """PICKUP pending: 1 = the party just took object `oid` (set by the detector blocks, cleared by the handler)."""
    return f'PK{oid}'


def pickup_detectors(a, oid, made=False, swap=None):
    """Blocks that set PK<oid> = 1 when the party picks the item up. Placed items lie in ground piles
    PK<oid>_<k> (rgn2area.add_piles): each pile that loses the item fires once (Contains). An item that is
    not on this map (a script gives or drops it) fires when the party first has it (PH<oid> holds that state).
    `made`: a script also CLONEs the item (ctx.templates), so a copy can lie in a pile GemRB makes at runtime
    (D1I helper, actors.write_item_drops), which has no PK name: beside its ARE piles the item then also fires
    when the party's count of it rises (PH<oid> = the last count, up to len(piles) + 2; DS1 temple 1254, GPL
    122@0x02be puts a stolen item back on the altar). A pile pickup fires both detectors; that is one pickup,
    since only the first true block runs per pass and the detectors come before the handler.
    A pickup while no PICKUP handler is registered (T P<oid> = 0) is dropped. None: no converted item.
    `swap`: the item a TRANSFORM makes of this one (actions.item_swap), one of them, in the pack it lies in."""
    res = C.item_res(oid)
    if res is None:
        return None
    pk, tp = pk_var(oid), A.trig_var('P', oid)
    piles = [c['name'] for c in getattr(a, 'containers', []) if c['name'].startswith(f'PK{oid}_')]
    blk = lambda cond, acts: ('IF\n' + ''.join(f'  {x}\n' for x in cond) + 'THEN\n  RESPONSE #100\n'
                              + ''.join(f'    {x}\n' for x in acts) + 'END\n')
    out = [f'// PICKUP of object {oid} ({res}): '
           + (f'{len(piles)} ground pile(s)' if piles else 'not on this map: the party gaining it') + '\n']
    if swap is not None:
        out.append(f'// ... and TRANSFORM into object {swap} (actions.item_swap): in the pack that holds it\n')
        for n in range(1, 5):
            out.append(blk([f'Global("{A.swap_var(oid)}","GLOBAL",1)', f'HasItem("{res}",Player{n})'],
                           [f'SetGlobal("{A.swap_var(oid)}","GLOBAL",0)', f'ActionOverride(Player{n},DestroyItem("{res}"))',
                            f'GiveItemCreate("{C.item_res(swap)}",Player{n},0,0,0)']))
    for p in piles:
        out.append(blk([f'!Contains("{res}","{p}")', f'Global("{p}","GLOBAL",0)'],
                       [f'SetGlobal("{p}","GLOBAL",1)', f'SetGlobal("{pk}","GLOBAL",1)']))
    if not piles:
        ph = f'PH{oid}'
        out.append(blk([f'PartyHasItem("{res}")', f'Global("{ph}","GLOBAL",0)'],
                       [f'SetGlobal("{ph}","GLOBAL",1)', f'SetGlobal("{pk}","GLOBAL",1)']))
        out.append(blk([f'!PartyHasItem("{res}")', f'Global("{ph}","GLOBAL",1)'], [f'SetGlobal("{ph}","GLOBAL",0)']))
    elif made:
        ph, top = f'PH{oid}', len(piles) + 2
        out.append(f'// ... and copies a script drops at runtime: the party count of {res} rising (PH{oid} = last count)\n')
        for n in range(top):
            out.append(blk([f'NumItemsPartyGT("{res}",{n})', f'Global("{ph}","GLOBAL",{n})'],
                           [f'SetGlobal("{ph}","GLOBAL",{n + 1})', f'SetGlobal("{pk}","GLOBAL",1)']))
        for n in range(1, top + 1):
            out.append(blk([f'NumItemsPartyLT("{res}",{n})', f'Global("{ph}","GLOBAL",{n})'],
                           [f'SetGlobal("{ph}","GLOBAL",{n - 1})']))
    out.append(blk([f'Global("{pk}","GLOBAL",1)', f'Global("{tp}","GLOBAL",0)'], [f'SetGlobal("{pk}","GLOBAL",0)']))
    return '\n'.join(out)
CLICK_ORDER = 'UK'                             # clickable objects: USE first, LOOK if no USE handler is set
# who gname[6] is in a handler of each kind (core.actor_formula)
ACTOR_KIND = {'N': 'owner', 'L': 'owner', 'A': 'attacker', 'U': 'pc', 'K': 'pc', 'W': 'pc', 'P': 'pc'}
OBJECT_TRIGGERS = 'UKAP'                      # USE, LOOK, ATTACK, PICKUP: the EXE's object match (gname[8] = target)
INFO_USEPOINT = 0x400                          # ARE info-point flag (_TRAP_USEPOINT; gemrb.ini HasNoNPCFlag=1)
CLICK_ARRIVE = ('WalkedToTrigger([ANYONE])', 'ObjectActionListEmpty(LastTrigger)', 'Range(LastTrigger,5)')


def click_guard(letter, oid, usewith=False, uid=None):
    """USE / LOOK on an object that is no actor: an info point over its sprite, run on arrival after a click
    (TRAP_USEPOINT -> TriggerWalkTo -> WalkedToTrigger). GemRB has one click, DS had separate commands: the
    click uses the object if it has a USE handler, else looks at it. usewith: the object also takes items
    (USEWITH); both its item dialog's [Use/Look] reply and a no-item arrival set UW<oid> = -1.
    uid: what UW<..> is named after (placed_id), default oid."""
    g = [f'Global("{uw_var(uid or oid)}","GLOBAL",-1)'] + here(oid, uid) if usewith else list(CLICK_ARRIVE)
    if letter == 'K':
        g.append(f'Global("{A.trig_var("U", oid)}","GLOBAL",0)')
    return g


HERE = 'DSHERE'                                 # LOCALS of an info point (placed_id): the last item click was on it


def here(oid, uid):
    """Triggers: this placement of `oid` is the one clicked. UW<..> is one global for all its placements, and the
    first info point to run would take the use (the outlets 5860). Only for placed_id hosts."""
    return [f'Global("{HERE}","LOCALS",1)'] if uid not in (None, oid) else []


def here_set(oid, uid, v):
    return [f'SetGlobal("{HERE}","LOCALS",{v})'] if uid not in (None, oid) else []


def here_clear(uid):
    """Info-point block (last): the item dialog closed without a use ([Leave]), so the click is over."""
    return '\n'.join(['// the item dialog closed without a use', '', 'IF', f'  Global("{HERE}","LOCALS",1)',
                      f'  Global("{uw_var(uid)}","GLOBAL",0)', '  ObjectActionListEmpty(Player1)', 'THEN',
                      '  RESPONSE #100', f'    SetGlobal("{HERE}","LOCALS",0)', 'END', ''])


def click_usewith_fallback(oid, uid=None):
    """Info-point block (order -2.5, after usewith_entry): when clicked without a matching item, route arrival
    to the normal USE/LOOK handler via UW<oid> = -1."""
    lines = [f'// Click arrival on object {oid} without a USEWITH item -> run normal USE/LOOK', '',
             'IF'] + [f'  {c}' for c in CLICK_ARRIVE] + [
             '  ObjectActionListEmpty(Player1)', '  OR(2)',
             f'    !Global("{A.trig_var("U", oid)}","GLOBAL",0)',
             f'    !Global("{A.trig_var("K", oid)}","GLOBAL",0)',
             'THEN', '  RESPONSE #100'] + [f'    {x}' for x in here_set(oid, uid, 1)] + [
             f'    SetGlobal("{uw_var(uid or oid)}","GLOBAL",-1)', 'END', '']
    return '\n'.join(lines)


DOOR_HIDDEN = 0x2000                           # ARE door flag: never hit-tested (scenery doors, cell doors)


def door_leaf_hosts(ctx, clicks):
    """{(rid, oid): (ARE door dict, host leaf oid)} for clickable objects that are leaves of a visible ARE door and lie under it.
    GemRB gives a click over a door to the door and never looks for an info point beneath it (GameControl
    "ignore infopoints and containers beneath doors"), so such a leaf's USE/LOOK handler runs from the door's
    own script instead. A door has one script: the lowest leaf with a handler hosts it; in DS1
    both leaves of each such door run the same GPL handler (GPL 51@0x0001 for 2081/2082, 47@0x06dc for
    2121/2122)."""
    out = {}
    for rid, oid in clicks:
        ref = ctx.door(oid)
        a = ctx.areas.get(rid)
        if ref is None or a is None or ref.region != rid:
            continue
        door = next((d for d in a.doors if d['name'] == ref.name), None)
        boxes = object_boxes(a, ctx.scale, oid)
        if door is None or door.get('flags', 0) & DOOR_HIDDEN or not boxes:
            continue
        x0, y0 = (min(p[i] for p in door['open'] + door['closed']) for i in (0, 1))
        x1, y1 = (max(p[i] for p in door['open'] + door['closed']) for i in (0, 1))
        cen = [(sum(p[0] for p in b) / len(b), sum(p[1] for p in b) / len(b)) for b in boxes]
        if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in cen):
            out[(rid, oid)] = door
    host = {}
    for (rid, oid), door in out.items():
        host[id(door)] = min(oid, host.get(id(door), oid))
    return {k: (door, host[id(door)]) for k, door in out.items()}


def door_click_text(text):
    """An info-point USE/LOOK script turned into an ARE door script: the click arrival (CLICK_ARRIVE) becomes
    the door's own Clicked([ANYONE]) (GameControl::HandleDoor adds it on every click on the door)."""
    arrive = ''.join(f'  {c}\n' for c in CLICK_ARRIVE)
    return text.replace(arrive, '  Clicked([ANYONE])\n')


def uw_var(oid):
    """USEWITH request: the item reply chosen in an item dialog (handler number; -1 = the normal click)."""
    return f'UW{oid}'


def placed_id(oid):
    """The name part UW<..>, W<..> and P<letter><..> use for an object's info point when a CLONE/TRANSFORM also makes
    it a creature: DS<oid> keeps the plain ones, so neither host takes the other's request (the sand pile 1262's
    clones lie in the region of the placed one; task scenery-click-lost-to-creature)."""
    return f'O{oid}'


def uc_var(oid):
    """A talker's USE/LOOK request: the [Use]/[Look] reply chosen in its talk root (U: handler number,
    K: 100 + handler number; 0 = none)."""
    return f'UC{oid}'


def dw_var(oid):
    """Real-time timer: the item root of a creature's dialog stays off while it runs ([Talk] restarts the talk)."""
    return f'DW{oid}'


def usewith_entry(oid, k, item, uid=None):
    """Info-point block: arriving after a click with the registered item in the party opens the item dialog."""
    lines = [f'// USEWITH handler {k} of object {oid} (item {item}): a click with the item opens W{uid or oid}', '',
             'IF'] + [f'  {c}' for c in CLICK_ARRIVE] + [
             f'  {A.trig_check("W", oid, k)}',
             f'  PartyHasItem("{C.item_res(item)}")', '  ObjectActionListEmpty(Player1)', 'THEN',
             '  RESPONSE #100'] + [f'    {x}' for x in here_set(oid, uid, 1)] + [
             f'    ActionOverride(Player1,StartDialogOverride("W{uid or oid}",Player1))', 'END', '']
    return '\n'.join(lines)


def carried_pair(a, scale, host, oid, item):
    """Is a USEWITH of `oid` and `item`, registered in area `a`, one of two items the party carries? Not when one of
    them is placed in the area (DS2's rack 5089): that one is the thing to click."""
    return host == 'area' and C.item_res(oid) is not None and C.item_res(item) is not None and a is not None \
        and not (hasattr(a, 'region') and (object_boxes(a, scale, oid) or object_boxes(a, scale, item)))


def item_pair_entry(oid, k, item):
    """Area blocks: the inventory [Use] of either of two carried items (IU<oid>, write_item_uses) asks for their
    USEWITH handler k while the party has both. An item cannot open a dialog, so there is no [Use <item>] reply."""
    out = []
    for used in (oid, item):
        lines = [f'// USEWITH handler {k} of item {oid} with item {item}: [Use] on item {used} in the inventory', '',
                 'IF', f'  Global("{iu_var(used)}","MYAREA",1)', f'  {A.trig_check("W", oid, k)}',
                 f'  PartyHasItem("{C.item_res(oid)}")', f'  PartyHasItem("{C.item_res(item)}")', 'THEN',
                 '  RESPONSE #100', f'    SetGlobal("{iu_var(used)}","MYAREA",0)',
                 f'    SetGlobal("{uw_var(oid)}","GLOBAL",{k})', 'END', '']
        out.append('\n'.join(lines))
    return '\n'.join(out)


def item_pair_forward(oid, item):
    """Area block after the USE handlers: [Use] on `item` is [Use] on `oid` while the party has both. A USE handler
    that `item` has here goes first (DS2's note 30048 is read in region 37; the rock 3506 joins them)."""
    return '\n'.join([
        f'// USEWITH of items {oid} and {item}: [Use] on item {item} in the inventory', '',
        'IF', f'  Global("{iu_var(item)}","MYAREA",1)', f'  PartyHasItem("{C.item_res(oid)}")',
        f'  PartyHasItem("{C.item_res(item)}")', 'THEN', '  RESPONSE #100',
        f'    SetGlobal("{iu_var(item)}","MYAREA",0)', f'    SetGlobal("{iu_var(oid)}","MYAREA",1)', 'END', ''])


def _use_replies(oid, hs, uid=None, copies=False):
    """The [Use <item>] replies of handlers `hs`. uid: what UW<..> is named after (placed_id), default oid. `copies`:
    the speaker is one of several placed copies that share the script; the reply marks it, so that it runs the handler
    and not whichever copy comes first."""
    mark = f'SetGlobal("{C.USED}","LOCALS",1) ' if copies else ''
    out = []
    for k, item, *_ in hs:
        name = C.ITEM_NAMES.get(item) or f'item {item}'
        out += [f'  IF ~{A.trig_check("W", oid, k)} PartyHasItem("{C.item_res(item)}")~ THEN',
                f'    REPLY ~[Use {name}]~ DO ~{mark}SetGlobal("{uw_var(uid or oid)}","GLOBAL",{k})~ EXIT']
    return out


def empty_handler(ctx, chunk, off):
    """Does the handler at GPL (chunk, off) end at once? Registering it switches the object's trigger off."""
    ch = ctx.chunk(chunk)
    k = ch.index(off)
    return k is not None and ch.ins[k].name in ('END_FUNCTION', 'EXIT_GPL')


USEWITH_SET = re.compile(r'BitGlobal\("TW(\d+)","GLOBAL",(\d+),%d\)' % C.BIT_MODES['|'])


def replace_usewith(ctx, src_dir):
    """A registration of an (object, item) pair replaces the pair's earlier handler: DS2's finished potion pot 4407 gets
    its seven ingredients again with an empty handler (GPL 98@0x0674). Every order that sets a handler's bit first
    clears the bits of the pair's other handlers. Done on the finished files, as handlers are numbered while they
    are written. Returns the pairs with several handlers, {(object, item): [handler numbers]}."""
    pairs = {}
    for (letter, oid), hs in ctx.handlers.items():
        if letter == 'W':
            for k, h in enumerate(hs, 1):
                pairs.setdefault((oid, h[2]), []).append(k)
    pairs = {p: ks for p, ks in pairs.items() if len(ks) > 1}
    others = {(oid, A.usewith_bit(k)): sum(A.usewith_bit(n) for n in ks if n != k and n <= A.USEWITH_BITS)
              for (oid, _), ks in pairs.items() for k in ks if k <= A.USEWITH_BITS}
    if not others:
        return pairs

    def fix(m):
        mask = others.get((int(m[1]), int(m[2])))
        clear = f'BitGlobal("TW{m[1]}","GLOBAL",{mask},{C.BIT_MODES["&~"]})'
        before = m.string[:m.start()]
        if not mask or before.rstrip().endswith(clear):
            return m[0]
        line = before[before.rfind('\n') + 1:]
        return clear + (' ' if line.strip() else '\n' + line) + m[0]          # alone on its line, or in a row
    names = tuple({f'"TW{oid}"' for oid, _ in others})
    for d in ('baf', 'dlg'):
        for f in sorted(os.listdir(os.path.join(src_dir, d))):
            p = os.path.join(src_dir, d, f)
            if not f.lower().endswith(('.baf', '.d')):
                continue
            with open(p, encoding='utf-8', newline='') as fh:
                old = fh.read()
            if any(n in old for n in names):
                new = USEWITH_SET.sub(fix, old)
                if new != old:
                    with open(p, 'w', encoding='utf-8', newline='') as fh:
                        fh.write(new)
    return pairs


def write_usewith_dialogs(ctx, src_dir, assign):
    """USEWITH as item-gated dialogue replies (user decision, .okf/decisions/click-interaction-model.md).
    Creatures: a first root state, true while a registered item is in the party, offers [Use <item>] (sets
    UW<oid>; the creature script runs the handler), [Talk] (the root pauses on a real-time timer and the
    creature restarts its talk) and [Leave]; it goes into every dialog the creature can have (talk dialog,
    USE/LOOK click dialogs), or into W<oid> as its dialog if it has none. Objects that are no actors: W<oid>,
    opened by the info point's click block, with [Use <item>], [Use/Look] (UW = -1: the normal click
    handler) and [Leave]. Call after translate_inits and before the dialogs are compiled; may add ARE
    dialog assignments to `assign` ({rid: {oid: dlg}}). A creature no region places, only scripts create, has no
    ARE actor to carry its W<oid>: its CRE does (build_game; the sand pile 1262). An item is left out: it lies on
    the ground as a pile, which cannot talk (two carried items: item_pair_entry).
    Returns (creature dialogs changed, W dialogs written, {oid: W dialog for its CRE})."""
    ddir = os.path.join(src_dir, 'dlg')
    n_changed, n_written, in_cre = 0, 0, {}
    placed = {act['oid'] for a in ctx.areas.values() for act in a.actors if 'oid' in act}
    placed |= getattr(ctx, 'outside_actors', frozenset())      # a partial Stage A: placed in regions not built
    clicks_of = getattr(ctx, 'talker_clicks', {})
    def write_point(oid, hs, uid):
        """The item dialog an info point opens."""
        clicks = ('U', oid) in ctx.handlers or ('K', oid) in ctx.handlers
        label = '[Use/Look]' if clicks else '[Rest]' if rest_ring(ctx, oid) else None
        other = [f'  IF ~~ THEN REPLY ~{label}~ DO ~SetGlobal("{uw_var(uid)}","GLOBAL",-1)~ EXIT'] if label else []
        name = f'W{uid}'
        text = '\n'.join([f'// {name}: item dialog of object {oid} (opened by its info point when the party has '
                          f'a registered item); tools/translate/bafbuild.py write_usewith_dialogs',
                          f'BEGIN ~{name}~', '', 'IF ~True()~ THEN BEGIN s0', '  SAY ~You could use an item here.~']
                         + _use_replies(oid, hs, uid) + other + ['  IF ~~ THEN REPLY ~[Leave]~ EXIT', 'END', ''])
        with open(os.path.join(ddir, name + '.d'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    for oid in sorted(set(ctx.usewith_handlers) | set(clicks_of)):
        hs = ctx.usewith_handlers.get(oid, [])
        clicks = clicks_of.get(oid, [])
        if any(h[2] == 'actor' for h in hs):           # a creature, and maybe also placed scenery
            points = [h for h in hs if h[2] != 'actor' and h[4]]
            hs = [h for h in hs if h[2] == 'actor']
            if points:
                write_point(oid, points, placed_id(oid))
                n_written += 1
        uses = _use_replies(oid, hs, copies=oid in getattr(ctx, 'usewith_copies', ()))
        if any(h[2] == 'actor' for h in hs) or clicks:
            conds = [('and', [('lit', A.trig_check("W", oid, k)),
                              ('lit', f'PartyHasItem("{C.item_res(item)}")')]) for k, item, *_ in hs]
            # a talker's USE/LOOK (DS had separate commands; GemRB's click talks): [Use]/[Look] replies,
            # LOOK only while no USE handler is set (as an info point's click, CLICK_ORDER)
            for letter, k, mark in clicks:
                g = [('lit', f'Global("{A.trig_var(letter, oid)}","GLOBAL",{k})')]
                if letter == 'K':
                    g.append(('lit', f'Global("{A.trig_var("U", oid)}","GLOBAL",0)'))
                conds.append(('and', g))
                uses += [f'  IF ~{" ".join(x[1] for x in g)}~ THEN',
                         f'    REPLY ~[{"Use" if letter == "U" else "Look"}]~ DO ~SetGlobal("{uc_var(oid)}","GLOBAL",{mark})~ EXIT']
            have = C.simplify(('or', conds))
            # Name(..., Myself): a dialog can be shared by several objects (doors 2151/2152 both use G1380362),
            # and each object's root must only open for that object (dialog triggers run on the speaker)
            gate = [('lit', f'Name("{C.obj_script_name(oid)}",Myself)'),
                    ('not', ('lit', f'RealGlobalTimerNotExpired("{dw_var(oid)}","GLOBAL")'))]
            try:
                trigs = [C.to_triggers(('and', gate + [have]))]
            except C.Untranslatable:
                # too many handlers for one CNF (DS2 has objects with dozens): one root state per handler, each
                # with all the replies; whichever is true opens the same choices
                trigs = [C.to_triggers(('and', gate + [c])) for c in conds]
            trigs = ['\n    '.join(t.split('\r\n')) for t in trigs]
            pause = f'RealSetGlobalTimer("{dw_var(oid)}","GLOBAL",3)'
            dialogs = {d for r in assign.values() for o, d in r.items() if o == oid} | ctx.click_dialogs.get(oid, set()) \
                | ctx.later_dialogs.get(oid, set())
            dialogs = sorted(d for d in dialogs if os.path.exists(os.path.join(ddir, d + '.d')))
            # one insert per file: names differing only in case are one file on Windows (main-rebuild-race)
            dialogs = sorted({d.upper(): d for d in dialogs}.values())
            talk = [f'  IF ~~ THEN REPLY ~[Talk]~ DO ~{pause} StartDialogNoSet(LastTalkedToBy)~ EXIT'] if dialogs else []
            state = '\n'.join(
                '\n'.join([f'// USEWITH (object {oid}): item replies; tools/translate/bafbuild.py write_usewith_dialogs',
                           f'IF ~\n    {trig}\n  ~ THEN BEGIN usewith{oid}{f"_{i}" if i else ""}', '  SAY ~...~']
                          + uses + talk + [f'  IF ~~ THEN REPLY ~[Leave]~ DO ~{pause}~ EXIT', 'END', ''])
                for i, trig in enumerate(trigs))
            if not dialogs:
                name = f'W{oid}'
                with open(os.path.join(ddir, name + '.d'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(f'// {name}: item dialog of creature {oid} (it has no other dialog)\nBEGIN ~{name}~\n\n{state}')
                for rid, a in ctx.areas.items():
                    if any(act.get('oid') == oid for act in a.actors):
                        assign.setdefault(rid, {})[oid] = name
                if oid not in placed and C.item_res(oid) is None:
                    in_cre[oid] = name
                n_written += 1
                continue
            for d in dialogs:
                p = os.path.join(ddir, d + '.d')
                src = open(p, encoding='utf-8').read()
                if f'THEN BEGIN usewith{oid}\n' in src:
                    # inserted by read-modify-write: a second insert means another build wrote this WORK at the
                    # same time (build_game.py holds WORK/.build.lock, buildlock.py) or a dialog listed twice
                    raise RuntimeError(f'{p}: state usewith{oid} is already there (dialogs of object {oid}: '
                                       f'{dialogs}); is another build writing {src_dir}?')
                head = f'BEGIN ~{d}~\n'
                i = src.index(head) + len(head)
                with open(p, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(src[:i] + '\n' + state + src[i:])
                n_changed += 1
        else:
            if not any(h[4] for h in hs):
                continue                              # no info point: its handlers are reported as TODO
            write_point(oid, hs, oid)
            n_written += 1
    return n_changed, n_written, in_cre


# DS1's fire rings: using one of these objects rests the party, in DSUN.EXE itself (no GPL handler). The
# object-use routine (overlay segment 15, entry at file 0x62b86) compares the object's id with 0x51b and 0x51e
# and calls segment 38 entry 0 (file 0x8066d), which says "NO RESTING DURING COMBAT" in combat and otherwise
# rests ("THE PARTY RESTS"). 1307 is item "Rest icon", 1310 item "Bag"; both draw the ring (OJFF BMP 158)
# (ds1-fire-ring-object-1310, 2026-12-08).
REST_OBJECTS = (1307, 1310)
NO_REST_IN_COMBAT = 'No resting during combat.'      # DSUN.EXE ds:0x2524, "NO RESTING DURING COMBAT"


def rest_ring(ctx, oid):
    """Does a click on object `oid` rest the party (DS1's fire rings)?"""
    return ctx.game == 'ds1' and oid in REST_OBJECTS


def rest_ring_block(ctx, oid, uid=None):
    """The info-point script of a DS1 fire ring (rest-fire-rings-healing): a PC that walked to it rests the party,
    unless the party is fighting (CombatCounter, as DSUN.EXE's rest routine refuses in combat). DS1 rests only
    there (manual p5, "Safe places to rest are depicted by a fire ring"); the areas lack AT_CAN_REST_INDOORS
    (build_game.py), so the Rest button refuses elsewhere, while RestParty() has no checks. The trigger tests
    are those of the other object info points (units_baf). uid: the ring also takes an item (the vulture cooked on
    1310), so resting is a reply of its item dialog W<uid> too (UW<uid> = -1)."""
    def ask(asked, reset):
        return (f'{asked}  CombatCounter(0)\nTHEN\n  RESPONSE #100\n{reset}    RestParty()\nEND\n\n'
                f'{asked}  !CombatCounter(0)\nTHEN\n  RESPONSE #100\n{reset}'
                f'    DisplayStringNoName(Myself,{ctx.string_ref(NO_REST_IN_COMBAT)})\nEND\n')
    walked = 'IF\n  WalkedToTrigger([ANYONE])\n  ObjectActionListEmpty(LastTrigger)\n  Range(LastTrigger,5)\n'
    return (f'// the fire ring (object {oid}): rest here (DS1 manual p5; DSUN.EXE, REST_OBJECTS)\n'
            + (ask(''.join(f'{x}\n' for x in ['IF', f'  Global("{uw_var(uid)}","GLOBAL",-1)']
                             + [f'  {t}' for t in here(oid, uid)]),
                     ''.join(f'    {x}\n' for x in [f'SetGlobal("{uw_var(uid)}","GLOBAL",0)'] + here_set(oid, uid, 0)))
               + '\n' if uid else '') + ask(walked, ''))


def scenery_ids(ctx, rid):
    """Object ids placed in region `rid` (its ETAB) that are no actor anywhere: not an ARE actor of any area, not
    a creature a CLONE/TRANSFORM makes or an object a TRANSFORM replaces, not moved by a TELEPORT into a region
    (ctx.returning), no sensor host (ctx.sensed: an actor named DS<oid>). They become info points and stay in
    the region, so a script's "is it here" test is a constant (task ds2-info-point-object-guard;
    InMyArea("DS<oid>") found no actor and was always false). Cached on ctx, but ctx.creatures is read each
    call (handlers add to it)."""
    cache = ctx.__dict__.setdefault('_scenery_ids', {})
    if rid not in cache:
        a = ctx.areas.get(rid)
        if a is None or not hasattr(a, 'region'):
            cache[rid] = frozenset()
        else:
            if '_actor_ids' not in ctx.__dict__:     # placed ARE actors (sensor hosts carry -oid: not counted)
                ctx._actor_ids = {act['oid'] for ar in ctx.areas.values() for act in ar.actors
                                  if act.get('oid', 0) > 0} | getattr(ctx, 'outside_actors', frozenset())
            busy = ctx._actor_ids | set(getattr(ctx, 'returning', ())) | set(getattr(ctx, 'templates', ())) \
                | set(getattr(ctx, 'transformed', ())) | set(getattr(ctx, 'sensed', ()))
            cache[rid] = frozenset(abs(o) for *_xyz, o in a.region.etab if o and abs(o) not in busy)
    # an info point a dialog TRANSFORMs into another object (ctx.click_host: new -> old) is gone afterwards
    return cache[rid] - set(ctx.creatures) - set(getattr(ctx, 'click_host', {}).values())


def bottle_wind(ctx):
    """Play the wind and remove that copy of 1106 (GPL 17@04b0, 04be)."""
    import doors
    area = ctx.areas[0x1d]
    geom = areaproj.of(area, ctx.scale)
    cells = placed_cells(area, 1106)
    # Each placement's nearest cells form one interval per row. Merge equal
    # intervals vertically to keep the dialog's OR lists short. ETAB order breaks ties.
    x0, y0, x1, y1 = geom.crop
    boxes = collections.defaultdict(dict)
    for y in range(y0 // C.CELL_PX, (y1 - 1) // C.CELL_PX + 1):
        spans = {}
        for x in range(x0 // C.CELL_PX, (x1 - 1) // C.CELL_PX + 1):
            cell = min(cells, key=lambda p: (p[0] - x)**2 + (p[1] - y)**2)
            spans.setdefault(cell, [x, x])[1] = x
        for cell, (l, r) in spans.items():
            boxes[cell].setdefault((l, r), [l, r, y, y])[3] = y
    paths = []
    for cell, bounds in boxes.items():
        near = C.in_boxes('Player1', bounds.values(), geom)
        _, x, y = ctx.point(0x1d, *cell)
        picture = doors.picture_name(1106, cells.index(cell))
        paths.append((near, [f'CreateVisualEffect("D1E08006",[{x}.{y}])',
                             f'AmbientActivate("{picture}",0)']))
    return blocks_baf(paths, ['Global("DS1WIND","GLOBAL",1)'], tail=['SetGlobal("DS1WIND","GLOBAL",0)'])


def placed_cells(a, oid):
    """DS cells (x, y) of the ETAB placements of object `oid` in area `a` (what GETXY returns for one)."""
    if a is None or not hasattr(a, 'region'):
        return []
    return [(x // C.CELL_PX, y // C.CELL_PX) for x, y, _z, _fl, o in a.region.etab if abs(o) == oid]


def copy_numbers(a, rid, oid):
    """The field 7 that region `rid`'s init gives each placement of object `oid` (core.NUMBERED_COPIES), in ETAB order:
    0, 1, .. from the nearest to the arrival cell outwards. DSUN.EXE measures a straight line in whole cells (0898:000C),
    so signs 4 and 5 of the mine are equally far (62) there; the exact distance puts them as the mine's directions do
    (GPL 289's scrolls and GPL 287's ore cars: 4 is Rattlenook, 5 the Luckout Tunnels), as it does the other twelve."""
    x0, y0 = C.NUMBERED_COPIES[(rid, oid)][1]
    cells = placed_cells(a, oid)
    far = [math.hypot(x - x0, y - y0) for x, y in cells]
    order = sorted(range(len(cells)), key=lambda j: far[j])
    return [order.index(j) for j in range(len(cells))]


def number_block(oid, k):
    """Top block of the info point of copy number `k`: the handler below and its dialog read F7_<oid>."""
    return (f'// copy {k} of the renamed object {oid} (core.NUMBERED_COPIES)\nIF\n  WalkedToTrigger([ANYONE])\nTHEN\n'
            f'  RESPONSE #100\n    SetGlobal("{C.field7_name(oid)}","GLOBAL",{k})\n    Continue()\nEND\n\n')


def at_place(oid, text, spot):
    """The click script `text` of object `oid` for its copy that stands at `spot` (area pixels). The object clicked is
    this copy, so where GETXY finds it is known: a block whose test `Exists("DS<oid>"[box])` fails for the copy goes, a
    test that holds is left out (no actor has the name, so in the game it would never hold). GPL 300@0x00e5."""
    test = re.compile(rf'  (!?)Exists\("{C.obj_script_name(oid)}"\[(\d+)\.(\d+)\.(\d+)\.(\d+)\]\)\n')

    def block(m):
        conds, hits = m[1], [t for t in test.finditer(m[1])]
        if not hits or 'OR(' in conds:
            return m[0]
        for t in hits:
            l, top, r, b = map(int, t.groups()[1:])
            if (l <= spot[0] < r and top <= spot[1] < b) == bool(t[1]):
                return ''
        return f'IF\n{test.sub("", conds)}THEN\n{m[2]}END\n{m[3]}'
    return re.sub(r'^IF\n(.*?)^THEN\n(.*?)^END\n(\n?)', block, text, flags=re.M | re.S)


def searched_copies(oid, text, spots):
    """The click script `text` of object `oid` lays items on it (actions._on_clicked) -> f(j, loot), the script of its
    copy number j, which stands at spots[j] (at_place) and whose items lie at `loot`, else None. In DS every ETAB entry
    is an object with an item record of its own (DSUN.EXE 1DF3:1157, 7155:0732), so field 86 / 7, the `searched` mark,
    belongs to one body: F86_<oid>_<j> in the area's variables, not one F86_<oid> for the bodies of all regions. The
    resume variable too, or every copy would go on with the search and lay items on itself. A dialog of the handler
    reads and sets the mark by its global name: the one copy that can start it keeps that name, and tells the dialog
    where its items lie (fields.lay_on_scenery). Not when several copies can."""
    if not re.search(r'"DR\d+",\[-1\.-1\]', text):
        return None
    texts = [at_place(oid, text, spot) for spot in spots]
    talks = {j for j, t in enumerate(texts) if 'StartDialog' in t}
    if len(talks) > 1:
        return None
    own = re.compile(rf'"((?:F86|F7)_{oid}|P[A-Z]+{oid}_\w+)","GLOBAL"')
    left = re.search(rf'"(?:F86|F7)_{oid}"|"P[A-Z]+{oid}_\w+"', own.sub('', text))
    if left:
        print(f'  object {oid}: {left[0]} is used without its scope, so all copies share one search')
        return None

    def script(j, loot):
        if j not in talks:
            return own.sub(rf'"\g<1>_{j}","MYAREA"', texts[j])
        return re.sub(r'^(  RESPONSE #\d+\n)(?=(?:    .*\n)*?    .*StartDialog)', lambda m: m[1] +
                      f'    SetGlobal("{C.loot_name(oid)}","GLOBAL",{int(loot[1]) << 16 | int(loot[0])})\n', texts[j], flags=re.M)
    return script


# DS2 scenery, placed several times but for 3235, whose field 7 a dialog counts: (region, object id). REQUEST 48/49 take the slot of the
# clicked copy (gname[7]) and the field lies in that slot's own item record, so each pile of the Sultan's treasure has a
# count of its own (GPL 63@0x06a2; .okf/reference/ds2-request-codes.md "Field 7 belongs to one copy")
# Nonzero values a click can leave behind. Grates store flags (GPL 9), including
# the high trap bit, and rusted chests use sparse trap states (GPL 325).
GRATE_STATES = tuple(v for v in range(1, 256) if not v & 8)
OWN_COUNT = {
    **{(0x3B, oid): range(1, 5) for oid in range(3231, 3236)},  # GPL 63@0x0670
    (0x43, 1344): (1, 2, 3),
    (0x43, 3090): GRATE_STATES,
    (0x43, 3091): GRATE_STATES,
    (0x3E, 3514): (1,),
    (0x3A, 5099): range(1, 7),
    (0x45, 5508): (1, 10, 99),
    (0x39, 5847): (1,),
}


def own_count_blocks(oid, j, values):
    """Top blocks of the info point of copy `j` of an OWN_COUNT object. The handler and its dialogs keep reading
    F7_<oid>; C7_<oid> says whose count that is (copy + 1), and that copy keeps F7_<oid>_<copy> up to date. A click on
    another copy loads that one's, a number at a time: AddGlobals is queued in a script, and the handler's blocks test
    the count in this very pass."""
    import doors
    f7, own, whose, click = C.field7_name(oid), f'{C.field7_name(oid)}_{j}', f'C7_{oid}', 'WalkedToTrigger([ANYONE])'
    gone = A.clicked_gone_var(oid)

    def block(tests, acts):
        return ('IF\n' + ''.join(f'  {t}\n' for t in tests) + 'THEN\n  RESPONSE #100\n'
                + ''.join(f'    {a}\n' for a in acts) + '    Continue()\nEND\n\n')
    # Before the first click F7 may already hold a value (e.g. an open grate).
    other = [click, f'!Global("{whose}","GLOBAL",{j + 1})']
    if oid not in range(3231, 3236):
        other.append(f'!Global("{whose}","GLOBAL",0)')
    return (f'// copy {j} of object {oid} has its own field 7 (bafbuild.OWN_COUNT)\n'
            + block([f'Global("{gone}","GLOBAL",1)', f'Global("{whose}","GLOBAL",{j + 1})'],     # actions.PILE_GONE
                    [f'SetGlobal("{gone}","GLOBAL",0)', f'AmbientActivate("{doors.picture_name(oid)}",0)', A.POINT_OFF])
            + block([f'Global("{whose}","GLOBAL",{j + 1})', f'!GlobalsEqual("{own}","{f7}")'],
                    [f'SetGlobal("{own}","GLOBAL",0)', f'AddGlobals("{own}","{f7}")'])
            + block(other, [f'SetGlobal("{f7}","GLOBAL",0)'])
            + ''.join(block(other + [f'Global("{own}","GLOBAL",{v})'], [f'SetGlobal("{f7}","GLOBAL",{v})'])
                      for v in values)
            + block([click], [f'SetGlobal("{whose}","GLOBAL",{j + 1})']))


def contents_block(oid, j):
    """Top block of the info point of copy `j` of DS2 scenery `oid`: the items inside it (actions.CONTENTS) come to lie on
    it with the first click, whatever its handlers do. In DS2 the player opens it; the port's scenery has no pack."""
    make = ''.join(f'    {x}\n' for item in A.CONTENTS[oid] for x in A._on_clicked(C.roll_name(item, 1), 1))
    guard = ''.join(f'  {t}\n' for t in CLICK_ARRIVE)
    return (f'// the items inside object {oid} (its object record: actions.CONTENTS)\nIF\n{guard}'
            f'  Global("CT{oid}_{j}","MYAREA",0)\nTHEN\n  RESPONSE #100\n    SetGlobal("CT{oid}_{j}","MYAREA",1)\n'
            f'{make}    Continue()\nEND\n\n')


LOOT_REACH = 28


def loot_point(a, poly, use_x):
    """Where a searched body's items lie: on the body, near its end away from the searcher, who stands at the use point
    beside it. Under his figure a click takes him instead of the pile, whose click box is one search cell. At half
    height, or as far down (else up) as it takes to have floor within LOOT_REACH px: UseContainer lets a human take
    from a pile at most 56 px away (40 + his circle), so at 55 px from the floor one single cell would do, and a
    companion on it kept the party from the items (DS2 region 32, chest 2231)."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    l, r, t, b = min(xs), max(xs), min(ys), max(ys)
    inset = (r - l) // 6
    x, mid = (r - inset if use_x < (l + r) / 2 else l + inset), (t + b) // 2
    sr = getattr(a, 'sr', None)
    if sr is None:
        return x, mid
    cx, cy = int(x) // 16, int(mid) // 12
    floor = [(nx * 16 + 8, ny * 12 + 6) for ny in range(max(cy - 24, 0), min(cy + 25, sr.shape[0]))
             for nx in range(max(cx - 24, 0), min(cx + 25, sr.shape[1])) if sr[ny, nx] in (1, 3)]
    if not floor:
        return x, mid
    far = lambda y: max(min(math.hypot(fx - x, fy - y) for fx, fy in floor), LOOT_REACH)
    return x, min(range(int(t), int(b) + 1), key=lambda y: (far(y), abs(y - mid), -y))


def box_copies(a, scale, oid):
    """The copy number (ETAB order) of each box of object_boxes, which leaves out a copy outside the crop."""
    return [k for k, b in enumerate(object_boxes(a, scale, oid, every=True)) if b]


def object_boxes(a, scale, oid, feet=False, every=False):
    """Area pixel polygons of the placements of object `oid` in area `a` (its sprite's box, clamped to the crop).
    feet: [(polygon, (x, y) the object stands at, where an actor of it is placed)]. every: None for one outside."""
    P = areaproj.of(a, scale)
    W, H = P.size()
    out = []
    for x, y, z, fl, o in a.region.etab:
        if abs(o) != oid:
            continue
        f, offs = a.region.object_frame(oid)
        if f is not None:
            bx, by, bw, bh = x - offs[0], y - offs[1] - z, f.w, f.h
        else:                                   # no sprite: a 32 px box around the spot
            bx, by, bw, bh = x - 16, y - 16 - z, 32, 32
        # the sprite stands upright at its projected spot (in ds: its box, projected)
        if P.iso:
            ax, ay = P.to_px(x, y)
            L, T = ax + (bx - x) * scale, ay + (by - y) * scale
        else:
            L, T = P.to_px(bx, by)
        l, t = max(L, 0), max(T, 0)
        r, b = min(L + bw * scale, W), min(T + bh * scale, H)
        if r - l >= scale and b - t >= scale:
            poly = [(l, t), (r, t), (r, b), (l, b)]
            fx, fy = P.to_px(x, y)
            out.append((poly, (max(0, fx), max(0, fy - z * scale))) if feet else poly)
        elif every:
            out.append(None)
    return out


def object_points(a, scale, oid):
    """Area pixel positions of the placements of object `oid` in area `a`, nudged off sight-blocking
    search-map cells (SR 0/3 = SIDEWALL in terrain.2da) so an invisible sensor actor placed there can See()."""
    x0, y0, x1, y1 = a.crop
    sr = getattr(a, 'sr', None)
    out = []
    for x, y, z, _fl, o in a.region.etab:
        if abs(o) != oid or not (x0 <= x < x1 and y0 <= y < y1):
            continue
        px, py = areaproj.of(a, scale).to_px(x, y)
        px, py = max(0, px), max(0, py - z * scale)
        if sr is not None:
            sh, sw = sr.shape
            sx, sy = min(max(px // 16, 0), sw - 1), min(max(py // 12, 0), sh - 1)
            if sr[sy, sx] not in (1, 2):       # SIDEWALL on the host's own cell blocks IsVisibleLOS
                best = None
                for r in range(1, 6):
                    for dy in range(-r, r + 1):
                        for dx in range(-r, r + 1):
                            nx, ny = sx + dx, sy + dy
                            if 0 <= nx < sw and 0 <= ny < sh and sr[ny, nx] in (1, 2):
                                d = dx * dx + dy * dy
                                if best is None or d < best[0]:
                                    best = (d, nx * 16 + 8, ny * 12 + 6)
                    if best is not None:
                        px, py = best[1], best[2]
                        break
        out.append((px, py))
    return out


# Where the party stands to use an object, as a DS cell, where the walkable point nearest the object is no use:
# (region, object, placement) -> cell. The gates of D2RG44's stone ring are used from outside the ring: the nearest
# point of 3040 (south) and 3041 (west) is inside it, out of reach while the gate is shut. That of 3045 (north) too:
# the party got near enough to use the scepter, then walked on through the gate it had just opened, into the inner room.
USE_CELLS_DS2 = {(68, 3040, 0): (34, 48), (68, 3041, 0): (14, 27), (68, 3045, 0): (34, 10)}


def placement_use_point(a, scale, rid, oid, j, poly):
    """use_point of placement `j` of object `oid` in region `rid`, unless USE_CELLS_DS2 names its cell."""
    cell = USE_CELLS_DS2.get((rid, oid, j)) if C.GAME == 'ds2' else None
    if cell is None:
        return use_point(a, poly)
    return areaproj.of(a, scale).to_px(cell[0] * C.CELL_PX + C.CELL_PX // 2, cell[1] * C.CELL_PX + C.CELL_PX // 2)


def use_point(a, poly):
    """Walkable (SR 1 or 3) area pixel point nearest the center of info-point polygon `poly`, outside `poly`
    (with 16 px margin for the PC's feet circle) so the PC stands beside the object instead of covering it."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    l, r, t, b = min(xs), max(xs), min(ys), max(ys)
    cx, cy = (l + r) // 2, (t + b) // 2
    sr = getattr(a, 'sr', None)
    if sr is None:
        return cx, cy
    sh, sw = sr.shape
    sx, sy = min(max(cx // 16, 0), sw - 1), min(max(cy // 12, 0), sh - 1)
    best_out, best_any = None, None
    for rad in range(0, 24):
        if best_out is not None and (rad * 12) ** 2 >= best_out[0]:
            break
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if rad and abs(dx) != rad and abs(dy) != rad:
                    continue
                nx, ny = sx + dx, sy + dy
                if 0 <= nx < sw and 0 <= ny < sh and sr[ny, nx] in (1, 3):
                    px, py = nx * 16 + 8, ny * 12 + 6
                    d = (px - cx) ** 2 + (py - cy) ** 2
                    if best_any is None or d < best_any[0]:
                        best_any = (d, px, py)
                    if not (l - 16 <= px <= r + 16 and t - 16 <= py <= b + 16):
                        if best_out is None or d < best_out[0]:
                            best_out = (d, px, py)
    best = best_out or best_any
    return (best[1], best[2]) if best is not None else (cx, cy)


def write_sensor_cre(out_dir, cre_ref, script_name, script_override, attack=False, ds2=False):
    """Invisible host CRE for a placed non-actor object with INLOS/NOTINLOS/ATTACK triggers: reuses
    NARRATOR_ANIM (1x1 transparent BAM from actors.write_narrators), off the search map (DNJ_UNHINDERED),
    no name, no combat script, wide visual range for DS sight distances. Sight-only sensors carry
    STATE_INVISIBLE (unclickable, so they never intercept clicks on the object's info point or door);
    an attack host stays targetable."""
    import struct
    import actors, paths
    from ie import formats as F
    tpl = open(os.path.join(paths.DEMO, 'override', 'rabbit.cre'), 'rb').read()
    effects = [F.eff_v1(F.FX_SET_STAT, F.DNJ_UNHINDERED, (1 << 16) | F.IE_DONOTJUMP),
               F.eff_v1(F.FX_SET_STAT, SENSOR_RANGE, (1 << 16) | IE_VISUALRANGE)] + actors.missile_immune(ds2)
    b = bytearray(F.make_cre(tpl, -1, actors.NARRATOR_ANIM, script_name=script_name,
                             script_override=script_override, effects=effects))
    if not attack:
        struct.pack_into('<I', b, 0x20, struct.unpack_from('<I', b, 0x20)[0] | actors.STATE_INVISIBLE)
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, cre_ref + '.CRE'), 'wb').write(b)


TALK_GNAME = {5: 'LastTalkedToBy', 6: 'Myself', 7: 'Myself'}     # a talk dialog's objects, also in its speaker's script


def call_targets(ctx, dlg, actors, placed_in, hosts=None):
    """Scripts that run the calls of dialog `dlg` -> [(blocks key, gname map, owner, region)], [problems].
    A script dialog: the scripts that start it (an actor's own, else the area script; Player1 stands for a
    move trigger's LastTrigger there); `hosts`: those instead of ctx.dialog_hosts' (crossregion.preload's
    foreign_calls). A talk dialog: the script of each actor it is set on."""
    out, bad = [], []
    if hosts is None:
        hosts = ctx.dialog_hosts.get(dlg)
    if hosts is not None:
        for host, owner, rid in sorted(hosts, key=repr):
            if host == 'actor':
                out.append((('actor', owner), gname_maps('actor', owner)[0], owner, rid))
            elif host == 'sensor':
                out.append((('sensor', (rid, owner)), gname_maps('sensor', owner)[0], owner, rid))
            elif host == 'area':
                out.append((('area', rid), {5: 'Player1'}, owner, rid))
            else:
                out.append((('area', rid), {5: 'Player1', 6: 'Player1', 7: 'Player1'}, None, rid))
        return out, bad
    speakers = set(ctx.speakers.get(dlg, ())) | {o for o, ds in ctx.click_dialogs.items() if dlg in ds}
    # and those a GPL script gives it to (ctx.speakers has the regions' MAS triggers): 279 of GPL 97, 100 and 109
    speakers |= {o for o, hs in ctx.talkers.items() if o in actors and any(C.dlg_name(c, a) == dlg for c, a in hs)}
    for oid in sorted(speakers):
        rid = next((r for r, p in placed_in.items() if oid in p), None)
        if oid in actors:
            out.append((('actor', oid), TALK_GNAME, None, rid))
        else:
            bad.append(oid)
    return out, bad


def drop_hosted_calls(ctx, done, todo):
    """A dialog can register a call before its host is known (its script is translated later, or a `redo` moves it), and
    dialog_calls then notes the call as one no script runs. Drop those notes once the call's units stand in a script."""
    ran = {(var, k) for var, k in done if isinstance(k, tuple) and k[0] != 'bad'}
    names = {var for var, _ in ran}
    stale = {f'dialog call {v}: the dialog has no host script' for v in names} | {
        f'dialog call {v}: speaker {k[1]} is no actor (no script runs it)'
        for v, k in done if isinstance(k, tuple) and k[0] == 'bad' and (v, ('actor', k[1])) in ran}
    for entries in todo.values():
        entries[:] = [e for e in entries if e[1][2] not in stale]


CALL_PC = 'PW@CALL'                            # placeholder PC of a call's units until a host names it


def call_claim(var, local, header, resume_guard):
    """A script dialog sets the GLOBAL call var (its Myself is Player1): the first idle host claims the call
    by moving it to its LOCALS var `local`. SetGlobal is instant (scrinst.ids), so the other copies of a
    multiply placed host (they share the CRE script) see 0 in the same pass; without the claim each would run
    an iteration per pass, and IncrementGlobal is queued, so they would all read the same counter. `local` may
    be another call's var whose units are the same code (dialog_calls shares them): the claim waits until
    that call is idle (LOCALS 0), so a run in progress is never restarted."""
    return '\n'.join([f'// {header}', f'// claim: the first idle host runs it', '', 'IF',
                      f'  Global("{var}","GLOBAL",1)', f'  Global("{local}","LOCALS",0)'] +
                     ['  ' + g for g in resume_guard] +
                     ['THEN', '  RESPONSE #100', f'    SetGlobal("{var}","GLOBAL",0)',
                      f'    SetGlobal("{local}","LOCALS",1)', 'END', ''])


def call_baf(units, var, header, resume_guard, counting=()):
    """A dialog call's units -> BAF: unit n runs while the host's LOCALS var = n (the dialog, or a claim,
    sets it to 1). `counting`: units without the `resume_guard` (InitBuilder.counting)."""
    return '\n'.join(blocks_baf(paths, [f'Global("{var}","LOCALS",{uid})'] +
                                ([] if uid in counting else list(resume_guard)), (),
                                header if uid == 1 else
                                f'resume point {uid} of {var}{C.OBJECT_PASS if uid in counting else ""}')
                     for uid, paths in units)


def search_mark_blocks(ctx, chunk, resume_guard):
    """Flags a dialog left at a search's mark (core.search_flag_set) -> 1 or 0, before the chunk's code the dialog calls
    runs: that code tests plain flags (testing the searches there took 2^n clauses for "no item left")."""
    out = []
    for ins in gplir.Chunk(ctx.g, 'GPL ', chunk, ctx.ft).ins:
        env = {}
        if ins.name != 'SET' or C.search_flag_set(ins.args[0], ins.args[1], env, chunk) is None:
            continue
        tgt, call = ins.args[0], C.unwrap(ins.args[1])[1]
        name = C.var_name(tgt[1], tgt[2], chunk)
        paths = [(f, [f'SetGlobal("{name}","GLOBAL",{v})', 'Continue()'])
                 for f, v in ((C.search_formula(call, {}, chunk), 1), (('const', True), 0))]
        out.append(blocks_baf(paths, [f'Global("{name}","GLOBAL",{C.search_mark(call)})'] + list(resume_guard), (),
                              f'{name}: the search of GPL {chunk}@{call.addr:#06x}, for the calls below'))
    return '\n'.join(out)


def dialog_calls(ctx, actors, placed_in, blocks, todo, done, cache):
    """Translate the text-free code dialogs call (driver.Ctx.dialog_call) into the scripts of their hosts:
    blocks first in that script (ordered -5), guarded by the call variable. done: {(var, blocks key)};
    cache: (code, gname, owner, region) -> (units text with CALL_PC, TODOs), and ('shared', blocks key, code
    ...) -> the var whose units that script already holds.
    Script dialogs each have their own GLOBAL call var (driver.dialog_call), but many of them call the same
    code: D1RG2A held 15 copies each of two GPL 2 calls, 93% of its 3.6 MB BCS. A host script holds the units
    of one code once; the claim of every GLOBAL call that runs that code moves it to the first one's LOCALS.
    A partial Stage A also runs the calls that dialogs of the regions it leaves out host in its regions
    (ctx.foreign_calls, crossregion.preload), after the ones its own dialogs make, in the full build's order."""
    def items():                               # lazily: a call translated below can add dialogs to a later one
        for c in list(ctx.dialog_calls.values()):
            for dlg in sorted(c['dialogs']):
                yield c, dlg, None
        for key, var, dlg, hosts in getattr(ctx, 'foreign_calls', ()):
            scope, _dlg, chunk, entry, stop, seed = key
            yield (ctx.dialog_calls.get(key) or {'var': var, 'scope': scope, 'chunk': chunk, 'entry': entry,
                                                 'stop': stop, 'seed': dict(seed), 'dialogs': {dlg}}), dlg, hosts
    for c, dlg, hosts in items():
        city = C.guard_call_region(dlg, c['chunk'], c['entry'])
        if city is not None:
            if city not in ctx.areas:
                continue
            hosts = {('area', None, city)}
        targets, bad = call_targets(ctx, dlg, actors, placed_in, hosts)
        for oid in bad:
            if (c['var'], ('bad', oid)) not in done:
                done.add((c['var'], ('bad', oid)))
                todo.setdefault(ctx.region, []).append((f'{dlg}.d', (f'GPL{c["chunk"]}@{c["entry"]:#06x}', '',
                    f'dialog call {c["var"]}: speaker {oid} is no actor (no script runs it)')))
        if not targets and not bad:
            if (c['var'], dlg) not in done:
                done.add((c['var'], dlg))
                todo.setdefault(ctx.region, []).append((f'{dlg}.d', (f'GPL{c["chunk"]}@{c["entry"]:#06x}', '',
                    f'dialog call {c["var"]}: the dialog has no host script')))
        for hkey, gname, owner, rid in targets:
            if (c['var'], hkey) in done:
                continue
            done.add((c['var'], hkey))
            guard = ['ActionListEmpty()'] if hkey[0] in ('actor', 'sensor') else []
            for n in c['seed'].get('_marks', ()):
                if ('marks', n, hkey) not in done:
                    done.add(('marks', n, hkey))
                    blocks.setdefault(hkey, []).append((-6, search_mark_blocks(ctx, n, guard)))
            code = (c['chunk'], c['entry'], c['stop'], tuple(sorted(c['seed'].items(), key=repr)))
            speaker = hkey[1] if owner is None and hkey[0] == 'actor' and ctx.game == 'ds2' else None
            ck = (code, tuple(sorted(gname.items())), owner, rid, hkey[0], speaker)
            if ck not in cache:
                region = ctx.region
                ctx.region = rid
                a = ctx.areas.get(rid)
                h = InitBuilder(ctx, rid, a.name if a else '', placed_in.get(rid, set()), handler=True,
                                host=hkey[0] if owner is not None else 'area', owner=owner, pc=CALL_PC, scope='LOCALS', gname=gname)
                h.speaker = speaker
                units = h.build_handler(c['chunk'], c['entry'], stop=c['stop'], seed=c['seed'])
                ctx.region = region
                cache[ck] = (call_baf(units, CALL_PC, '{head}', guard, h.counting()), h.todo, len(units))
            text, todos, n_units = cache[ck]
            head = (f'dialog call {c["var"]} ({c["scope"]}) from {", ".join(sorted(c["dialogs"]))}: '
                    f'GPL {c["chunk"]}@{c["entry"]:#06x} to '
                    f'{"the end" if isinstance(c["stop"], tuple) else format(c["stop"], "#06x")}; {n_units} unit(s), '
                    f'{len(todos)} TODO(s).')
            sk = ('shared', hkey, ck)
            if c['scope'] == 'GLOBAL' and sk in cache:          # the script holds these units already
                blocks.setdefault(hkey, []).append(
                    (-5, call_claim(c['var'], cache[sk], f'{head} Runs the units of {cache[sk]}.', guard)))
                continue
            if c['scope'] == 'GLOBAL':
                cache[sk] = c['var']
                text = call_claim(c['var'], c['var'], head, guard) + '\n' + \
                    text.replace('{head}', f'units of {c["var"]}')
            else:
                text = text.replace('{head}', head)
            blocks.setdefault(hkey, []).append((-5, text.replace(CALL_PC, c['var'])))
            where = (f'{C.obj_script_name(hkey[1])}.baf' if hkey[0] == 'actor'
                     else f'sensor {hkey[1][1]} in region {rid}' if hkey[0] == 'sensor'
                     else f'area script {rid}')
            todo.setdefault(rid, []).extend((where, t) for t in todos)


FOLLOW_RANGE = 5                               # a follower closes in when farther than this (Range units)
FOLLOW_REPATH_RANGE = 53                       # include the westward turn in ds2_follow_corner


def follow_ghost(on):
    """The actor's own actions that let it walk through others (on = 1) or make it solid again: stat 75 DONOTJUMP = 2
    skips Movable::DoStep's test, 190 NPCBUMP lets its path search ignore creatures and keeps GemRB from searching anew
    each time another comes near (it stays on). The jump to its own place, once the stat holds, takes its mark off the
    search map, and moves one that turns solid to a free cell (as patrol.passage_blocks)."""
    return (('    ChangeStat(Myself,190,1,FALSE)\n' if on else '')
            + f'    ChangeStat(Myself,75,{2 * on},FALSE)\n    SmallWait(2)\n'
            '    SaveObjectLocation("LOCALSDSHERE","",Myself)\n    MoveToSavedLocation("DSHERE","LOCALS")\n')


def follow_solid(oid, fw):
    """After the walk blocks so a follower can renew a leg without stopping to turn solid."""
    return (f'\n// FOLLOW: the walk of object {oid} through the others is over\n'
            f'IF\n  Global("{fw}","LOCALS",1)\n  ActionListEmpty()\nTHEN\n  RESPONSE #100\n'
            f'    SetGlobal("{fw}","LOCALS",0)\n{follow_ghost(0)}END\n')


def replacement_selection(text, names):
    """GPL 123@02d9 asks whether any escort survives. Bind the stamp to the
    first match. Each response consumes the same DS406 death counter."""
    def expand(match):
        block = match[0]
        absent = '  OR(2)\n  !InMyArea("DS407")\n  StateCheck("DS407",2048)\n'
        if 'InMyArea("DS407")' in block:
            def copies(part):
                return ''.join(part.replace('"DS407"', f'"{name}"') for name in names)
            if absent in block:
                return block.replace(absent, copies(absent))
            return copies(block)
        return block
    return _BLOCK.sub(expand, text)


def replacement_escort(registration, leader):
    """Region 44 followers share the patrol registration but never advance its counter."""
    return f'''
IF
  AreaCheck("D2RG44")
  {registration}
  !CheckStat(Myself,406,{objid.STAT})
  !Global("OR407","GLOBAL",18)
  InMyArea("{leader}")
  CheckStat("{leader}",406,{objid.STAT})
  !StateCheck("{leader}",2048)
  !Range("{leader}",{FOLLOW_RANGE})
  OR(2)
  ActionListEmpty()
  Global("FW407","LOCALS",1)
THEN
  RESPONSE #100
    SetGlobal("FW407","LOCALS",1)
{follow_ghost(1)}    MoveToObjectFollow("{leader}") // range target
END
'''


def follow_blocks(ctx, oid):
    """Blocks of object oid's own script for DS FOLLOW (actions.py): while its order is FOLLOW (order_var = 11)
    and it is out of range of the target that follow_var picks, it walks to that target. In DS an order runs
    beside the GPL handlers; in GemRB the first block that matches while an actor has actions queued Stop()s
    them unless it is the block that ran last (gemrb-facts, "A script block that matches while the actor has
    an action"). Only a handler that just opens a closed door goes before it (open_doors_only: it matches once,
    and only while the actor is idle). So the walk block comes before the handlers (a not-in-sight handler that matches on every
    pass, e.g. GPL 56@0x0605 for Mow, cut the walk and starved a walk block placed last: follow-order-flaky-
    under-load) and starts only when idle, so it never cuts a handler's actions short; follow_walk_var then
    keeps it matching until the follower is in range, so its own walk runs on. The reset block after it
    (reached only when the walk block no longer matches) clears the flag. A target in another area is left alone:
    its coordinates would describe a different place here.
    A follower walks through whoever stands in its way (follow_ghost; the road's escorts have patrol.passage_blocks).
    Solid, it stopped for good where its circle touched another's (Movable::DoStep holds every step, whatever the
    direction), and each time it was let go GemRB searched the whole area for the leader's own cell, which the others
    round him covered: 2.5 s in D2RG3B, every 10 to 20 ticks (follow-walk-stuck-behind-npc, follow-walk-floods-
    pathfinder). A timer that lets it through later does not help: a busy creature off the screen gets a script pass
    every 272 ticks only (Scriptable::TickScripting). Neither a walk to a point beside the leader nor a stop a little
    earlier did better (measured; task follow-walk-floods-pathfinder). When its walk is over it is solid again
    (follow_solid), and {fw} is cleared there."""
    out = ''
    fw = C.follow_walk_var(oid)
    mates = ctx.game == 'ds2' and patrol.group_of(oid)      # escorts of the road: a lane for each
    for k, tgt in enumerate(getattr(ctx, 'followers', {}).get(oid, [])):
        alone, tgt = tgt.startswith(C.ONE_FOLLOWS), tgt.removeprefix(C.ONE_FOLLOWS)
        if not out and mates:
            out = patrol.lane_blocks(oid)
        out += f'\n// FOLLOW: object {oid} follows {tgt} (OR{oid} = 11, OF{oid} = {k}; {fw} = walk on)\n'
        test = (f'  Global("{C.order_var(oid)}","GLOBAL",{C.ORDER_KIND["FOLLOW"]})\n'
                f'  Global("{C.follow_var(oid)}","GLOBAL",{k})\n  InMyArea({tgt})\n  !Range({tgt},{FOLLOW_RANGE})\n'
                + (f'  Global("{C.FOLLOWS_ALONE}","LOCALS",1)\n' if alone else ''))
        ghost = '' if mates else follow_ghost(1)
        for lane, walk in patrol.escort_walks(tgt) if mates else [('', C.follow_walk(tgt))]:
            if not mates:
                # Already walking through others. Jumping to our own spot again
                # interrupts the old path before the next search can replace it.
                moving = f'IF\n{test}  Global("{fw}","LOCALS",1)\n  AnimState(Myself,10)\n'
                # A distant walker can finish its current leg. Closer in,
                # renew before a turn leaves it stuck at the old destination.
                out += (f'{moving}  !Range({tgt},{FOLLOW_REPATH_RANGE})\nTHEN\n'
                        '  RESPONSE #100\n    SmallWait(4)\nEND\n'
                        f'{moving}THEN\n  RESPONSE #100\n    {C.follow_walk(tgt, walking=True)}\nEND\n')
            out += (f'IF\n{lane}{test}  OR(2)\n  ActionListEmpty()\n  Global("{fw}","LOCALS",1)\nTHEN\n'
                    f'  RESPONSE #100\n    SetGlobal("{fw}","LOCALS",1)\n{ghost}    {walk}\nEND\n')
    if out and not mates:
        out += follow_solid(oid, fw)
    elif out:
        out += f'\n// FOLLOW: object {oid} is in range or no longer follows: its walk is over\n'
        out += (f'IF\n  Global("{fw}","LOCALS",1)\nTHEN\n  RESPONSE #100\n    SetGlobal("{fw}","LOCALS",0)\n'
                f'    Continue()\nEND\n')
    return out


def walk_blocks(ctx, oid):
    """Blocks of object oid's own script for a GOXY given inside a dialog (actions.py): the dialog sets
    walk_var to k and, once the dialog ends and scripts run again, the object walks to point k. A plain
    MoveToPoint, not MoveToPointNoInterrupt: that sets IF_NOINT, and DialogHandler::InitDialog then keeps the
    walk queued on a talk partner (no Stop()), so a second talk started mid-walk stalls behind it again."""
    v, out = C.walk_var(oid), ''
    step = f'    SetGlobalTimer("{WALK_TIMER}","LOCALS",{WALK_SECS})\n' \
        if any(h[:2] == (C.GAME, oid) for h in WALKS_BETWEEN_TALKS) else ''
    for k, (px, py) in enumerate(getattr(ctx, 'dialog_walks', {}).get(oid, []), 1):
        if (px, py) in (C.FLEE_POINT, C.GO_POINT) or px == C.TRANSFORM_X:
            # FLEE/GO/TRANSFORM of the speaker: only the copy that spoke (C.SPOKE). One whose talk ended without such an
            # order forgets that it spoke once the party is gone.
            order, act = (('FLEE', '\n    '.join(A.flee_actions('Myself'))) if (px, py) == C.FLEE_POINT else
                          ('GO', 'MoveToObject(Player1)') if (px, py) == C.GO_POINT else
                          (f'TRANSFORM into object {py}',
                           f'CreateCreatureObjectOffset("{ctx.creature(py)}",Myself,[0.0])\n    DestroySelf()'))
            out += f'\n// {order} in a dialog: the copy of object {oid} that spoke does it after the talk ({v} = {k})\n'
            # Eight times a sight-range gap can put the goal behind walls or off the map.
            # Give pathfinding a nearer goal in the same response, with no retry to steal later orders.
            variants = [('', act)]
            if (px, py) == C.FLEE_POINT:
                variants.insert(0, ('  !Range(Player1,8)\n', '\n    '.join(A.flee_actions('Myself', distant=True))))
            for condition, actions in variants:
                out += (f'IF\n  Global("{v}","GLOBAL",{k})\n  Global("{C.SPOKE}","LOCALS",1)\n{condition}THEN\n  RESPONSE #100\n'
                        f'    SetGlobal("{v}","GLOBAL",0)\n    SetGlobal("{C.SPOKE}","LOCALS",0)\n'
                        f'    {actions}\nEND\n')
            out += (f'\nIF\n  Global("{C.SPOKE}","LOCALS",1)\n  !Range(Player1,30)\nTHEN\n  RESPONSE #100\n'
                    f'    SetGlobal("{C.SPOKE}","LOCALS",0)\n    Continue()\nEND\n')
            continue
        if isinstance(py, tuple):               # FETCH: (y, the action that takes the item)
            out += (f'\n// FETCH in a dialog: object {oid} walks to [{px}.{py[0]}] after the talk and takes the item ({v} = {k})\n'
                    f'IF\n  Global("{v}","GLOBAL",{k})\nTHEN\n  RESPONSE #100\n    SetGlobal("{v}","GLOBAL",0)\n'
                    f'    MoveToPointNoInterrupt([{px}.{py[0]}])\n    {py[1]}\nEND\n')
            continue
        if (px, py) == C.PARTY_POINT:
            # the wait: the dialog's owner beside Player1 blocks the path until it has left (actions.py, GO)
            out += (f'\n// GO in a dialog: object {oid} walks to the party after the talk ({v} = {k})\n'
                    f'IF\n  Global("{v}","GLOBAL",{k})\nTHEN\n  RESPONSE #100\n    SetGlobal("{v}","GLOBAL",0)\n'
                    f'    SmallWait(5)\n    MoveToObject(Player1)\nEND\n')
            continue
        if (px, py) == C.COMPUTED_POINT:
            walk = '\n    '.join(R.orders_at(C.walk_point(oid), [f'ActionOverride("DS{oid}",MoveToPoint([@]))'], ctx))
            out += (f'\n// GOXY in a dialog: object {oid} walks to a computed cell after the talk ({v} = {k})\n'
                    f'IF\n  Global("{v}","GLOBAL",{k})\nTHEN\n  RESPONSE #100\n    SetGlobal("{v}","GLOBAL",0)\n'
                    f'    {walk}\nEND\n')
            continue
        # A sight response interrupts MoveToPoint and drops the rest of its queue.
        # Keep WK through that interruption, but never restart a move still in progress.
        resume = any(h[:2] == (C.GAME, oid) for h in RESUMES_AFTER_TALK)
        idle = '  ActionListEmpty()\n' if resume else ''
        clear = f'    SetGlobal("{v}","GLOBAL",0)\n'
        move = f'{step}    MoveToPoint([{px}.{py}])\n'
        actions = move + clear if resume else clear + move
        out += (f'\n// GOXY in a dialog: object {oid} walks to [{px}.{py}] after the talk ({v} = {k})\n'
                f'IF\n  Global("{v}","GLOBAL",{k})\n{idle}THEN\n  RESPONSE #100\n{actions}END\n')
    return out


# Dialogs that start with their chunk's flags known, (game, chunk, address). The junk piles of the pens (GPL 8@0x01e0): each
# of the 15 finds sets one flag, and 13 IFs behind the switch lay what was found. With the flags unknown at the start that
# was 2^13 ways, so the roll was fixed to its first case and every pile held dung (task ds1-untranslated-sites-rest)
# DS2's "Thrust your hand in a pile of treasure?" (GPL 63@0x02be): lflag[4], a theft that worked, is set only by the other
# prompts' code. With it unknown each find went on to a second one, which could not tell how often the pile had been
# robbed (0x06b7; task ds2-award-treasure-hook-tests)
SEED_FLAGS = {('ds1', 8, 0x01e1), ('ds2', 63, 0x02be)}

COPY_TALK_TODO = 'talk trigger for an object not placed in this region (created by TRANSFORM/CLONE?)'


def copy_talks(ctx, regions, placed_in):
    """{(region, oid): (chunk, offset)} of the talk handlers a region's MAS registers for an object whose copies there
    have no dialog: one it does not place and whose CRE has none (talk_cre: another region places the object, or its
    handlers name several dialogs), and one it places that a script also makes copies of (ctx.templates: only the
    placed ones get the ARE actor's dialog), or whose handler a flag chooses (driver.branch_talks: the ARE has the one
    of a new game). The last registration in a MAS wins, as in driver.translate_regions."""
    from translate import driver
    cre = getattr(ctx, 'talk_cre', {})
    return {(rid, oid): (ch, off) for rid in regions
            for branch in [driver.branch_talks(ctx.g, rid, ctx.game)]
            for oid, ch, off in driver.talk_triggers(ctx.g, rid)
            if (oid in ctx.templates or oid in branch if oid in placed_in(rid) else cre.get(oid) != C.dlg_name(ch, off))}


def region_area_names(ctx, rid):
    """The areas a creature of region rid can stand in: the region's own and its open rooms (submaps.open_rooms)."""
    out = [ctx.areas[rid].name]
    import rgn2area
    from translate import submaps
    out += [rgn2area.submap_name(out[0][:2], r, i) for r, i in sorted(submaps.open_rooms(ctx.game)) if r == rid]
    return out


def copy_talk_blocks(ctx, oid, talks):
    """Blocks of creature oid's CRE script for its copy_talks (talks: [(region, dialog)]): every copy that is in
    the registering region takes that region's dialog once, however it got there (CLONE, TRANSFORM, TELEPORT) and
    whatever its name; copies elsewhere keep theirs. TT<oid> (LOCALS) = the region whose dialog it took.
    Where the region also places the object, its placed actors run the block too (they have the dialog already, from
    the ARE). It then waits for an empty action list: a block that fires clears the queue, and the area script may
    have just given a placed actor an order there (D1RG0B: DestroySelf for 111, 115 and 197). They pass it in their
    first idle script round, so it does not undo a dialog that a talk gives them later (SetDialog).
    A handler that a flag chooses (driver.branch_talks) has a block per branch with the flag's test and a mark of its
    own, so every actor takes the other dialog once when the flag changes, in whichever room it stands."""
    from translate import driver
    v, out = f'TT{oid}', ''
    branches = {rid: driver.branch_talks(ctx.g, rid, ctx.game).get(oid) for rid, _d in talks}
    for rid, d, test, mark in [x for rid, d in talks for x in (
            [(rid, C.dlg_name(ch, off), f'  {t}\n', rid + 256 * n) for n, (ch, off, t, _) in enumerate(branches[rid])]
            if branches[rid] else [(rid, d, '', rid)])]:
        placed = any(act.get('oid') == oid for act in ctx.areas[rid].actors)
        names = region_area_names(ctx, rid)
        area = ''.join(f'  AreaCheck("{n}")\n' for n in names)
        if len(names) > 1:
            area = f'  OR({len(names)})\n' + area
        out += (f'\n// CREATE_TALKTO_TRIGGER of object {oid} in region {rid:02X}, which '
                + ('gives it one of two talks by a flag' if test else
                   'places it and also gets created copies' if placed else 'does not place it') + '\n'
                f'IF\n{area}{test}  !Global("{v}","LOCALS",{mark})\n'
                + ('  ActionListEmpty()\n' if placed else '') +
                f'THEN\n  RESPONSE #100\n    SetGlobal("{v}","LOCALS",{mark})\n    SetDialog("{d}")\n'
                '    Continue()\nEND\n')
    return out


def allegiance_blocks(ctx, oid, *, converted=False):
    """Blocks of template oid's CRE script (shared by its TRANSFORM/CLONE copies): DS's SET_ALLEGIANCE sets
    every object of the id, ChangeEnemyAlly only one, so each instance applies the EA in AL<oid> (GLOBAL) once,
    noting it in its own AL<oid> (LOCALS). A copy made after the change gets it too."""
    from translate.actions import allegiance_var, faction_var
    v, fv = allegiance_var(oid), faction_var(oid)
    guard = ''
    if converted:
        import objid
        guard = f'  CheckStat(Myself,{oid},{objid.STAT})\n'
    out = ''
    entries = ctx.allegiances.get(oid, ())
    for ea in sorted(e for e in entries if isinstance(e, int)):
        out += (f'\n// SET_ALLEGIANCE of object {oid} reaches all its copies\n'
                f'IF\n{guard}  Global("{v}","GLOBAL",{ea})\n  !Global("{v}","LOCALS",{ea})\n'
                f'THEN\n  RESPONSE #100\n    SetGlobal("{v}","LOCALS",{ea})\n    ChangeEnemyAlly(Myself,{ea})\nEND\n')
    for s in sorted(e[1] for e in entries if isinstance(e, tuple)):     # ('mark', s): DS2 faction (ds2_set_allegiance)
        out += (f'\n// DS2 SET_ALLEGIANCE faction mark of object {oid} reaches all its copies\n'
                f'IF\n  Global("{fv}","GLOBAL",{s + 1})\n  !Global("{fv}","LOCALS",{s + 1})\n'
                f'THEN\n  RESPONSE #100\n    SetGlobal("{fv}","LOCALS",{s + 1})\n    ChangeSpecifics(Myself,{s})\nEND\n')
    return out


MIRROR_STEPS = 6                               # copies in range that mirror_blocks counts without a block that fires


_REMOVE_COPY = re.compile(r'^([ \t]*)(?:ActionOverride\("(DS(\d+)(?:_\d+)?)",DestroySelf\(\)\)|DestroySelf\(\))', re.M)


def leave_range_counts(ctx, src):
    """Run after instance expansion and room mail, so the adjustment follows the actual removal
    (including numbered copies), not the request. DestroySelf gets no Die() pass. Subtract the
    target's own 0/1 membership, never the caller's, even when several copies share the script."""
    import glob, readahead

    held = {f'DS{o}': sorted(C.mirror_key_var(o, k) for k in keys)
            for o, keys in getattr(ctx, 'range_mirrors', {}).items() if keys}
    if not held:
        return
    # A bare DestroySelf in a shared talk belongs to the speaker. Only that speaker's
    # own flags can be set, so the other possible speakers contribute zero.
    speakers = {name: sorted(v for o in oids for v in held.get(f'DS{o}', ()))
                for name, oids in ctx.speakers.items()}

    def remove(m):
        pad, target, oid = m.groups()
        counts = held.get('DS' + oid, ()) if target else own
        actions = []
        for v in counts:
            act = f'GlobalSubGlobal("{v}","MYAREA","{v}","LOCALS")'
            actions.append(pad + (f'ActionOverride("{target}",{act})' if target else act) + '\n')
        before = ''.join(actions)
        # Partial builds can retain already expanded scripts.
        if text.startswith(before, m.start() - len(before)):
            return m[0]
        return before + m[0]

    for folder, ext in (('baf', '.baf'), ('dlg', '.d')):
        paths = glob.glob(os.path.join(src, folder, '*' + ext))
        for path, text in readahead.texts(paths, newline=None):
            if 'DestroySelf()' not in text:
                continue
            stem = os.path.basename(path)[:-len(ext)]
            own = (held if folder == 'baf' else speakers).get(stem, ())
            changed = _REMOVE_COPY.sub(remove, text)
            if changed != text:
                with open(path, 'w', encoding='utf-8', newline='\n') as f:
                    f.write(changed)


def mirror_blocks(ctx, oid):
    """Blocks of creature oid's CRE script that keep its RANGE mirrors (core.mirror_formula, driver.range_mirror):
    for each tested range r, area variable (MYAREA) DSRG<oid>_<r> counts the copies of the creature in that area
    that have Player1 within r. An area variable, not a GLOBAL: GemRB runs no script of an area without the
    party, so a copy counted when the party leaves keeps its 1 until the party is back, and only that area's
    readers see it (task range-mirror-stale-count). Its copies share this script, so each one notes in its own
    LOCALS of the same name that it is counted and
    adds or takes 1 only when that changes (a 0/1 flag would be fought over by a near and a far copy). A dying
    copy leaves the count in its last script pass (Die(); Continue() so every range gets its block in that one
    pass). The far block has !Die() too: the first Die block's IncrementGlobal is queued, so a later range's
    Die block queues its SetGlobal instead of running it at once, and the far block would still see LOCALS 1
    and take the copy off twice (task instant-sets-unheld-blocks-audit). First in the script.
    A block that fires stops what the creature is doing, its walk too (GameScript::Update calls Stop()), and its
    NOORDERS handler then ran in the middle of the road. So blocks that never fire do the counting: their conditions
    set both variables (TriggerSetGlobal, always true) and end in False(). No trigger adds, so there is one such block
    per count below MIRROR_STEPS; the blocks that fire are left for more copies than that (task
    ds2-schedule-arrival-noted-early).
    A key (r, other) measures to creature `other` instead (task range-creature-pair): Range("DS<other>", r),
    and a dead `other` counts as far (DS: 999)."""
    out = ''
    for key in sorted(ctx.range_mirrors.get(oid, ()), key=lambda k: k if isinstance(k, tuple) else (k, 0)):
        r, other = key if isinstance(key, tuple) else (key, None)
        v = C.mirror_var(oid, r, other)
        leave = f'    SetGlobal("{v}","LOCALS",0)\n    IncrementGlobal("{v}","MYAREA",-1)\n'
        if other is None:
            who, near, far = 'the party', f'  Range(Player1,{r})\n', f'  !Range(Player1,{r})\n'
        else:
            o = f'"{C.obj_script_name(other)}"'
            who = f'object {other}'
            near = f'  Range({o},{r})\n  !StateCheck({o},{C.STATE_DEAD})\n'
            far = f'  OR(2)\n    !Range({o},{r})\n    StateCheck({o},{C.STATE_DEAD})\n'
        quiet = ''.join(
            f'IF\n  Global("{v}","LOCALS",{was})\n  Global("{v}","MYAREA",{n + was})\n  !Die()\n{test}'
            f'  TriggerSetGlobal("LOCALS{v}",{1 - was})\n  TriggerSetGlobal("MYAREA{v}",{n + 1 - was})\n  False()\n'
            f'THEN\n  RESPONSE #100\n    NoAction()\nEND\n\n'
            for was, test in ((0, near), (1, far)) for n in range(MIRROR_STEPS))
        out += (f'\n// RANGE mirror: {v} (MYAREA) = copies of object {oid} in this area with {who} within {r} '
                'search squares; read by scripts that are neither side\n'
                f'IF\n  Die()\n  Global("{v}","LOCALS",1)\nTHEN\n  RESPONSE #100\n{leave}    Continue()\nEND\n\n'
                f'{quiet}'
                f'IF\n  !Die()\n{near}  Global("{v}","LOCALS",0)\nTHEN\n  RESPONSE #100\n'
                f'    SetGlobal("{v}","LOCALS",1)\n    IncrementGlobal("{v}","MYAREA",1)\nEND\n\n'
                f'IF\n  !Die()\n{far}  Global("{v}","LOCALS",1)\nTHEN\n  RESPONSE #100\n{leave}END\n')
    return out


def _arena_wave_ids(builder):
    """Sorted creature object ids that DS1 GPL 2 writes into gnum[5..11] via NAMETONUM(name(-oid))."""
    cached = getattr(builder.ctx, '_arena_wave_ids', None)
    if cached is not None:
        return cached
    ids = set()
    def walk(x):
        if isinstance(x, tuple):
            if len(x) == 2 and x[0] == 'call' and x[1].name == 'NAMETONUM' and x[1].args:
                a = C.unwrap(x[1].args[0])
                if a[0] == 'name':
                    ids.add(abs(a[1]))
            for y in x:
                walk(y)
        elif isinstance(x, list):
            for y in x:
                walk(y)
        elif hasattr(x, 'args'):
            for y in x.args:
                walk(y)
    for ins in builder.chunk(('GPL ', 2)).ins:
        walk(ins)
    res = sorted(ids)
    builder.ctx._arena_wave_ids = res
    return res


def bout_blocks(ctx, rid):
    """Area-script block ending an arena bout (REQUEST 14, actions.arena_bout): once one side is dead the
    held handlers run again (GPL 2 goes on to 'Gladiators: Step forward'). First in the script: it fires once."""
    if rid not in getattr(ctx, 'bout_regions', ()):
        return ''
    # DSUN 87B3:11AC removes every 296, 171 and 269 left, whoever won, before GPL 2 goes on. A trigger on
    # the name also sees corpses (Kill leaves HP, and the newest copy of a shared name wins the lookup), so
    # count instead: copies - deaths - removed so far = survivors. ActionOverride skips a dead newest copy
    # for a living one (GameScript::ExecuteAction, CheckDeadException), so each pass removes one survivor.
    ended = f'IF\n  Global("{A.BOUT_VAR}","GLOBAL",1)\n' + ''.join(f'  {l}\n' for l in A.bout_over())
    copies = {}
    for oid in [A.BOUT_CELGOR, *(oid for oid, _, _ in A.BOUT_FOES)]:
        copies[oid] = copies.get(oid, 0) + 1
    cleanup = ''
    for oid, n in copies.items():
        name, rm = C.obj_script_name(oid), f'{A.BOUT_VAR}RM{oid}'
        for dead in range(n):
            cleanup += (ended + f'  Global("SPRITE_IS_DEAD{name}","GLOBAL",{dead})\n'
                        f'  GlobalLT("{rm}","GLOBAL",{n - dead})\nTHEN\n  RESPONSE #100\n'
                        f'    IncrementGlobal("{rm}","GLOBAL",1)\n'
                        f'    ActionOverride("{name}",DestroySelf())\nEND\n\n')
    al_resets = ''.join(f'    SetGlobal("{C.alive_var(oid)}","MYAREA",0)\n'
                        for oid in copies if oid in getattr(ctx, 'alive_mirrors', ()))
    return ('// REQUEST 14 (ARENA_BOUT): the bout is over once one side is dead\n' + cleanup + ended +
            f'THEN\n  RESPONSE #100\n{al_resets}    SetGlobal("{A.BOUT_VAR}","GLOBAL",2)\nEND\n\n')


def cell_regions(ctx, placed_in):
    """{rid: {(DSC* global, speaker's script name or None, scope of the last value sent)}} the dialogs spoken in each
    region test (driver.note_cells): the region the dialog was built for, the regions of the scripts that start it, the
    regions whose MAS gives it to a creature, and the regions its speakers are placed in. A test of the speaker's own
    cell (DSCM*) has an entry per copy placed there, and one for a creature that only comes there from another region
    (DS2 64: placed in 3D, also talks in 3E). Its areas share the last value sent (GLOBAL): with one each (MYAREA), an
    area it comes back to would take what the other one told it for its own."""
    given = {}                                 # dialog -> the creatures that get it later, by SetDialog or a click
    for oid, ds in getattr(ctx, 'click_dialogs', {}).items():
        for d in ds:
            given.setdefault(d, set()).add(oid)
    for who, d in getattr(ctx, 'dialog_given', ()):
        given.setdefault(d, set()).add(who)

    def speakers_of(name, seen=()):
        """The creatures speaking talk dialog `name`; one that hands itself another dialog speaks that one too."""
        who = set(ctx.speakers.get(name, ()))
        for w in given.get(name, ()):
            who |= {w} if isinstance(w, int) else speakers_of(w, (*seen, name)) if w not in seen else set()
        return who
    out = {}
    for name, (names, regions) in getattr(ctx, 'dialog_cells', {}).items():
        talks = getattr(ctx, 'talk_regions', {}).get(name, {})
        guests = {rid: oids - placed_in.get(rid, set()) for rid, oids in talks.items() if rid in ctx.areas}
        roams = {C.obj_script_name(oid) for oid in set().union(*guests.values())
                 if sum(oid in placed for placed in placed_in.values()) <= 1}      # not copies of their own
        rids = set(regions) | {h[2] for h in ctx.dialog_hosts.get(name, ())} | set(guests)
        speakers = speakers_of(name)
        rids |= {rid for rid, placed in placed_in.items() if speakers & placed}
        for rid in rids:
            mine = out.setdefault(rid, set())
            mine.update((n, None, 'GLOBAL') for n in names if C.CELL_VAR.fullmatch(n).group(1) != 'M')
            who = {C.obj_script_name(oid) for oid in speakers - set().union(*placed_in.values())}   # created later
            who |= {C.obj_script_name(oid) for oid in guests.get(rid, ())}
            if rid in ctx.areas:
                who |= {act.get('script_name') or C.obj_script_name(act['oid']) for act in ctx.areas[rid].actors
                        if act.get('oid') in speakers}
            mine.update((n, w, 'GLOBAL' if w in roams else 'MYAREA')
                        for n in names if C.CELL_VAR.fullmatch(n).group(1) == 'M' for w in who)
    return out


_STARTED = re.compile(r'StartDialogOverride\("(\w+)"')


def cell_blocks(ctx, rid, names):
    """Area-script blocks keeping each DSC* cell global (core._pos_cmp in dialogs) = its owner (Player1, or the
    creature named in it) stands in its cells of this area. A speaker's own cell (DSCM*) goes to the speaker's
    LOCALS, with the last value sent kept in the scope cell_regions gives. At the script's top, ending in Continue():
    they must run every tick."""
    a = ctx.areas[rid]
    out = ''
    for name, speaker, scope in sorted(names, key=lambda n: (n[0], n[1] or '')):
        rs = C.cell_rects(areaproj.of(a, ctx.scale), C.cell_var_bounds(name))
        oid = C.CELL_VAR.fullmatch(name).group(1)
        who = f'"{speaker}"' if speaker else f'"{C.obj_script_name(int(oid))}"' if oid else 'Player1'
        var = name.replace('DSCM', f'DSC{speaker[2:]}', 1) if speaker else name

        def keep(v):
            tell = f'    ActionOverride({who},SetGlobal("{name}","LOCALS",{v}))\n' if speaker else ''
            return f'THEN\n  RESPONSE #100\n    SetGlobal("{var}","{scope}",{v})\n{tell}    Continue()\nEND\n'
        out += f'\n// dialog cell test {name}{f" of {speaker}" if speaker else ""} (gap-cond-event-cell-dialogs)\n'
        if not rs:                     # no such cell in this area: never true here
            out += f'IF\n  Global("{var}","{scope}",1)\n{keep(0)}'
            continue
        boxes = ['%s[%d.%d.%d.%d]' % ((who,) + tuple(r)) for r in rs]
        inside = '\n  '.join(([f'OR({len(boxes)})'] if len(boxes) > 1 else []) + [f'Exists({b})' for b in boxes])
        outside = '\n  '.join(f'!Exists({b})' for b in boxes)
        for v, cond in ((1, inside), (0, outside)):
            out += f'IF\n  !Global("{var}","{scope}",{v})\n  {cond}\n{keep(v)}'
    return out


def box_cell_blocks(ctx, rid, text):
    """Leading blocks for `text`, the script of a move box or an exit, that set the party's DSC*
    cell globals which the dialogs it starts test. The area script keeps them too (cell_blocks), but it runs once in
    16 ticks on a turn of its own: the box could open its dialog on the cell Player1 stood in the turn before (D2RG37's
    way out of the jungle, task ds2-box-dialog-cell-race). A test that box_cells answers stays right either way. The conditions do the work and no block fires: a block
    that ends in Continue() would clear an Entered the handler has not answered yet."""
    known = getattr(ctx, 'dialog_cells', {})
    names = {n for d in _STARTED.findall(text) for n in known.get(d, ((), ()))[0]
             if C.CELL_VAR.fullmatch(n).group(1) is None}
    a, out = ctx.areas[rid], ''
    for name in sorted(names):
        boxes = ['Player1[%d.%d.%d.%d]' % tuple(r) for r in C.cell_rects(areaproj.of(a, ctx.scale), C.cell_var_bounds(name))]
        inside = ([f'OR({len(boxes)})'] if len(boxes) > 1 else []) + [f'Exists({b})' for b in boxes]
        for v, cond in ((1, inside), (0, [f'!Exists({b})' for b in boxes])):
            if v and not boxes:                            # no such cell in this area
                continue
            out += 'IF\n' + ''.join(f'  {t}\n' for t in (*cond, f'TriggerSetGlobal("GLOBAL{name}",{v})', 'False()')) + \
                'THEN\n  RESPONSE #100\n    NoAction()\nEND\n'
    return out and f'// the cells its dialogs test, as of this turn (bafbuild.box_cell_blocks)\n{out}\n'


def use_toggle(ctx, area, oid):
    """Start actions of a USE click on object `oid` in `area`: DS toggles an object whose item type has IT1R flag 1
    before its USE trigger runs (doors.used_toggle_ids), so ask the area script to toggle its scenery door, if the
    region has one (placed once there with two resting frames)."""
    from translate.actions import toggle_var
    grp = next((g for _w, g, _t in getattr(area, 'door_groups', []) if g[0].used and g[0].oid == oid), None)
    if grp is None:
        return []
    ref = C.DoorRef(f'DR{oid}', None, [], True, False)
    ctx.toggle(ref)
    return [f'SetGlobal("{toggle_var(ref)}","GLOBAL",1)']


REST_SCRIPT = 'BALDUR'     # GemRB's global script (Interface::GlobalScript), run every AI update by the Game
# DSUN.EXE's rest (segment 38 entry 0, file 0x8066d; ds1-rest-cures-poison): with a standing cleric or druid above
# level 4, each member gets Cure Disease, Remove Curse and Remove Paralysis (powers 0x60, 0x67, 0x69 = SPIN 97,
# 104, 106, cast through 0x5b8:0x20 by the helper at 0x809a2). The port's curses and paralyses are all timed and
# run out over the rest's 8 hours; its disease (Cause Disease, opcode 78) lasts until cured, so Cure Disease is
# the one to cast. A druid above 6 also casts Neutralize Poison (0x76 = SPIN 119), but DS1 then hurts every
# member poisoned when the rest began for 1000 (0x4e0:0x61 = seg 5 entry 0x18da, plain damage) from conditions
# it copied before the cures, so the cure saves no one; the port's Poison already kills when the rest's 8 hours
# pass its delayed 1000 damage, and casting Neutralize Poison here could beat it, so it is left out.
REST_CURES = ('DSSP097',)
REST_HEALERS = (3, 11)     # class ids: cleric, druid (character-rules "Engine mapping"); LevelInClass reads combos
REST_CURE_LEVEL = 5


def device_trips(ctx):
    """Clear busy, visible members only after GPL 47 chose a teleport."""
    from translate import submaps
    out = []
    for (tx, ty), trip in A.DEVICE_TRIPS.items():
        area, x, y = ctx.point(0x27, tx, ty)
        test = f'Global("DS47TRIP","MYAREA",{trip})'
        out.append(submaps.clear_for_travel([test]))
        out.append(f'IF\n  {test}\nTHEN\n  RESPONSE #100\n    SetGlobal("DS47TRIP","MYAREA",0)\n')
        out.extend(f'    ActionOverride(Player{k},LeaveAreaLUA("{area}","",[{x}.{y}],0))\n'
                   for k in range(1, 7))
        out.append('END\n\n')
    return ''.join(out)


def rest_cure_blocks():
    """Global-script blocks: after a rest, each living party member who is a cleric or druid of REST_CURE_LEVEL+
    casts the rest cures on every party slot (DS1 takes the best level of the standing members; a second healer
    casts them again, which changes nothing)."""
    out = [f'// DS1 rest cures: a living cleric or druid of level {REST_CURE_LEVEL}+ cures disease '
           f'(bafbuild.REST_CURES)\n']
    acts = ''.join(f'    ApplySpellRES("{s}",Player{k})\n' for s in REST_CURES for k in range(1, 7))
    for p in range(1, 7):
        cls = ''.join(f'  LevelInClassGT(Player{p},{REST_CURE_LEVEL - 1},{c})\n' for c in REST_HEALERS)
        out.append(f'IF\n  PartyRested()\n  !StateCheck(Player{p},{C.STATE_DEAD})\n  OR({len(REST_HEALERS)})\n{cls}'
                   f'THEN\n  RESPONSE #100\n{acts}    Continue()\nEND\n')
    return out


def charges_block():
    """Global-script block: the drinks in DS2's font and Cup of Life, the fans' facings (core.FIELD7_CHARGED), once
    per game."""
    acts = ''.join(f'    SetGlobal("{C.field7_name(o)}","GLOBAL",{C.ITEM_CHARGES[o]})\n' for o in C.FIELD7_CHARGED
                   if C.ITEM_CHARGES.get(o))
    return (f'// the drinks in the font and the Cup of Life, the way the fans face (bafbuild.charges_block)\n'
            f'IF\n  Global("DSF7INIT","GLOBAL",0)\nTHEN\n  RESPONSE #100\n{acts}'
            f'    SetGlobal("DSF7INIT","GLOBAL",1)\n    Continue()\nEND\n') if acts else ''


def rest_baf(ctx, src_dir, extra=''):
    """Stage A: <src>/baf/BALDUR.baf moves the DS clock timers (core.CLOCK) on by 7 DS hours after a rest.
    GemRB's rest (hardcoded 8 IE hours, 36,000 ticks) advances them by 1 DS hour; DS's by 8. Game::RestParty
    raises PartyRested on the Game (and the area) as well as on PC scripts (DS PCs have none), so the global
    script sees it. Every running timer moves back by the difference; one with less left than that expires
    (set to 1: timer values are unsigned, a subtraction below 0 would wrap). The two blocks of a timer test
    its value before the rest, so they exclude each other. Expired and unset timers stay as they are. A rest
    repeated until healed ("Heal Party on Rest", off by default) counts once. `extra`: more blocks for the
    global script (journal.blocks). DS2: charges_block last. Returns the number of timers."""
    shift = C.DS_REST_TICKS - C.IE_REST_TICKS
    timers = sorted({C.clock_timer(n, k) for n, ks in getattr(ctx, 'clock', {}).items() for k in ks})
    out = [f'// DS rest = 8 DS hours ({C.DS_REST_TICKS} ticks); GemRB\'s adds {C.IE_REST_TICKS}: after a rest move\n'
           f'// every running DS clock timer on by the other {shift} ticks (bafbuild.rest_baf).\n']
    for t in timers:
        for test, act in ((f'GlobalGT("{t}","GLOBAL",{shift})', f'IncrementGlobal("{t}","GLOBAL",-{shift})'),
                          (f'GlobalLT("{t}","GLOBAL",{shift + 1})', f'SetGlobal("{t}","GLOBAL",1)')):
            out.append(f'IF\n  PartyRested()\n  GlobalTimerNotExpired("{t}","GLOBAL")\n  {test}\n'
                       f'THEN\n  RESPONSE #100\n    {act}\n    Continue()\nEND\n')
    out += rest_cure_blocks()
    if ctx.game == 'ds2':
        # DS2 ovr26+0x14D5 sweeps all combat objects once at combat end.
        # Rest visits party slots only. Neither path runs on timer expiry.
        out.append('''IF
  CombatCounterGT(0)
  Global("D2STONED","GLOBAL",0)
THEN
  RESPONSE #100
    SetGlobal("D2STONED","GLOBAL",1)
    Continue()
END
IF
  CombatCounter(0)
  Global("D2STONED","GLOBAL",1)
THEN
  RESPONSE #100
    SetGlobal("D2STONED","GLOBAL",0)
    ApplySpellRES("D2STONE",Player1)
    ApplySpellRES("D2UNSTON",Player1)
    Continue()
END
IF
  PartyRested()
THEN
  RESPONSE #100
    ApplySpellRES("D2UNSTON",Player1)
    Continue()
END
''')
    _write(os.path.join(src_dir, 'baf'), REST_SCRIPT, '\n'.join(out + ([extra] if extra else [])
                                                                 + ([charges_block()] if ctx.game == 'ds2' else [])))
    return len(timers)


def translate_inits(ctx, regions, src_dir):
    """Stage A for scripts, for every region with a MAS chunk:
      <AREA>.baf      region init (+ dispatch blocks of object triggers whose object is no actor)
      <AREA><nn>.baf  move-trigger handlers, added to the area as proximity regions
      DS<oid>.baf     object-trigger dispatch for objects that are actors (set as their CRE script)
    Dialogs that handlers start are queued on ctx (drain them afterwards). TODOs are appended to
    <src>/todo/todo_rgnXX.txt. Returns {oid: script} for the actor-hosted objects."""
    from translate import driver               # (driver imports dlgbuild; no cycle at module load)
    driver.start_ahead(ctx)                    # script dialogs are built while the scripts are translated
    bdir = os.path.join(src_dir, 'baf')
    os.makedirs(bdir, exist_ok=True)
    todo = {}                                  # rid -> [(script, (where, text, why))]
    area_text = {}                             # rid -> init BAF text
    region_text = {}                           # script name -> move-trigger handler BAF text
    area_extra = {}                            # rid -> dispatch blocks of area-hosted objects
    area_last = {}                             # rid -> those of handlers that never end (endless.py)
    placed_in = {}                             # rid -> placed object ids
    n_scripts = {}                             # rid -> region scripts named so far (<AREA><nn>)
    n_search = {}                              # rid -> scripts of searched copies named so far (searched_copies)
    # the creatures known as each region's scripts are translated (crossregion: a partial Stage A preloads the
    # full build's final set, and takes back those a later dialog's CLONE made, so its regions read the same)
    late, pre = getattr(ctx, 'late_creatures', None), getattr(ctx, 'preloaded_creatures', frozenset())
    ctx.inits_creatures = {}
    ctx.copy_talk = copy_talks(ctx, regions, lambda r: {act['oid'] for act in ctx.areas[r].actors if 'oid' in act})
    for rid in regions:
        if rid not in ctx.g.types.get('MAS ', {}):
            continue
        buildslots.progress(f'region {rid}, {len(area_text)} of {len(regions)} regions done', 'regions')
        if late is not None:
            ctx.creatures.update(pre)
            ctx.creatures.difference_update(late.get(rid, ()))
        ctx.inits_creatures[rid] = set(ctx.creatures)
        ctx.region = rid
        a = ctx.areas[rid]
        placed = placed_in[rid] = {act['oid'] for act in a.actors if 'oid' in act}
        b = InitBuilder(ctx, rid, a.name, placed, pc=f'P{a.name}')
        ctx_state = b                                     # any builder snapshots the ctx (ctx_snapshot)
        units = b.build(rid)
        v = area_value(rid)
        head = (f'{a.name}: area script, generated from MAS {rid} (region {rid:02X}) by '
                f'tools/translate/bafbuild.py.\nInit: runs once per party entry ({AREA_VAR} = {v}); '
                f'{len(units)} unit(s), {len(b.todo)} TODO(s).')
        guard = [f'!Global("{AREA_VAR}","GLOBAL",{v})', f'AreaCheckObject("{a.name}",Player1)']
        clears = movelatch.clears(ctx.g, ctx.game, rid)
        group = MOVE_GROUP.get((ctx.game, rid))
        if group:
            clears.append(f'SetGlobal("{group[1]}","GLOBAL",0)')
        area_text[rid] = forget_block(clears, guard, b.pc) + units_baf(
            units, b.pc, guard, head, start_tail=[f'SetGlobal("{AREA_VAR}","GLOBAL",{v})'], arm_sets=True,
            counting=b.counting())
        if ctx.game == 'ds2':                  # DS1's CREs are all neutral until a script turns them
            area_text[rid] = init_hold(a.name, rid, b.pc, area_text[rid]) + area_text[rid]
        area_text[rid] = arrival_block(a.name, rid, b.pc, units) + area_text[rid]
        todo.setdefault(rid, []).extend((f'{a.name}.baf', t) for t in b.todo)
        # move-trigger handlers -> proximity regions; exits (travel regions, exits.py) -> scripted travel regions
        scripts = {}
        facing = {}                                       # (chunk, off) -> walk-in directions of all its boxes
        for box, off, ch, gate in b.moves:
            facing.setdefault((ch, off), []).append(box_poly(a, ctx.scale, box))
        for r in a.regions:
            if 'handler' in r:
                facing.setdefault(tuple(r['handler'][:2]), []).append(r['poly'])

        n_split = 0                                       # scripts of further box groups, named <AREA>FF down

        def box_scripts(ch, off, kind, boxes, name, every, creatures):
            """The handler's script for `boxes` -> [(boxes, name, InitBuilder, units)]: one, or one per group of boxes
            that answer its cell tests alike (core.WalkBoxes). The first group keeps `name`."""
            nonlocal n_split
            snap = ctx_state.ctx_snapshot()
            h = InitBuilder(ctx, rid, a.name, placed, handler=True, host='region', pc=f'P{name}')
            h.party_walker = creatures
            h.side_ifs = kind == 'proximity region'    # EXIT_RELEASE (start_head) leads the tick's first block
            h.walk_box = C.WalkBoxes(boxes, every)
            C.WALKER_FACING = walk_in_facing(a, ctx.scale, facing.get((ch, off), ()), (ch, off))
            try:
                hu = h.build_handler(ch, off)
            finally:
                C.WALKER_FACING = None
            groups = h.walk_box.groups()
            if len(groups) == 1:
                return [(boxes, name, h, hu)]
            ctx_state.ctx_restore(snap)
            out = []
            for i, grp in enumerate(groups):
                if i:
                    n_split += 1
                    name = f'{a.name}{0x100 - n_split:02X}'
                out += box_scripts(ch, off, kind, grp, name, every, creatures)
            return out

        def creature_script(ch, off, ids, boxes, extra=False):
            """The handler of a box of gate WALKER_ANY, run for each of the creatures `ids` it names; None when it
            does nothing for any of them (GPL 312@0x0001 names 496 only to leave)."""
            nonlocal n_walkers, n_extra
            snap = ctx_state.ctx_snapshot()
            walk = C.WalkBoxes(boxes)
            # Allocate splits from the other end so existing handlers keep their PC globals.
            name = f'{a.name}W{15 - n_extra if extra else n_walkers:X}'
            built = []
            for oid in ids:
                h = InitBuilder(ctx, rid, a.name, placed, handler=True, host='region', pc=f'P{name}_{oid}')
                h.set_walker(oid)
                h.walk_box = walk
                built.append((oid, h, h.build_handler(ch, off)))
            groups = walk.groups()
            if len(groups) > 1:
                ctx_state.ctx_restore(snap)
                return [pair for i, grp in enumerate(groups)
                        for pair in creature_script(ch, off, ids, grp, extra or i > 0)]

            def emit():
                latches, texts, n = [], [], 0
                for oid, h, hu in built:
                    if not h.todo and all(a == CONTINUE or _RESET.match(a) for _u, paths in hu for _f, acts in paths
                                          for a in acts):
                        continue
                    var, block = walker_latch(oid)
                    latches.append(block)
                    texts.append(units_baf(hu, h.pc, [f'Global("{var}","LOCALS",1)'],
                                           f'{C.obj_script_name(oid)} steps in',
                                           start_tail=[f'SetGlobal("{var}","LOCALS",0)'], arm_sets=True, counting=h.counting()))
                    todo[rid] += [(f'{name}.baf', t) for t in h.todo]
                    n += len(h.todo)
                if not texts:
                    return None
                region_text[name] = (f'// {name}: move-trigger handler GPL {ch}@{off:#06x} (region {rid:02X}), creature '
                                     f'region script; {len(texts)} creature(s), {n} TODO(s).\n\n'
                                     + '\n'.join(latches + texts))
                _write(bdir, name, region_text[name])
                return name

            script = emit()
            if script and extra:
                n_extra += 1
            elif script:
                n_walkers += 1
            return [(boxes, script)]

        def handler_script(ch, off, kind, box, boxes, creatures=False):
            """The script of the ARE region `box` (a tuple of cell_box parts), one of the handler's `boxes`."""
            exit_head = kind != 'proximity region'     # travel and walk-in regions: EXIT_RELEASE first
            if (ch, off, kind) in scripts:
                return next(n for grp, n in scripts[(ch, off, kind)] if box in grp)
            made = box_scripts(ch, off, kind, boxes, f'{a.name}{len(scripts):02X}', boxes, creatures)
            seen = set()
            for grp, name, h, hu in made:
                hhead = (f'{name}: move-trigger handler GPL {ch}@{off:#06x} (region {rid:02X}), '
                         f'{kind} script; {len(hu)} unit(s), {len(h.todo)} TODO(s).')
                # region scripts run every tick (Map::UpdateScripts -> InfoPoint::Update), so arm blocks do too.
                # DS moves the party as one figure (the leader's cell): a box fires for Player1 only, else each
                # member walking in after it restarts the handler (and its dialog cancels a 'Yes' teleport)
                who = '[ANYONE]' if kind == 'travel region' else 'Player1'
                latch = [f'Global("{movelatch.var(rid, ch, off)}","GLOBAL",1)'] if any(
                    m[1:3] == (off, ch) for m in movelatch.boxes(ctx.g, ctx.game, rid)) else []
                if group:
                    latch.append(f'Global("{group[1]}","GLOBAL",1)')
                once = ''
                if len(grp) > 1 and kind != 'travel region':
                    hu, once = one_box_dialog(hu, rid, name)
                region_text[name] = once + units_baf(hu, h.pc, [f'Entered({who})'] + latch, hhead,
                                                     start_head=EXIT_RELEASE if exit_head else (),
                                                     arm_sets=True, counting=h.counting())
                if kind == 'walk-in region':
                    region_text[name] = walk_in_guard(a.name, rid) + region_text[name]
                _write(bdir, name, region_text[name])
                if kind != 'walk-in region':           # same GPL as its travel region's script: same TODOs
                    todo[rid] += [(f'{name}.baf', t) for t in h.todo if t not in seen]   # a site once per handler
                    seen.update(h.todo)
            scripts[(ch, off, kind)] = [(grp, name) for grp, name, _h, _u in made]
            return handler_script(ch, off, kind, box, boxes)
        by_creature, creature_boxes = [], {}
        n_walkers = n_extra = 0
        latched = [m for m in movelatch.boxes(ctx.g, ctx.game, rid) if m not in b.moves]   # the init never registers them
        move_boxes = {}                                   # (chunk, off) -> its move boxes as cells
        for box, off, ch, gate in dict.fromkeys([*b.moves, *latched]):
            move_boxes.setdefault((ch, off), []).append((cell_box(a, box),))
        walk_ins = collections.defaultdict(list)          # (chunk, off) -> [(poly, its cells)] of the exit's boxes
        exit_handlers = {tuple(r['handler'][:2]) for r in a.regions if 'handler' in r}

        def leaves(ch, off):
            """Does the handler move the party to another region?"""
            t = exits.handler_teleport(ctx.g, ch, off)    # ctx.g is the GPL data
            return bool(t) and t[0] != rid
        for k, (box, off, ch, gate) in enumerate(dict.fromkeys(b.moves)):
            if leaves(ch, off):
                if (ch, off) not in exit_handlers:        # a GPL that the init calls registers it (GPL 200@0x0d2a)
                    walk_ins[(ch, off)].append((box_poly(a, ctx.scale, box), cell_box(a, box)))
                continue                                  # else a travel region (exits.py), scripted below
            # gate 2: a creature sets the box off too. GemRB's region fires for the party or (TRAP_NPC) for the
            # others, so the creatures the handler names get a region of their own over the same box
            ids = walker_ids(ctx, ch, off) if gate == WALKER_ANY else []
            a.regions.append({'name': f'Move{k}', 'type': 0, 'poly': box_poly(a, ctx.scale, box),
                              'trapped': 1, 'flags': TRAP_INVISIBLE | TRAP_RESET,
                              'script': handler_script(ch, off, 'proximity region', (cell_box(a, box),),
                                                       move_boxes[(ch, off)], bool(ids))})
            if ids:
                cells = (cell_box(a, box),)
                creature_boxes.setdefault((ch, off), (ids, []))[1].append(cells)
                by_creature.append(({**a.regions[-1], 'name': f'Move{k}C',
                                     'flags': TRAP_INVISIBLE | TRAP_RESET | TRAP_NPC}, ch, off, cells))
        # Exit regions: GemRB runs a travel region's script instead of travelling when it has no destination
        # (Map::UseExit, once the party is gathered); the handler's party TELEPORT then moves the party
        # Walking into an exit: GemRB takes a travel region only for an actor ordered to use it (an exit click;
        # gemrb-facts, "Walking into an exit never travels"), while DS runs the handler when the party steps in.
        # So each exit also gets a proximity region running the same handler for Player1 (as the Move<k>
        # regions), with the same EXIT_RELEASE head as the travel script. Proximity regions fire once per entry:
        # after a 'No' the prompt waits until Player1 has left the region. GemRB counts an actor in one trap at a
        # time (IF_INTRAP, cleared once it is outside that trap's outline), so stepping from one box into a
        # touching box is a new entry: the touching boxes of one exit become one polygon (merge_boxes; D1RG26's
        # hole is three boxes in a U). A party placed inside an exit box gets no prompt (walk_in_guard).
        for r in a.regions:
            if 'handler' in r:
                walk_ins[tuple(r['handler'][:2])].append((r['poly'], cell_box(a, r.pop('cells'))))
        for r in a.regions:
            if 'handler' in r:
                ch, off = r.pop('handler')[:2]
                exits_of = walk_ins[(ch, off)]
                r['script'] = handler_script(ch, off, 'travel region', next((c,) for p, c in exits_of if p is r['poly']),
                                             [(c,) for _p, c in exits_of])
                r['dest_area'] = r['dest_entrance'] = ''
        # named after every travel script, so those keep the names they had before walk-in regions
        # The new game's start (build_game/build_ds2 set a.arrivals) gets no walk-in region: GemRB raises
        # Entered(Player1) for a party placed inside the box, so DS1's start in D1RG2A's pen (inside the pen
        # gate's exit box) opened the exit handler at once and held the party (baseline-regression-2026-12-19-1).
        # For travel arrivals the script drops the initial Entered (walk_in_guard).
        arrivals = getattr(a, 'arrivals', ())
        def parts(poly, exits_of):
            """The cells of the exit boxes that merge_boxes joined into `poly`."""
            return tuple(c for p, c in exits_of
                         if p is poly or in_poly(poly, sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)))
        for box, off, ch, gate in latched:
            if leaves(ch, off):
                walk_ins[(ch, off)].append((box_poly(a, ctx.scale, box), cell_box(a, box)))
        walk_polys = [(ch, off, poly, parts(poly, exits_of)) for (ch, off), exits_of in walk_ins.items()
                      for poly in merge_boxes([p for p, _c in exits_of])
                      if not any(in_poly(poly, x, y) for x, y in arrivals)]
        a.regions += [{'name': f'Walk{k}', 'type': 0, 'poly': poly, 'trapped': 1,
                       'flags': TRAP_INVISIBLE | TRAP_RESET, 'script': handler_script(ch, off, 'walk-in region', box,
                                                                                    [w[3] for w in walk_polys if w[:2] == (ch, off)])}
                      for k, (ch, off, poly, box) in enumerate(walk_polys)]
        a.regions += [{'name': f'Late{k}', 'type': 0, 'poly': box_poly(a, ctx.scale, box), 'trapped': 1,
                       'flags': TRAP_INVISIBLE | TRAP_RESET,
                       'script': handler_script(ch, off, 'proximity region', (cell_box(a, box),), move_boxes[(ch, off)])}
                      for k, (box, off, ch, gate) in enumerate(latched) if not leaves(ch, off)]
        walkers = {(ch, off): creature_script(ch, off, ids, boxes)
                   for (ch, off), (ids, boxes) in creature_boxes.items()}
        a.regions += [{**r, 'script': name} for r, ch, off, cells in by_creature
                      for grp, name in walkers[ch, off] if name and cells in grp]
        a.regions += carriers(a, ctx, rid, [{n for _grp, n in made if n} for made in walkers.values()], region_text)
        a.regions += carriers(a, ctx, rid, [{n for _grp, n in made} for made in scripts.values()], region_text)
        n_scripts[rid] = len(scripts)
    ctx.creatures.update(pre)
    # DS1 GPL 98 random encounters: the templates' sight handler, their AL<oid> hostility and the area blocks,
    # before the handler loop writes the templates' DS<oid> scripts (encounters.py)
    enc_handlers = E.register(ctx, list(area_text))
    enc_text = {rid: E.area_blocks(ctx, rid, enc_handlers) for rid in area_text}
    # DS2 GPL 196/197's NPC day schedule: the blocks that carry out its calls (schedule.py)
    for rid in area_text:
        ar = ctx.areas[rid]
        enc_text[rid] += S.area_blocks(ctx, rid, {
            '_geom': areaproj.of(ar, ctx.scale), '_mirror': ctx.range_mirror,
            '_scenery': lambda oid, rid=rid: oid in scenery_ids(ctx, rid)} if hasattr(ar, 'crop') else {})
    # object triggers: handlers register more handlers, so work until nothing new appears
    # an item that an init or a dialog CLONEs is in ctx.creatures too, but it is no actor and runs no DS<oid>: its
    # handlers go to the area (DS2 30040's PICKUP and 30057's USE, DS1 30107's USE; ds2-item-30040-pickup-dead-script)
    actors = set().union(*placed_in.values()) | {o for o in ctx.creatures if C.item_res(o) is None}
    actors |=getattr(ctx, 'outside_actors', frozenset())   # a partial Stage A: placed in regions not built (crossregion)
    done, blocks = set(), {}                   # blocks: (host, key) -> [(order, text)]
    done |= getattr(ctx, 'foreign_handlers', set())   # a partial Stage A: other regions' handlers (crossregion)
    pickup_done = set()                        # (host key, oid) whose PICKUP detector blocks are written
    click_uw_fallback = set()                  # (rid, oid) whose no-item click fallback block is written
    fight_over_done = set()                    # regions whose DS2 fight-over latch/reset blocks are written
    item_use_done = set()                      # (rid, item) whose inventory-use reset block is written
    arm_blocks = {}                            # host key -> ArmSets blocks of its handlers (at the script's top)
    dstats, dreasons, dtodo = collections.Counter(), collections.Counter(), []
    calls_done, call_text = set(), {}
    # A CLONE/TRANSFORM in one handler makes its object a creature (ctx.creatures), whose handlers belong in its
    # DS<oid>. A handler of that object may already have run hosted on the area: what each area-hosted handler
    # added (blocks, TODOs) is kept in area_hosted, so it can be taken back and the handler run again as actor.
    area_hosted = {}                           # ((letter, oid), i) -> [(dict, key, entry)] it added
    made = None                                # the current handler's list in area_hosted (None: actor host)
    use_todos = set()                          # item USE handlers' TODOs written (once, not per region)

    def item_use(rid, oid, ch, off, kind, pc, registered, other=None):
        """The inventory USE handler GPL (ch, off) of item `oid`, hosted by region `rid`'s area script. `other`: it is
        the handler of a USEWITH of `oid` with that item, both in the pack."""
        a, var = ctx.areas[rid], iu_var(oid)
        ctx.region = rid
        ctx.item_uses = getattr(ctx, 'item_uses', set()) | {oid}
        if ctx.game == 'ds1' and oid == metalwand.ITEM:          # no walk of GPL 85: written as one piece
            metalwand.write_dialog(ctx, src_dir)
            ctx.dialog_hosts.setdefault(metalwand.DIALOG, set()).add(('area', oid, rid))
            blocks.setdefault(('area', rid), []).append((-2, metalwand.area_blocks(
                ctx.chunk(ch), a, rid, ctx.scale, var, DIALOG_START.format(metalwand.DIALOG))))
            return
        h = InitBuilder(ctx, rid, a.name, placed_in.get(rid, set()), handler=True, host='area', owner=oid, pc=pc,
                        gname={5: 'Player1', 6: 'Player1'})     # gname[6]: the user, gname[7]: the item (no actor)
        h.dlg_gname = dict(h.gname)
        h.other_is_owner, h.usewith_item = True, oid            # gname[7] and gname[8] are the item
        if other is not None:                                   # gname[7] is the item used on `oid`
            h.usewith_item, h.carried_pair = other, True
        h.actor = 'pc'
        hu = h.build_handler(ch, off)
        if ctx.game == 'ds1' and rid == 0x1d and oid == 30042:
            blocks.setdefault(('area', rid), []).append((-2, bottle_wind(ctx)))
        head = (f'{kind} handler of item {oid}: GPL {ch}@{off:#06x} (region {rid:02X}); {len(hu)} unit(s), '
                f'{len(h.todo)} TODO(s).')
        blocks.setdefault(('area', rid), []).append((-2, units_baf(
            hu, h.pc, registered + [f'Global("{var}","MYAREA",1)'], head, start_tail=[f'SetGlobal("{var}","MYAREA",0)'],
            arm_sets=True, arm_out=arm_blocks.setdefault(('area', rid), []), counting=h.counting())))
        if (rid, oid) not in item_use_done:
            item_use_done.add((rid, oid))
            blocks[('area', rid)].append((len(DISPATCH_ORDER) + 1, item_use_reset(oid)))
        for t in h.todo:
            if (oid, t) not in use_todos:
                use_todos.add((oid, t))
                todo.setdefault(rid, []).append((f'inventory use of item {oid}', t))

    # items whose handler is only a note: DSNote's Read shows it (DS1 has none)
    notes_read = set(notes.notes(ctx.g)) if ctx.game == 'ds2' else set()
    # MAS 99 runs at the game's start and no region of either game replaces its item handlers (a region that
    # registers one of those items names the same handler): they need no T<kind> variable and work in every region
    for (oid, ch, off), regs in sorted(C.USE_REGIONS.items()):
        if C.GLOBAL_MAS in regs and C.item_res(oid) is not None and oid not in notes_read:
            for rid in area_text:
                item_use(rid, oid, ch, off, 'CREATE_USE_TRIGGER', f'PG{oid}_{rid:02X}', [])
    # its USEWITHs of two items too (DS2's rock 3506 and note 30048): [Use] on either while the party has both
    for oid, item, ch, off in C.GLOBAL_PAIRS:
        ctx.item_uses = getattr(ctx, 'item_uses', set()) | {oid, item}
        for rid in area_text:
            item_use(rid, oid, ch, off, 'CREATE_USEWITH_TRIGGER', f'PW{oid}_{rid:02X}',
                     [f'PartyHasItem("{C.item_res(o)}")' for o in (oid, item)], other=item)
            blocks[('area', rid)].append((-1.5, item_pair_forward(oid, item)))
            if (rid, item) not in item_use_done:
                item_use_done.add((rid, item))
                blocks[('area', rid)].append((len(DISPATCH_ORDER) + 1, item_use_reset(item)))
    via_host = set()                           # ((letter, oid), i) built with ctx.click_host[oid] known

    # the box a talk laid round the party: its next step runs the handler, in the region's own script
    for rid in area_text:
        for ch, off, latch in movelatch.party_boxes(ctx.game, rid):
            ctx.region = rid
            h = InitBuilder(ctx, rid, ctx.areas[rid].name, placed_in.get(rid, set()), handler=True, host='area',
                            pc=f'PMP{rid:02X}', gname={5: 'Player1', 6: 'Player1', 7: 'Player1'})
            h.dlg_gname, h.actor = dict(h.gname), 'pc'
            hu = h.build_handler(ch, off)
            blocks.setdefault(('area', rid), []).append((-2, movelatch.party_step(latch, ctx) + '\n' + units_baf(
                hu, h.pc, [f'Global("{latch}","GLOBAL",1)', f'!GlobalsEqual("{movelatch.WAS_AT}","{movelatch.IS_AT}")'],
                f'box round the party: GPL {ch}@{off:#06x} (region {rid:02X}); {len(hu)} unit(s), {len(h.todo)} TODO(s).',
                start_tail=[f'SetGlobal("{latch}","GLOBAL",0)'], arm_sets=True,
                arm_out=arm_blocks.setdefault(('area', rid), []), counting=h.counting())))
            todo.setdefault(rid, []).extend(('box round the party', t) for t in h.todo)

    def creature_actors():                     # an item's CLONE also lands in ctx.creatures: it runs no DS<oid>
        return {o for o in ctx.creatures if C.item_res(o) is None} | C.renamed_ids()

    def scenery_sight(letter, oid, rid):
        # A sight/attack handler of an object that a CLONE/TRANSFORM makes a creature somewhere, but that is
        # placed in the handler's region as scenery (ETAB, no ARE actor there): the DS<oid> creature does not
        # exist in that region, so the handler gets a sensor host at the placement (task fire-ring-1307-sensor:
        # D1RG1A's fire ring 1307 is a creature in regions 09/0A, its region-1A INLOS never ran)
        a = ctx.areas.get(rid)
        return letter in 'LA' and oid not in placed_in.get(rid, ()) and a is not None and hasattr(a, 'region') \
            and bool(object_points(a, ctx.scale, oid))

    def scenery_click(letter, oid, rid):
        # The same for USE/LOOK/USEWITH: the placed object keeps its info point, next to the DS<oid> of the
        # creature made elsewhere (task scenery-click-lost-to-creature: DS2's berry bushes 3519-3521)
        a = ctx.areas.get(rid)
        return letter in CLICK_ORDER + 'W' and C.item_res(oid) is None and oid not in placed_in.get(rid, ()) \
            and a is not None and hasattr(a, 'region') and bool(object_boxes(a, ctx.scale, oid))
    here_done = set()                          # (rid, oid) whose here_clear block is written
    both_hosts = set()                         # ((letter, oid), i) built for the creature and the placed scenery

    # A click handler that other regions register too (Ctx.handler_regions) gets an info point in each of them that
    # places its object (DS1's bodies 2266 in regions 05, 1C, 1E, 27, 28; task click-second-region-registration).
    # A handler of DS2's game events, which no region places, runs in the area script of each of them (GPL 218@0x0001
    # in 3D and 3E; task ds2-death-handler-second-region). So does a clock of REGION_CLOCKS.
    second_hosted = {}                         # ((letter, oid), i, region) -> what it added, as area_hosted

    region_clocks = REGION_CLOCKS.get(C.GAME, ())

    def second_hosts():
        """[((letter, oid), i, region)] of the click, game event and clock handlers' other regions that have none yet."""
        out = []
        for (letter, oid), hs in list(ctx.handlers.items()):
            if letter not in CLICK_ORDER + 'WN' or C.item_res(oid) is not None:
                continue
            event = C.GAME == 'ds2' and letter == 'U' and oid in (DS2_FIGHT_OVER, DS2_DEATH)
            for i, h in enumerate(hs):
                clock = letter == 'N' and (oid, *h[:2]) in region_clocks
                if letter == 'N' and not clock:
                    continue
                if event and (not h[0] or empty_handler(ctx, *h[:2])):    # GPL 24@0x0001 switches the event off
                    continue
                for r in ctx.handler_regions.get((letter, oid) + tuple(h[:4]), ()):
                    a = ctx.areas.get(r)
                    if r != h[4] and ((letter, oid), i, r) not in second_hosted and r in area_text \
                            and hasattr(a, 'region') and (event or clock or oid not in placed_in.get(r, ())
                                                          and object_boxes(a, ctx.scale, oid)):
                        out.append(((letter, oid), i, r))
        return out

    def take_back(entries):
        for d, k, entry in entries:
            d[k].remove(entry)

    def home_region(letter, oid, i):
        """The region whose area script runs handler i of an object without a script: the one that registered it first,
        or, where that one does not place the object, the first that does. DS2's region 3D registers the clock of
        3E's object 3113 (GPL 197) in the code that sends the party there."""
        h = ctx.handlers[(letter, oid)][i]
        places = lambda r: hasattr(ctx.areas.get(r), 'region') and bool(object_points(ctx.areas[r], ctx.scale, oid))
        if letter not in CLICK_ORDER + 'W' and C.item_res(oid) is None and not places(h[4]):    # clicks: second_hosts
            for r in ctx.handler_regions.get((letter, oid) + tuple(h[:4]), ()):
                if r in area_text and places(r):
                    print(f'  handler {i + 1} of {letter}{oid} (GPL {h[0]}@{h[1]:#06x}) runs in region {r:02X}, not {h[4]:02X}')
                    ctx.handlers[(letter, oid)][i] = h[:4] + (r,)
                    return r
        return h[4]

    def hosts_of(pending):
        """(handler, host, region) of each pending handler, whose entry has a region only from second_hosts.
        Lazy: ctx.creatures grows while handlers run (CLONE/TRANSFORM)."""
        for (letter, oid), i, *second in pending:
            if second:
                if oid in actors or oid in creature_actors():
                    both_hosts.add(((letter, oid), i, second[0]))
                yield (letter, oid), i, 'area', second[0]
                continue
            done.add(((letter, oid), i))
            rid = ctx.handlers[(letter, oid)][i][4]
            if not (oid in actors or oid in creature_actors()) or (
                    oid not in set().union(*placed_in.values()) and scenery_sight(letter, oid, rid)):
                yield (letter, oid), i, 'area', home_region(letter, oid, i)
                continue
            yield (letter, oid), i, 'actor', rid
            if scenery_click(letter, oid, rid):
                both_hosts.add(((letter, oid), i))
                yield (letter, oid), i, 'area', rid

    def add(d, k, entry):
        d.setdefault(k, []).append(entry)
        if made is not None:
            made.append((d, k, entry))
    while True:
        actors |= creature_actors()
        buildslots.phase('script-dialogs')    # build_times.py: the drain apart from the script jobs
        dtodo += driver.drain(ctx, src_dir, dstats, dreasons)   # dialogs handlers start may register more
        buildslots.phase('scripts')
        n_dialogs = len(getattr(ctx, 'script_dialogs', ()))
        dialog_calls(ctx, actors, placed_in, blocks, todo, calls_done, call_text)
        pending = [(lk, i) for lk, hs in list(ctx.handlers.items()) for i in range(len(hs)) if (lk, i) not in done]
        if not pending and len(getattr(ctx, 'script_dialogs', ())) > n_dialogs:
            continue                           # a dialog call started a dialog (reply_tail_call): drain it
        if not pending:
            # also handlers of an object that a TRANSFORM (in a dialog drained after them) gave an info point
            redo = [hk for hk in area_hosted if hk not in both_hosts and (hk[0][1] in creature_actors()
                    and not scenery_sight(hk[0][0], hk[0][1], ctx.handlers[hk[0]][hk[1]][4])
                    or (hk[0][1] in getattr(ctx, 'click_host', {}) and hk not in via_host))]
            if not redo:
                # last, so the scripts of the handlers' first regions keep their names (<AREA><nn>)
                pending = second_hosts()
                if not pending:
                    break
            for hk in redo:                    # take the area version back; the next pass hosts it on the actor
                take_back(area_hosted.pop(hk))
                (letter, oid), i = hk
                for sk in [sk for sk in second_hosted if sk[:2] == hk]:     # hosted again after it
                    take_back(second_hosted.pop(sk))
                if letter == 'W':              # not for its USE/LOOK: that lost the fan's reply of the tapestry 1923
                    uw = ctx.usewith_handlers.get(oid, [])
                    uw[:] = [u for u in uw if u[0] != i + 1]
                click_uw_fallback.difference_update([k for k in click_uw_fallback if k[1] == oid])  # block taken back
                done.discard(hk)
                for dlg, hs in ctx.dialog_hosts.items():   # its dialogs' calls run in DS<oid>, not the area/sensor
                    for h in [h for h in hs if h[0] in ('area', 'sensor') and h[1] == oid]:
                        hs.discard(h)
                        ckey = ('sensor', (h[2], oid)) if h[0] == 'sensor' else ('area', h[2])
                        if any(c['var'] for c in ctx.dialog_calls.values() if dlg in c['dialogs']
                               and (c['var'], ckey) in calls_done):
                            print(f'[bafbuild] redo of {letter}{oid}: {h[0]} call blocks of {dlg} already written')
            if redo:
                continue
        for (letter, oid), i, host, rid in hosts_of(pending):
            buildslots.progress(f'{letter} handler {i + 1} of object {oid} (region {rid}), {len(done)} handlers done',
                                'handlers')
            ch, off, rng, kind, first = ctx.handlers[(letter, oid)][i]
            hk = ((letter, oid), i) if rid == first else ((letter, oid), i, rid)
            both = host == 'area' and hk in both_hosts    # DS<oid> has this handler too
            uid = placed_id(oid) if both else oid
            made = (area_hosted if rid == first else second_hosted).setdefault(hk, []) if host == 'area' else None
            ctx.region = rid
            a = ctx.areas.get(rid)
            before_fight = kind == 'CREATE_INLOS_TRIGGER' and (oid, ch, off) in ctx.hostile_sight
            where = f'{C.obj_script_name(oid)}.baf' if host == 'actor' else f'{a.name if a else rid}.baf'
            own = rng in (C.OWN, C.AWAY)       # registered on one copy (actions._own_copy, away_loop)
            away = [] if own else C.away_guard(oid, ctx.handlers)
            if rng == C.OWN and any(h[2] != C.OWN for h in ctx.handlers[(letter, oid)]):
                add(todo, rid, (where, (f'GPL{ch}@{off:#06x}', kind,
                                        f'object {oid}: one copy and all copies have a handler; both run')))
            if own and not ch:
                continue                       # a clear: no handler
            talker_click = host == 'actor' and letter in CLICK_ORDER and oid in ctx.talkers
            if host == 'actor' and letter in CLICK_ORDER and not talker_click:
                # BG2-style click on a creature: talk if it has a talk handler, else use, else look. The handler
                # becomes the creature's dialog (built like a talk handler); its script switches the dialog.
                # A talker's USE/LOOK is a [Use]/[Look] reply in its dialog's root instead (below).
                d = ctx.request_dialog(ch, off)
                ctx.click_dialogs.setdefault(oid, set()).add(d)
                ctx.clicks.setdefault(d, set()).add(oid)           # gname[6] is who clicked (DialogBuilder.build)
                if byid.transforms_by_id(ctx, ch, off):    # it must know which of its creatures speaks
                    ctx.speakers.setdefault(d, set()).add(oid)
                mark = (0 if letter == 'U' else 100) + i + 1
                g = [f'Global("{A.trig_var(letter, oid)}","GLOBAL",{i + 1})',
                     f'!Global("D{oid}","LOCALS",{mark})']      # each copy sets its own dialog
                if letter == 'K':
                    g.append(f'Global("{A.trig_var("U", oid)}","GLOBAL",0)')
                text = (f'// {kind} handler {i + 1} of object {oid}: GPL {ch}@{off:#06x} -> its dialog {d} '
                        f'(a click talks)\n\nIF\n' + ''.join(f'  {x}\n' for x in g) +
                        f'THEN\n  RESPONSE #100\n    SetDialog("{d}")\n    SetGlobal("D{oid}","LOCALS",{mark})\nEND\n')
                add(blocks, ('actor', oid), (-1, text))
                if kind == 'CREATE_PICKUP_TRIGGER' and oid in A.TAKEN.values():
                    v = f'Global("{A.taken_var(oid)}","GLOBAL",'
                    add(blocks, ('actor', oid), (-2, f'// taken (GPL {ch}): it leaves when its dialog is over\n\nIF\n  {v}1)\n'
                                                     f'THEN\n  RESPONSE #100\n    Set{v}0)\n    DestroySelf()\nEND\n'))
                continue
            if C.GAME == 'ds2' and letter == 'U' and host == 'area' and a is not None \
                    and oid in (DS2_FIGHT_OVER, DS2_DEATH):
                tv = A.trig_var(letter, oid)
                var = f'Global("{tv}","GLOBAL",{i + 1})'
                if oid == DS2_FIGHT_OVER:
                    if rid not in fight_over_done:
                        fight_over_done.add(rid)
                        latch, reset = fight_over_blocks(tv, rid)
                        add(blocks, ('area', rid), (-5, latch))
                        add(blocks, ('area', rid), (len(DISPATCH_ORDER) + 1, reset))
                    variants = [(oid, ['CombatCounter(0)', f'Global("{fight_seen(rid)}","GLOBAL",1)'],
                                 [f'SetGlobal("{fight_seen(rid)}","GLOBAL",0)'], '', 'the fight is over')]
                else:
                    dead = death_compared(ctx.chunk(ch), off)
                    if not dead:
                        add(todo, rid, (where, (f'GPL{ch}@{off:#06x}', kind, f'object {oid} (a creature died): '
                                                'the handler compares the dead creature with no object')))
                        continue
                    # one copy per creature it waits for, gname[6] bound to it, run once per death: copies share a
                    # script name, so SPRITE_IS_DEAD<name> counts their deaths (bout_over) and DH.. the ones handled
                    # (GPL 325@0x0cbb counts down the umber hulks 404 that GPL 324 clones)
                    # ... and one per further placed copy, whose name DS<n>_<k> has a death variable of its own
                    variants = []
                    for n, name in [(n, name) for n in dead for name in death_names(a, n)]:
                        sfx = name[len('DS'):]
                        dv, dh = f'SPRITE_IS_DEAD{name}', f'DH{ch}_{off}_{sfx}'
                        variants.append((n, [f'GlobalsGT("{dv}","{dh}")'], [f'IncrementGlobal("{dh}","GLOBAL",1)'],
                                         f'_{sfx}', f'object {n} died' + (f' ({name})' if '_' in sfx else ''), name))
                        add(blocks, ('area', rid), (-5, death_sync_block(tv, i, dv, dh)))
                for owner, guard, tail, sfx, why, *name in variants:
                    # a death handler's gname[6]/[7] is the dead creature (GPL 123@0x036e GIVEs to it)
                    corpse = f'"{name[0]}"' if name else None
                    h = InitBuilder(ctx, rid, a.name if a else '', placed_in.get(rid, set()), handler=True,
                                    host='area', owner=owner,
                                    pc=f'P{letter}{oid}_{i + 1}{sfx}' + (f'_{rid:02X}' if rid != first else ''),
                                    gname={5: 'Player1', 6: corpse, 7: corpse} if corpse else None)
                    h.dead = corpse is not None
                    h.actor = 'owner' if corpse else None
                    hu = h.build_handler(ch, off)
                    head_text = (f'{kind} handler {i + 1} of object {oid} (DS2: runs when {why}): GPL {ch}@{off:#06x} '
                                 f'(region {rid:02X}); {len(hu)} unit(s), {len(h.todo)} TODO(s).')
                    text = units_baf(hu, h.pc, [var] + guard, head_text, start_tail=tail, arm_sets=True,
                                     arm_out=arm_blocks.setdefault(('area', rid), []), counting=h.counting())
                    if (C.GAME, rid, ch, off, corpse) == ('ds2', 0x44, 123, 0x02a9, '"DS406"'):
                        text = replacement_selection(text, death_names(a, 407))
                    if (rid, ch, off, corpse) == (0x43, 5, 0x01b7, '"DS401"'):
                        # TN3258's patrol shares one script name. GETXY(gname[6]) must use the
                        # dying Feyr itself, even when a later spawn is alive across the map.
                        # Keep the area handler's bookkeeping once per death (including forwarded
                        # numbered deaths). lostpass also replays this block at a missed corpse.
                        drop = 'CreateCreatureObjectOffset("D1I03017","DS401",[0.0])'
                        if drop in text:
                            text = text.replace(f'    {drop}\n', '')
                            own = drop.replace('"DS401"', 'Myself')
                            add(blocks, ('actor', owner), (-8,
                                f'IF\n  Die()\n  Global("DS_AREA","GLOBAL",{1000 + rid})\n  {var}\n'
                                f'THEN\n  RESPONSE #100\n    {own}\n    Continue()\nEND\n'))
                    add(blocks, ('area', rid), (0.5, text))
                    for t in h.todo:
                        add(todo, rid, (where, t))
                continue
            # an object a TRANSFORM made from an info-point object clicks through that object's info point
            chost = getattr(ctx, 'click_host', {}).get(oid) if not both and rid == first else None
            numbered = C.numbered_copies(rid, oid) if host == 'area' else None    # the placed copies keep the old id
            coid = chost if chost is not None else numbered[0] if numbered else oid
            click = host == 'area' and letter in CLICK_ORDER + 'W' and a is not None and hasattr(a, 'region') \
                and object_boxes(a, ctx.scale, coid)
            if chost is not None:
                via_host.add(((letter, oid), i))
            sensor = host == 'area' and letter in 'LA' and a is not None and hasattr(a, 'region') \
                and object_points(a, ctx.scale, oid)
            eff_host = 'sensor' if sensor else host
            tail, head, with_party = [], [], []
            pair = False                          # USEWITH of two carried items (carried_pair)
            if talker_click:                     # runs when the talk root's [Use]/[Look] reply asks for it
                mark = (0 if letter == 'U' else 100) + i + 1
                guard = [f'Global("{uc_var(oid)}","GLOBAL",{mark})']
                tail = [f'SetGlobal("{uc_var(oid)}","GLOBAL",0)']
                ctx.talker_clicks.setdefault(oid, []).append((letter, i + 1, mark))
            elif letter == 'W':                   # runs when an item dialog's reply asks for handler i + 1
                if C.item_res(rng) is None:
                    add(todo, rid, (where, (f'GPL{ch}@{off:#06x}', kind,
                                                             f'USEWITH of object {rng}, which is no converted item')))
                    continue
                guard = [f'Global("{uw_var(uid)}","GLOBAL",{i + 1})'] + here(oid, uid)
                tail = [f'SetGlobal("{uw_var(uid)}","GLOBAL",0)'] + here_set(oid, uid, 0)
                if host == 'actor' and a is not None and sum(x.get('oid') == oid for x in a.actors) > 1:
                    # placed copies share the script (DS1's lava domes 2006): the one the item was used on runs it
                    ctx.usewith_copies = getattr(ctx, 'usewith_copies', frozenset()) | {oid}
                    guard.append(f'Global("{C.USED}","LOCALS",1)')
                    tail.append(f'SetGlobal("{C.USED}","LOCALS",0)')
                if empty_handler(ctx, ch, off):      # it only replaces the pair's earlier handler (replace_usewith)
                    continue
                uws = ctx.usewith_handlers.setdefault(oid, [])
                if rid != first:                   # one reply in the item dialog all its regions' points open
                    uws[:] = [u for u in uws if not (u[0] == i + 1 and u[2] == host)]
                uws.append((i + 1, rng, host, rid, bool(click)))
                pair = carried_pair(a, ctx.scale, host, oid, rng)
                if pair:                           # two carried items: [Use] on either, see item_pair_entry
                    ctx.item_uses = getattr(ctx, 'item_uses', set()) | {oid, rng}
                    add(blocks, ('area', rid), (-2.5, item_pair_entry(oid, i + 1, rng)))
                    for o in (oid, rng):
                        if (rid, o) not in item_use_done:
                            item_use_done.add((rid, o))
                            add(blocks, ('area', rid), (len(DISPATCH_ORDER) + 1, item_use_reset(o)))
                if click:
                    add(blocks, ('click', (rid, coid)), (-3, usewith_entry(oid, i + 1, rng, uid)))
                    if C.GAME == 'ds2' and oid == A.NICHE_POINT and i == 0:
                        add(blocks, ('click', (rid, coid)), (-3.5, niche_blocks(ctx)))
                    if made := A.point_turns(oid, ch, ctx) if ch in ctx.g.types.get('GPL ', {}) else ():
                        add(blocks, ('click', (rid, coid)), (-3.5, point_turn_blocks(oid, made, ctx, rid)))
                    if both and (rid, oid) not in here_done:
                        here_done.add((rid, oid))
                        add(blocks, ('click', (rid, coid)), (len(DISPATCH_ORDER) + 1, here_clear(uid)))
            elif click:
                guard = click_guard(letter, oid, usewith=oid in ctx.usewith, uid=uid)
                if letter == 'U':
                    head = use_toggle(ctx, a, oid)
                if oid in ctx.usewith:
                    tail = [f'SetGlobal("{uw_var(uid)}","GLOBAL",0)'] + here_set(oid, uid, 0)
                    if (rid, oid) not in click_uw_fallback:
                        click_uw_fallback.add((rid, oid))
                        add(blocks, ('click', (rid, coid)), (-2.5, click_usewith_fallback(oid, uid)))
            elif letter == 'P':
                det = pickup_detectors(a, oid, oid in ctx.templates, A.item_swap(oid, ctx)) if a is not None else None
                if det is None:
                    add(todo, rid, (where, (f'GPL{ch}@{off:#06x}', kind,
                                                             f'PICKUP of object {oid}, which is no converted item')))
                    continue
                hkey = ('actor', oid) if host == 'actor' else ('area', rid)
                if (hkey, oid) not in pickup_done:
                    pickup_done.add((hkey, oid))
                    add(blocks, hkey, (-4, det))
                guard = [f'Global("{pk_var(oid)}","GLOBAL",1)']
                tail = [f'SetGlobal("{pk_var(oid)}","GLOBAL",0)']
            elif host == 'area' and C.item_res(oid) is not None and a is not None and (
                    letter == 'U' or C.GAME == 'ds2' and letter == 'K' and not ctx.handlers.get(('U', oid))):
                # LOOK at an item a script lays down (DS2's tunic 1604): GemRB has no look at a ground pile, so the
                # party looks at it from the pack, with the same button
                # USE of an item: DS's inventory Use. The item's info window offers [Use] (itemdial.2da, written
                # by write_item_uses), which sets IU<oid> in the area the user stands in (GUIINV.py)
                regs = C.USE_REGIONS.get((oid, ch, off), set())
                if C.GLOBAL_MAS in regs or oid in notes_read:
                    continue                       # item_use hosts it in every region; or DSNote shows it
                for r in sorted((regs | {rid}) & set(area_text)):
                    item_use(r, oid, ch, off, kind, f'PU{oid}_{i + 1}' + (f'_{r:02X}' if r != rid else ''),
                             [A.trig_check(letter, oid, i + 1)])
                continue
            else:
                geom = areaproj.of(a, ctx.scale) if a is not None and hasattr(a, 'crop') else areaproj.SHARED
                guard = dispatch_guard(letter, kind, rng, eff_host, before_fight, geom)
                if (C.GAME, letter, oid, ch, off) == ('ds1', 'N', 147, 200, 1):
                    # The cliff exit cancels only the spiders renamed to 53.
                    guard = guard + ['OR(2)', 'Global("DSSTOP53","GLOBAL",0)', '!CheckStat(Myself,53,179)']
                if letter == 'N' and host == 'actor':     # a DS follower always has orders (FOLLOW never ends)
                    guard = guard + [f'!Global("{C.order_var(oid)}","GLOBAL",{C.ORDER_KIND["FOLLOW"]})']
                if letter == 'L' and (C.GAME, oid, ch, off) in WALKS_THEN_IDLE:
                    guard = guard + [f'Global("{A.trig_var("N", oid)}","GLOBAL",0)']
                if letter == 'L' and (C.GAME, oid, ch, off) in WALKS_BETWEEN_TALKS:
                    guard = guard + [f'!GlobalTimerNotExpired("{WALK_TIMER}","LOCALS")']
                if letter == 'L' and (C.GAME, oid, ch, off) == ('ds2', 59, 138, 0x0001):
                    # Behind closed DR2497 both walks fail in sight. Let GPL 23@002f
                    # remove Fayina before another rebuff can preempt it.
                    guard = guard + ['!Global("TN59","GLOBAL",2)']
                if (C.GAME, oid, ch, off) == ('ds1', 41, 14, 0x01bb) and letter in ('L', 'N'):
                    # After "Hurry!", WAIT(41) and register 1357's party check (0247-024b).
                    # Let the party walk until the guard takes over, even on a sight pass.
                    guard = guard + ['OR(2)', '!Global("GN028","GLOBAL",1)', '!' + A.trig_check('N', 1357, 2)]
                if letter == 'N' and host == 'area':
                    # Dark Sun drops object triggers on leaving (DSUN.EXE 039D:0000). A dead companion
                    # keeps this script running in GemRB. Split rooms each get the region's blocks.
                    with_party = ['InMyArea(Player1)']
                    guard = guard + with_party
                if C.GAME == 'ds2' and letter == 'N' and host == 'area' and a is not None and (ch, off) in AFTER_FIGHT:
                    seen, latch = after_fight_latch(A.trig_var(letter, oid), i + 1)
                    add(blocks, ('area', rid), (-5, latch))
                    guard = guard + ['CombatCounter(0)', f'Global("{seen}","GLOBAL",1)']
                    tail = [f'SetGlobal("{seen}","GLOBAL",0)']
            if click:
                where = f'{a.name} info point of object {oid}'
            elif sensor:
                where = f'{a.name} sensor of object {oid}'
            if guard is None and C.GAME == 'ds1' and letter in CLICK_ORDER and (rid, oid) in C.ABSENT_CLICKS:
                continue                       # nothing to click on in this region, in DS either
            if guard is None or (host == 'area' and a is None):
                why = f'object {oid}: no GemRB event for this trigger on a {host}'
                same = presence.SAME_CREATURE.get((C.GAME, oid))
                if any(h[:2] == (ch, off) for h in ctx.handlers.get((letter, same), ())):
                    why = (f'trigger on object {oid}; no effect: every {oid} is a renamed {same}, which keeps its name in '
                           f'the port and has the same handler')
                if isinstance(rid, int) and presence.absent(ctx, rid, oid):
                    why = (f'trigger on object {oid}; no effect: it is never on the map of region {rid:02X} (not placed '
                           'there, and no script makes it or brings it), so nothing can set the trigger off')
                add(todo, rid, (where, (f'GPL{ch}@{off:#06x}', kind, why)))
                continue
            var = A.own_check(letter, ch, off) if own else A.trig_check(letter, oid, i + 1)
            if letter == 'N' and host == 'actor' and a is not None and patrol.is_patrol(ctx, ch, off):
                for block in patrol.patrol_blocks(ctx, rid, a, oid, var, blocks_baf, DISPATCH_ORDER.index('N')):
                    add(blocks, ('actor', oid), block)
                continue
            if S.active(ctx) and oid in S.TOWNSFOLK and (letter, ch, off) == ('N', 196, 1):
                continue    # TN<oid> is served by the city area, even when the clone is idle off screen
            h = InitBuilder(ctx, rid, a.name if a else '', placed_in.get(rid, set()), handler=True,
                            host=eff_host, owner=oid,
                            pc=f'P{letter}{uid}_{i + 1}' + (f'_{rid:02X}' if rid != first else ''),
                            click_owner=oid if click else None)
            # a TRANSFORM of the clicked object (actions.map_action)
            h.click_point = both or bool(click) and letter in CLICK_ORDER and (
                byid.transforms_by_id(ctx, ch, off) or makes_creature(ctx, ch, off))
            h.click_gname7 = bool(click) and letter in CLICK_ORDER    # LOOK/USE: gname[7] is the clicked object
            h.actor = ACTOR_KIND.get(letter)
            # gname[8] is the object too (build_units). USEWITH too, whichever object its registration names first: DSUN.EXE
            # (039D:033F; the same code in DS2) sets gname[7]/[8] from the event, the item used and its target. DS2
            # USEWITH(gate, scepter) runs GPL 124@0x005e SET_OTHER(gname[8]), which then switches on the gates. Not a
            # creature: GPL 31@0x0e73 tests field 7 of one, which is no scratch word (task ds2-usewith-gname7-item)
            h.other_is_owner = letter in OBJECT_TRIGGERS or (letter == 'W' and oid not in ctx.creatures)
            h.usewith_point = letter == 'W' and host == 'area'
            # USEWITH registered with the item first (actions._register): gname[7] is the item used. Of two carried
            # items too, and of one named second when the handler asks for the item (DS2 GPL 38 takes the berries used
            # on the chest)
            named = getattr(ctx, 'usewith_first', {}).get((oid, ch, off, rng)) if letter == 'W' else None
            h.carried_pair = pair or letter == 'W' and named != rng and names_used_item(ctx, ch, off)
            h.usewith_item = rng if letter == 'W' and (h.carried_pair or named == rng) else None
            h.no_field7 = C.GAME == 'ds2' and letter == 'W' and host == 'actor' and oid not in C.ITEM_NAMES
            h.sight_range = max(rng or 0, 0) if kind == 'CREATE_INLOS_TRIGGER' else None
            h.sight = letter == 'L' and host == 'actor'               # no head or tail action on its empty paths
            if click:                             # the clicker stands at the use point facing the object
                C.WALKER_FACING, C.CLICK_FACING = click_facing(a, object_boxes(a, ctx.scale, coid)), True
            elif letter == 'L' and C.GAME == 'ds1':
                # a party member seen by the object faces any way (GPL 28@0x0605: the ambush at the caravan camp
                # comes from the side Player1 faces); the DS2 sight handlers test no facing
                C.WALKER_FACING, C.CLICK_FACING = ALL_FACINGS, True
            C.OWN_COPY = (letter, oid) if own else None
            try:
                hu = h.build_handler(ch, off)
            finally:
                C.WALKER_FACING, C.CLICK_FACING, C.OWN_COPY = None, False, None
            if letter == 'N' and host == 'area' and (oid, ch, off) in region_clocks:
                hu = [(uid, [p for p in paths if p[1]]) for uid, paths in hu]     # the paths exclude each other
            head_text = (f'{kind} handler {i + 1} of object {oid}: GPL {ch}@{off:#06x} (region {rid:02X}); '
                    f'{len(hu)} unit(s), {len(h.todo)} TODO(s).')
            # an actor's resumed block must not interrupt what the handler ordered (GOXY, ...)
            if click:
                hkey, order = ('click', (rid, coid)), -2 if letter == 'W' else CLICK_ORDER.index(letter)
            elif sensor:
                hkey, order = ('sensor', (rid, oid)), DISPATCH_ORDER.index(letter)
            else:
                hkey = ('actor', oid) if host == 'actor' else ('area', rid)
                order = -2 if letter in 'WU' or talker_click else DISPATCH_ORDER.index(letter)   # U: inventory use
                if letter == 'A' and host == 'actor':
                    # AttackedBy holds for one pass, and a FOLLOW walk (-0.5) matches in most of them
                    order = -0.7
                if h.opens_doors and host == 'actor':
                    # before the FOLLOW walk (open_doors_only), but never during it: an actor whose walk is cut may
                    # find no path from where it stopped (Mow stayed at 1992,4332 for good)
                    order, guard = min(order, -0.6), guard + ['ActionListEmpty()']
            if letter == 'N' and hkey[0] == 'area' and endless.endless(hu, h.pc, A.trig_var(letter, oid)):
                hkey = ('area-last', rid)         # it matches on every pass
                print(f'  handler {i + 1} of N{oid} (GPL {ch}@{off:#06x}, region {rid:02X}) never ends: last in its script')
                hu = endless.together(hu, h.pc, ctx.string_text)
            if host == 'actor':
                guard = guard + C.renamed_guard(oid) + away
                if C.GAME == 'ds1' and letter == 'A' and ch == 216 and oid in (129, 141):
                    guard = guard + [f'CheckStat(Myself,{oid},{objid.STAT})']
                if letter == 'N':
                    guard = guard + S.arrival_guard(ch, off, oid, ctx)
                    if (C.GAME, oid, ch, off) == ('ds2', 407, 126, 0x01ce):
                        # 123@02e9 stamps one surviving 407 as the replacement for DS406.
                        # Only that copy patrols. The others retain 126@0262's
                        # FOLLOW, now targeting the living leader by its old name.
                        guard = guard + [f'CheckStat(Myself,406,{objid.STAT})']
                        for leader in death_names(a, 407):
                            add(blocks, hkey, (-0.45, replacement_escort(var, leader)))
                if C.GAME == 'ds1' and (letter, oid, ch) in C.RENAMED_IN_DIALOG:
                    add(blocks, hkey, (order - 0.05, lead_blocks(
                        oid, len(placed_cells(ctx.areas.get(rid), oid)), [var] + guard)))
                if C.GAME == 'ds1' and (letter, oid, ch) == ('N', C.SHOT_TARGET, C.SHOT_CHUNK):
                    add(blocks, hkey, (order - 0.05, C.shot_measure([var] + guard)))
                if C.GAME == 'ds2' and (letter, oid) == ('N', 5505) and ch in (81, 231):
                    # REQUEST 5 just before registration. Keep this actor busy through
                    # SCMD 3659's ten frames so REQUEST 45 waits before DestroySelf.
                    checks = [var] + guard + ['Global("CrackPlayed","LOCALS",0)']
                    play = ['IF'] + ['  ' + g for g in checks] + [
                        'THEN', '  RESPONSE #100', '    SetGlobal("CrackPlayed","LOCALS",1)',
                        f'    ChangeStat(Myself,{A.ANIMATION_ID_STAT},{A.TOGGLE_ANIM_ADD},1)',
                        '    SmallWait(10)', 'END']
                    add(blocks, hkey, (order - 0.05, '\n'.join(play) + '\n'))
            # shared trigger arms (ArmSets) only where no action queue is interrupted: an arm block on a busy
            # actor (or sensor) would Stop() its queue, so those keep their arms inline
            if letter == 'N' and host == 'actor' and any('Attack(Player1)' in str(u) for u in hu):
                # a no-orders HUNT (DS: go after the active party member, gname[5]) as Attack(Player1): with
                # Player1 dead the Attack ends at once, the list is empty again and this block refires every
                # pass, so the creature's DSCOMBAT (default slot) never ran and it stood idle next to living
                # PCs (ds1-arena-combat-stalls). With Player1 knocked out (STATE_HELPLESS = 32, DSDeathBand.py;
                # 2048 | 32 = 2080) Attack(Player1) also locks foes onto the unconscious PC until it is dead, while
                # standing PCs keep hitting them (ds1-arena-foe-ignores-attacker).
                # DS moves the active member on to a living PC; here DSCOMBAT then attacks a standing enemy.
                guard = guard + ['!StateCheck(Player1,2080)']
            if click and getattr(h, 'tells_copy', False):
                add(blocks, hkey, (order - 0.1, clicked_copy_block(oid)))
            if h.point_off_later:                 # first in the script: before a click could start the handler again
                add(blocks, hkey, (-3.6, point_off_block(h.pc, 'LOCALS' if own else 'GLOBAL')))
            made_of = ctx.click_next.get(oid) if h.click_point or click and letter == 'W' else None
            if made_of is not None and letter == 'W':
                # before usewith_entry: the item used once more would make a second creature
                add(blocks, hkey, (-3.2, click_next_blocks(oid, made_of, CLICK_ARRIVE)))
            elif made_of is not None:
                add(blocks, hkey, (order + 0.1, click_next_blocks(oid, made_of, [var] + guard)))
                guard = guard + [f'Global("{A.click_next_var(oid)}","GLOBAL",0)']
            at_body = False
            note_hitter = False
            if gone := [u for u in hu if u[0] in h.dying_units]:
                # the rest of a dying copy's handler: the area script lives on (dying_cut)
                hu = [u for u in hu if u[0] not in h.dying_units]
                gone, at_body = at_corpse(beside_party(gone, oid), oid, h.dying_pc, ctx)
                rest = units_baf(gone, h.dying_pc, [], dlg_guard='attack', counting=h.counting())
                # Myself is now the area. instances.hitter_copies binds the hitter to the right corpse.
                note_hitter = C.ATTACKER in rest
                rest = rest.replace(C.ATTACKER, f'DyingHitter({oid},{h.dying_pc})')
                add(blocks, ('area', rid), (order, f'// {kind} handler {i + 1} of object {oid}: GPL {ch}@{off:#06x}: '
                                            f'the rest of it for a creature that died in it\n'
                                            + rest))
            if sensor and letter == 'L' and (C.GAME, oid) in SEEN_BY_COPY:
                guard, before, behind = seen_by_copy(kind, var, guard)
                add(blocks, hkey, (order - 0.05, before))
                if behind:
                    add(blocks, hkey, (order - 0.04, behind))
            # Move2 can take the pendant encounter while Dariya's range test is pending.
            # Drop that pass when disarmed, before it can start a second accusation.
            if (C.GAME, letter, oid, ch, off) == ('ds2', 'L', 81, 39, 0x00c8):
                add(blocks, hkey, (order - 0.05,
                    f'IF\n  !{var}\n  GlobalGT("{h.pc}","GLOBAL",0)\nTHEN\n  RESPONSE #100\n'
                    f'    SetGlobal("{h.pc}","GLOBAL",0)\nEND\n\n'))
            text = units_baf(hu, h.pc, [var] + guard, head_text, start_tail=tail, start_head=head,
                             handover=handover_baf(h, oid),
                             resume_guard=['ActionListEmpty()'] + away if eff_host in ('actor', 'sensor') else with_party,
                             counting=h.counting(),
                             # two carried items: like an inventory USE, it does not wait for the user's action to end
                             fights=letter == 'A' and host == 'actor',
                             idle_on=hkey[0] if letter == 'N' and hkey[0] in ('area', 'area-last', 'actor') else False,
                             dlg_guard='attack' if letter == 'A' or before_fight
                             else (letter in 'NLW' and not pair) or talker_click,
                             arm_sets=hkey[0] in ('click', 'area', 'area-last'),
                             arm_out=arm_blocks.setdefault(('area', rid) if hkey[0] == 'area-last' else hkey, []))
            if at_body:
                text = note_corpse(text, h.dying_pc)
            if note_hitter:
                text = re.sub(rf'^( *)(?=SetGlobal\("{h.dying_pc}","GLOBAL",[1-9])',
                              rf'\1NoteHitter({oid},{h.dying_pc})\n\1', text, flags=re.M)
            if (C.GAME, ch, off) == ('ds2', 188, 0x04b9) and 5035 <= oid <= 5041:
                # GemRB suppresses an actor's console text with subtitles off.
                # The dying continuation already speaks from the area. Relay the
                # surviving rock's message there too, even if it vanishes this tick.
                show = re.search(r'DisplayStringNoName\(Myself,@\d+\)', text)
                if show:
                    flag = f'"DEBRIS{oid}","GLOBAL"'
                    text = text.replace(show[0], f'SetGlobal({flag},1)')
                    arm_blocks.setdefault(('area', rid), []).append(
                        f'IF\n  Global({flag},1)\nTHEN\n  RESPONSE #100\n'
                        f'    SetGlobal({flag},0)\n    {show[0]}\n    Continue()\nEND\n\n')
            if letter == 'N' and host == 'actor':
                text = count_before_walk(text)
            # The plants share a sight trigger, but only the copy that measured
            # the party may consume the result and change allegiance on resume.
            plant_range = (C.GAME, letter, ch, off) == ('ds2', 'L', 39, 0x03bf)
            if own or plant_range:
                text = text.replace(f'"{h.pc}","GLOBAL"', f'"{h.pc}","LOCALS"')
            if (C.GAME, letter, oid, ch, off) == ('ds1', 'A', 129, 216, 0x147f):
                text = slave_hunt(text, len(placed_cells(a, oid)))
            if (C.GAME, letter, oid, ch, off) == ('ds1', 'A', 141, 216, 0x148e):
                # The guide keeps DS129's TNOWN walk and shared dialog while stamped 141.
                add(blocks, ('actor', 129), (order, text))
            add(blocks, hkey, (order, text))
            if before_fight and (C.GAME, oid, ch, off) not in hostilesight.REINFORCEMENTS:
                if host != 'actor':                       # actions.map_action left its HUNT to its script
                    raise SystemExit(f'object {oid}: a scene before the fight, but no script of its own to HUNT from')
                add(blocks, hkey, (order + 0.5, own_hunt_block(oid)))
            for t in h.todo:
                add(todo, rid, (where, t))
    made = None
    drop_hosted_calls(ctx, calls_done, todo)
    # check: no handler of a creature is left hosted on the area (the redo above should leave none)
    late = sorted(hk for hk in area_hosted if hk[0][1] in creature_actors() and hk not in both_hosts)
    for (letter, oid), i in late:
        todo.setdefault(255, []).append(('late host', (f'{letter}{oid}', f'handler {i + 1}',
                                                       'hosted on the area, but its object is a creature')))
    ctx.late_creature_hosts = late
    print(f'[bafbuild] handlers of creatures hosted on the area: {len(late)}')
    for (kind, where), bl in blocks.items():      # before its USE and LOOK, which went with the object
        if kind == 'click' and where[1] in ctx.idle_next:
            bl.append((-3.2, click_next_blocks(where[1], ctx.idle_next[where[1]], CLICK_ARRIVE)))
    # `actors` was taken before the handlers ran: creatures their CLONE/TRANSFORM made (e.g. 209, 232, kept
    # in region 255 and cloned in by story scripts) are actors too, and their CRE runs DS<oid>
    for oid in getattr(ctx, 'followers', {}):
        if oid in actors or oid in ctx.creatures:
            # after USE/LOOK (-1), before the handlers (0..): see follow_blocks
            blocks.setdefault(('actor', oid), []).append((-0.5, follow_blocks(ctx, oid)))
        else:
            todo.setdefault(255, []).append(('follow', ('FOLLOW', f'object {oid}', 'the follower is no actor: '
                                                        'placed in no built area, and no translated CLONE/TRANSFORM '
                                                        'creates it')))
    for oid in getattr(ctx, 'dialog_walks', {}):     # before handlers: the walk a dialog ordered comes first
        if oid in actors or oid in ctx.creatures:
            blocks.setdefault(('actor', oid), []).append((-4, walk_blocks(ctx, oid)))
        else:
            todo.setdefault(255, []).append(('walk', ('GOXY', f'object {oid}', 'a dialog orders a walk, but the '
                                                      'walker is no actor')))
    for oid in ctx.allegiances:     # first: an instance takes its side before it acts on a handler
        blocks.setdefault(('actor', oid), []).append((-3, allegiance_blocks(ctx, oid)))
    # GPL 203@01b7 gives 147s id 53. Keep their numbered names for movement,
    # but let each converted spider hear later hive orders (GPL 200@0840).
    if ctx.game == 'ds1' and 0x1e in regions and 53 in ctx.allegiances:
        blocks.setdefault(('actor', 147), []).append((-3, allegiance_blocks(ctx, 53, converted=True)))
    if ctx.game == 'ds1' and A.TAUNT_REGION in regions:
        blocks.setdefault(('area', A.TAUNT_REGION), []).append((-2, A.arena_taunts(ctx)))
    talks = collections.defaultdict(list)
    for (rid, oid), (ch, off) in sorted(ctx.copy_talk.items()):
        d = C.dlg_name(ch, off)               # built by driver.translate_regions
        if (oid in actors or oid in ctx.creatures) and d in ctx.dialogs:
            talks[oid].append((rid, d))
        elif oid not in placed_in.get(rid, ()):      # a placed one without a dialog: a handler with no text
            todo.setdefault(rid, []).append((f'{ctx.areas[rid].name}.baf', (
                f'GPL{ch}@{off:#06x}', f'talk handler of object {oid}',
                COPY_TALK_TODO)))
    for oid, t in talks.items():     # after its side, before its handlers
        blocks.setdefault(('actor', oid), []).append((-2.9, copy_talk_blocks(ctx, oid, t)))
    for oid in enc_handlers:     # first of all: a copy of a cleared encounter goes before it acts
        blocks.setdefault(('actor', oid), []).append((-7, E.copy_blocks(ctx, oid, list(area_text))))
    # RANGE mirrors that a kept script reads (a formula can be recorded by a translation that was then dropped,
    # e.g. a retried handler), an area init script, the NPCs' schedule or a move-trigger region script reads; before everything: the
    # count must not wait for a handler
    read = set(re.findall(r'GlobalGT\("(DSRG\d+_\d+(?:_\d+)?)"', ''.join(t for bl in blocks.values() for _o, t in bl)
                          + ''.join(area_text.values()) + ''.join(enc_text.values()) + ''.join(region_text.values())))
    for oid, rs in getattr(ctx, 'range_mirrors', {}).items():
        rs &= {k for k in set(rs) if C.mirror_key_var(oid, k) in read}
        if rs:
            blocks.setdefault(('actor', oid), []).append((-6, S.mirrors(ctx, oid, mirror_blocks(ctx, oid))))
    if S.active(ctx) and set(S.REGIONS) & set(area_text):    # the schedule's NPCs leave through the exits
        for oid in S.NPCS:
            keys = sorted(getattr(ctx, 'range_mirrors', {}).get(oid, ()), key=lambda k: k if isinstance(k, tuple) else (k, 0))
            blocks.setdefault(('actor', oid), []).append(
                (-5.9, S.leave_blocks(ctx, oid, [C.mirror_key_var(oid, k) for k in keys])))
    if ctx.game == 'ds2':
        for host, bl in blocks.items():
            if host[0] == 'actor' and patrol.group_of(host[1]):
                blocks[host] = [(o, patrol.leave_counted(host[1], t)) for o, t in bl]
                blocks[host].append((-5.8, patrol.passage_blocks(host[1])))
    read_al = set(re.findall(r'GlobalGT\("(DSAL\d+)"', ''.join(t for bl in blocks.values() for _o, t in bl)
                             + ''.join(area_text.values()) + ''.join(enc_text.values()) + ''.join(region_text.values())))
    for oid in sorted(getattr(ctx, 'alive_mirrors', ())):
        if C.alive_var(oid) in read_al:
            blocks.setdefault(('actor', oid), []).append((-6, alive_blocks(ctx, oid)))
    if ctx.game == 'ds1':                   # the fire rings: clicking one rests the party (rest_ring_block)
        for rid, a in ctx.areas.items():
            for oid in REST_OBJECTS:
                if not object_boxes(a, ctx.scale, oid):
                    continue
                bl = blocks.setdefault(('click', (rid, oid)), [])
                hosted = {hk for hk in area_hosted if hk[0][1] == oid and ctx.handlers[hk[0]][hk[1]][4] == rid}
                hosted |= {sk for sk in second_hosted if sk[0][1] == oid and sk[2] == rid}
                if not any(hk[0][0] in CLICK_ORDER for hk in hosted):   # after its USEWITH blocks
                    uid = placed_id(oid) if hosted & both_hosts else oid
                    items = any(hk[0][0] == 'W' for hk in hosted)      # its item dialog asks for [Rest]
                    bl.append((0, rest_ring_block(ctx, oid, uid if items else None)))
    if ctx.game == 'ds2':                   # scenery that holds items and has no handler: a click opens it all the same
        for rid, a in ctx.areas.items():
            for oid in A.CONTENTS:
                if not blocks.get(('click', (rid, oid))) and object_boxes(a, ctx.scale, oid):
                    blocks['click', (rid, oid)] = [(0, f'// object {oid} has no handler here\n')]
    out = {}
    written = set(ctx.dialogs)
    leaf_doors = door_leaf_hosts(ctx, [k for host, k in blocks if host == 'click'])
    for (host, k), bl in blocks.items():
        if not bl:
            continue
        if host == 'actor':
            bl = bl + loop_hunt(k, bl)
        # a creature's USE/LOOK dialog that has no text was not written (it needs a script): leave the block out
        bl = [(o, t) if not (o == -1 and t.split('-> its dialog ')[1].split()[0] not in written) else
              (o, '// TODO ' + t.splitlines()[0][3:] + ': that handler has no text, no dialog was made\n')
              for o, t in bl]
        text = '\n'.join(t for _, t in sorted(bl, key=lambda x: x[0]))
        if host == 'click':                     # info point(s) over the object's placements in its region
            text = ''.join(arm_blocks.get((host, k), ())) + text    # arm blocks above all its handlers' blocks
            rid, oid = k
            a = ctx.areas[rid]
            renamed = C.NUMBERED_COPIES.get(k) if C.GAME == 'ds2' else None
            n = n_scripts.get(rid, 0); n_scripts[rid] = n + (not renamed)
            name = f'{a.name}{n:02X}'
            if k in leaf_doors:                 # a leaf of a clickable ARE door: GemRB gives the door the click
                door, host_oid = leaf_doors[k]
                if host_oid == oid:
                    door['script'] = name
                    _write(bdir, name, f'// {name}: USE/LOOK of door leaf {oid} (script of ARE door {door["name"]}; '
                           f'T<kind>{oid} = handler)\n' + door_click_text(text))
                else:
                    _write(bdir, name, f'// {name}: USE/LOOK of door leaf {oid}: unused, its ARE door '
                           f'{door["name"]} runs leaf {host_oid}\'s handler (one script per door)\n' + text)
                continue
            boxes = object_boxes(a, ctx.scale, oid, feet=True)
            numbers = copy_numbers(a, rid, oid) if renamed else None
            if renamed and len(numbers) != len(boxes):
                raise SystemExit(f'region {rid:02X}: a numbered copy of object {oid} is outside the area')
            if not renamed:
                _write(bdir, name, f'// {name}: USE/LOOK of object {oid} (info point; T<kind>{oid} = handler)\n' + text)
            ks = box_copies(a, ctx.scale, oid)
            mid = lambda c: areaproj.of(a, ctx.scale).to_px(*(v * C.CELL_PX + C.CELL_PX // 2 for v in c))
            searched = not renamed and searched_copies(oid, text, [mid(placed_cells(a, oid)[k]) for k in ks])
            if not renamed and toggles.tracks_click(ctx, a, oid):
                inner = searched or (lambda j, loot, text=text: text)
                copied = lambda j, loot, oid=oid, ks=ks, inner=inner: toggles.click_block(oid, ks[j]) + inner(j, loot)
            else:
                copied = searched
            if ctx.game == 'ds2' and k in OWN_COUNT:
                counted = copied or (lambda j, loot, text=text: text)
                copied = lambda j, loot, oid=oid, counted=counted, values=OWN_COUNT[k]: (
                    own_count_blocks(oid, j, values) + counted(j, loot))
            inside = ctx.game == 'ds2' and oid in A.CONTENTS
            if inside:
                rest = copied or (lambda j, loot, text=text: text)
                copied = lambda j, loot, oid=oid, rest=rest: contents_block(oid, j) + rest(j, loot)
            if ctx.game == 'ds2' and (len(ks) > 1 or any(ks)):
                import doors
                # point_turn_blocks and own_count_blocks name the first picture. Hide only this copy.
                if oid in doors.PICTURES.get(rid, ()):
                    shared = copied or (lambda j, loot, text=text: text)

                    def copied(j, loot, shared=shared, ks=ks, oid=oid):
                        return shared(j, loot).replace(f'"{doors.picture_name(oid)}"',
                                                       f'"{doors.picture_name(oid, ks[j])}"')

            for j, (poly, (fx, fy)) in enumerate(boxes):
                ux, uy = placement_use_point(a, ctx.scale, rid, oid, j, poly)
                if copied:                      # copy 0 keeps the name; the others' are a series of their own
                    if j:
                        n = n_search.get(rid, 0); n_search[rid] = n + 1
                        name = f'{a.name}{"TUVXYZ"[n // 36]}{"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[n % 36]}'
                    _write(bdir, name, f'// {name}: USE/LOOK of object {oid}, copy {j} (info point; T<kind>{oid} = '
                           f'handler)\n' + copied(j, loot_point(a, poly, ux)))
                if renamed:                     # one script per copy, a series of its own: the other scripts keep their names
                    name = f'{a.name}S{numbers[j]:X}'
                    _write(bdir, name, f'// {name}: USE/LOOK of object {oid}, renamed {renamed[0]} (info point; '
                           f'T<kind>{renamed[0]} = handler)\n' + number_block(renamed[0], numbers[j]) + text)
                a.regions.append({'name': f'Obj{oid}_{j}', 'type': 1, 'poly': poly, 'script': name,
                                  'flags': INFO_USEPOINT, 'use_x': ux, 'use_y': uy})
                if searched or inside:
                    fx, fy = loot_point(a, poly, ux)
                    if inside and len(boxes) == 1 and any(f'spot({oid})' in t for t in ctx.tra.text.values()):
                        fx, fy = mid(placed_cells(a, oid)[ks[j]])     # one pile with what its dialog lays (DSExpr._spot)
                if inside or '[-1.-1]' in text:           # GemRB: an info point's own spot is its trap launch position
                    a.regions[-1].update(launch_x=int(fx), launch_y=int(fy))
        elif host == 'sensor':                  # invisible host actor(s) at the object's placements in its region
            rid, oid = k
            a = ctx.areas[rid]
            n = n_scripts.get(rid, 0); n_scripts[rid] = n + 1
            name = f'{a.name}{n:02X}'
            if 'AttackedBy(' in text:
                text = toggles.attack_blocks(ctx, a, oid) + text
            _write(bdir, name, f'// {name}: sight/attack host of object {oid} (T<kind>{oid} = handler)\n' + text)
            write_sensor_cre(os.path.join(src_dir, 'bin', 'override'), name, C.obj_script_name(oid), name,
                             attack='AttackedBy(' in text, ds2=ctx.game == 'ds2')
            for j, (px, py) in enumerate(object_points(a, ctx.scale, oid), 1):
                act = {'oid': -oid, 'name': f'Sensor{oid}', 'x': px, 'y': py, 'cre': name, 'orient': 0}
                if j > 1:
                    act['script_name'] = f'{C.obj_script_name(oid)}_{j}'
                a.actors.append(act)
        elif host == 'actor':
            name = C.obj_script_name(k)
            _write(bdir, name, f'// {name}: object-trigger dispatch of object {k} (T<kind>{k} = handler)\n'
                   + dying_first(one_copy(k, text)))
            out[k] = name
        elif host == 'area-last':
            area_last[k] = text
        else:
            area_extra[k] = text
    if ctx._ahead:
        ctx._ahead.close()
    cells = cell_regions(ctx, placed_in)
    for rid, text in area_text.items():
        extra = area_extra.get(rid, '')
        # arm blocks of the area's object-trigger handlers first: above the bout's and the init's blocks (which
        # end without Continue() and would hold them off while they match); the dialog cell globals above all
        song = ds2req.area_blocks(ctx.areas[rid]) + ds2req.shake_blocks(text + extra + area_last.get(rid, ''))
        if ctx.game == 'ds1' and rid == 0x27:
            song += device_trips(ctx)
        if ctx.game == 'ds1' and rid == 0x28:
            # The area can run before the slimes execute their queued increments.
            # End this pass before TN1373 can read GF429 and disarm itself.
            song += ('IF\n  Global("DSWAIT156","GLOBAL",1)\nTHEN\n  RESPONSE #100\n'
                     '    SetGlobal("DSWAIT156","GLOBAL",0)\nEND\n\n')
        _write(bdir, ctx.areas[rid].name, song + cell_blocks(ctx, rid, cells.get(rid, ())) + ''.join(arm_blocks.get(('area', rid), ())) + enc_text.get(rid, '') + bout_blocks(ctx, rid) + text + ('\n// object triggers of objects that are no actors (Myself = the area)\n'
                                                  + extra if extra else '') + toggles.blocks(ctx, ctx.areas[rid]) + area_last.get(rid, ''))
    for rid in area_text:                       # every dialog is built: what each one tests is known
        for name in sorted({r['script'] for r in ctx.areas[rid].regions if r.get('script') in region_text}):
            if lead := box_cell_blocks(ctx, rid, region_text[name]):
                _write(bdir, name, lead + region_text[name])
    with open(os.path.join(src_dir, 'todo', 'todo_script_dialogs.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'// dialogs started by scripts: {dict(dstats)}\n' + '\n'.join(dtodo) + '\n')
    ctx.script_dialog_stats = dstats
    for rid, items in todo.items():
        tp = os.path.join(src_dir, 'todo', f'todo_rgn{rid if isinstance(rid, int) else 255:02X}.txt')
        os.makedirs(os.path.dirname(tp), exist_ok=True)
        with open(tp, 'a', encoding='utf-8', newline='\n') as f:
            for src, (where, txt, why) in dict.fromkeys(items):
                f.write(f'{src}: GPL {where} {txt}  -- {why}\n')
    return out


def narrator_choice(pics, roots, have):
    """PORT id a script dialog's helper starts with (dlgportraits.default_pic), 0 if none (narration) or no art
    for it. pics: {PORT id: count}; roots: dlgportraits.root_counts; have: ids with a portrait image."""
    first = collections.Counter()
    for (pid, _who), n in roots.items():
        first[pid] += n
    pid = default_pic(pics, first)
    return pid if pid in have else 0


_RESPONSE = re.compile(r'^  RESPONSE #.*?^END', re.M | re.S)


def narrator_dialogs(ctx, src_dir, have):
    """Stage A, after every translator: each script dialog (ctx.dialog_hosts) starts on a helper owner made at
    Player1, so the dialog panel shows the DS portrait (or no face and no name) instead of Player1's: the one the
    script shows as it starts the dialog (START_FACE), else narrator_choice. A dialog that sets a face of its own
    before its first page always has narrator_choice's, which prefers that one.
    In <src>/baf: DIALOG_START -> CreateCreatureObjectOffset(helper CRE, Player1) + StartDialogOverride(dlg,
    helper). Player1 still speaks (the replies); BeginDialog swaps nothing (Player1 is the protagonist).
    Returns {dialog: {PORT id of a start}}, {PORT id: dialogs} for actors.write_narrators, and the count of owner actions wrapped."""
    import re
    chosen = {d: narrator_choice(ctx.pics.get(d, {}), ctx.root_pics.get(d, {}), have) for d in ctx.dialog_hosts}
    start = re.compile(r'^([ \t]*)ActionOverride\(Player1,StartDialogOverride\("(\w+)",Player1\)\)(?:  // face: (\d+))?[ \t]*$', re.M)
    used = collections.defaultdict(set)

    def sub(m):
        if m.group(2) not in chosen:
            return m.group(0)
        pid = chosen[m.group(2)]
        if m.group(3) and not ctx.root_pics.get(m.group(2)):
            pid = int(m.group(3)) if int(m.group(3)) in have else 0
        used[m.group(2)].add(pid)
        return (f'{m.group(1)}CreateCreatureObjectOffset("{NARRATOR_CRE.format(pid)}",Player1,[0.0])\n'
                f'{m.group(1)}ActionOverride(Player1,StartDialogOverride("{m.group(2)}","{NARRATOR_NAME.format(pid)}"))')
    bdir = os.path.join(src_dir, 'baf')
    for f in sorted(os.listdir(bdir)):
        if f.lower().endswith('.baf'):
            p = os.path.join(bdir, f)
            t = open(p, encoding='utf-8', newline='').read()
            # a response that sends a creature to Player1 and opens a dialog: it waits until the helper has gone, the
            # ticks before the dialog opens included (dlgportraits.walk_after_helper)
            t2 = _RESPONSE.sub(lambda m: walk_after_helper(m[0], 2 * HELPER_LEAVES) if 'DSNAR' in m[0] else m[0],
                               start.sub(sub, t))
            if t2 != t:
                open(p, 'w', encoding='utf-8', newline='').write(t2)
    paths = [os.path.join(src_dir, 'dlg', d + '.d') for d in chosen]
    wrapped = sum(sidejob.spread(wrap_file, [p for p in paths if os.path.exists(p)], weight=os.path.getsize))
    by_id = collections.defaultdict(list)
    starts = {d: used.get(d) or {pid} for d, pid in chosen.items()}
    for d, pids in sorted(starts.items()):
        for pid in pids | {chosen[d]}:                     # also its default's: a scenario may open it on that one
            by_id[pid].append(d)
    return starts, dict(by_id), wrapped
