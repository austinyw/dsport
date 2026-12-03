---
type: task
title: 'party_member_vanishes scenario flaky under load'
description: 'The scenario failed in harness --all and on its rerun (party still in the pen at step 31), then passed alone: make its leave-the-pen wait robust.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/party_member_vanishes.json]
tags: [harness, testing, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:35:00Z
sources:
  - id: parent
    resource: /tasks/party-member-vanishes.md
    title: 'Party member vanishes'
---

# party_member_vanishes scenario flaky under load

## Goal
Make `party_member_vanishes` pass reliably while other GemRB instances run.

**Result (2026-12-03):** not a short walk. The failing positions were step 13's stale `DSPP` values: step 31's `SaveObjectLocation` (queued via `ExecuteString`) had not run within its fixed 1 s. Both location saves now zero the globals first and wait with an `until` per member. `harness.py --all` then passed 111/111 three times in a row (-j4, four other sessions active).

## Context
- Seen 2026-12-02 in the harness-manual-mode worktree (its diff touches no scripted path). `harness.py --all` failed it in parallel and again on the one-at-a-time rerun. Other worker sessions were running games at the same time. Step 31 failed with `AssertionError: Player[1, 2, 3, 4] still in the pen (y < 960): [(1440, 562), (1448, 606), (1423, 564), (1411, 605)]`, with expects at 12/12. Run alone right after, it passed (41 s).
- The party had left the start slots (y 312 → ~560) but had not reached y 960 when the check ran. This looks like a fixed wait before the `py` check, which is too short under CPU load.
- Report: `build/harness/runs/20261202-182259-party_member_vanishes` in that worktree. It is deleted on finish.

## Approach
Replace the fixed wait before step 31 with an `until` on the party's position, or lengthen it ([Scenario format](/testing/scenario-format.md)).

## Done when
`harness.py --all` passes it three times in a row while another worktree runs scenarios.

## Depends on
- Nothing.

## Seen again (task init-arm-sets-flaky, 2026-12-02)
Failed once in `harness.py --all` (-j4), passed on the automatic rerun.
