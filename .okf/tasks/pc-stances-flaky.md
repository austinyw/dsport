---
type: task
title: 'pc_stances times out waiting for the arena under a full -j4 run'
description: 'In a full harness.py --all run pc_stances failed twice (also its one-at-a-time rerun) on UNTIL Global("DS_AREA","GLOBAL",1026); run alone right after, it passed.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/pc_stances.json]
tags: [testing, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# pc_stances times out waiting for the arena under a full -j4 run

## Goal
`pc_stances` passes reliably in `harness.py --all`, or the cause of its timeout is known and fixed.

Result (2026-12-03): fixed. When Celgor's bout ended before the leave step (under load), the arena script opened 'Step forward', whose dialog freezes queued actions, so Player1's LeaveAreaLUA never ran. The scenario now turns the arena script off (`ChangeAIScript("",7)` as the area) and kills the foes right after the announcer. It passed in three full `harness.py --all` runs in a row (115/115, 114/115, 115/115; the only failure was `party_member_vanishes`, covered by party-member-vanishes-load-timeout). Pitfall written into [Scenario format](/testing/scenario-format.md).

## Context
- Seen in [master-save-load-crash](/tasks/master-save-load-crash.md) (2026-12-03, `ship-install`, worktree build at main ef925d3 plus harness-only changes): `FAIL pc_stances 39s ... UNTIL timeout: Global("DS_AREA","GLOBAL",1026)`, and the rerun failed the same way; `harness.py pc_stances` alone a minute later passed. Other worker sessions may have been running games at the same time.
- The scenario was added by [missing-animation-chmb1](/tasks/missing-animation-chmb1.md); it moves Player1 to the arena (`DS_AREA` 1026), then to D1RG1A.
- Read the failed run's report (`build/harness/runs/<stamp>-pc_stances/`), not the raw log; compare with a passing run.

## Done when
`harness.py --all` passes `pc_stances` in three full runs in a row, or the timeout's cause is fixed.

## Depends on
- None
