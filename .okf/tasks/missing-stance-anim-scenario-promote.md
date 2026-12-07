---
type: task
title: 'Move missing_stance_anim into the suite once GemRB ships the fix'
description: 'tests/scenarios/upstream/missing_stance_anim.json crashes the shipped GemRB 0.9.5; when the PlaySequenceCore fix is merged upstream and in the GemRB the port targets, move it to tests/scenarios/ so --all runs it.'
status: draft
task_state: done
priority: 9
size: S
depends_on: [/tasks/ship-merged-upstream-fixes.md]
touches: [tests/scenarios/upstream/missing_stance_anim.json, tests/scenarios/missing_stance_anim.json]
verify: [missing_stance_anim]
tags: [animation, gemrb, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T02:40:00Z
---

# Move missing_stance_anim into the suite once GemRB ships the fix

## Goal
`harness.py --all` covers "a missing stance BAM does not crash GemRB".

## Context
- [gemrb-crash-missing-animation](/tasks/gemrb-crash-missing-animation.md): the fix is on `pr-playsequence-missing-anim`, waiting for the user's push and the upstream merge. Until the port's target GemRB (`ship-install`, 0.9.5 today) has it, the scenario crashes there, so it lives in `tests/scenarios/upstream/` ([Scenario format](/testing/scenario-format.md)).
- Only take this once the upstream PR is merged and the port targets a GemRB release (or build) that contains it; otherwise leave it open.

## Done when
`git mv tests/scenarios/upstream/missing_stance_anim.json tests/scenarios/`, and `harness.py --all` passes on the target GemRB.

Note (2026-12-05): #2614 is merged into GemRB master (`5022329cc`); still waits for a GemRB release the port ships.

**Reopened (user, 2026-12-05):** no longer waits for a GemRB release. Players will run a release new enough to have the fix (the port may require it), so drop the workaround once [ship-merged-upstream-fixes](/tasks/ship-merged-upstream-fixes.md) has put the fix on `ship-install`, and validate there.

## Result (2026-12-06)
Moved `tests/scenarios/upstream/missing_stance_anim.json` to `tests/scenarios/missing_stance_anim.json` (with `covers_existing` for #2614 on `ship-install`), updated [Scenario format](/testing/scenario-format.md), and passed `harness.py --all` (139/139 in 707s, including `missing_stance_anim` in 14s).
