"""Self-test of the dialog worker log (translate/driver.py, task dialog-job-recording-gaps): every read of shared
build state a pooled dialog job makes is logged and checked by _can_commit, or reset per job.

    python tools/dialog_job_selftest.py      # prints OK, or the failed check and exits 1
"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translate import core as C
from translate import driver as D


class _FakeCtx:
    """The parts of driver.Ctx _can_commit and _RecordCtx read."""
    def __init__(self, creatures=()):
        self.creatures = set(creatures)
        self.handlers, self.followers, self.dialog_walks = {}, {}, {}
        self.dialog_calls, self.call_names, self.dialog_hosts = {}, set(), {}
        self.g, self.secret, self.region, self.allegiances = 'gpl', 'stale', None, {}
        self.tra = types.SimpleNamespace(ref=lambda t: 0)

    def toggle_sets(self):
        return frozenset({5, 6}), frozenset({6})        # 5, 6 have toggled pictures; 6 is placed


def _snap(ctx):
    return dict(owner=None, handlers={}, followers={}, dialog_walks={}, dialog_calls={}, call_names=set(),
                dialog_hosts={}, speakers={}, stores={}, creatures=set(ctx.creatures), requested=set())


def main():
    fails = []

    def check(what, ok):
        if not ok:
            fails.append(what)

    # 1. toggle_actor: a False result is logged too, and _can_commit rejects a log whose result changed
    base = _FakeCtx()
    rec = D._RecordCtx(base, _snap(base), 1)
    check('toggle_actor of an object not made yet is False', rec.toggle_actor(5) is False)
    check('toggle_actor logs a False result', rec._log == [('toggle_actor', 5, False)])
    check('_can_commit takes the log while the result is the same', D._can_commit(_FakeCtx(), rec._log))
    check('_can_commit rejects the log once an earlier dialog made the creature',
          not D._can_commit(_FakeCtx(creatures={5}), rec._log))
    rec = D._RecordCtx(base, _snap(base), 1)
    rec.creature(5)
    check('toggle_actor after creature() in the same job is True', rec.toggle_actor(5) is True)
    check('_can_commit counts the log\'s own creature()', D._can_commit(_FakeCtx(), rec._log))
    check('_can_commit checks a placed object', D._can_commit(_FakeCtx(), [('toggle_actor', 6, True)])
          and not D._can_commit(_FakeCtx(), [('toggle_actor', 6, False)]))
    real = _FakeCtx()
    D._apply_log(real, [('toggle_actor', 5, False), ('toggle_actor', 6, True)], [],
                 ({}, {}, set(), set(), {}))
    check('_apply_log records only the True toggles', getattr(real, 'toggle_actors', None) == {6})

    # 2. missile_to: a job starts without the PROJECTILE_TARGET of the dialog before
    base.missile_to = ('chunk', (1, 2))
    rec = D._RecordCtx(base, _snap(base), 1)
    check('a job starts with no missile_to', rec.missile_to == (None, None))

    # 4. an unlisted Ctx field raises (getattr with a default cannot swallow it); listed ones pass through
    try:
        getattr(rec, 'secret', None)
        check('an unlisted Ctx field raises', False)
    except D.UnlistedCtxField:
        pass
    check('a listed Ctx field reads the worker Ctx', rec.g == 'gpl')
    check('a dunder lookup stays an AttributeError', getattr(rec, '__deepcopy__', None) is None)

    # 3. COMPLEMENT / _FORMULA_CACHE / _TEXT_CACHE: each job its own, the caller's back afterwards
    outer = ('lit', 'outer'); C.formula_text(outer); C.COMPLEMENT[frozenset({'x'})] = ('lit', 'y')
    before = C.COMPLEMENT, C._FORMULA_CACHE, C._TEXT_CACHE
    with C.formula_scope():
        check('a job starts with empty formula state',
              not C.COMPLEMENT and not C._FORMULA_CACHE and not C._TEXT_CACHE)
        C.exclusive_cases(('and', [('lit', 'A'), ('lit', 'B')]), ('and', [('lit', 'C'), ('lit', 'D')]))
        check('exclusive_cases fills the job\'s COMPLEMENT', len(C.COMPLEMENT) == 2)
    check('the caller\'s formula state is back', (C.COMPLEMENT, C._FORMULA_CACHE, C._TEXT_CACHE) == before
          and C.COMPLEMENT is before[0] and len(C.COMPLEMENT) == 1)

    for f in fails:
        print('FAIL', f)
    print('OK' if not fails else f'{len(fails)} failed')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
