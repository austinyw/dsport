---
type: task
title: 'DS2 build: hit and lying frames for the party figures from their CBMP sheets'
description: 'DS1 party figures now take damage and die with their combat sheet''s crouched and lying frames; DS2 figures still show the stand frame and a rotated stand frame, as the CBMP frame order is unmapped.'
status: draft
task_state: in-progress
priority: 4
size: S
depends_on: [/tasks/combat-bmp-hit-die-frames.md]
touches: [tools/sprites.py, tools/actors.py]
verify_none: 'only the die cycle''s frames of the DS2 party BAMs change; no scenario checks animation frames (checked by dumping the CBMP sheets and building the BAMs)'
tags: [animation, combat, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 build: hit and lying frames for the party figures from their CBMP sheets

## Goal
A wounded or dead DS2 PC shows DS2's own crouched and lying frames, if its CBMP sheet has them.

## Context
- [combat-bmp-hit-die-frames](/tasks/combat-bmp-hit-die-frames.md) gave the DS1 figures `creature_bam(poses=True)`: frame 12 of the 14-frame combat BMP (BMP + 1) is damage, 12 then 13 die, 13 sleep. `ActorBuilder.pc_figures` passes `poses=not self.g.ds2`. See [Actor conversion](/conversion/actor-conversion.md), "Hit and death poses".
- DS2's combat sheet is the CBMP chunk numbered like the BMP, and its frames are in another order (ds2-party-figures). Dump the CBMP frames of OJFF 300-313 to PNG and find the crouched and lying ones, if any.

## Done when
DS2 party figures use their own hit and lying frames (or the task records that CBMP has none); the DS2 suite passes.

## Outcome (2026-12-04)
- Dumped the CBMP sheets of OJFF 300-313 (14 sheets, 9-16 frames) and the SCMD slots that draw them: every frame is a melee (action 4) or ranged (action 5) frame, so CBMP has no crouched (hit) or lying frame.
- 8 sheets have one frame no SCMD slot uses, the figure toppling backwards; `sprites.unused_combat_frames` finds it and `creature_bam(fall=True)` (DS2 `pc_figures`) plays it between the stand and the rotated stand frame in die. Damage stays the stand frame. Notes in [Actor conversion](/conversion/actor-conversion.md), "DS2 party figures' CBMP".
