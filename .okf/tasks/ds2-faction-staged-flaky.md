---
type: task
title: 'ds2_faction_staged fails intermittently in full DS2 suite runs (attack handler does not create DS224)'
description: 'In a full DS2 suite at -j16 (2026-12-07, ds2-d2rg44-load-hang run 3) ds2_faction_staged failed 2/9: the UNTIL Exists("DS224") after Attack("DS280") timed out, then "dialog did not start". It passed in the two runs before and passes alone. Find why the GPL 97 attack handler sometimes does not fire and make the scenario reliable.'
status: draft
task_state: done
priority: 2
size: S
parent: ds2-d2rg44-load-hang
depends_on: []
touches: [tests/scenarios/ds2_faction_staged.json]
tags: [testing, ds2, suite-fix, flaky]
verify: [ds2_faction_staged]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T13:45:00Z
---

# ds2_faction_staged: intermittent failure in full suite runs

## Goal
`ds2_faction_staged` passes every full DS2 suite run, at any `-j` up to the slot cap.

## Evidence
- 2026-12-07, ds2-d2rg44-load-hang worktree (main 0f1e49db merged), `harness.py --ds2 --all -j 16 --retry 0`, three
  runs: PASS 19 s, PASS, then FAIL in run 3 (82 s, expects 2/9, end "steps done", rng_seed 1258327828). Report:
  both "registered GPL 97's attack trigger on object 280" and "object 280 is there" passed; after
  `do Attack("DS280")` the `UNTIL Exists("DS224")` timed out, step 8 "dialog did not start", step 9 "not in a known
  dialog state", and every later expect failed. Run folder (gone with the worktree):
  `build/harness/runs/20261207-133547-ds2_faction_staged`.
- Seen before: [ds2-dscombat](/tasks/ds2-dscombat.md) notes it failing in a full run and passing alone (4 of 4).
- 16 GemRB instances were running, all DS2.

## Approach
1. Rerun it alone and at -j16 several times to get the failure rate; compare a failing and a passing `run.log`
   around the `Attack("DS280")` (did the attack reach DS280 at all? party position, path, combat start).
2. Fix the scenario (e.g. wait for the attack to land before the until) or the translation if the handler can miss.

## Done when
`ds2_faction_staged` passes 5 of 5 full DS2 suite runs at -j16 with `--retry 0`.

## Result
Done 2026-12-07. The cause was GemRB dropping the Attack short of weapon range, not the handler. Main's archive
held 4 failing runs (2026-12-06 08:38, 09:49, 10:26, 19:10), each with "Ar'Anda re-pathing ignoring actors",
"Abandoning because I'm close to the goal" and "Path was just abandoned" in `run.log`. None of the 33 passing runs
had them. An actor on the last step makes `Movable::DoStep` abandon the path, and `MoveNearerTo` then releases the
Attack (gemrb-facts "`Attack` / can GemRB drop an attack"; pitfall filed). The scenario now follows the `do` with a
`py` `"retry"` step that clicks attack again while DS224 is missing and Player1's action list is empty, as a player
would. Evidence:
- Unchanged scenario: 6/6 full DS2 suites at -j16 `--retry 0` passed (attack to DS224 in 0.9-1.8 s), so the flake
  is rare.
- With the fix: 5/5 full DS2 suites at -j16 `--retry 0`, 28/28 each.
- The re-click branch: a one-off copy without the first `Attack` (Player1 idle, the state GemRB's release leaves)
  passed 9/9, with one "attack clicked again" in `run.log`.
- DS2 gate: 13/13.

