"""Which DS1 areas the party can reach: a travel graph from the built ARE travel regions plus the
LeaveAreaLUA calls in the translated sources (work/ds1/src: area/region scripts, creature scripts,
dialogs). Prints edges by kind and the areas no path reaches from the start area.

usage: reach.py [--start D1RG2A] [--edges]
Edges from area scripts (D1RGxx*.baf) start in that area; creature scripts (DS<oid>.baf) and dialogs
start in every area that places or references them (approximated: an area whose ARE lists the actor, or
any area for dialogs not tied to one) -- dialog edges are reported separately as 'dialog'.
"""
import argparse, glob, os, re, struct, sys
from collections import defaultdict, deque

DSPORT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVR = os.path.join(DSPORT, 'build', 'ds1', 'override')
SRC = os.path.join(DSPORT, 'work', 'ds1', 'src')
LEAVE = re.compile(r'LeaveAreaLUA\("(D1RG[0-9A-F]{2})"')


def are_info(path):
    """(travel destinations, actor script names) of an ARE."""
    b = open(path, 'rb').read()
    act_off, nact, ninfo, info_off = struct.unpack_from('<IHHI', b, 0x54)
    dests = set()
    for i in range(ninfo):
        r = b[info_off + i * 0xC4: info_off + (i + 1) * 0xC4]
        if struct.unpack_from('<H', r, 0x20)[0] == 2:
            d = r[0x38:0x40].rstrip(b'\0').decode('latin1').upper()
            if d:
                dests.add(d)
    actors, dialogs = set(), set()
    for i in range(nact):
        r = b[act_off + i * 0x110: act_off + (i + 1) * 0x110]
        cre = r[0x80:0x88].rstrip(b'\0').decode('latin1').upper()
        dlg = r[0x48:0x50].rstrip(b'\0').decode('latin1').upper()
        if dlg:
            dialogs.add(dlg)
        m = re.match(r'D1C(\d{5})', cre)
        if m:
            actors.add(f'DS{int(m.group(1))}')
    return dests, actors, dialogs


DLG_REF = re.compile(r'"([GSWU][0-9A-F]{3,7}|[GSWU]\w{1,7})"')


def dialog_closure(start, refs):
    """All dialogs reachable from `start` through the dialog references in their sources."""
    seen, q = set(), deque(start)
    while q:
        d = q.popleft()
        if d in seen:
            continue
        seen.add(d)
        q.extend(refs.get(d, ()))
    return seen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--start', default='D1RG2A')
    ap.add_argument('--edges', action='store_true')
    a = ap.parse_args()
    areas = sorted(os.path.basename(p)[:-4].upper() for p in glob.glob(os.path.join(OVR, 'D1RG??.ARE')))
    edges = defaultdict(set)          # area -> {(dest, kind)}
    placed = defaultdict(set)         # actor script name -> areas
    area_dialogs = defaultdict(set)   # area -> dialogs its actors carry (ARE) or its scripts start
    for ar in areas:
        dests, actors, dlgs = are_info(os.path.join(OVR, ar + '.ARE'))
        for d in dests:
            edges[ar].add((d, 'travel'))
        for s in actors:
            placed[s].add(ar)
        area_dialogs[ar] |= dlgs
    # dialogs: their teleports and the dialogs they lead to (EXTERN, script-started)
    dlg_dests, dlg_refs = {}, {}
    for p in glob.glob(os.path.join(SRC, 'dlg', '*.d')):
        name = os.path.basename(p)[:-2].upper()
        txt = open(p, encoding='latin1').read()
        dlg_dests[name] = set(LEAVE.findall(txt))
        dlg_refs[name] = {r.upper() for r in DLG_REF.findall(txt)} | \
            {r.upper() for r in re.findall(r'EXTERN\s+~?(\w+)', txt)}
    for p in glob.glob(os.path.join(SRC, 'baf', '*.baf')):
        name = os.path.basename(p)[:-4].upper()
        txt = open(p, encoding='latin1').read()
        m = re.match(r'(D1RG[0-9A-F]{2})', name)
        srcs = {m.group(1)} if m else placed.get(name, set())
        dests = set(LEAVE.findall(txt))
        started = {r.upper() for r in DLG_REF.findall(txt)} & set(dlg_dests)
        for s in srcs:
            for d in dests:
                edges[s].add((d, 'script'))
            area_dialogs[s] |= started
    for ar in areas:
        for dl in dialog_closure(area_dialogs[ar], dlg_refs):
            for d in dlg_dests.get(dl, ()):
                edges[ar].add((d, 'dialog'))
    dialog_dests = set().union(*dlg_dests.values()) if dlg_dests else set()

    def reach(with_dialogs):
        seen, q = {a.start}, deque([a.start])
        while q:
            u = q.popleft()
            nxt = {d for d, _k in edges[u]} | (dialog_dests if with_dialogs else set())
            for v in nxt:
                if v not in seen:
                    seen.add(v); q.append(v)
        return seen
    if a.edges:
        for u in areas:
            print(u, '->', ', '.join(f'{d}({k})' for d, k in sorted(edges[u])) or '-')
    r1, r2 = reach(False), reach(True)
    print(f"areas {len(areas)}; reachable via travel regions, scripts and their dialogs: {len(r1)}; "
          f'+ any dialog teleport: {len(r2)}')
    print('unreached:', ' '.join(x for x in areas if x not in r1))
    print('unreached even with dialogs:', ' '.join(x for x in areas if x not in r2))
    print('dialog teleport targets:', ' '.join(sorted(dialog_dests)))


if __name__ == '__main__':
    main()
