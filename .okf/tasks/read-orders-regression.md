---
type: task
title: 'read_orders fails since the 2026-11-27 merges'
description: 'read_orders passed 4/4 before main merged build-size, continue-button-label and freed-prisoner-talk-delay, and 2 of 9 after (also run alone): Mow opens on the "Oh joy" page although the scenario sets OR25 = 11.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/read_orders.json, tools/harness.py]
tags: [regression, harness, orders]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:40:00Z
---

# read_orders fails since the 2026-11-27 merges

## Goal
`read_orders` passes reliably again (`harness.py --all read_orders read_orders read_orders read_orders read_orders read_orders -j3 --retry 0`: 6/6), with the cause found and fixed, not just worked around.

Result (2026-11-27): cause was a setup race, not a translation bug. The D1RG27 init arms Mow's greeting (TL25 = 2), which fired before `start.globals` cleared TL25 and set OR25. The fix is `"pre_globals": {"OR25": 11}` (the greeting needs `!OR25 = 11`); 6/6 at `-j3 --retry 0`, full suite 41/41. Also, `harness.py` `archive()` gave same-second runs one shared run dir (mixed logs); each run now gets its own (`-2`, `-3`). The merge bisect in Approach step 1 was skipped once the log showed the race.

## Context
- Evidence (parallel-scenario-runs, 2026-11-27): 4/4 PASS on that branch before merging main; after merging main (build-size, continue-button-label, freed-prisoner-talk-delay) 2 of 9 PASS, also when run alone. Runs are in `build/harness/runs/` of whichever checkout reproduces it.
- What goes wrong: the engine opens Mow's dialog G0500010 on root s0 ("Oh joy! Saviors...", needs `!Global("OR25","GLOBAL",11)`), although the scenario sets OR25 = 11 in `start.globals`. A moment later the harness evaluates the roots itself, sees OR25 = 11 and takes s1 ("There is nothing I can tell you here"), so every later choice lands on the wrong page (every choice shows "trace var mismatch!"; the engine's `DTG0500010` went 1, 2005, 45001). So OR25 is not 11 at the moment the dialog starts, then becomes 11.
- OR25 writers: `DS25.baf` (lines ~118 and ~842 set 11, ~859 sets 13 when `TN25=2`, `ActionListEmpty`, `!OR25=11`, `PN25_2=0`), `G0500010.d` (sets 1), and the D1RG27xx region scripts read it.
- Suspect (unconfirmed): build-size's TIS tile dedup (`tools/ie/formats.py` `tis_tiles`, `tools/plain/areasrc.py`) changes how fast D1RG27 loads, so DS25's script rounds now run around DSHarness `Setup` (which sets `start.globals` after the area loads) and change OR25 back before the talk. The other two merges touch the TLK button labels and the Clone of a transformed Myself, which look unrelated.
- Related: [Harness dialog model drifts from the engine](/tasks/harness-dialog-drift.md) (the harness guessing the engine's state turns a wrong root into cascading failures).

## Approach
1. Confirm which merge did it: build main at the commit before each of the three merges and run read_orders 6 times (`--all -j3 --retry 0`).
2. Watch OR25 over the run (`watch` already lists it; add an `expect` on OR25 right before the `talk`) to see who changes it and when (run.log `Setting variable("globalglobalor25", ...)`).
3. Fix at the cause: if it's a setup race, set OR25 through `pre_globals` or wait for the area scripts to settle before the talk; if a translated script really resets the order, fix the translation.

## Done when
6/6 PASS in a `--retry 0` batch, and the full suite still passes.

## Depends on
- Nothing.
