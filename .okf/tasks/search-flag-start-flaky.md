---
type: task
title: 'search_flag flaky under -j3: start point not free'
description: 'In harness --all -j3, search_flag sometimes fails at once with "start.pos [1440, 420] is not a free walkable point: the engine placed Player1 at [1384, 378]", then passes on its rerun.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tests/scenarios]
verify: [search_flag]
tags: [harness, scenarios, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# search_flag flaky under -j3: start point not free

## Goal
search_flag passes in a parallel `harness.py --all -j3` run without needing a rerun.

**Result (2026-12-06):** start.pos was never free; a setup greeting had been skipping the check. Now starts at [1384, 378] with the greeting held from pre_globals (see Result).

## Context
- Seen 2026-12-02 by [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md) (GemRB 0.9.5 plus the cursor backport, which does not touch placement): 106/106 passed, search_flag only on its rerun. Report: `FAIL step -1 start.pos [1440, 420] is not a free walkable point: the engine placed Player1 at [1384, 378]`, after 4 s.
- It is the same scenario and start point every time, so something else is probably on that spot at load in some runs (an actor's spawn position or a moving creature), or the walkability check depends on timing. Compare with [party-member-vanishes-flaky](/tasks/party-member-vanishes-flaky.md).

## Approach
Find what occupies (1440, 420) when it fails (run it repeatedly under load and save the actor positions), then move the start point or make the start check tolerate the engine's nearby placement.

## Result (2026-12-06)
Not load, and nothing occupied the spot: (1440, 420) in D1RG2B is never a free point, and the start check had been skipped in most runs.
- Cragg's sight greeting (DS31.baf, `ObjectActionListEmpty(Player1)` in its guard) fired in the 1.5 s gap between the jump and the start-position probe. Its dialog held the queued `SaveObjectLocation`, the probe timed out after 3 s, and `Setup` skips the check when it reads nothing (run log: "a dialog opened during the start setup"). Under -j3 load the probe sometimes ran before the greeting, read the real placement and failed.
- Evidence: with the greeting held (`pre_globals` `PL31_2` = 1, a guard variable only the greeting tests; `globals` already sets it back to 0), the old start point failed every run with the same `[1384, 378]`. With `start.pos` moved to `[1384, 378]` it passes, 3/3 expects, with no setup-dialog note.
- Follow-up: [harness-start-probe-silent-skip](/tasks/harness-start-probe-silent-skip.md) (the check skips without a word when its probe times out, so other scenarios may hide a bad start point the same way).

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: search-flag-start-flaky: merge refused (nothing merged), the suite gate (finish-suite-gate): task search-flag-start-flaky has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `harness.py --all -j3 --retry 0` three times with search_flag and five other scenarios; all three passed 6/6 with no rerun, and in a single run the `ready` event shows the probe read `"at": [1384, 378]`, so the start check really ran.
- check-scenarios: pass - Only search_flag's `start.pos` and `pre_globals` changed; its steps still trigger Cragg's sight greeting the way the game does, and its 3/3 expects check his dialog text, not values the scenario set (PL31_2 is held from `pre_globals` and cleared by `globals`, and no expect reads it).
- check-loosened: pass - `git diff main...HEAD -- tests/` only moves the start point and adds `PL31_2: 1` to `pre_globals`; no expect, wait or timeout changed.
- check-todo-delta: n/a - This is a scenario/harness task, not a translator task.
- check-followups: pass - harness-start-probe-silent-skip is new scope (it reports or fixes the silent probe skip in DSHarness for all scenarios), and it is not part of this task's goal of making search_flag pass under -j3.

Fix (2026-12-06): added `verify: [search_flag]`; the receipt from 886a471a (143/143 passed, -j4) still matches, since only this task file changed after it.
