---
type: task
title: 'spell_area_line_cone: Cone of Cold misses Player2 under -j4 load'
description: 'spell_area_line_cone failed once in --all -j4 on 2026-12-03 (passed on rerun): "Cone of Cold missed Player2, in front of the caster" (step 21).'
status: draft
task_state: open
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

## Context
- Seen in [pc-stances-load-timeout](/tasks/pc-stances-load-timeout.md)'s second of three `--all -j4` runs (2026-12-03, run `20261203-063137-spell_area_line_cone`, in that worktree's `build/harness/runs/`, gone after finish): step 21 `py: AssertionError: Cone of Cold missed Player2, in front of the caster (at <string>:6)`; it passed alone on the rerun.
- Scenario from [spell-area-line-cone-scenarios](/tasks/spell-area-line-cone-scenarios.md). Likely a fixed `wait`/`time` before the HP check, or Player2 not yet in place in front of the caster when the cone fired (see the load notes in [Scenario format](/testing/scenario-format.md)).

## Approach
- Read the scenario's steps before step 21: replace fixed waits with an `until` on the state the check needs (Player2's position, the cast finished).

## Done when
Three `--all -j4` runs in a row pass it without a rerun.
