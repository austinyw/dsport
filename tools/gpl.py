"""GPL disassembly front-end over our GFF reader (decoder vendored from yuan-ti)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF
from vendor.gpl_parser import disassemble_gpl, decoded_cleanly


# DS2's SEARCH reads an expression for field types 0-5 and 9 (DSUN.EXE file 0xCD88: the type
# indexes a 10-entry jump table directly); DS1 uses GPLX codes 0x10-0x19, expression for 10 12 13 14.
DS2_EXPR_TYPES = {0, 1, 2, 3, 4, 5, 9}


def field_types(gpldata: GFF) -> bytes:
    """Per-field SEARCH types in DS1's GPLX codes. DS1: GPLX 1 [0x3DE:0x441] in GPLDATA.
    DS2 has no GPLX: its table is FNFO 2 in OBJEX.GFF (loaded to DS:60ED, max 0x62 bytes),
    mapped here to 0x10 (expression follows) or 0x11 (none) so both decoders stay unchanged."""
    if 1 in gpldata.types.get('GPLX', {}):
        return gpldata.get('GPLX', 1)[0x3DE:0x3DE + 0x63]
    objex = os.path.join(os.path.dirname(gpldata.path), 'OBJEX.GFF')
    if os.path.exists(objex):
        g = GFF(objex)
        if 2 in g.types.get('FNFO', {}):
            return bytes(0x10 if t in DS2_EXPR_TYPES else 0x11 for t in g.get('FNFO', 2))
    return b''


# Chunks whose shipped bytecode the original interpreter itself rejects: (tag, num) -> address.
# DS2 GPL 37 0xD37: `77 B3 80 27 01 19 ...` (BYTE -= on an object field, marker B3 instead of B1);
# DS2's expression evaluator (file 0xF738, jump table for 80-E2) sends B3 to its error stub, so
# the game aborts this dialogue there too. The listing stops at the same place.
KNOWN_ABORTS = {('GPL ', 37): 0xD37}


def disasm(gpldata: GFF, tag: str, num: int):
    return disassemble_gpl(gpldata.get(tag, num), field_types(gpldata))


def listing(insts):
    out = []
    for i in insts:
        a = f'{i["addr"]:05x}' if i['addr'] >= 0 else ' ' * 5
        out.append(f'{a}  {"  " * i["depth"]}{i["line"]}')
    return '\n'.join(out)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('gpldata'); ap.add_argument('-o', help='dump dir')
    a = ap.parse_args()
    g = GFF(a.gpldata)
    for tag in ('GPL ', 'MAS '):
        ok = bad = known = 0
        for n in sorted(g.types.get(tag, {})):
            insts = disasm(g, tag, n)
            if decoded_cleanly(insts):
                ok += 1
            elif KNOWN_ABORTS.get((tag, n)) == insts[-1]['addr']:
                known += 1; print(f'  known abort {tag}{n} @{insts[-1]["addr"]:04x} (original interpreter too): {insts[-1]["line"]}')
            else:
                bad += 1; print(f'  FAIL {tag}{n}: {insts[-1]["line"]}')
            if a.o:
                os.makedirs(a.o, exist_ok=True)
                with open(os.path.join(a.o, f'{tag.strip().lower()}{n:03d}.gpl'), 'w', encoding='utf-8') as f:
                    f.write(listing(insts) + '\n')
        print(f'{tag}: {ok} clean, {known} known aborts, {bad} failed')
