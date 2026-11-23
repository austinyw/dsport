"""Generate darksun action.ids / trigger.ids from the IESDP source (ref/iesdp), BG2 numbering.

BG2 numbering keeps NearInfinity/WeiDU decompiles familiar. GemRB binds actions/triggers by *name*,
so any BG2 action GemRB implements works; the ids just define names, signatures and BCS opcode numbers.
Usage: gen_ids.py <out_dir>   (writes into dsport/gemrb/override normally)
"""
import glob, os, re, sys

REF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ref', 'iesdp')


def parse_yml(path):
    """Tiny parser for the IESDP action yml subset we need (top-level keys + params list)."""
    d, params, cur = {}, [], None
    for line in open(path, encoding='utf-8'):
        if line.startswith('desc:'):
            break
        m = re.match(r'^(\w+):\s*(.*)$', line)
        if m:
            d[m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r'^\s+-\s+name:\s*(.*)$', line)
        if m:
            cur = {'name': m.group(1).strip()}; params.append(cur); continue
        m = re.match(r'^\s+(type|ids):\s*(.*)$', line)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip()
    d['params'] = params
    return d


def actions():
    out = {}
    for p in glob.glob(os.path.join(REF, '_data', 'actions', '*.yml')):
        d = parse_yml(p)
        if d.get('bg2', '0') in ('0', '') or 'n' not in d or 'name' not in d:
            continue
        sig = ','.join(f"{q.get('type', 'i').upper()}:{q['name'].replace(' ', '')}*{q.get('ids', '')}"
                       for q in d['params'])
        out[(int(d['n']), d['name'])] = f"{d['n']} {d['name']}({sig})"
    return [out[k] for k in sorted(out)]


def triggers():
    html = open(os.path.join(REF, 'scripting', 'triggers', 'bg2triggers.htm'), encoding='utf-8').read()
    seen, out = set(), []
    for m in re.finditer(r'(0x[0-9A-Fa-f]{4}) ([A-Za-z]+\([^)]*\))', html):
        line = f'{m.group(1).upper().replace("0X", "0x")} {m.group(2)}'
        if line not in seen:
            seen.add(line); out.append(line)
    return out


if __name__ == '__main__':
    dst = sys.argv[1]
    a, t = actions(), triggers()
    open(os.path.join(dst, 'action.ids'), 'w', newline='\r\n').write('\n'.join(a) + '\n')
    open(os.path.join(dst, 'trigger.ids'), 'w', newline='\r\n').write('\n'.join(t) + '\n')
    print(len(a), 'actions,', len(t), 'triggers')
