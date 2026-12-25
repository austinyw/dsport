"""Stage A, last step: write each distinct script-started dialog once (task dialog-dedupe-output).

driver.Ctx.script_dialog makes one dialog per entry key (call stack, gname objects, seed), and many of those come out
byte-identical apart from their own name and header comment (DS1: 434 of 1,004 MB). Here the .d files of the script
dialogs are grouped by their body (from `BEGIN` on) with the dialog's own name masked; each group keeps its lowest name
(stable across builds) and every reference to the others in <src>/baf and <src>/dlg is pointed at it. A rename can
make two more dialogs identical (they started different copies of one dialog), so it repeats until nothing merges.

CLI (a report on a finished Stage A, nothing written): python tools/translate/dlgdedupe.py <src dir>
"""
import collections
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import readahead

# driver.Ctx.script_dialog names. The word start is looked up behind the S: a pattern that begins with a letter is
# searched for 20 times faster than one that begins with \b (hundreds of MB a build)
NAME = re.compile(r'S(?<=\bS)\d{3}[0-9A-F]{4}\b')
BEGIN = re.compile(r'^BEGIN ', re.M)


def body_key(name, text):
    """The dialog's body (from BEGIN on, so not its header comment) with its own name masked -> a hash."""
    m = BEGIN.search(text)
    body = text[m.start():] if m else text
    body = re.sub(rf'{name}(?<=\b{name})\b', '\0', body)        # as NAME
    return hashlib.blake2b(body.encode('utf-8'), digest_size=20).digest()


def groups(src_dir, names):
    """{kept name: [other names]} of the script dialogs `names` whose .d bodies are identical."""
    by_key = collections.defaultdict(list)
    paths = {os.path.join(src_dir, 'dlg', n + '.d'): n for n in sorted(names)}
    for p, text in readahead.texts([p for p in paths if os.path.exists(p)]):
        by_key[body_key(paths[p], text)].append(paths[p])
    return {g[0]: g[1:] for g in by_key.values() if len(g) > 1}


def _rewrite(src_dir, rename):
    """Point every reference to a renamed dialog in <src>/baf/*.baf and <src>/dlg/*.d at its kept name.
    -> {file: references moved}"""
    moved = {}
    if not rename:
        return moved
    for sub, ext in (('baf', '.baf'), ('dlg', '.d')):
        d = os.path.join(src_dir, sub)
        if not os.path.isdir(d):
            continue
        for p, t in readahead.texts([os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(ext)]):
            n = 0

            def repl(m):
                nonlocal n
                new = rename.get(m.group(0))
                if new is None:
                    return m.group(0)
                n += 1
                return new
            t2 = NAME.sub(repl, t)
            if n:
                with open(p, 'w', encoding='utf-8', newline='') as fh:
                    fh.write(t2)
                moved[os.path.join(sub, os.path.basename(p))] = n
    return moved


def dedupe(src_dir, names):
    """Collapse the identical script dialogs among `names` in src_dir (see the module doc).
    -> ({removed name: kept name}, {file: references moved}, bytes before, bytes after)"""
    dlg = os.path.join(src_dir, 'dlg')
    names = {n for n in names if os.path.exists(os.path.join(dlg, n + '.d'))}
    before = sum(os.path.getsize(os.path.join(dlg, n + '.d')) for n in names)
    removed, moved = {}, collections.Counter()
    while True:
        g = groups(src_dir, names)
        if not g:
            break
        rename = {o: k for k, others in g.items() for o in others}
        for o in rename:
            os.remove(os.path.join(dlg, o + '.d'))
        names -= set(rename)
        for o, k in list(removed.items()):          # earlier merges into a name merged now
            removed[o] = rename.get(k, k)
        removed.update(rename)
        moved.update(_rewrite(src_dir, rename))
    after = sum(os.path.getsize(os.path.join(dlg, n + '.d')) for n in names)
    return removed, dict(moved), before, after


def _rename(ctx, src_dir, rename):
    """Give the dialogs `rename` {built name: new name} their new name: file, references and ctx's records."""
    dlg = os.path.join(src_dir, 'dlg')
    for o, k in rename.items():
        p = os.path.join(dlg, o + '.d')
        if os.path.exists(p):
            os.replace(p, os.path.join(dlg, k + '.d'))
    moved = _rewrite(src_dir, rename)
    for o, k in rename.items():
        for m in (ctx.dialog_hosts, ctx.pics, ctx.root_pics, ctx.dialog_cells):
            if o in m:
                m[k] = m.pop(o)
    for lst in (ctx.dialogs, ctx.no_pics):
        lst[:] = [rename.get(d, d) for d in lst]
    for c in getattr(ctx, 'dialog_calls', {}).values():
        c['dialogs'] = {rename.get(d, d) for d in c['dialogs']}
    return moved


def apply(ctx, src_dir):
    """translate_game's last step: dedupe ctx's script dialogs and update ctx's dialog lists. -> the report line"""
    # one job served several entry keys (driver.script_dialog, task dialog-dedupe-stack-key): it takes the lowest
    # of their names, the one the dedupe below would have kept from their identical copies. Jobs that other hosts
    # started and that took this one's dialog (driver._share, task dialog-jobs-across-hosts) go in the same way
    names = {job: set(ns) for job, ns in getattr(ctx, 'dialog_jobs', {}).values()}
    shared = sum(len(ns) - 1 for ns in names.values())
    aliases = getattr(ctx, 'dialog_aliases', {})
    rename = {}
    for a, leader in aliases.items():
        names[leader] |= names.pop(a)
        ctx.dialog_hosts.setdefault(leader, set()).update(ctx.dialog_hosts.pop(a, set()))
        for m in (ctx.pics, ctx.root_pics, ctx.dialog_cells):
            m.pop(a, None)
    for job, ns in names.items():
        rename[job] = min(ns)
    rename.update({a: rename[leader] for a, leader in aliases.items()})
    rename = {o: k for o, k in rename.items() if o != k}
    _rename(ctx, src_dir, rename)
    removed, moved, before, after = dedupe(src_dir, set(ctx.dialog_hosts))
    for o, k in removed.items():
        ctx.dialog_hosts.setdefault(k, set()).update(ctx.dialog_hosts.pop(o, set()))
        for m in (ctx.pics, ctx.root_pics, ctx.dialog_cells):
            m.pop(o, None)
    gone = set(removed)
    ctx.dialogs[:] = [d for d in ctx.dialogs if d not in gone]
    ctx.no_pics[:] = [d for d in ctx.no_pics if d not in gone]
    return (f'{shared} script dialog entries shared a job, {len(aliases)} jobs took another host\'s dialog ({len(rename)} renamed), '
            f'{len(removed)} script dialogs identical to another dropped ({before / 1e6:,.1f} -> {after / 1e6:,.1f} MB '
            f'of script dialogs), {sum(moved.values())} references moved in {len(moved)} files')


def main(src_dir):
    dlg = os.path.join(src_dir, 'dlg')
    names = {f[:-2] for f in os.listdir(dlg) if f.endswith('.d') and NAME.fullmatch(f[:-2])}
    g = groups(src_dir, names)
    size = lambda n: os.path.getsize(os.path.join(dlg, n + '.d'))
    dup = sum(size(o) for others in g.values() for o in others)
    print(f'{len(names)} script dialogs, {len(g)} groups, {sum(map(len, g.values()))} copies, {dup / 1e6:,.1f} MB')
    for k, others in sorted(g.items(), key=lambda kv: -size(kv[0]) * len(kv[1])):
        print(k, ' '.join(others))


if __name__ == '__main__':
    main(sys.argv[1])
