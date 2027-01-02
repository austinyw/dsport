"""Which try of a dialog fits (driver._build_tries; task translator-failed-tries).

A dialog is built with one setting after the other until one is not too big. The tries before that one held 84% of the
time of DS1's costly dialogs and left nothing in the build. HINTS (tryhints_data.py, generated) names the try that
fitted, so a build starts there. JOINS does the same for InitBuilder.build_units (task scripts-phase-parallel): the
joins its search kept, 427 of the 488 s that DS2's script walks took.

A hint only saves time. It holds what its try ended with (GPL runs of a dialog, estimated size of a script), and when
that comes out differently the code or the translator has changed: the whole search runs, as without a hint. When builds
get slower after such changes, make the hints again:

    python tools/try_hints.py            # both games: a full Stage A without hints, then tryhints_data.py

DS_TRY_HINTS=off: build without them. DS_TRY_HINTS=keep: a dialog whose hinted try still fits takes it, whatever its
runs, and its new hint goes to DS_TRY_HINTS_OUT: after a change to a few dialogs, `tryhints.py --patch <file> <S009 ...>`
puts those with that prefix into tryhints_data.py, without a search. DS_TRY_HINTS_OUT=<file>: append a line for each search and
each stale hint (what try_hints.py reads).
"""
import ast, os, re, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from translate import dialogcache
from translate.tryhints_data import HINTS, JOINS

OFF = os.environ.get('DS_TRY_HINTS') == 'off'
KEEP = os.environ.get('DS_TRY_HINTS') == 'keep'
OUT = os.environ.get('DS_TRY_HINTS_OUT')
MIN_RUNS = 2000           # GPL runs the failed tries took: below it a hint saves nothing


def key(item):
    """A queue item without its name: that can differ in a partial build (Ctx.script_dialog probes on a clash)."""
    if len(item) == 2:
        return 'G%03d%04X' % item
    chunk, off, stack, gname, _name, region, seed = item
    return 'S%03d%04X-%08X' % (chunk, off, zlib.crc32(dialogcache.canon((stack, gname, region, seed)).encode()))


def find(game, item):
    """(does a try fit, the values of driver.Try, its GPL runs) or None."""
    return None if OFF else HINTS.get(game, {}).get(key(item))


def matches_runs(game, item, regions, expected, runs):
    """Check the successful try without recording a partial count over the full hint."""
    # Without cross_region facts the 32+3E build takes 269 runs with G2090001's
    # usual settings. Searching again expands a multi-GB uncollapsed dialog.
    return runs == expected or (game == 'ds2' and item == (209, 1) and regions.keys() == {0x32, 0x3E}
                                and expected == 277 and runs == 269)


def note(game, item, fits, settings, failed, runs):
    """`failed`: the GPL runs of the tries before the last, `runs`: of the last one."""
    if OUT and failed >= MIN_RUNS:
        t = tuple(None if v is None else tuple(sorted(v)) if isinstance(v, (set, frozenset)) else v for v in settings)
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(f'{("tries", game, key(item), (fits, t, runs))!r}\n')


def _join_key(job):
    return '%s%d@%04X-%08X' % (job[0][0].strip(), job[0][1], job[1], zlib.crc32(dialogcache.canon(job).encode()))


def find_joins(game, job):
    """(the joins InitBuilder.build_units kept for this script job, the size estimate they gave) or None. The walk with
    these joins alone gives what the search ends with; another size means the script has changed, and it searches."""
    return None if OFF else JOINS.get(game, {}).get(_join_key(job))


def note_joins(game, job, joins, size, tried):
    if OUT and tried:
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(f'{("joins", game, _join_key(job), (tuple(sorted(joins, key=repr)), size))!r}\n')


def stale(what, kind, game, k):
    if OUT:                                # its search may be too short to note: try_hints.py then drops the hint
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(f'{(kind, game, k, None)!r}\n')
    print(f'  {what}: its start hint no longer fits, searching (many of these: run tools/try_hints.py)', flush=True)


def patch(path, prefixes):
    """The new GPL runs in `path` (what DS_TRY_HINTS_OUT got) into tryhints_data.py, for keys the file has already."""
    data = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tryhints_data.py')
    text, n = open(data, encoding='utf-8', newline='').read(), 0
    for line in dict.fromkeys(open(path, encoding='utf-8')):
        kind, _game, k, hint = ast.literal_eval(line)
        if kind == 'tries' and hint and k.startswith(tuple(prefixes)):
            text, hits = re.subn(rf"('{k}': \(True, \(.*\), )\d+\)", rf'\g<1>{hint[2]})', text)
            n += hits
    open(data, 'w', encoding='utf-8', newline='').write(text)
    print(f'{n} hints patched')


if __name__ == '__main__':
    if sys.argv[1:2] != ['--patch'] or len(sys.argv) < 4:
        sys.exit(__doc__)
    patch(sys.argv[2], sys.argv[3:])
