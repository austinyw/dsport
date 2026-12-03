---
type: task
title: 'party_member_vanishes times out under load'
description: 'party_member_vanishes (party 3) hit its 121 s timeout twice in one --all run (first run and its rerun) while other sessions built and ran games; alone it passes in 40 s.'
status: draft
task_state: open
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
