---
type: task
title: 'Suite: creature_spell_pick crashes or times out on DSBOUT = 2 under harness.py --all -j4'
description: 'In parallel runs the arena bout scenario sometimes crashes at start (0xC0000005) or the bout does not end within the UNTIL timeout.'
status: draft
task_state: in-progress
parent: follow-order-flaky-under-load
priority: 3
size: S
depends_on: []
touches: [tests/scenarios]
tags: [ds1, harness]
verify: [creature_spell_pick, bout_pacing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T02:20:00Z
---

# creature_spell_pick flaky under load

**Opened (agent, 2026-12-11):** from [follow-order-flaky-under-load](/tasks/follow-order-flaky-under-load.md).

## Context
- Run 1 of 3 `harness.py --all` (-j4, 195 DS1 scenarios) in the follow-order-flaky-under-load worktree: `creature_spell_pick` FAILed in parallel with `no done event (crash? exit code 3221225477)` after 1 s (`build/harness/runs/20261211-012153-creature_spell_pick`), and its rerun FAILed on `UNTIL timeout: Global("DSBOUT","GLOBAL",2)` after 160 s, 84 attacks logged (`20261211-013828-creature_spell_pick`). Runs 2 and 3 passed it.
- Older notes call it flaky too (bout-pacing-seeded, finish-suite-gate, harness-aim-view-position, ds2-faction-infighting, where finish refused the merge over it). No open task tracks it.

## Approach
1. Read the crash run's `run.log` for where GemRB died (startup vs. first steps).
2. For the timeout: count casts and HP over the bout; check whether the dice (rng_seed in the report) leave both fighters missing for 160 s, and if so pin or tick-base the wait as bout_pacing did.

## Justification
A suite scenario that fails twice in a row blocks the finish gate for unrelated tasks.

## Done when
`creature_spell_pick` passes in three consecutive `harness.py --all` runs, or the crash has its own task with a cause.
