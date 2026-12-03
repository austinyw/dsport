---
type: task
title: 'Show the DS1 melee-attack sequence when a creature or PC attacks'
description: 'Creature and party sprites are IE_ANI_TWO_FILES, where attack shares the stand cycle, so attacks show no motion; DS1 SCMD slots carry a melee-attack (action 4) and ranged (5) sequence that could drive a separate attack cycle.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/pc-animation.md]
touches: [tools/sprites.py, tools/actors.py, tools/check_anims.py, tests/scenarios/pc_stances.json]
tags: [animation, creatures, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Show the DS1 melee-attack sequence when a creature or PC attacks

## Goal
An attacking creature or PC plays DS1's own attack motion instead of standing still.

Result (2026-12-03): done. Creatures and party figures are now TYPE 21 (`IE_ANI_TWO_FILES_5`, files G1/G2); attack and shoot follow the SCMD action 4/5 slots, whose flag-0x20 frames come from the combat BMP (BMP + 1). `pc_stances` shot `d1rg1a_attack` shows Player1 and Jark mid-attack (see [Actor conversion](/conversion/actor-conversion.md)).

## Context
- Found in [pc-animation](/tasks/pc-animation.md): the party figures' SCMD 174 has per facing an action 4 (melee attack) sequence, e.g. east frames 6, 7, 8, 2, and action 5 (ranged) e.g. 11, 2; slot = facing*8 + action (`tools/scmd.py`; records also carry dx/dy, a lunge). NPC creatures use SCMD 2 (check whether it has the same slots).
- `IE_ANI_TWO_FILES` (`CharAnimations::AddTwoFileSuffix`) maps every attack stance to the default cycle 8 + orient/2 (same as stand), so this needs another avatars.2da animation type whose attack cycles are separate (e.g. `IE_ANI_TWO_FILES_3` / `FOUR_FILES` family; read the ship source for the suffix/cycle layouts) and `sprites.creature_bam` writing those files.

## Done when
A scenario shot of Player1 and an NPC in `SetSequence(0)` (attack) shows the attack frames; `pc_stances` and all scenarios pass with no `animationfactory` errors.
