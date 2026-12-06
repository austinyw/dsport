---
type: task
title: 'party_member_vanishes: say which member is still in the pen when GN003 = 2 times out'
description: 'The one -j4 GN003 timeout in party_member_vanishes (45 s, walk normally 8.5 s) left no trace of who stayed in the pen; add a per-member probe that only matters on failure.'
status: draft
task_state: proposed
priority: 6
size: S
parent: arena-stage2-until-flaky
depends_on: []
touches: [tests/scenarios/party_member_vanishes.json]
tags: [harness, flaky, arena]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# party_member_vanishes: per-member stage-2 probe

**Opened (agent, 2026-12-05):** from [arena-stage2-until-flaky](/tasks/arena-stage2-until-flaky.md).

## Context
- In the instance-cap calibration party_member_vanishes timed out once on `UNTIL Global("GN003","GLOBAL",2)` (45 s) at -j4 with the machine idle. Its walk out of the pen takes 8.4-8.6 s (10 runs at -j2, 2026-12-05), so a 45 s timeout means a member stayed in the pen (or the stage-1 handler did not run), not a slow game.
- [arena-stage2-until-flaky](/tasks/arena-stage2-until-flaky.md) could not reproduce it in 20 paired runs; arena_opening's own timeouts were a 12 s budget for an 11 s walk (fixed there).
- The failing run leaves only the `out_of_pen` shot. A `SaveObjectLocation` probe cannot run after GN003 = 2 (the announcer dialog blocks the queue), and GUIScript has no actor position.

## Approach
After the GN003 until, add expects that hold in a passing run but name the member on failure, e.g. per member `NearLocation(PlayerN,1446,1100,<r>)` once the walk has ended (check r against passing runs: the members bunch round the shared goal), or move each member to its own goal so none abandons its path near the others (`Abandoning because I'm close to the goal` shows in passing runs). Run 10 paired runs to check the probes never fail on a pass.

## Done when
A GN003 timeout in party_member_vanishes reports which member was left behind, and 10 paired runs pass.
