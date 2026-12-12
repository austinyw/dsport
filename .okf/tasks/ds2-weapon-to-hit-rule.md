---
type: task
title: 'DS2 weapon to-hit: trace DSUN''s rule (base-type bonus, material)'
description: 'DS1''s to-hit is the item bonus + a material penalty, without the IT1R damage bonus (ds1-material-to-hit). DS2''s ITMs still put base-type bonus + enchantment into the header to-hit and have no material penalty; check DS2''s DSUN.EXE and match it.'
status: draft
task_state: proposed
parent: ds1-material-to-hit
priority: 7
size: S
depends_on: []
touches: [tools/items.py]
tags: [ds2, items, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 weapon to-hit rule

**Opened (agent, 2026-12-11):** follow-up of [ds1-material-to-hit](/tasks/ds1-material-to-hit.md). In DS1, `612E:1359` starts to-hit from the item record's bonus (+0x14) and adds `6868:0411` (non-metal, no-bonus weapons: wooden -3, bone -1, stone/obsidian -2); the IT1R damage bonus (+0x0E) is damage only. `items.weapon_to_hit` now does that for DS1 but keeps DS2 at base-type bonus (`ALL ' 4` +10) + enchantment, and `material_damage` returns 0 for DS2, because DS2's rule was not traced.

**Justification:** DS2 has many non-metal weapons too; if its attack routine works like DS1's, DS2 weapons with a base-type bonus hit too often and non-metal ones miss no more than metal.

## Do
- Find DS2's "who hits" routine (DS1 `612E:1359`'s counterpart; `ref/opends/tools/ovr-map/syms/ds2.toml`, `ovr-map.py --disasm`) and its material functions, if any; note DS2's material byte table.
- Match `weapon_to_hit` / `material_damage` for DS2 (a negative to-hit already becomes an equipped opcode 54).

## Done when
DS2 weapon to-hit and damage follow DS2's DSUN.EXE, with the evidence here and a DS2 scenario check.
