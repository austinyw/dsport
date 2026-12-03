---
type: task
title: 'party_member_vanishes times out under load'
description: 'party_member_vanishes (party 3) hit its 121 s timeout twice in one --all run (first run and its rerun) while other sessions built and ran games; alone it passes in 40 s.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/party_member_vanishes.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:40:00Z
---

# party_member_vanishes times out under load

## Goal
**Result:** done 2026-12-03: the out-of-pen position probe could never run under the stage-2 announcer dialog (dropped; GN003 = 2 is the check) and the wall-clock waits were lengthened; 3 `--all` runs in a row pass it.
`party_member_vanishes` should pass under `--all -j4` while other worktrees run games. On 2026-12-03 (scenarios-on-pregens, third `--all`) it failed twice: `UNTIL timeout: Global("GN003","GLOBAL",2)` (stage 1 never saw the whole party out of the pen), then every `DSPP<n>` `until` timed out, end `timeout` at 121 s. The same build passed it in the previous `--all` and alone (40 s).

## Context
- [party-member-vanishes-flaky](/tasks/party-member-vanishes-flaky.md) (done): the earlier fix for stale `DSPP` positions.
- [Scenario format](/testing/scenario-format.md), the `-j4` load notes.

- Seen again 2026-12-03 (pause-menu-save-quit worktree): --all first run and rerun failed at step 39 (`still in the pen`, all positions (0, 0)) at 121 s; alone it passed in 41 s.

## Approach
- Read the failing run's events and shots (path in the `--all` summary under `build/harness/runs/`): is a member stuck in the pen (pathing with four members), or is the walk just slower than the scenario's timeouts?
- Lengthen the walk's `until`/`timeout`, or move the stuck member by hand, depending on which.

## Done when
Three `--all` runs in a row pass it under load.

## Result (2026-12-03)
The failing run was gone with its worktree, so I reproduced it with a fresh build: `--all` failed it in parallel and again alone. Two causes:
- **Out-of-pen `DSPP` probe never ran.** Once the whole party leaves the pen (GN003 = 2), D1RG2A starts stage 2's announcer dialog ("Citizens of Draj! ..."). `GemRB.ExecuteString` only queues `SaveObjectLocation` in front of the actor's queue, so it waits for the current `MoveToPoint` to end, and nothing in the queue runs during the dialog. Every `DSPP` `until` then timed out (positions read back as 0,0). When the scenario passed, the probe had only won that race by timing. I dropped that block: GN003 = 2 is the game's own `Exists([PC][0.0.2976.960])` "nobody in the pen" test, and the harness text parser drops object rectangles, so a direct trigger can't do better. The in-pen `DSPP` check (each member walks) runs before any dialog and stays.
- **Wall-clock timeouts were too short for a slowed game.** Raised the scenario `timeout` 120 → 180 s, the `DSPP` untils 20 → 30 s, the bout until 5 → 15 s and the GN003 until 15 → 45 s, and added an `until OpenState("DR2059",TRUE)` before the fixed 3 s wait. Dropping the wait entirely (moving as soon as `OpenState` held) left a member in the pen, so the wait stays.
Pitfall added to [Scenario format](/testing/scenario-format.md). Follow-up: [pc-stances-load-timeout](/tasks/pc-stances-load-timeout.md) (flaky in both parallel runs).
