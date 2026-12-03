---
type: task
title: 'Scenario follow_clone fails "232 walked up to the party" under load'
description: 'follow_clone failed 1 of 3 full harness --all -j4 runs on 2026-12-03 (expects 4/7, UNTIL timeout Global("FTNEAR","GLOBAL",1) three times) while other workers loaded the machine.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/follow_clone.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T07:40:00Z
---

# Scenario follow_clone fails "232 walked up to the party" under load

## Goal
In trap-request-flaky's second `harness.py --all -j4 --retry 0` run (2026-12-03, other workers busy), `follow_clone` failed with expects 4/7, after 101 s: `UNTIL timeout: Global("FTNEAR","GLOBAL",1)` three times, and "232 walked up to the party" (follow 1), "232 followed again" (follow 2) and "232 followed a third time" (follow 3) all failed. It passed in the other two runs.

**Result:** done 2026-12-03. D1RG27's trigger arms set `TL232` = 2 a tick after the start globals cleared it, so 232's greeting dialog froze the follow. `pre_globals` `PL232_2` = 1 now blocks it (see Result below).

## Context
[Scenario format](/testing/scenario-format.md) (waits under `-j4` load), [non-actor-followers](/tasks/non-actor-followers.md).

## Approach
Run `harness.py --all -j4 --retry 0 follow_clone follow_clone follow_clone follow_clone` and read a failing run's `events.jsonl`. Did creature 232 never start following (a missed script tick, or the clone not created), or was it too slow to come within the `FTNEAR` range before the `until` timed out?

## Done when
`follow_clone` passes 4/4 in parallel and in three `harness.py --all` runs in a row without reruns.

## Result (2026-12-03)
Cause: a dialog, not a slow walk. Every failing run ended with "steps finished while still in dialog", and the last shot showed 232's in-sight greeting (`S05087C7`, "When we get to something that I can tell you about..."), which freezes the follow. D1RG27's init sets bit 1 of `PD1RG27_ARM`; the arm block sets `TL232` = 2 (with the other trigger arms) on the next tick. That could come after the scenario's `globals` cleared `TL232`, so the greeting (DS232, `TL232` = 2, `See(Player1)`, `Range(Player1,24)`) opened once 232 came near. Reproduced 4/8 failing in `-j4 --retry 0` runs of 8 copies.

Fix: `"pre_globals": {"PL232_2": 1}` in `follow_clone.json`. `PL232_2` is tested only by the four `TL232` = 2 greeting blocks of DS232 and nothing sets it, so the greeting cannot fire and the follow loop is untouched. Note added to scenario-format.md (pre_globals paragraph).

Verified: 8/8 in parallel (`--all -j4 --retry 0`, 8 copies), and `follow_clone` passed in three full `--all -j4 --retry 0` runs in a row (121/121, 121/121, 120/121: the one failure was `click_far_object`, filed as [click-far-object-flaky](/tasks/click-far-object-flaky.md)).
