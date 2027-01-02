"""GPL statements -> IE action text. Returns (list_of_actions, todo_reason_or_None).

Extend this table as hand-porting reveals the right IE equivalent; keep each mapping small and readable.
"""
import functools, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from translate import arith
from translate import core as C
from translate import ds2req, movelatch, submaps, toggles
import fli2mve
import dscombat
import areaproj
import gplir
import objid
import paths
import rules
import spells

# DS1 REQUEST codes: {code: (name, effect)}, for TODO texts. A copy of opends' tools/gpl-disasm/syms/requests.toml
# (MIT; after Calvin Rodo's yuan-ti GplRequests.cs, MIT), kept here so the build reads nothing from the git-ignored
# ref/, which no build stamp records (stamp-requests-toml).
_REQ = {
    1: ('REST_RAISE', 'the party rests; fallen members get up too'),
    2: ('SET_DOOR', 'open (a = 0) or close (a = 1) the matching doors'),
    3: ('SKILL_CHECK', 'a thief skill check: skill a, situation b'),
    4: ('REST', 'the party rests'),
    5: ('TOGGLE_STATE', "toggle the object's state and play its animation"),
    6: ('CINEMATIC', 'play cinematic a; the script goes on after it'),
    7: ('TRAP', 'a trap: item -who at (a, b), avoided or set off'),
    8: ('RANDOM_MONSTER', "the region's random monster (a = 0), or how many of it (a != 0)"),
    9: ('TRANSFORM', 'replace the object with OJFF a (b != 0: at its start)'),
    10: ('BLOCK_CELL', 'cell (a, b) blocks movement'),
    11: ('UNBLOCK_CELL', 'cell (a, b) no longer blocks movement'),
    12: ('BLOCK_SIGHT', 'cell (a, b) blocks sight'),
    13: ('UNBLOCK_SIGHT', 'cell (a, b) no longer blocks sight'),
    14: ('ARENA_BOUT', 'the arena bout with Celgor at (a, b); the script goes on after it'),
    15: ('MOVE_CURSOR', 'back to the move pointer'),
    16: ('MUSIC_LEVEL', "the music's intensity level a"),
    17: ('PLACE_OBJECT', 'place OJFF -who at cell (a, b)'),
    18: ('SET_ALLEGIANCE', "the matching creatures' allegiance = a"),
    19: ('GAME_OVER', 'the game is over'),
    20: ('COUNT_CREATURES', 'how many creatures have an allegiance bit of a (all with 0)'),
}

# DS2 REQUEST codes (DSUN.EXE overlay 35: dispatcher +0x165, jump table +0x6c7, codes 1-53; read with
# tools/x86dis16.py --ds2-request N; .okf/reference/ds2-request-codes.md). Codes 1-13, 15, 17-20 have DS1's arms
# (_REQ). 14 (ARENA_BOUT) and 16 (MUSIC_LEVEL) are empty functions in DS2. Only the codes the DS2 scripts call
# are listed; others keep "REQUEST n".
DS2_REQ = {
    22: ('LEAVE_TURN_ORDER', "in combat, every match drops out of the round's turn order (no IE equivalent)"),
    23: ('ADD_CONDITION', 'condition a (< 113, spells.ds2_condition_name: 35 Afraid, ...) on every match'),
    24: ('HAS_CONDITION', 'query: 1 if a match has condition a'),
    25: ('FIRST_STRIKE', 'the next combat: side a gets +30 initiative (0 allegiances 0/4/5/6, 1 2/7/8, 2 3/9/10)'),
    26: ('PALETTE_TINT', 'tint the palette toward RGB digits a (r*100+g*10+b) over b/10 steps at speed b%10; '
                         'b < 10: back to the region palette'),
    27: ('SHAKE', 'shake the screen: amplitude a/10, axis a%10 (1 vertical, 2 horizontal, 3/4 both), b steps'),
    28: ('STORE_PRICES', "the next merchant's price modifiers a and b (1..100 add, > 100 percent, < 0 subtract)"),
    29: ('SAVE_LOCALS', "copy the script's locals aside (around CALL_GLOBAL)"),
    30: ('RESTORE_LOCALS', "copy them back"),
    31: ('SET_CELL_FLAG', 'cell (a, b) gets map flag 4'),
    32: ('CLEAR_CELL_FLAG', 'cell (a, b) loses map flag 4'),
    33: ('MAP_BORDER', 'the view scrolls only inside cells (a/1000, a%1000) + (b/1000, b%1000) (sub-map regions)'),
    34: ('OVERHEAD_MAP', 'the automap shows BMP region*25 + a + 20100 (sub-map regions)'),
    36: ('REDRAW_VIEW', 'redraw the map view at the current camera'),
    37: ('FADE', 'a = 0/1, b = 0: black out the screen; b = 1: fade in from black'),
    38: ('VIEW_CELL', 'scroll the view to cell (a, b)'),
    39: ('TRANSITION_LINE', 'INTRb.VOC plays at the next region change'),
    40: ('REMOVE_CONDITION', 'condition a (< 113) off every match; a >= 113 removes a fixed list of ailments'),
    44: ('SPEECH', 'play voice line SPCHa.VOC (when the CD speech is on)'),
    46: ('MISSILE', 'animate a missile from who (9999: from cell a = x*1000+y) to the PROJECTILE_TARGET; '
                    'b holds its sprite and speed digits'),
    47: ('PROJECTILE_TARGET', 'the next MISSILE flies to cells a, b (x*1000+y)'),
    49: ('SET_FIELD', 'field a of every matching object = b'),
    50: ('CD_SPEECH', '1 = CD audio with speech, 2 = CD audio, 0 = none'),
    51: ('RESET_MODE', 'query: back to the normal interface mode; 1 if mode [0xDAB] was 1'),
    52: ('COMBAT_MUSIC_LEVEL', 'combat music intensity a (DJ.DAT bucket: < 4 low, 4-7 mid, > 8 high)'),
    53: ('DESTROY_SCENE', "centre the view on every match and play BMP 11016's frames over it (Elder Brain)"),
}
# Codes with nothing to do in GemRB: 22 (real-time combat has no turn list), 29/30 (IE locals are per chunk),
# 36 (GemRB redraws every frame).
DS2_NOOP_REQ = (22, 29, 30, 36)
DS2_EMPTY_REQ = (14, 16)            # empty arms in DS2: DS1's ARENA_BOUT and MUSIC_LEVEL must not fire there
# REQUEST 49 fields on a combat record (ovr35+0x259d): 0 id (+6), 23 allegiance (+0x15), 32 facing (+0x1F, 0-7
# clockwise from north, then the sprite is redrawn); also 13/14 (words +0/+2), 18/19 (+0xE/+0xF), 25 (flags
# byte +0x18), 33 (+0x20). Other object kinds take other fields (3, 7).
F49_ID, F49_ALLEGIANCE, F49_FACING = 0, 23, 32
# Non-combat objects (kind 1, 0x17-byte records at [0x19C1]) take fields 0, 1 (+2), 3 (+6), 7 (+0xE), 8 (+0x10),
# 10 (+0x13); kind 5 (0x17-byte records at [0x19D1]) 0, 25 (+0x15), 33 (+0x16). Fields 7, 25 and 33 are the scratch
# bits the scripts read back (core.F_DS2_SCRATCH: GLOBALs F7_<oid>, F25_<oid>, F33_<oid>).
F49_SCRATCH = (7, 25, 33)


# UNBLOCK_CELL of the cell its own creature stands on, by (chunk, address): why that cell is free already. DS1 GPL
# 120@0x026c runs for object 8 as it becomes 1258: 8 comes from 2237, which the ETAB of region 28 puts on the free
# cell (52, 50), and only walks from there; no script of the region blocks a cell (REQUEST 10 is in GPL 2, 71, 89, 137,
# 149, 195 and MAS 42 only). GPL 149@0x0371 gets here with the sand pile 1262 on none of the four cells its IFs just
# asked for, the only ones where that chunk makes a pile and blocks the cell: it is the pile the ETAB of region 23
# places on (59, 74), a cell its GMAP leaves free.
OWN_CELL_FREE = {(120, 0x026c): 'the creature stands on a free cell, no script of region 28 blocks one',
                 (149, 0x0371): 'the pile region 23 places stands on a free cell, no script blocks it'}


# SET_DOOR of an object that is in no region, by (chunk, object id). DS2 GPL 94@0x02f8 opens 2410, 2412 and 2414 by
# counting: the ETAB of region 3A has the leaves 2411-2414 (cells 49-55, 24-27), no ETAB of the game has 2410, and no
# chunk names it but this one, so nothing makes it.
NO_SUCH_DOOR = {(94, 2410): 'object 2410 is placed in no region and nothing creates it'}
# FETCH of such an object, by (chunk, address). DS2 GPL 231@0x0a59 tests RANGE(gname[6], name(-5150)) < 5 first, which is
# 999 for an object that is nowhere: the alchemist only says that he looks for the potion, in the original too.
NO_SUCH_ITEM = {(231, 0x0A69): 'object 5150 is placed in no region and nothing creates it, so the test before it is false'}
# USEWITH registered on the object a TRANSFORM of a computed object makes, by (chunk, address). DS2 GPL 91@0x0a04 puts one
# of the gems 3134-3136 into the wall 5140, which turns into 5140 + the gems in it; here the wall stays 5140 and keeps
# its three handlers, so the other gems fit without a new one.
SAME_USEWITH = {(91, 0x0A93), (91, 0x0AB0), (91, 0x0ACD)}
# A thing with a PICKUP handler that leaves the map in the middle of its own dialog, by (chunk, address) of the TELEPORT: it
# is the speaker, and what a speaker that is gone should still do is lost (the 3000 experience points after the tapestry).
# Its script lets it go when the dialog is over (bafbuild).
TAKEN = {(74, 0x0AFC): 2984}
# TAKE of the object the handler is about, where that is no item, by (chunk, address)
NOT_CARRIED = {(1, 0x118A): 'the menu opens only when gname[7] is the pedestal 3301 (0x075b), which nobody carries'}
# MISSILEs with no spell to show, by (chunk, address)
NO_MISSILE = {(255, 0x0327): 'nothing ever sets gnum[129], the target, and the spell number is the row of a cell: '
                             'the script gives its two cells where MISSILE wants a cell and a spell'}


def cell_offset(ctx, dx, dy):
    """An offset of (dx, dy) DS cells -> area px in the current region's area (areaproj.Proj.vec)."""
    a = (getattr(ctx, 'areas', None) or {}).get(getattr(ctx, 'region', None))
    if a is None:
        return dx * 16 * ctx.scale, dy * 16 * ctx.scale
    return areaproj.of(a, ctx.scale).vec(dx * 16, dy * 16)


def _field_base(e):
    """A REQUEST object argument as the base of a ('field', base, path) node: gname[k] -> obj_special(0x20+k)."""
    if e[0] == 'var' and e[1] == 'gname':
        return ('special', 0x20 + e[2])
    if e[0] == 'name':
        return ('obj', e[1])
    if e[0] == 'field' and C.fpath(e) == C.F_ID:          # obj_special(0x28).0: that object
        return e[1]
    return e


def ds_facing_ie(d):
    """DS facing 0-7 (clockwise from north) -> IE orientation 0-15 (0 south, 4 west, 8 north, 12 east)."""
    return (8 + 2 * d) % 16


# GPL 45's soldiers keep their patrol state in field 33: waypoint 0-9, bit 16 = walking west (translate/patrol.py)
PATROL_CHUNK, PATROL_VAR, PATROL_WEST_BIT = 45, 'DSPATROL', 16
PATROL_EAST, PATROL_WEST, PATROL_LEAVE = 0, 1, 2


def view_vars(ctx, chunk):
    """The variables `chunk` views a cell in (VIEW_CELL, DS2 REQUEST 38), and the ones it copies into them (GPL
    21@0x032d: lnum[1] = gnum[24]). bafbuild.dialog_seed gives a dialog their values: GPL 30@0x0171 looks at lnum[9],
    lnum[10], or where these are 0 at the cell its TELEPORT sent the party to."""
    cache = ctx.__dict__.setdefault('_view_vars', {})
    if chunk not in cache:
        ins = ctx.chunk(chunk).ins
        out = {C.var_key(C.unwrap(a), chunk) for i in ins if i.name == 'REQUEST' and C.static(i.args[0], {}, chunk) == 38
               for a in i.args[2:4] if C.unwrap(a)[0] == 'var' and C.unwrap(a)[1] != 'gname'} if C.GAME == 'ds2' else set()
        for i in ins:
            if i.name == 'SET' and len(i.args) == 2 and C.unwrap(i.args[0])[0] == 'var' \
                    and C.var_key(C.unwrap(i.args[0]), chunk) in out:
                v = C.unwrap(i.args[1])
                if v[0] == 'var' and v[1] != 'gname':
                    out = out | {C.var_key(v, chunk)}
        cache[chunk] = frozenset(out)
    return cache[chunk]


def view_key(key):
    return f'_view{key}'


def keep_view(tgt, val, env, chunk, ctx):
    """`v = gname[1|2]` for a variable VIEW_CELL reads (GPL 74@0x038b): whose cell it is, for the rule of code 38.
    True when that and tests of `v == 0` are all that ever read v: the number itself is then needed nowhere."""
    key = C.var_key(tgt, chunk)
    env.pop(view_key(key), None)
    if val not in CELL or not _getxy(env) or key not in view_vars(ctx, chunk):
        return False
    env[view_key(key)] = (CELL.index(val), _getxy(env))
    for i in ctx.chunk(chunk).ins:
        read = i.args[1:] if i.name == 'SET' else i.args
        if tgt in C._vars_in(tuple(read)) and not (i.name == 'REQUEST' and C.static(i.args[0], {}, chunk) == 38) \
                and not (i.name == 'ACCUM' and C.unwrap(i.args[0]) == ('bin', (tgt, '==', ('num', 0)))):
            return False
    return True


def other1_cell(chunk, addr, ctx):
    """Is the instruction at `addr` a VIEW_CELL of gname[1], gname[2] right after GETXY(gname[12]) (GPL 8@0x0043, 145@0x00de,
    246@0x0e59)?"""
    if chunk >= 1000 or ctx.game != 'ds2':
        return False
    ch = ctx.chunk(chunk)
    k = ch.index(addr)
    if not k or ch.ins[k].name != 'REQUEST' or C.static(ch.ins[k].args[0], {}, chunk) != 38:
        return False
    return ch.ins[k - 1].name == 'GETXY' and C.unwrap(ch.ins[k - 1].args[0])[:3] == ('var', 'gname', C.REG_OTHER1)


def view_region(ins, chunk, ctx):
    """The region a VIEW_CELL looks at: where the party's TELEPORT in the same run of code just sent it (GPL
    313@0x062e to region 52, then its view of the cell), else the script's own."""
    if chunk < 1000:                        # no master script (bafbuild.InitBuilder.cid)
        ch = ctx.chunk(chunk)
        for i in reversed(ch.ins[:ch.index(ins.addr)]):
            if i.name in ('LOCAL_RET', 'END_FUNCTION', 'EXIT_GPL', 'ELSE', 'JUMP', 'IFCOMPARE', 'ORELSE'):
                break
            if i.name == 'TELEPORT' and C.unwrap(i.args[0]) == ('num', 32766):
                r = C.static(i.args[1], {}, chunk)
                return r if type(r) is int else ctx.region
    return ctx.region


def ds2_request(code, ins, env, chunk, ctx):
    """DS2-only REQUEST codes -> (actions, why), or None when DS1's mapping applies."""
    if code in DS2_EMPTY_REQ or code in DS2_NOOP_REQ:
        # 29/30 keep the caller's locals across a CALL_GLOBAL (DS2 shares one local area); IE locals are per chunk
        # (core.var_name), so a callee never clobbers them
        return [], None
    if code in (31, 32):                    # SET_CELL_FLAG / CLEAR_CELL_FLAG(who, x, y)
        # DSUN.EXE 0x1ad47 / 0x1ad78 (REQUEST 10-13's routines too) take a cell x, y and return at once unless
        # x < 128 and y < 98. The scripts pass x*1000+y and width*1000+height (16046, 5001), so DS2 sets nothing
        a, b = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
        name, what = DS2_REQ[code]
        if isinstance(a, int) and a >= 128 or isinstance(b, int) and b >= 98:
            return [], f'{name}: {what}; no effect: the original ignores a cell outside its 128x98 map'
        return [], f'{name}: {what}'
    r = ds2req.request(code, ins, env, chunk, ctx)
    if r is not None:
        return r
    if code == 27:                          # SHAKE(who, amp*10 + axis, steps): ovr35+0x1f06 -> ovr35+0x0
        a, b = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
        if isinstance(a, int) and isinstance(b, int) and a > 0 and b > 0:
            x, y = ds2req.shake_steps(a)
            return [f'ScreenShake([{x}.{y}],{b})'], None       # one step a frame; Duration is in AI ticks
        return [], 'SHAKE with a computed amplitude or length'
    if code == 37:                          # FADE(who, a, b)
        a, b = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
        if b == 1:                          # the region's palette back, in steps (ovr35+0x1d2e)
            return ['FadeFromColor([20.0],0)'], None
        if b == 0 and a in (0, 1):          # palette zeroed at once (ovr35+0x284d); GemRB un-fades by itself if no
            return ['FadeToColor([1.0],0)'], None       # FadeFromColor follows (GlobalTimer fadeOutFallback)
        return [], 'FADE with a computed mode'
    if code == 38:                          # VIEW_CELL(who, x, y): the view moves to the cell
        if (ins.args[2], ins.args[3]) == CELL and env.get('getxy'):
            return [f'MoveViewObject({env["getxy"]},0)'], None
        x, y = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
        region = view_region(ins, chunk, ctx)
        if isinstance(x, int) and isinstance(y, int) and ctx.has_region(region):
            _, px, py = ctx.point(region, x, y)
            return [f'MoveViewPoint([{px}.{py}],0)'], None
        kept = [env.get(view_key(C.var_key(C.unwrap(a), chunk))) if C.unwrap(a)[0] == 'var' else None
                for a in ins.args[2:4]]
        if kept[0] and kept[1] and (kept[0][0], kept[1][0]) == (0, 1) and kept[0][1] == kept[1][1]:
            return [f'MoveViewObject({kept[0][1]},0)'], None        # its cell, kept in two variables (keep_view)
        if _getxy(env) and not (isinstance(x, int) or isinstance(y, int)) and \
                _axis_offset(ins.args[2], 0, env, chunk) == 0 and _axis_offset(ins.args[3], 1, env, chunk) == 0:
            return [f'MoveViewObject({_getxy(env)},0)'], None
        if (ins.args[2], ins.args[3]) == CELL and other1_cell(chunk, ins.addr, ctx):
            from translate import runtime
            return runtime.view_other1(ctx), None       # who it is, the game knows (core.OTHER1_GLOBAL)
        from translate import runtime
        acts = runtime.orders(ins.args[2], ins.args[3], ['MoveViewPoint([@],0)'], env, chunk, ctx)
        if acts is None and (C.GAME, chunk, ins.addr) == ('ds2', 74, 0x03A0):
            # leaving the tent (74@0x0551): lnum[6|7] are 9,14 in place 1 only and else 0, that is the cell of the party
            # (GETXY at 0x037f), which has just been sent to another area. The travel puts the view on it by itself
            return [], None
        return (acts, None) if acts else ([], 'VIEW_CELL at a computed cell')
    if code == 44:                          # SPEECH(who, n): build_ds2.speech_lines writes spch<n>.wav
        n = C.static(ins.args[2], env, chunk)
        if isinstance(n, int) and 0 < n < 1000:
            return [f'PlaySoundNotRanged("SPCH{n}")'], None
        return [], 'SPEECH with a computed line'
    if code == 49 and empties_clicked(ins, chunk) and env.get('_click_owner') is not None:
        return [f'SetGlobal("{clicked_gone_var(env["_click_owner"])}","GLOBAL",1)'], None
    if code == 49:                          # SET_FIELD(who, field, value) on every match
        to = env.pop('_voucher_to', None)
        form = C.amount_form(ins.args[3], env, chunk) if to and C.static(ins.args[2], env, chunk) == 1 else None
        if form and (row := C.amount_name((form[0], form[1], form[2] - 1))):
            # the quantity of the item just made (GPL 76, vouchers for the ore): one is there, here are the others
            return _who_actions(to, f'CreateItemNumGlobal("GLOBAL{row}","{C.VOUCHER[0]}")'), None
        amount = C.unwrap(ins.args[3])
        name = C.var_name(amount[1], amount[2], chunk) if to and amount[0] == 'var' and C.static(ins.args[2], env, chunk) == 1 else None
        if name:                                # the game worked the number out into this variable
            return ['SetGlobal("DSVOUCH","GLOBAL",-1)', f'AddGlobals("DSVOUCH","{name}")',
                    *_who_actions(to, f'CreateItemNumGlobal("GLOBALDSVOUCH","{C.VOUCHER[0]}")')], None
        who = C.obj_ref(ins.args[1], env, chunk)
        f, v = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
        from translate import fields
        base = fields.base_of(ins.args[1]) if isinstance(f, int) else None
        computed = lambda: base and fields.write(('field', base, (f,)), ins.args[3], env, chunk, ctx,
                                                 C.STALE if '_door' in env else C.OPAQUE)
        item = env.get('_usewith_item') is not None or C.charged_oid(ins.args[1], env) is not None
        if not who and not (f == 7 and item):   # an item has no IE object
            acts = computed()
            if acts:
                return acts, None
            return [], f'SET_FIELD {f} of a computed object'
        if f == 33 and chunk == PATROL_CHUNK and isinstance(v, int):
            return [f'SetGlobal("{PATROL_VAR}","GLOBAL",{PATROL_WEST if v & PATROL_WEST_BIT else PATROL_EAST})'], None
        if f == F49_FACING and isinstance(v, int):
            return _who_actions(who, f'Face({ds_facing_ie(v & 7)})'), None
        if f == F49_ALLEGIANCE and isinstance(v, int):
            return ds2_set_allegiance(who, owner_id(ins.args[1], ctx, env), v, ctx), None
        if f == F49_ID:                     # the object takes another id: it answers to that name from now on
            n = _object_id(ins.args[3])
            if n is None:
                n = C.name_value(v)
            if n is not None:
                return [f'{C.ALIAS} "{C.obj_script_name(abs(n))}" {who}', _stamp(abs(n), who)], None
            return [], 'SET_FIELD 0 (id) to a computed id'
        if f == ds2req.F49_VALUE and chunk == ds2req.ROBBERY:
            return [], None                 # the purse's worth: the robber carries it (ds2req.robbery)
        if f in F49_SCRATCH or f == ds2req.F49_VALUE:   # the bits scripts read back as obj.7, .25, .33 (core.F_DS2_SCRATCH)
            ref = ('field', _field_base(ins.args[1]), (gplir.REQUEST_FIELD3 if f == ds2req.F49_VALUE else f,))
            named = C.scratch_var(ref, env) is not None
            unknown = C.STALE if '_door' in env else C.OPAQUE       # a script (bafbuild) or a dialog
            acts = C.scratch_set_actions(ref, ins.args[3], env, chunk, unknown)
            if acts is None and (item or f == ds2req.F49_VALUE):
                acts = C.scratch_copy_actions(ref, ins.args[3], env, chunk, unknown)
            if acts is None:
                acts = computed()
            if acts is not None:
                return acts, None
            return [], (f'SET_FIELD {f} to a computed value' if named else
                        f'SET_FIELD {f} of an object the translator cannot name')
        acts = computed()
        if acts:
            return acts, None
        if f in (F49_FACING, F49_ALLEGIANCE):
            return [], f'SET_FIELD {f} to a computed value'
        return [], f'SET_FIELD {f}: {"field" if isinstance(f, int) else "computed field"} with no IE equivalent'
    if code == 47:                          # PROJECTILE_TARGET(who, a, b): the next MISSILE's target cell a
        a = C.static(ins.args[2], env, chunk)
        ctx.missile_to = (chunk, ctx.point(ctx.region, a // 1000, a % 1000)[1:], a, C.static(ins.args[3], env, chunk)) \
            if isinstance(a, int) and a > 0 and ctx.has_region(ctx.region) else (chunk, None)
        if not isinstance(a, int):          # cell a is known only in the game: into a global for the MISSILE
            from translate import runtime
            acts = runtime.keep_code(MISSILE_POINT, ins.args[2], env, chunk, ctx)
            if acts:
                ctx.missile_to = (chunk, MISSILE_POINT)
                return acts, None
        return [], None if ctx.missile_to[1] else 'PROJECTILE_TARGET at a computed cell'
    if code == 46:
        return ds2_missile(ins, env, chunk, ctx)
    if code in (23, 40):
        return ds2_condition(code, ins, env, chunk)
    if code in (33, 34):                    # the sub-area is the border, its minimap the picture
        site = ('GPL', chunk, ins.addr) if chunk < 1000 else ('MAS', chunk - 1000, ins.addr)     # bafbuild.cid
        why = submaps.closed_reason(ctx.region, code, *(C.static(e, env, chunk) for e in ins.args[2:4]), site)
        return [], why and f'{DS2_REQ[code][0]}: {why}'
    if code == 22:                          # LEAVE_TURN_ORDER: GemRB's fights have no turn order
        return [], None
    if code in DS2_REQ:
        nm, doc = DS2_REQ[code]
        return [], f'{nm}: {doc}'
    return None


def ds2_condition(code, ins, env, chunk):
    """ADD_CONDITION (23) / REMOVE_CONDITION (40)(who, a, b) -> ApplySpellRES of the condition's add or remove SPL
    (spells.DS2_SCRIPT_COND) on who."""
    nm = DS2_REQ[code][0]
    a = C.static(ins.args[2], env, chunk)
    if not isinstance(a, int):
        return [], f'{nm} of a computed condition'
    if a in spells.DS2_COND_NO_EFFECT:
        return [], None
    if code == 40 and a >= 113:         # DS2.EXE's fixed list of ailments
        a = spells.DS2_AILMENTS_CODE
    elif a not in spells.DS2_SCRIPT_COND:
        return [], f'{nm} {a}: condition with no port effect'
    res = spells.cond_res(a, code == 23)
    if code == 40 and C.party_member_reg(ins.args[1], env):
        # GPL 99 frees each member of a GETPARTY loop that has it: off every member (a no-op on the rest)
        return [f'ApplySpellRES("{res}",Player{p})' for p in C.PARTY_SLOTS], None
    who = C.obj_ref(ins.args[1], env, chunk)
    if not who:
        return [], f'{nm} {a} on a computed object'
    return [f'ApplySpellRES("{res}",{who})'], None


# A MISSILE of a healing record from a creature at its own cell is the spell cast on itself: the drink from the Cup
# of Life (GPL 165@0x045c Raise Dead, 0x048c Heal) and the mushroom 30029 (GPL 26@0x01e4 Cure Critical Wounds) heal
# with nothing else. Record n is spell n + 1; the raise is REST_RAISE's, without Raise Dead's lost Constitution
# GPL 182@0x0bf3, the healer of the font ("Shall I heal you now?"): Cure Serious Wounds on every party member
DS2_MISSILE_HEALS = {170: spells.resref(171), 194: spells.resref(195), 203: spells.FREE_RAISE, 210: spells.resref(211)}


MISSILE_POINT = 'DSMISS'        # global: the point of a computed PROJECTILE_TARGET


def _at(point, actions, ctx):
    """`actions`, with [@] for the point, at `point`: (x, y), or the global that keeps a computed one."""
    if isinstance(point, str):
        from translate import runtime
        return runtime.orders_at(point, actions, ctx)
    return [a.replace('[@]', f'[{point[0]}.{point[1]}]') for a in actions]


def ds2_missile(ins, env, chunk, ctx):
    """MISSILE(who, a, b) -> cast effect at cell a and flight from there to the object `who`,
    or the PROJECTILE_TARGET (REQUEST 47 just before) when who = 9999. (46 sets
    [45AA], and with it ovr24+0x55 takes the source from [43DB], cell a, whoever `who` is; ovr35+0x198F passes caster -1
    and `who` as the target. The healer of GPL 182@0x0bf3 is the source, the member the target.) b % 1000
    is a DS2 spell record (RESOURCE.GFF DATA, ovr24+0x0 -> resident 0xb8:0x3), driver.Ctx.missile_fx.
    At a cell, a record with an area (spells.DS2_MISSILE_AREAS) hits everyone in it, the party too: the caster is -1,
    which ovr24+0x396 gives allegiance 11, and target 1 or 6 of the record asks for no side (ovr39+0xb8c). An invisible
    helper at the source casts it and goes by its own script (spells.MISSILE_CASTER_BAF; ds2-missile-harm)."""
    b = C.static(ins.args[3], env, chunk)
    at_object = C.static(ins.args[1], env, chunk) != 9999
    target = getattr(ctx, 'missile_to', (None, None))
    tgt = _obj_ref(ins.args[1], env, chunk, ctx) if at_object else target[1] if target[0] == chunk else None
    if (chunk, ins.addr) == (137, 0x01D9) and not isinstance(b, int):
        # the ward's jet: lnum[3] is 2 ** RAND(3), and each of 1, 2, 4, 8 sets the spell. The page's branch for any other
        # value is never taken
        return [], None
    if not isinstance(b, int):
        why = NO_MISSILE.get((chunk, ins.addr))
        return [], 'MISSILE of a computed spell' + (f'; no effect: {why}' if why else '')
    cast, missile = ctx.missile_fx(b % 1000)
    sid = b % 1000 + 1
    if sid == 27 and not at_object:     # wizard Dispel Magic has the priest spell's area and effect
        sid = 151
    wall = None
    if not at_object and tgt and len(target) == 4 and isinstance(target[3], int):
        wall = spells.DS2_FIRE_WALLS.get((sid, target[2], target[3]))
    harm = None if at_object or not tgt or sid not in spells.DS2_MISSILE_AREAS else \
        spells.missile_res(sid, b // 1000 % 100)
    aimed = harm and spells.DS2_AREA[sid][0] != 'B'        # a line, cone or wall lies along the line of fire
    if not at_object and tgt and sid == 71:
        harm = spells.DEATH_FOG
    acts, src = [], None
    healed = C.obj_ref(ins.args[1], env, chunk) if b % 1000 in DS2_MISSILE_HEALS else None
    if b % 1000 in DS2_MISSILE_HEALS and C.party_member_reg(ins.args[1], env):       # in a GETPARTY loop: all of them
        acts += [f'ApplySpellRES("{DS2_MISSILE_HEALS[b % 1000]}",Player{p})' for p in C.PARTY_SLOTS]
    elif healed:
        acts.append(f'ApplySpellRES("{DS2_MISSILE_HEALS[b % 1000]}",{healed})')
    elif at_object and tgt and sid in spells.DS2_CREATURE_MISSILES and (
            tgt != 'Player1' or (chunk, ins.addr) == (126, 0x06D0)):  # unrolled GETPARTY includes Player1
        # GPL 98 immediately deals 500 damage to the same creature. Leave the kill to that order.
        if chunk == 124 and sid in (241, 43):
            # The door is outside, but the clone is created in D24401. Send these
            # orders with the clone's HUNT so submap_rooms queues them after creation.
            acts.append(f'ActionOverride({tgt},ApplySpellRES("{spells.record_res(sid)}",Myself))')
        elif (chunk, ins.addr) != (98, 0x17D7):
            acts.append(f'ApplySpellRES("{spells.record_res(sid)}",{tgt})')
    elif at_object and sid in spells.DS2_RECORD_CASTS and C.obj_ref(ins.args[1], env, chunk) == 'Player1':
        # The tome and ward specify their own level, independent of the reader's spellbook.
        acts.append(f'ApplySpellRES("{spells.record_res(sid)}",Player1)')
    elif at_object and sid in spells.DS2_SPELLS and C.obj_ref(ins.args[1], env, chunk) == 'Player1':
        # a trap: the original rolls the record's damage and applies it to each target, with nobody as the caster
        # (ovr24+0x04b0, +0x04de). GPL 325@0x0792's chest, 184@0x03f0's tome, 125@0x03c5's gates to the elements
        acts.append(f'ApplySpellRES("{spells.resref(sid)}",Player1)')
    if cast or aimed or (missile and tgt):
        a = C.static(ins.args[2], env, chunk)
        if isinstance(a, int) and (a > 0 or a == 0 and missile) and ctx.has_region(ctx.region):
            src = ctx.point(ctx.region, a // 1000, a % 1000)[1:]
        elif not isinstance(a, int):
            from translate import runtime
            kept = runtime.keep_code(MISSILE_POINT + 'S', ins.args[2], env, chunk, ctx)
            if kept is None:
                return [], f'MISSILE of spell {b % 1000}: from a computed cell'
            acts += kept
            src = MISSILE_POINT + 'S'
    if cast and src:
        acts += _at(src, [f'CreateVisualEffect("{ctx.effect(cast)}",[@])'], ctx)
    helper = [f'CreateCreatureImpassableAllowOverlap("{spells.MISSILE_CASTER_CRE}",[@],0)']
    if tgt and missile:
        fx = ctx.missile(missile)
        if harm and sid in spells.FIREBALL_MISSILES:
            aimed = True  # DSMC carries both the BAM and the damage
        elif src:
            # Resolve LastTrigger on the calling script, before the helper takes over.
            if at_object and tgt == 'LastTrigger':
                tgt = MISSILE_POINT + 'T'
                acts += [f'SetGlobal("{tgt}","GLOBAL",-1)', f'SaveObjectLocation("GLOBAL{tgt}","",LastTrigger)']
                at_object = False
            if at_object:
                # Computed cells queue area actions through DSExpr. Keep the override in that queue
                # too, or a dialog can try to cast before the area has created the helper.
                shot = f'ActionOverride("{spells.MISSILE_CASTER}",ReallyForceSpellRES("{fx}",{tgt}))'
                acts += _at(src, helper + [shot], ctx)
            else:
                acts += _at(src, helper, ctx)
                acts += _at(tgt, [f'ActionOverride("{spells.MISSILE_CASTER}",ReallyForceSpellPointRES("{fx}",[@]))'], ctx)
    elif tgt and cast:
        fx = ctx.effect(cast)
        if at_object:
            acts.append(f'CreateVisualEffectObject("{fx}",{tgt})')
        else:
            acts += _at(tgt, [f'CreateVisualEffect("{fx}",[@])'], ctx)
    if wall:
        end = ctx.point(ctx.region, *divmod(target[3], 1000))[1:]
        src, tgt = tgt, tuple((a + b) // 2 for a, b in zip(tgt, end))
        aimed, harm = True, wall
    if harm:
        blast = [f'ActionOverride("{spells.MISSILE_CASTER}",ReallyForceSpellPointRES("{harm}",[@]))']
        if aimed and sid in spells.FIREBALL_MISSILES and src == MISSILE_POINT + 'S' and tgt == MISSILE_POINT:
            # Two DSExpr calls prepend the shot ahead of its caster. Submit both
            # points together so _execute can reverse the whole pair (GPL 176).
            create = helper[0].replace('[@]', '[@DSMISSS]')
            acts += _at(tgt, [create, *blast], ctx)
        else:
            acts += _at(src, helper, ctx) + _at(tgt, blast, ctx) if aimed and src else _at(tgt, helper + blast, ctx)
    if not acts:
        return [], f'MISSILE of spell {b % 1000}: ' + (
            'no effect objects' if not (cast or missile) else 'at an unknown object' if at_object else 'no target cell')
    return acts, None


CELL = (('var', 'gname', 1), ('var', 'gname', 2))        # the cell GETXY(obj) wrote


def _unwrap(e):
    while e[0] == 'bin' and len(e[1]) == 1:
        e = e[1][0]
    return e


def _object_id(e):
    """name(-id) or NAMETONUM(name(-id)) -> id, else None."""
    e = _unwrap(e)
    if e[0] == 'call' and e[1].name == 'NAMETONUM' and e[1].args:
        e = _unwrap(e[1].args[0])
    return e[1] if e[0] == 'name' else None


def _static_object_id(e, env, chunk):
    """_object_id, or NUMTONAME(v) / a static variable or expression holding an id (GPL 17@0x03dc: lnum[0] =
    NAMETONUM(name(-2177)) before a shared CALL_LOCAL; GPL 14@0x0728: TRANSFORM(281, lnum[3], 1)) -> id, else None."""
    oid = _object_id(e)
    if oid is not None:
        return oid
    u = _unwrap(e)
    if u[0] == 'call' and u[1].name == 'NUMTONAME' and u[1].args:
        u = u[1].args[0]
    v = C.static(u, env, chunk)
    if v is C.UNKNOWN and u[0] == 'bin' and len(u[1]) == 3 and u[1][1] in ('+', '-') and _unwrap(u[1][2])[0] == 'num':
        # lnum[4] = NAMETONUM(name(-6454)), then lnum[4] - 6000 (GPL 244@0x0892): the id is a name, not a number
        base = C.name_value(C.static(u[1][0], env, chunk))
        k = _unwrap(u[1][2])[1]
        v = C.UNKNOWN if base is None else base + (k if u[1][1] == '+' else -k)
    oid = C.name_value(v) if isinstance(v, tuple) else v
    return oid if isinstance(oid, int) and oid > 0 else None


def _obj_ref(e, env, chunk, ctx):
    """C.obj_ref, falling back to _static_object_id (NUMTONAME of a static var) and owner_id (gname[6]/[7]
    from ctx.owner, script-dialog GNAME_OBJECT or single-speaker DIALOG_SPEAKERS)."""
    who = C.obj_ref(e, env, chunk)
    if who:
        return who
    oid = _static_object_id(e, env, chunk)
    if oid is None:
        oid = owner_id(e, ctx, env)
    return f'"{C.obj_script_name(oid)}"' if oid is not None else None


# Object triggers (yuan-ti dsun-exe-reference "Trigger lists" / "Per-creature scripts"): registering one
# sets T<letter><oid> = handler number; bafbuild writes the dispatch blocks. In/not-in LOS share one slot.
ENTITY = {  # command: (letter, index of the object arg, index of offset, index of chunk, index of range)
    'CREATE_NOORDERS_TRIGGER': ('N', 2, 0, 1, None), 'CREATE_INLOS_TRIGGER': ('L', 2, 0, 1, 3),
    'CREATE_NOTINLOS_TRIGGER': ('L', 2, 0, 1, 3), 'CREATE_ATTACK_TRIGGER': ('A', 2, 0, 1, None),
    'CREATE_LOOK_TRIGGER': ('K', 2, 0, 1, None), 'CREATE_USE_TRIGGER': ('U', 2, 0, 1, None),
    'CREATE_USEWITH_TRIGGER': ('W', 0, 2, 3, None), 'CREATE_PICKUP_TRIGGER': ('P', 2, 0, 1, None)}


def trig_var(letter, oid):
    return f'T{letter}{oid}'


USEWITH_BITS = 31       # TW<oid> is a bit set, one bit per USEWITH handler (GemRB globals are signed 32-bit)


def usewith_bit(k):
    """USEWITH handler k (1-based) -> its bit in TW<oid>. An object can hold several USEWITH registrations at
    once, one per item (DS2 door 2974: four elemental items, GPL 146@0x04fe-0x051f), so TW<oid> is a bit set,
    not a handler number like the other T<letter><oid>."""
    return 1 << (k - 1)


def own_var(letter):
    """LOCALS of a creature: the handler registered on this copy alone (own_key), 0 = none. T<letter><oid> is one
    global for every copy of an object, so it cannot order only the slave the party asked (GPL 216@0x127b)."""
    return f'T{letter}OWN'


def own_key(chunk, off):
    """Value of own_var for the handler at GPL (chunk, off): the same for every object, as the dialog that sets it
    can have speakers of several objects, each numbering its handlers itself."""
    return chunk << 16 | off


def own_check(letter, chunk, off):
    return f'Global("{own_var(letter)}","LOCALS",{own_key(chunk, off)})'


def _own_copy(ins, letter, env, chunk, ctx, off, ch):
    """A NOORDERS registration (or clear: file 0) on gname[6]/[7], one copy of an object placed several times: the
    speaker of a talk dialog with several speakers, or the owner of a handler that was itself registered so
    (C.OWN_COPY). -> the actions, None: not that case. The handler is noted for every object the speaker can be."""
    who = _unwrap(ins.args[ENTITY[ins.name][1]])
    if letter != 'N' or who[:2] != ('var', 'gname') or who[2] not in (6, 7) or not isinstance(off, int) \
            or not isinstance(ch, int) or (ch and ch not in ctx.g.types.get('GPL ', {})) or env.get(f'_reg{who[2]}'):
        return None
    if C.OWN_COPY is not None:
        if C.OWN_COPY != (letter, ctx.owner):
            return None
        oids = (ctx.owner,)
    elif len(C.DIALOG_SPEAKERS) > 1 and C.DIALOG_ENTRY and C.DIALOG_ENTRY[0] == chunk \
            and C.obj_ref(who, env, chunk) == 'Myself':
        oids = C.speakers_at(ctx.chunk(chunk), C.DIALOG_ENTRY[1], ins.addr, C.DIALOG_SPEAKERS)
    else:
        return None
    for oid in oids:
        ctx.entity_handler(letter, oid, ch, off, C.OWN, ins.name)
    return [f'SetGlobal("{own_var(letter)}","LOCALS",{own_key(ch, off) if ch else 0})']


def trig_check(letter, oid, k):
    """The trigger literal 'handler k of (letter, oid) is registered'."""
    if letter == 'W':
        return f'BitCheck("{trig_var(letter, oid)}","GLOBAL",{usewith_bit(k)})'
    return f'Global("{trig_var(letter, oid)}","GLOBAL",{k})'


def owner_id(e, ctx, env=None):
    """Object expression -> object id: name(-id), gname[6]/[7] (the object running the handler), or a
    register the script set (gname[8] after CLONE, gname[12] after SET_OTHER)."""
    e = _unwrap(e)
    if e[0] == 'name':
        return e[1]
    if e[0] == 'var' and e[1] == 'gname' and env and env.get(f'_regid{e[2]}') is not None:
        return env[f'_regid{e[2]}'] or None               # 0: an attacker nothing names (bafbuild.fork_attacker)
    if e[:3] == ('var', 'gname', 6) and env and (env.get('_reg6') or C.actor_unknown(env)):
        return None                                       # who set the handler off, not the handler's owner
    if e[0] == 'var' and e[1] == 'gname' and e[2] == 7 and env and env.get('_usewith_item') is not None:
        return env['_usewith_item']                        # USEWITH: gname[7] is the item used
    if e[0] == 'var' and e[1] == 'gname' and e[2] in (6, 7):
        if env and (env.get(f'_reg{e[2]}') or '').startswith('Player'):      # the party member who set the handler off
            return None
        if ctx.owner is not None:
            return ctx.owner
        if env and '_reg_speaker_id' in env:
            return env['_reg_speaker_id']
        ref = C.GNAME_OBJECT.get(e[2])                     # script dialog started by actor/sensor: "DS<oid>"/"TN<oid>"
        if ref:
            m = re.fullmatch(r'"(?:DS|TN)(\d+)"', ref)
            if m:
                return int(m.group(1))
        if len(C.DIALOG_SPEAKERS) == 1:                    # talk dialog with a single speaker
            return C.DIALOG_SPEAKERS[0]
    if e[0] == 'field' and e[1][0] == 'special' and C.fpath(e) == C.F_ID:   # obj_special(0x20 + k).72
        return owner_id(('var', 'gname', e[1][1] - 0x20), ctx, env)
    return None


def click_next_var(point):
    """Set once the USE of placed object `point` made a creature that can be used too (ctx.click_next)."""
    return f'TF{point}'


POINT_OFF = 'TriggerActivation(Myself,0)'    # ends the point's script too: bafbuild.cut_to puts it off to the handler's end


def _made_at_point(point, oid, ctx):
    """Creature `oid` made on the spot of info point `point`, which runs this script. The point is switched off, unless
    the creature can be used (a berry bush picked once, the switch 3314): then it keeps the point's clicks, as GemRB
    takes a click on a creature only at its feet, not on its picture (bafbuild.click_next_blocks). An object placed twice
    on one spot (the tapestry 1924) has a point for each, and TF<point> turns both over to the creature. The object's
    picture stays in the map picture, unless it is one of doors.PICTURES: that one goes."""
    import doors
    done = POINT_OFF
    if any(h[0] for h in ctx.handlers.get(('U', oid), ())) and ctx.on_one_spot(ctx.region, point):
        ctx.click_next[point] = oid
        done = f'SetGlobal("{click_next_var(point)}","GLOBAL",1)'
    gone = [f'AmbientActivate("{doors.picture_name(point)}",0)'] \
        if ctx.game == 'ds2' and point in doors.PICTURES.get(ctx.region, ()) else []
    return [f'CreateCreatureImpassableAllowOverlap("{ctx.creature(oid)}",[-1.-1],0)'] + gone + [done]


def _idle_scenery(src, oid, env, ctx):
    """The pixel point of placed scenery `src`, whose own idle handler, run by the area script, makes creature `oid` of it
    (DS2 GPL 101@0x052e: the pedestal 3202 becomes 3220), or None. Such an object is an info point: no ActionOverride
    reaches it. One with a sight or attack trigger has a sensor actor "DS<id>" that does take it (Ptar, 445 -> 139)."""
    if C.GAME != 'ds2' or '_placed' not in env or src is None or env.get('_owner') != (src, False) or \
            env.get('_click_owner') is not None or env.get('_usewith_point') is not None or \
            ctx.placed_actor(src) or src in ctx.sensed or ctx.is_made(src) or not ctx.has_region(ctx.region):
        return None
    at = {(x, y) for x, y, _z, _fl, o in ctx.areas[ctx.region].region.etab if abs(o) == src}
    return areaproj.of(ctx.areas[ctx.region], ctx.scale).to_px(*at.pop()) if len(at) == 1 else None


def _made_of_idle(src, oid, spot, ctx):
    """Creature `oid` made at `spot` of scenery `src` by the idle handler of `src`, which goes with it. A click on the info
    point of `src` is then one on the creature (bafbuild.click_next_blocks)."""
    ctx.idle_next[src] = oid
    return [f'SetGlobal("{trig_var("N", src)}","GLOBAL",0)', f'CreateCreatureImpassableAllowOverlap("{ctx.creature(oid)}",[{spot[0]}.{spot[1]}],0)',
            f'SetGlobal("{click_next_var(src)}","GLOBAL",1)']


# DS2 scenery whose OBJEX.GFF RDFF holds items (the entries after its own) and that opens (base type 58, flag 8: a
# container) -> those items. bafbuild.contents_block lays them on a placed object at the first click on it. 5511: the
# skeleton 5510 becomes these bones (GPL 325@0x1a3a) with 5501, the second piece of the key to the coffer 5514. 5152: the
# body a dead mind flayer becomes too (actors.BODY_ITEMS). Not here: 3124 (type 50, no container: GPL 234@0x01be gives the
# scroll and the coins it tells of), and 2204 and 3254, which lie in the scratch region FF only.
CONTENTS = {1015: (902,), 2217: (648, 901), 2231: (906,), 3086: (31942, 813, 818, 823, 652), 3087: (31350, 603, 761, 700),
            3088: (902, 761, 31400), 3089: (1610, 1605, 1607, 609), 5152: (3139,), 5164: (5159, 5160, 5161, 5162),
            5511: (5501,)}


# The bodies DS2 makes where a creature died or falls (GPL 80@0x00bf, 123@0x0321, 126) are creatures in the port, whose click
# box (16 px left and right, 12 up and down) would cover the pile of the dead one's items: they lie 24 px behind it.
LAID_BODIES = (5152, 5158)


def _transform_contents(target, oid, env, chunk, ctx):
    """TRANSFORM of placed scenery into an object that holds items, from a dialog: no actor to replace, and the port's
    scenery has no pack, so the items lie where the object is -> actions, or None."""
    if C.GAME != 'ds2' or oid not in CONTENTS:
        return None
    from translate import fields
    laid = [fields.lay_on_scenery(item, 1, target, env, chunk, ctx) for item in CONTENTS[oid]]
    return [x for acts in laid for x in acts] if all(laid) else None


def clicked_at_var(src):
    """Where the copy of scenery `src` stands whose click started a dialog (a point, as SaveObjectLocation packs it)."""
    return f'TC_{src}'


# The handler of scenery placed several times whose CLONE stands at the clicked copy: (game, chunk, GETXY of "other") ->
# (the SET_OTHER(gname[7]) the handler starts with, the scenery). The four sarcophagi 1344 of region 43 are info points, so
# nothing is named "DS1344"; the first statement, still in the clicked point's script, notes where that point stands
CLICKED_CELLS = {('ds2', 16, 0x05ab): (0x0357, 1344)}


def notes_clicked(ins, env, chunk):
    """The scenery whose clicked copy `ins`, the first statement of its handler, notes (CLICKED_CELLS), or None."""
    return next((src for (game, ch, _), (at, src) in CLICKED_CELLS.items()
                 if (game, ch, at) == (C.GAME, chunk, ins.addr) and env.get('_click_owner') == src), None)


# REQUEST(49, gname[7], 7, 1) of a pedestal placed twice: the clicked one's bust is taken, and its handler (0x03f9) and its
# LOOK (0x07f3 reads the same note) have nothing more for the party. Notes are kept per object id, so its point goes off
EMPTIED = {('ds2', 101, 0x044f)}


def empties_clicked(i, chunk):
    """Does instruction `i` of `chunk` note on the clicked copy that it is empty now (EMPTIED)?"""
    return (C.GAME, chunk, i.addr) in EMPTIED and i.name == 'REQUEST'


# The niche 5140 of region 3A takes three stones; 5140 + 1, 2 and 4 for each (GPL 91@0x0a4b-0x0a65) is its picture then.
# The script on its point (bafbuild.niche_blocks) shows the picture whose id this global holds
NICHE, NICHE_POINT = 'DSNICHE', 5140


def opens_clicked(i):
    """DS2 GPL 325@0x088c: the clicked chest 5508, "other" since 325@0x0716, becomes the open one 2210."""
    return C.GAME == 'ds2' and i.name == 'REQUEST' and len(i.args) > 2 and i.args[0] == ('num', 9) and \
        _unwrap(i.args[1])[:3] == ('var', 'gname', C.REG_OTHER1) and _object_id(i.args[2]) == 2210


# TELEPORT(gname[7], 255, ..) of clicked scenery placed several times: the emptied pile of the Sultan's treasure goes. No
# actor has its name, so the info point of the copy whose count is loaded goes off (bafbuild.own_count_blocks)
PILE_GONE = {('ds2', 63, 0x06ba): range(3231, 3236)}


def clicked_gone_var(src):
    """1: a dialog made something else of that copy."""
    return f'TG_{src}'


def becomes_creature(oid, ctx):
    """Is `oid`, into which a script TRANSFORMs an object, a creature that scripts make? Not a thing that items are
    used on: the door 2974 behind the tapestry keeps the tapestry's info point (GPL 146@0x04f0)."""
    return ctx.game == 'ds2' and ctx.is_made(oid) and (oid in C.MINDS or not ctx.handlers.get(('W', oid)))


def item_swap(src, ctx):
    """The item that a TRANSFORM makes of the carried item `src`, or None. `src` has a PICKUP handler and the
    handler's chunk transforms it by name (DS1 GPL 122@0x000a: the temple item 1309 becomes 30107, which tells the
    way out). It lies on the ground or in a pack and is never an actor, so no ActionOverride reaches it: the
    TRANSFORM only sets swap_var, and the region that hosts the pickup swaps it in the pack of whoever has it, or
    picks it up later (bafbuild.pickup_detectors)."""
    if C.item_res(src) is None:
        return None
    for ch in dict.fromkeys(h[0] for h in ctx.handlers.get(('P', src), ()) if h[0] in ctx.g.types.get('GPL ', {})):
        for i in ctx.chunk(ch).ins:
            if i.name == 'REQUEST' and len(i.args) > 2 and i.args[0] == ('num', 9) and i.args[1] == ('name', src):
                new = _static_object_id(i.args[2], {}, ch)
                if new is not None and C.item_res(new):
                    return new
    return None


def swap_var(oid):
    return f'DSTF{oid}'


def point_turns(src, ch, ctx):
    """The objects that chunk `ch` makes of the used object src by TRANSFORM(gname[12], ..), in a case for src: DS2's
    ore vein 1929 becomes 1928 (GPL 80@0x1490). A placed vein is an info point, which no ActionOverride reaches, and
    the mining page is a dialog: it sets turn_var, and the point next to Player1 makes the new object on its spot and
    takes no more clicks (bafbuild.point_turn_blocks)."""
    out, case = [], None
    for i in ctx.chunk(ch).ins:
        if i.name in ('IFCOMPARE', 'CMPEND'):
            case = i.args[0] if i.name == 'IFCOMPARE' else None
        elif i.name == 'REQUEST' and case == ('name', src) and i.args[0] == ('num', 9) and \
                _unwrap(i.args[1])[:3] == ('var', 'gname', C.REG_OTHER1):
            new = _static_object_id(i.args[2], {}, ch)
            if new is not None:
                out.append(new)
    return out


def taken_var(oid):
    return f'GONE{oid}'


def turn_var(oid):
    return f'DSPT{oid}'


def _fetch(ins, env, chunk, ctx):
    """FETCH(item, who): he walks to the item and takes it. Known for an item the same script lays on a fixed cell (DS2
    GPL 149@0x02ea: the purse 900, for the thief 60). It lies in a pile there, so he walks to the cell and picks it up.
    -> actions, or None."""
    item, who = _static_object_id(ins.args[0], env, chunk), _obj_ref(ins.args[1], env, chunk, ctx)
    oid = _order_oid(ins.args[1], env, chunk, ctx)
    if item is None or not who or not isinstance(oid, int) or oid <= 0 or not ctx.has_region(ctx.region):
        return None
    if not C.item_res(item):
        return _fetch_placed(ins, item, who, env, chunk, ctx)
    spots = {(C.static(a[2], env, chunk), C.static(a[3], env, chunk)) for a in _clones(ctx.chunk(chunk).ins)
             if a[0] == ('name', item)}
    spot = next(iter(spots)) if len(spots) == 1 else (None, None)
    if not all(isinstance(v, int) for v in spot):
        return _fetch_placed(ins, item, who, env, chunk, ctx)
    _, px, py = ctx.point(ctx.region, *spot)
    # the walk may end beside the spot, and PickUpItem looks only at the pile of the taker's own 16x12 px square.
    # NoInterrupt: a hostile taker's combat script would clear the errand (DS2's thief 60, GPL 149);
    # SetInterrupt(FALSE) before a MoveToPoint does not hold, the walk clears the flag
    walk = f'MoveToPointNoInterrupt([{px}.{py}])'
    take = [f'JumpToPoint([{px}.{py}])', f'PickUpItem("{C.item_res(item)}")']
    order = _order(ins.args[1], 'FETCH', env, chunk, ctx)
    if getattr(ctx, 'in_dialog', False):        # his own script walks after the talk, as for GOXY
        return order + [f'SetGlobal("{C.walk_var(oid)}","GLOBAL",{ctx.dialog_walk(oid, px, (py, '\n    '.join(take)))})']
    return order + [a for x in [walk, *take] for a in _who_actions(who, x)]


def _fetch_placed(ins, item, who, env, chunk, ctx):
    """... of an object the region places once (DS2 GPL 89@0x0eaa the cook 254's dish 5165, GPL 87@0x17cf the mind
    flayer 534's parts, GPL 187@0x19d1 the Fire Ruby for 209): he walks to it. He takes it when it lies in a pile there; a
    picture of the map stays where it is."""
    if getattr(ctx, 'in_dialog', False):
        return None
    a = ctx.areas.get(ctx.region)
    spots = [(x // C.CELL_PX, y // C.CELL_PX) for x, y, _z, _fl, o in a.region.etab if abs(o) == item] \
        if hasattr(a, 'region') else []
    if len(spots) != 1:
        return None
    _, px, py = ctx.point(ctx.region, *spots[0])
    acts = [f'MoveToPoint([{px}.{py}])'] + ([f'PickUpItem("{C.item_res(item)}")'] if C.item_res(item) else [])
    return _order(ins.args[1], 'FETCH', env, chunk, ctx) + [a for x in acts for a in _who_actions(who, x)]


def _clones(x):
    """The arguments of every CLONE in instructions or expressions `x`."""
    if hasattr(x, 'name') and hasattr(x, 'args'):
        if x.name == 'CLONE' and len(x.args) > 3:
            yield x.args
        yield from _clones(x.args)
    elif isinstance(x, (list, tuple)):
        for e in x:
            yield from _clones(e)


def _transform_clicked(src, oid, env, ctx):
    """TRANSFORM of an object that is no actor (an info point over its sprite) into object `oid`: DS2 GPL
    146@0x04f0, the tapestry 2973 pulled back becomes door 2974, which then gets its USEWITH and LOOK
    triggers. No actor to replace: the old object's click triggers go off, and `oid`'s click handlers share
    the old object's info point (bafbuild: ctx.click_host) at the same place."""
    if becomes_creature(oid, ctx):
        # the ghost of a robbed grave (GPL 324@0x0336): made at the copy whose click started this dialog, which then
        # takes no more clicks (bafbuild.clicked_copy_block). The region's other graves stay as they are
        from translate import runtime
        ctx.creature(oid)
        C.set_register(env, C.REG_OTHER, f'"{C.obj_script_name(oid)}"', oid)
        return runtime.stand(oid, clicked_at_var(src), ctx) + [f'SetGlobal("{clicked_gone_var(src)}","GLOBAL",1)']
    if not hasattr(ctx, 'click_host'):
        ctx.click_host = {}
    ctx.click_host[oid] = src
    return [f'SetGlobal("{trig_var(x, src)}","GLOBAL",0)' for x in 'UK']


@functools.lru_cache(maxsize=None)
def _clicked_by(g, chunk, off):
    """The objects whose USE trigger runs the handler (chunk, off): their click opens its dialog."""
    out = set()
    for tag in ('GPL ', 'MAS '):
        for num in g.types.get(tag, {}):
            for i in gplir.Chunk(g, tag, num).ins:
                if i.name == 'CREATE_USE_TRIGGER' and i.args[:2] == [('num', off), ('num', chunk)] and i.args[2][0] == 'name':
                    out.add(abs(i.args[2][1]))
    return tuple(sorted(out))


SELF_STOP = {'CLEAR_LOS', 'FIGHT', 'WAIT'}          # what an in-sight handler does that only starts the fight


def _party_register(ins, env, chunk, ctx, off, ch):
    """Is this a registration on the party member who set the handler off (gname[6]/[7] of a move box or an item
    USE) that never does anything? DSUN.EXE skips objects 0-3, the party, in creature_noorders (1A0A:18AF `cmp
    cx, 4; jl`), and a not-in-sight handler (1A0A:1914) needs the active member to lose sight of himself. An
    in-sight one does run for him, at once: nothing only if all it does is CLEAR_LOS, FIGHT and WAIT (GPL
    74@0x0059), as FIGHT is no action here."""
    who = _unwrap(ins.args[ENTITY[ins.name][1]])
    if who[:2] != ('var', 'gname') or who[2] not in (6, 7) or C.obj_ref(who, env, chunk) not in (
            ('Player1',) if C.GAME == 'ds1' else ('Player1', 'LastTrigger')):       # DS2: a move box (GPL 211@0x02d3)
        return False
    if ins.name in ('CREATE_NOORDERS_TRIGGER', 'CREATE_NOTINLOS_TRIGGER') or ch == 0:
        return True
    if ins.name != 'CREATE_INLOS_TRIGGER' or not isinstance(off, int) or ch not in ctx.g.types.get('GPL ', {}):
        return False
    code = ctx.chunk(ch)
    for i in code.ins[code.index(off):] if code.index(off) is not None else ():
        if i.name in ('END_FUNCTION', 'EXIT_GPL'):
            return True
        if i.name not in SELF_STOP:
            break
    return False


TAUNTS = 'DSTAUNT'              # GPL 5@0x001f has run: the arena's announcer comments on the party (arena_taunts)
TAUNT_REGION = 0x2A
TAUNT_LINES = ((0x0494, 0x04d5), (0x04ef, 0x051f, 0x055a), (0x0573,))      # GPL 3, the cases of RAND(2)


def arena_taunts(ctx):
    """Blocks of the arena's area script for GPL 3@0x042c, the attack handler GPL 5@0x001f puts on each party member.
    It speaks when the member hit is down (field 73 > 2), every other time (RAND(1)): one of three lines. Its other
    lines are for a blow of the active member (0x0595), which never hits the party. DS runs it at the hit, on the
    member; a party member runs no DS script here, so the area looks for one who is down, once until he is up again."""
    code = ctx.chunk(3)
    lines = [''.join(code.ins[code.at[a]].args[1][1] for a in at).strip() for at in TAUNT_LINES]
    out = ''
    for p in C.PARTY_SLOTS:
        v = f'{TAUNTS}{p}'
        down = f'StateCheck(Player{p},{C.STATE_DEAD})'
        said = ''.join(f'  RESPONSE #1\n    SetGlobal("{v}","GLOBAL",1)\n    PlaySound("D1S036")\n'
                       f'    DisplayStringNoName(Myself,{ctx.string_ref(t)})\n    Continue()\n' for t in lines)
        out += (f'\n// GPL 3@0x042c, attack handler of party member {p} (GPL 5@0x001f): the announcer\n'
                f'IF\n  Global("{TAUNTS}","GLOBAL",1)\n  Global("{v}","GLOBAL",0)\n  {down}\n'
                f'THEN\n{said}  RESPONSE #3\n    SetGlobal("{v}","GLOBAL",1)\n    Continue()\nEND\n\n'
                f'IF\n  Global("{v}","GLOBAL",1)\n  !{down}\n'
                f'THEN\n  RESPONSE #100\n    SetGlobal("{v}","GLOBAL",0)\n    Continue()\nEND\n')
    return out


def _register(ins, env, chunk, ctx):
    letter, io, ioff, ich, irng = ENTITY[ins.name]
    if C.GAME == 'ds2' and (chunk, ins.addr) in SAME_USEWITH:
        return [], None
    if (C.GAME, chunk, ins.addr) == ('ds1', 5, 0x001f):     # on each party member in the arena: arena_taunts
        return [f'SetGlobal("{TAUNTS}","GLOBAL",1)'], None
    if _party_register(ins, env, chunk, ctx, C.static(ins.args[ioff], env, chunk), C.static(ins.args[ich], env, chunk)):
        return [], None
    own = _own_copy(ins, letter, env, chunk, ctx, C.static(ins.args[ioff], env, chunk), C.static(ins.args[ich], env, chunk))
    if own is not None:
        return own, None
    oid = owner_id(ins.args[io], ctx, env)
    if oid is None and _unwrap(ins.args[io]) == ('var', 'gname', 6) and env.get('_owner') \
            and not env.get('_reg6') and env.get('_regid6') is None:
        oid = env['_owner'][0]                             # a dialog of an area-hosted handler (start_dialog)
    if oid is None:                                        # NUMTONAME(lnum[15]) of a known pick (GPL 45@0x0c10)
        oid = _static_object_id(ins.args[io], env, chunk)
    if letter == 'W':                                      # the target holds the trigger, the item is its key
        other = owner_id(ins.args[1], ctx, env)
        if oid is not None and other is not None:
            oid, other = C.usewith_pair(oid, other)
    off, ch = C.static(ins.args[ioff], env, chunk), C.static(ins.args[ich], env, chunk)
    rng = C.static(ins.args[irng], env, chunk) if irng is not None else None
    if oid is None or not isinstance(off, int) or not isinstance(ch, int) or (irng is not None and not isinstance(rng, int)):
        return [], f'{ins.name} with a computed object/handler'
    if ch == 0:                                            # GPL file 0 = no script: the trigger is cleared
        if (C.GAME, chunk, ins.addr, letter, oid) == ('ds1', 193, 0x0604, 'N', 53):
            # GPL 203's converts still dispatch through TN147 after the id stamp.
            return ['SetGlobal("TN53","GLOBAL",0)', 'SetGlobal("DSSTOP53","GLOBAL",1)'], None
        return [f'SetGlobal("{trig_var(letter, oid)}","GLOBAL",0)'], None
    if ch not in ctx.g.types.get('GPL ', {}):
        return [], f'{ins.name}: GPL file {ch} does not exist'
    if letter == 'W':
        rng = other if other is not None else -1          # the item/object used: part of the handler key
        # gname[7] in the handler is the registration's first object: the item in DS2 GPL 124 (statues) and
        # DS1 GPL 83 (gem sockets), the creature in DS1 GPL 143 (88's allegiance). bafbuild reads this.
        if not hasattr(ctx, 'usewith_first'):
            ctx.usewith_first = {}
        ctx.usewith_first[(oid, ch, off, rng)] = owner_id(ins.args[io], ctx, env)
    if letter == 'P' and C.GAME == 'ds2' and C.item_res(oid) is None:
        letter = 'U'        # no item (the cart's tapestry 2984, the egg 1703): a click takes it, and the handler gives one
    k = ctx.entity_handler(letter, oid, ch, off, rng, ins.name)
    if (C.GAME, chunk, ins.addr, letter, oid) == ('ds1', 203, 0x01d5, 'N', 147):
        return ['SetGlobal("DSSTOP53","GLOBAL",0)', f'SetGlobal("TN147","GLOBAL",{k})'], None
    if letter == 'W':                                      # one bit per registration: they all stay live
        if k > USEWITH_BITS:
            return [], f'{ins.name}: object {oid} has more than {USEWITH_BITS} USEWITH handlers'
        return [f'BitGlobal("{trig_var(letter, oid)}","GLOBAL",{usewith_bit(k)},{C.BIT_MODES["|"]})'], None
    return [f'SetGlobal("{trig_var(letter, oid)}","GLOBAL",{k})'], None


def _cell_offset(e, var):
    """`var` -> 0, `var + n` / `var - n` (n constant) -> +-n, else None."""
    e = _unwrap(e)
    if e == var:
        return 0
    if e[0] == 'bin' and len(e[1]) == 3 and _unwrap(e[1][0]) == var and e[1][1] in ('+', '-'):
        n = _unwrap(e[1][2])
        if n[0] == 'num':
            return n[1] if e[1][1] == '+' else -n[1]
    return None


def _getxy(env):
    return env.get('getxy') or env.get('_reg_getxy')


def cell_var(val, env):
    """`v = gname[1|2] +- n` (GPL 1@0x1057 `lnum[1] = gname[2] + 2`): (axis, n, the GETXY object) for
    `_axis_offset` to read back, or None."""
    tgt = _getxy(env)
    for k in (0, 1):
        d = _cell_offset(val, CELL[k])
        if tgt and d is not None:
            return k, d, tgt
    return None


def _axis_offset(e, k, env, chunk):
    """Offset of `e` from the GETXY cell on axis k: `gname[1+k] +- n`, or a variable `cell_var` recorded."""
    d = _cell_offset(e, CELL[k])
    u = _unwrap(e)
    if d is None and u[0] == 'var':
        c = env.get('_cellvar', {}).get(C.var_key(u, chunk))
        if c and c[0] == k and c[2] == _getxy(env):
            d = c[1]
    return d


def _at_player(x, y, env, chunk):
    """The player whose own cell (x, y) is (GETXY of them, or the event cell), else None."""
    if _axis_offset(x, 0, env, chunk) == 0 and _axis_offset(y, 1, env, chunk) == 0 and not env.get(C.CELL_OF):
        who = _getxy(env) or 'Player1'
        return who if who in ('Player1', 'LastTalkedToBy') else None
    return None


def new_copy_cell(ins, chunk, ctx):
    """`CLONE(obj, 1, x, y, ..); GETXY(gname[8]); <ins>` with a constant cell: gname[1]/[2] at `ins` are (x, y) (DS2
    GPL 220@0x0cfc blocks the cell of each rock of its cave-in). Else None."""
    if chunk >= 1000:                       # a master script (bafbuild.InitBuilder.cid)
        return None
    ch = ctx.chunk(chunk)
    k = ch.index(ins.addr)
    if k is None or k < 2:
        return None
    clone, getxy = ch.ins[k - 2:k]
    if clone.name != 'CLONE' or getxy.name != 'GETXY' or \
            C.unwrap(getxy.args[0])[:3] != ('var', 'gname', C.REG_OTHER) or C.static(clone.args[1], {}, chunk) != 1:
        return None
    at = tuple(C.static(a, {}, chunk) for a in clone.args[2:4])
    return at if all(type(v) is int for v in at) else None


def _create_at(cre, x, y, env, chunk, ctx):
    """Actions creating CRE `cre` at cell (x, y): the cell of the last GETXY object (or Player1 for the event
    cell when gname[1]/[2] is used directly), or a constant cell."""
    dx, dy = _axis_offset(x, 0, env, chunk), _axis_offset(y, 1, env, chunk)
    if dx is not None and dy is not None:
        tgt = _getxy(env) or 'Player1'
        if dx == 0 and dy == 0 and tgt == 'Myself' and env.get('_transformed_self'):
            # the cell of the running object, which a TRANSFORM just replaced: it goes away at the end of the
            # response, so the creature takes its exact place ([-1.-1] = the sender's feet, no adjusting).
            # Adjusted outward instead, it can land on the party member who talked (freed prisoner 319 on
            # the PC: a click then selects the PC).
            return [f'CreateCreatureImpassableAllowOverlap("{cre}",[-1.-1],0)'], None
        if env.get(C.CELL_OF) == 7 and env.get('_click_host') is not None:
            from translate import runtime
            acts = runtime.create(cre, x, y, env, chunk, ctx)
            if acts is not None:
                return acts, None
        # GETXY / event cell + constant cells (trap rings, ambushes): one DS cell is 16 original px
        ox, oy = cell_offset(ctx, dx, dy)
        if C.GAME == 'ds2' and cre in map(C.cre_name, LAID_BODIES) and not ox and not oy:
            oy = -24
        # a cell nobody can read (GETXY) still gets its creature, beside the player who set the script off, and a TODO: DS2 GPL
        # 16@0x05ae, the occupant of the sarcophagus just used
        return [f'CreateCreatureObjectOffset("{cre}",{tgt},[{ox}.{oy}])'], \
            'placed by the player, not at the cell of a computed object' if env.get(C.CELL_OF) else None
    tx, ty = C.static(x, env, chunk), C.static(y, env, chunk)
    if not isinstance(tx, int):
        rb = C.rand_bounds(x, env, chunk)
        if rb:
            tx = (rb[0] + rb[1]) // 2
    if not isinstance(ty, int):
        rb = C.rand_bounds(y, env, chunk)
        if rb:
            ty = (rb[0] + rb[1]) // 2
    if isinstance(tx, int) and isinstance(ty, int) and ctx.has_region(ctx.region):
        _, px, py = ctx.point(ctx.region, tx, ty)
        return [f'CreateCreature("{cre}",[{px}.{py}],0)'], None
    from translate import runtime
    acts = runtime.create(cre, x, y, env, chunk, ctx)
    return (acts, None) if acts is not None else ([], 'creature placed at a computed cell')


def changed_in_place(env, key):
    """`v += n`: v is no longer the result of a call or a copy (core.call_var_set, copy_set), and its copies keep
    the old value."""
    C.forget_copies(env, key)
    env.pop(f'_callv{key}', None)
    if f'_copyu{key}' in env and env.get(key) is C.OPAQUE:
        env[key] = env[f'_copyu{key}']
    if env.pop(f'_srch{key}', None) is not None:
        env[key] = C.OPAQUE


def _inc(ins, env, chunk, delta, ctx=None):
    v = ins.args[0]
    _cell_shift(env, v, chunk, delta)
    if v[0] == 'var':
        changed_in_place(env, C.var_key(v, chunk))
        name = C.var_name(v[1], v[2], chunk)
        if name:
            key = C.var_key(v, chunk)
            C.forget(env, key)
            if isinstance(env.get(key), int):
                env[key] += delta
            C.forget_bits(env, key)      # a carry may change any of the bits known (core.bit_set_actions)
            return [f'IncrementGlobal("{name}","GLOBAL",{delta})'], None
    f86 = C.field86_var(v, env)
    if f86 is not None:
        name, key, init_c = f86
        if isinstance(env.get(key), int) and not isinstance(env.get(key), bool):
            env[key] += delta
        else:
            env[key] = C.STALE
        step = -delta if init_c > 0 else delta
        return [f'IncrementGlobal("{name}","GLOBAL",{step})'], None
    if v[0] == 'field':
        from translate import fields
        acts = fields.write(v, ('bin', (v, '+', ('num', delta))), env, chunk, ctx,
                            C.STALE if '_door' in env else C.OPAQUE)
        if acts is not None:
            return acts, None
    return [], 'increment target not a variable'


def _cell_shift(env, v, chunk, d):
    """`v += d` on a variable `cell_var` recorded: move its cell by d (DS1 GPL 109@0x00bb `lnum[0] += 6`
    after `lnum[0] = gname[1]`), or forget it when d is not known here (None). A cell moves once: a second
    shift forgets it, else a loop stepping the variable (`lnum += 1` each pass) makes a new env state per
    pass and the walk never meets a memo hit (a DS2 dialog build ran out of memory, getxy seeded in dialogs)."""
    cv = env.get('_cellvar')
    key = C.var_key(v, chunk) if cv and v[0] == 'var' else None
    if key in (cv or {}):
        cv = {k: c for k, c in cv.items() if k != key}      # a new dict: env is copied per path
        if isinstance(d, int) and not isinstance(d, bool) and len(env['_cellvar'][key]) == 3:
            k, off, tgt = env['_cellvar'][key]
            cv[key] = (k, off + d, tgt, 'moved')
        env['_cellvar'] = cv


def _computed_step(ins, op, env, chunk, ctx):
    """`v op= amt` computed by Python in the game (runtime.step), from what is known before the step."""
    from translate import runtime
    v, amt = ins.args
    if ctx is None or v[0] != 'var' or op in ('+', '-') and isinstance(C.static(amt, env, chunk), int):
        return None
    got = runtime.step(v, op, amt, env, chunk, ctx)
    return got[0] if got else None


def _computed_done(v, env, chunk):
    """`v` now holds a computed value: later tests wait for its global (scripts) or read it on the next page."""
    key = C.var_key(v, chunk)
    C.forget_bits(env, key); C.forget(env, key); C.forget_copies(env, key)
    env.pop(key, None); env.pop(f'_cases{key}', None); env.pop(f'_sum{key}', None)
    if '_door' in env:
        env[key] = C.STALE


def _addsub(ins, env, chunk, sign, ctx=None):
    v, amt = ins.args
    computed = _computed_step(ins, '+' if sign == 1 else '-', env, chunk, ctx)
    before = dict(env)                                # what was known of v (arith.step)
    m = C.unwrap(amt)
    if v[0] == 'field' and sign == -1 and m[0] == 'bin' and len(m[1]) == 3 and m[1][1] == '&' and m[1][0] == v:
        # `obj.25 -= (obj.25 & 3)` (DS2 GPL 37@0x0d37): bits 0 and 1 off
        acts = C.scratch_set_actions(v, ('bin', (v, '&~', m[1][2])), env, chunk,
                                     C.STALE if '_door' in env else C.OPAQUE)
        if acts is not None:
            return acts, None
    if v[0] == 'var' and sign == 1:                   # `lnum[3] += (32 * gflag[96]) + ..` (GPL 102@0x092f)
        acts = C.flag_sum_actions(v, amt, env, chunk, C.STALE if '_door' in env else C.OPAQUE, add=True)
        if acts is not None:
            return acts, None
    if v[0] == 'var':
        C.forget_bits(env, C.var_key(v, chunk))
        if not isinstance(C.static(amt, env, chunk), int):
            env.pop(f'_sum{C.var_key(v, chunk)}', None)
        vk = C.var_key(v, chunk)
        rolled = C.copy_plus_roll(env, vk, amt, chunk) if sign == 1 else None
        was = env.get(f'_copyu{vk}')
        changed_in_place(env, vk)
        by = C.static(amt, env, chunk)
        roll = C.shifted_roll(env, vk, sign * by if isinstance(by, int) else None)
        C.forget(env, vk)              # nor the RAND roll (core.rand_global_set) or a masked copy (note_mask)
        if roll is not None:
            env[f'_randx{vk}'] = roll  # ... but a saving throw's keeps its bonus
        if (env.get(f'_cases{vk}') or ())[:1] == ('flagsum',):
            env.pop(f'_cases{vk}')     # nor the sum of flags (core.flag_sum_set)
    a = C.static(amt, env, chunk)
    _cell_shift(env, v, chunk, sign * a if isinstance(a, int) else None)
    acts = C.clock_add(v, amt, sign, env, chunk, getattr(ctx, 'clock', None))
    if acts is not None:
        return acts, None
    a = C.static(amt, env, chunk)
    if v[0] == 'var' and isinstance(a, int):
        name = C.var_name(v[1], v[2], chunk)
        if name:
            key = C.var_key(v, chunk)
            if isinstance(env.get(key), int):
                env[key] += sign * a
            elif isinstance(env.get(key), tuple) and env[key][:1] == ('bits',):
                env[key] = C.OPAQUE           # a carry may change any of the bits known (core.bit_set_actions)
            if env.get(key) is C.OPAQUE and arith.held(v, before, chunk) and f'_randx{key}' not in env:
                env[f'_sum{key}'] = True      # still the number in its global (GPL 68@0x0a58: flags known on this path)
            return [f'IncrementGlobal("{name}","GLOBAL",{sign * a})'], None
    if v[0] == 'var' and sign == 1:
        rl = C.rand_linear(amt, env, chunk)
        name = C.var_name(v[1], v[2], chunk) if rl else None
        if rl and name and rl[1] >= 0:
            n, base = rl
            env[C.var_key(v, chunk)] = C.OPAQUE
            if arith.held(v, before, chunk):
                env[f'_sum{C.var_key(v, chunk)}'] = True
            if rolled:
                env[f'_callv{vk}'], env[f'_copyu{vk}'] = rolled, was
            return [f'SetGlobalRandom("DSRND","GLOBAL",{base},{base + n - 1})', f'AddGlobals("{name}","DSRND")'], None
    u = C.unwrap(amt)
    if v[0] == 'var' and u[0] == 'var' and u[1] != 'gname' and sign == -1 and \
            (env.get(f'_cases{C.var_key(u, chunk)}') or ())[:1] == ('cull',):
        cur = env.get(C.var_key(v, chunk))
        if isinstance(cur, int) and not isinstance(cur, bool) and cur < COUNT_CAP_MIN:
            # `gnum[85|95] -= gnum[62]` after a cull (cull_routine): the creature count the port keeps (COUNT_CREATURES
            # plus its own spawns) is below every cap already, and fewer creatures keep it there: left as it is
            return [], None
    if v[0] == 'var' and u[0] == 'var' and u[1] != 'gname' and tuple(u[:3]) != tuple(v[:3]):
        # v +/-= w, both variables, w not known here (GPL 200@0x0ae4 `gnum[95] -= gnum[62]`, GPL 157@0x0c0f
        # `lnum[0] += gnum[62]`): AddGlobals (BG2 action.ids 255) / GlobalSubGlobal (IWD2's, merged scopes)
        name, src = C.var_name(v[1], v[2], chunk), C.var_name(u[1], u[2], chunk)
        if name and src:
            key = C.var_key(v, chunk)
            cur, w = env.get(key), env.get(C.var_key(u, chunk))
            # The IE global holds the sum only when both globals were written: a value known here may
            # never have been stored (GPL 157@0x0c00 `lnum[0] = 0` then `lnum[0] += gnum[60]`), so store
            # it first. A target or source the translation never wrote (GPL 157@0x0be3 `gnum[62] = SEARCH(..)`,
            # OPAQUE) would make the global sum wrong: not expressible, as before (dialog_self_move).
            unwritten = lambda x: x is C.OPAQUE or x is C.STALE or (isinstance(x, tuple) and x[:1] == ('bits',))
            if not unwritten(cur) and not unwritten(w):
                pre = [f'SetGlobal("{name}","GLOBAL",{cur})'] if isinstance(cur, int) and not isinstance(cur, bool) else []
                env.pop(key, None)                    # a runtime value: later tests read the global
                env.pop(f'_cases{key}', None)
                if sign == 1:
                    return pre + [f'AddGlobals("{name}","{src}")'], None
                return pre + [f'GlobalSubGlobal("{name}","GLOBAL","{src}","GLOBAL")'], None
    acts = arith.step(ins, before, chunk, ctx)
    if acts is not None:                              # `gnum[31] -= RAND(9)`, `lnum[0] += u + 2 * w`
        env.clear(); env.update(before)
        return acts, None
    if computed is not None:
        _computed_done(v, env, chunk)
        return computed, None
    return [], 'arithmetic assignment not expressible'


# GPL 229's order: gnum[113] = lnum[1] * 24 (hours) and gnum[112] = lnum[0] (which potion). After the batch
# question both locals are runtime values; without the copies the player pays and gets no potions. Only these
# audited sites (copies in general: core.copy_set, tried after these).
# GPL 46 (the giant Ptar sells Magnolia): his price gnum[48] becomes the xp award gnum[3], and the offer lnum[3] the
# price. GPL 98's scale: lnum[1] = what lies on one side (gnum[20], gnum[14]).
RUNTIME_COPIES = {(229, 0x1454): 24, (229, 0x145c): 1, (46, 0x0e02): 1, (46, 0x1a3d): 1,
                  (98, 0x07c2): 1, (98, 0x07eb): 1,
                  # GPL 170, DS172: lnum[0] (the relics still to find) kept in lnum[4] while 0x1b6d names one of them
                  (170, 0x1998): 1, (170, 0x19a0): 1, (170, 0x1ad3): 1, (170, 0x1adb): 1}
# Of these, the copies tested before their source changes again: the test reads the source instead (`_callv`,
# core.call_var_formula), as the copy itself runs too late for a trigger of the same page.
RUNTIME_ALIASES = {(46, 0x0e02), (98, 0x07c2), (98, 0x07eb)}


def runtime_copy(ins, env, chunk):
    """Actions for `v = u * k` of RUNTIME_COPIES, u's global holding its value; None: not such a step."""
    k = RUNTIME_COPIES.get((chunk, ins.addr))
    if k is None or chunk == 170 and C.GAME != 'ds2':
        return None
    v, u = ins.args[0], C.unwrap(ins.args[1])
    if k > 1:
        if u[0] != 'bin' or len(u[1]) != 3 or u[1][1] != '*' or C.unwrap(u[1][2]) != ('num', k):
            return None
        u = C.unwrap(u[1][0])
    if v[0] != 'var' or u[0] != 'var':
        return None
    w = env.get(C.var_key(u, chunk))
    if w is C.OPAQUE or w is C.STALE:                # its global may never have been written
        return None
    name, src = C.var_name(v[1], v[2], chunk), C.var_name(u[1], u[2], chunk)
    acts = [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{src}")']
    for bit in bin(k)[3:]:                           # times k by doubling: 24 takes five AddGlobals, not 24
        acts.append(f'AddGlobals("{name}","{name}")')
        if bit == '1':
            acts.append(f'AddGlobals("{name}","{src}")')
    key = C.var_key(v, chunk)
    C.forget(env, key)
    for x in (key, f'_cases{key}', f'_copyu{key}'):
        env.pop(x, None)                             # later tests read the global
    if (chunk, ins.addr) in RUNTIME_ALIASES:
        env[key], env[f'_callv{key}'] = C.OPAQUE, u  # ... or, here, its source
    return acts


# GPL 170 (DS172, the relic quest) splits gnum[92] into the relics still to find (lnum[0], bits 1/2/4) and, per relic,
# its bits "found" and "reported" (lnum[1..3]). The first page after that tests them, and a BitGlobal on the way there
# would run too late and make every flag set beside it unknown in the menu. So they are kept apart from
# gnum[92] (tests: core.mask_var_formula):
# - lnum[0] holds the bits it has lost since (0x1b6d names a relic, then clears its bit): 0 at the start.
# - lnum[1..3] are never stored. The menu offers "I found ..." for found and not reported (lnum[1] == 8), sets
#   lnum[1] = 512 for a reported one, and 0x02c7 adds that to gnum[92]. Nothing else reads the reported bits, so here
#   the found bit alone says "to report": reporting clears it, at once (actions at 0x02c7, on the way out, would keep
#   every flag's values apart on the pages after the menu: over MAX_STATES).
# - MAS 51@0x020e/0x0248/0x0281 sets the found bit again on every arrival in the region. So a report also sets
#   RELIC_<bit> to the bit, and the init takes that off again. A test of both in the menu tripled S170503F.
MASK_COPY = {(170, 0x005f)}
MASK_CLEAR = {(170, 0x1b80), (170, 0x1b9e), (170, 0x1bae)}
MASK_VAR_SETS = {(170, 0x00fe), (170, 0x0106), (170, 0x010e)}
MASK_REPORT = {(170, 0x09d4), (170, 0x09dd), (170, 0x09e6)}
MASK_SAVED = {(170, 0x02c7)}
MASK_FOUND = {(1051, 0x020e): 8, (1051, 0x0248): 16, (1051, 0x0281): 32}      # bafbuild.cid: 1000 + the MAS id


def mask_step(ins, env, chunk):
    """Actions for a step of DS2 GPL 170's relic masks (above), else None."""
    at = (chunk, ins.addr)
    if C.GAME == 'ds2' and at in MASK_FOUND:         # only in the area script; the bit is set just before the minus
        acts = C.bit_set_actions(*ins.args, env, chunk, C.STALE)
        src = C.var_name(*ins.args[0][1:3], chunk)
        return acts + [f'GlobalSubGlobal("{src}","GLOBAL","RELIC_{MASK_FOUND[at]}","GLOBAL")']
    if C.GAME != 'ds2' or at not in MASK_COPY | MASK_CLEAR | MASK_VAR_SETS | MASK_REPORT | MASK_SAVED:
        return None
    if at in MASK_SAVED:
        return []
    v = ins.args[0]
    key, name = C.var_key(v, chunk), C.var_name(v[1], v[2], chunk)
    if at in MASK_CLEAR:                             # v = v &~ k: k joins the lost bits
        k = C.unwrap(ins.args[1])[1][2]
        if isinstance(env.get(key), int):
            env[key] |= C.static(k, env, chunk)
            return [f'SetGlobal("{name}","GLOBAL",{env[key]})']
        return C.bit_set_actions(v, ('bin', (v, '|', k)), env, chunk, C.OPAQUE)
    if at in MASK_COPY:
        env[key] = 0
        return [f'SetGlobal("{name}","GLOBAL",0)']
    env.pop(key, None)
    if at in MASK_VAR_SETS:
        return []
    u, found = C.MASK_VARS[chunk, v[1], v[2]]
    return (C.bit_set_actions(u, ('bin', (u, '&~', ('num', found))), env, chunk, C.OPAQUE)
            + [f'SetGlobal("RELIC_{found}","GLOBAL",{found})'])


# GPL 98@0x0648, the finished potion: `gnum[3] = 15000 - (1000 * gnum[25])` xp, gnum[25] = the failures, capped at 5
# just before (0x0642) and tested for 0 at 0x05cc. One alternative per value keeps the award and the text that names
# it exact: (chunk, address) -> (the variable, its values).
# GPL 159, Notaku's price for a component after haggling: `lbignum[0] = (lbignum[0] / gnum[101]) + lbignum[0]`,
# gnum[101] = 2 where he agreed to half as much again, 1 where he did not (0x029a runs only above 1).
VALUE_FORKS = {(98, 0x0648): (('var', 'gnum', 25), (1, 2, 3, 4, 5))}
VALUE_FORKS_DS1 = {(159, 0x029a): (('var', 'gnum', 101), (2,)), (159, 0x056d): (('var', 'gnum', 101), (1, 2))}


# DS2 GPL 9, the fall through a grate of the arena (region 43). Every grate lies in room 2 (gnum[13] & 15; its border,
# GPL 21@0x0364, holds all the boxes of MAS 67), so gnum[13] is known where GPL 21@0x0001 clears the room the
# party falls from (at its COMPARE: a page before it forgets what the call knew).
# (chunk, address) -> (the variable, its bits set, its bits clear, the place the routine returns to).
KNOWN_BITS = {(21, 0x008e): (('var', 'gnum', 13), 2, 13, (9, 0x15aa))}
# What GPL 21@0x0001 does to the creatures of room 2 there prints nothing: a script runs it, as its tests multiplied the
# transition (22 MB). What sets gflag[34] between the two parts (0x011c) stays in the dialog, whose later code reads it.
# (chunk, address) -> (the end of the part that a script runs whole, the place its routine returns to or None).
SCRIPT_PARTS = {(21, 0x00a0): (0x011c, (9, 0x15aa)), (21, 0x0143): (0x0184, (9, 0x15aa))}
# lnum[8] at this COMPARE, the room below: the five grates that open (3090) lead to 1, 3, 4 and 7. Those over 2 and 255
# (all 3091, "set solidly into the stone") never open: no fall.
FALLS = {(9, 0x15b3): (('var', 'lnum', 8), (1, 3, 4, 7))}


def falls(ins, env, chunk):
    """[(formula, {key: value})] for a COMPARE of FALLS, one way per value it can have (the last one for any other); [] when
    it has none of them; None: no such COMPARE, or the value is known."""
    u, vals = FALLS.get((chunk, ins.addr), (None, ())) if C.GAME == 'ds2' else (None, ())
    if u is None:
        return None
    key = C.var_key(u, chunk)
    if key in env:
        return None if type(env[key]) is not int or env[key] in vals else []
    return [(f, {key: x}) for f, x in _value_cases(u, vals, env, chunk)]


def know_bits(ins, env, chunk, stack):
    """Notes in env what KNOWN_BITS says holds at `ins`."""
    v, on, off, back = KNOWN_BITS.get((chunk, ins.addr), (None, 0, 0, None))
    if v is None or C.GAME != 'ds2' or not stack or stack[-1] != back:
        return
    old = env.get(C.var_key(v, chunk))
    if old is None or C.is_bits(old) and len(old) == 3:
        _, s, c = old or ('bits', 0, 0)
        env[C.var_key(v, chunk)] = ('bits', s & ~off | on, c & ~on | off)


# GPL 9's noises at a grate and its disarmed trap: one page with the rolled text in a token (DialogBuilder.roll_page) in every
# try, not only in a collapsed dialog: forked, "With a skillful twist of her wrist, .." came on three pages.
ROLLED_PAGES = {(9, 0x089a), (9, 0x1127)}


def rolled_page(ins, chunk):
    return C.GAME == 'ds2' and (chunk, ins.addr) in ROLLED_PAGES


# Places in a DS2 fall where the dialog goes on from a page of its own (dsrc.HELPER, passes by itself): room 2 is cleared,
# the room below is filled; the party leaves behind the last. Without them the tests of the parts multiplied: 2,880 exits
# on one page, a dialog of 22 MB that GemRB took 11 s to open.
PAGE_BREAKS = {(9, 0x160c), (9, 0x1648)}


def page_break(ins, chunk):
    return C.GAME == 'ds2' and (chunk, ins.addr) in PAGE_BREAKS


def script_part(ins, chunk, stack):
    """The address where the part of SCRIPT_PARTS that begins at `ins` ends, else None."""
    # GPL 16's dialogs repeat this removal on tens of thousands of exits.
    # Share the name peeling and id check in the area script or the dialogs
    # exceed MAX_ACTIONS and lose their room tests on the collapsed retry.
    if (C.GAME, chunk, ins.addr, ins.name) == ('ds2', 21, 0x08b1, 'TELEPORT'):
        return ins.addr + ins.size
    stop, back = SCRIPT_PARTS.get((chunk, ins.addr), (None, None)) if C.GAME == 'ds2' else (None, None)
    return stop if back is None or stack and stack[-1] == back else None


def value_forks(ins, env, chunk):
    """`SET(v, expr(u))` of VALUE_FORKS, u not known here -> [(formula u == x, expr(x))], the last one for
    any value not among the others; else None. Every case has its condition: GemRB takes a page's last true exit."""
    u, vals = (C.GAME == 'ds1' and VALUE_FORKS_DS1.get((chunk, ins.addr))
               or VALUE_FORKS.get((chunk, ins.addr), (None, ())))
    if u is None or C.var_key(u, chunk) in env:
        return None
    out = [(f, C.static(ins.args[1], {**env, C.var_key(u, chunk): x}, chunk))
           for f, x in _value_cases(u, vals, env, chunk)]
    return out if all(type(x) is int for _, x in out) else None


# GPL 159@0x0655, what Notaku pays: `lbignum[0] *= lnum[0]`, the price known on the path, the count stored in its global
# (core.count_copy_cases).
RUNTIME_PRODUCTS = {(159, 0x0655)}


def runtime_product(ins, env, chunk):
    """Actions for `v *= u` of RUNTIME_PRODUCTS (v a known number, u's global holding its value): v = 0, then per
    bit of the number, highest first, v += v and v += u; None: not such a step."""
    if C.GAME != 'ds1' or (chunk, ins.addr) not in RUNTIME_PRODUCTS:
        return None
    v, u = ins.args[0], C.unwrap(ins.args[1])
    k = env.get(C.var_key(v, chunk))
    if type(k) is not int or k <= 0 or C.var_key(u, chunk) in env:
        return None
    name, src = C.var_name(v[1], v[2], chunk), C.var_name(u[1], u[2], chunk)
    acts = [f'SetGlobal("{name}","GLOBAL",0)', f'AddGlobals("{name}","{src}")']
    for bit in bin(k)[3:]:
        acts.append(f'AddGlobals("{name}","{name}")')
        if bit == '1':
            acts.append(f'AddGlobals("{name}","{src}")')
    env.pop(C.var_key(v, chunk))                     # later uses read the global
    return acts


def _value_cases(u, vals, env, chunk):
    """[(formula u == x, x)] for x of `vals`, the last one for any value not among the others."""
    out = [(C.formula(('bin', [u, '==', ('num', x)]), env, chunk), x) for x in vals]
    return out[:-1] + [(C.simplify(('and', [('not', f) for f, _ in out[:-1]])), vals[-1])]


# Dialog code that needs a variable's exact value: from the address on, one path per value, each with the variable
# known. (chunk, address) -> (the variable, its values). GPL 98, the pot (gnum[19] = the ingredients in it):
# 0x06cd a wrong ingredient, `DAMAGE(gname[5], (5 * gnum[19]) + 10)` (7 is the finished potion, another branch; 50 is
# set on its own path); 0x165f the list of what is in the pot, a loop that prints one name per ingredient (TEXT_LOOPS);
# 0x132e the same on the note sheet: the recipe's steps noted so far (gnum[73] - 1; the dialog was too big);
# 0x0fb2 the note of a scale reading, `gnum[31] |= lnum[2]`, lnum[2] = the hint's bit, set on the page before (its
# global is written; the value is lost to DialogBuilder.widen after a few hints: the note was then not taken).
# GPL 230@0x0188, the scribe's bill after his menu: `gnum[114] = 24 * lnum[5]`, `CHANGE_MONEY(lnum[5] * -6000)`,
# lnum[5] = the days the ordered scroll takes (set by each order, 0x1427-0x15ee), under lflag[19] (an order was made).
PATH_FORKS = {(230, 0x0188): (('var', 'lnum', 5), (2, 3, 4, 5, 8, 9)),
(98, 0x06cd): (('var', 'gnum', 19), tuple(range(7))),
              (98, 0x165f): (('var', 'gnum', 19), tuple(range(1, 8))),
              (98, 0x132e): (('var', 'gnum', 73), tuple(range(8))),
              (98, 0x0fb2): (('var', 'lnum', 2), (1, 2, 4, 8, 16, 32, 64)),
              # GPL 130, the price agreed for a pound of ore; GPL 150@0x13e5, which drake hide Notaku takes
              (130, 0x0722): (('var', 'gnum', 80), (250, 400, 500, 700)),
              (150, 0x13e5): (('var', 'lnum', 10), (3019, 3335))}
# GPL 159, Notaku buys components: the price per piece, 50, 100 or 300 (0x0119, 0x016a, 0x01c1, 0x020f), before he
# raises it (0x056d) and as he pays (0x0655, half as much again after a haggled deal); 0x06b5 which item he takes.
PATH_FORKS_DS1 = {(159, 0x056d): (('var', 'lbignum', 0), (50, 100, 300)),
                  (159, 0x0655): (('var', 'lbignum', 0), (50, 75, 100, 150, 300, 450)),
                  (159, 0x06b5): (('var', 'lnum', 1), (1556, 1557, 1558, 1559))}
# Of these, the start of a text-only loop, all of whose tests the value decides: (chunk, address) -> the address after
# it. Its whole text goes on one page (DialogBuilder.loop_text). Its counter is read by nothing after it.
TEXT_LOOPS = {(98, 0x165f): 0x175f, (98, 0x132e): 0x148f}

# Dialog code that uses GETXY's cell (gname[1] / gname[2]) as a number, where it can only be one of a few: (chunk,
# address) -> [(x bound, cell)], the first cell whose `gname[1] < bound` holds (bound None: any). GPL 120, the sewer wall
# of D1RG28: the climb starts on one of MAS 40's four move boxes, 14,12 / 20,12 (north side, `gname[2] < 14`: 0x0bfa,
# 5 rows down) and 14,15 / 20,15 (0x0c9f, 5 rows up). 0x0c7a is the cell of the Red Slaad (gname[8], found by the RANGE
# before it) where MAS 40 places it: it steps 2 cells aside, then hunts the party.
CELL_FORKS_DS1 = {(120, 0x0bfa): [(18, (15, 12)), (None, (21, 12))],
                  (120, 0x0c9f): [(18, (15, 15)), (None, (21, 15))],
                  (120, 0x0c7a): [(None, (28, 10))]}


def path_forks(chunk, addr, env):
    """At an address of PATH_FORKS, its variable not known here -> [(condition, the env with the value)], else None.
    The same for the cells of CELL_FORKS_DS1 (env '_cellfork': the address whose cell the env holds)."""
    cells = CELL_FORKS_DS1.get((chunk, addr)) if C.GAME == 'ds1' else None
    if cells:
        if env.get('_cellfork') == (chunk, addr):
            return None
        env = {k: v for k, v in env.items() if k not in (C.var_key(CELL[0], chunk), C.var_key(CELL[1], chunk))}
        out, rest = [], ('const', True)
        for bound, (x, y) in cells:
            f = rest if bound is None else C.formula(('bin', [CELL[0], '<', ('num', bound)]), env, chunk)
            out.append((f, {**env, '_cellfork': (chunk, addr), C.var_key(CELL[0], chunk): x, C.var_key(CELL[1], chunk): y}))
            rest = C.negate(f)
        return out
    u, vals = (PATH_FORKS if C.GAME == 'ds2' else PATH_FORKS_DS1).get((chunk, addr), (None, ()))
    if u is None or C.var_key(u, chunk) in env:
        return None
    return [(f, {**env, C.var_key(u, chunk): x}) for f, x in _value_cases(u, vals, env, chunk)]


def _who_actions(who, action):
    return [action] if who == 'Myself' else [f'ActionOverride({who},{action})']


# AWARD(32766, n) pays n to EACH party member (handler: DS1 DSUN.EXE file 0xa8bc, DS2 0xd3a9: a GETPARTY loop around
# the single award; the scripts print "Each party member receives n"). AddexperienceParty divides n among the living;
# AddXP2DA pays the whole xplist.2da value to every living member. The amounts each game's GPL awards the party, as
# constants or through its award variable (DS1 gnum[16], DS2 gnum[3]); award_blocks pays any other amount as a sum.
PARTY_AWARDS = {
    'ds1': (1, 5, 10, 25, 50, 100, 200, 250, 350, 500, 750, 1000, 1500, 2000, 3000, 3500, 4000, 5000, 6000, 8000,
            12000, 20000),
    'ds2': (1, 5, 50, 100, 250, 400, 500, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000, 10000, 11000, 12000, 13000,
            14000, 15000, 20000, 25000, 30000, 32000, 40000, 70000, 100000, 125000, 170000, 200000)}
XP_PARTY, XP_ONE = 'DSXP', 'DSXP1'   # xp still to pay to each member / to the PC marked with XP_MARK
XP_MARK = 239                        # GemRB IE_USERSTAT (includes/ie_stats.h), used by nothing in GemRB or the port


XP_TMP = 'DSXPV'                 # scratch global: a computed AWARD


def _award(ins, env, chunk, ctx=None):
    """AWARD(who, amount) -> (actions, todo). GemRB's undivided awards (AddXP2DA, AddXPObject) take constants
    only, so a variable's amount is handed to the global script (award_blocks), which pays it within a second.
    gname[6] of a USE handler is the character using the object (GPL 138@0x05ac, 'You successfully close the door'),
    the one gname[5] names; in a creature's click dialog our gname[6] is the creature, which earns nothing."""
    party = C.static(ins.args[0], env, chunk) == 32766
    who = ins.args[0]
    if tuple(who[:3]) == ('var', 'gname', 6):
        who = ('var', 'gname', 5)
    who = None if party else C.obj_ref(who, env, chunk)
    if not party and not who:
        return [], 'xp award to an unknown object'
    v = C.static(ins.args[1], env, chunk)
    if isinstance(v, int):
        if not party:
            return [f'AddXPObject({who},{v})'], None
        if v not in PARTY_AWARDS[C.GAME]:
            return [], f'xp award {v} has no xplist.2da row (PARTY_AWARDS)'
        return [f'AddXP2DA("XP{v}")'], None
    x = _unwrap(ins.args[1])
    name = C.var_name(x[1], x[2], chunk) if x[0] == 'var' else None
    pre = []
    if not name:
        from translate import runtime
        got = runtime.store(XP_TMP, x, env, chunk, ctx)
        if got is None:
            return [], 'xp award not static'
        pre, name = got[0], XP_TMP
    if party:
        return pre + [f'AddGlobals("{XP_PARTY}","{name}")'], None
    return pre + [f'AddGlobals("{XP_ONE}","{name}")', f'ChangeStat({who},{XP_MARK},1,FALSE)'], None


def award_blocks():
    """Global-script blocks paying XP_PARTY to every living member and XP_ONE to the marked PC: the largest amount
    of PARTY_AWARDS that fits, one per AI update, until nothing is left. No Continue(), so an update pays only
    once (its actions run after all its triggers): these must be the script's last blocks."""
    out = ['// AWARD of a variable amount, undivided (actions.award_blocks)\n']

    def block(var, n, trigger, acts):
        body = ''.join(f'    {a}\n' for a in acts + [f'IncrementGlobal("{var}","GLOBAL",-{n})'])
        out.append(f'IF\n  GlobalGT("{var}","GLOBAL",{n - 1})\n{trigger}THEN\n  RESPONSE #100\n{body}END\n')

    amounts = sorted(PARTY_AWARDS[C.GAME], reverse=True)
    for n in amounts:
        block(XP_PARTY, n, '', [f'AddXP2DA("XP{n}")'])
    for n in amounts:
        for k in range(1, 7):
            block(XP_ONE, n, f'  CheckStat(Player{k},1,{XP_MARK})\n', [f'AddXPObject(Player{k},{n})'])
    for k in range(1, 7):                            # paid: take the mark off, or the next award pays this PC too
        out.append(f'IF\n  Global("{XP_ONE}","GLOBAL",0)\n  CheckStat(Player{k},1,{XP_MARK})\n'
                   f'THEN\n  RESPONSE #100\n    ChangeStat(Player{k},{XP_MARK},0,FALSE)\nEND\n')
    return '\n'.join(out)


def award_counters(ctx, chunk):
    """The GPL locals of `chunk` that count an award loop (`WHILE lnum[1] > 0: AWARD(32766, 30000); lnum[1] -= 1`):
    bafbuild keeps their static values across a resume point and seeds the dialog with them, so the loop unrolls
    and all of it is paid at once. At runtime a script paid one pass per round: the fourth relic's 23 awards (GPL
    124@0x043f) took over a minute, with the ending already running."""
    cache = ctx.__dict__.setdefault('_award_counters', {})
    if chunk not in cache:
        out, ins = set(), ctx.chunk(chunk).ins
        for k, w in enumerate(ins):
            test = C.unwrap(ins[k - 1].args[0]) if w.name == 'WHILE' and k and ins[k - 1].name == 'ACCUM' else None
            if not test or test[0] != 'bin' or len(test[1]) != 3 or test[1][1] != '>':
                continue
            v, end = C.unwrap(test[1][0]), gplir.addr_of(w.args[0])
            body = [i for i in ins[k + 1:] if i.addr < end]
            if v[0] == 'var' and v[1] in ('lnum', 'lbignum') and any(i.name == 'AWARD' for i in body) and any(
                    i.name in ('WORD_DEC', 'LONG_DEC') and i.args[0] == v for i in body):
                out.add(C.var_key(v, chunk))
        cache[chunk] = frozenset(out)
    return cache[chunk]


def write_xplist(ovr, game):
    """xplist.2da with a row XP<n> per PARTY_AWARDS value, read by AddXP2DA (column "0")."""
    rows = ['2DA V1.0', '0', ' ' * 12 + '0'] + [f'XP{n}'.ljust(12) + str(n) for n in PARTY_AWARDS[game]]
    with open(os.path.join(ovr, 'xplist.2da'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')


MONEY_TMP = 'DSGOLD'             # scratch global: the negated amount of CHANGE_MONEY(var * -1)
BIT_XOR = 3                      # GemRB BitOp XOR (globals.h), for BitGlobal
ANIMATION_ID_STAT = 205          # GemRB IE_ANIMATION_ID (includes/ie_stats.h), for ChangeStat
TOGGLE_ANIM_ADD = -0x8000        # ChangeStat step flipping an actor's animation id (actors.TOGGLE_ANIM_STEP)


def _money_var(e, chunk):
    """`var` -> (name, 1), `var * -1` / `-1 * var` -> (name, -1), else None."""
    e = _unwrap(e)
    if e[0] == 'var':
        name = C.var_name(e[1], e[2], chunk)
        return (name, 1) if name else None
    if e[0] == 'bin' and len(e[1]) == 3 and e[1][1] == '*':
        a, b = _unwrap(e[1][0]), _unwrap(e[1][2])
        for v, k in ((a, b), (b, a)):
            if v[0] == 'var' and k == ('num', -1):
                name = C.var_name(v[1], v[2], chunk)
                return (name, -1) if name else None
    return None


def _money_computed(e, chunk):
    """CHANGE_MONEY of a variable amount (task gap-money-computed). GivePartyGoldGlobal adds the variable's
    value to the party (AddGold takes it as a signed int, so a negative value takes money, never below 0), but
    run by an actor it gives at most that actor's gold (GemRB Actions.cpp GivePartyGoldGlobal). So the sender
    first gets the amount itself (GiveObjectGoldGlobal; a no-op for an area or region sender) and hands it on:
    the actor's gold ends where it was, by 32-bit wraparound for a negative amount. `var * -1` negates into
    DSGOLD: ~v + 1."""
    mv = _money_var(e, chunk)
    if not mv:
        return None
    name, sign = mv
    acts = []
    if sign < 0:
        acts = [f'SetGlobal("{MONEY_TMP}","GLOBAL",0)', f'AddGlobals("{MONEY_TMP}","{name}")',
                f'BitGlobal("{MONEY_TMP}","GLOBAL",-1,{BIT_XOR})', f'IncrementGlobal("{MONEY_TMP}","GLOBAL",1)']
        name = MONEY_TMP
    return acts + _money_global(name)


def _money_global(name):
    return [f'GiveObjectGoldGlobal("{name}","GLOBAL",Myself)', f'GivePartyGoldGlobal("{name}","GLOBAL")']


# ------------------------------------------------------------------ items (dsun-exe-reference GIVE/TAKE/DROP)
NEW, ALL, PARTY = 9999, 32767, 32766          # GIVE from 9999 creates; TAKE to 9999 destroys; count 32767 = all


def _item(e, env=None, chunk=None):
    """Item expression -> (object id, ITM resref or None). obj_special(0x27).72 in a USEWITH handler is the
    item used (GPL 124@0x033f: TAKE(32767, obj_special(0x27).0, 32766, 9999) takes the relic)."""
    oid = _static_object_id(e, env, chunk) if chunk is not None else _object_id(e)
    u = _unwrap(e)
    if oid is None and env and env.get('_usewith_item') is not None and (
            C.GAME == 'ds2' and u[:3] == ('var', 'gname', 7) or u[0] == 'field' and u[1] == ('special', 0x27) and C.fpath(u) == C.F_ID):
        oid = env['_usewith_item']
    return oid, (C.item_res(oid) if oid is not None else None)


def _is_party(e, env, chunk):
    e = _unwrap(e)
    return C.static(e, env, chunk) == PARTY or e == ('var', 'gname', 5)


def _on_clicked(res, n):
    """n new items from helper CRE `res`, laid on the object whose USE/LOOK script runs. Placed scenery has no
    inventory (its info point is no actor or container, so GiveItemCreate("..","DS<oid>") gives nothing): the items lie
    on it as a ground pile. [-1.-1] = the info point's trap launch point, on the object (bafbuild.loot_point)."""
    return [f'CreateCreatureImpassableAllowOverlap("{res}",[-1.-1],0)'] * n


def _is_clicked_scenery(to, env, chunk, ctx):
    """Is `to` the placed object whose own info-point script this is? ('_geom': a script, not a dialog.)"""
    own = env.get('_click_owner')
    return own is not None and '_geom' in env and _obj_ref(to, env, chunk, ctx) == f'"{C.obj_script_name(own)}"'


def _rolled_items(item, env, chunk):
    """NUMTONAME(v), v a roll core.rand_global_set left in a variable (DS2 GPL 27@0x0295: 603 + RAND(12)) ->
    (first object id, number of ids), else None."""
    e = _unwrap(item)
    if e[0] == 'call' and e[1].name == 'NUMTONAME':
        e = _unwrap(e[1].args[0])
    if e[0] != 'var' or f'_randx{C.var_key(e, chunk)}' not in env:
        return None
    rl = C.rand_linear(env[f'_randx{C.var_key(e, chunk)}'], env, chunk)
    return (rl[1], rl[0]) if rl and rl[1] > 0 else None


def _give(ins, env, chunk, ctx):
    """GIVE(count, item, to, from) -> actions; the GPL result (items moved) is the count."""
    cnt, item, to, frm = ins.args[:4]
    c = C.static(cnt, env, chunk)
    if c == ALL and C.static(item, env, chunk) == ALL and env.get('_dead') is not None \
            and C.obj_id(frm, env, chunk) == env['_dead']:
        # DS2 death handler (GPL 123@0x032e, GPL 80@0x00cd): moves all items from the dead creature into a
        # cloned Body container. GemRB already drops a dead actor's inventory at its feet (Actor::CheckOnDeath).
        return [], None
    if c == ALL and C.static(item, env, chunk) == ALL and (left := _obj_ref(frm, env, chunk, ctx)):
        # DS2 GPL 126@0x008a: all that creature 2 has goes to the Body 5158 just made at his cell (he is stored next). A
        # body is scenery, without a pack in the port: his things lie where it does
        body = C.obj_id(to, env, chunk)
        if body is not None and C.MINDS and abs(body) not in C.MINDS:
            return _who_actions(left, 'DropInventory()'), None
    oid, res = _item(item, env, chunk)
    if res is None:
        # GPL 185 stocks merchants with item and receiver swapped: GIVE(n, gname[7], name(-item), 9999)
        alt_oid, alt_res = _item(to, env, chunk)
        if alt_res is not None and _obj_ref(item, env, chunk, ctx) is not None:
            oid, res, to = alt_oid, alt_res, item
    new_here = C.static(frm, env, chunk) == NEW and _is_clicked_scenery(to, env, chunk, ctx)
    if new_here and oid is None and isinstance(c, int):
        rolled = _rolled_items(item, env, chunk)
        if rolled:
            return _on_clicked(C.roll_name(*rolled), max(1, c)), None
    if not isinstance(c, int) or oid is None:
        return [], 'GIVE of a computed item/count'
    if res is None:
        return [], f'GIVE of object {oid}, which is no converted item' + (
            f'; no effect: no item record has the id {oid}, so there is nothing to give' if oid != ALL and C._no_such_item(oid) else '')
    if C.static(to, env, chunk) == NEW:
        if _is_party(frm, env, chunk):
            return ([f'DestroyPartyItem("{res}",1)'] if c == ALL else [f'DestroyPartyItem("{res}",0)'] * max(1, c)), None
        src = _obj_ref(frm, env, chunk, ctx)
        if src is None:
            return [], 'GIVE from a computed object'
        return _who_actions(src, f'DestroyItem("{res}")') * (1 if c == ALL else max(1, c)), None
    tgt = _obj_ref(to, env, chunk, ctx)
    if C.GAME == 'ds2' and C.static(frm, env, chunk) == NEW and not new_here:
        from translate import fields
        acts = fields.lay_on_scenery(oid, max(1, c), to, env, chunk, ctx)
        if acts:
            return acts, None
    if tgt is None:
        return [], 'GIVE to a computed object'
    if env.get('_dead') is not None and C.obj_id(to, env, chunk) == env['_dead']:
        # a DS2 death handler gives to the corpse so it lies in its loot (GPL 123@0x036e). GemRB drops a dead
        # actor's items once, before its death variable counts, and runs no actions on it after: an item given
        # later stays out of reach. Player1 gets it instead (at their feet when full).
        tgt = 'Player1'
    if new_here:
        return _on_clicked(C.roll_name(oid, 1), max(1, c)), None
    f = C.static(frm, env, chunk)
    if f == NEW:                                       # new items; GemRB drops them at the feet when full
        return [f'GiveItemCreate("{res}",{tgt},0,0,0)'] * max(1, c), None
    if _is_party(frm, env, chunk):                     # the party hands it over: the receiver takes it
        return _who_actions(tgt, f'TakePartyItemNum("{res}",{c})'), None
    src = _obj_ref(frm, env, chunk, ctx)
    if src is None:
        return [], 'GIVE from a computed object'
    return _move(src, tgt, res, max(1, c)), None


def _move(src, dst, res, n):
    """Move n of an item from object src to dst. Creatures carry no items yet (tasks/creature-inventories), so
    the giver destroys one if it has it and the receiver gets a new one: a move either way, never nothing."""
    return (_who_actions(src, f'DestroyItem("{res}")') + [f'GiveItemCreate("{res}",{dst},0,0,0)']) * n


def _take(ins, env, chunk, ctx):
    """TAKE(count, item, from, to)."""
    cnt, item, frm, to = ins.args[:4]
    c = C.static(cnt, env, chunk)
    if C.static(item, env, chunk) == ALL:
        return [], 'TAKE of every item'
    oid, res = _item(item, env, chunk)
    if not isinstance(c, int) or oid is None:
        why = NOT_CARRIED.get((chunk, ins.addr)) if C.GAME == 'ds2' else None
        return [], 'TAKE of a computed item/count' + (f'; no effect: {why}' if why else '')
    if res is None:
        return [], f'TAKE of object {oid}, which is no converted item' + (
            f'; no effect: no item record has the id {oid}, so nobody ever carries one' if C._no_such_item(oid) else '')
    t = C.static(to, env, chunk)
    if _is_party(frm, env, chunk):
        if t == NEW:
            return ([f'DestroyPartyItem("{res}",1)'] if c == ALL else [f'DestroyPartyItem("{res}",0)'] * c), None
        dst = _obj_ref(to, env, chunk, ctx)
        if dst is None:
            return [], 'TAKE to a computed object'
        return _who_actions(dst, f'TakePartyItemAll("{res}")' if c == ALL else f'TakePartyItemNum("{res}",{c})'), None
    src = _obj_ref(frm, env, chunk, ctx)
    if src is None:
        return [], 'TAKE from a computed object'
    if t == NEW:
        return _who_actions(src, f'DestroyItem("{res}")') * (1 if c == ALL else c), \
            ('TAKE of all of an item from an object destroys one' if c == ALL else None)
    dst = _obj_ref(to, env, chunk, ctx)
    if dst is None:
        return [], 'TAKE to a computed object'
    return _move(src, dst, res, 1 if c == ALL else c), None


def _drop(ins, env, chunk, ctx):
    """DROP(count, item, who): 'everything' (32767, 32767) is DropInventory. Else that many lie at the feet of who has
    them (7372:0370, 04E4 puts them at his place): DS1 GPL 8@0x11b3 lays the cooked vulture down that GIVE has just put
    into his pack."""
    cnt, item, who = ins.args[:3]
    if C.static(cnt, env, chunk) != ALL or C.static(item, env, chunk) != ALL:
        oid = _item(item, env, chunk)[0]
        if oid is not None and oid not in (ALL, NEW) and C._no_such_item(oid):    # DS1 GPL 108@0x06ff: 1067
            return [], f'DROP of a single item; no effect: no item record has the id {oid}, so nobody carries one'
        if C.GAME == 'ds2' and (chunk, ins.addr) == (89, 0x0F61):   # the cook 254's dish 5165, see _fetch_placed
            return [], f'DROP of a single item; no effect: object {oid} is a picture of the map, which never left its place'
        c, res, w = C.static(cnt, env, chunk), _item(item, env, chunk)[1], _obj_ref(who, env, chunk, ctx)
        if C.GAME == 'ds1' and isinstance(c, int) and 0 < c < 10 and res and w and C.static(who, env, chunk) != PARTY:
            return _who_actions(w, f'DropItem("{res}",[-1.-1])') * c, None
        return [], 'DROP of a single item'
    if C.static(who, env, chunk) == PARTY:
        return [f'ActionOverride(Player{i},DropInventory())' for i in range(1, 7)], None
    w = _obj_ref(who, env, chunk, ctx)
    if w is None:
        return [], 'DROP by a computed object'
    return _who_actions(w, 'DropInventory()'), None


ITEM_OPS = {'GIVE': _give, 'TAKE': _take, 'DROP': _drop}


def _reads_reg(x, k):
    if not C.uses_register(x, k):                          # kept by expression; it also counts obj_special(0x20+k)
        return False
    if isinstance(x, gplir.Instr):
        return any(_reads_reg(a, k) for a in x.args)
    if isinstance(x, (list, tuple)):
        return tuple(x[:3]) == ('var', 'gname', k) or any(_reads_reg(y, k) for y in x)
    return False


def _subst_reg(x, k, by):
    """Expression x with every gname[k] replaced by `by`."""
    if isinstance(x, gplir.Instr):
        y = gplir.Instr(x.addr, x.op, x.name, [_subst_reg(a, k, by) for a in x.args], x.extra)
        y.size = x.size
        return y
    if isinstance(x, tuple):
        return by if x[:3] == ('var', 'gname', k) else tuple(_subst_reg(y, k, by) for y in x)
    if isinstance(x, list):
        return [_subst_reg(y, k, by) for y in x]
    return x


def accum_effects(e, env, chunk, ctx):
    """ACCUM <= expr runs the commands inside expr. GIVE always succeeds in the port (GiveItemCreate drops
    what does not fit), so a GIVE call is replaced by its count after its actions are emitted; the
    `GIVE(..) == 0` (inventory full) branches then fold away. Returns (expr, actions, [todo reasons])."""
    acts, whys = [], []
    # the condition is translated later (at the IF), after a RANGE in it has set gname[8]: reads of gname[8]
    # in e must see the value from before (GPL 14@0x06eb: RANGE(gname[8], name(-55)))
    pre, reads = env.get(f'_regid{C.REG_OTHER}'), _reads_reg(e, C.REG_OTHER)
    if reads and pre is not None:
        e = _subst_reg(e, C.REG_OTHER, ('name', pre))
    C.clobber_registers(e, env)
    if reads and pre is None and not env.get(f'_reg{C.REG_OTHER}_party'):   # GETPARTY's member: kept unless
        C.set_register(env, C.REG_OTHER, None)                              # e clobbered it (above)

    def walk(x):
        if x[0] == 'call' and x[1].name == 'SET_OTHER':     # sets gname[12]; its 0/1 result stays a test
            acts.extend(map_action(x[1], env, chunk, ctx)[0])   # the DS_OTHER1 write
            return x
        if x[0] == 'call' and x[1].name == 'GIVE':
            a, why = map_action(x[1], env, chunk, ctx)
            c = C.static(x[1].args[0], env, chunk)
            if not why and not isinstance(c, int):
                from translate import fields
                a = fields.item_actions(x[1], env, chunk, ctx)
                if a is not None:
                    acts.extend(a)
                    return x[1].args[0]
            if why or not isinstance(c, int):
                whys.append(why or 'GIVE of a computed count')
                return x
            acts.extend(a)
            return ('num', c)
        if x[0] == 'call' and x[1].name == 'CLONE':
            a, why = map_action(x[1], env, chunk, ctx)
            c = C.static(x[1].args[1], env, chunk)
            if why and not a:
                return x
            if why:                          # made, but not in its place (_create_at)
                whys.append(why)
            acts.extend(a)
            # a computed count (GPL 123@0x043c): made too, and the test asks how many
            return ('num', c) if isinstance(c, int) else x[1].args[1]
        if x[0] == 'bin':
            return ('bin', tuple(walk(y) if isinstance(y, tuple) else y for y in x[1]))
        return x
    try:
        return walk(e), acts, whys
    finally:
        del walk                 # frees the function <-> closure cell cycle now (see core._clobber_walk)


# DS1 REQUEST 20 (COUNT_CREATURES, `REQUEST(20, gname[8], 0, 0)`, always into gnum[95]/[85]) feeds the creature
# cap: every test on it compares with 23..36 (`> 32` runs GPL 74@0x016a, which teleports every copy of a group
# off the map, counting them in gnum[62]; `< 30` lets a spawn go ahead). GemRB has no creature cap, so the
# count is taken as 0: below every cap, no culling, every spawn made (task gap-cond-engine-gnum).
COUNT_CREATURES = 0


def is_count_creatures(e):
    """`REQUEST(20, gname[8], ..)` in DS1 (unwrapped expression)."""
    return (C.GAME == 'ds1' and e[0] == 'call' and e[1].name == 'REQUEST' and len(e[1].args) > 1
            and tuple(e[1].args[0]) == ('num', 20) and tuple(C.unwrap(e[1].args[1])[:3]) == ('var', 'gname', 8))


COUNT_CAP_MIN = 23              # the lowest creature cap a COUNT_CREATURES test compares with


# DS1 GPL 74@0x016a, the cull loop: `while RANGE(gname[5], NUMTONAME(gnum[4])) < 999 { TELEPORT(gname[8], 255,
# 99, 99); gnum[62]++ }` takes every copy of object gnum[4] in the party's region off the map and counts them.
# Every caller sets gnum[4] = NAMETONUM(name(-n)) just before, so the call is the TELEPORT(name(-n), 255) action
# (map_action: DestroySelf, or MakeGlobal + Deactivate for an object that comes back); instances.py repeats it on
# every copy (placed DS<n>_2, ...; CLONEs that share the name: C.CULLED, instances.reach_culled_copies). gnum[62] becomes a count with value
# cases (core.cases_formula, ('cull', names)): in a script, nonzero when one of the culled objects is here before
# the block's actions run, else 0; in a dialog the standing copies run what the count gates (cull_overrides; a
# fork there doubled the GPL 125 dialogs), and other tests take it as nonzero. After a cut (next tick) the count is the GN062 global, 0. Task ds1-cull-loop-runtime.
CULL_ROUTINE = ('ds1', 74, 0x016a)
CULL_OBJECT, CULL_COUNT = ('var', 'gnum', 4), ('var', 'gnum', 62)


def cull_routine(tchunk, addr, env, chunk, ctx):
    """CALL_GLOBAL(@addr, tchunk) of the cull loop (CULL_ROUTINE) -> (actions, todo reason), None: another call."""
    if (C.GAME, tchunk, addr) != CULL_ROUTINE:
        return None
    key = C.var_key(CULL_COUNT, chunk)
    cur, cases = env.get(key), env.get(f'_cases{key}')
    oid = _static_object_id(CULL_OBJECT, env, chunk)
    acts, why = ([], 'cull of a computed object') if oid is None else map_action(
        gplir.Instr(addr, None, 'TELEPORT', [('name', oid), ('num', 255), ('num', 99), ('num', 99), ('num', 0)]),
        env, chunk, ctx)
    who = None if oid is None else _obj_ref(('name', oid), env, chunk, ctx)
    env[key] = C.OPAQUE
    if who and not why and (cur == 0 and not isinstance(cur, bool) or
                            cur is C.OPAQUE and isinstance(cases, tuple) and cases[:1] == ('cull',)):
        env[f'_cases{key}'] = ('cull', *(cases[1:] if cur is C.OPAQUE else ()), who)
    else:
        env.pop(f'_cases{key}', None)            # a count not known here: its tests are TODOs
    # marked: instances.reach_culled_copies makes it reach every copy, also CLONEs sharing the script name
    return [a + C.CULLED if a.endswith(',DestroySelf())') else a for a in acts], why


def near_cull(e, body, env, chunk, ctx):
    """`while RANGE(O, name(-X)) < n { TELEPORT(gname[8], 255, ..) }` (condition `e`, instructions `body` after the
    WHILE; DS2 GPL 245@0x0530-0x0587): RANGE makes the nearest X "other", so the loop puts every X within n cells
    of O away. A script or dialog can't test each copy, so it gives an order (a timer, instances.NEAR_CULL) and
    each copy of X that had O in range at its last script pass leaves by itself (instances.cull_blocks; the
    range is noted beforehand because the caller may remove O too, 0x0639). -> actions, None: another loop."""
    e = C.unwrap(e)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] not in ('<', '<=') or len(body) < 2 or body[1].name != 'WEND':
        return None
    r, n, t = C.unwrap(e[1][0]), C.static(e[1][2], env, chunk), body[0]
    if r[0] != 'call' or r[1].name != 'RANGE' or not isinstance(n, int) or n >= C.RANGE_ABSENT or t.name != 'TELEPORT' \
            or tuple(C.unwrap(t.args[0])[:3]) != ('var', 'gname', C.REG_OTHER) or C.static(t.args[1], env, chunk) != 255:
        return None
    x = C.unwrap(r[1].args[1])
    near = re.fullmatch(r'"DS(\d+)"', C.obj_ref(r[1].args[0], env, chunk) or '')
    if x[0] != 'name' or not near or abs(x[1]) in ctx.returning or abs(x[1]) == int(near[1]) \
            or abs(x[1]) not in C.MINDS:
        return None
    C.set_register(env, C.REG_OTHER, None)                 # the last search found none
    return [f'SetGlobalTimer("DSNC{abs(x[1])}_{3 * (n - (e[1][1] == "<"))}_{near[1]}","GLOBAL",{NEAR_CULL_SECS})']


def away_loop(ch, k, env, chunk, ctx):
    """The WHILE at ch.ins[k] sends every copy of an object away under another id, until RANGE finds none (DS1 GPL
    119@0x0de3: `WHILE lflag[11] { if RANGE(gname[5], name(-242)) != 999 { other.id = name(-63); FLEE(other);
    CREATE_NOORDERS(107, 74, other) } else lflag[11] = 0 }`: Mikquetzl's last messenger makes room for the next, which
    the same dialog creates after the loop). A script would run the loop only after the dialog, and find the new one.
    So the dialog gives the orders itself: no more than one copy is ever there, and with none the actions find no
    target and do nothing. The new id can have creatures of its own (the worshippers 63), so the copy takes a name
    that nothing else has (core.away_name). -> actions, None: another loop."""
    names = ['ACCUM', 'IF', 'SET', 'FLEE', 'CREATE_NOORDERS_TRIGGER', 'ELSE', 'SET', 'ENDIF', 'WEND']
    body = ch.ins[k + 1:k + 1 + len(names)]
    if C.GAME != 'ds1' or [x.name for x in body] != names:
        return None
    test, _, rename, flee, noorders, _, done = body[:7]
    e, other = C.unwrap(test.args[0]), ('var', 'gname', C.REG_OTHER)
    if e[0] != 'bin' or len(e[1]) != 3 or e[1][1] != '!=' or C.static(e[1][2], env, chunk) != 999:
        return None
    r, off, to = C.unwrap(e[1][0]), C.static(noorders.args[0], env, chunk), C.static(noorders.args[1], env, chunk)
    if r[0] != 'call' or r[1].name != 'RANGE' or rename.args[0][0] != 'field' or C.fpath(rename.args[0]) != C.F_ID \
            or any(tuple(C.unwrap(x)[:3]) != other for x in (flee.args[0], noorders.args[2])) \
            or done.args[0][:2] != ('var', 'lflag') or C.static(done.args[1], env, chunk) != 0 \
            or not isinstance(off, int) or not isinstance(to, int):
        return None
    x = C.unwrap(r[1].args[1])
    if x[0] != 'name':
        return None
    oid = abs(x[1])
    who = f'"{C.away_name(oid)}"'
    for i in ch.ins[k + len(names) + 1:]:                  # the handler of the next copy keeps its number (TN242 = 1)
        if i.name == noorders.name and _unwrap(i.args[2]) == ('name', oid):
            at, file = C.static(i.args[0], env, chunk), C.static(i.args[1], env, chunk)
            if isinstance(at, int) and file in ctx.g.types.get('GPL ', {}):
                ctx.entity_handler('N', oid, file, at, None, i.name)
                break
    ctx.entity_handler('N', oid, to, off, C.AWAY, noorders.name)
    env[C.var_key(done.args[0], chunk)] = 0
    C.set_register(env, C.REG_OTHER, None)                 # the last search found none
    if chunk == 119 and oid == 242:
        # The projected retreat from the dais lands beyond closed doors. Start
        # toward the rear gate inside the hall. GPL 74 continues FLEE from there.
        _, px, py = ctx.point(ctx.region, 50, 61)
        flight = _who_actions(who, f'MoveToPoint([{px}.{py}])')
    else:
        flight = flee_actions(who)
    return [f'SetGlobal("{C.var_name(*done.args[0][1:3], chunk)}","GLOBAL",0)',
            f'SetScriptName("{C.obj_script_name(oid)}",{who})',
            f'ActionOverride({who},SetGlobal("{own_var("N")}","LOCALS",{own_key(to, off)}))',
            *flight]


NEAR_CULL_SECS = 3     # game time an order of near_cull stands: every copy runs its script within it


# A cull count read in a dialog (task ds1-cull-loop-leftovers): a dialog can't test anything between two of
# its actions, and forking the response on the objects' presence (the script form, core.cases_formula) doubled
# every GPL 125 path of G1200001. Instead each culled copy that stands here runs the count's effect itself:
# `ActionOverride("DS<n>",<act>)` queued just before that copy's `ActionOverride("DS<n>",DestroySelf())`.
# GemRB marks override actions so a later ActionOverride does not clear them (HandleActionOverride, ACF_OVERRIDE),
# the copy runs its queue in order, an absent copy (another area, already removed) is not found, and a dead copy is
# looked up again among the living for a non-instant action (CheckDeadException; the port's dlginst.ids makes
# SetGlobal instant, so a corpse would run that one, but not IncrementGlobal): so `if (count != 0) gflag[n] = 1`
# becomes the copies' IncrementGlobal(1) (dlgbuild.cull_gate), and `gnum[95] -= count` (GPL 193/195) one
# IncrementGlobal(-1) per copy. instances.py repeats both on every placed copy.
# A returning object is stored, not destroyed (MakeGlobal + Deactivate): its effect goes before the MakeGlobal. That
# is right only while it can't be in storage already: a stored object is a global NPC, which an override finds in any
# area, hidden or not, so it would be counted again. CULL_STORED_ONCE lists the names where it can't be. 144 and 38
# are culled only by GPL 195@0x068b, which runs once: gflag[680] needs a talk with 38, gflag[678] the object 147 that
# 0x0603 destroys on the way, both flags are 0 (or 147 gone) afterwards, and gflag[692] is never set (task
# ds1-cull-stored-count).
CULL_STORED_ONCE = {'"DS144"', '"DS38"'}


def cull_names(v, env, chunk):
    """The culled names ('"DS<n>"', ...) when variable `v` holds a cull count (cull_routine) whose objects are all
    destroyed by an override, or stored by it for the first time (CULL_STORED_ONCE), else None."""
    u = C.unwrap(v)
    if u[0] != 'var' or u[1] == 'gname':
        return None
    key = C.var_key(u, chunk)
    cases = env.get(f'_cases{key}')
    if env.get(key) is not C.OPAQUE or not (isinstance(cases, tuple) and cases[:1] == ('cull',)) or not cases[1:]:
        return None
    who = cases[1:]
    if any(not w.startswith('"DS') or w in C.STORED_NAMES - CULL_STORED_ONCE for w in who):
        return None
    return who


def cull_present_test(e, env, chunk):
    """`count != 0`, `count > 0` or a bare `count` on a cull count -> its culled names (cull_names), else None."""
    e = C.unwrap(e)
    if e[0] == 'var':
        return cull_names(e, env, chunk)
    if e[0] != 'bin' or len(e[1]) != 3:
        return None
    v, op, r = C.unwrap(e[1][0]), e[1][1], C.unwrap(e[1][2])
    if v[0] != 'var' and r[0] == 'var':
        v, op, r = r, C._FLIP.get(op), v
    c = C.static(r, env, chunk)
    if op not in ('!=', '>') or c != 0 or isinstance(c, bool):
        return None
    return cull_names(v, env, chunk)


def cull_subtract(ins, env, chunk):
    """`v -= count` (BYTE/WORD/LONG-=) on a cull count -> (culled names, the action each standing copy runs:
    [] when _addsub leaves a static count below the caps as it is), else None. Pure: the caller drops v's static
    value (a runtime global from here on)."""
    if not ins.name.endswith('-=') or len(ins.args) != 2:
        return None
    v, amt = ins.args
    who = cull_names(amt, env, chunk)
    if not who or v[0] != 'var' or v[1] == 'gname' or tuple(C.unwrap(amt)[:3]) == tuple(v[:3]):
        return None
    key = C.var_key(v, chunk)
    cur = env.get(key)
    if isinstance(cur, int) and not isinstance(cur, bool) and cur < COUNT_CAP_MIN:
        return who, []
    name = C.var_name(v[1], v[2], chunk)
    if not name or key in env:              # a value the global may not hold (static, OPAQUE, STALE): as before
        return None
    return who, [f'IncrementGlobal("{name}","GLOBAL",-1)']


def cull_overrides(actions, who, acts):
    """`actions` with `ActionOverride(w,a)` for every a in `acts` put before each culled w leaves (the last
    `ActionOverride(w,DestroySelf())`, or MakeGlobal() for a stored w), or None when that is not in the list (a state
    boundary between)."""
    out = list(actions)
    for w in who:
        leave = f'ActionOverride({w},MakeGlobal())' if w in C.STORED_NAMES else f'ActionOverride({w},DestroySelf())' + C.CULLED
        i = next((i for i in range(len(out) - 1, -1, -1) if out[i] == leave), None)
        if i is None:
            return None
        out[i:i] = [f'ActionOverride({w},{a})' for a in acts]
    return out


def stores_field(val, env, chunk):
    """Is `val` a call of DS2 SET_FIELD on a scratch field?"""
    e = C.unwrap(val)
    return C.GAME == 'ds2' and e[0] == 'call' and e[1].name == 'REQUEST' and len(e[1].args) > 3 \
        and e[1].args[0] == ('num', 49) and C.static(e[1].args[2], env, chunk) in F49_SCRATCH


def set_call(val, env, chunk, ctx):
    """SET v = CLONE(..): the copies are made (their actions, gname[8] = the copy) and v = how many (GPL 47 tests
    `lnum[1] > 0` after it).
    SET v = GIVE(n, ..): the items are given and v = n, since GIVE never fails in the port (accum_effects), so a
    `v != n` branch that CLONEs the rest at the taker's feet folds away (GPL 229@0x15ae, Xarax's potions).
    -> (static value, actions, todo reason) or None when `val` is no such call."""
    e = C.unwrap(val)
    if is_count_creatures(e):
        return COUNT_CREATURES, [], None
    if stores_field(e, env, chunk):
        # GPL 68@0x0a81 `lnum[1] = REQUEST(49, gname[7], 25, lnum[1])`: the store, v = the objects it found
        acts, why = map_action(e[1], env, chunk, ctx)
        return (None if why else 1), acts, why
    if e[0] != 'call' or e[1].name not in ('CLONE', 'GIVE'):
        return None
    acts, why = map_action(e[1], env, chunk, ctx)
    if e[1].name == 'GIVE':
        if not isinstance(C.static(e[1].args[0], env, chunk), int):
            return None                       # the count is known only in the game: runtime.assign
        return (None if why else C.static(e[1].args[0], env, chunk)), acts, why
    # the copies made (DSUN.EXE DS2 file 0xf279 counts them, 0 for a count of 0 or an object that does not exist)
    count = C.static(e[1].args[1], env, chunk)
    return (None if why and not acts or not isinstance(count, int) else max(0, count) if acts else 0), acts, why


def ends_handler(ins, env, chunk, ctx) -> bool:
    """True when `ins` terminates the current GPL handler in DS1.

    In DS1's DSUN.EXE, TELEPORT(32766, region, x, y, 0) (`043D:1EAE` -> `7372:0857`) calls
    `gpl_disk_change_region` (`7155:1487`) when `region != current_region`, which calls
    `region_enter_scripts` (`039D:0000`) -> `gpl_run(region, 0, MAS)` (`043D:0001`). `gpl_run` is not
    re-entrant: it resets the single global GPL VM state (`3781:`) and loads `MAS <region>` into the
    shared code buffer (`3781:0255`), so the calling handler never resumes. Same-region party TELEPORTs
    place each member via `7372:06DF` without changing region and return normally.
    """
    if getattr(ctx, 'game', 'ds1') != 'ds1' or ins.name != 'TELEPORT':
        return False
    who, reg, x, y = ins.args[:4]
    if C.obj_ref(who, env, chunk) != 'Player1':
        return False
    r, tx, ty = (C.static(e, env, chunk) for e in (reg, x, y))
    return (isinstance(r, int) and isinstance(tx, int) and isinstance(ty, int)
            and r != ctx.region and ctx.has_region(r))


def _damage_amount(e, env, chunk):
    """Constant damage amount, or the expected value of RAND(n) / RAND(n)+k / k+RAND(n) (n, k constant)."""
    v = C.static(e, env, chunk)
    if isinstance(v, int):
        return v
    u = _unwrap(e)
    if u[0] == 'call' and u[1].name == 'RAND' and u[1].args:
        n = C.static(u[1].args[0], env, chunk)
        return max(1, n // 2) if isinstance(n, int) and n > 0 else None
    if u[0] == 'bin' and len(u[1]) == 3 and u[1][1] == '+':
        a, b = _damage_amount(u[1][0], env, chunk), _damage_amount(u[1][2], env, chunk)
        if isinstance(a, int) and isinstance(b, int):
            return max(1, a + b)
    return None


def _damage_actions(ins, env, chunk, ctx):
    """DAMAGE / PHYS_DAMAGE(who, amount) -> Kill(who) (>= 1000) or ApplyDamage(who, amount, 0). gname[6] of a door's
    USE handler is the member at the door (GPL 138@0x0249 'You hurt your shoulder', as in _award), not the door."""
    if tuple(ins.args[0][:3]) == ('var', 'gname', 6) and C.MINDS:
        oid = C.obj_id(ins.args[0], env, chunk)
        if oid is not None and abs(oid) not in C.MINDS:
            ins = gplir.Instr(ins.addr, ins.op, ins.name, [('var', 'gname', 5), *ins.args[1:]], ins.extra)
    # The falling rock rolls RAND(19) + 6 on impact. Let DSExpr evaluate it.
    debris = (C.GAME, chunk, ins.addr) == ('ds2', 188, 0x0562)
    amt = None if debris else _damage_amount(ins.args[1], env, chunk)
    if amt is None:
        from translate import fields
        acts = fields.damage_actions(ins, env, chunk, ctx)
        return (acts, None) if acts else ([], f'{ins.name} of a computed amount')
    if amt <= 0:
        return [], None
    act = (lambda w: f'Kill({w})') if amt >= 1000 else (lambda w: f'ApplyDamage({w},{amt},0)')
    if C.static(ins.args[0], env, chunk) == PARTY:
        return [act(f'Player{i}') for i in range(1, 7)], None
    who = _obj_ref(ins.args[0], env, chunk, ctx)
    if not who:
        from translate import fields
        acts = fields.damage_actions(ins, env, chunk, ctx)
        return (acts, None) if acts else ([], f'{ins.name} of a computed object')
    # Falling rock: gname[8] is the one actor tested by RANGE. Keep that target
    # through instances.expand_line, including the dying rock's area continuation.
    if C.GAME == 'ds2' and chunk == 188 and ins.addr in (0x0581, 0x05a0):
        return [act(who) + ' // range target'], None
    return [act(who)], None


@functools.lru_cache(None)
def _installed_flis():
    return fli2mve.installed(paths.DS2_DATA)


# DS1 GPL 47: the device's tenth roll and the successful leap through the
# flames. The area script consumes the selected destination once.
DEVICE_TRIPS = {(90, 70): 1, (17, 46): 2}


def map_action(ins, env, chunk, ctx):
    from translate import renameloop
    group = renameloop.orders(ins, chunk, ctx)
    if group is not None:
        return group, None
    acts, why = _map_action(ins, env, chunk, ctx)
    if env.get('_made'):
        _keep_made(acts, env, ctx)
    if why and not acts and '; no effect: ' not in why:
        from translate import byid
        done = byid.actions(ins, env, chunk, ctx, _map_action)
        if done is not None:
            return done, None
    return acts, why


# TRANSFORMs whose new creature a dialog knows to be there from then on (env['_made']), each behind a RANGE that found the
# old one: Ptar (GPL 47@0x0242). Not Dariya's (30@0x04b9): she would greet the party before it has come through the
# tunnel (task ds2-dariya-greets-in-tunnel)
KNOWN_MADE = frozenset({('ds2', 47, 0x0242)})
_LEAVES = re.compile(r'DestroySelf\(|Kill\(|Deactivate\(|LeaveArea')
_MOVES = re.compile(r'Move|Jump|Walk|Run')


def _keep_made(acts, env, ctx):
    """What a dialog knows of the creatures its path made by TRANSFORM (env['_made'], {(new, old or its start cell)})
    after the actions `acts`: one that is destroyed or stored is forgotten, one that is moved no longer stands where the
    old one did."""
    here = f'MoveGlobal("{ctx.region_area(ctx.region)}"'
    out = set()
    for new, old in env['_made']:
        for a in acts:
            if new not in a:
                continue
            if _LEAVES.search(a) or a.startswith('MoveGlobal(') and not a.startswith(here):
                break
            if _MOVES.search(a):
                old = None
        else:
            out.add((new, old))
    env['_made'] = frozenset(out)


def _map_action(ins, env, chunk, ctx):
    n = ins.name
    C.clobber_registers(ins.args, env)
    if ins.args and ins.args[0][0] == 'var' and (n.endswith('=') or n.endswith(('_INC', '_DEC'))):
        k = C.var_key(ins.args[0], chunk)       # the variable no longer is the item total it was set to
        if C.amount_step(ins, env, chunk):      # DS2: v = an amount per item handed over (core.COUNT_AMOUNTS)
            return [], None
        env.pop(f'_counted{k}', None)
        first = env.get(k) == 0 or C.GAME == 'ds1' and (chunk, ins.addr) == (157, 0x0c05)   # lnum[0]'s only sum
        held = env.pop(f'_count{k}', () if first else None)     # (): 0 so far
        if held is not None and n.endswith('+=') and C.count_var_add(*ins.args, held, env, chunk):
            return [], None
    if n == 'SEARCH':                      # a bare SEARCH (result unused; DS2 GPL 264 before a TAKE): no effect
        for k in C.REG_CLOBBERED_BY_CALLS:  # but may move gname[8], as SEARCH inside an expression does
            C.set_register(env, k, None)
        return [], None
    if n == 'SOUND':
        v = C.static(ins.args[0], env, chunk) if ins.args else None
        if isinstance(v, int):
            sid = 1 if v == 0 else v
            if sid in ctx.sounds:
                return [f'PlaySound("{ctx.sound_prefix}{sid:03d}")'], None
            return [], None                 # missing BVOC is silent in DS1
        return [], 'SOUND of a computed id'
    if n == 'MUSIC':
        v = C.static(ins.args[0], env, chunk) if ins.args else None
        if isinstance(v, int):
            idx = ctx.song_for_track(v)
            return ([f'PlaySong({idx})'], None) if idx else ([], None)
        return [], 'MUSIC of a computed id'
    if n == 'SETRECORD' and len(ins.args) == 2:
        r = (rename_actions(ins.args[0], ins.args[1], env, chunk)
             or mind_actions(ins.args[0], ins.args[1], env, chunk)
             or allegiance_field_actions(ins.args[0], ins.args[1], env, chunk, ctx))
        if r is not None:
            return r
        acts = (C.field86_set_actions(ins.args[0], ins.args[1], env, chunk, C.STALE)
                or C.scratch_set_actions(ins.args[0], ins.args[1], env, chunk, C.STALE if '_door' in env else C.OPAQUE))
        if acts is None:
            from translate import fields
            acts = fields.write(ins.args[0], ins.args[1], env, chunk, ctx, C.STALE if '_door' in env else C.OPAQUE)
        if acts is not None:
            return acts, None
    if n == 'SHOP':
        from translate import stores
        return stores.shop_action(ins, ctx)
    if n in ITEM_OPS:
        acts, why = ITEM_OPS[n](ins, env, chunk, ctx)
        if why:
            from translate import fields
            computed = fields.item_actions(ins, env, chunk, ctx)
            if computed is not None:
                return computed, None
        C.count_moved(env, acts)
        return acts, why
    if n in ENTITY:
        return _register(ins, env, chunk, ctx)
    if n == 'CLEAR_LOS':
        oid = owner_id(ins.args[0], ctx, env)
        who = C.obj_ref(C.unwrap(ins.args[0]), env, chunk) or ''
        if oid is None and (who.startswith('Player') or who == 'LastTrigger'):      # LastTrigger: bafbuild.gname_maps,
            #                                 the one who stepped on a move box (GPL 39@0x00c4)
            return [], None                 # a party member: the port registers no in-sight handler on one
            #                                 (_party_register: the originals' only clear themselves), so none to clear
        if oid is None and (C.GAME, chunk, ins.addr) == ('ds1', 176, 0x0505) and not (env.get('_owner') or (0, False))[1]:
            return [], 'CLEAR_LOS of a computed object; no effect: only the init of region 0B runs it (GPL 177@0x00b1), so ' \
                       'gname[6] is left from a region whose triggers are gone'
        if oid is None:
            return [], 'CLEAR_LOS of a computed object'
        return [f'SetGlobal("{trig_var("L", oid)}","GLOBAL",0)'], None
    if n == 'GETXY':
        if (ctx.game, chunk, ins.addr) == ('ds2', 45, 0x0614):
            # Magnolia's exit runs both on her no-orders and on the end of combat
            # (2975). It is her walk to (124,88) that ends with TELEPORT(4).
            C.set_register(env, C.REG_OTHER, '"DS4"', 4)
        if (C.GAME, chunk, ins.addr) in CLICKED_CELLS:          # gname[1..3] = the cell of the clicked copy
            src = CLICKED_CELLS[(C.GAME, chunk, ins.addr)][1]
            for k in C.GETXY_KEYS:
                env.pop(k, None)
            env.update({C.CELL_OF: 7, '_click_host': src, '_click_at': clicked_at_var(src)})
            return [], None
        if _static_object_id(ins.args[0], env, chunk) in getattr(ctx, 'no_ojff', ()):
            # an object with no OJFF never exists: the GETXY service (0x22ce6) finds nothing and leaves gname[1..3]
            # as they were (GPL 1@0x104e GETXY(3340) after TRANSFORM 560 -> 3340; ds2-clone-after-missing-getxy)
            return [], None
        env['getxy'] = env['_reg_getxy'] = _obj_ref(ins.args[0], env, chunk, ctx)  # gname[1..3] = that object's cell
        env['getxy_oid'] = env['_reg_getxy_oid'] = _order_oid(ins.args[0], env, chunk, ctx)
        for k in ('getxy_at', '_reg_getxy_at'):     # a creature this path made: the cell it was made on, or whose place
            env.pop(k, None)                        # it took. Kept past the next page, unlike _made: the globals of its
            if (at := dict(env.get('_made', ())).get(env['getxy'])):    # own cell stand still while the talk goes on
                env[k] = at
        if ctx.game == 'ds2' and env.get('_usewith_item') is not None \
                and owner_id(ins.args[0], ctx, env) == env['_usewith_item']:
            # the item used is in the user's pack, and no actor has its name: Zorani's shirt (GPL 74@0x125e) lies at his feet
            env['getxy'] = env['_reg_getxy'] = 'Player1'
            env['getxy_oid'] = env['_reg_getxy_oid'] = None
        src = C.unwrap(ins.args[0])           # which copy of a placed object: C.scenery_cell_formula
        env['getxy_near'] = env['_reg_getxy_near'] = \
            env.get(f'_reg{src[2]}_near') if src[0] == 'var' and src[1] == 'gname' else None
        if not env['getxy'] and other1_cell(chunk, ins.addr + ins.size, ctx):
            return [], None                   # read by the VIEW_CELL behind it; any other reader has its own TODO
        env.pop(C.CELL_OF, None)
        if not env['getxy']:
            # An object only the game knows by its id, and nothing tells Python where an actor stands. The statement does
            # nothing but fill gname[1..3]: each reader of the cell has its own TODO, but GOXY to the object's own cell
            env[C.CELL_OF] = src[2] if src[0] == 'var' and src[1] == 'gname' else -1
        if (ctx.game, chunk, ins.addr) == ('ds2', 29, 0x039c):
            # Ptar can move before "Ergo! Gorik!" (0479), even across a script/dialog cut.
            from translate import runtime
            saved = runtime.store('DSPTARX', ('var', 'gname', 1), env, chunk, ctx)
            if saved:
                return saved[0], None
        return [], None
    if n == 'TOGGLE_ACCUM':
        # opcode 0x0E negates the accumulator for the IF after it (GPL 96@0x02ef: STRING_COMPARE(lstr[0], "x"),
        # TOGGLE_ACCUM, IF: "Enter the passageway?" unless the handler set "x")
        env['accum'] = ('toggle', env.get('accum', ('num', 0)))
        env.pop('accumv', None)
        return [], None
    if n in ('BYTE_INC', 'WORD_INC', 'LONG_INC'):
        return _inc(ins, env, chunk, 1, ctx)
    if n in ('BYTE_DEC', 'WORD_DEC', 'LONG_DEC'):
        return _inc(ins, env, chunk, -1, ctx)
    if n in ('BYTE+=', 'WORD+=', 'LONG+='):
        return _addsub(ins, env, chunk, 1, ctx)
    if n in ('BYTE-=', 'WORD-=', 'LONG-='):
        return _addsub(ins, env, chunk, -1, ctx)
    if (acts := runtime_product(ins, env, chunk)) is not None:
        return acts, None
    if factor := C.batch_factor(ins, chunk):
        v = ins.args[0]
        key = C.var_key(v, chunk)
        name = C.var_name(v[1], v[2], chunk)
        if isinstance(env.get(key), int):
            env[key] *= factor
            return [f'SetGlobal("{name}","GLOBAL",{env[key]})'], None
        # Preserve the original unit price while adding four more copies.
        return ([f'SetGlobal("{MONEY_TMP}","GLOBAL",0)', f'AddGlobals("{MONEY_TMP}","{name}")']
                + [f'AddGlobals("{name}","{MONEY_TMP}")'] * (factor - 1)), None
    if n[:4] in ('BYTE', 'WORD', 'LONG') and n[4:] in ('*=', '/=', '&=', '|='):
        acts = _computed_step(ins, n[4], env, chunk, ctx)
        if acts is not None:
            C.clobber_registers(ins.args[1], env)
            _computed_done(ins.args[0], env, chunk)
            return acts, None
    if n == 'STRING_COPY':
        dst, src = ins.args
        v = C.static(src, env, chunk)
        if dst[0] == 'var' and dst[1] in ('gstr', 'lstr'):
            env[C.var_key(dst, chunk)] = v if isinstance(v, str) else None
            if C.is_speaker_name(src):                # DS1 GPL 166@0x0cc0, printed later: the name <CHARNAME> shows
                env[C.var_key(dst, chunk)] = C.SPEAKER_NAME
                return [f'SetTokenObject("{C.token_name(dst[1], dst[2], chunk)}",Player1)'], None
            if isinstance(v, str):
                acts = [f'SetToken("{C.token_name(dst[1], dst[2], chunk)}",{ctx.string_ref(v.strip())})']
                if dst[1] == 'lstr' and (var := C.string_test_var(dst[2], chunk)):
                    env.pop(f'_strt{chunk}_{dst[2]}', None)
                    acts.append(f'SetGlobal("{var}","GLOBAL",{C.string_test_value(dst[2], chunk, v)})')
                return acts, None
            u = _unwrap(src)
            if u[0] == 'field' and C.fpath(u) == (C.PLAYER_NAME_FIELD,):     # the name of an object
                from translate import fields
                who = fields.ref_of_base(u[1], env, chunk)
                if who:
                    acts = [f'SetTokenObject("{C.token_name(dst[1], dst[2], chunk)}",{who})']
                    if dst[1] == 'lstr' and (var := C.string_test_var(dst[2], chunk)):
                        env.pop(f'_strt{chunk}_{dst[2]}', None)
                        acts.append(f'SetGlobal("{var}","GLOBAL",0)')
                    return acts, None
            return [], 'string copy from a computed source'
        return [], 'string copy into a non-string target'
    if n == 'CHANGE_MONEY':
        v = C.static(ins.args[0], env, chunk)
        if isinstance(v, int):
            # GiveGoldForce (= CreatePartyGold), not GivePartyGold: GivePartyGold run by an actor (every dialog
            # NPC) gives at most that actor's own gold, and our CREs carry none.
            return ([f'GiveGoldForce({v})'] if v >= 0 else [f'TakePartyGold({-v})']), None
        if (acts := ds2req.robbery(env, chunk)) is not None:
            return acts, None
        row = C.amount_var(ins.args[0], env, chunk)
        acts = _money_global(row) if row else _money_computed(ins.args[0], chunk)
        if not acts:
            from translate import runtime
            got = runtime.store(MONEY_TMP, ins.args[0], env, chunk, ctx)
            acts = got and got[0] + _money_global(MONEY_TMP)
        return (acts, None) if acts else ([], 'money change not static')
    if n == 'AWARD':
        return _award(ins, env, chunk, ctx)
    if n in ('JOINPARTY', 'LEAVEPARTY'):
        who = C.obj_ref(ins.args[0], env, chunk)
        if who:
            return _who_actions(who, 'JoinParty()' if n == 'JOINPARTY' else 'LeaveParty()'), None
        return [], 'party join/leave of a computed object'
    if n == 'FIGHT':
        # DS1 0xacfb / DS2 0xd70c (ref/opends combat-flow.md §3): FIGHT only switches the turn-based engine
        # into combat mode (GSTATE[0x19] = 1) and starts combat music when a hostile is already in range; it
        # never changes any creature's allegiance (scripts call REQUEST(18, ...) beforehand). GemRB enters
        # combat automatically whenever an ENEMY sees a PC (DSCOMBAT), and dlgbuild/bafbuild already stop
        # execution at FIGHT.
        return [], None
    if n == 'TELEPORT':
        if (C.GAME, chunk, ins.addr) == ('ds2', 101, 0x058B) and env.get('_usewith_item') == 3222:
            # The pedestal's TAKE at 057e already consumed the carried bust. Only the ground placement
            # path (GPL 99@007c) needs to remove a pile. A live DS3222 mark here belongs to another bust.
            return [], None
        if (C.GAME, chunk, ins.addr) == ('ds1', 17, 0x05F6):
            # Tara's room (1C) has just one 1106, south of the fixed wind effect.
            import doors
            return [f'AmbientActivate("{doors.picture_name(1106)}",0)'], None
        if C.GAME == 'ds2' and (chunk, ins.addr) in TAKEN:
            return [f'SetGlobal("{taken_var(TAKEN[chunk, ins.addr])}","GLOBAL",1)'], None
        who, reg, x, y = ins.args[:4]
        r, tx, ty = (C.static(e, env, chunk) for e in (reg, x, y))
        if C.GAME == 'ds1' and r == 255 and who == ('name', 30029):
            # The genie's bottle has no actor or ground marker to put in storage.
            # GPL 62 and 66 use TAKE for a carried bottle, GPL 101 uses GIVE.
            return [], None
        if r is C.UNKNOWN and C.unwrap(reg)[:3] == ('var', 'gname', C.REG_REGION) and isinstance(tx, int) \
                and isinstance(ty, int):
            r = ctx.region                        # "this region": GPL 301@0x0756, the gate guard's place in his own
        w = C.obj_ref(who, env, chunk)
        slab =C.slab_of(w or f'"DS{_static_object_id(who, env, chunk)}"') if r == 255 else None
        if slab is not None:                      # GPL 189@0x0147: the stone is in lnum[0]
            return slab_actions(slab, False), None
        if r == 255 and w and w != 'Player1':     # region 255 = storage: out of play unless it comes back
            oid = owner_id(who, ctx, env)
            # GPL 99's encounter cleanup: the name reaches one runtime copy, the rest go at re-entry
            from translate import encounters
            left = encounters.cleanup_actions(ctx, env, chunk, oid)
            if oid is not None and oid not in ctx.returning:
                return left + _who_actions(w, 'DestroySelf()'), None
            if oid is not None:
                # it comes back later (some TELEPORT moves it into a real region): hide it in place.
                # GemRB Deactivate = Scriptable::Hide (not drawn, no scripts); Activate below brings it back.
                # MakeGlobal first (Game::AddNPC): GetScriptableFromObject finds a global actor from any area
                # (FindNPC), so a return run by another area's script or dialog reaches it. The object runs both
                # itself, in order: a hidden actor may never run a MakeGlobal queued on it.
                return left + _who_actions(w, 'MakeGlobal()') + _who_actions(w, 'Deactivate(Myself)'), None
            speakers = w == 'Myself' and (C.DIALOG_SPEAKERS or C.DIALOG_ENTRY and _clicked_by(ctx.g, *C.DIALOG_ENTRY[:2])) or ()
            if speakers and not any(o in ctx.returning for o in speakers):
                # a talk of several objects: whichever it is, it leaves for good (the Ruby on DS2's rocks 5006-5009,
                # GPL 188@0x10f4)
                return left + ['DestroySelf()'], None
            return [], 'TELEPORT to region 255 (storage) of an object that comes back later'
        if isinstance(r, int) and isinstance(tx, int) and isinstance(ty, int) and w and ctx.has_region(r):
            # in the region's coordinates; build_ds2.room_scripts sends it to a room with an area of its own
            area, px, py = ctx.point(r, tx, ty)
            if w == 'Player1':
                # beside a latched move trigger (the temple's door, GPL 218@0x07ba) the others arrive two cells further
                # from it: on one point GemRB pushes the last one aside, Player1 into the box, and its question opens
                _a, fx, fy = ctx.point(r, *movelatch.clear_of(ctx.g, ctx.game, r, tx, ty))
                env.pop(C.BOX_CELLS, None)            # no longer in the box that started the dialog
                if C.GAME == 'ds1' and chunk == 47 and r == 0x27 and (tx, ty) in DEVICE_TRIPS:
                    return [f'SetGlobal("DS47TRIP","MYAREA",{DEVICE_TRIPS[tx, ty]})'], None
                return [f'ActionOverride(Player{i},LeaveAreaLUA("{area}","",[{x}.{y}],0))'
                        for i, x, y in [(1, px, py)] + [(i, fx, fy) for i in range(2, 7)]], None
            # an object a storage TELEPORT may have hidden (Deactivate above) is shown again first
            # and moved by MoveGlobal even into the script's own area: it may be stored in another area
            # (JumpToPoint keeps an actor on its own map).
            back = owner_id(who, ctx, env) in ctx.returning
            show = [f'Activate({w})'] if back else []
            return show + (_who_actions(w, f'JumpToPoint([{px}.{py}])')
                           if area == ctx.region_area(ctx.region) and not back else
                           [f'MoveGlobal("{area}",{w},[{px}.{py}])']), None
        # the party goes to the cell (or one up to 2 away) that GETXY just read from an object of this region:
        # beside it (GPL 73@0x06cc, @0x0860)
        off = [_cell_offset(e, v) for e, v in zip((x, y), CELL)]
        if w == 'Player1' and r == ctx.region and None not in off and max(map(abs, off)) <= 2 \
                and re.fullmatch(r'"DS\d+"', env.get('getxy') or ''):
            return [f'ActionOverride(Player{i},JumpToObject({env["getxy"]}))' for i in range(1, 7)], None
        to = ctx.region if C.unwrap(ins.args[1]) == ('var', 'gname', C.REG_REGION) else r
        if isinstance(to, int) and w and ctx.has_region(to):
            from translate import runtime
            area, name = ctx.region_area(to), runtime.walker(w, env, ctx)
            if w == 'Player1':
                moves = [f'ActionOverride(Player{i},LeaveAreaLUA("{area}","",[@],0))' for i in range(1, 7)]
                acts = name and runtime.orders(x, y, moves, env, chunk, ctx, to)
            else:
                # The creature moves itself to the point in its variable. Not an order from Python (runtime.orders):
                # while the party arrives, that one goes to the area it leaves (GPL 11's creature 114). Not named in
                # the action either: GemRB moves the sender when the creature is not there.
                oid = owner_id(who, ctx, env)
                kept = f'DSTO{oid}'
                acts = name and oid is not None and to == ctx.region \
                    and runtime.keep_point(kept, x, y, env, chunk, ctx)
                if acts:
                    acts = acts + [f'ActionOverride({name},MoveToSavedLocation("{kept}","GLOBAL"))']
                    if oid in ctx.returning:          # shown again and on this map first: storage hides it anywhere
                        px, py = ctx.point(to, 0, 0)[1:]
                        acts = [f'Activate({w})', f'MoveGlobal("{area}",{w},[{px}.{py}])'] + acts
            if acts:
                return acts, None
        pile = C._field_oid(('special', 0x27), env) if r == 255 and (C.GAME, chunk, ins.addr) in PILE_GONE else None
        if pile in PILE_GONE.get((C.GAME, chunk, ins.addr), ()):
            return [f'SetGlobal("{clicked_gone_var(pile)}","GLOBAL",1)'], None
        if w is None and (r == 255 or to == ctx.region):    # who it is, only the game knows
            from translate import runtime
            acts = runtime.store_away(who, env, chunk, ctx, loop_ids(who, chunk, ins.addr, ctx)) if r == 255 else \
                runtime.jump(who, x, y, env, chunk, ctx)
            if acts:
                return acts, None
        if (C.GAME, chunk, ins.addr) == ('ds1', 109, 0x0818):
            return [], 'teleport of the item used; no effect: it is for a seed used off the ground, and the port uses items ' \
                       'from a pack only, where the TAKE ahead (GPL 109@0x0804) finds it'
        return [], 'teleport with computed/unknown destination'
    if n == 'CREATE_TALKTO_TRIGGER':
        off, ch, who = ins.args
        o, c = C.static(off, env, chunk), C.static(ch, env, chunk)
        w = C.obj_ref(who, env, chunk)
        if isinstance(o, int) and isinstance(c, int) and w:
            d = ctx.request_dialog(c, o)
            return _who_actions(w, f'SetDialog("{d}")'), None
        return [], 'dynamic talk trigger'
    if n in ('CREATE_MOVE_TILE_TRIGGER', 'CREATE_MOVE_BOX_TRIGGER') and chunk < 1000:    # 1000+: MAS (bafbuild.cid)
        return movelatch.sets(ctx, chunk, ins.addr, ins)
    if n == 'CLONE':
        # CLONE(object, count, x, y, ?, ?): `count` copies of the object at cell (x, y)
        oid, count = _static_object_id(ins.args[0], env, chunk), C.static(ins.args[1], env, chunk)
        named = _unwrap(ins.args[0])
        if oid is None and named[0] == 'call' and named[1].name == 'NUMTONAME' \
                and C.static(named[1].args[0], env, chunk) == 0:
            return [], None                 # a variable never set (idvars.pick): no game has an OJFF 0, nothing made
        if oid is not None and not isinstance(count, int) and not C.item_res(oid):
            from translate import runtime
            acts = runtime.copies(ctx.creature(oid), *ins.args[1:4], env, chunk, ctx)
            if acts is not None:
                C.set_register(env, C.REG_OTHER, f'"{C.obj_script_name(oid)}"', oid)
                if env.get('_gone'):
                    env['_gone'] = env['_gone'] - {f'"{C.obj_script_name(oid)}"'}
                return new_copy(oid, ctx) + acts, None
        if oid is None and named[0] == 'call' and named[1].name == 'NUMTONAME':
            from translate import idvars, runtime
            var = _unwrap(named[1].args[0])
            ids = idvars.VALUES.get(C.var_key(var, chunk), ()) if var[0] == 'var' else ()
            if ids and all(o > 0 and o in C.MINDS for o in ids):     # a creature, one of a few (GPL 184@0x04f0: 422 or 423)
                acts = runtime.copies_of(var, *ins.args[1:4], env, chunk, ctx)
                if acts is not None:
                    new = [a for o in sorted(ids) if ctx.creature(o) for a in new_copy(o, ctx)]
                    C.set_register(env, C.REG_OTHER, None)
                    env[f'_reg{C.REG_OTHER}_var'] = tuple(var[:3])
                    return new + acts, None
        if oid is None or not isinstance(count, int):
            return [], 'CLONE of a computed object/count'
        if count < 1:                       # DSUN.EXE tests before the first copy (DS2 file 0xf28b): nothing made,
            return [], None                 # and "other" stays. GPL 5@0x04cf on Easy (REQUEST(21) = 0)
        import doors
        if ctx.game == 'ds2' and oid in doors.SLABS.get(ctx.region, ()) and \
                doors.slab_cells(ctx.region, oid)[0] == tuple(C.static(a, env, chunk) for a in ins.args[2:4]):
            return slab_actions(oid, True), None        # (GPL 188 also puts copies of 5129 and 5130 elsewhere)
        if C.item_res(oid) and oid not in getattr(ctx, 'no_ojff', ()):
            who = _at_player(ins.args[2], ins.args[3], env, chunk)
            if who:                         # a new item at the player's own cell: into the pack (or at the feet)
                C.set_register(env, C.REG_OTHER, None)
                if oid in C.FIELD7_CHARGED:         # the copy is "other": GPL 165@0x055e sets its counter
                    C.set_register(env, C.REG_OTHER, None)
                    env[f'_regid{C.REG_OTHER}'] = oid
                if C.GAME == 'ds2' and (C.item_res(oid),) == C.VOUCHER:
                    env['_voucher_to'] = who        # GPL 76@0x1d98 sets the quantity of this copy next
                return [f'GiveItemCreate("{C.item_res(oid)}",{who},0,0,0)'] * max(1, count), None
        acts, why = _create_at(ctx.creature(oid), ins.args[2], ins.args[3], env, chunk, ctx)
        if acts and (C.GAME, chunk, oid) == ('ds1', 1010, 259):
            # MAS 10 replaces the Fields serf. His old FOLLOW would block the new
            # copy's NOORDERS farewell (GPL 130@04ca) in White Sands.
            acts.insert(0, f'SetGlobal("{C.order_var(oid)}","GLOBAL",0)')
        # the copy becomes "other" (gname[8]). Its CRE has the original's script name, so the reference also
        # reaches placed objects of that name. Not set when the copy is not created: the placed ones would
        # act in its place.
        C.set_register(env, C.REG_OTHER, None if why and not acts else f'"{C.obj_script_name(oid)}"', oid)
        if env.get('_gone'):                # a copy brings a transformed object back (TRANSFORM)
            env['_gone'] = env['_gone'] - {f'"{C.obj_script_name(oid)}"'}
        return (new_copy(oid, ctx) if acts else []) + acts * max(1, count), \
            why and f'CLONE of object {oid}: {why}'
    if n == 'GETPARTY' and C.static(ins.args[0], env, chunk) == 9999:
        # GPL 132@0x16ff, the call alone: its result goes nowhere (lnum[0] stays 9999, so the loop round it ends at
        # once); it only makes the first member "other"
        C.set_register(env, C.REG_OTHER, 'Player1')
        return [], None
    if n == 'SET_OTHER' and (src := notes_clicked(ins, env, chunk)) is not None:
        del env['_click_owner']
        acts, why = _map_action(ins, env, chunk, ctx)
        env['_click_owner'] = src
        return [f'SaveObjectLocation("GLOBAL{clicked_at_var(src)}","",Myself)'] + acts, why
    if n == 'SET_OTHER':                    # gname[12] =the (first) object matching the argument
        who = _obj_ref(ins.args[0], env, chunk, ctx)
        oid = owner_id(ins.args[0], ctx, env)
        if who is None and oid is None and isinstance(oid := C.obj_id(ins.args[0], env, chunk), int) and oid > 0:
            who = f'"{C.obj_script_name(oid)}"'    # the chest whose handler this is (GPL 325@0x0716), as name(-oid)
        if not who:
            from translate import byid
            reg = byid.register(ins.args[0])
            if reg == C.REG_OTHER1 and not env.get(f'_reg{reg}'):
                return [], None                 # SET_OTHER(gname[12]) (GPL 246@0x0454): it stays what it is
            ids = byid.held(chunk, ins.addr, reg, ctx) if reg else ()
            if len(ids) == 1 and isinstance(next(iter(ids)), tuple):        # CLONE or RANGE of NUMTONAME(v)
                from translate import runtime
                got = runtime.store(C.OTHER1_GLOBAL, next(iter(ids)), env, chunk, ctx)
                if got is not None:
                    C.set_register(env, C.REG_OTHER1, None)
                    return got[0], None
            elif len(ids) == 1 and byid.ANY not in ids:
                oid, = ids
                who = f'"{C.obj_script_name(oid)}"'
        C.set_register(env, C.REG_OTHER1, who, oid)
        src = C.unwrap(ins.args[0])
        if who and src[0] == 'var' and src[1] == 'gname' and env.get(f'_reg{src[2]}_near'):
            env[f'_reg{C.REG_OTHER1}_near'] = env[f'_reg{src[2]}_near']   # the nearest match (RANGE)
        # gname[12] is VM state that no handler entry resets (dsun-exe-reference "Trigger lists" sets only
        # 0x363-0x367): a later script may test it, so the object id also goes to a runtime global (0: an
        # object the translator cannot name). core.field_formula reads it when no static value reaches a test.
        oid = oid if isinstance(oid, int) and not isinstance(oid, bool) and oid > 0 else 0
        if not oid and who == 'Myself' and len(C.DIALOG_SPEAKERS) > 1:
            # a talk of several creatures: the speaker's id is in his stat (tools/objid.py)
            return [f'GetStat("GLOBAL{C.OTHER1_GLOBAL}",Myself,{objid.STAT})'], None
        return [f'SetGlobal("{C.OTHER1_GLOBAL}","GLOBAL",{oid})'], None if who else 'SET_OTHER of a computed object'
    if n == 'REQUEST':
        code = C.static(ins.args[0], env, chunk)
        if getattr(ctx, 'game', 'ds1') == 'ds2' and code != 39:     # 39 (TRANSITION_LINE) is mapped below
            r = ds2_request(code, ins, env, chunk, ctx)
            if r is not None:
                return r
        if code == 9:                      # TRANSFORM: replace the object with OJFF a (b != 0: at its start)
            if (C.GAME, chunk, ins.addr) == ('ds1', 137, 0x34b):      # the weapon that broke on the sewer grate (gpl._GRATE)
                from translate import fields, runtime as R
                enc = R._Encoder(env, chunk, ctx)
                ref = fields.ref_of(enc, ('var', 'gname', 5))
                if ref is not None:
                    return R._call(enc, f'snap({fields.doer(enc, ref)},3)', ctx), None
            if (C.GAME, chunk, ins.addr) == ('ds2', 46, 0x052e):
                # The dialog call starts inside RANGE(..., 3510) < 900 (0x051e).
                # OTHER is the rock, even when the area script only inherited Ptar as owner.
                C.set_register(env, C.REG_OTHER, '"DS3510"', 3510)
            who, oid = _obj_ref(ins.args[1], env, chunk, ctx), _static_object_id(ins.args[2], env, chunk)
            if (C.GAME, chunk, ins.addr) == ('ds2', 91, 0x0a65):
                return [f'SetGlobal("{NICHE}","GLOBAL",0)', f'AddGlobals("{NICHE}","{C.var_name("lnum", 1, chunk)}")'], None
            if opens_clicked(ins) and env.get('_click_owner') is not None:
                return _transform_clicked(env['_click_owner'], oid, env, ctx), None
            if ins.args[1][0] == 'name' and oid is not None and item_swap(ins.args[1][1], ctx) == oid:
                return [f'SetGlobal("{swap_var(ins.args[1][1])}","GLOBAL",1)'], None
            src = C.obj_id(ins.args[1], env, chunk)
            if getattr(ctx, 'in_dialog', False) and isinstance(src, int) and oid is not None and \
                    ('W', src) in ctx.handlers and not ctx.placed_actor(src) and src not in ctx.templates and \
                    oid in point_turns(src, chunk, ctx):
                ctx.creature(oid)
                return [f'SetGlobal("{turn_var(src)}","GLOBAL",{oid})'], None
            named = ins.args[1][0] == 'name'
            if env.get('_usewith_point') is not None and env.get('_click_point') is None \
                    and C.obj_id(ins.args[1], env, chunk) == env['_usewith_point'] and \
                    (named or any(_unwrap(ins.args[1])[:3] == ('var', 'gname', reg) and not env.get(f'_reg{reg}_near')
                                  for reg in (7, C.REG_OTHER))):
                # the bust an item is used on (GPL 101@0x05f5), the switch's place by its name (3312, GPL 1@0x0699), or
                # the dying plant as gname[7] (4420, GPL 63@0x08c3: registered before its item; else obj_id gives the
                # item): an info point, which no ActionOverride reaches. It runs this handler: the new object stands on
                # its spot, and the point takes no more clicks, or hands them to a new object that can be used
                if oid is None:
                    return [], 'TRANSFORM of an info point into a computed object'
                C.set_register(env, C.REG_OTHER, f'"{C.obj_script_name(oid)}"', oid)
                return _made_at_point(env['_usewith_point'], oid, ctx), None
            if who and oid is not None:
                # at the object's current place; "at its start" (b != 0) is the same unless it moved
                if who == 'Myself':
                    env['_transformed_self'] = True
                else:
                    # the object is gone for the rest of this walk: a later RANGE to it is 999 (core.range_formula).
                    # GPL 256@0x037d transforms 562 and calls 245@0x04ed, which calls 256 again while 562 is near:
                    # in DS the second call finds no 562; unknown, it recursed to MAX_CALLS (DS438 10 MB)
                    env['_gone'] = (env.get('_gone') or frozenset()) | {who}
                # the new object becomes "other" (gname[8]), as with CLONE; its CRE has the script name DS<oid>.
                # A target with no OJFF is never made, and DSUN.EXE leaves OTHER as it was (GPL 237: the CLONE
                # of 444 after TRANSFORM 456 -> 2205 lands at the previous OTHER; ds2-clone-after-missing-getxy)
                grate = (C.GAME, chunk, ins.addr, oid) == ('ds2', 313, 0x077e, 5870)
                if oid not in getattr(ctx, 'no_ojff', ()):
                    new = f'"{C.obj_script_name(oid)}"'
                    if grate:
                        # OTHER at 078c and 07a0 is the new grate, in every
                        # dialog that calls the shared search routine.
                        new = '"DS5870_7"'
                    env['_gone'] = (env.get('_gone') or frozenset()) - {new}
                    if (C.GAME, chunk, ins.addr) in KNOWN_MADE and getattr(ctx, 'in_dialog', False) and who != 'Myself':
                        # ... and is there for the rest of this walk (core.range_formula), on the old one's cell
                        # or its start (GETXY above): the transition that makes it is chosen before it exists
                        at = ctx.start_cell(ctx.region, src) if C.static(ins.args[3], env, chunk) else None
                        env['_made'] = frozenset(m for m in env.get('_made', ()) if m[0] != new) | {(new, at or who)}
                    C.set_register(env, C.REG_OTHER, new, oid)
                point = env.get('_click_point')
                if point is not None and who == f'"{C.obj_script_name(point)}"':
                    # the placed object whose info point runs this handler (bafbuild scenery_click): no actor to
                    # replace. The new object is made at its feet (the point's launch position) and this point, one
                    # placement, takes no more clicks; the new creature has its own handlers
                    return _made_at_point(point, oid, ctx), None
                spot = _idle_scenery(C.obj_id(ins.args[1], env, chunk), oid, env, ctx)
                if spot is not None:
                    return _made_of_idle(env['_owner'][0], oid, spot, ctx), None
                acts = _transform_contents(ins.args[1], oid, env, chunk, ctx) or _speaker_order(ins, who, env, ctx)
                if acts:
                    return acts, None
                tomb = re.fullmatch(r'"DS(\d+)"', who) if '_placed' in env and (
                    C.GAME == 'ds1' or (chunk == 8 and ins.addr in (0x03d3, 0x0413))) else None
                if tomb and not ctx.placed_actor(int(tomb[1])):
                    # a tomb (1358, 1359 at GPL 104@0x04d1): a door, no actor that could make the creature at its place.
                    # The open tomb stays. 1358 is placed three times: one TRANSFORM replaces one object (the scripts loop
                    # to replace all, GPL 119@0x0ff2), taken as the first the region lists. DS2: only the door 1343, out
                    # of which a guard 418 comes when the Lord Warrior is gone; its other doors: not checked
                    src = int(tomb[1])
                    cells = env['_placed'](src)
                    if cells and ctx.door(src) is not None:
                        x, y = cells[0]
                        acts, err = _create_at(ctx.creature(oid), ('num', x), ('num', y), env, chunk, ctx)
                        if C.GAME == 'ds2' and src == 1343 and not err:
                            acts.append('SetGlobal("DS1343GONE","GLOBAL",1)')
                        return acts, err
                # run create through ActionOverride on `who` so instances.py expands it across every placed
                # instance (matching DestroySelf) and non-existent instances do nothing instead of falling
                # back to Sender->Pos in GemRB's CreateCreatureCore. On the sender itself GemRB appends the
                # override behind the rest of the response: instances.self_create_first makes it plain when that is
                # safe (transform-queue-order)
                cre = ctx.creature(oid)
                if grate:
                    cre = 'D2G05870'
                return _who_actions(who, f'CreateCreatureObjectOffset("{cre}",Myself,[0.0])') + \
                    _who_actions(who, 'DestroySelf()'), None
            src = env.get('_click_owner')
            if src is None and C.GAME == 'ds2' and env.get('_owner') and not env['_owner'][1] and \
                    not ctx.placed_actor(env['_owner'][0]):
                # units of the disguised Ptar's handlers (445, region 01) whose object is not known
                src = env['_owner'][0]
                return [f'SetGlobal("{trig_var("N", src)}","GLOBAL",0)'] + _transform_clicked(src, oid, env, ctx), None
            if oid is not None and src is not None and _unwrap(ins.args[1])[:3] in (('var', 'gname', 6),
                                                                                   ('var', 'gname', 7)):
                return _transform_clicked(src, oid, env, ctx), None
            return [], 'TRANSFORM of a computed object'
        if code == 2:                       # SET_DOOR(door, a): a = 0 opens, 1 closes (forced: locks don't matter)
            oid = _static_object_id(ins.args[1], env, chunk)
            door = ctx.door(oid) if oid is not None else None
            a = C.static(ins.args[2], env, chunk)
            if door and a in (0, 1):
                return door_actions(door, a == 0), None
            if door and a == 4 and ctx.game == 'ds2':
                # DSUN.EXE ovr 0x68850+0xde6: any a but 0 marks the door closed (bit 0), but only bits 0-1 of `a`
                # shut it. With 4 a door that was closed plays its opening frames and frees its cells (+0xfc5 tests
                # bit 0 of a), one that was open stays as it is: open either way (GPL 88@0x0060 after a = 1)
                return door_actions(door, True), None
            if (chunk, oid) in NO_SUCH_DOOR:
                return [], f'SET_DOOR on object {oid}; no effect: {NO_SUCH_DOOR[chunk, oid]}'
            if oid is not None and door is None:
                return [], f'SET_DOOR on object {oid}, which is no ARE door (an actor or not placed)'
        if code == 5:                       # TOGGLE_STATE on a toggle door (arena pen gate 2059)
            if (done := toggles.found(ins, chunk, ctx)) is not None:
                return done, None
            oid = _static_object_id(ins.args[1], env, chunk)
            if oid is None:                 # gname[8] of an object-trigger handler or after RANGE, ...
                oid = C.obj_id(ins.args[1], env, chunk)
            if oid is None:
                oid = toggles.object_at(ins, chunk)
            if oid is None:
                oid = owner_id(ins.args[1], ctx, env)
            if oid not in toggles.CLICK_SITES.get((C.GAME, chunk, ins.addr), (oid,)):
                oid = None                  # a RANGE that found nothing leaves gname[8] alone (GPL 124@0x032a: 548)
            if oid is None:
                done = toggles.request(ins, chunk, ctx)
                if done:
                    return done
            door = ctx.door(oid) if oid is not None else None
            who = _obj_ref(ins.args[1], env, chunk, ctx) if oid is not None and door is None else None
            if who and oid == owner_id(('var', 'gname', 6), ctx):
                # the object running the handler toggles itself (a lava bubble 2006 the pick is used on, placed 49
                # times): Myself in its own script, not a name every copy shares. Without env: gname[6] of the path
                # is who used or attacked it, this asks for the handler's owner
                who = C.GNAME_OBJECT.get(6) or who
            if who and ctx.toggle_actor(oid):
                # an actor (a creature-hosted object, or one a script creates): its toggled picture is a second
                # animation 0x8000 above its own (actors.ActorBuilder.build_toggled). GemRB masks the animation
                # id to 16 bits (Actor::SetAnimationID), so adding -0x8000 flips between the two with no state to
                # test: 0x7xxx -> 0xFFFFFxxx (0xFxxx) -> 0xFFFF7xxx (0x7xxx) -> ... Adding +0x8000 would not: the
                # stat is clamped to 65535 unless negative as signed (Actor::ClampStat). ChangeStat takes its
                # target itself, so no ActionOverride clears the actor's queue
                one = C.GAME == 'ds2' and chunk == 319 and ins.addr == 0xbf
                return [f'ChangeStat({who},{ANIMATION_ID_STAT},{TOGGLE_ANIM_ADD},1)' + (' // range target' if one else '')], None
            if oid is not None and door is None and oid not in ctx.toggle_sets()[0]:
                # no second resting picture (no SCMD toggle sequence, or it ends on the rest frame: 62, 2257,
                # 1108, 1252): DS plays the sequence once and sets object flag 0x40, which no GPL reads (the one
                # BITSNOOP(.., 64) tests gnum[32]), so only the passing animation is lost
                return [], None
            if door and door.toggle and not door.cells:
                # toggled scenery (a hidden door, doors.region_doors): a response can't test its state, so ask the
                # area script, which opens or closes it by OpenState (toggles.blocks)
                return toggles.of_door(ins, chunk, oid, door, ctx, env), None
            if door and door.toggle:
                # the direction comes from the BLOCK/UNBLOCK_CELL on its cells that follows (no state branch
                # in a response); a toggle without one does nothing
                env['door_toggle'] = door
                env.pop('door_toggled', None)
                return [], None
            return [], (f'TOGGLE_STATE of object {oid}, which is no door, scenery or creature here' if oid is not None else
                        'TOGGLE_STATE of a computed object')
        if code in (10, 11):                # BLOCK_CELL / UNBLOCK_CELL(who, x, y)
            door = env.get('door_toggle')
            x, y = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
            if (ins.args[2], ins.args[3]) == CELL and (at := new_copy_cell(ins, chunk, ctx)):
                x, y = at
            elif code == 11 and not (isinstance(x, int) or isinstance(y, int)) and (chunk, ins.addr) in OWN_CELL_FREE \
                    and _axis_offset(ins.args[2], 0, env, chunk) == 0 == _axis_offset(ins.args[3], 1, env, chunk) \
                    and env.get('getxy') in ('Myself', f'"{C.obj_script_name((env.get("_owner") or (0,))[0])}"'):
                return [], f'{_REQ[code][0]}: {_REQ[code][1]}; no effect: {OWN_CELL_FREE[chunk, ins.addr]}'
            if door and isinstance(x, int) and isinstance(y, int) and \
                    any(abs(x - cx) <= 1 and abs(y - cy) <= 1 for cx, cy in door.cells):
                if env.get('door_toggled') == code:
                    return [], None         # the toggle's other cells
                env['door_toggled'] = code
                return door_actions(door, code == 11), None
            if isinstance(x, int) and isinstance(y, int) and is_slab_cell(ctx.region, x, y, ctx):
                return [], None
            # any other cell: a hidden cell door (rgn2area.add_cell_doors)
            if isinstance(x, int) and isinstance(y, int) and 0 <= x < 128 and 0 <= y < 98 and \
                    ctx.region is not None and ctx.has_region(ctx.region):
                key = (ctx.region, x, y)
                env['cell_ops'] = frozenset(p for p in env.get('cell_ops', ()) if p[0] != key) | {(key, code == 11)}
                return door_actions(ctx.cell_door(ctx.region, x, y), code == 11), None
        if code in (12, 13):                # BLOCK_SIGHT / UNBLOCK_SIGHT(who, x, y)
            door = env.get('door_toggle')
            x, y = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
            if door and isinstance(x, int) and isinstance(y, int) and \
                    any(abs(x - cx) <= 1 and abs(y - cy) <= 1 for cx, cy in door.cells):
                return [], None             # covered by the toggle door
            if isinstance(x, int) and isinstance(y, int) and 0 <= x < 128 and 0 <= y < 98 and \
                    ctx.region is not None and ctx.has_region(ctx.region):
                import doors
                import region
                if ctx.game == 'ds2' and code == 13 and (x, y) in region.SEE_THROUGH.get(ctx.region, ()):
                    return [], None         # built see-through (region.Region)
                if ctx.game == 'ds2' and (x, y) in doors.SIGHT_ONLY.get(ctx.region, ()):
                    return door_actions(ctx.cell_sight(ctx.region, x, y), code == 13), None
                if ((ctx.region, x, y), code == 13) in env.get('cell_ops', ()):
                    ctx.cell_sight(ctx.region, x, y)
                    return [], None         # paired with BLOCK/UNBLOCK_CELL: opaque cell door covers both
                return [], 'BLOCK/UNBLOCK_SIGHT without BLOCK/UNBLOCK_CELL (GemRB doors cannot block sight alone)'
        if code == 18:                      # SET_ALLEGIANCE(who, a): combat-record allegiance of the matches
            who, a = _obj_ref(ins.args[1], env, chunk, ctx), C.static(ins.args[2], env, chunk)
            if who and isinstance(a, int):
                oid = owner_id(ins.args[1], ctx, env)
                if who == env.get('_reg6') == 'Player1' and allegiance_ea(a, ctx.game) == 255:      # ENEMY
                    # a party member stays the player's: the creature he attacked turns on him instead (DS2 warrior
                    # 123: GPL 23@0x005b is written for a creature that turns hostile, its sight handlers share it)
                    who, oid = C.GNAME_OBJECT.get(7), owner_id(('var', 'gname', 6), ctx)
                    if who is None or oid is None:
                        return [], 'SET_ALLEGIANCE of a party member to the enemy'
                if ctx.game == 'ds2':
                    if oid is None:         # NUMTONAME(gnum[31]) of a known group (GPL 29@0x0622)
                        oid = _static_object_id(ins.args[1], env, chunk)
                    return ds2_set_allegiance(who, oid, a, ctx), None
                return set_allegiance(who, oid, allegiance_ea(a), ctx), None
            return [], 'SET_ALLEGIANCE of a computed object/allegiance'
        if code == 15:                      # MOVE_CURSOR (DS pointer mode)
            if C.GAME == 'ds1' and (chunk, ins.addr) == (C.SHOT_CHUNK, C.SHOT_STOP):
                return [f'ClearActions(Player{p})' for p in C.PARTY_SLOTS], None     # one shot a turn, see SHOT_STOP
            return [], None
        if code == 16:                      # MUSIC_LEVEL(who, level, ?): XMIDI intensity section
            lvl = C.static(ins.args[2], env, chunk) if len(ins.args) > 2 else None
            if isinstance(lvl, int) and lvl > 0:
                idx = ctx.song_for_level(lvl)
                if idx:
                    return [f'PlaySong({idx})'], None
            return [], None                 # level 0 or dynamic level leaves music as is
        if code in (1, 4):                  # REST_RAISE / REST: the party rests (fire pits)
            # GemRB's rest does not raise the dead; DS's fallen (status 2/3) are at 0 HP, dead in GemRB. REST_RAISE
            # (1: the Wyrm's healing chamber, the Genie, the Druid) raises each fallen PC first with the free
            # raise spell (spells.FREE_RAISE: opcode 32, no CON loss), then the rest heals them (task
            # raise-dead-con-loss)
            raise_all = [f'ApplySpellRES("DSRAISEF",Player{k})' for k in range(1, 7)] if code == 1 else []
            return raise_all + ['RestParty()'], None
        if code == 17:                      # PLACE_OBJECT(-who, x, y): a one-shot effect object at cell (x, y)
            oid = _static_object_id(ins.args[1], env, chunk)
            if not isinstance(oid, int) or oid <= 0:
                return [], 'PLACE_OBJECT of a computed object'
            eff = ctx.effect(oid)
            dx, dy = _cell_offset(ins.args[2], CELL[0]), _cell_offset(ins.args[3], CELL[1])
            if dx is not None and dy is not None and not env.get(C.CELL_OF):
                return [f'CreateVisualEffectObject("{eff}",{_getxy(env) or "Player1"})'], None
            tx, ty = C.static(ins.args[2], env, chunk), C.static(ins.args[3], env, chunk)
            if isinstance(tx, int) and isinstance(ty, int) and ctx.has_region(ctx.region):
                _, px, py = ctx.point(ctx.region, tx, ty)
                return [f'CreateVisualEffect("{eff}",[{px}.{py}])'], None
            from translate import runtime
            acts = runtime.orders(ins.args[2], ins.args[3], [f'CreateVisualEffect("{eff}",[@])'], env, chunk, ctx)
            return (acts, None) if acts else ([], 'PLACE_OBJECT at a computed cell')
        if code == 7:                       # TRAP(-who, x, y): avoided by find traps or set off (tools/traps.py)
            oid = _object_id(ins.args[1])
            if not isinstance(oid, int) or oid <= 0:
                return [], 'TRAP of a computed object'
            acts, why = _create_at(ctx.trap(oid), ins.args[2], ins.args[3], env, chunk, ctx)
            return acts, why and f'TRAP {oid}: {why}'
        if code == 14:                      # ARENA_BOUT (GPL 2, the arena announcer): see arena_bout
            return arena_bout(ctx), None
        if code == 6:                       # CINEMATIC(who, n): CMAT/CPAL 200, 300 or ending 100 (TextScreen)
            cid = C.static(ins.args[2], env, chunk)
            if ctx.game == 'ds2' and cid in fli2mve.MOVIES:      # DS2: n.FLI with CD track n + 36 (fli2mve)
                if cid not in _installed_flis():                 # DSUN.EXE: its captioned stills instead
                    return [f'TextScreen("{fli2mve.stills_name(cid)}")'], None
                # GemRB restarts the music after a movie under an empty playlist name and stays silent
                # (gemrb-facts "Making an MVE"): StartMusic(0,1) force-plays the area's day song again
                # (DS2 areas have day = night; task music-silent-after-movies)
                return [f'StartMovie("{fli2mve.movie_name(cid)}")', 'StartMusic(0,1)'], None
            if cid in (100, 200, 300):
                return [f'TextScreen("DSCIN{cid}")'], None
            return [], f'CINEMATIC {cid}'
        if code == 19 and ctx.game == 'ds2' and C.static(ins.args[3], env, chunk) == 1:
            # GPL 126: 5.FLI includes credits, its substitute stills need the cards. ds2req handles deaths.
            screen = 'D2SAVE' if 5 in _installed_flis() else 'D2CREDIT'
            return [f'TextScreen("{screen}")'], None
        if code == 39:                      # DS2 TRANSITION_LINE(who, ?, n): INTRn.VOC plays at the next region change
            # DSUN.EXE ovr35 case 39 stores n; the region change (ovr18+0x206e) plays it from the CD while loading.
            # Scripts set it right before their TELEPORT, so start it now, unpositioned: GemRB keeps it playing
            # across the area change (only ambients reset), over the new region rather than blocking it.
            line = C.static(ins.args[3], env, chunk) if len(ins.args) > 3 else None
            # Lines with a fallback page need the same resource check as rolled lines (DSExpr._intr).
            if isinstance(line, int) and 0 < line < 50 and not (C.GAME == 'ds2' and line <= 38):
                return [f'PlaySoundNotRanged("INTR{line}")'], None
            from translate import fields
            acts = len(ins.args) > 3 and fields.transition_line(ins.args[3], env, chunk, ctx)
            return (acts, None) if acts else ([], 'TRANSITION_LINE with a computed line')
        if code == 48:                      # GET_FIELD as a statement (DS2 GPL 311@0x0077)
            return [], 'REQUEST 48; no effect: the value read is thrown away'
        nm, doc = _REQ.get(code, (f'REQUEST {code}', ''))
        return [], f'{nm}: {doc}'
    if n == 'HUNT':                         # HUNT(who): who goes after the active party member
        who = _obj_ref(ins.args[0], env, chunk, ctx)
        if who == 'Player1':
            # the party member who set the handler off (GPL 137@0x1065, 200@0x049d): his target is himself, so the
            # order ends at the next map update (DSUN.EXE 1A0A:1499: within one cell -> order 0) and nothing happens
            return [], None
        if who:
            order = _order(ins.args[0], 'HUNT', env, chunk, ctx)
            oid = _order_oid(ins.args[0], env, chunk, ctx)
            if not order and ctx.game == 'ds2':     # NUMTONAME(gnum[12]) (GPL 29@0x0643): it no longer FOLLOWs
                oid = _static_object_id(ins.args[0], env, chunk)
                order = [C.order_set(oid, 'HUNT')] if oid is not None else []
            if order and who == f'"{C.obj_script_name(oid)}"' and (oid, chunk, ins.addr) in ctx.own_hunts:
                return order, None              # its own script attacks (bafbuild.own_hunt_block)
            if order and (env.get('_owner') == (oid, True) or env.get('_speaker') == oid) and C.object_counter(env):
                # the loop over the camp's creatures has come to its own host (Matthias in GPL 162@0x01e2): the rest of
                # the loop is his script's too, and none of it runs while an ActionOverride's attack lasts
                return order, None              # bafbuild.loop_hunt adds own_hunt_block
            if (ctx.game, chunk, ins.addr) in CALM_HUNTS:
                order = order + _who_actions(who, 'ChangeEnemyAlly(Myself,255)')
            return order + _who_actions(who, 'Attack(Player1)'), None
        return [], 'HUNT by a computed object'
    if n == 'GOXY':                         # GOXY(x, y, who): who walks to cell (x, y) of the current region
        x, y = C.static(ins.args[0], env, chunk), C.static(ins.args[1], env, chunk)
        who = _obj_ref(ins.args[2], env, chunk, ctx)
        if who and isinstance(x, int) and isinstance(y, int) and ctx.has_region(ctx.region):
            _, px, py = ctx.point(ctx.region, x, y)
            oid = _order_oid(ins.args[2], env, chunk, ctx)
            if getattr(ctx, 'in_dialog', False) and isinstance(oid, int) and oid > 0:
                # nobody walks while a dialog freezes scripts, and a MoveToPoint queued on the dialog's owner
                # blocks every later transition's actions until the dialog ends: set WK<oid> instead and let
                # the object's own script walk once the dialog is over (bafbuild.walk_blocks), as DS runs
                # the order after the talk
                return (_order(ins.args[2], 'GOXY', env, chunk, ctx) +
                        [f'SetGlobal("{C.walk_var(oid)}","GLOBAL",{ctx.dialog_walk(oid, px, py)})']), None
            return (_order(ins.args[2], 'GOXY', env, chunk, ctx) +
                    _who_actions(who, f'MoveToPoint([{px}.{py}])')), None
        if who and env.get('getxy') and _cell_offset(ins.args[0], ('var', 'gname', 1)) == 0 and \
                _cell_offset(ins.args[1], ('var', 'gname', 2)) == 0:
            tgt = env['getxy']
            same = (tgt == who) or (env.get('getxy_oid') is not None and
                                    env.get('getxy_oid') == _order_oid(ins.args[2], env, chunk, ctx))
            move = [] if same else _who_actions(who, f'MoveToObject({tgt})')
            return _order(ins.args[2], 'GOXY', env, chunk, ctx) + move, None
        if who and (acts := _goxy_computed(ins, who, env, chunk, ctx)) is not None:
            return _order(ins.args[2], 'GOXY', env, chunk, ctx) + acts, None
        if not who:                         # who it is, only the game knows
            from translate import runtime
            u = C.unwrap(ins.args[2])
            own = u[:2] == ('var', 'gname') and env.get(C.CELL_OF) == u[2] and \
                tuple(C.unwrap(a)[:3] for a in ins.args[:2]) == CELL
            acts = runtime.stay(u, env, chunk, ctx) if own else \
                runtime.go(u, ins.args[0], ins.args[1], env, chunk, ctx)
            if acts:
                return acts, None
        if (C.GAME, chunk, ins.addr) == ('ds1', 166, 0x0c4b):
            return [], 'GOXY with a computed cell; no effect: this path is for gnum[104] outside 0..6, and this loop, ' \
                       'its only writer, turns round at 0 and at 6'
        return [], 'GOXY with a computed cell/object'
    if n == 'FETCH' and (acts := _fetch(ins, env, chunk, ctx)) is not None:
        return acts, None
    if n == 'FOLLOW' and (acts := _follow_nearest(ins, env, chunk, ctx)):
        return acts, None
    if n in ('FOLLOW', 'GO'):               # FOLLOW/GO(target, who): who follows / walks to target
        tgt, who = _obj_ref(ins.args[0], env, chunk, ctx), _obj_ref(ins.args[1], env, chunk, ctx)
        if tuple(C.unwrap(ins.args[0])[:3]) == ('var', 'gname', 5):
            tgt = 'Player1'                 # gname[5], the active member: the party leader (as HUNT)
        if (not tgt or C.scenery_of(tgt, env)) and who == 'Myself' and (C.GAME, chunk, ins.addr) in toggles.GO_NEAR:
            from translate import runtime
            _creature, objects, reach = toggles.NEAR[toggles.GO_NEAR[C.GAME, chunk, ins.addr]]
            acts = runtime.walk_near(objects, reach, env, chunk, ctx)
            if acts:
                return _order(ins.args[1], 'GO', env, chunk, ctx) + acts, None
        if not (tgt and who):
            none = toggles.NOTHING.get((C.GAME, chunk, ins.addr))
            return [], f'{n} of a computed object' + (f'; no effect: {none}' if none else '')
        if n == 'GO':
            acts = _speaker_order(ins, who, env, ctx)
            if acts:
                return _order(ins.args[1], 'GO', env, chunk, ctx) + acts, None
            oid = _order_oid(ins.args[1], env, chunk, ctx)
            if getattr(ctx, 'in_dialog', False) and env.get('_usewith_item') is not None and tgt == 'Player1' and \
                    isinstance(oid, int) and oid > 0 and who == f'"{C.obj_script_name(oid)}"' and \
                    _acts_on_arrival(ins, oid, env, chunk, ctx):
                # the dialog's invisible owner stands beside Player1, and GemRB's path search counts it as an obstacle
                # (TraversabilityCache ignores DNJ_UNHINDERED): the walk found no path and ended at once, so the
                # object's NOORDERS handler ran where it stood. Its own script walks once the owner has left. Dialogs
                # of other handlers, orders without a NOORDERS handler: task narrator-blocks-go-party
                return (_order(ins.args[1], 'GO', env, chunk, ctx) +
                        [f'SetGlobal("{C.walk_var(oid)}","GLOBAL",{ctx.dialog_walk(oid, *C.PARTY_POINT)})']), None
            if C.GAME == 'ds1' and chunk == 119 and who == '"DS242"' and tgt == '"DS10"':
                # The way through gates 1151 and 1147 to the occupied temple needs
                # IE_NPCBUMP, or GO ends at spawn and NOORDERS reports from there.
                return (_order(ins.args[1], 'GO', env, chunk, ctx) +
                        [f'ChangeStat({who},190,1,FALSE)'] + _who_actions(who, f'MoveToObject({tgt})')), None
            return _order(ins.args[1], 'GO', env, chunk, ctx) + _who_actions(who, f'MoveToObject({tgt})'), None
        oid = _order_oid(ins.args[1], env, chunk, ctx)
        if oid is None:
            return [], 'FOLLOW by a computed object'
        # the follower's own script keeps walking after the target while its order is FOLLOW (bafbuild
        # follow_blocks); OF<oid> picks the target (index into ctx.followers[oid], 0 = Player1)
        k = ctx.follow(oid, tgt)
        if ctx.game == 'ds2' and chunk == PATROL_CHUNK:
            # GPL 45's escorts: the follow block alone. While an ActionOverride's action runs, GemRB runs none of the
            # creature's script (Scriptable.cpp:287), and a walk after a walking leader never ends: the escort was
            # deaf to AttackedBy (task ds2-road-group-gnum-readers)
            return [C.order_set(oid, 'FOLLOW'), f'SetGlobal("{C.follow_var(oid)}","GLOBAL",{k})'], None
        # nor here: a follower that GemRB leaves standing behind another creature could not try again
        # (bafbuild.follow_ghost). StopMoving ends what it does, and its own script walks from its next pass on
        return ([C.order_set(oid, 'FOLLOW'), f'SetGlobal("{C.follow_var(oid)}","GLOBAL",{k})'] +
                _who_actions(who, 'StopMoving()')), None
    if n in ('DAMAGE', 'PHYS_DAMAGE'):
        if (C.GAME, chunk, ins.addr) == ('ds2', 16, 0x0AE1) and not _obj_ref(ins.args[0], env, chunk, ctx):
            return [], 'DAMAGE; no effect: the hook missed, so no throw named gname[12] and lflag[2] is not set'
        return _damage_actions(ins, env, chunk, ctx)
    if n == 'FLEE':                         # FLEE(who): who runs away from the party
        who = _obj_ref(ins.args[0], env, chunk, ctx)
        if not who:
            return [], 'FLEE by a computed object'
        if who == 'Player1':                # the player steers him: GPL 169@0x006e, the member who hit Toonuu
            return [], None
        acts = _speaker_order(ins, who, env, ctx)
        if acts:
            return _order(ins.args[0], 'FLEE', env, chunk, ctx) + acts, None
        return _order(ins.args[0], 'FLEE', env, chunk, ctx) + flee_actions(who), None
    if (acts := arith.step(ins, env, chunk, ctx)) is not None:       # `lnum[0] *= RAND(3) + 1` of a known number
        return acts, None
    if n.endswith('=') and ins.args and ins.args[0][0] == 'var':     # WORD/=: a copy or call result no longer
        key = C.var_key(ins.args[0], chunk)
        if f'_callv{key}' in env or f'_copyu{key}' in env or env.get(key) is C.STALE:
            changed_in_place(env, key)
            env[key] = C.OPAQUE
    if n in C.REG_SETTING_CALLS:
        # RANGE(gname[5], name(-5806)) as a statement: only "other" (gname[8]) comes of it, the match nearest to the
        # source, as the same call in a condition. What reads it handles several placements of scenery (_reg8_near)
        C.clobber_registers(('call', ins), env)
        oid = env.get(f'_regid{C.REG_OTHER}')
        if env.get(f'_reg{C.REG_OTHER}') and isinstance(oid, int) and (
                not ctx.placed_actor(oid) and not ctx.is_made(oid) or ctx.copies(oid) == (1, False)):
            return [], None
        return [], None if _nearest_follows(ins, chunk, env, ctx) else f'{n} picks the nearest of several'
    if n == 'PASS_TIME' and isinstance(v := C.static(ins.args[0], env, chunk), int) and v > 0:
        # n combat rounds of 60 DS seconds each (core.CLOCK): GPL 47@0x049a, a look into the sleeping giant's pockets
        return [f'AdvanceTime({v * 60 * C.CLOCK_TICKS // C.TICKS_PER_SEC})'], None
    if n == 'FETCH' and (chunk, ins.addr) in NO_SUCH_ITEM:
        return [], f'FETCH; no effect: {NO_SUCH_ITEM[chunk, ins.addr]}'
    return [], f'no mapping for {n}'


def _nearest_follows(ins, chunk, env, ctx):
    """Is the statement behind the RANGE at `ins` a FOLLOW by the match it found, which _follow_nearest translates?"""
    ch = ctx.chunk(chunk)
    k = ch.index(ins.addr + ins.size)
    return k is not None and ch.ins[k].name == 'FOLLOW' and bool(_follow_nearest(ch.ins[k], dict(env), chunk, ctx, True))


def _follow_nearest(ins, env, chunk, ctx, ask=False):
    """FOLLOW(target, gname[8]) of the match a RANGE found nearest to `_reg8_near`, one of several placed copies (GPL
    261@0x0c86: of the three giants the one next to their leader goes with him) -> actions, or None. The order is kept
    for the kind (OR<oid>), so the copy the game finds nearest gets a mark, and only it walks (driver.ONE_FOLLOWS).
    ask: only whether it can be done."""
    who = C.unwrap(ins.args[1])
    oid, near = env.get(f'_regid{C.REG_OTHER}'), env.get(f'_reg{C.REG_OTHER}_near')
    if C.GAME != 'ds2' or who[:3] != ('var', 'gname', C.REG_OTHER) or not isinstance(oid, int) or not near or not ctx.placed_actor(oid):
        return None
    placed, made = ctx.copies(oid)
    target = _obj_ref(ins.args[0], env, chunk, ctx)
    if placed < 2 or made or not target:
        return None
    if ask:
        return True
    from translate import runtime
    names = [C.obj_script_name(oid) + (f'_{k}' if k > 1 else '') for k in range(1, placed + 1)]
    mark = lambda n, v: f'ActionOverride("{n}",SetGlobal("{C.FOLLOWS_ALONE}","LOCALS",{v}))'
    acts = runtime.nearest(near, names, {k: [mark(n, int(n == me)) for n in names] for k, me in enumerate(names)},
                           env, chunk, ctx)
    if acts is None:
        return None
    k = ctx.follow(oid, C.ONE_FOLLOWS + target)
    return [C.order_set(oid, 'FOLLOW'), f'SetGlobal("{C.follow_var(oid)}","GLOBAL",{k})'] + acts


def flee_actions(who, *, distant=False):
    """Use the long one-shot walk up close. From farther away even twice the gap clears the party."""
    return dscombat.retreat_point(who, 'Player1', shift=0 if distant else 2) + _who_actions(who, 'ReturnToSavedLocation(Myself)')

# ARENA_BOUT (REQUEST 14, DSUN.EXE): around the active member's cell, Celgor (296) at (-3, +18), the rampager (171)
# at (+3, +18) and two of 269 (the Slig) at (+3, +16) and (+3, +20); Celgor gets allegiance 1 (the party's side), the party 4
# (a side of its own: nobody's target), the view centres on Celgor, FIGHT at his cell; the script goes on when the
# fight is over. Here: Celgor ALLY, the others keep their own (hostile) EA and DSCOMBAT makes them fight; the
# party stays PC (GemRB has no "own side" for PCs), behind the closed pen gate. The dialog that reaches it ends
# (dlgbuild); while BOUT_VAR = 1 no script starts a dialog (bafbuild.blocks_baf), so the handler that ran
# it goes on only after the bout; bafbuild.bout_blocks ends it (BOUT_VAR = 2).
BOUT_VAR = 'DSBOUT'
BOUT_CELGOR, BOUT_FOES = 296, ((171, 3, 18), (269, 3, 16), (269, 3, 20))
BOUT_SPAWNS = ((BOUT_CELGOR, -3, 18),) + BOUT_FOES
BOUT_CRE = {oid: f'DBT{oid:05d}' for oid, _, _ in BOUT_SPAWNS}


def arena_bout(ctx):
    ctx.bout_regions = getattr(ctx, 'bout_regions', set()) | {ctx.region}
    acts = []
    for oid, dx, dy in BOUT_SPAWNS:
        ref = ctx.creature(oid)  # register the ordinary template even when spawning its bout copy
        if C.GAME == 'ds1':
            ref = BOUT_CRE[oid]
        x, y = cell_offset(ctx, dx, dy)
        acts.append(f'CreateCreatureObjectOffset("{ref}",Player1,[{x}.{y}])')
    celgor = f'"{C.obj_script_name(BOUT_CELGOR)}"'
    acts.append(f'ApplySpellRES("{rules.BOUT_CELGOR_SPL}",{celgor})')      # DEX 25, AC -9 (rules.py)
    acts += set_allegiance(celgor, BOUT_CELGOR, allegiance_ea(1), ctx)
    for oid in dict.fromkeys(oid for oid, _, _ in BOUT_FOES):     # FIGHT: Celgor's foes turn hostile
        acts += set_allegiance(f'"{C.obj_script_name(oid)}"', oid, allegiance_ea(2), ctx)
    return acts + [f'MoveViewObject({celgor},0)', f'SetGlobal("{BOUT_VAR}","GLOBAL",1)']


def bout_over():
    """Trigger lines (CNF) true once one side of the bout is dead: Celgor, or the rampager and both of 269
    (copies share a script name, so the death variable counts them)."""
    celgor = f'Dead("{C.obj_script_name(BOUT_CELGOR)}")'
    foes = {}
    for oid, _, _ in BOUT_FOES:
        foes[oid] = foes.get(oid, 0) + 1
    return [l for oid, n in foes.items() for l in
            ('OR(2)', '  ' + celgor,
             f'  GlobalGT("SPRITE_IS_DEAD{C.obj_script_name(oid)}","GLOBAL",{n - 1})')]


def _speaker_order(ins, who, env, ctx):
    """FLEE/GO/TRANSFORM of the creature whose script started this dialog (bafbuild.start_dialog): only that copy
    does it, from its own script once the dialog is over (bafbuild.walk_blocks). [] for any other order."""
    oid, point = env.get('_regspeaker'), C.speaker_order(ins)
    if oid is None or point is None or who != f'"{C.obj_script_name(oid)}"':
        return []
    return [f'SetGlobal("{C.walk_var(oid)}","GLOBAL",{ctx.dialog_walk(oid, *point)})']


def _acts_on_arrival(ins, oid, env, chunk, ctx):
    """Is a GO followed by CREATE_NOORDERS_TRIGGER for the same object? Then the handler runs where the walk ends."""
    code = ctx.chunk(chunk)
    k = code.index(ins.addr)
    after = code.ins[k + 1] if k is not None and k + 1 < len(code.ins) else None
    return after is not None and after.name == 'CREATE_NOORDERS_TRIGGER' and \
        _order_oid(after.args[2], env, chunk, ctx) == oid


def loop_ids(who, chunk, addr, ctx):
    """The ids that NUMTONAME(v) takes at `addr` in a counting loop: `v = a; WHILE v < b { ..; v++ }` with nothing else
    writing v (DS2 GPL 74@0x10d0, 187@0x0aa9) -> range, or None."""
    u = C.unwrap(who)
    if chunk >= 1000 or u[0] != 'call' or u[1].name != 'NUMTONAME' or C.unwrap(u[1].args[0])[0] != 'var':
        return None
    v, code = C.unwrap(u[1].args[0]), ctx.chunk(chunk)
    at = code.index(addr)
    k = next((j for j in range(at, 1, -1) if code.ins[j].name == 'WHILE'), None)
    if k is None or gplir.addr_of(code.ins[k].args[0]) <= addr:
        return None
    start, test = code.ins[k - 2], code.ins[k - 1]
    e = C.unwrap(test.args[0]) if test.name == 'ACCUM' else ('',)
    if start.name != 'SET' or C.unwrap(start.args[0]) != v or C.unwrap(start.args[1])[0] != 'num' or \
            e[0] != 'bin' or len(e[1]) != 3 or C.unwrap(e[1][0]) != v or e[1][1] != '<' or C.unwrap(e[1][2])[0] != 'num':
        return None
    body = [i for i in code.ins[k + 1:] if i.addr < gplir.addr_of(code.ins[k].args[0])]
    writes = [i for i in body if i.name.startswith('CALL') or i.args and i.name != 'TELEPORT' and C.unwrap(i.args[0]) == v]
    if [i.name for i in writes] != ['WORD_INC']:
        return None
    return range(C.unwrap(start.args[1])[1], C.unwrap(e[1][2])[1])


# GOXY of a script's own creature to the scenery object its RANGE has just found (the nearest one): {(game, GPL chunk,
# address): (the object, cells below it)}. GPL 265@0x039d: umber hulk 405 goes to the hole 5179 it digs through
TO_SCENERY = {('ds2', 265, 0x039d): (5179, 3)}


def _goxy_computed(ins, who, env, chunk, ctx):
    """GOXY of `who` to a cell known only in the game (translate/runtime.py) -> actions, or None."""
    from translate import runtime
    oid = _order_oid(ins.args[2], env, chunk, ctx)
    if (ctx.game, chunk, ins.addr) in TO_SCENERY and who == 'Myself':
        return runtime.walk_beside(*TO_SCENERY[ctx.game, chunk, ins.addr], env, chunk, ctx)
    if getattr(ctx, 'in_dialog', False):
        if not isinstance(oid, int) or oid <= 0:
            return None
        acts = runtime.keep_point(C.walk_point(oid), ins.args[0], ins.args[1], env, chunk, ctx)
        return acts and acts + [f'SetGlobal("{C.walk_var(oid)}","GLOBAL",{ctx.dialog_walk(oid, *C.COMPUTED_POINT)})']
    name = runtime.walker(who, env, ctx)
    owner = env.get('_owner')
    if not name and owner and owner[1] and (who == 'Myself' or re.fullmatch(r'Last\w+\(Myself\)', who)):
        return runtime.walk_self(who, ins.args[0], ins.args[1], env, chunk, ctx)
    return name and runtime.orders(ins.args[0], ins.args[1], [f'ActionOverride({name},MoveToPoint([@]))'], env, chunk, ctx)


def _order_oid(e, env, chunk, ctx):
    oid = owner_id(e, ctx, env)
    return oid if oid is not None else C.obj_id(e, env, chunk)


def _order(e, kind, env, chunk, ctx):
    """order_set for the object in `e` when its id is known (READORDERS tests then see the order), else []."""
    oid = _order_oid(e, env, chunk, ctx)
    return [C.order_set(oid, kind)] if isinstance(oid, int) and oid > 0 else []


def toggle_var(door):
    """GLOBAL set to 1 to ask the area script to toggle scenery door `door` (DR<oid> -> TQ<oid>)."""
    return 'TQ' + door.name[2:]


def slab_actions(oid, there):
    """A stone of doors.SLABS taken away or put back: its door blocks or frees the 3x3 cells, its picture (the area
    animation of the same name) goes or comes."""
    import doors
    name = doors.slab_name(oid)
    return [f'{"OpenDoor" if there else "CloseDoor"}("{name}")', f'AmbientActivate("{name}",{int(there)})']


def is_slab_cell(region, x, y, ctx):
    """GMAP cell (x, y) belongs to a stone of doors.SLABS: its door does the REQUEST 10/11 that goes with the
    stone's TELEPORT or CLONE."""
    import doors
    return ctx.game == 'ds2' and any((x, y) in doors.slab_cells(region, o) for o in doors.SLABS.get(region, ()))


def door_actions(door, open_it):
    """Open/close an ARE door from any script. Stuck doors are written locked (players can't use them), so
    unlock before opening (OpenDoor by an actor tries the lock) and lock again after closing."""
    if open_it:
        return ([f'Unlock("{door.name}")'] if door.stuck else []) + [f'OpenDoor("{door.name}")']
    return [f'CloseDoor("{door.name}")'] + ([f'Lock("{door.name}")'] if door.stuck else [])


# DS allegiance (combat record +0x1D): bit 0 the party's side, bit 1 the monsters' (2 = hostile); the arena sets
# the party to 4 (a side of its own). -> GemRB EA (ea.ids): ALLY 4, ENEMY 255, NEUTRAL 128.
# HUNTs of a creature that starts calm here though its record is hostile (actors.DS2_CALM), with no SET_ALLEGIANCE beside
# them: DS counts on the record's 7, so the hunter turns ENEMY. (game, GPL chunk, HUNT address). GPL 265@0x0380: umber hulk
# 405, too far from a hole 5179 to dig (task ds2-placed-hostiles-with-sight-scene)
CALM_HUNTS = {('ds2', 265, 0x03ae)}


def allegiance_var(oid):
    """GLOBAL: the EA the last SET_ALLEGIANCE gave template `oid`; LOCALS: the EA a copy has applied."""
    return f'AL{oid}'


def has_copies(oid, ctx):
    """Can scripts make copies of creature `oid`, so that SET_ALLEGIANCE must reach more than one object?"""
    return oid in ctx.templates or oid in getattr(ctx, 'copied', ())


def new_copy(oid, ctx):
    """Actions before a CLONE of creature `oid`: in DS a new copy has its template's allegiance, whatever
    SET_ALLEGIANCE gave the copies before it, but AL<oid> / FS<oid> would hand it on. DS2's road groups (GPL
    45@0x0aa8) come again after a fight: without this the second group arrives hostile. A copy that applied the old
    value keeps it (its LOCALS), and a SET_ALLEGIANCE after the CLONE reaches the new copies. Not for
    ctx.hostile_records: DS1's CREs are all built neutral, so the old value is nearer to those creatures' own side.
    A TRANSFORM does not clear: its scripts give the new object's allegiance before it is made
    (ds2_set_allegiance). Tasks allegiance-computed-clones, allegiance-template-carryover."""
    if not has_copies(oid, ctx) or oid in getattr(ctx, 'hostile_records', ()):
        return []
    return [f'SetGlobal("{v}","GLOBAL",0)' for v in
            [allegiance_var(oid)] + ([faction_var(oid)] if getattr(ctx, 'game', 'ds1') == 'ds2' else [])]


def ds2_set_allegiance(who, oid, a, ctx):
    """DS2 SET_ALLEGIANCE / SET_FIELD allegiance `a`: the EA, and the SPECIFIC faction mark DSCOMBAT's faction
    blocks test (core.ds2_specific; 0 clears an earlier faction). Like the EA, a template's mark is also mirrored in
    a GLOBAL (faction_var) that its CRE script applies (bafbuild.allegiance_blocks): it reaches every TRANSFORM/CLONE
    copy, also one a TRANSFORM of another object queues behind this action (a self-TRANSFORM creates first:
    instances.self_create_first)."""
    s = C.ds2_specific(a)
    acts = set_allegiance(who, oid, allegiance_ea(a, 'ds2'), ctx) + [f'ChangeSpecifics({who},{s})']
    if oid is not None and has_copies(abs(oid), ctx):
        ctx.allegiances.setdefault(abs(oid), set()).add(('mark', s))
        acts.append(f'SetGlobal("{faction_var(abs(oid))}","GLOBAL",{s + 1})')
    return acts


def faction_var(oid):
    """GLOBAL: the DS2 faction mark + 1 the last SET_ALLEGIANCE gave template `oid` (0: never set); LOCALS: the
    mark + 1 a copy has applied."""
    return f'FS{oid}'


def set_allegiance(who, oid, ea, ctx):
    """Actions giving `who` (object `oid` when known) EA `ea`."""
    acts = [f'ChangeEnemyAlly({who},{ea})']
    if oid is not None and has_copies(abs(oid), ctx):
        # DS sets every match; ChangeEnemyAlly reaches one object of the name. The template's CRE script, which
        # its TRANSFORM/CLONE copies share, applies AL<oid> to each of them (bafbuild.allegiance_blocks)
        ctx.allegiances.setdefault(abs(oid), set()).add(ea)
        acts.append(f'SetGlobal("{allegiance_var(abs(oid))}","GLOBAL",{ea})')
    return acts


# DS mind (combat record +0x1E, GPL field 75; yuan-ti dsun-exe-reference "The AI", 8053:000E): what the AI does
# in combat. 1 flees from its target, 8 skips its turn (stands by); every other value (0, 2, 4, 9, 10) fights.
# -> the CRE default script (slot 0x268, SCR_DEFAULT 7): '' is no AI script at all.
MIND_SCRIPT = {1: 'DSFLEE', 8: ''}
SCR_DEFAULT = 7
SCR_OVERRIDE = 0        # the CRE's object-trigger script DS<oid>
SCR_SPECIFICS = 2       # no converted CRE uses it; a renamed creature's DS<N> script (rename_actions)


def mind_script(mind):
    return MIND_SCRIPT.get(mind, 'DSCOMBAT')


def _field_object(base, env):
    """The object a field reference ('obj', id) / ('special', n) is on -> IE object text, '' for a non-creature
    owner (the field means nothing there), None if unknown."""
    if base[0] == 'obj':
        return C.obj_ref(('name', abs(base[1])), env, None)
    fo = C.field_obj(base, env)
    if fo is None:
        return None
    if fo[0] == 'id':
        return f'"{C.obj_script_name(fo[1])}"' if fo[2] else ''
    return fo[1]


def _stamp(oid, who):
    """`who` takes the id `oid`: so does the stat that scripts read it from (tools/objid.py)."""
    return f'ApplySpellRES("{objid.stamp(oid)}",{who})'


def rename_actions(ref, value, env, chunk):
    """obj.72 = name(-N) (SET or SETRECORD) -> (actions, why); None if `ref` is not field 72.
    Field 72 is the id in the object's combat record (+6, dsun-exe-reference "Fields"): the write renames the
    object, the register keeps pointing at it. The object now answers to name(-N), so later actions on
    "DS<N>" in the same response also act on it (core.ALIAS marker, resolved in core.order_actions). It no
    longer answers to its old name, which IE script names cannot express (GPL 17@0x0350 renames each guard
    260 to 160 and then makes every 160 hostile).
    An id that only renames make (core.RENAMED_IDS) is renamed for real, so other scripts reach the creature by it,
    and its handlers (the script DS<N>) go in the creature's SPECIFICS slot: the script it already has may be the
    one running this rename. The register then names the creature by its new name. The owner of the running script
    is Myself, before and after: "DS<oid>" is whichever of its copies a name lookup finds."""
    if ref[0] != 'field' or C.fpath(ref) != C.F_ID:
        return None
    v = C.static(value, env, chunk)
    n = C.name_value(v)
    who = _field_object(ref[1], env)
    if who is None or n is None:
        return [], 'id (field 72) write on a computed object/value'
    if not who:
        return [], None
    name = C.obj_script_name(abs(n))
    speaker = C.GAME == 'ds1' and not env.get('_owner') and ref[1] in (('special', 0x26), ('special', 0x27))
    if speaker and who != 'Myself' and '_reg_speaker_id' in env:
        who = f'"{C.obj_script_name(env["_reg_speaker_id"])}"'
    if abs(n) in C.renamed_ids():
        own = env.get('_owner')
        fo = C.field_obj(ref[1], env)
        if own and own[1] and fo is not None and fo[0] == 'id' and fo[1] == own[0]:
            who = 'Myself'
            for k in (6, 7):
                ref = env.get(f'_reg{k}') or ''       # gname[6] may be who used or hit it: a party member, an attacker
                if ref in ('', 'Myself', f'"{C.obj_script_name(own[0])}"') and not (k == 6 and C.actor_unknown(env)):
                    C.set_register(env, k, who, abs(n))
            env['_self_id'] = abs(n)
        elif ref[1][0] == 'special' and who.startswith('"'):
            C.set_register(env, ref[1][1] - 0x20, f'"{name}"', abs(n))
        if speaker:
            # Orders follow the guide (GPL 196/204). Leave the other register's
            # reference alone: dialog cell conditions were sampled before the rename.
            env['_reg_speaker_id'] = abs(n)  # dlgbuild.widen keeps _reg keys across pages
        # all copies renamed by an area script (core.RENAMED_COPIES): the new id's script replaces the old one's
        slot = SCR_OVERRIDE if abs(n) in C.renamed_copies() else SCR_SPECIFICS
        acts = [f'ForceAIScript("{name}",{who},{slot})', _stamp(abs(n), who)]
        if C.GAME == 'ds1' and abs(n) == 254:
            # MAS 30 registers this before any 254 exists. Every patroller takes it from the start.
            acts += _who_actions(who, f'SetDialog("{C.dlg_name(197, 0x0566)}")')
        return acts + [f'SetScriptName({who},"{name}")'], None
    if C.GAME == 'ds2' and chunk == 89 and abs(n) == 254:
        # GPL 89@0x0f81 ends the soup run. The original override script and talk are still on this copy.
        return [_stamp(254, 'Myself'), 'SetScriptName(Myself,"DS254")',
                f'ForceAIScript("NONE",Myself,{SCR_SPECIFICS})'], None
    own, fo = env.get('_owner'), C.field_obj(ref[1], env)
    if own and own[1] and who == f'"{C.obj_script_name(own[0])}"' and ref[1][0] == 'special' and fo is not None and \
            fo[0] == 'id' and fo[1] == own[0] and C.GAME == 'ds1':
        who = 'Myself'                      # this copy, not whichever one the name finds (GPL 100@0x089c, 104@0x0819)
    # GPL 5@007d stamps the caller while the alarm still has its DS<n> name peeled.
    if (C.GAME, chunk, abs(n), ref[1]) == ('ds2', 5, 188, ('special', 0x26)) and own and own[1]:
        who = 'Myself'
    acts = [f'{C.ALIAS} "{name}" {who}', _stamp(abs(n), who)]
    if (C.GAME, chunk, abs(n), who) == ('ds2', 123, 406, '"DS407"'):
        # The new leader must be idle for 126@01ce even if it was following
        # the dead one. The other two follow the replacement (bafbuild).
        acts.append('SetGlobal("OR407","GLOBAL",0)')
    return acts, None


def mind_actions(ref, value, env, chunk):
    """obj.75 = v (SETRECORD or SET) -> (actions, None) or ([], why); None if `ref` is not field 75.
    `.72.75` is field 75 of the object whose id `.72` holds: the same object."""
    if ref[0] != 'field' or C.fpath(ref) not in C.F_MIND:
        return None
    v = C.static(value, env, chunk)
    who = _field_object(ref[1], env)
    if who is None or not isinstance(v, int):
        return [], 'AI disposition (field 75) of a computed object/value'
    if not who or who == 'Player1':         # no creature, or a party member: the player steers him, not a mind
        return [], None
    res = mind_script(v) or 'NONE'          # ForceAIScript "NONE" clears the slot (Scriptable::SetScript)
    acts = [f'ForceAIScript("{res}",{who},{SCR_DEFAULT})']
    var = C.mind_var(who)                   # mirrored for reads (core.mind_formula): mind + 1, 0 = unset
    if var:
        acts.append(f'SetGlobal("{var[0]}","{var[1]}",{v + 1})')
    return acts, None


def allegiance_field_actions(ref, value, env, chunk, ctx):
    """DS1 obj.74 = a (SETRECORD or SET) -> (actions, None) or ([], why); None if `ref` is not field 74.
    Field 74 is the combat record's allegiance (+0x1D), the byte SET_ALLEGIANCE writes (allegiance-hostility.md):
    GPL 177@0x046f makes the eight lava-lake copies of 214 hostile with `SETRECORD (obj 214).74 = 2`."""
    # `.72.74`: field 74 of the object whose id `.72` holds, the same object (as mind_actions' `.72.75`)
    if ref[0] != 'field' or C.fpath(ref) not in (C.F_ALLEGIANCE, C.F_ID + C.F_ALLEGIANCE):
        return None
    a = C.static(value, env, chunk)
    who = _field_object(ref[1], env)
    if who is None or not isinstance(a, int):
        return [], 'allegiance (field 74) of a computed object/value'
    if not who:
        return [], None
    fo = C.field_obj(ref[1], env)
    oid = abs(ref[1][1]) if ref[1][0] == 'obj' else fo[1] if fo and fo[0] == 'id' else None
    return set_allegiance(who, oid, allegiance_ea(a), ctx), None


def allegiance_ea(a, game='ds1'):
    """DS allegiance value `a` -> the GemRB EA (ea.ids) SET_ALLEGIANCE gives."""
    if game == 'ds2':
        return C.DS2_ALLEGIANCE_EA.get(a, 128)
    if a & 2:
        return 255
    if a & 1:
        return C.EA_PARTY_SIDE          # GOODBUTBLUE: the party's side, not selectable like ALLY (4)
    return 128
