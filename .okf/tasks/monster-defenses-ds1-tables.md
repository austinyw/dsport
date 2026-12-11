---
type: task
title: 'DS1 monster defenses from DSUN.EXE tables: weapon limits, resistances, MR, regeneration, immunities'
description: 'Convert DS1 creature-type resistance rows and ability bits plus character record +0x29 magic resistance into CRE resist bytes and effects (0x78, 0x62, 0x65), so DS1 monsters need +N weapons and resist as in the original.'
status: draft
task_state: done
verify: [ds1_shadow_weapon_immunity]
parent: monster-immunities-from-pdfs
priority: 3
size: M
depends_on: []
touches: [tools/actors.py, tools/vendor/ds1_parsers.py, tools/ie/formats.py, tests/scenarios]
tags: [rules, creatures, ds1, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# DS1 monster defenses from the DSUN.EXE tables

**Opened (agent, 2026-12-10):** from [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md).

## Why
DS1 enforces "+N weapon to hit", elemental immunities and regeneration through per-type tables in DSUN.EXE
(decoded by yuan-ti, `CreatureRules.cs`); none of it is in the port's CREs today (`make_cre` writes no resist bytes
or defense effects). The DS1 numbers win over the books ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md)).

## Do
1. Read [Monster defenses](/reference/2e-dark-sun/monster-defenses.md), "What DS1 and DS2 store" and the DS1 table.
2. Parser: add character record +0x29 (magic resistance) to `parse_monsters` and redump
   `extract/ds1/records/monsters.json` (the stored file is stale: `special_def`/icon split, signed AC).
3. Per creature type (combat +0x16 = `special_atk`): resistance row -> CRE 0x59-0x63 resist bytes and 0x78
   Protection:Weapons (P2 0, P1 = highest ignored enchantment); bit 17 -> 0x62 regeneration; bit 5 -> 0x65 on
   charm/hold; bit 9 -> immune to Stuck (find the port's Stuck effect); race 9 -> undead immunity list. MR -> 0x5D.
   Decide (and write down) whether to keep DS1's swapped fire-elemental rows (types 32/33) or apply yuan-ti's fix.
4. Scenario: an unenchanted weapon does no damage to a shadow; a +1 weapon does.

## Done when
DS1 CREs carry the table defenses, the scenario passes, the concept's DS1 rows say "applied".

**Result (agent, 2026-12-10):** `ds1_defenses` in `tools/actors.py` turns the DS1 type tables, ability bits (5 charm/hold, 9 Stuck, 17 regeneration), race 9 undead and record +0x29 MR into CRE resist bytes and 0x65/0x78/0x62 effects; yuan-ti's fire-elemental swap applied. `ds1_shadow_weapon_immunity` passes (6/6) and `--prove` OK (main FAIL 5/6, this build PASS).
