"""Audit DS1/DS2 dialog .d files for menu reply tokens (<LnnnSmm>, <GSnn>) that may be unset.

Checks:
  1. Root states that show a <LnnnSmm> or <GSnn> token in any REPLY (always unset on first talk).
  2. Non-root states reachable from a root along a path that never runs SetToken("<tok>", ...)
     (and states where NO incoming transition sets the token).

Usage:
    python3 tools/dlg_token_audit.py ds1
    python3 tools/dlg_token_audit.py ds2
    python3 tools/dlg_token_audit.py ds1 ds2 --detail
"""
import argparse
import collections
import glob
import os
import re
import sys

TOK_RE = re.compile(r'<((?:L\d{3}S\d\d)|(?:GS\d\d))>')
TRA_RE = re.compile(r'^@(\d+)\s*=\s*~(.*?)~\s*$', re.M | re.S)
STATE_HDR = re.compile(r'^IF\s+~(.*?)~\s+THEN\s+BEGIN\s+(s\d+)\b', re.M | re.S)
TRANS_RE = re.compile(
    r'^\s*IF\s+~.*?~\s+THEN\s+(?:REPLY\s+@(\d+)\s+)?(?:DO\s+~(.*?)~\s+)?(?:GOTO\s+(s\d+)|EXIT)\b',
    re.M | re.S,
)
SETTOK_RE = re.compile(r'SetToken\("((?:L\d{3}S\d\d)|(?:GS\d\d))"')
STARTDLG_RE = re.compile(r'StartDialogOverride\("([A-Z0-9_]+)"')


def load_baf_tokens(src_dir):
    """Map script-started dialog name -> set of tokens SetToken'd in any BAF file that starts it."""
    baf_dir = os.path.join(src_dir, 'baf')
    if not os.path.isdir(baf_dir):
        return {}
    out = collections.defaultdict(set)
    for path in sorted(glob.glob(os.path.join(baf_dir, '*.baf'))):
        txt = open(path, encoding='utf-8').read()
        if 'StartDialogOverride(' not in txt or 'SetToken(' not in txt:
            continue
        toks = set(SETTOK_RE.findall(txt))
        if not toks:
            continue
        for dlg in set(STARTDLG_RE.findall(txt)):
            out[dlg] |= toks
    return out


def load_token_strrefs(src_dir):
    tra_path = os.path.join(src_dir, 'text', 'strings.tra')
    txt = open(tra_path, encoding='utf-8').read()
    out = {}
    for sid, body in TRA_RE.findall(txt):
        toks = set(TOK_RE.findall(body))
        if toks:
            out[int(sid)] = toks
    return out


def audit_game(src_dir):
    tok_refs = load_token_strrefs(src_dir)
    baf_toks = load_baf_tokens(src_dir)
    dlg_dir = os.path.join(src_dir, 'dlg')
    root_hits = []          # (dlg, state, sorted_tokens)
    never_set_hits = []     # (dlg, state, sorted_tokens) - 0 paths from any root (or caller BAF) run SetToken(tok)
    path_unset_hits = []    # (dlg, state, sorted_tokens) - at least one path from root lacks SetToken(tok)

    for path in sorted(glob.glob(os.path.join(dlg_dir, '*.d'))):
        txt = open(path, encoding='utf-8').read()
        if 'REPLY @' not in txt:
            continue
        dlg = os.path.basename(path)[:-2]
        pre_set = baf_toks.get(dlg, set())
        matches = list(STATE_HDR.finditer(txt))
        if not matches:
            continue
        roots = []
        reply_toks = {}
        edges = collections.defaultdict(list)   # src -> [(dst, set_toks)]

        for idx, m in enumerate(matches):
            cond = m.group(1).strip()
            sname = m.group(2)
            body = txt[m.end():matches[idx + 1].start() if idx + 1 < len(matches) else len(txt)]
            if cond:
                roots.append(sname)
            rtoks = set()
            for tm in TRANS_RE.finditer(body):
                rid, acts, dst = tm.group(1), tm.group(2), tm.group(3)
                if rid is not None:
                    t = tok_refs.get(int(rid))
                    if t:
                        rtoks |= t
                if dst:
                    stoks = set(SETTOK_RE.findall(acts)) if acts else set()
                    edges[sname].append((dst, stoks))
            if rtoks:
                reply_toks[sname] = rtoks

        if not reply_toks:
            continue

        for sname, rtoks in sorted(reply_toks.items()):
            if sname in roots:
                missing_root = sorted(t for t in rtoks if t not in pre_set)
                if missing_root:
                    root_hits.append((dlg, sname, missing_root))

        # For each token used in any reply in this dialog, BFS (state, has_set) from (root, tok in pre_set)
        all_toks = set().union(*reply_toks.values())
        never_by_state = collections.defaultdict(set)
        unset_by_state = collections.defaultdict(set)
        for tok in sorted(all_toks):
            init = tok in pre_set
            seen = {(r, init) for r in roots}
            q = collections.deque(seen)
            while q:
                u, hs = q.popleft()
                for v, stoks in edges.get(u, ()):
                    nhs = hs or (tok in stoks)
                    if (v, nhs) not in seen:
                        seen.add((v, nhs))
                        q.append((v, nhs))
            for sname, rtoks in reply_toks.items():
                if tok not in rtoks or sname in roots:
                    continue
                if (sname, False) in seen:
                    unset_by_state[sname].add(tok)
                    if (sname, True) not in seen:
                        never_by_state[sname].add(tok)

        for sname, toks in sorted(never_by_state.items()):
            never_set_hits.append((dlg, sname, sorted(toks)))
        for sname, toks in sorted(unset_by_state.items()):
            path_unset_hits.append((dlg, sname, sorted(toks)))

    return root_hits, never_set_hits, path_unset_hits


def main(argv=None):
    ap = argparse.ArgumentParser(description='Audit dialog reply tokens (<LnnnSmm>, <GSnn>) that may be unset.')
    ap.add_argument('games', nargs='*', default=['ds1', 'ds2'])
    ap.add_argument('--work', default='work', help='Work root containing <game>/src')
    ap.add_argument('--detail', action='store_true', help='Print every matching dialog/state')
    args = ap.parse_args(argv)

    rc = 0
    for g in args.games:
        src = os.path.join(args.work, g, 'src')
        root_hits, never_set, path_unset = audit_game(src)
        print(f'{g}: root_reply_tokens={len(root_hits)}, never_set={len(never_set)}, path_unset={len(path_unset)}')
        by_dlg = collections.Counter(h[0] for h in never_set)
        if by_dlg:
            print('  never_set by dlg:', ', '.join(f'{d}:{n}' for d, n in by_dlg.most_common(15)))
        if root_hits:
            rc = 1
        for h in root_hits[:(None if args.detail else 20)]:
            print(f'  ROOT   {h[0]} {h[1]}: {", ".join(h[2])}')
        if args.detail:
            for h in never_set[:40]:
                print(f'  NEVER  {h[0]} {h[1]}: {", ".join(h[2])}')
            for h in path_unset[:40]:
                print(f'  PATH   {h[0]} {h[1]}: {", ".join(h[2])}')
    return rc


if __name__ == '__main__':
    sys.exit(main())
