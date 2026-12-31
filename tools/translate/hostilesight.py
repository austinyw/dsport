"""Sight handlers armed on a creature the same script already made hostile (task teaquetzl-wyrmias-scene).

GPL 62@0x111c makes 272 hostile and then registers its sight handler, a scene that opens before the fight. The
sight guard's `!Allegiance(Myself,ENEMY)` (bafbuild.dispatch_guard) would keep such a handler shut for good.

    python tools/translate/hostilesight.py ds1|ds2      # list the registrations
"""
import os
import sys

if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import gplir
from translate.core import unwrap

STARTS_FIGHT_ONLY = {'CLEAR_LOS', 'FIGHT', 'WAIT', 'CLEAR_PIC', 'HUNT'}
# Scenes armed just before the same script makes the creature hostile and sends it to HUNT, with no FIGHT, so DS still
# plays them: {(game, object id, handler chunk, handler address): its HUNT sites}. DS1 GPL 93@0x145e: the guards 59 One-Eye
# tricked come back for the party, and say "Hey, you there! Stop right now!" as they see it (task ds1-untranslated-sites-rest)
ARMED_FIRST = {('ds1', 59, 93, 0x1476): (('GPL ', 93, 0x1471),)}
# GPL 315 calls the neighbouring groups before its unconditional CALL_GLOBAL
# to GPL 23@0x0028 (CLEAR_LOS on SELF, FIGHT). GPL 313@0x0c58 gives HUNT in
# the opposite arm to registration. Only the sight guard needs to change.
REINFORCEMENTS = {('ds2', oid, 315, 0x00d6) for oid in (367, 371)}
ENDS = {'END_FUNCTION', 'EXIT_GPL', 'LOCAL_RET', 'GLOBAL_RET', 'FIGHT'}
# objects that (may, must) be hostile here, the id last CLONEd, (object, HUNT site) given and handlers armed so far
EMPTY = (frozenset(), frozenset(), None, frozenset(), frozenset())


def hostile_value(a, game):
    return a >= 7 if game == 'ds2' else bool(a & 2)


def _obj(e, copy=None):
    """A key for the object an argument names: its id (gname[8] right after a CLONE is the `copy` of that id: GPL
    10@0x0153 makes 24 so), or the text of the expression (another register)."""
    e = unwrap(e)
    if copy is not None and e == ('var', 'gname', 8):
        return copy
    return abs(e[1]) if e[0] == 'name' else repr(e)


def _join(a, b):
    return b if a is None else a if b is None else (a[0] | b[0], a[1] & b[1], a[2] if a[2] == b[2] else None,
                                                       a[3] | b[3], a[4] | b[4])


class Scan:
    def __init__(self, chunks, game):
        """chunks: {(tag, num): gplir.Chunk}"""
        self.chunks, self.game = chunks, game
        self.memo = {}
        # (object id, handler chunk, handler address) -> {'where': {(tag, num, addr)}, 'must': bool,
        #                                                 'hunts': {HUNT sites of the object on a path with the registration}}
        self.found = {}
        self.hunts = {}        # (object id, HUNT site (tag, num, addr)) -> is it always hostile there
        for key, code in chunks.items():
            start = True
            for i in code.ins:
                if start:
                    self.run(key, i.addr, EMPTY)
                start = i.name in ('END_FUNCTION', 'EXIT_GPL', 'LOCAL_RET', 'GLOBAL_RET')

    def set_side(self, st, who, hostile):
        may, must, *rest = st
        return (may | {who}, must | {who}, *rest) if hostile else (may - {who}, must - {who}, *rest)

    def step(self, key, ins, st):
        """The state after `ins` (no jump); records a registration."""
        a = ins.args
        if ins.name == 'CLONE' and unwrap(a[0])[0] == 'name':
            return *st[:2], _obj(a[0]), *st[3:]
        if ins.name == 'SET_OTHER' or "'call'" in repr(a):     # a RANGE, SEARCH, ... sets gname[8]
            st = *st[:2], None, *st[3:]
        if ins.name == 'REQUEST' and len(a) >= 3 and unwrap(a[0]) == ('num', 18) and unwrap(a[2])[0] == 'num':
            return self.set_side(st, _obj(a[1], st[2]), hostile_value(unwrap(a[2])[1], self.game))
        if ins.name == 'HUNT':
            hunt = _obj(a[0], st[2]), key + (ins.addr,)
            self.hunts[hunt] = self.hunts.get(hunt, True) and hunt[0] in st[1]
            for h in st[4]:
                if h[0] == hunt[0]:
                    self.found[h]['hunts'].add(hunt[1])
            return *st[:3], st[3] | {hunt}, st[4]
        if ins.name == 'CREATE_INLOS_TRIGGER' and len(a) >= 3:
            who, off, ch = _obj(a[2], st[2]), unwrap(a[0]), unwrap(a[1])
            if who in st[0] and off[0] == ch[0] == 'num' and ch[1]:
                f = self.found.setdefault((who, ch[1], off[1]), {'where': set(), 'must': False, 'hunts': set()})
                f['where'].add(key + (ins.addr,))
                f['must'] |= who in st[1]
                f['hunts'] |= {site for o, site in st[3] if o == who}
                return *st[:4], st[4] | {(who, ch[1], off[1])}
        return st

    def run(self, key, addr, st0):
        """The state when the code at `addr` returns, None if it never does (recursion counts as never)."""
        mk = key, addr, st0
        if mk in self.memo:
            return self.memo[mk]
        self.memo[mk] = None
        code = self.chunks.get(key)
        k0 = code.index(addr) if code else None
        if k0 is None:
            self.memo[mk] = st0
            return st0
        states, todo, out = {k0: st0}, [k0], None

        def go(k, st):
            if k is None or k >= len(code.ins):
                return
            new = _join(states.get(k), st)
            if new != states.get(k):
                states[k] = new
                todo.append(k)

        def past(e):                           # the target of a branch not taken: past an ELSE there
            k = code.index(gplir.addr_of(e)) if e else None
            return k + 1 if k is not None and code.ins[k].name == 'ELSE' else k

        while todo:
            k = todo.pop()
            ins, st = code.ins[k], states[k]
            if ins.name in ENDS:
                if ins.name in ('LOCAL_RET', 'GLOBAL_RET', 'END_FUNCTION'):
                    out = _join(out, st)
                continue
            if ins.name in ('CALL_LOCAL', 'CALL_GLOBAL'):
                to = unwrap(ins.args[0])
                ck = key if ins.name == 'CALL_LOCAL' else ('GPL ', unwrap(ins.args[1])[1])
                st = self.run(ck, to[1], st) if to[0] == 'num' else st
                if st is not None:
                    go(k + 1, st)
                continue
            if ins.name in ('ELSE', 'WEND'):
                go(code.index(gplir.addr_of(ins.args[0])), st)
                if ins.name == 'WEND':
                    go(k + 1, st)
                continue
            if ins.name in ('IF', 'WHILE'):
                go(code.index(code.false_target(ins)), st)
            elif ins.name in ('IFCOMPARE', 'ORELSE'):
                go(past(ins.args[-1]), st)
            go(k + 1, self.step(key, ins, st))
        self.memo[mk] = out
        return out


def scan(gpldata, field_types, game):
    """The Scan of all GPL and MAS chunks: its `found` holds the sight handlers registered on a creature the same
    script made hostile before (object key: an id, or the text of a register)."""
    chunks = {}
    for tag in ('GPL ', 'MAS '):
        for num in sorted(gpldata.types.get(tag, {})):
            try:
                chunks[tag, num] = gplir.Chunk(gpldata, tag, num, field_types)
            except Exception:
                continue
    return Scan(chunks, game)


def starts_fight_only(code, off):
    """Does the handler at `off` do nothing but start the fight?"""
    k = code.index(off)
    for i in code.ins[k:] if k is not None else ():
        if i.name in ENDS:
            return True
        if i.name not in STARTS_FIGHT_ONLY:
            return False
    return True


def clears_itself(code, off, who):
    """Does the handler at `off` take its own trigger off before its first branch or text? Then it runs once per
    registration, and without the hostile guard it cannot start again in the fight that follows."""
    k = code.index(off)
    for i in code.ins[k:] if k is not None else ():
        a = [unwrap(x) for x in i.args]
        own = a[-1:] in ([('var', 'gname', 6)], [('name', who)], [('name', -who)]) if a else False
        if own and (i.name == 'CLEAR_LOS' or i.name == 'CREATE_INLOS_TRIGGER' and a[1] == ('num', 0)):
            return True
        if i.name == 'CALL_LOCAL' and a[0][0] == 'num' and clears_itself(code, a[0][1], who):   # GPL 18@0x016c
            return True
        if i.name in ENDS or i.name in ('IF', 'WHILE', 'COMPARE', 'CALL_LOCAL', 'CALL_GLOBAL', 'PRINT_STRING'):
            return False
    return False


def armed_hostile(gpldata, field_types, game):
    """({(object id, handler chunk, handler address)}, {(object id, GPL chunk, HUNT address)}): the sight handlers that must run although their creature is
    hostile (bafbuild.dispatch_guard). The registering script always made it hostile first, the handler does more
    than start the fight, and it runs once. And the HUNTs these creatures get from their own script
    (bafbuild.own_hunt_block): on a path with the registration, or when they are hostile already. The others (DS1
    37 in GPL 145@0x0171, which attacks without a word) stay an ActionOverride: that block waits for a hostile one."""
    s = scan(gpldata, field_types, game)
    out = set()
    for (who, ch, off), f in s.found.items():
        code = s.chunks.get(('GPL ', ch))
        if f['must'] and isinstance(who, int) and code and not starts_fight_only(code, off) \
                and clears_itself(code, off, who):
            out.add((who, ch, off))
    who = {o for o, _, _ in out}
    sites = {(o, site) for o, ch, off in out for site in s.found[o, ch, off]['hunts']} | \
            {(o, site) for (o, site), hostile in s.hunts.items() if hostile and o in who}
    out.update((o, ch, off) for g, o, ch, off in REINFORCEMENTS if g == game)
    for (g, o, ch, off), hunts in ARMED_FIRST.items():
        if g == game:
            out.add((o, ch, off))
            sites |= {(o, site) for site in hunts}
    return out, {(o, num, addr) for o, (tag, num, addr) in sites if tag == 'GPL '}


def main():
    import gpl
    import paths
    from gff import GFF, game_file
    game = sys.argv[1]
    data = GFF(game_file(paths.DS2_DATA if game == 'ds2' else paths.DS1_DATA, 'GPLDATA.GFF'))
    s = scan(data, gpl.field_types(data), game)
    opened, hunts = armed_hostile(data, gpl.field_types(data), game)
    trivial = 0
    for (who, ch, off), f in sorted(s.found.items(), key=lambda x: (x[0][1], x[0][2], str(x[0][0]))):
        code = s.chunks.get(('GPL ', ch))
        if code is None or starts_fight_only(code, off):
            trivial += 1
            continue
        where = ', '.join(f'{t.strip()} {n}@{a:#06x}' for t, n, a in sorted(f['where']))
        k = code.index(off)
        head = ' '.join(i.name for i in code.ins[k:k + 7])
        guard = 'no hostile guard' if (who, ch, off) in opened else 'guarded'
        print(f"{guard}: {who} GPL {ch}@{off:#06x} {'always' if f['must'] else 'may be'} hostile; armed at {where}; {head}")
    print(f'{trivial} more only start the fight')
    for who, ch, at in sorted(hunts):
        print(f'HUNT by its own script: {who} GPL {ch}@{at:#06x}')


if __name__ == '__main__':
    main()
