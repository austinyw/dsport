---
type: task
title: 'Weapon hits sound like DS1 (no missing HIT_0<type><armor>)'
description: 'GemRB plays HIT_0<damage type><armor letter> on a weapon hit (e.g. HIT_03A); DS1 has none, so every melee hit logs a missing sound. Find what DS1 plays on a weapon hit and ship it under those names.'
status: draft
task_state: proposed
parent: spell-hit-effects-ds1
priority: 7
size: S
depends_on: []
touches: [tools/spells.py]
tags: [combat, sound]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Weapon hits sound like DS1

## Goal
A weapon hit plays DS1's own hit sound instead of GemRB looking for `HIT_0<type><armor>` and logging it missing.

## Context
- `creature_spell_damage` (2026-12-04) logs 3x `Couldn't find 'HIT_03A'` from the arena bout (crushing on armor 0); `Actor::PlayHitSound` builds the name in code.
- ref/opends `combat-flow.md`: a natural 1 misses with sound 7; innate attacks play the charrec attack sound (+0x42) or sounds 4/5 (`spell-effects.md` step 13). Look for the hit sound in the combat resolution (ovr4/ovr22), then write `HIT_0<type><A-D>.wav` copies (or a stand-in) from `tools/spells.py` beside the spell hit sounds.

## Done when
A melee hit in `bout_pacing` plays DS1's weapon hit sound (or the task records the DSUN.EXE evidence that DS1 plays none and ships silent stand-ins), and no scenario logs a missing `HIT_0` sound.
