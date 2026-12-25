"""Which try of a dialog fits (driver._build_tries; task translator-failed-tries).

A dialog is built with one setting after the other until one is not too big. The tries before that one held 84% of the
time of DS1's costly dialogs and left nothing in the build. HINTS (tryhints_data.py, generated) names the try that
fitted, so a build starts there. A hint only saves time: without one, or when its try no longer fits, all tries are
gone through as before. But after a change of the translator an earlier, more exact try may fit that a hint skips, so
make the hints again now and then:

    python tools/try_hints.py            # both games: a full Stage A without hints, then tryhints_data.py

DS_TRY_HINTS=off: build without them. DS_TRY_HINTS_OUT=<file>: append a line for each dialog that took more than one try
(what try_hints.py reads).
"""
import os, zlib

from translate import dialogcache
from translate.tryhints_data import HINTS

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
    """(does a try fit, the values of driver.Try) or None."""
    return None if OFF else HINTS.get(game, {}).get(key(item))


def note(game, item, fits, settings, runs):
    if OUT and runs >= MIN_RUNS:
        t = tuple(None if v is None else tuple(sorted(v)) if isinstance(v, (set, frozenset)) else v for v in settings)
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(f'{(game, key(item), fits, t)!r}\n')
