"""DS merchants -> IE stores (task shops-to-sto).

A DS merchant is an object that SHOP(obj) opens: the trade screen lists that object's own items, which the
GPL gives it beforehand (GIVE(n, item, merchant, 9999), often a random stocking loop; GPL 71, 185).
The port writes one STO per merchant whose stock is every item the scripts can give it, and translates
SHOP(merchant) to StartStore(<that STO>, LastTalkedToBy(Myself)).

Merchants and stock are found statically, before translation (scan):
  - SHOP(name(-id)) anywhere: object id is a merchant; GIVE(n, item, name(-id), NEW) anywhere is its stock.
  - SHOP(gname[6|7]) (the object running the code) reached from an object's talk entry: that object is a
    merchant; GIVE(n, item, gname[6|7], NEW) reached from the same entry is its stock.
A random loop's GIVE sites each count once, so the stock is the union of what the loop can draw (GPL 185:
12 draws over 15 cases, 10 distinct items). The GIVEs still run (the merchant's CRE gets the items); the STO
is what the party trades with.
"""
import collections
import os

import gplir
from translate import core as C

NEW = 9999
# Merchants with the Identify service: {DS merchant object id: gold per item} (task identify-service-ds1-stores).
# Athas has no temples and magic is outlawed, so only a merchant whose story fits identifies:
#   107 Kel (D1RG1A caravan wagon): a former mage who sells 'unique items collected from all over Athas'
#   under a false name ('I dare not even practice as a mage any longer', @2192/@2322). Item values are
#   large (a +1 Axe is 18300), so 500 rather than BG2's 100.
IDENTIFY = {'ds1': {107: 500}}
# Identify-only stores of non-merchants (task identify-algernon-scribe): {game: {object id: (dialog, the
# menu text that gets an extra reply, gold per item)}}. DS1's scribe Algernon (78, D1RG07 'Sage') tells
# about magic items in his dialog ('ask about any item and I will elucidate', @735); the port lets him
# identify them too, at twice BG2's 100 gold (user, 2026-12-04). His category menu (@742) gets a reply
# that opens his store ST000078 (no stock, neither buys nor sells; plain.storesrc identify_only).
SCRIBES = {'ds1': {78: ('G2110001', 'What kind of magic item do you want to know about?', 200)}}
SCRIBE_REPLY = 'Can you identify some of our items?'
# Inns offering rooms to rent (task tavern-rooms): {game: {DS merchant oid: [peasant, merchant, noble, royal]}}
# Prices in ceramic pieces; None = room type not offered. Better rooms only in nicer places:
#   233 Melkor (Gedron, D1RG03): settled village -> Peasant, Merchant, Noble
#   283 Bowyer (Teaquetzl, D1RG0B): free-slave village -> Peasant, Merchant
#   234 Serf (Draj's fields, D1RG26): rough shelter in the fields -> Peasant only
ROOMS = {
    'ds1': {
        233: [5, 15, 40, None],
        283: [4, 12, None, None],
        234: [2, None, None, None],
    },
}
# Healers selling cleric spells (task temple-services): {game: {object id: (dialog, the menu text that gets
# an extra reply, [(SPL resref, gold)])}}. Athas has no temples and magic is outlawed, so the BG2 temple
# screen goes to the one DS1 character who heals for others: Linara (118, D1RG03 Gedron), 'the healer for
# this village' who 'uses my powers to aid the villagers' (@238/@242). Her dialog's menu (@6, 'What do you
# say?') gets a reply that opens her cures-only store ST000118. The spells are DS1's own cleric cures
# (DSUN catalogue ids, tools/spells.py SPELLS); prices are a port choice next to the inns' 2-40.
HEALERS = {'ds1': {118: ('G0680001', 'What do you say?',
                         [('DSSP072', 15), ('DSSP097', 40), ('DSSP095', 50), ('DSSP119', 60), ('DSSP113', 75)])}}
HEALER_REPLY = 'Can you tend to our wounds and ills?'
SELF = (6, 7)                       # gname slots that hold the object running the code
# Stock a loop hands out by number, which _gives cannot name: DS2 GPL 153@0x0469 gives Notaku (58) one of three
# potions from each of 31940-31942, 31950-31952 and 31960-31962 (RAND(2) + base); the union, as for any loop.
ROLLED_STOCK = {'ds2': {58: [b + k for b in (31940, 31950, 31960) for k in range(3)]}}
# What a merchant pays, in percent of the value (sell_markup 100: what they ask). DSUN.EXE of DS2 offers the full
# value unless REQUEST 28 changes it (file 0x90F4D-0x90F65); DS1's trade rules are not decoded (storesrc.DEFAULTS).
BUY_MARKUP = {'ds2': 100}


def sto_name(oid):
    return f'ST{oid:06d}'


def _self(e):
    e = C.unwrap(e)
    return e[0] == 'var' and e[1] == 'gname' and e[2] in SELF


def walk(ctx, chunk, start, limit=20000):
    """Every instruction reachable from (chunk, start), all branches taken, calls followed (static chunk)."""
    seen, work = set(), [(chunk, start, ())]
    while work:
        c, a, stack = work.pop()
        if (c, a, stack[-1:]) in seen or len(seen) > limit:
            continue
        seen.add((c, a, stack[-1:]))
        ch = ctx.chunk(c); k = ch.index(a)
        if k is None:
            continue
        ins = ch.ins[k]; n = ins.name; nxt = a + ins.size
        yield c, ins
        if n == 'EXIT_GPL':
            continue
        if n in ('LOCAL_RET', 'END_FUNCTION'):
            if stack:
                work.append((*stack[-1], stack[:-1]))
            continue
        if n in ('IF', 'WHILE'):
            work += [(c, nxt, stack), (c, ch.false_target(ins), stack)]
        elif n == 'IFCOMPARE':
            work += [(c, nxt, stack), (c, gplir.addr_of(ins.args[1]), stack)]
        elif n in ('ELSE', 'WEND', 'JUMP'):
            work.append((c, gplir.addr_of(ins.args[0]), stack))
        elif n == 'ORELSE':
            work += [(c, nxt, stack), (c, gplir.addr_of(ins.args[0]), stack)]
        elif n == 'MENU':                   # each entry calls its function, which returns after the MENU
            work.append((c, nxt, stack))
            if len(stack) < 12:
                work += [(c, gplir.addr_of(f), stack + ((c, nxt),)) for _t, f, _cond in ins.extra['entries']]
        elif n in ('CALL_LOCAL', 'CALL_GLOBAL'):
            tc = c if n == 'CALL_LOCAL' else C.static(ins.args[1], {}, c)
            if isinstance(tc, int) and len(stack) < 12:
                work.append((tc, gplir.addr_of(ins.args[0]), stack + ((c, nxt),)))
            else:
                work.append((c, nxt, stack))
        else:
            work.append((c, nxt, stack))


def _gives(ins, c):
    """GIVE(n, item, to, NEW) inside ins (also inside ACCUM expressions) -> [(to expr, item oid, n)]."""
    out = []

    def visit(x):
        if isinstance(x, tuple):
            if x and x[0] == 'call':
                visit_ins(x[1])
            else:
                for y in x:
                    visit(y)

    def visit_ins(i):
        if i.name == 'GIVE' and len(i.args) >= 4 and C.static(i.args[3], {}, c) == NEW:
            n, item, to = C.static(i.args[0], {}, c), C.static(i.args[1], {}, c), C.unwrap(i.args[2])
            oid = C.name_value(item)
            if not C.item_res(oid):
                # GPL 185 stocks with the item and the receiver swapped: GIVE(1, gname[7], item, NEW)
                alt = C.name_value(C.static(i.args[2], {}, c))
                if C.item_res(alt):
                    oid, to = alt, C.unwrap(i.args[1])
            if isinstance(n, int) and oid is not None:
                out.append((to, oid, max(1, n)))
        for a in i.args:
            visit(a)
    visit_ins(ins)
    return out


def _shops(ins):
    """SHOP(x) in ins -> [x]."""
    return [C.unwrap(ins.args[0])] if ins.name == 'SHOP' and ins.args else []


def _routine_clones(ch, ins):
    """The objects CLONEd in the routine around `ins` (back to the RET or EXIT before it): a DS2 salesman who opens
    the wares of a merchant he makes for it (GPL 148@0x0d81: `CLONE(name(-152), ..); SET_OTHER(gname[8]);
    SHOP(gname[12])`) -> [oid]."""
    k, out = ch.index(ins.addr), []
    while k and ch.ins[k - 1].name not in ('LOCAL_RET', 'END_FUNCTION', 'EXIT_GPL'):
        k -= 1
        work = list(ch.ins[k].args) + ([ch.ins[k]] if ch.ins[k].name == 'CLONE' else [])
        while work:
            x = work.pop()
            if isinstance(x, (tuple, list)):
                work.extend(x)
            elif getattr(x, 'name', None) == 'CLONE' and C.unwrap(x.args[0])[0] == 'name':
                out.append(C.unwrap(x.args[0])[1])
    return out


def _caller_clones(ch, ins):
    """... or made just before the CALL_LOCAL of the routine that starts at `ins` (GPL 155@0x10be, a salesman's three
    lots: 320, 324, 325) -> [oid]."""
    out = []
    for k, i in enumerate(ch.ins):
        if k and i.name == 'CALL_LOCAL' and gplir.addr_of(i.args[0]) == ins.addr and ch.ins[k - 1].name == 'CLONE':
            who = C.unwrap(ch.ins[k - 1].args[0])
            if who[0] == 'name':
                out.append(who[1])
    return out


def _made_for(ch, ins):
    return _routine_clones(ch, ins) or _caller_clones(ch, ins)


def _other(e):
    return e[0] == 'var' and e[1] == 'gname' and e[2] in (C.REG_OTHER, C.REG_OTHER1)


def _script_talkers(ctx):
    """TALKTO triggers of a named object that another script registers (DS2 GPL 45@0x0c6b: the travelling merchant
    131) -> [(oid, chunk, offset)]; talk_triggers has the region masters' only."""
    out = []
    for c in sorted(ctx.g.types.get('GPL ', {})):
        for ins in ctx.chunk(c).ins:
            if ins.name == 'CREATE_TALKTO_TRIGGER' and C.unwrap(ins.args[2])[0] == 'name':
                off, ch = (C.static(a, {}, c) for a in ins.args[:2])
                if isinstance(off, int) and isinstance(ch, int):
                    out.append((abs(C.unwrap(ins.args[2])[1]), ch, off))
    return out


def scan(ctx, talk_entries):
    """talk_entries: [(oid, chunk, offset)] of every talk trigger. Sets ctx.stores = {oid: Counter(ITM)}."""
    ds2 = getattr(ctx, 'game', 'ds1') == 'ds2'
    named_stock = collections.defaultdict(collections.Counter)
    merchants = set()
    for c in sorted(ctx.g.types.get('GPL ', {})):
        for ins in ctx.chunk(c).ins:
            for e in _shops(ins):
                if e[0] == 'name':
                    merchants.add(e[1])
                elif ds2 and _other(e):
                    merchants.update(_made_for(ctx.chunk(c), ins))
            for to, item, n in _gives(ins, c):
                if to[0] == 'name' and C.item_res(item):
                    named_stock[to[1]][C.item_res(item)] += n
    own_stock = collections.defaultdict(collections.Counter)
    ctx.shop_talkers = collections.defaultdict(set)              # dialog -> the merchants whose talk it is
    for oid, ch, off in sorted(set(talk_entries) | set(_script_talkers(ctx) if ds2 else ())):
        sites, stock = set(), collections.Counter()
        for c, ins in walk(ctx, ch, off):
            if (c, ins.addr) in sites:
                continue
            sites.add((c, ins.addr))
            if any(_self(e) or ds2 and _other(e) and not _made_for(ctx.chunk(c), ins) for e in _shops(ins)):
                merchants.add(oid)
                ctx.shop_talkers[f'G{ch:03d}{off:04X}'].add(oid)
            for to, item, n in _gives(ins, c):
                if _self(to) and C.item_res(item):
                    stock[C.item_res(item)] += n
        own_stock[oid] |= stock
    ctx.stores = {m: named_stock[m] + own_stock[m] for m in sorted(merchants)}
    for oid, ids in ROLLED_STOCK.get(getattr(ctx, 'game', 'ds1') or 'ds1', {}).items():
        if oid in ctx.stores:
            ctx.stores[oid].update(C.item_res(i) for i in ids if C.item_res(i))
    for oid in list(_scribes(ctx)) + list(_healers(ctx)):
        ctx.stores.setdefault(oid, collections.Counter())
    return ctx.stores


def _scribes(ctx):
    return SCRIBES.get(getattr(ctx, 'game', 'ds1') or 'ds1', {})


def _healers(ctx):
    return HEALERS.get(getattr(ctx, 'game', 'ds1') or 'ds1', {})


def scribe_replies(b):
    """A built DialogBuilder b: when it is a scribe's (SCRIBES) or a healer's (HEALERS) dialog, add the
    identify or healing reply to each state that says the menu text. The reply opens the service-only store
    when the dialog ends. Hidden while the owner is hostile (task linara-healing-story-gating: a click on an enemy
    attacks, but the Talk button still reaches the dialog, e.g. Linara after DS116 turns Gedron hostile). The
    story states that end her service (@188/@190 lead to @196, she leaves) never reach the menu."""
    calm = ('not', ('lit', 'Allegiance(Myself,ENEMY)'))
    services = [(oid, d, m, SCRIBE_REPLY) for oid, (d, m, _) in _scribes(b.ctx).items()] + \
        [(oid, d, m, HEALER_REPLY) for oid, (d, m, _) in _healers(b.ctx).items()]
    for oid, dialog, menu, reply in services:
        if b.name.upper() != dialog:
            continue
        for s in b.states:
            if s['text'].strip() == menu and not any(t['text'] == reply for t in s['trans']):
                s['trans'].append({'text': reply, 'cond': calm,
                                   'actions': [f'StartStore("{sto_name(oid)}",LastTalkedToBy(Myself))'],
                                   'next': 'END'})
                b.ctx.opened_stores = getattr(b.ctx, 'opened_stores', set()) | {oid}


def add_carried(ctx, carried):
    """Add each merchant's RDFF pack ({oid: [ITM resref]}) to its stock: most merchants (Jark, Kel, Maris, the
    Weapon Merchant) are stocked only this way."""
    for oid, res in carried.items():
        if oid not in _scribes(ctx) and oid not in _healers(ctx):   # a scribe only identifies, a healer heals
            ctx.stores[oid] = ctx.stores[oid] + collections.Counter(res)


def merchant(e, ctx, dialog=None, env=None):
    """SHOP's object -> merchant id: name(-id), or the object running the code (the script's owner, else the
    only speaker of the talk dialog being built)."""
    e = C.unwrap(e)
    if e[0] == 'name':
        return e[1]
    if env and _other(e):                   # a merchant made for this trade, or the speaker (SET_OTHER(gname[7]))
        oid = C.obj_id(e, env, None)
        if oid is not None:
            return abs(oid)
        if C.obj_ref(e, env, None) != 'Myself':
            return None
    if _self(e) or env and _other(e):
        if ctx.owner is not None:
            return ctx.owner
        speakers = sorted(ctx.speakers.get(dialog, ()) or getattr(ctx, 'shop_talkers', {}).get(dialog, ())) if dialog else []
        stocked = [s for s in speakers if s in getattr(ctx, 'stores', {})]
        return (stocked or speakers or [None])[0]
    return None


def shop_action(ins, ctx, dialog=None, env=None):
    """SHOP(x) -> ([actions], why)."""
    oid = merchant(ins.args[0], ctx, dialog, env)
    return open_shop(oid, ctx)


def closed_hours(oid):
    """Only merchandise closes. Inn and tavern inventories remain accessible too."""
    from translate import rumours
    if oid in ROOMS.get(C.GAME, {}) or oid in rumours.TAVERNS.get(C.GAME, {}):
        return ('const', False)
    # Ship-096 dusk is 21:00-21:59, night 22:00-05:59. Time(6) starts at 05:30.
    return ('and', [('or', [('lit', 'TimeOfDay(1)'), ('lit', 'TimeOfDay(2)')]),
                    ('not', ('lit', 'Time(6)'))])


def limit_hours(b):
    """Split finished SHOP exits before adding service replies. Forking during GPL
    traversal changes path expansion and loses Notaku's stock check (153@04a2)."""
    if not b.shop_hours:
        return
    refusal = len(b.states)
    for state in b.states:
        exits = []
        for t in state['trans']:
            actions = t['actions']
            closed = b.shop_hours.get(actions[-1]) if actions else None
            if not closed:
                exits.append(t)
                continue
            exits.append(dict(t, cond=C.simplify(('and', [t['cond'], C.negate(closed)]))))
            # Keep pre-trade actions, but don't queue text for a store that never opens.
            before = [a for a in actions[:-1] if not a.startswith('SetToken("DSCLOSE",')]
            exits.append(dict(t, cond=C.simplify(('and', [t['cond'], closed])),
                              actions=before, next=refusal))
        state['trans'] = exits
    reset = []
    if C.GAME == 'ds2':
        from translate import ds2req
        reset = [f'SetGlobal("{v}","GLOBAL",0)' for v in ds2req.PRICES]
    b.states.append({'text': 'Come back in the morning.',
                     'trans': [{'text': None, 'cond': ('const', True), 'actions': reset, 'next': 'END'}]})


def open_shop(oid, ctx):
    if oid is None:
        return [], 'SHOP of a computed object'
    if oid not in getattr(ctx, 'stores', {}):
        return [], f'SHOP of object {oid}, which has no store'
    ctx.opened_stores = getattr(ctx, 'opened_stores', set()) | {oid}
    return [f'StartStore("{sto_name(oid)}",LastTalkedToBy(Myself))'], None


def write_sources(ctx, cre_names, src_dir):
    """Stage A: <src>/stores/<STO>.yaml per merchant (plain.storesrc). cre_names: {oid: display name}."""
    from plain import storesrc
    d = os.path.join(src_dir, 'stores')
    if os.path.isdir(d):
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    from translate import rumours
    taverns = rumours.write(ctx, os.path.join(src_dir, 'dlg'))      # drinks + rumour DLG per tavern keeper
    n = 0
    game = getattr(ctx, 'game', 'ds1') or 'ds1'
    for oid, stock in sorted(getattr(ctx, 'stores', {}).items()):
        name = cre_names.get(oid) or f'Merchant {oid}'
        res, drinks = taverns.get(oid, ('', []))
        scribe = _scribes(ctx).get(oid)
        id_price = scribe[2] if scribe else IDENTIFY.get(game, {}).get(oid, 0)
        rooms = ROOMS.get(game, {}).get(oid, ())
        healer = _healers(ctx).get(oid)
        storesrc.dump(os.path.join(d, sto_name(oid) + '.yaml'), sto_name(oid), oid,
                      ctx.string_ref(name), [] if scribe or healer else sorted(stock.items()), drinks, res,
                      id_price, identify_only=bool(scribe), rooms=rooms,
                      cures=healer[2] if healer else (), cures_only=bool(healer),
                      buy_markup=BUY_MARKUP.get(game))
        n += 1
    return n
