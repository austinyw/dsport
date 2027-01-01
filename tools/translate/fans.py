"""The ten fans of DS2's warrens (region 38, GPL 79@0x0001; task ds2-fan-puzzle-used-fan).

The fans 1305-1314 are a chain: each turns once it faces the right way and every fan before it turns. gnum[61] has
one bit per turning fan, field 7 of a fan (F7_<oid>) its facing (0 north, 2 east, 4 south, 6 west; a new game's from
the item records: core.FIELD7_CHARGED). lnum[0] is the fan used, known here because bafbuild.dialog_seed passes it on.
Two loops over the fans are taken in one step each, everything else is translated as usual:
  0x02ad  lnum[6] = the fan's bit, lnum[7] = the bits of the fans before it
  0x0372  the fans after it: from a turning fan on, each one facing right starts too, up to the first that does not
          (lflag[0] = 1); all others stop. Fan by fan that is two paths each, 512 for the first fan. But a set bit
          always means "faces right" (bits are only set so, and each turn sets or clears its own), so a fan facing
          wrong has its bit clear already and all of them can be cleared without a test.
"""
import gplir
from translate import core as C

CHUNK = 79
FIRST, LAST = 1305, 1314
RIGHT = (6, 4, 6, 6, 6, 6, 0, 6, 0, 6)      # the facing each fan needs, 0x045f
MASKS, MASKS_END = 0x02ad, 0x02df
LATER, LATER_END = 0x0372, 0x0403
BITS = ('var', 'gnum', 61)
FACES = {0: 1300, 2: 1301, 4: 1302, 6: 1304}


def pictures(oid):
    """Four stills and the only direction in which this fan can turn."""
    for face in FACES:
        yield f'Fan{oid}_{face}', face, False
    yield f'Fan{oid}_spin', RIGHT[oid - FIRST], True


def picture_blocks(area):
    """Refresh on a change, even when another room's dialog started or stopped this fan.
    Both the active animation flags and the last selection survive a save."""
    names = {a['name'] for a in area.animations}
    blocks = []
    for oid in range(FIRST, LAST + 1):
        choices = list(pictures(oid))
        if choices[0][0] not in names:
            continue
        spinning = f'BitCheck("GN061","GLOBAL",{1 << (oid - FIRST)})'
        for index, (name, face, moving) in enumerate(choices, 1):
            test = spinning if moving else (
                f'!{spinning}\n  Global("{C.field7_name(oid)}","GLOBAL",{face})')
            show = ''.join(f'    AmbientActivate("{other}",{int(other == name)})\n' for other, _, _ in choices)
            state = f'"FanPic{oid}","GLOBAL",{index}'
            blocks.append(f'IF\n  {test}\n  !Global({state})\nTHEN\n  RESPONSE #100\n'
                          f'{show}    SetGlobal({state})\n    Continue()\nEND\n\n')
    return ''.join(blocks)


def _used(env):
    v = C.static(('var', 'lnum', 0), env, CHUNK)
    return v if type(v) is int and FIRST <= v <= LAST else None


def _set_bits(b, env, actions, op, mask):
    if mask:
        b.do_set(gplir.Instr(LATER, 0, 'SET', [BITS, ('bin', (BITS, op, ('num', mask)))]), env, actions, CHUNK)


def step(b, chunk, ins, env, actions):
    """What DialogBuilder `b` does at `ins` instead of the usual: None, or [(condition, next address, env, actions)],
    one way for each outcome."""
    if C.GAME != 'ds2' or chunk != CHUNK or (fan := _used(env)) is None:
        return None
    here, nxt = ('const', True), ins.addr + ins.size
    i = fan - FIRST
    if ins.addr == MASKS:
        env, actions = dict(env), list(actions)
        for n, v in ((6, 1 << i), (7, (1 << i) - 1)):
            b.do_set(gplir.Instr(ins.addr, 0, 'SET', [('var', 'lnum', n), ('num', v)]), env, actions, CHUNK)
        return [(here, MASKS_END, env, actions)]
    if ins.addr == LATER:
        turning = C.static(('var', 'lflag', 0), env, CHUNK)
        if type(turning) is not int:
            return None
        ways, before = [], []
        later = range(i + 1, len(RIGHT))
        for stop in [*later, len(RIGHT)] if turning else [i + 1]:      # the first fan that does not start
            e, acts = dict(env), list(actions)
            _set_bits(b, e, acts, '|', sum(1 << k for k in later if k < stop))
            _set_bits(b, e, acts, '&~', sum(1 << k for k in later if k >= stop))
            test = list(before)
            if turning and stop < len(RIGHT):
                right = ('lit', f'Global("{C.field7_name(FIRST + stop)}","GLOBAL",{RIGHT[stop]})')
                test.append(('not', right))
                before.append(right)
            ways.append((C.simplify(('and', test)) if test else here, LATER_END, e, acts))
        return ways
    if ins.name == 'REQUEST' and C.static(ins.args[0], env, chunk) in (5, 9):
        # The picture only: a TRANSFORM into the still fan 1300-1304 of the new facing, which the script at once gives
        # the fan's own id again, and the TOGGLE_STATE that sets it turning. gname[8] is that fan afterwards.
        # The fan's room selects the picture from field 7 and gnum[61], including changes made from another room.
        env, who = dict(env), C.unwrap(ins.args[1])
        oid = C.name_value(C.static(who, env, chunk)) if who[0] == 'call' else C.obj_id(who, env, chunk)
        if C.static(ins.args[0], env, chunk) == 9 and oid:
            oid = abs(oid)
            C.set_register(env, C.REG_OTHER, f'"{C.obj_script_name(oid)}"', oid)
        return [(here, nxt, env, actions)]
    if ins.name == 'SET' and ins.args[0][0] == 'field' and C.fpath(ins.args[0]) == C.F_ID:
        return [(here, nxt, env, actions)]                             # the fan gets its own id back
    return None
