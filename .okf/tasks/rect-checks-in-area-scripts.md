---
type: task
title: 'Party position checks are always true in area and region scripts'
description: 'GemRB ignores an object rectangle (Player1[l.t.r.b], [PC][rect], LastTrigger[rect]) when the script runs on a non-actor, so every translated GETXY/box test in an area or region script, and every such scenario expect (evaluated on the area), passes whatever the position. Translate them to a check that works there.'
status: draft
task_state: proposed
parent: ds-exit-walk-in-build
priority: 2
size: M
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tests/scenarios]
tags: [ds1, ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T00:00:00Z
---

# Party position checks are always true in area and region scripts

**Opened (agent, 2026-12-18):** found in [ds-exit-walk-in-build](/tasks/ds-exit-walk-in-build.md). In GemRB 0.9.5 the object rectangle is tested in `Matching.cpp` (`MatchActor`, and the visibility check at line ~129), but that check returns `true` before it when `Sender->Type != ST_ACTOR`. The live runner shows it: in D1RG26 with the party at (4896, 3800), `Exists(Player1[0.0.10.10])` and `Exists([PC][0.0.10.10])` evaluated on the area both return 1.

**Why:** [Party position checks](/translation/party-position-checks.md) turns DS's GETXY cell tests into `Exists(<obj>[l.t.r.b])`. In area scripts (`<AREA>.baf`) and region scripts (`<AREA><nn>.baf`) those tests are always true, so a path that depends on where the party stands always takes the "inside" branch. Example: D1RG26's hole handler (GPL 60@0x09bb) chooses dialog S0601469 or S0602B55 with `Exists(LastTrigger[2352.0.6048.4704])`, and the second block can never run. Main's Stage A has such rectangles in 80 DS1 and 113 DS2 BAF files (some are actor scripts `DS<oid>`, where they do work). Four scenarios use rectangles in `expect` (evaluated on the area), so those position expects check nothing, for example `yes_no_exit`'s landing spot.

**Possible approach (not tried):** in a region script, `IsOverMe(O)` tests the region's own polygon (used by the walk-in arm in `bafbuild.WALK_IN_ARM`). For any rectangle, run the test on an actor: `ActionOverride`-free options include a trigger on a host actor, or the harness's `SaveObjectLocation` + read the point (scenarios: `click_far_object`, `exit_walk_in`). Another option is a small GemRB-side check, but upstream changes only when needed ([upstream scope](/reference/gemrb-upstream-mrs.md)). First, count the blocks whose outcome changes.

## Done when
Translated position tests in area and region scripts give the right answer for a party inside and outside the box (a scenario for each), and the scenario expects that use rectangles check the position for real.
