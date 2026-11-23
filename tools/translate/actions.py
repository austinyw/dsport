"""GPL statements -> IE action text. Returns (list_of_actions, todo_reason_or_None).

Extend this table as hand-porting reveals the right IE equivalent; keep each mapping small and readable.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from translate import core as C

_REQ = {}
_reqf = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                     'ref', 'opends', 'tools', 'gpl-disasm', 'syms', 'requests.toml')
if os.path.exists(_reqf):
    txt = open(_reqf, encoding='utf-8').read()
    for m in re.finditer(r'code = (\d+)\s+name = "([^"]+)"\s+doc = "([^"]*)"', txt):
        _REQ[int(m.group(1))] = (m.group(2), m.group(3))

COSMETIC = {'SOUND', 'MUSIC', 'GETXY', 'CLEAR_LOS'}      # no-ops for now (sound/music come later)


def _inc(ins, env, chunk, delta):
    v = ins.args[0]
    if v[0] == 'var':
        name = C.var_name(v[1], v[2], chunk)
        if name:
            key = C.var_key(v, chunk)
            if isinstance(env.get(key), int):
                env[key] += delta
            return [f'IncrementGlobal("{name}","GLOBAL",{delta})'], None
    return [], 'increment target not a variable'


def _addsub(ins, env, chunk, sign):
    v, amt = ins.args
    a = C.static(amt, env, chunk)
    if v[0] == 'var' and isinstance(a, int):
        name = C.var_name(v[1], v[2], chunk)
        if name:
            key = C.var_key(v, chunk)
            if isinstance(env.get(key), int):
                env[key] += sign * a
            return [f'IncrementGlobal("{name}","GLOBAL",{sign * a})'], None
    return [], 'arithmetic assignment not expressible'


def _who_actions(who, action):
    return [action] if who == 'Myself' else [f'ActionOverride({who},{action})']


def map_action(ins, env, chunk, ctx):
    n = ins.name
    if n in COSMETIC:
        return [], None
    if n in ('BYTE_INC', 'WORD_INC', 'LONG_INC'):
        return _inc(ins, env, chunk, 1)
    if n in ('BYTE_DEC', 'WORD_DEC', 'LONG_DEC'):
        return _inc(ins, env, chunk, -1)
    if n in ('BYTE+=', 'WORD+=', 'LONG+='):
        return _addsub(ins, env, chunk, 1)
    if n in ('BYTE-=', 'WORD-=', 'LONG-='):
        return _addsub(ins, env, chunk, -1)
    if n == 'STRING_COPY':
        dst, src = ins.args
        v = C.static(src, env, chunk)
        if dst[0] == 'var' and dst[1] in ('gstr', 'lstr'):
            env[C.var_key(dst, chunk)] = v if isinstance(v, str) else None
            if isinstance(v, str):
                return [f'SetToken("{C.token_name(dst[1], dst[2], chunk)}",{ctx.string_ref(v.strip())})'], None
            return [], 'string copy from a computed source'
        return [], 'string copy into a non-string target'
    if n == 'CHANGE_MONEY':
        v = C.static(ins.args[0], env, chunk)
        if isinstance(v, int):
            return ([f'GivePartyGold({v})'] if v >= 0 else [f'TakePartyGold({-v})']), None
        return [], 'money change not static'
    if n == 'AWARD':
        v = C.static(ins.args[1], env, chunk)
        if isinstance(v, int):
            return [f'AddexperienceParty({v})'], None
        return [], 'xp award not static'
    if n in ('JOINPARTY', 'LEAVEPARTY'):
        who = C.obj_ref(ins.args[0], env, chunk)
        if who:
            return _who_actions(who, 'JoinParty()' if n == 'JOINPARTY' else 'LeaveParty()'), None
        return [], 'party join/leave of a computed object'
    if n == 'FIGHT':
        return ['Enemy()'], 'FIGHT mapped to Enemy() on the speaker only (DS starts a combat at a cell)'
    if n == 'TELEPORT':
        who, reg, x, y = ins.args[:4]
        r, tx, ty = (C.static(e, env, chunk) for e in (reg, x, y))
        w = C.obj_ref(who, env, chunk)
        if isinstance(r, int) and isinstance(tx, int) and isinstance(ty, int) and w and ctx.has_region(r):
            area, px, py = ctx.point(r, tx, ty)
            if w == 'Player1':
                return [f'ActionOverride(Player{i},LeaveAreaLUA("{area}","",[{px}.{py}],0))' for i in range(1, 7)], None
            return _who_actions(w, f'JumpToPoint([{px}.{py}])') if area == ctx.region_area(ctx.region) else \
                [f'MoveGlobal("{area}",{w},[{px}.{py}])'], None
        return [], 'teleport with computed/unknown destination'
    if n == 'CREATE_TALKTO_TRIGGER':
        off, ch, who = ins.args
        o, c = C.static(off, env, chunk), C.static(ch, env, chunk)
        w = C.obj_ref(who, env, chunk)
        if isinstance(o, int) and isinstance(c, int) and w:
            d = ctx.request_dialog(c, o)
            return _who_actions(w, f'SetDialog("{d}")'), None
        return [], 'dynamic talk trigger'
    if n == 'CLONE':
        who = ins.args[0]
        if who[0] == 'name':
            return [], f'CLONE of object {who[1]} at a computed cell (needs CreateCreature with a point)'
        return [], 'CLONE'
    if n == 'REQUEST':
        code = C.static(ins.args[0], env, chunk)
        nm, doc = _REQ.get(code, (f'REQUEST {code}', ''))
        return [], f'{nm}: {doc}'
    return [], f'no mapping for {n}'
