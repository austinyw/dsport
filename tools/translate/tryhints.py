"""Which try of a dialog fits (driver._build_tries; task translator-failed-tries).

A dialog is built with one setting after the other until one is not too big. The tries before that one held 84% of the
time of DS1's costly dialogs and left nothing in the build. HINTS (tryhints_data.py, generated) names the try that
fitted, so a build starts there. JOINS does the same for InitBuilder.build_units (task scripts-phase-parallel): the
joins its search kept, 427 of the 488 s that DS2's script walks took.

A hint only saves time. It holds what its try ended with (GPL runs of a dialog, estimated size of a script), and when
that comes out differently the code or the translator has changed: the whole search runs, as without a hint. When builds
get slower after such changes, make the hints again:

    python tools/try_hints.py            # both games: a full Stage A without hints, then tryhints_data.py

DS_TRY_HINTS=off: build without them. DS_TRY_HINTS_OUT=<file>: append a line for each search (what try_hints.py reads).
"""
import os, zlib

from translate import dialogcache
from translate.tryhints_data import HINTS, JOINS

OFF = os.environ.get('DS_TRY_HINTS') == 'off'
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


def stale(what):
    print(f'  {what}: its start hint no longer fits, searching (many of these: run tools/try_hints.py)', flush=True)
