"""Compare two sets of DLG files semantically (strrefs resolved through each side's TLK).

usage: dlgdiff.py <dirA> <tlkA> <dirB> <tlkB>     (compares G*.DLG present in either dir)
Strrefs inside action text (SetToken("X",123)) are resolved too.
"""
import os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ie import formats as F


def read_dlg(b, tlk):
    def txt(r):
        return None if r in (-1, 0xFFFFFFFF) else tlk[r] if 0 <= r < len(tlk) else f'<bad {r}>'

    def code(s):
        return re.sub(r'(SetToken\("[^"]*",)(\d+)\)', lambda m: f'{m.group(1)}{tlk[int(m.group(2))]!r})', s)
    (ns, so, nt, to, sto, nst, tto, ntt, ao, na) = struct.unpack_from('<10I', b, 8)

    def table(off, n):
        out = []
        for i in range(n):
            o, ln = struct.unpack_from('<II', b, off + 8 * i)
            out.append(code(b[o:o + ln].decode('cp1252')))
        return out
    st, tt, ac = table(sto, nst), table(tto, ntt), table(ao, na)
    states = []
    for i in range(ns):
        sref, ti, tn, trg = struct.unpack_from('<iIII', b, so + 16 * i)
        trans = []
        for j in range(ti, ti + tn):
            fl, tx, jr, tti, ai, dlg, nxt = struct.unpack_from('<IiiII8sI', b, to + 32 * j)
            trans.append((fl, txt(tx) if fl & 1 else None, tt[tti] if fl & 2 else None,
                          ac[ai] if fl & 4 else None, None if fl & 8 else nxt))
        states.append((txt(sref), st[trg] if trg != 0xFFFFFFFF else None, trans))
    return states


def main(da, ta, db, tb):
    tlka = F.read_tlk(open(ta, 'rb').read()); tlkb = F.read_tlk(open(tb, 'rb').read())
    names = sorted({f.upper() for d in (da, db) for f in os.listdir(d) if re.match(r'G\d{3}[0-9A-F]{4}\.DLG$', f, re.I)})
    bad = 0
    for n in names:
        pa, pb = os.path.join(da, n), os.path.join(db, n)
        if not (os.path.exists(pa) and os.path.exists(pb)):
            print(f'{n}: only in {"A" if os.path.exists(pa) else "B"}'); bad += 1; continue
        a = read_dlg(open(pa, 'rb').read(), tlka); b = read_dlg(open(pb, 'rb').read(), tlkb)
        if a != b:
            bad += 1
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    print(f'{n}: first difference at state {i}\n  A {x}\n  B {y}'); break
            else:
                print(f'{n}: state count {len(a)} vs {len(b)}')
    print(f'{len(names)} dialogs compared, {bad} differ')
    return bad


if __name__ == '__main__':
    sys.exit(1 if main(*sys.argv[1:5]) else 0)
