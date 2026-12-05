---
type: task
title: 'DS2 build: hit and lying frames for the party figures from their CBMP sheets'
description: 'DS1 party figures now take damage and die with their combat sheet''s crouched and lying frames; DS2 figures still show the stand frame and a rotated stand frame, as the CBMP frame order is unmapped.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/combat-bmp-hit-die-frames.md]
touches: [tools/sprites.py, tools/actors.py]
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
