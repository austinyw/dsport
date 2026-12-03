---
type: task
title: 'spell_area_line_cone: Cone of Cold misses Player2 under -j4 load'
description: 'spell_area_line_cone failed once in --all -j4 on 2026-12-03 (passed on rerun): "Cone of Cold missed Player2, in front of the caster" (step 21).'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/spell_area_line_cone.json]
tags: [harness, flaky, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:50:00Z
---

# spell_area_line_cone: Cone of Cold misses Player2 under -j4 load

## Goal
`spell_area_line_cone` passes under `--all -j4` without a rerun.

**Result (2026-12-03):** load was not the cause. The 2d6 Lightning Bolt sometimes rolled 10 or more and killed Seline (Player2, 10 HP). Resetting HP does not revive a dead actor, so the cone then "missed" her (about 1 run in 6; run `073518` showed `hp after bolt [22, -2, ...]`). The scenario now sets each member's max HP to 40 before each cast. It also holds the bout as `pc_stances` does, and it waits for the jumps (`SaveObjectLocation` probes in a `py` retry) and for the hits (HP polling) instead of using fixed waits. It passed in 3 of 3 `--all -j4` runs in a row with no rerun. Lesson recorded in [Scenario format](/testing/scenario-format.md).

## Context
- Seen in [pc-stances-load-timeout](/tasks/pc-stances-load-timeout.md)'s second of three `--all -j4` runs (2026-12-03, run `20261203-063137-spell_area_line_cone`, in that worktree's `build/harness/runs/`, gone after finish): step 21 `py: AssertionError: Cone of Cold missed Player2, in front of the caster (at <string>:6)`; it passed alone on the rerun.
- Scenario from [spell-area-line-cone-scenarios](/tasks/spell-area-line-cone-scenarios.md). Likely a fixed `wait`/`time` before the HP check, or Player2 not yet in place in front of the caster when the cone fired (see the load notes in [Scenario format](/testing/scenario-format.md)).

## Approach
- Read the scenario's steps before step 21: replace fixed waits with an `until` on the state the check needs (Player2's position, the cast finished).

## Done when
Three `--all -j4` runs in a row pass it without a rerun.
