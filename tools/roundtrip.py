"""Round-trip test of the plaintext pipeline (task round-trip-test): do the sources fully describe the game?

usage: roundtrip.py [--ds2] [--keep]

1. compile: Stage B again (build_game.py b / build_ds2.py b) into a fresh OUT ($DS_OUT = build/roundtrip/out) and
   compare every file of that game directory with the current build's (OUT/<game>) byte for byte. Same sources
   (work/<game>/src + patches + port content) in, same game out: anything else means Stage B reads an input
   outside the sources, or is not deterministic.
2. decompile: every compiled script and dialog of the game goes back to plaintext and is compiled again:
   BCS -> baf.read_bcs -> baf.decompile -> BAF text -> baf.Compiler -> BCS, and DLG -> D text (dsrc.write_d, its
   strings through a .tra table) -> dsrc.compile_d -> DLG. Each must give back the same bytes, so neither binary
   format holds anything the plaintext form loses.
Areas, stores and art are covered by step 1 only (their compilers have no binary reader to decompile with).
Prints each difference and a summary; exit 1 if any.

The current build must be fresh (its Stage B stamp matches the tree, as the harness requires): run build_game.py
ab first. DS_OUT for step 1 is the worktree's build/roundtrip, removed afterwards unless --keep.
"""
import hashlib, os, shutil, struct, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from ie import formats as F
from plain import baf, dsrc

RUNTIME = {'gemrb.log', 'gemrb_console.txt', 'gemrb_path.txt'}   # GemRB writes these when it runs, not Stage B


def tree(root):
    """{relative path (lower case, '/'): sha256} of every file under root."""
    out = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root).replace(os.sep, '/').lower()
            if rel not in RUNTIME:
                out[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return out


def compare_trees(a, b):
    """[(path, what)] for files that differ between two tree() maps (a = current build, b = rebuild)."""
    diff = [(p, 'only in the current build') for p in sorted(a.keys() - b.keys())]
    diff += [(p, 'only in the rebuild') for p in sorted(b.keys() - a.keys())]
    diff += [(p, 'content differs') for p in sorted(a.keys() & b.keys()) if a[p] != b[p]]
    return diff


def rebuild(game, out):
    """Stage B of `game` into OUT=out; returns the new game directory."""
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    tool = 'build_ds2.py' if game == 'ds2' else 'build_game.py'
    log = os.path.join(out, 'stage-b.log')
    with open(log, 'w') as f:
        r = subprocess.run([sys.executable, os.path.join(paths.CHECKOUT, 'tools', tool), 'b'],
                           env=dict(os.environ, DS_OUT=out), stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f'Stage B into {out} failed (exit {r.returncode}): see {log}')
    return os.path.join(out, game)


# ---------------------------------------------------------------- decompile / recompile

def bcs_round_trip(text, compiler, ids):
    """BCS text -> BAF -> BCS text; None if identical, else a short reason."""
    try:
        src = baf.decompile(baf.read_bcs(text), ids)
        again = baf.write_bcs(compiler.compile(src, '<decompiled>'))
    except baf.BafError as e:
        return f'does not decompile and compile: {e}'
    if again == text:
        return None
    a, b = text.split('\n'), again.split('\n')
    k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return f'BCS line {k + 1}: {a[k] if k < len(a) else "<end>"!r} became {b[k] if k < len(b) else "<end>"!r}'


def read_dlg_states(b, tlk):
    """A DLG -> (states for dsrc.write_d, flags). Labels are state indices; text is resolved through tlk."""
    (ns, so, nt, to, sto, nst, tto, ntt, ao, na, flags) = struct.unpack_from('<11I', b, 8)

    def table(off, n):
        return [b[o:o + ln].decode('cp1252') for o, ln in
                (struct.unpack_from('<II', b, off + 8 * i) for i in range(n))]

    def text(r):
        if not 0 <= r < len(tlk):
            raise ValueError(f'strref {r} is not in the TLK')
        return tlk[r]
    st, tt, ac = table(sto, nst), table(tto, ntt), table(ao, na)
    roots = []
    states = []
    for i in range(ns):
        sref, ti, tn, trg = struct.unpack_from('<iIII', b, so + 16 * i)
        trans = []
        for j in range(ti, ti + tn):
            fl, tx, _jr, tti, ai, dlg, nxt = struct.unpack_from('<IiiII8sI', b, to + 32 * j)
            final = fl & F.TR_FINAL
            trans.append({'reply': text(tx) if fl & F.TR_TEXT else None,
                          'trigger': tt[tti] if fl & F.TR_TRIGGER else None,
                          'actions': ac[ai] if fl & F.TR_ACTION else None,
                          'next': None if final else str(nxt),
                          'dlg': None if final else (dlg.rstrip(b'\0').decode('latin-1') or None)})
        if trg != 0xFFFFFFFF:
            roots.append((trg, i))
        states.append({'label': str(i), 'text': text(sref), 'trigger': st[trg] if trg != 0xFFFFFFFF else None,
                       'trans': trans})
    if [t for t, _ in roots] != sorted(t for t, _ in roots):
        raise ValueError('root state triggers are not in state order (write_dlg cannot keep that order)')
    return states, flags


def dlg_round_trip(name, b, tlk, strref):
    """DLG bytes -> D text -> DLG bytes; None if identical, else a short reason."""
    try:
        states, flags = read_dlg_states(b, tlk)
        tra = dsrc.TraTable()
        d = dsrc.write_d(name, states, tra)
        tra2 = dsrc.TraTable()
        tra2.text, tra2.ids = dict(tra.text), dict(tra.ids)
        _, out = dsrc.compile_d(d, tra2, strref, f'<{name} decompiled>')
        again = F.write_dlg(out, flags)
    except (ValueError, SyntaxError, KeyError, NotImplementedError) as e:
        return f'does not decompile and compile: {e}'
    if again == b:
        return None
    k = next((i for i, (x, y) in enumerate(zip(b, again)) if x != y), min(len(b), len(again)))
    return f'DLG bytes differ from offset {k:#x} (size {len(b)} -> {len(again)})'


def decompile_check(game_dir):
    """[(file, reason)] for every BCS/DLG of game_dir/override that does not round-trip; also the counts.
    Files copied unchanged from GemRB's demo (Stage B's placeholder assets) are skipped: GemRB's install
    describes them, not our sources, and they were not written by our compilers."""
    ovr = os.path.join(game_dir, 'override')
    demo = os.path.join(paths.DEMO, 'override')
    demo_files = {f.upper(): os.path.join(demo, f) for f in os.listdir(demo)}
    files = {f.upper(): os.path.join(ovr, f) for f in os.listdir(ovr)}
    tlk = F.read_tlk(open(os.path.join(game_dir, 'lang', 'en_US', 'dialog.tlk') if
                          os.path.isfile(os.path.join(game_dir, 'lang', 'en_US', 'dialog.tlk')) else
                          os.path.join(game_dir, 'dialog.tlk'), 'rb').read())
    ref = {}
    for i, s in enumerate(tlk):
        ref.setdefault(s, i)

    def strref(text):
        return ref[text]
    ids = baf.Ids([ovr] + baf.DEFAULT_IDS)
    compiler = baf.Compiler(ids)
    baf._MERGED.update(compiler.merge_act | compiler.merge_trig)
    bad, counts = [], {'BCS': 0, 'DLG': 0, 'demo': 0}
    for f in sorted(files):
        ext = f.rsplit('.', 1)[-1]
        if ext in ('BCS', 'DLG') and f in demo_files and \
                open(demo_files[f], 'rb').read() == open(files[f], 'rb').read():
            counts['demo'] += 1
            continue
        if ext == 'BCS':
            why = bcs_round_trip(open(files[f], encoding='latin-1', newline='').read(), compiler, ids)
        elif ext == 'DLG':
            why = dlg_round_trip(f[:-4], open(files[f], 'rb').read(), tlk, strref)
        else:
            continue
        counts[ext] += 1
        if why:
            bad.append((f, why))
    return bad, counts


def main(argv):
    game = 'ds2' if '--ds2' in argv else 'ds1'
    lay = paths.DS2 if game == 'ds2' else paths.DS1
    if not os.path.isdir(lay.ovr):
        sys.exit(f'no build in {lay.game}: run {"build_ds2.py" if game == "ds2" else "build_game.py"} ab first')
    out = os.path.join(paths.CHECKOUT, 'build', 'roundtrip')
    print(f'1. compile: Stage B of {game} again into {out}')
    new = rebuild(game, out)
    cur_tree, new_tree = tree(lay.game), tree(new)
    diff = compare_trees(cur_tree, new_tree)
    for p, what in diff:
        print(f'   {p}: {what}')
    print(f'   {len(cur_tree)} files in the build, {len(new_tree)} rebuilt, {len(diff)} differ')
    print(f'2. decompile: every BCS and DLG of {lay.game} back to BAF and D, compiled again')
    bad, counts = decompile_check(lay.game)
    for f, why in bad:
        print(f'   {f}: {why}')
    print(f'   {counts["BCS"]} scripts, {counts["DLG"]} dialogs, {len(bad)} differ '
          f'({counts["demo"]} GemRB demo copies skipped)')
    if '--keep' not in argv:
        shutil.rmtree(out, ignore_errors=True)
    total = len(diff) + len(bad)
    print(f'round trip {game}: {"OK, zero differences" if not total else f"{total} differences"}')
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
