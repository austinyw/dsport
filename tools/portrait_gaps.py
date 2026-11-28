"""Dialog speakers that show no portrait in the built game (task dialog-portrait-gaps).

Reads the build's portrait report (work/ds1/src/todo/portraits.json, written by build_game), the built CREs
(small portrait, 0x34) and the dialog sources, and prints one line per talk speaker without a portrait:
oid, name, region, dialog, its first line, whether the dialog was cut to one state by an untranslated
condition, or not built at all (TOO BIG / RECURSION in todo_rgn*.txt): both translator gaps, not missing
portraits. Then the PORT ids its GPL chunk shows (SHOW_PIC). Then a summary of the script-started dialogs:
they start on a helper owner D1NAR<id> that shows the portrait DS shows, or none (task script-dialog-portraits).

    python tools/portrait_gaps.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

SRC = os.path.join(paths.WORK, 'ds1', 'src')


def tra(path):
    out = {}
    for m in re.finditer(r'^@(\d+) = ~(.*?)~', open(path, encoding='utf-8').read(), re.M | re.S):
        out['@' + m.group(1)] = m.group(2)
    return out


def names(path):
    return dict(re.findall(r'^(D1C\d{5}): "(@\d+)"', open(path, encoding='utf-8').read(), re.M))


def dialog_info(name):
    """(region, first SAY text id, states, cut): cut = one state and an 'assumed true' TODO."""
    p = os.path.join(SRC, 'dlg', name + '.d')
    if not os.path.exists(p):
        return None, None, 0, False
    t = open(p, encoding='utf-8').read()
    reg = re.search(r'\(region ([0-9A-F]+)\)', t)
    say = re.search(r'SAY (@\d+)', t)
    states = len(re.findall(r'BEGIN s\d+', t))
    return (reg.group(1) if reg else None, say.group(1) if say else None, states,
            states == 1 and 'assumed true' in t)


def unbuilt():
    """Dialogs the translator gave up on: name -> reason (TOO BIG, RECURSION), from todo_rgn*.txt."""
    out = {}
    todo = os.path.join(SRC, 'todo')
    for f in sorted(os.listdir(todo)):
        if f.startswith('todo_rgn') and f.endswith('.txt'):
            for m in re.finditer(r'^(\w+): (TOO BIG|RECURSION)', open(os.path.join(todo, f), encoding='utf-8').read(), re.M):
                out[m.group(1)] = m.group(2)
    return out


def chunk_pics(name):
    """SHOW_PIC ids anywhere in the dialog's GPL chunk (from the extract's disassembly): what DS shows."""
    m = re.match(r'G(\d{3})', name)
    p = os.path.join(paths.EXTRACT, 'ds1', 'gpl', f'gpl{m.group(1)}.gpl') if m else ''
    if not os.path.exists(p):
        return []
    return list(dict.fromkeys(int(x) for x in re.findall(r'SHOW_PIC\((\d+)\)', open(p).read())))


def cre_portrait(oid):
    p = os.path.join(paths.OVR, f'D1C{oid:05d}.CRE')
    if not os.path.exists(p):
        return None
    return open(p, 'rb').read()[0x34:0x3C].rstrip(b'\0').decode('ascii', 'replace') or ''


def main():
    rep = json.load(open(os.path.join(SRC, 'todo', 'portraits.json'), encoding='utf-8'))
    strs, nm = tra(os.path.join(SRC, 'text', 'strings.tra')), names(os.path.join(SRC, 'creatures', 'names.yaml'))
    gaps = noncre = 0
    failed = unbuilt()
    print('talk speakers without a portrait:')
    for k, v in rep['talk'].items():
        oid = int(k)
        port = cre_portrait(oid)
        if port is None:
            noncre += 1; continue
        if port:
            continue
        gaps += 1
        for d in v['dialogs']:
            reg, say, n, cut = dialog_info(d)
            line = strs.get(say, '')[:60]
            print(f'  {oid:5d} {strs.get(nm.get(f"D1C{oid:05d}"), "?")[:20]:20} D1RG{reg} {d} {n} states'
                  f'{" CUT by an untranslated condition" if cut else ""}'
                  f'{f" NOT BUILT ({failed[d]}): translator gap" if d in failed else ""}; DS ids {chunk_pics(d)}; "{line}"')
    print(f'{gaps} without a portrait; {noncre} talk speakers have no CRE (placed nowhere)')
    s = rep['script']
    with_pic = [d for d, v in s.items() if v['pics']]
    print(f'script-started dialogs: {len(s)}; {len(with_pic)} show a DS portrait (their D1NAR<id> owner shows it), '
          f'{len(s) - len(with_pic)} show none (narration, D1NAR000)')


if __name__ == '__main__':
    main()
