"""Region exits: MAS move-tile/box triggers whose GPL handler teleports the party (32766) elsewhere.

Phase-1 approximation: every such trigger becomes an IE travel region to the TELEPORT destination;
handler side effects (messages, flags, conditions) are ignored until the GPL translator handles BCS.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import gpl

PARTY = 32766
_END = {'EXIT_GPL', 'END_FUNCTION', 'LOCAL_RET'}


def _nums(args):
    return [int(v) for v in re.findall(r'-?\d+', args)]


def handler_teleport(gpldata, chunk, offset, _cache={}):
    """First party TELEPORT reachable linearly from `offset` in GPL chunk -> (region, tx, ty) or None."""
    key = (id(gpldata), chunk)
    if key not in _cache:
        _cache[key] = gpl.disasm(gpldata, 'GPL ', chunk) if chunk in gpldata.types.get('GPL ', {}) else []
    insts = _cache[key]
    started = False
    for ins in insts:
        if ins['addr'] == offset:
            started = True
        if not started:
            continue
        if ins['op'] == 'TELEPORT':
            n = _nums(ins['args'])
            if len(n) >= 4 and n[0] == PARTY:
                return n[1], n[2], n[3]
        if ins['op'] in _END:
            return None
    return None


def region_exits(gpldata, rid):
    """[(tile_box (x,y,w,h), dest_region, dest_tx, dest_ty)] for region rid."""
    out = []
    if rid not in gpldata.types.get('MAS ', {}):
        return out
    for ins in gpl.disasm(gpldata, 'MAS ', rid):
        if ins['op'] in ('CREATE_MOVE_TILE_TRIGGER', 'CREATE_MOVE_BOX_TRIGGER'):
            n = _nums(ins['args'])
            if ins['op'] == 'CREATE_MOVE_TILE_TRIGGER' and len(n) >= 4:
                box, off, chunk = (n[0], n[1], 1, 1), n[2], n[3]
            elif len(n) >= 6:
                box, off, chunk = (n[0], n[1], n[2], n[3]), n[4], n[5]
            else:
                continue
            t = handler_teleport(gpldata, chunk, off)
            if t and t[0] != rid:
                out.append((box,) + t)
    return out
