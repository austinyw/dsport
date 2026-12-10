---
type: task
title: 'party_member_vanishes: say which member is still in the pen when GN003 = 2 times out'
description: 'The one -j4 GN003 timeout in party_member_vanishes (45 s, walk normally 8.5 s) left no trace of who stayed in the pen; add a per-member probe that only matters on failure.'
status: draft
task_state: done
verify: [party_member_vanishes, arena_opening]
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

## Work (agent, 2026-12-10)
- `NearLocation` in an `expect` measures the Sender (the area in `EvaluateString`), and the text parser drops object rectangles, so the probe is a compiled area-slot BAF: `tests/baf/penprobe.baf` (`PPEN`, `ChangeAIScript("PPEN",1)` as the area, installed once the gate is open) keeps `DSPEN<n>` = 1 while `Player<n>` is in `[0.0.2976.960]`, the same rectangle D1RG2A's stage 1 tests before GN003 = 2.
- Before the walk, the scenario waits for and expects all four `DSPEN<n>` = 1 (the probe really sees members in the pen, so it cannot pass vacuously).
- After the GN003 until, one expect per member: `OR(2) Global("GN003","GLOBAL",2) Global("DSPEN<n>","GLOBAL",0)`. On a pass GN003 = 2 makes them hold whatever the probe's last tick was (area scripts may stop once the announcer dialog opens); on a timeout they name each member still in the pen, and all four passing then means the stage-1 handler did not run.
- Checks: build + 1 run PASS 17/17 (46 s). Negative variant (a temporary copy with `MoveToPoint([1416,600])` for Player4 after the walk, GN003 timeout 20 s): FAIL with exactly `GN003` until, "stage 1 advanced" and "Player4 left the pen" failing, Players 1-3 ok. 10 paired runs (`harness.py --all -j 2 --retry 0 party_member_vanishes arena_opening`): 10/10 PASS each, party_member_vanishes 44-46 s, no probe expect failed.

**Result (2026-12-10):** done. A GN003 = 2 timeout now reports which member stayed in the pen (`DSPEN<n>` from `tests/baf/penprobe.baf`), or none (= the stage-1 handler did not run); 10 paired runs pass.
