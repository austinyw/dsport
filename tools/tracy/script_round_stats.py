"""Script-round statistics from a `tracy-csvexport -u` CSV (task script-round-profile).

usage: script_round_stats.py <unwrapped.csv> <override dir with trigger.ids/action.ids> [area]

Counts only zones that start after the last Game::LoadMap of <area> (default: the
last LoadMap in the capture) ends, so area loading is left out. Prints per-tick cost
of Game::UpdateScripts and the triggers/actions by total time (Trigger::Evaluate carries
the trigger id, GameScript::ExecuteAction the action id, as zone values).
"""
import csv
import os
import re
import sys
from collections import defaultdict


def load_ids(path):
    names = {}
    if not os.path.exists(path):
        return names
    for line in open(path, encoding='latin-1'):
        m = re.match(r'\s*(0x[0-9a-fA-F]+|\d+)\s+([A-Za-z_]\w*)', line)
        if m:
            v = int(m.group(1), 0)
            names.setdefault(v & 0x3fff, m.group(2))
    return names


def pct(vals, q):
    s = sorted(vals)
    return s[min(len(s) - 1, int(q * len(s)))] if s else 0


def main():
    csvp, ovr = sys.argv[1], sys.argv[2]
    area = sys.argv[3].lower() if len(sys.argv) > 3 else None
    rows = list(csv.DictReader(open(csvp, encoding='utf-8', errors='replace')))
    t0 = 0
    for r in rows:
        if r['name'] == 'GemRB::Game::LoadMap' and (area is None or r['value'].lower() == area):
            t0 = max(t0, int(r['ns_since_start']) + int(r['exec_time_ns']))
    rows = [r for r in rows if int(r['ns_since_start']) >= t0]
    end = max(int(r['ns_since_start']) + int(r['exec_time_ns']) for r in rows)
    span = (end - t0) / 1e9
    trig, act = load_ids(os.path.join(ovr, 'trigger.ids')), load_ids(os.path.join(ovr, 'action.ids'))

    by = defaultdict(list)
    for r in rows:
        by[r['name']].append(r)
    ms = lambda ns: ns / 1e6
    print(f'window {span:.1f} s after LoadMap end')
    for z in ('GemRB::Interface::GameLoop', 'GemRB::Game::UpdateScripts', 'GemRB::Map::UpdateScripts',
              'GemRB::GameScript::Update', 'GemRB::Condition::Evaluate', 'GemRB::Trigger::Evaluate',
              'GemRB::Response::Execute', 'GemRB::GameScript::ExecuteAction', 'GemRB::Map::DrawMap',
              'SDL_RenderPresent'):
        v = [int(r['exec_time_ns']) for r in by.get(z, [])]
        if v:
            print(f'{z:36s} n={len(v):6d} total={ms(sum(v)):8.1f} ms mean={ms(sum(v) / len(v)):.3f} '
                  f'p95={ms(pct(v, .95)):.3f} max={ms(max(v)):.3f} ms')

    for zone, names, label in (('GemRB::Trigger::Evaluate', trig, 'trigger'),
                               ('GemRB::GameScript::ExecuteAction', act, 'action')):
        agg = defaultdict(lambda: [0, 0, 0])
        for r in by.get(zone, []):
            k = int((r['value'] or '-1').split()[0])  # "15 [0xf]"
            a = agg[k]
            a[0] += 1
            a[1] += int(r['exec_time_ns'])
            a[2] = max(a[2], int(r['exec_time_ns']))
        tot = sum(a[1] for a in agg.values()) or 1
        print(f'\ntop {label}s (id name: count, total ms, share, mean us, max us)')
        for k, (n, t, mx) in sorted(agg.items(), key=lambda kv: -kv[1][1])[:15]:
            print(f'  {k:4d} {names.get(k & 0x3fff, "?"):28s} {n:6d} {ms(t):8.2f} {100 * t / tot:5.1f}% '
                  f'{t / n / 1e3:8.2f} {mx / 1e3:9.1f}')


if __name__ == '__main__':
    main()
