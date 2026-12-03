"""Dump DS1/DS2 items, monsters and spells to JSON (via vendored yuan-ti parsers)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF
from vendor import ds1_parsers as P

root, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
ds2 = os.path.exists(os.path.join(root, 'OBJEX.GFF'))
gpl = GFF(os.path.join(root, 'GPLDATA.GFF'))
obj = GFF(os.path.join(root, 'OBJEX.GFF' if ds2 else 'SEGOBJEX.GFF'))
res = GFF(os.path.join(root, 'RESOURCE.GFF'))
for name, fn in [('items', lambda: P.parse_items(gpl, obj)),
                 ('item_records', lambda: P.parse_ds2_item_records(obj, res) if ds2 else P.parse_item_records(obj, gpl)),
                 ('monsters', lambda: P.parse_ds2_monsters(obj) if ds2 else P.parse_monsters(obj)),
                 ('spells', lambda: P.parse_spells(res))]:
    try:
        data = fn()
    except Exception as e:
        print(f'{name}: FAILED {type(e).__name__}: {e}'); continue
    with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, default=lambda o: o.hex() if isinstance(o, bytes) else str(o))
    print(f'{name}: {len(data)}')
