---
type: task
title: 'Close the shared-state gaps in the dialog worker log'
description: 'toggle_actor misses, missile_to, COMPLEMENT and unknown Ctx fields reach a dialog job without being logged or reset; close them so a replayed result is always checked.'
status: draft
task_state: done
parent: translation-incremental-cache-design
priority: 2
size: M
depends_on: []
touches: [tools/translate/driver.py, tools/translate/core.py, tools/translate/actions.py]
tags: [build, translation, cache]
verify_none: 'build determinism only; the proof is the byte-identical serial and pooled Stage A trees plus tools/dialog_job_selftest.py, and the pooled DS1 tree matches main''s (no dialog or script changed), so no player-visible behaviour to test'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Close the shared-state gaps in the dialog worker log

**Justification:** a parallel Stage A can differ from a serial one through these reads today, and a cache would make such a difference last. No wrong output is known.

## Approach
Do the four numbered items under "Shared state" in [the cache design](/pipeline/translation-cache-design.md).

## Done when
- Serial (`DS_JOBS=1`) and pooled Stage A trees are byte-identical for DS1 and DS2.
- A unit check shows `_can_commit` rejects a log whose `toggle_actor` result changed, and that an unlisted `Ctx` field raises.

## Result
**Result:** all four gaps closed (`tools/translate/driver.py`, `core.py`; the [cache design](/pipeline/translation-cache-design.md) section now says how). `toggle_actor` logs every call with its result and `_can_commit` recomputes it (real `creatures` plus the log's own `creature`/`trap`); both paths start a dialog with no `missile_to` and the serial one restores the caller's; `core.formula_scope` gives each job empty `COMPLEMENT` / `_FORMULA_CACHE` / `_TEXT_CACHE`; `_RecordCtx` reads only `driver._BASE_READS` and raises `UnlistedCtxField` (not an AttributeError) for anything else.
- Serial vs pooled (`git diff --no-index`, exit 0, no output): DS1 5866 files (pooled 660 s, 4 workers; serial 770 s), DS2 8131 files (pooled 4484 s, 2 workers; serial 4540 s). No `UnlistedCtxField` in either game's pooled build.
- Against main's Stage A: DS2 pooled tree identical; DS1 differs only in the intro-movie files main's `work/ds1/src` predates (`DSINTRO.mve`, `DSDECREE.mve`, `mvesnd.2da`, ...), no dialog or script. So players notice nothing: this is build determinism for the [dialog cache](/tasks/translation-dialog-cache.md).
- `tools/dialog_job_selftest.py` prints OK: a log whose `toggle_actor` result changed is rejected, an unlisted `Ctx` field raises even through `getattr(..., default)`, a job starts with no `missile_to`, and `formula_scope` isolates and restores the formula state.