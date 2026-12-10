---
type: task
title: 'DS2 REQUEST 46: fly the scripted missile'
description: 'REQUEST 46 shows its missile sprite at the target only; make it fly from the source to the target as a GemRB projectile.'
status: draft
task_state: proposed
parent: ds2-missile-visuals
priority: 7
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/sprites.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 REQUEST 46: fly the scripted missile

**Opened (agent, 2026-12-10):** from [ds2-missile-visuals](/tasks/ds2-missile-visuals.md).

## What
`actions.ds2_missile` plays the spell record's cast effect at the source and the missile sprite (OJFF 8100 + n) as a one-shot BAM at the target ([DS2 REQUEST codes](/reference/ds2-request-codes.md), row 46). The DS2 cutscenes (GPL 89, 87, 137, 312) show the missile travelling from the source to the target.

## Why
The DS2 scenes show a fireball or bolt crossing the screen. A flash at the end point loses that, and with a computed source (most sites) the player sees only the target flash.

## Leads
- Which BMP frame is which flight facing for 8105 / 8109 / 8115 (10, 20, 16 frames) is not traced: find it in the draw path of ovr24+0x3c (the `0xf0:0x121` object create with byte +0x10 + 0x1FA4, then `0x670:0x2a`), to build a BAM with one cycle per facing.
- GemRB launches a projectile only from a caster: `Scriptable::CreateProjectile` uses the caster's `Pos`, or `TrapLaunch` for an info point or door (ShipGemRB `core/Scriptable/Scriptable.cpp`). With who = 9999 (from a cell) the source needs an info point with that launch point, or a hidden helper creature; with an object, `ActionOverride(who, ReallyForceSpellPoint(...))` with a no-effect SPL and a type-2 PRO.
- 47's second cell (b, [43D1]/[43CF]) is not used: find what ovr24 does with it.
