"""Dump DS1/DS2 items, monsters and spells to JSON (via vendored yuan-ti parsers)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF, game_file
from vendor import ds1_parsers as P

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
ds2 = os.path.exists(game_file(root, 'OBJEX.GFF'))
gpl = GFF(game_file(root, 'GPLDATA.GFF'))
obj = GFF(game_file(root, 'OBJEX.GFF' if ds2 else 'SEGOBJEX.GFF'))
res = GFF(game_file(root, 'RESOURCE.GFF'))
for name, fn in [('items', lambda: P.parse_items(gpl, obj)),
                 ('item_records', lambda: P.parse_ds2_item_records(obj, res) if ds2 else P.parse_item_records(obj, gpl)),
                 ('monsters', lambda: P.parse_ds2_monsters(obj) if ds2 else P.parse_monsters(obj)),
                 ('spells', lambda: P.parse_spells(res))]:
    try:
        data = fn()
    except Exception as e:
        print(f'{name}: FAILED {type(e).__name__}: {e}'); continue
    with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8', newline='\r\n') as f:
        json.dump(data, f, indent=1, default=lambda o: o.hex() if isinstance(o, bytes) else str(o))
    print(f'{name}: {len(data)}')
