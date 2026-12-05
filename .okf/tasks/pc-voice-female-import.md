---
type: task
title: 'Female PC voice: convert the downloaded CC0 set into the build'
description: 'Once the user has downloaded a free female voice pack, map its clips to the IE sound slots that male001 uses, add the set to the build and add IE_SEX 2 to PC_VOICES.'
status: draft
task_state: proposed
parent: pc-voice-female
priority: 4
size: S
depends_on: [pc-voice-female.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, tools/build_game.py]
tags: [chargen, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T16:00:00Z
---

# Female PC voice: import

## Goal
Women PCs get a female voice set from the CC0 pack the user chose in [pc-voice-female](/tasks/pc-voice-female.md).

## Context
- The demo's `male001` set has `male001d/f/g/h/i/j/k.ogg` (`demo/sounds/`). `build_game.py` Stage B copies `demo/sounds` into the game folder. Check which IE sound slots those suffixes fill before you map the new clips.
- Candidate pack: Cici Fyre's "Female RPG Voice Starter Pack" (CC0): attack, damaged, healed, jump and spell lines in three voices.

## Approach
1. Read the user's answers in `pc-voice-female` (which voice, and where the zip is).
2. Convert the chosen clips to `.ogg` (or `.wav`) named `<set><suffix>` for the matching slots; leave out slots with no fitting clip.
3. Add the files to the build next to the demo sounds and credit them (CC0 needs no credit, but name the source in the build notes).
4. Set `PC_VOICES = {1: "male001", 2: "<set>"}` and update `pc_voice_sets` and `chargen_rules` to check women's voice.

## Done when
A female PC plays the new clips in the game, and `pc_voice_sets` and `chargen_rules` pass.
