"""GPL disassembly front-end over our GFF reader (decoder vendored from yuan-ti)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gff import GFF
from vendor.gpl_parser import disassemble_gpl, decoded_cleanly


def field_types(gpldata: GFF) -> bytes:
    if 1 in gpldata.types.get('GPLX', {}):
        return gpldata.get('GPLX', 1)[0x3DE:0x3DE + 0x63]
    return b''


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
        ok = bad = 0
        for n in sorted(g.types.get(tag, {})):
            insts = disasm(g, tag, n)
            if decoded_cleanly(insts):
                ok += 1
            else:
                bad += 1; print(f'  FAIL {tag}{n}: {insts[-1]["line"]}')
            if a.o:
                os.makedirs(a.o, exist_ok=True)
                with open(os.path.join(a.o, f'{tag.strip().lower()}{n:03d}.gpl'), 'w', encoding='utf-8') as f:
                    f.write(listing(insts) + '\n')
        print(f'{tag}: {ok} clean, {bad} failed')
