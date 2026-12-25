"""Plaintext sources for stores: <src>/stores/<STO>.yaml -> <STO>.STO (task shops-to-sto).

Same YAML subset as plain/areasrc.py (key: <JSON value>; a list key, then "  - <JSON item>" lines):
    # comment
    name: "ST000233"            the STO resref
    merchant: 233               DS object id of the merchant (StartStore in its dialog)
    title: "@123"               store name, an @id of text/strings.tra
    sell_markup: 100            % of the item price the party pays
    buy_markup: 50              % the merchant pays for the party's items
    buys: [0, 1, ...]           item types (itemtype.2da rows) the merchant buys; [] buys nothing
    id_price: 100               optional: gold per item identified; > 0 adds the Identify service (task
                                item-identification); absent or 0: none (translate/stores.IDENTIFY picks DS1's)
    identify_only: true         optional: the store neither buys nor sells, it only identifies (STO flags =
                                identify; DSStore drops the Buy & Sell view). Algernon the scribe (task
                                identify-algernon-scribe, translate/stores.SCRIBES)
    drinks:                     optional (task tavern-drinks-rumors): adds the Drinks service
      - ["@124", 3, 15]         drink name (@id), price in gold, strength (intoxication; DSStore's rumour chance)
    rumours: "DSRUMGED"         the tavern rumour DLG the drinks draw from (translate/rumours.py)
    rooms: [5, 15, 40, null]    optional (task tavern-rooms): Peasant/Merchant/Noble/Royal prices; null = not offered
    cures:                      optional (task temple-services): adds the Healing service (STO cures)
      - ["DSSP072", 20]         SPL resref cast on the chosen character, price in gold
    cures_only: true            optional: the store neither buys nor sells, it only heals (a healer:
                                translate/stores.HEALERS)
    stock:
      - ["DI01012", 2]          ITM resref, amount in stock
Prices are the ITM prices (the DS item values, tools/items.py). The markups are a port choice (DS1's own
trade rules are not decoded yet), so they stay editable here.
"""
import os

from ie import formats as F
from plain.areasrc import _json, parse

ITEM_TYPES = 40                  # rows of gemrb/override/itemtype.2da
DEFAULTS = {'sell_markup': 100, 'buy_markup': 50, 'buys': list(range(ITEM_TYPES))}


def dump(path, name, oid, title, stock, drinks=(), rumours='', id_price=0, identify_only=False, rooms=(),
         cures=(), cures_only=False, buy_markup=None):
    out = [f'# {name}: store source (tools/plain/storesrc.py), DS merchant object {oid}',
           f'name: {_json(name)}', f'merchant: {oid}', f'title: {_json(title)}']
    out += [f'{k}: {_json([] if (identify_only or cures_only) and k == "buys" else v)}' 
            for k, v in dict(DEFAULTS, **({'buy_markup': buy_markup} if buy_markup else {})).items()]
    if id_price:
        out.append(f'id_price: {id_price}')
    if identify_only:
        out.append('identify_only: true')
    if drinks:
        out += ['drinks:'] + [f'  - {_json(list(d))}' for d in drinks] + [f'rumours: {_json(rumours)}']
    if rooms and any(p is not None for p in rooms):
        out.append(f'rooms: {_json(list(rooms))}')
    if cures:
        out += ['cures:'] + [f'  - {_json([res, price])}' for res, price in cures]
    if cures_only:
        out.append('cures_only: true')
    out += ['stock:'] + [f'  - {_json([res, n])}' for res, n in stock] if stock else ['stock: []']
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')


def load(path, strref):
    v = parse(open(path, encoding='utf-8').read(), path)
    t = v.get('title')
    if not (isinstance(t, str) and t.startswith('@') and t[1:].isdigit()):
        raise ValueError(f'{path}: title must be "@id", not {t!r}')
    vals = dict(DEFAULTS, **{k: v[k] for k in DEFAULTS if k in v})
    id_price = int(v.get('id_price', 0))
    drinks = []
    for d in v.get('drinks', []):
        if not (isinstance(d[0], str) and d[0].startswith('@') and d[0][1:].isdigit()):
            raise ValueError(f'{path}: drink name must be "@id", not {d[0]!r}')
        drinks.append((strref(int(d[0][1:])), int(d[1]), int(d[2])))
    rooms_list = v.get('rooms') or ()
    if rooms_list and len(rooms_list) != 4:
        raise ValueError(f'{path}: rooms must have 4 entries, not {rooms_list!r}')
    rooms_mask = sum(1 << i for i, p in enumerate(rooms_list) if p is not None)
    room_prices = tuple(int(p) if p is not None else 0 for p in rooms_list) if rooms_list else (0, 0, 0, 0)
    cures = [(str(r), int(p)) for r, p in v.get('cures', [])]
    trade = 0 if v.get('identify_only') or v.get('cures_only') else F.STO_BUY | F.STO_SELL
    if v.get('identify_only') and id_price <= 0:
        raise ValueError(f'{path}: identify_only needs id_price > 0')
    if v.get('cures_only') and not cures:
        raise ValueError(f'{path}: cures_only needs cures')
    flags = trade | (F.STO_ID if id_price > 0 else 0) | (F.STO_DRINK if drinks else 0) | (F.STO_RENT if rooms_mask else 0) \
        | (F.STO_CURE if cures else 0)
    data = F.write_sto(strref(int(t[1:])), [(r, int(n)) for r, n in v.get('stock', [])],
                       sell_markup=vals['sell_markup'], buy_markup=vals['buy_markup'], purchased=vals['buys'],
                       flags=flags, id_price=id_price, rooms=rooms_mask, room_prices=room_prices,
                       drinks=drinks, rumours=v.get('rumours', ''), cures=cures)
    return v['name'], data


def compile_dir(src_dir, out_dir, strref):
    """Stage B: <src_dir>/*.yaml -> <out_dir>/<NAME>.STO. Returns the store names."""
    names = []
    if not os.path.isdir(src_dir):
        return names
    for fn in sorted(os.listdir(src_dir)):
        if fn.lower().endswith('.yaml'):
            name, data = load(os.path.join(src_dir, fn), strref)
            open(os.path.join(out_dir, name + '.STO'), 'wb').write(data)
            names.append(name)
    return names
