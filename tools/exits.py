"""Region exits: MAS move-tile/box triggers whose GPL handler teleports the party (32766) elsewhere.

Every such trigger becomes an IE travel region (exit cursor, "gather your party" check). Its destination is
the handler's first party TELEPORT; bafbuild.translate_inits then gives the region the translated handler as
its script and clears the destination, so GemRB runs the handler when the party uses the exit (Map::UseExit:
a travel region without a destination runs its script with an Entered trigger). The handler's own party
TELEPORT moves the party, after its side effects (text, yes/no prompt, flags, conditions).
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import gpl

PARTY = 32766
_END = {'EXIT_GPL', 'END_FUNCTION', 'LOCAL_RET'}


def _nums(args):
    return [int(v) for v in re.findall(r'-?\d+', args)]


def _insts(gpldata, chunk, _cache={}):
    key = (id(gpldata), chunk)
    if key not in _cache:
        _cache[key] = gpl.disasm(gpldata, 'GPL ', chunk) if chunk in gpldata.types.get('GPL ', {}) else []
    return _cache[key]


def handler_teleport(gpldata, chunk, offset):
    """First party TELEPORT reachable from `offset` in GPL chunk -> (region, tx, ty) or None.

    DS1 handlers TELEPORT the party with constants, in line (the linear scan). DS2's travel handlers set
    lnum[5..7] to the destination and CALL_LOCAL a shared routine that ends in TELEPORT(32766, lnum[5],
    lnum[6], lnum[7]) (GPL 137@0x0c03 -> @0x0dc6, the Tyr gate to region 59): `_walk` follows those, and
    the DS1 handlers whose TELEPORT sits past a branch or in a CALL_LOCAL (28 more DS1 exits, e.g. the
    region 38 sewer prompt GPL 60@0x09bb, task ds1-exits-follow-calls)."""
    insts = _insts(gpldata, chunk)
    started = False
    for ins in insts:
        if ins['addr'] == offset:
            started = True
        if not started:
            continue
        if ins['op'] == 'TELEPORT':
            n = _nums(ins['args'])
            # the region must be a literal: lnum[11] is no region 11 (GPL 4@0x02a3)
            if len(n) >= 4 and n[0] == PARTY and re.match(r'\s*32766,\s*\d+,', ins['args']):
                return n[1], n[2], n[3]
        if ins['op'] in _END:
            break
    return _walk(insts, offset)


_ADDR = re.compile(r'@([0-9a-f]+)')
_LOCAL = re.compile(r'lnum\[(\d+)\]$')
_VAL = r'\s*(?:(-?\d+)|lnum\[(\d+)\])\s*'
_PARTY_TP = re.compile(rf'\s*32766,{_VAL},{_VAL},{_VAL},')


def _walk(insts, offset, budget=4000):
    """Depth-first over the handler's paths (both IF branches, into CALL_LOCAL routines), with the constants
    it stores in lnum[k] -> the first party TELEPORT whose region and cell are known, or None."""
    at = {ins['addr']: i for i, ins in enumerate(insts)}
    if offset not in at:
        return None
    todo, seen = [(at[offset], (), ())], set()
    while todo and budget > 0:
        i, stack, env = todo.pop()
        while 0 <= i < len(insts) and budget > 0:
            budget -= 1
            if (i, stack, env) in seen:
                break
            seen.add((i, stack, env))
            ins = insts[i]
            op, args = ins['op'], ins['args']
            m = _ADDR.match(args)
            tgt = at.get(int(m.group(1), 16)) if m else None
            loc = _LOCAL.match(op)
            if loc:
                v = re.fullmatch(r'=\s*(-?\d+)', args)
                d = dict(env)
                d[loc.group(1)] = int(v.group(1)) if v else None
                env = tuple(sorted(d.items()))
            elif op == 'TELEPORT':
                t = _PARTY_TP.match(args)
                if t:
                    d = dict(env)
                    vals = [int(t.group(k)) if t.group(k) else d.get(t.group(k + 1)) for k in (1, 3, 5)]
                    if all(isinstance(v, int) for v in vals):
                        return tuple(vals)
            elif op in ('IF', 'WHILE', 'IFCOMPARE') and tgt is not None:
                todo.append((tgt, stack, env))         # the other branch, after this one
            elif op == 'ELSE' and tgt is not None:
                i = tgt; continue
            elif op == 'CALL_LOCAL' and tgt is not None:
                stack, i = stack + (i + 1,), tgt; continue
            elif op in ('LOCAL_RET', 'END_FUNCTION'):
                if not stack:
                    break
                i, stack = stack[-1], stack[:-1]; continue
            elif op in ('EXIT_GPL', 'JUMP', 'CALL_GLOBAL'):
                break
            i += 1
    return None


def region_exits(gpldata, rid):
    """[(tile_box (x,y,w,h), dest_region, dest_tx, dest_ty, (handler chunk, handler offset))] for region rid."""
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
                out.append((box,) + t + ((chunk, off),))
    return out
