---
type: decision
title: "Incremental translation cache (design)"
description: "Design, not built: cache Stage A dialog jobs by content. What goes in the key, what is validated at replay, when an entry is dropped, and what proves an incremental Stage A equals a clean one."
status: draft
tags: [pipeline, build, translation, cache]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Incremental translation cache (design)

Nothing here is implemented. It fixes the rules an implementation must meet; [build-incremental-equivalence](/tasks/build-incremental-equivalence.md) is the gate side. Stages and build times: [plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md).

## What is cached

- **Unit**: one dialog job, the tuple `driver._worker_build_dialog` returns (status, states, pics, TODOs, side-effect log, string list, deltas). It already is position independent: strings are text or `@900xxxxxx` placeholders, and side effects are a log that `_can_commit` checks and `_apply_log` replays.
- **Not cached**: the finished `.d` file. Its `@id`s are numbers in first-use order (`TraTable.ref`), so a new string in one dialog renumbers all later ones.
- **Not cached in the first version**: `InitBuilder` scripts, `instances.expand_sources`, areas, art, items, and all of Stage B. They read live `Ctx` state with no recorded log.
- A hit takes the place of `fut.result()` in `_drain`. Queue order, validation, replay, `strings.tra`, TODO files and stats run as today, so a cache can only change *who computed* a result. The serial path (`_build_one_serial`: one-item batches, no pool) must look up and store through the same recording context, or a low-memory build gets no cache.

## Key

SHA-256 over a canonical encoding of every part below. Canonical: dicts and sets sorted, tuples and lists tagged, ints and strings typed. An unknown type makes the job uncacheable; never fall back to `repr`, which can hold an address.

| Part | Content | Why |
|---|---|---|
| Schema | a number in the cache module | entry format or replay rules changed |
| Code | blob ids of `buildstamp.build_modules(('tools/translate/driver.py',))`, plus the cache module, Python's full version | any of the 30 files can change a result |
| Game data | `game`; SHA-256 of GPLDATA.GFF, (SEG)OBJEX.GFF and DS2's RESOURCE.GFF | chunks, `scan_*` tables, `no_ojff`, `missile_fx` |
| Records | SHA-256 of `item_records.json` and `monsters.json`; `item_types` when it is a list | `C.ITEMS`, `ITEM_NAMES`, `MINDS` |
| Worker setup | the rest of `_init_worker`'s arguments: areas (name, crop), doors, scale, audio, sound prefix, toggle sets | computed from areas and art, so a change to `rgn2area.py` or `doors.py` output shows here |
| Job | the whole queue item (chunk, offset, stack, gname, name, region, seed with `_facing`) and the effective region | the job itself |
| Own state | `owner`; this dialog's `speakers` and `dialog_hosts`; `stores` | read while building, not logged |

- The first five parts are the same for every job of a build: hash them once into a *build prefix*.
- Stage A reads nothing from the git-ignored `ref/`, which no build stamp sees: the REQUEST names (`actions._REQ`) are a table in the code since [stamp-requests-toml](/tasks/stamp-requests-toml.md). Keep it so.
- Read the code hashes **before** importing the translator, as `buildstamp.snapshot()` does. A file edited mid-build must not be stored under its new hash.
- Hash file contents, never mtimes or a commit id: worktrees and dirty trees are normal here.
- Do not hash the whole `_snapshot(ctx)`. One new handler number would then miss every later dialog.
- `DLG_ONLY` set (dev): cache off, both ways.
- Chunk-level data keys (only the GPL chunks a dialog reads) are not worth it: the game files never change, and `scan_*` reads all chunks anyway.

## Shared state: validate, don't hash

`handlers`, `followers`, `dialog_walks`, `dialog_calls`/`call_names` and `creatures` grow as dialogs commit. An entry stores the log with the return values the job saw; a hit is used only if `_can_commit` gets the same values from the real `ctx`. A failed check is a miss: build serially, as for a speculative result today, and store the new result.

One key can therefore have several valid results (other handler numbers). Keep up to 4 per key, newest first, and take the first that validates.

Every read of shared state must be in the key or in the log. Four gaps in the log were closed before the first entry is stored ([dialog-job-recording-gaps](/tasks/dialog-job-recording-gaps.md), 2026-12-18; they applied to the parallel build too; `tools/dialog_job_selftest.py` checks each):

1. `toggle_actor` returned False without a log entry when the object was not in `creatures` yet. Every call is now logged with its result (`('toggle_actor', oid, ok)`); `_can_commit` recomputes it from the real `ctx.creatures` plus the `creature`/`trap` entries earlier in the same log, and `_apply_log` records only the True ones.
2. `ctx.missile_to` (REQUEST 47 to 46) was dropped with the recording context, while the serial path kept it for the next dialog and the scripts after it. Both paths now start a dialog with `(None, None)`, and `_build_one_serial` puts the caller's value back afterwards.
3. `core.COMPLEMENT` (filled by `exclusive_cases`, read by `simplify`) carried facts from one dialog, or from the scripts built before it, into the next ones in that process; `_FORMULA_CACHE` held `simplify` results computed under it, and a cached `cnf_ok` skipped the `MAX_CELL_CNF` budget. `with core.formula_scope():` gives each dialog job (both paths) empty `COMPLEMENT`, `_FORMULA_CACHE` and `_TEXT_CACHE` and restores the caller's afterwards (the globals are rebound, not copied).
4. `_RecordCtx.__getattr__` passed every unknown name to the worker's own `Ctx`. It now passes only the names in `driver._BASE_READS` (game data set in `Ctx.__init__` / `_init_worker`, and caches of pure functions of it) and raises `UnlistedCtxField` for any other one: not an AttributeError, so `getattr(ctx, name, default)` cannot swallow it. A new field read by dialog code must be copied into `_RecordCtx` (or logged) if the build changes it, else listed there.

## Invalidation

- Nothing is invalidated in place. A changed input gives another key; old entries stay until pruned. Reverting a change hits again.
- **Too coarse is fine, too fine is a bug.** Do not hand-exclude a module from the code closure. To get more hits, move code out of the closure so that the import graph shows it.
- Cache `ok`, `no_text` and `too_big` (budgets count runs and copies, not time). Never cache `recursion` (depends on the stack) or an exception.
- **Store**: `paths.MAIN/work/cache/translate/<game>/<2 hex>/<key>`, shared by all worktrees, git-ignored, never shipped or seeded. Write to a temp file in the same folder, then `os.replace`. Entries are immutable, so no lock is needed; with variants, the file name gets the result's digest.
- Each entry ends with a SHA-256 of its payload. A short, unreadable or mismatching entry is a miss and is deleted. Cache errors never fail a build.
- **Pruning**: after a successful build, drop entries not used for 14 days, then the least recently used above a size cap. Deleting the folder is always safe.
- **Switch**: `DS_TRANSLATE_CACHE=off|on|verify`, default `off` until the gate task lands. Print hits, misses, failed validations and seconds saved per build.

## Equivalence

Incremental means byte-identical to clean, not "semantically equal": `@id`s, TODO files and `DS*`/`PW*` names included.

- **Compare** two complete Stage A trees (`work/<game>/src`, every file) with `roundtrip.tree` and `compare_trees`, plus the dialog stats. Zero differences, no allowed list. Stage B reads no other translation input, so equal `src` gives an equal game; `roundtrip.py` covers Stage B's own determinism.
- **Clean** means cache off and an empty work folder. A seeded worktree's Stage A is not a clean reference.
- **`verify` mode** looks up, rebuilds anyway and compares the whole tuple, so it names the dialog that differs. A difference fails the build and prints the key parts.

Required cases, DS1 and DS2, before `on` can be anyone's default:

| Case | Must show |
|---|---|
| cold, then warm, nothing changed | same tree; all cacheable jobs hit |
| warm, pool of 8 and `DS_JOBS=1` | same tree from both |
| a change outside the closure (`bafbuild.py`) that renumbers handlers or strings | same tree as clean; failed validations rebuilt |
| a change inside the closure (`core.py`) | zero hits |
| one changed byte in each key part (data, records, an area crop, a seed) | zero hits for the jobs it covers |
| a truncated and a bit-flipped entry | miss, same tree |
| a build killed while writing; two worktrees writing at once | no bad entry, same trees |
| a reverted change | hits again, same tree |

**Gates**: the Stage A stamp records `translation: clean` or `incremental` with the hit count; `seed_work` copies the stamp, so a seeded tree keeps its label. Until [build-incremental-equivalence](/tasks/build-incremental-equivalence.md) is done, `session.py gate`, receipts, main's baseline and releases accept `clean` only. After it, main's rebuild stays clean: it is the check that catches a wrong entry.

## Evidence (2026-12-17)

A throwaway probe ran a full DS1 Stage A with one worker process and built each of its 1,457 pool jobs three times. DS2 was not probed.

- **History**: rebuilt with `COMPLEMENT`, the formula caches, chunks and register caches cleared, 0 of 1,457 results differed, although 1,440 ran with `COMPLEMENT` facts from earlier dialogs. Only 4 jobs fill it themselves. So gap 3 is a risk, not a bug seen in DS1.
- **Shared state**: rebuilt with empty handlers, followers, walks, calls and creatures, 280 (19%) gave another result. They need the validated log; the other 81% do not depend on it.
- **Failed validations** in this clean build: 21 of 1,457, among them `S028D6DB` (30 s) and `S021693A` (29 s), which are built twice today. Storing the validated rebuild as a variant saves that too.
- **Cost**: 559 s of job time; the 10 slowest dialogs take 84% (`S02448AC` 97 s, `S024B5FA` 93 s, `S0244654` 91 s). Hits on those few matter more than the hit rate. They also bound the three drain waves.
- **Value**: of main's 305 first-parent commits since 2026-12-03 that touch a Stage A module, 111 (36%) touch no file of the code closure and could hit fully. The other 194 miss everything; the most frequent are `core.py` (44), `actions.py` (38), `spells.py` (36), `dlgbuild.py` (27) and `items.py` (25). Splitting what the translator needs out of `spells.py` and `items.py` is the cheapest way to more hits.

## Scripts: measured, not built (2026-12-17)

[translation-script-cache](/tasks/translation-script-cache.md) measured what caching `InitBuilder` jobs (`build`, `build_handler`, calls) could save. A throwaway probe wrapped each job in a full serial Stage A (`DS_JOBS=1`, main 87bf9133) to time it and list the `Ctx` names it touched.

| | DS1 | DS2 |
|---|---|---|
| Stage A wall time | 803 s | 4,343 s |
| `translate_inits` (the `scripts` phase of `build_times.py`) | 607 s | 3,460 s |
| dialog drains, all phases | 537 s | 3,926 s |
| script jobs | 1,675 jobs, 146 s | 2,291 jobs, 286 s |
| by kind | 32 inits 118 s, 1,413 handlers 27 s, 230 calls 2 s | 19 inits 65 s, 1,586 handlers 159 s, 686 calls 63 s |
| slowest 10 / 50 jobs | 71% / 98% | 72% / 98% |
| `units_baf` | 0.8 s | 1.1 s |

- **The `scripts` phase is mostly dialogs.** About 3/4 of it (DS1) and over 9/10 (DS2) is `driver.drain` of the dialogs that handlers start, which the dialog job cache already covers. Script jobs themselves are 18% (DS1) and 7% (DS2) of Stage A. Since [build-times-script-dialog-phase](/tasks/build-times-script-dialog-phase.md) (2026-12-18) those drains are their own `script-dialogs` phase in `build_times.py`, and `scripts` is the rest of `translate_inits` plus the USEWITH and item-use writers (a serial DS1 Stage A: `script-dialogs` 429 s, `scripts` 145 s).
- **Fewer hits than dialogs.** The script closure (`build_modules` of `driver.py` plus `bafbuild.py`) is 39 files, against the dialog closure's 30. It adds `bafbuild.py`, `instances.py`, `actors.py`, `pregens.py`, `difficulty.py`, `dscombat.py`, `rearattack.py`, `exits.py` and `ds1_parsers.py`. Of main's 272 first-parent commits since 2026-12-03 that touch a Stage A module, 61 (22%) leave it alone, against 114 (42%) for the dialog closure; `bafbuild.py` alone is in 41. So the expected saving is about 0.22 x 146 s = 32 s per DS1 rebuild and 63 s per DS2 rebuild.
- **What a job reads and writes**, beyond what a dialog job does: `script_dialog` (writes `queue`, `script_dialogs`, `requested`, `dialog_hosts`), `range_mirror` (writes `range_mirrors`; reads `creatures`, `templates` and the placements), `owner` and `_actor_ids` (written on every job), `missile_to` (DS2), `clock`, `sensed`, `transformed`, `click_host`, `usewith_first`, `allegiances` and `in_dialog`. Each must be a logged call with a checked return value, or a recorded read, as `dialogcache.Reads` does for dialogs.
- **What is not a job.** `translate_inits` itself keeps a lot of loop state that decides how a handler is hosted (`area_hosted` and its redo, `via_host`, `pickup_done`, `fight_over_done`, `arm_blocks`). A cached result would replace only the `InitBuilder` call, whose inputs then include the `host`, `owner`, `gname` and `click_owner` the loop picked.
