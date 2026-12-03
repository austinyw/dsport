---
type: task
title: 'Scenario arena_opening is flaky under parallel runs'
description: 'arena_opening failed once in harness --all -j4 at "both copies of 269 died" (21/22 expects) and passed on the rerun; likely a timing or combat-roll race.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/arena_opening.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
sources:
  - id: arena-opening
    resource: /gameplay/arena-opening.md
    title: 'Arena opening'
---

# Scenario arena_opening is flaky under parallel runs

## Goal
In task init-arm-sets-flaky (2026-12-02), run 2 of `harness.py --all` failed `arena_opening` with 21/22 expects: "both copies of 269 died (a name-based Kill would hit the first one's corpse again)". It passed on the automatic rerun. See [Arena opening](/gameplay/arena-opening.md).

**Result (2026-12-02):** a scenario race, not a translation bug. Four parallel runs failed 3 of 4; in all four (the passing one too) Celgor (18 HP, no spells yet: creature-spell-ai) died to the rampager in round 2 of the 8 s wait, so `bout_over` fired on his death, the next script dialog (S002C980) opened and the queued `Kill([ENEMY])` steps ran only partly (one 269 or the rampager left alive at the expect). The wait before the kills is now 2 s (the `combat` expect reads the whole run.log after the run, and Celgor swings at the start of round 1), and new expects check that Celgor is alive and the rampager died, so the foes' branch of `bout_over` is what ended the bout. 4/4 parallel runs passed, then three `harness.py --all -j4 --retry 0` runs passed `arena_opening` (101/102, 101/102, 102/102; the other failures were one-off flakes filed as talk-click-serf-flaky and use-toggle-flaky). Pitfall written into [Scenario format](/testing/scenario-format.md).

## Approach
Reproduce under load (`--all`, or several `harness.py arena_opening` runs at once) and look at the failing run's run.log: did the second 269 not die in time (then poll with an `until` before the expect instead of a fixed wait), or did the kill go to the wrong copy (a real bug)?

## Done when
`arena_opening` passes in three `harness.py --all` runs in a row without reruns.

- 2026-12-03 (difficulty-monster-tohit-build): failed in `--all -j4` and its rerun at "Celgor fights" (23/24; Celgor casts first and may not swing), then passed 3/3 alone. Monsters now get +1 to-hit at the default slider 3 (HARD), which may shorten the bout.
