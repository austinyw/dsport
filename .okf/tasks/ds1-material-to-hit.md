---
type: task
title: 'DS1 weapon material: does the non-metal penalty also lower to-hit?'
description: 'DSUN.EXE 6868:0489 lowers a non-metal weapon''s damage (wood -2, bone/stone/obsidian -1); the port applies it to damage only. Check whether DS1 also takes it off the attack roll and match the ITMs.'
status: draft
task_state: proposed
parent: ds1-long-sword-material-damage
priority: 7
size: S
depends_on: []
touches: [tools/items.py]
tags: [ds1, items, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1 weapon material: to-hit

**Opened (agent, 2026-12-10):** follow-up of [ds1-long-sword-material-damage](/tasks/ds1-long-sword-material-damage.md), which wrote `items.material_damage` into the ITM damage bonus only (the to-hit bonus stays the plain enchantment). Justification: if DSUN's attack routine also reads the material penalty, the port's bone/obsidian/wooden weapons hit 1-2 points too often.

## Do
- Trace the callers of 6868:0489 in DSUN.EXE (or a capture that shows THAC0 with a metal vs bone weapon) and see whether the penalty reaches the to-hit roll.
- If it does, pass it into `ext_header`'s to-hit too and extend `ds1_default_party`.

## Done when
The port's DS1 weapon to-hit matches DSUN's rule, with the evidence noted here.
