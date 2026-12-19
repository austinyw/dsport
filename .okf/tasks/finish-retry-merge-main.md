---
type: task
title: 'workers.py: merge main before the finish-refusal gate retry'
description: 'When finish refuses a stale receipt because main moved during a long gate, handle_finish_refusal reruns harness.py --gate on the same unmerged worktree HEAD, so the retry passes and finish refuses again. Merge main (and rebuild what it makes stale) before the retry.'
status: draft
task_state: done
parent: worktree-partial-stage-a
priority: 3
size: S
depends_on: []
touches: [tools/workers.py]
tags: [workflow, gate]
verify_none: Worker tooling; proof is a workers.py --selftest case for the merge-before-retry path.
---

# workers.py: merge main before the finish-refusal gate retry

## Why
worktree-partial-stage-a, Finish refusal 2 (2026-12-18): its gate ran 127 min (`w5-20261218-101305-gate.log`, DS2 Stage A 6,152.9 s with 1,800.5 s pool wait) and passed ds1 and ds2 at 12:20:19. Main merged dialog-portrait-switch at 12:01:37, inside that window, so finish at 12:22 called both receipts stale. `handle_finish_refusal` (tools/workers.py, `receipt-stale` branch) then ran `_default_run_gate` in the worktree, which gates the worktree's HEAD as it is. That HEAD still lacked main's new commits, so the retry could not produce the receipt finish wanted, and the task went back to the board after a 2-hour gate.

## Approach (suggested)
In the `receipt-stale` branch, `git merge main` in the worktree first (a conflict: give up as today, with a RECONCILE line), commit, then let `_default_run_gate` rebuild what is stale and gate. Add a selftest case with a stubbed git/gate.

## Done when
A stale-receipt refusal caused by main moving during the gate merges main into the worktree before the retry gate, shown by a `workers.py --selftest` case; a merge conflict still ends as a refusal.

## Result
Done 2026-12-18. `handle_finish_refusal` (tools/workers.py) now calls a new `_default_merge_main(wt)` (injectable as `merge_main=`) when the refusal includes `receipt-stale`: it merges main into the worktree branch (`git merge --no-edit main`, signed via the user's git config; a no-op when main is already an ancestor), then `_default_run_gate` rebuilds what the merge made stale and gates. Uncommitted tracked changes or a conflict (aborted, worktree left as it was) skip the gate and finish and record a FINISH-REFUSED whose summary starts `RECONCILE:` and names the conflicting files. A pure `receipt-missing` refusal does not merge. Proof: `workers.py --selftest` ok, with cases 2b (merge runs before both gates and the finish; not on receipt-missing), 2c (a conflict ends as FINISH-REFUSED with RECONCILE, no gate, no finish) and a real-git test of `_default_merge_main` (up to date, clean merge brings main's file in, conflict aborted with HEAD unchanged, dirty tree refused). Players notice nothing: worker tooling only.
