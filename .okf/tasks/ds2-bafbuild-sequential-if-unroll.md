---
type: task
title: 'DS2: bafbuild unrolls sequential independent IFs into 2^N blocks (DS438/DS406..429)'
description: 'After instances.py factored out expanded actions (420 MB -> 57.3 MB across the 12 temple BCS), DS438 (10.1 MB), DS523 (6.6 MB), DS467 (5.1 MB) and DS406..429 (4.1 MB each) still have 3,300-5,000 IF blocks because bafbuild unrolls sequential independent IF Range(...) branches in GPL 123/245/246 into their full Cartesian product.'
status: draft
task_state: done
verify_none: size-only translator change (same behaviour, fewer blocks); proved by the full DS1 and DS2 suites and the BCS sizes in the Result section
priority: 4
size: M
parent: ds2-temple-creature-script-size
depends_on: [/tasks/ds2-temple-creature-script-size.md]
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size, performance]
generated:
  by: antigravity/gemini
  at: 2026-12-07T08:30:00Z
---

# DS2: bafbuild unrolls sequential independent IFs into 2^N blocks

## Goal
Emit sequential independent `IF` statements in GPL handlers (e.g. GPL 123's 8 independent `IF Range(DSnnn, 19)` checks in `DS406..429`, GPL 245/246 in `DS438`/`DS467`/`DS434`/`DS433`) as linear chained blocks (or `Continue()` blocks) instead of their `2^N` Cartesian product, shrinking every remaining DS2 BCS under 2 MB.

## Context
- Found in [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md): after `instances.py` deduplicated `ChangeSpecifics`/`SetGlobal` and factored repeated instant/expanded actions into `BitCheck` atoms, the 12 D2RG44 temple scripts dropped from 420 MB to 57.3 MB (`DS438` 60.8 -> 10.1 MB, `DS467` 48.1 -> 5.1 MB, `DS434` 44.9 -> 4.5 MB, `DS523` 39.9 -> 6.6 MB, `DS433` 38.6 -> 3.8 MB, `DS406..429` 27.3 -> 4.1 MB each, `DS562` 23.0 -> 2.6 MB).
- Almost all of the remaining size is the `3,300–5,000` `IF` trigger blocks per creature: e.g. `DS406.baf` has 3,490 blocks with all combinations of `Range(Player1,57)`, `GlobalGT("DSRG407_57","MYAREA",0)`, `GlobalGT("DSRG552_57",...)`, `DSRG428_57`, `DSRG429_57`, `DSRG426_57`, `DSRG427_57`, `DSRG523_33`.

## Approach
In `tools/translate/bafbuild.py`, detect sequential `IF` statements whose condition does not depend on variables modified by earlier siblings (or cut at a step-variable stage between independent `IF`s) so `N` sequential `IF`s emit `O(N)` blocks instead of `2^N`.

## Done when
(Narrowed by the user, 2026-12-10.) The run-of-plain-IFs pattern no longer multiplies paths: DS406..429 and DS523 are each under 2 MB, and both DS1 and DS2 suites pass. The rest of the 2 MB goal (the other 15 scripts) belongs to [ds2-bcs-size-remaining](/tasks/ds2-bcs-size-remaining.md).
The code is already on main (716bc761); the next session only re-runs both gates and marks this task done.

## Notes (agent, 2026-12-08; analysis only, returned to open)
- Main today: `DS438.BCS` 10.1 MB, `D2RG3E.BCS` 8.5 MB (an area script, not in this task's list), `DS523` 6.6, `DS467` 5.1, `D2RG3D` 4.8, `DS434` 4.5, `DS406/407/426..429` 4.1 each, `DS433` 3.8, `D2RG32` 3.7, `DS562` 2.6. `DS406.baf` has 3,535 blocks; its GPL 123 attack handler alone is 54 resume units ("branch budget" cuts, `MAX_PATHS` 32 per unit). Each path is one combination of the `Range(Player1,57)` / `GlobalGT("DSRG<oid>_57","MYAREA",0)` arms, with the actions factored into `IX0` bitmask atoms (`instances.py`).
- Why a straight `Continue()` side block per `IF cond THEN body` is not a drop-in change in `InitBuilder.run`:
  1. Paths are assumed mutually exclusive: `blocks_baf` splits an over-wide merged OR back into one block per path; the units' resume resets (`finish(reset=True)`, `shared_resets`); `instances.py`'s per-path `IX0` masks.
  2. GemRB evaluates the triggers of every `Continue()` block in a pass before the queued actions run. So a side block placed before the path's own block runs the IF body ahead of the path's earlier actions (GPL order is prefix, then body), and its condition sees the state before the prefix ran.
  3. The body must be straight-line: no SET of a statically tracked variable that a later condition folds, no ELSE/JUMP before the false target, nothing that ends the handler.
- A workable shape: at such an IF, end the current path with its prefix in a `Continue()` block (guard = path), emit the body as `path & cond` + `Continue()`, then carry on under `path` with no actions. Every later consumer (merge, resets, `IX0` atoms, `ArmSets`) must then accept non-exclusive `Continue()` paths. Check it with `tools/roundtrip.py --ds2` and the full DS1/DS2 suites; DS1 must stay byte-identical or be explained.

## Result (2026-12-10)
- `tools/translate/bafbuild.py` (716bc761): runs of plain IFs (straight-line bodies that leave the static env unchanged) become `Continue()` side blocks instead of 2^N paths; Continue blocks go first, unmerged, with no head/tail/ArmSets; travel regions are excluded. Write-up: `.okf/translation/translator-internals.md`, "Side blocks for runs of plain IFs".
- Sizes: DS406..429 4.1 MB -> ~45 KB each, DS523 6.6 MB -> 68 KB; DS2 BAF total 70.0 -> 53.4 MB. DS1: 6 area BAFs change, all smaller (D1RG28 318 -> 33 KB).
- Suites on 09a31c27: DS1 `--all` 169/170 (only `chargen_rules`, which fails on main's baseline too; `bout_pacing`, `pickup_pile` flaky in parallel, passed on rerun); DS2 `--all --ds2` 33/33 (`ds2_tapestry` flaky, passed on rerun).
- The "no DS2 BCS over 2 MB" part of Done-when is moved to the follow-up [ds2-bcs-size-remaining](/tasks/ds2-bcs-size-remaining.md) (proposed): 13 DS2 BCS are still over 2 MB from other patterns (DS438 GPL 246 clone loop/budget cuts, D2RG3E/3D/32 area scripts, DS562, DS73/156/194x).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The "Done when" requires no DS2 BCS over 2 MB, but this branch's own build still has 15 over that size (DS438 10.1 MB, D2RG3E 8.5 MB, DS467 5.1 MB, DS434 4.5 MB, D2RG3D 4.8 MB, DS433 3.8 MB, D2RG32 3.7 MB, DS562 2.6 MB, DS73/DS156/DS1941..1944 2.57 MB each, D2RG33 2.26 MB). Filing ds2-bcs-size-remaining with the same "Done when" does not count as new scope. The author must either get those scripts under 2 MB in this task, or have the user agree to narrow this task's "Done when" (for example to the DS406..429/DS523 run-of-plain-IFs pattern) before marking it done. The author must also record the TODO-site delta for this bafbuild.py change as tasks/todo-burndown-metric.md asks, and explain it if it is negative.

- check-done-when: fail - Running `find build/ds2 -iname '*.bcs' -size +2048k` on this worktree's DS2 build (stamp commit 3e57cc42) finds 15 BCS over 2 MB, including DS438.BCS at 10135580 bytes, D2RG3E.BCS at 8488343 and DS467.BCS at 5138620, so "No DS2 BCS exceeds 2 MB" is not met (DS406.BCS did shrink to 44990 bytes and DS523.BCS to 67579).
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` prints nothing, so the branch adds or changes no scenario.
- check-loosened: pass - `git diff main...HEAD --stat -- tests/` is empty, so no expect, wait or timeout was loosened or removed.
- check-todo-delta: fail - This is a translator change to tools/translate/bafbuild.py, and `grep -i todo` on the task file finds no recorded TODO-site delta in the form tasks/todo-burndown-metric.md asks for.
- check-followups: fail - The new .okf/tasks/ds2-bcs-size-remaining.md has the same "Done when" as this task ("No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass") and calls it "that task's 'done when', not met by it alone", so it moves part of this task's own Done-when to a follow-up instead of adding new scope.

### Response to verifier fail 1 (agent, 2026-12-10)
- **TODO-site delta** (`tools/todo_summary.py`, main's build at fe1b26bb vs this branch's at 3e57cc42; no `tools/translate/` commit between fe1b26bb and the merged main 6ab075eb): DS1 1,568 -> 1,568 (0); DS2 4,403 -> 4,401 (-2 sites, -8 lines). The 8 removed lines are `GPL123@0x00df CALL_LOCAL(279) -- call depth limit` in DS406/407/426..429/523 and `GPL123@0x0208 CALL_LOCAL(168)` in DS523: with the side blocks the handler no longer runs out of path budget before those calls, so they now translate. Fewer gaps, no new ones.
- **Done-when not met:** 15 DS2 BCS are still over 2 MB (DS438 10.1 MB, D2RG3E 8.5, DS467 5.1, D2RG3D 4.8, DS434 4.5, DS433 3.8, D2RG32 3.7, DS562 2.6, DS73/DS156/DS1941..1944 2.57 each, D2RG33 2.26). They come from other patterns than runs of plain IFs (GPL 246 clone loop with branch-budget cuts, area scripts, ELSE/JUMP-bearing IFs), not from this change.

## Open question for the user (answered 2026-12-10: yes, narrow it)
Narrow this task's "Done when" to "the run-of-plain-IFs pattern no longer multiplies paths (DS406..429 and DS523 under 2 MB), DS1 and DS2 suites pass", and keep the rest of the 2 MB goal in [ds2-bcs-size-remaining](/tasks/ds2-bcs-size-remaining.md)? If yes, set `task_state: open` with that Done-when (the next session only re-runs both gates and marks it done). If no, the remaining 15 scripts stay in this task and it is a much larger L-size job (each is a different pattern).

## Result (re-run of both gates, 2026-12-11, worktree at cf558574)
- Result: done. The narrowed Done-when is met. Fresh DS2 build: DS406 44,990 B, DS407 46,462, DS426 44,528, DS427 43,240, DS428 43,774, DS429 43,240, DS523 66,378 (all well under 2 MB).
- DS2 `harness.py --all --ds2`: pass (exit 0; `ds2_ending_movie` flaky in parallel, passed on rerun).
- DS1 `harness.py --all`: 196/199. `count_creatures_cap`, `lever_guards` and `set_door` fail on reruns too, but main's own baseline at 68761bbf fails the same three. That regression is already filed as `baseline-regression-2026-12-11-1` (open, priority 1). It is not caused by this task's code: 716bc761 was part of main's 91b62d42 baseline, which passed 197/197. The suspects are the later bafbuild commits from ds2-bcs-size-remaining (c1734837, 6d0b049b, 8a81d619, d9eaac6b).
- Build note: two `build_ds2.py ab` runs died silently (bash exit 127, no traceback) partway through Stage A while main's rebuild and other workers' DS2 builds ran at the same time. A third run passed. Do not run two `harness.py --all` suites at once in one worktree: they share `build/harness/slot*` and both crash (PermissionError / FileNotFoundError).
