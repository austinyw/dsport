---
type: task
title: 'Use the party figures'' combat-BMP hit and lying frames for damage and die'
description: 'The PCs'' combat BMPs (BMP + 1, 14 frames) end with a crouched frame 12 and a lying body 13; damage still shows the stand frame and die a rotated stand frame.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/creature-attack-sequence.md]
touches: [tools/sprites.py]
verify: [pc_stances]
tags: [animation, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Use the party figures' combat-BMP hit and lying frames for damage and die

## Goal
A wounded PC shows DS1's crouched frame and a dead one DS1's own lying body, instead of the stand frame and the rotated stand frame.

## Context
- Found in [creature-attack-sequence](/tasks/creature-attack-sequence.md): the 14-frame combat BMPs of the party figures (BMP number + 1 of OJFF 300-313) have frame 12 (crouched, likely hit) and 13 (a lying body seen from above). NPC combat BMPs (9-12 frames) do not. See [Actor conversion](/conversion/actor-conversion.md), "Attack animation".
- Check in the exe reference (or the exe) which code shows frames 12 and 13 before relying on them (no SCMD slot of SCMD 174 uses them).
- `sprites.creature_bam` builds die/sleep from `lying()`; G1 cycles 27 (damage), 36 (die), 45 (sleep), 63 (get-up).

## Done when
`pc_stances` shots `arena_die` and a damage shot show the combat-BMP frames for Player1; all scenarios pass.

## Result (2026-12-04)
- `sprites.creature_bam(poses=True)` (DS1 party figures only, from `ActorBuilder.pc_figures`): damage = combat frame 12 x4, die = 12 then 13, sleep = 13, get-up = die reversed; one unmirrored frame for every facing. Without a 14-frame sheet (NPCs, DS2) the old stand / rotated-stand frames stay.
- Exe check: no SCMD 174 slot and no note in the dsport or opends exe references (opends `combat-flow.md` 7: DS1 death plays a corpse-scatter effect) names the code that draws frames 12 and 13; they were picked by their look (a crouched figure, a body seen from above).
- `pc_stances`: MoveViewObject(Player1) before the arena shots (they showed no PC before), and a new shot `arena_damage` with SetSequence(4) repeated by a timer (one hit is shorter than a harness step).
- Follow-up: [ds2-cbmp-hit-die-frames](/tasks/ds2-cbmp-hit-die-frames.md).
