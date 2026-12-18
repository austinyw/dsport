---
type: task
title: 'workers.py: merge main before the finish-refusal gate retry'
description: 'When finish refuses a stale receipt because main moved during a long gate, handle_finish_refusal reruns harness.py --gate on the same unmerged worktree HEAD, so the retry passes and finish refuses again. Merge main (and rebuild what it makes stale) before the retry.'
status: draft
task_state: proposed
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
