---
type: task
title: 'Female PC voice: add a free female voice set'
description: 'Women PCs have no voice set because neither DS game nor the GemRB demo has one. User decision: add a free female set (licence that fits the port) and map IE_SEX 2 to it in PC_VOICES.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [pc-voice-sets.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py]
tags: [chargen, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:35:00Z
---

# Female PC voice

## Goal
Women PCs sound as the user wants: silent, or a female placeholder set.

## Context
- [pc-voice-sets](/tasks/pc-voice-sets.md) picks the voice set by `IE_SEX` through `DSCharGenRules.PC_VOICES` (`{1: "male001"}`); women get none.
- Neither original ships PC barks: DS1's 111 `BVOC` (`extract/ds1/sound/bvoc*.wav`) are sound effects of 0.05-3 s; DS2's 117 `SPCHn.VOC` are narration for the loading screens ([area-transition-screens](/engine/area-transition-screens.md)).
- The GemRB demo ships only `male001` (`demo/sounds/male001*.ogg`).

## Answer (user, 2026-12-04)
(c): add a free female set. Find one whose licence fits the port (CC0 / CC-BY or similar, credited as the licence asks), add it to the build and add a `2: "<set>"` entry; men keep `male001`. If no suitable set turns up, make it `needs-user` again with the candidates found.

## Open questions (user, answered above)
1. Which do you want: (a) women silent, men keep the demo `male001` (current); (b) all PCs silent, as in DS1 (drop `male001` too); (c) a free female set added to the build (from where? it needs a license that fits the port)?
2. Optional ear check: do any DS1 `BVOC` sounds (in `extract/ds1/sound/`) sound like a PC grunt, scream or shout that could stand in for a voice slot (e.g. dying, hurt)?

## Approach
After the answer: (a) nothing to do; (b) empty `PC_VOICES` and update scenarios `pc_voice_sets` / `chargen_rules`; (c) add the set to the build and a `2: "<set>"` entry.

## Done when
`PC_VOICES` holds the user's choice and `pc_voice_sets` checks it.

## Depends on
- [pc-voice-sets](/tasks/pc-voice-sets.md)
