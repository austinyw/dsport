---
type: task
title: 'A missing sound CHA_sm00 is looked up in the arena opening'
description: 'creature_spell_damage logs "Couldn''t find ''CHA_sm00''" (acm/wav/ogg) once: some resource names a sound the build does not ship. Find who asks for it and ship or drop it.'
status: draft
task_state: open
priority: 7
size: S
depends_on: []
touches: []
tags: [audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# A missing sound CHA_sm00 is looked up

## Goal
Find which resource or engine path asks for `CHA_sm00` (a creature sound slot, a soundset, an animation's sound column, or GemRB's own naming) and either ship the sound (from DS1 data) or stop the lookup.

## Context
- Seen in `creature_spell_damage` (tests/scenarios), 2026-12-03, log summary: `[ResourceManager/WARN]: Couldn't find 'CHA_sm00'... Tried CHA_sm00.acm CHA_sm00.wav CHA_sm00.ogg`. The scenario starts at the arena opening (D1RG2A, dialog S002E051) and casts DSSP009 and DSSP028 on Player1; no task mentions the name yet (found while doing spell-hit-animations).

## Done when
`creature_spell_damage` runs without the CHA_sm00 warning.
