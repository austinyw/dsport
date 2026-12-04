---
type: task
title: 'A missing sound CHA_sm00 is looked up in the arena opening'
description: 'creature_spell_damage logs "Couldn''t find ''CHA_sm00''" (acm/wav/ogg) once: some resource names a sound the build does not ship. Find who asks for it and ship or drop it.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [tools/spells.py]
verify: [creature_spell_damage]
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

## Result
2026-12-04: GemRB's casting sound, not a creature sound. Our SPLs leave casting graphics (+0x22) at 0, so GemRB read row 0 of `unhardcoded/shared/cgtable.2da`; its `*` SOUND reads as 0 and, with `CastingSounds` + `EnhancedCastingSounds` on, a short cast by a wizard spell builds `CHA_sm00` (`core/Spell.cpp:104-147`). `tools/spells.py` now ships `cgtable.2da` with no glow, SOUND -1 (no sound) and no hit on every row; selftest covers it. `creature_spell_damage` passes with no log warning. Fact in `.okf/engine/gemrb-facts.md`.
