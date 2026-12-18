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

## Gate

### Gate failure 1 (2026-12-18)

Reason: no end after 180 min, killed. `session.py gate dialog-job-recording-gaps --missing` exit 1, output in D:\Downloads\gemrb\dsport\work\worker-logs\w3-20261218-092425-gate.log, its end:  map picture; in no sub-map (region area only): 1 region Exit0 D2RG43: 9 sub-areas, 3 with a DS2 map picture D2RG44: 2 sub-areas, 2 with a DS2 map picture D2RG45: 3 sub-areas, 0 with a DS2 map picture 122 sub-map areas 467 actor types, 362 actors placed, 66 exits 522 items (382 icons) 11 notes (dsnotes.2da) 180 DS1 items, 130 DS1 spells for the party import 60 rule tables timing: ds2 Stage A 6349.2 s (1 workers): scripts 3629.4, pool-wait 1800.4, dialogs 792.4, script-creatures 37.3, ui-art 27.1, portraits-narrators 21.1, region-art 13.4, instances 10.8, area-sources 8.4, actors 2.5, movies 2.2, items 1.2, effects-doors 1.0, swap 0.8, exits 0.4, speech 0.3, audio 0.1, rules 0.1, setup 0.0, stores-journal 0.0 19 areas; extracted D:\Downloads\gemrb\dsport\.claude\worktrees\dialog-job-recording-gaps\work\ds2\src 0 patch files from D:\Downloads\gemrb\dsport\.claude\worktrees\dialog-job-recording-gaps\patches\ds2 21 female PC voice clips (Cici Fyre, CC0) build pool (ds2 Stage B): all 2 slots in use machine-wide, waiting up to 30 min build pool (ds2 Stage B): slot 0 of 2 taken after 29.2 min build pool (ds2 Stage B): memory for one worker only, waiting up to 20 min for ds2 Stage A to end
Fix (2026-12-18): no code cause. The log shows build-pool contention, not slow code: DS1 built and gated (receipt-ds1.json), but DS2 waited 30 min for a slot, ran Stage A serial (6349 s, of it 1800 s pool-wait; the 4549 s left matches the earlier serial 4540 s), then waited another 29 min for a Stage B slot. Stage A in the worktree is complete; DS2 Stage B is pre-built here so the next gate only runs the DS2 suite.
