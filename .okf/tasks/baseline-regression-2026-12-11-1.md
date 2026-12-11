---
type: task
title: 'DS1 baseline regression: count_creatures_cap, lever_guards, set_door now fail on main'
description: 'main''s DS1 baseline lost 3 scenario(s) that passed before; merged since: art-style-spec, monster-defenses-ds2, portrait-column-hides-area-edge, art-upscale-trial, creature-spell-area-score, ds2-bcs-size-remaining, art-upscale-choice, psionics-pk-detonate-break-missile-stop, sprite3d-two-handed-hold, ds1-default-party-psionic-captures, ds1-canyon-edges-upside-down, installer-all-games.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [count_creatures_cap, lever_guards, set_door]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-11T07:29:34Z
---

# DS1 baseline regression on main (2026-12-11)

**Opened (mainbuild, 2026-12-11):** the baseline `harness.py --all` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `count_creatures_cap`, `lever_guards`, `set_door`
- Merged since the previous baseline: art-style-spec, monster-defenses-ds2, portrait-column-hides-area-edge, art-upscale-trial, creature-spell-area-score, ds2-bcs-size-remaining, art-upscale-choice, psionics-pk-detonate-break-missile-stop, sprite3d-two-handed-hold, ds1-default-party-psionic-captures, ds1-canyon-edges-upside-down, installer-all-games
- Previous baseline: 2026-12-11 00:01:16 at main 91b62d428bba0607c75060f2b5d3281b75ddce4b (197/197 passed in 965s (-j4, 11 lib))
- This baseline: 2026-12-11 02:29:34 at main 68761bbf3d55389d1b5d3aa7aa3a9e1eb3a880ac (196/199 passed in 1053s (-j4, 11 lib), reruns 57s)
- Full output: `build/baseline.txt`; result `build/baseline.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (art-style-spec, monster-defenses-ds2, portrait-column-hides-area-edge, art-upscale-trial, creature-spell-area-score, ds2-bcs-size-remaining, art-upscale-choice, psionics-pk-detonate-break-missile-stop, sprite3d-two-handed-hold, ds1-default-party-psionic-captures, ds1-canyon-edges-upside-down, installer-all-games). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_game.py`, and run `tools/harness.py <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Result (2026-12-11)
Not a flake: all three failed alone on a fresh build. Cause: ds2-bcs-size-remaining's bafbuild shared prefixes and
side calls emit `Continue()` blocks, and GemRB runs their instant actions (SetGlobal, `instant.ids`) before testing
the blocks below. D1RG1D11's lever prefix set GF095 = 1, so the close path (`!GF095 == 0`) matched in the same pass
and shut door 2181 again (set_door, lever_guards). D1RG1E's init set GN095 = 26 in the pre-call block before the
side-called GPL 200 blocks, all guarded by `GN095 == 255`, so no gladiators spawned (count_creatures_cap).
Fix: `bafbuild.instant_hits`. A prefix or side call whose instant actions write a variable (or allegiance) that a
trigger of the unit tests is put back inline. After the fix all 3 pass (`harness.py` each: 3/3, 8/8, 7/7). DS1 BAF
7.66 -> 8.23 MB (D1RG1D 471 -> 791 KB). Docs: translator-internals "Instant writes in Continue() blocks", pitfalls.
Todo sites (`todo_summary.py`, Stage A at merge base 309cdff6 with main's bafbuild.py vs HEAD, same worktree):
DS1 1417 -> 1417 (0; lines 3697 -> 3703, note-only sites 217 -> 223: an inlined unit repeats its notes).
DS2 4231 -> 4232 (+1; lines 11757 -> 11754): the one new site is `DS173.baf GPL176@0x0731 GOXY(lnum[1], lnum[0],
gname[6]) -- GOXY with a computed cell/object`, a statement the shared prefix used to carry unreported and that
the inlined unit now lists; nothing that translated before is lost (site-set diff of the two todo folders: 1 added,
0 removed).
Follow-up: side-IF blocks can hold the same kind of instant writes: [bafbuild-side-if-instant-writes](/tasks/bafbuild-side-if-instant-writes.md).

## Needs user (2026-12-11)
The verifier's todo-delta reason is fixed (Result above); the work is complete. Only the suite-gate receipt is missing:
`session.py gate baseline-regression-2026-12-11-1 --build` failed twice on the DS2 Stage A rebuild, first with
`MemoryError` (12.8 GB RAM free while other workers ran builds), then with `OSError: [Errno 28] No space left on
device` writing a BAM (`Get-PSDrive D`: 0.00 GB free; 13 worktrees under `.claude/worktrees/`, some stale such as
`baseline-regression-2026-12-10-1`). Removing this worktree's own failed `work/ds2/src.next` gave 2.8 GB back, too
little for a DS1 + DS2 rebuild while other workers also write. Freeing D: means removing other sessions' worktrees,
which is the user's call.
Open question: free space on D: (and run fewer workers if builds keep hitting MemoryError), then rerun the gate in
this worktree and set `task_state: done` once it prints "finish precheck passed".

Reopened by the user (2026-12-11 09:10): D: has 117 GB free again (merged-PR GemRB builds removed from
`gemrb-build`) and the workers were stopped. The worktree is gone: claim the task again, rebuild, rerun the gate,
and set `task_state: done` once it passes.

Result (2026-12-11, rerun): the fix (`bafbuild.instant_hits`) is already on main (merge 02251b3d); this branch adds no code. Fresh `build_game.py ab` (rc=0) at main cb20b46f, then `harness.py` each: count_creatures_cap PASS 3/3, lever_guards PASS 8/8, set_door PASS 7/7. `session.py gate --build`: no game needs a receipt (no build input, test or run tool changed).

## Done when
- `tools/harness.py --all` on main passes every scenario listed above.

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: The branch changes `tools/translate/bafbuild.py`, so AGENTS.md requires the task's result line to list the before/after `tools/todo_summary.py ds1` site totals (DS2 too if its build uses bafbuild), and that line is missing. The author should run `todo_summary.py ds1` on a Stage A build at the merge base and again at HEAD, record both totals and the delta, and give a reason if the delta is negative (inlining should leave the site count at 0 change). The three scenarios already pass and need no change.

- check-done-when: pass - After a fresh `tools/build_game.py b` (rc=0) on HEAD 7c3b5f50 (which includes main up to 309cdff6), each `tools/harness.py` run passed: `count_creatures_cap: PASS expects 3/3`, `lever_guards: PASS expects 8/8`, `set_door: PASS expects 7/7`.
- check-scenarios: n/a - `git diff main...HEAD --stat` touches nothing under tests/scenarios/, so there are no new or changed scenarios.
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout was loosened or removed.
- check-todo-delta: fail - The branch changes `tools/translate/bafbuild.py` (`instant_hits`), but its result line gives only BAF sizes and no before/after `tools/todo_summary.py ds1` totals; my run shows the worktree at 1417 sites and main's work (Stage A at 5b4fb503) at 1395, a gap from main's later translator merges such as gap-cond-event-cell-dialogs, and the branch's own delta is not recorded.
- check-followups: pass - The only new task, `bafbuild-side-if-instant-writes` (proposed, priority 3), covers side-IF blocks, which the fix does not check and no scenario fails on; that is new scope, not part of this task's "Done when".
