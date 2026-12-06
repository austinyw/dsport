---
type: task
title: 'Suite gate: judge a branch that has not merged main by its fork point; explain pilot verify names'
description: 'finish refused branches for failures main fixed after they forked, and for verify: names of pilot/ scenarios no receipt can hold.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/receipt.py, tools/mainbuild.py, tools/session.py, .okf/project/task-workflow.md]
tags: [workflow, testing]
verify_none: workflow tooling; proven by `tools/receipt.py --selftest` (4 new cases on throwaway commits)
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:00:00Z
---

# Suite gate: judge a branch that has not merged main by its fork point; explain pilot verify names

**Opened (user, 2026-12-05):** six worker tasks went to `needs-user` after two verifier rounds that the gate, not the work, failed.

## Context
- The gate compared a branch's receipt with main's *current* baseline. A branch that had not merged main failed `ds2_allegiance` / `ds2_death_give`, which main had fixed since the branch forked, and was told "fix them" every round (ds2-request-codes-real-scenario, ds2-faction-infighting, sprite3d-armour-clears-shield, sprite3d-role-regions).
- `pilot/*` scenarios are outside `harness.py --all`, so a `verify:` naming one is never in a receipt; the message "a scenario of an untouched game, or misspelt?" did not say what to do (sprite3d-role-regions, sprite3d-armour-clears-shield lost a round each).

## Done when
- A failure that failed in main's baseline at the branch's fork point is accepted (noted); any other new failure on a branch behind main's in-scope changes says to `git merge main`, rebuild and rerun; a pilot/repro `verify:` name gets a message pointing at `verify_none: proven by <name> (...)`. Shown by `tools/receipt.py --selftest`.

## Result (agent, 2026-12-05)
- Done: `mainbuild.run_baseline` appends each baseline to `build/baseline-history-<game>.jsonl` (`read_history` adds the current one); `receipt.check(history=...)` accepts failures of the newest history baseline whose `head` is an ancestor of the merge base, and otherwise names main's in-scope changes since the fork with "run `git merge main`"; `out_of_suite` explains pilot/repro verify names. Selftest 25/25 OK. History starts with the next baseline, so branches forked before it still get the merge-main message.
