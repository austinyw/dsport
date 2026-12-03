---
type: task
title: 'Find why a D1RG1F start with pos and GF138 freezes scripts'
description: 'A harness start in D1RG1F with "pos": [5250, 2600] and globals GF138 = 1 ran no action at all (area, Player1, ActionOverride); dialog actions ran only at the next talk.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tests/scenarios]
tags: [harness, areas, investigation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:20:00Z
---

# Find why a D1RG1F start with pos and GF138 freezes scripts

## Goal
Know whether this is a harness artefact or a game bug (a player could reach D1RG1F with GF138 = 1 after beating Draj).

Result (2026-12-03): harness artefact; `pos` alone causes it (GF138 doesn't matter): the arrival point is within range of DS73, whose look trigger (armed by the area init before `start.globals` are applied) opens a dialog that stops all scripts. `pre_globals: {GF138: 1}` avoids it; DSHarness now notes a dialog open at `ready`. See [Play-test harness](/testing/play-test-harness.md) "Frozen D1RG1F".

## Context
- [Play-test harness](/testing/play-test-harness.md) "Frozen D1RG1F". Reproduce: `build/probe.json`-style scenario, start `{"area": "D1RG1F", "pos": [5250, 2600], "globals": {"GF138": 1, "TL73": 0, ...}}`, then `{"do": "SetGlobal(\"XPROBE\",\"GLOBAL\",5)", "who": 0}` and `expect` it: fails. Without `pos` and with GF138 set by a `do` step it passes (`mind_field_read`). Tried: `pre_globals` DS_AREA 1031 (skip the area init) and `GemRB.GamePause(0, 1)`: still frozen. Not tried: `pos` alone, GF138 alone, a screenshot (a cutscene or a dialog that never shows?).
- Suspects: an area-script block on GF138 = 1 (`work/ds1/src/baf/D1RG1F*.baf`) starting a cutscene or a blocking action; `DF_FREEZE_SCRIPTS` from an unseen dialog.

## Done when
The cause is known; a game bug gets a fix and a scenario, a harness artefact a note in the harness concept.
