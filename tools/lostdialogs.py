"""Dialogs that a script starts and the build did not write (build-reports-lost-dialogs).

A dialog that ends in TOO BIG, "recursion limit" or without a text is a line in <src>/todo and no .d file. The script
that starts it then does nothing, and so does the player's click. build_game.translate_game prints each one, with that
line, at the end of Stage A for both games (missing(), report()). script_impact.py names those that main's build has and
the branch's has not (gone()).

Usage: lostdialogs.py <src dir>      a report on a finished Stage A (a dialog that dlgdedupe renamed gets no reason:
                                     only the build knows the name it was built under)
       lostdialogs.py --selftest
"""
import collections, os, re, sys

import readahead

STARTED = re.compile(r'\bStartDialogOverride\("(\w+)"')
NAMED = re.compile(r'\b(?:StartDialogOverride|SetDialog)\("(\w+)"')
FAILED = re.compile(r'(\w+): (?!GPL \d+@)(.+)')         # driver.todo_line's other lines are sites inside a built dialog


def reasons(src):
    """{dialog: why it was not built} from the todo files of one Stage A output."""
    out = {}
    d = os.path.join(src, 'todo')
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else ():
        if f.startswith('todo_') and f.endswith('.txt'):
            for ln in readahead.read(os.path.join(d, f)).splitlines():
                m = FAILED.match(ln)
                # a built dialog may have such a line too (a condition too big): the last line is the build's result
                if m:
                    out[m[1]] = m[2]
    return out


def built_as(ctx):
    """{name the scripts use: name the dialog was built (or failed) under}, for the jobs dlgdedupe.apply renamed."""
    aliases = getattr(ctx, 'dialog_aliases', {})
    names = collections.defaultdict(set)
    for job, ns in getattr(ctx, 'dialog_jobs', {}).values():
        names[aliases.get(job, job)] |= ns
    return {min(ns): job for job, ns in names.items()}


def missing(src, ctx=None):
    """[(dialog, scripts that start it, why it was not built)] of a Stage A output. Only scripts start dialogs with
    StartDialogOverride: the .d files (2.5 GB in DS2) are not read."""
    here = {f[:-2].upper() for f in os.listdir(os.path.join(src, 'dlg')) if f.endswith('.d')}
    by = collections.defaultdict(list)
    d = os.path.join(src, 'baf')
    for p, text in readahead.texts([os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith('.baf')]):
        for n in set(STARTED.findall(text)):
            if n.upper() not in here:
                by[n].append(os.path.splitext(os.path.basename(p))[0])
    if not by:
        return []
    why, job = reasons(src), built_as(ctx)
    return [(n, by[n], why.get(job.get(n, n)) or 'no reason in the todo files') for n in sorted(by)]


def report(src, ctx=None):
    lost = missing(src, ctx)
    if not lost:
        return 'every dialog that a script starts was built'
    return '\n'.join([f'WARNING: {len(lost)} dialogs that scripts start were NOT BUILT (the player\'s click does nothing):']
                     + [f'    {n}: {why}; started by {" ".join(by[:6])}' + (f' +{len(by) - 6}' if len(by) > 6 else '')
                        for n, by, why in lost])


def gone(old, new, partial=False):
    """The dialogs of main's build `old` that `new` lacks (both {'dlg/NAME.d' or 'baf/NAME.baf': text}), but for those
    only main's scripts and dialogs name: renamed, or not started any more. One that no script names in either build
    belongs to a creature or an item: it counts, but not when `new` is a partial build, which has only some of those."""
    lost = {n[4:-2] for n in set(old) - set(new) if n.startswith('dlg/')}
    if not lost:
        return []
    names = lambda texts: {n for t in texts.values() for n in NAMED.findall(t)}
    here = lost & names(new)
    return sorted(here if partial else here | (lost - names(old)))


def selftest():
    import pathlib, tempfile, types
    from translate import dlgdedupe
    start = 'IF\n  True()\nTHEN\n  RESPONSE #100\n    ActionOverride(Player1,StartDialogOverride("%s",Player1))\nEND\n\n'
    with tempfile.TemporaryDirectory() as src:
        def put(rel, text):
            p = pathlib.Path(src, rel)
            p.parent.mkdir(exist_ok=True)
            p.write_text(text, encoding='utf-8', newline='\n')
        for n in ('S0010005', 'S0010008', 'G0010001'):
            put(f'dlg/{n}.d', f'{n}: head\nBEGIN ~{n}~\n{n[0]}\n')
        put('baf/A.baf', ''.join(start % n for n in ('S0010005', 'S0010008', 'S0010007', 'G0010001', 'S0010009')))
        put('baf/B.baf', start % 'S0010009')
        put('todo/todo_script_dialogs.txt', "// dialogs started by scripts: {'dialogs': 3}\n"
            'S0010005: GPL 1@0x0002 X()  -- y\nS0010007: TOO BIG (9 states)\nS0010009: recursion limit\n')
        # S0010005 is built and gets the name S0010001, S0010008 is the same dialog and goes; S0010007 failed under
        # that name and its script starts S0010003
        ctx = types.SimpleNamespace(
            dialog_jobs={1: ('S0010005', {'S0010005', 'S0010001'}), 2: ('S0010007', {'S0010007', 'S0010003'}),
                         3: ('S0010008', {'S0010008'}), 4: ('S0010009', {'S0010009'})},
            dialog_hosts={n: set() for n in ('S0010005', 'S0010007', 'S0010008', 'S0010009')},
            pics={}, root_pics={}, dialog_cells={}, dialogs=[], no_pics=[])
        dlgdedupe.apply(ctx, src)
        assert sorted(os.listdir(os.path.join(src, 'dlg'))) == ['G0010001.d', 'S0010001.d']
        assert missing(src, ctx) == [('S0010003', ['A'], 'TOO BIG (9 states)'), ('S0010009', ['A', 'B'], 'recursion limit')], \
            missing(src, ctx)
        text = report(src, ctx)
        assert 'WARNING: 2 dialogs' in text and '    S0010009: recursion limit; started by A B' in text, text
        put('dlg/S0010003.d', '')
        put('dlg/S0010009.d', '')
        assert report(src, ctx) == 'every dialog that a script starts was built'
    # gone(): L is lost, R is renamed to R2, U is not started any more, T is a creature's
    old = {'dlg/L.d': '', 'dlg/R.d': '', 'dlg/U.d': '', 'dlg/T.d': '', 'baf/A.baf': start % 'L' + start % 'R' + start % 'U'}
    new = {'dlg/R2.d': '', 'baf/A.baf': start % 'L' + start % 'R2'}
    assert gone(old, new) == ['L', 'T'] and gone(old, new, partial=True) == ['L'] and gone(old, old) == []
    print('lostdialogs.py selftest: ok')


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] in ('-h', '--help'):
        sys.exit(__doc__)
    if sys.argv[1] == '--selftest':
        selftest()
    else:
        print(report(sys.argv[1]))
