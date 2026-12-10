---
type: task
title: 'DS2 REQUEST 46/47: scripted missiles'
description: 'REQUEST 47 sets a target cell and 46 animates a missile to it (232 + 75 todo lines); find the sprite that b selects and play a GemRB projectile or VVC between the two points.'
status: draft
task_state: done
parent: ds2-request-codes-rest
priority: 6
size: M
depends_on: []
verify: [ds2_missile]
touches: [tools/translate/actions.py, tools/translate/driver.py, tools/translate/core.py, tools/sprites.py, tools/build_game.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 REQUEST 46/47: scripted missiles

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md); the arms are in [DS2 REQUEST codes](/reference/ds2-request-codes.md). 47 (PROJECTILE_TARGET) stores the target cells. 46 (MISSILE) flies a sprite to them, from an object or (when who = 9999) from cell a. b packs the sprite and speed digits (e.g. 1115026, 11120236). These are cutscene effects (GPL 325, 322, 137).

## Leads
- Trace ovr35+0x18CD past the digit split, and the per-match callback 0x660:0x93, down to the draw loop: find which digit picks the OJFF/BMP sprite.
- On the GemRB side, a VVC at the target (`CreateVisualEffect`) is the cheap version; a real projectile needs a PRO.

## Done when
46/47 sites with static arguments show a visual in GemRB, with a scenario.

## Result
**Result (agent, 2026-12-10):** b % 1000 is a DS2 spell record (RESOURCE.GFF `DATA`; the missile code ovr24+0x0 loads it through resident 0xb8:0x3 with GFF type `DATA`): word +0xD is the cast effect object, byte +0x10 + 8100 the missile object (Fireball 8105, Magic Missile 8109, Disintegrate 8115; rendered and checked, directional sprites). `actions.ds2_missile` plays the cast effect at the source and the missile (`D1M<obj>`, `sprites.missile_bam`) at the 47 target with `CreateVisualEffect`; the missile does not fly. Translated sites: D2RG3A GPL 89 (8 copies, Fireball → `D1M08105` at [6024.4488]) and D2RG340B GPL 312 (2, Dispel Magic → `D1E08004`); the build writes 3 missile BAMs (8105, 8109, 8111). Still TODO: GPL 87 (computed target), GPL 137 (computed spell or no 47 in the chunk). Scenario `ds2_missile` (lib runner) passes: D2RG3A's init runs CreateVisualEffect, no "Failed to create effect". Reference rows 46/47 in [DS2 REQUEST codes](/reference/ds2-request-codes.md). Follow-up: [ds2-missile-projectile](/tasks/ds2-missile-projectile.md) (a real flying projectile).
