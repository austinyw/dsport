"""Move triggers that a handler or a dialog registers (task gpl-sites-ds2-rooms).

An IE area has all its regions from the start, so the box of such a trigger is a region whose script also tests a
latch, DSMV<rr>_<chunk>_<address of the handler>: the CREATE sets it, and the region's init clears it. That is DS2's
own rule (yuan-ti dsun-exe-reference, "Trigger lists"): entering a region first removes the old region's triggers and
then runs its MAS, and registering a trigger again with the same key replaces it. A CREATE of the init itself for one
of these boxes sets the latch too.

usage: movelatch.py --selftest
"""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gplir

# {game: {(chunk, address of the CREATE): the regions the party can be in there}}. A site not listed here stays a TODO.
SITES = {'ds2': {
    # the volcano's eruption (GPL 200@0x049b): the spiral stairs down and both sides of the temple's door. Before it,
    # the door's guards let the party pass (GPL 207, 209, 216). GPL 218@0x01e6 runs it in region 61 as well.
    (200, 0x0D2A): (61, 62), (200, 0x0D39): (61, 62), (200, 0x0D48): (61, 62),
    (265, 0x024F): (57,),                # the umber hulk's tunnel, once it has gone
    (272, 0x015A): (57,),                # the way down into the Old Digs, once the miners' way there is open
}}
# {game: {(chunk, address): (region, address)}}: CREATEs of a box that the region's MAS registers on every entry, with
# the same handler, at that address
SAME = {'ds2': {(38, 0x0B34): (1, 0x02B7)}}

# {game: {(chunk, address of the CREATE): (region, (chunk, address) of the handler)}}: a box of 3 x 3 cells round the
# party's own, so the next step of the party sets it off. DS2 GPL 19@0x02b7: Nnamdi in the pit, "Don't move! The snake will
# strike if you so much as twitch!" An IE region cannot be laid at run time: the CREATE keeps the place of Player1, and
# the region's script compares it with where Player1 is while that member has something to do (party_box_blocks).
PARTY_BOX = {'ds2': {(19, 0x02B7): (0x43, (5, 0x04F5))}}
WAS_AT, IS_AT = 'DSMVWAS', 'DSMVNOW'     # globals: the point of Player1's cell then and now
_CELL = ('bin', (('var', 'gname', 1), '*', ('num', 1000), '+', ('var', 'gname', 2)))


def _move(ins):
    """(box, handler address, chunk, who) of a CREATE_MOVE_..., None when one is computed."""
    if any(a[0] != 'num' for a in ins.args):
        return None
    v = [a[1] for a in ins.args]
    return ((v[0], v[1], 1, 1), *v[2:5]) if ins.name == 'CREATE_MOVE_TILE_TRIGGER' else (tuple(v[:4]), *v[4:7])


def _at(g, tag, num, addr):
    c = gplir.Chunk(g, tag, num)
    return c.ins[c.index(addr)]


@functools.lru_cache(maxsize=2)
def _boxes(g, game):
    """{region: [(box, address, chunk, who)]} of SITES and conditional init registrations."""
    out = {}
    if game == 'ds1':
        # MAS26 calls GPL 28@0260 before the caravan boxes. EXIT_GPL there ends
        # the init, so only paths reaching the CREATEs may arm these handlers.
        out[26] = [_move(_at(g, 'MAS ', 26, addr))
                   for addr in (0x158, 0x167, 0x176, 0x185, 0x194, 0x1A3, 0x1B2)]
    for (chunk, addr), regions in sorted(SITES.get(game, {}).items()):
        for r in regions:
            out.setdefault(r, []).append(_move(_at(g, 'GPL ', chunk, addr)))
    return out


def boxes(g, game, region):
    """[(box, address, chunk, who)] of the region's latched triggers."""
    return _boxes(g, game).get(region, [])


def clear_of(g, game, region, x, y):
    """The cell where the party's other members arrive when Player1 arrives at x, y: two cells further from a
    latched box that x, y touches from outside, else x, y itself."""
    if game == 'ds1':  # init-only boxes need no displacement for later registration
        return x, y
    for (bx, by, w, h), _off, _ch, _who in boxes(g, game, region):
        dx = (x == bx + w) - (x == bx - 1)
        dy = (y == by + h) - (y == by - 1)
        if dx and by <= y < by + h or dy and bx <= x < bx + w:
            return x + 2 * dx, y + 2 * dy
    return x, y


def var(region, chunk, off):
    return f'DSMV{region:02X}_{chunk}_{off}'


def party_boxes(game, region):
    """[(chunk, address of the handler, latch)] of PARTY_BOX in the region."""
    return sorted({(*h, var(r, *h)) for r, h in PARTY_BOX.get(game, {}).values() if r == region})


def party_cell(name, ctx):
    """The point of the cell Player1 stands on into the global `name` -> actions."""
    from translate import runtime
    return runtime.keep_code(name, _CELL, {'getxy': 'Player1'}, None, ctx)


def party_step(latch, ctx):
    """The area block that looks where Player1 is while the box `latch` waits; not while that member stands idle."""
    return '\n'.join([f'// the box round the party ({latch}): has Player1 left the cell?', 'IF', f'  Global("{latch}","GLOBAL",1)',
                      '  !ObjectActionListEmpty(Player1)', 'THEN', '  RESPONSE #100',
                      *(f'    {a}' for a in party_cell(IS_AT, ctx)), '    Continue()', 'END', ''])


def clears(g, game, region):
    """The actions that forget the region's latched triggers: its init's first."""
    return [f'SetGlobal("{v}","GLOBAL",0)' for v in sorted({var(region, ch, off) for _b, off, ch, _w in boxes(g, game, region)}
                                                         | {v for _c, _o, v in party_boxes(game, region)})]


def sets(ctx, chunk, addr, ins):
    """(actions, why it is not translated or None) for a CREATE_MOVE_... in a handler or a dialog. All the regions of
    the site get their latch: the party is in one of them, and the others' inits clear theirs."""
    game = ctx.game
    if (chunk, addr) in PARTY_BOX.get(game, {}):
        region, handler = PARTY_BOX[game][chunk, addr]
        return party_cell(WAS_AT, ctx) + [f'SetGlobal("{IS_AT}","GLOBAL",0)', f'AddGlobals("{IS_AT}","{WAS_AT}")',
                                          f'SetGlobal("{var(region, *handler)}","GLOBAL",1)'], None
    if (chunk, addr) in SAME.get(game, {}):
        region, mas = SAME[game][chunk, addr]
        return [], f'move trigger registered again; no effect: MAS {region}@{mas:#06x} registers this box with this handler on every entry'
    move = _move(ins)
    if move is None:
        return [], 'move trigger with computed arguments, registered by a handler'
    regions = SITES.get(game, {}).get((chunk, addr))
    if regions is None:
        return [], 'move trigger registered by a handler'
    return [f'SetGlobal("{var(r, move[2], move[1])}","GLOBAL",1)' for r in regions], None


def selftest():
    import paths
    from gff import GFF, game_file
    g = GFF(game_file(paths.DS2_DATA, 'GPLDATA.GFF'))
    got = boxes(g, 'ds2', 62)
    assert got == [((111, 45, 8, 6), 3710, 200, 0), ((42, 47, 1, 3), 3616, 200, 0), ((46, 47, 1, 3), 3616, 200, 0)], got
    assert clear_of(g, 'ds2', 62, 47, 48) == (49, 48)     # inside the temple's door
    assert clear_of(g, 'ds2', 62, 42, 48) == (42, 48)     # in the outer box itself
    assert clears(g, 'ds2', 62) == ['SetGlobal("DSMV3E_200_3616","GLOBAL",0)', 'SetGlobal("DSMV3E_200_3710","GLOBAL",0)']
    assert not boxes(g, 'ds2', 1) and not boxes(g, 'ds1', 62)
    for (chunk, addr), (region, mas) in SAME['ds2'].items():
        assert _move(_at(g, 'GPL ', chunk, addr)) == _move(_at(g, 'MAS ', region, mas)), (chunk, addr)
    assert all(who < 2 for r in _boxes(g, 'ds2').values() for *_m, who in r)     # no creature sets one off
    ins = _at(g, 'GPL ', 19, 0x02B7)
    assert (ins.args[4][1], ins.args[5][1]) == PARTY_BOX['ds2'][19, 0x02B7][1][::-1]
    assert clears(g, 'ds2', 0x43) == ['SetGlobal("DSMV43_5_1269","GLOBAL",0)']
    print('movelatch selftest ok')


if __name__ == '__main__':
    selftest()
