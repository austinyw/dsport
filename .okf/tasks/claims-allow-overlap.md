---
type: task
title: 'Claims: let tasks share files, merge main before the final gate'
description: 'Overlapping touches no longer block a claim (a warning instead), except for generated files and needs-quiet tasks; a session merges main into its worktree before the final gate so the gate runs once on merged code instead of finish refusing and the worker re-gating.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/okf_tasks.py, tools/workers.py, AGENTS.md, CLAUDE.md, .okf/project/task-workflow.md, .okf/tasks/claim-conflict-metrics.md]
tags: [workflow, automation]
verify_none: Workflow tooling; proof is session.py --selftest and workers.py --selftest lines for each rule, plus the claim-conflict-metrics numbers over the next worker day.
---

# Claims: let tasks share files, merge main before the final gate

**Result (2026-12-18):** a shared `touches` path no longer refuses a claim: `start` claims and prints `SHARED <path> with <slug>`; the picker sorts free tasks by (priority, shares a file), so a non-sharing task goes first within a priority. Still refused: `session.EXCLUSIVE` (the four `.ids` files `tools/gen_ids.py` regenerates whole) and any shared path when either task is `needs-quiet` (`session.blocking`); suspended claims wait only on those too. `session.py gate` merges main into the branch first (`merge_main_for_gate`, reusing `reconcile`: tracked changes must be committed, an `index.md`-only conflict takes main's copy, any other conflict is aborted with `RECONCILE FIRST`, exit 3; `--no-merge` skips it); workers.py's `gate --missing` runs the worktree's own session.py, so it merges too with no workers.py change (workers need no restart). Docs: AGENTS.md (SHARED line, finish step), task-workflow (`touches` field, Claims, new "Gate merges main first"). CLAUDE.md has nothing on claims: unchanged.
Evidence: `session.py --selftest` exit 0, 94 ok, incl. 8 `overlap:` checks (shared claim with SHARED line, exclusive refusal naming only the blocking path, picker order at equal and unequal priority, needs-quiet holder and claimant, no-free listing) and 4 `gate merge:` checks on a throwaway repo (nothing to merge, uncommitted refusal, a clean merge of other lines of the same file, a conflict aborted with RECONCILE FIRST and exit 3); the 17 `suspend:` checks pass with `a.txt` patched exclusive. `workers.py --selftest` ok. Live dry run on main's claims: `start --dry-run --task stage-b-no-pool-slot` went from `touches files held by: ds1-intro-playback (tools/build_game.py)` to `WOULD CLAIM stage-b-no-pool-slot` + `SHARED tools/build_game.py with ds1-intro-playback`.
Not yet seen: a real overlapping pair finishing through merge + one gate each (stage-b-no-pool-slot and ds1-intro-playback will be the first); [claim-conflict-metrics](/tasks/claim-conflict-metrics.md) checks it.

**Opened (user, 2026-12-18):** most changes to one file touch different lines, so merge conflicts should be easy; the claim rule (`session.py start` refuses a task whose `touches` overlap a held task) costs more waiting than the conflicts it prevents. Example that day: `stage-b-no-pool-slot` (P2) refused with `touches files held by: ds1-intro-playback (tools/build_game.py)` for the length of another task.

## Why the rule exists (keep what still holds)
- The cost of a conflict is not the text but the re-verification: a merge that changes a build input invalidates the gate receipt (`tools/receipt.py`), so the worker rebuilds Stage A (18-39 min) and re-gates. Example: `ds2-item-clone-potion-delivery` (2026-12-17) was refused with `REFUSED conflict tools/build_game.py`, resolved by "keeping both changes", and cost another 58.4 min / $0.63.
- A clean textual merge can still break: the re-gate catches that, so it stays.
- File claims do not prevent conflicts anyway: `work/worker-logs/summary.log` has 58 lines mentioning a conflict with claims in place, because `touches` are guesses.

## Do
1. **Overlap warns, does not block** (`session.py start`, `--task`, the picker, `okf_tasks.py --ready/--plan`): print `SHARED <path> with <slug>` and claim. The picker still prefers a task with no overlap when one is equally ready (same priority), so workers spread out when they can.
2. **Exclusive paths stay exclusive:** generated or regenerated files (e.g. `gemrb/override/action.ids`, `.okf/tasks/index.md` is already handled by finish; list them in one constant with the reason) and `needs-quiet` tasks keep blocking.
3. **Merge main before the final gate:** `session.py gate` (and the worker prompt / AGENTS.md finish step) first runs `git merge main` in the worktree; on a conflict it stops with `RECONCILE FIRST` (as suspended-claim resumes do) so the session resolves, then gates once on merged code. `finish` keeps its conflict refusal for a main that moved after the gate.
4. Update AGENTS.md, CLAUDE.md, task-workflow (Claims, Finish) and the `touches` field description (it now steers picking and warns; it no longer locks, except the exclusive list).
5. Self-tests in `session.py --selftest` / `workers.py --selftest`: overlap claims with a `SHARED` line; an exclusive path still refuses; the picker prefers a non-overlapping task at equal priority; gate merges main first and stops on a conflict.

## Done when
The self-tests pass; a real overlapping pair (two tasks touching `tools/build_game.py`) is claimed at once by two sessions and both finish through merge + one gate each. Before/after numbers come from [claim-conflict-metrics](/tasks/claim-conflict-metrics.md).
