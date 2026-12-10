#!/usr/bin/env python3
"""Searchable text index of Dark Sun Online's GPL scripts (reference only, never shipped).

Reads the `tools/gpl.py` listings in extract/dso/gpl (gplNNN.gpl, masNNN.gpl) and writes, under the gitignored
extract/dso/text/:
  gplNNN.txt / masNNN.txt  every message of that script in order, one per line: `<addr> <op> <text>`
  index.txt                one line per message: `<script> | <regions> | <addr> | <text>`

A message is one string literal, except that consecutive PRINT_STRING lines on the same channel are joined while
the previous piece ends in whitespace (the scripts split long text into pieces of about 70 characters).
"NULL" and empty strings are skipped.

Regions: MAS N is region N's master script (MAS 99 is global and ties nothing). A script is tied to region N when
MAS N reaches it through trigger set-ups (CREATE_*_TRIGGER) and CALL_GLOBAL, transitively. Scripts reached from
more than --max-regions regions are shared library code and get `shared(K)` instead of a region list.

Usage: dso_text.py [--gpl extract/dso/gpl] [--out extract/dso/text] [--max-regions 6]
(regenerate the listings first with `tools/gpl.py extract/dso/game/GPLDATA.GFF -o extract/dso/gpl`)
"""
import argparse
import re
from collections import defaultdict
from pathlib import Path

LINE = re.compile(r'^([0-9a-f]{5})?\s*(\w+)\((.*)\)\s*$')
STR = re.compile(r'"((?:[^"\\]|\\.)*)"')
# argument index of the target script number, per op (the address comes right before it)
FILE_ARG = {'CALL_GLOBAL': 1, 'CREATE_ATTACK_TRIGGER': 1, 'CREATE_INLOS_TRIGGER': 1, 'CREATE_LOOK_TRIGGER': 1,
            'CREATE_NOORDERS_TRIGGER': 1, 'CREATE_PICKUP_TRIGGER': 1, 'CREATE_TALKTO_TRIGGER': 1,
            'CREATE_USE_TRIGGER': 1, 'CREATE_USEWITH_TRIGGER': 3, 'CREATE_MOVE_TILE_TRIGGER': 3,
            'CREATE_MOVE_BOX_TRIGGER': 5}


def split_args(s):
    """Top-level comma split (ignores commas inside brackets and strings)."""
    out, depth, cur, q = [], 0, '', False
    for i, c in enumerate(s):
        if q:
            cur += c
            if c == '"' and s[i - 1] != '\\':
                q = False
            continue
        if c == '"':
            q = True
        elif c in '([':
            depth += 1
        elif c in ')]':
            depth -= 1
        elif c == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
            continue
        cur += c
    if cur.strip():
        out.append(cur.strip())
    return out


def parse(path):
    """(messages [(addr, op, text)], called script numbers {int})."""
    msgs, calls = [], set()
    pending = None  # (addr, channel, text) of an open PRINT_STRING
    for raw in path.read_text(encoding='utf-8', errors='replace').splitlines():
        m = LINE.match(raw.strip()) if '(' in raw else None
        op = m.group(2) if m else None
        if op in FILE_ARG:
            a = split_args(m.group(3))
            k = FILE_ARG[op]
            if k < len(a) and re.fullmatch(r'-?\d+', a[k]):
                calls.add(int(a[k]))
        strs = [s for s in STR.findall(raw) if s.strip() and s != 'NULL']
        if op == 'PRINT_STRING' and len(strs) == 1:
            chan = split_args(m.group(3))[0]
            if pending and pending[1] == chan and pending[2][-1:].isspace():
                pending = (pending[0], chan, pending[2] + strs[0])
                continue
            if pending:
                msgs.append((pending[0], 'PRINT_STRING', pending[2]))
            pending = ((m.group(1) or '').strip() or '-', chan, strs[0])
            continue
        if pending:
            msgs.append((pending[0], 'PRINT_STRING', pending[2]))
            pending = None
        for s in strs:
            msgs.append(((m.group(1) if m and m.group(1) else '-'), op or '?', s))
    if pending:
        msgs.append((pending[0], 'PRINT_STRING', pending[2]))
    return [(a, o, ' '.join(t.split())) for a, o, t in msgs], calls


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--gpl', default='extract/dso/gpl')
    ap.add_argument('--out', default='extract/dso/text')
    ap.add_argument('--max-regions', type=int, default=6)
    o = ap.parse_args()
    src, out = Path(o.gpl), Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    scripts = {p.stem: parse(p) for p in sorted(src.glob('*.gpl'))}
    # region reach: BFS over GPL script numbers from each MAS
    mas = {int(n[3:]): c for n, (_, c) in scripts.items() if n.startswith('mas') and int(n[3:]) != 99}
    # hubs: library scripts reached from more than --max-regions regions. Walking through them would tie
    # everything they call to every region, so they are labelled shared but not walked; repeat until stable.
    hubs = set()
    while True:
        reach = defaultdict(set)
        for rgn, calls in mas.items():
            reach[f'mas{rgn:03d}'].add(rgn)
            todo, seen = list(calls), set()
            while todo:
                n = todo.pop()
                if n in seen:
                    continue
                seen.add(n)
                g = f'gpl{n:03d}'
                reach[g].add(rgn)
                if g in scripts and n not in hubs:
                    todo += scripts[g][1]
        new = {int(g[3:]) for g, r in reach.items() if g.startswith('gpl') and len(r) > o.max_regions} - hubs
        if not new:
            break
        # stop at the most widely reached scripts first, so a region script is not marked shared only
        # because a hub above it was still being walked
        top = max(len(reach[f'gpl{n:03d}']) for n in new)
        hubs |= {n for n in new if len(reach[f'gpl{n:03d}']) == top}
    nmsg = nchars = tied = 0
    with open(out / 'index.txt', 'w', encoding='utf-8', newline='\n') as idx:
        for name, (msgs, _) in scripts.items():
            r = sorted(reach.get(name, ()))
            regions = (f'shared({len(r)})' if len(r) > o.max_regions else ' '.join(map(str, r)))
            tied += bool(r)
            with open(out / f'{name}.txt', 'w', encoding='utf-8', newline='\n') as f:
                for a, op, t in msgs:
                    f.write(f'{a} {op} {t}\n')
                    idx.write(f'{name} | {regions} | {a} | {t}\n')
                    nmsg += 1
                    nchars += len(t)
    print(f'{len(scripts)} scripts ({tied} tied to a region), {nmsg} messages, {nchars} characters -> {out}')


if __name__ == '__main__':
    main()
