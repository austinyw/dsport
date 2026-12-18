---
type: task
title: 'Claims: let tasks share files, merge main before the final gate'
description: 'Overlapping touches no longer block a claim (a warning instead), except for generated files and needs-quiet tasks; a session merges main into its worktree before the final gate so the gate runs once on merged code instead of finish refusing and the worker re-gating.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/okf_tasks.py, tools/workers.py, AGENTS.md, CLAUDE.md, .okf/project/task-workflow.md]
tags: [workflow, automation]
verify_none: Workflow tooling; proof is session.py --selftest and workers.py --selftest lines for each rule, plus the claim-conflict-metrics numbers over the next worker day.
---

# Claims: let tasks share files, merge main before the final gate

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
