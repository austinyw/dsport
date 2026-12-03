"""Dev check: which areas can the party reach from the start area, by the translated sources alone.

Reads a Stage A output (default: DS2's, paths.DS2_SRCDIR): each area's yaml names its script, its actors' CREs,
its regions' scripts and its exits' destinations; a CRE (bin/override/*.CRE) names its scripts and dialog; a
dialog (dlg/*.d) or script (baf/*.baf) names further dialogs and scripts. From each area this follows those
names (never into another area's yaml) and collects the party moves: `LeaveAreaLUA("<area>"` lines (every
party TELEPORT translates to six of them, one per Player<n>) and ARE exit destinations. Prints the graph and
the areas the start area cannot reach. An over-approximation: a reference counts whatever its conditions,
and a creature placed in several areas carries its dialog's moves to all of them.

Usage: area_reach.py [src dir] [start area]   (default: DS2's src and its game.yaml start)
"""
import os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

TOKEN = re.compile(r'"([A-Za-z0-9_#]{1,8})"')
LEAVE = re.compile(r'LeaveAreaLUA\("([A-Z0-9]+)"')


def refs_of_text(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        t = f.read()
    return {m.upper() for m in TOKEN.findall(t)}, set(LEAVE.findall(t))


def refs_of_cre(path):
    with open(path, 'rb') as f:
        b = f.read()
    return {m.decode().upper() for m in re.findall(rb'[A-Za-z0-9_#]{3,8}', b)}, set()


def graph(src):
    files = {}                                             # resref -> path
    for sub, ext in (('dlg', '.d'), ('baf', '.baf')):
        d = os.path.join(src, sub)
        for n in os.listdir(d) if os.path.isdir(d) else ():
            if n.lower().endswith(ext):
                files[n[:-len(ext)].upper()] = os.path.join(d, n)
    over = os.path.join(src, 'bin', 'override')
    cres = {n[:-4].upper(): os.path.join(over, n) for n in os.listdir(over) if n.upper().endswith('.CRE')}
    adir = os.path.join(src, 'areas')
    areas = {n[:-5].upper(): os.path.join(adir, n) for n in os.listdir(adir) if n.endswith('.yaml')}
    cache = {}

    def node(r):
        if r not in cache:
            p = files.get(r) or cres.get(r)
            cache[r] = (refs_of_cre(p) if r in cres and r not in files else refs_of_text(p)) if p else (set(), set())
        return cache[r]

    edges = defaultdict(lambda: defaultdict(set))          # area -> dest area -> {resrefs carrying the move}
    for a, p in areas.items():
        with open(p, encoding='utf-8') as f:
            t = f.read()
        for d in re.findall(r'dest_area: *"?([A-Za-z0-9]+)', t):
            if d.upper() != a:
                edges[a][d.upper()].add('ARE exit')
        seen, todo = set(), [m.upper() for m in TOKEN.findall(t)] + [a]
        while todo:
            r = todo.pop()
            if r in seen or r in areas and r != a and r not in files:
                continue
            seen.add(r)
            toks, leaves = node(r)
            for d in leaves:
                if d != a:
                    edges[a][d].add(r)
            todo += [x for x in toks if x not in seen and x not in areas or x in files]
    return areas, edges


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else paths.DS2_SRCDIR
    areas, edges = graph(src)
    start = sys.argv[2] if len(sys.argv) > 2 else re.search(
        r'start_area: *"?([A-Za-z0-9]+)', open(os.path.join(src, 'game.yaml'), encoding='utf-8').read()).group(1)
    for a in sorted(areas):
        print(a, '->', ', '.join(f'{d} ({min(sorted(v))}{" +%d" % (len(v) - 1) if len(v) > 1 else ""})'
                                  for d, v in sorted(edges[a].items())))
    seen, todo = {start}, [start]
    while todo:
        for d in edges[todo.pop()]:
            if d not in seen:
                seen.add(d); todo.append(d)
    lost = sorted(set(areas) - seen)
    print(f'from {start}: {len(seen & set(areas))}/{len(areas)} areas reachable; not reachable: {lost or "none"}')
    return 1 if lost else 0


if __name__ == '__main__':
    sys.exit(main())
