---
type: task
title: 'DS2 monster defenses: weapon limits, resistances, MR, regeneration, immunities on the DS2 CREs'
description: 'Apply the DS2 table of monster-defenses.md (DS2 decode first, else the 2e books) to DS2 CREs: 0x78 weapon limits, CRE resist bytes, magic resistance, 0x62 regeneration, 0x65 immunities.'
status: draft
task_state: done
verify: [ds2_greater_elemental_weapon_immunity]
parent: monster-immunities-from-pdfs
priority: 4
size: M
depends_on: [ds2-special-defense-decode.md]
touches: [tools/actors.py, tools/build_ds2.py, tools/ie/formats.py, tests/scenarios]
tags: [rules, creatures, ds2, 2e, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# DS2 monster defenses on the CREs

**Opened (agent, 2026-12-10):** from [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md).

## Why
DS2 elementals, golems, the tarrasque, skeleton warriors and the intellect devourer have strong 2e defenses (+1 to +3
weapons, MR up to 90 %, fire immunity, regeneration); none are in the port's DS2 CREs.

## Do
1. Read the DS2 table and mechanism table of [Monster defenses](/reference/2e-dark-sun/monster-defenses.md); use the
   decoded DS2 values from [ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md) where it found them,
   the books otherwise.
2. Write them as CRE resist bytes and effects, keyed per creature kind (check the real DS2 actor builder; the
   `touches` path is a guess). Psionic immunity waits for the psionic SPL work (no mechanism yet).
3. DS2 scenario: an unenchanted weapon does no damage to a greater elemental.

## Done when
The DS2 table's defenses with a mechanism are on the CREs and the scenario passes (`--ds2`).

## Result
**Result (agent, 2026-12-10):** done. `tools/actors.py` `ds2_defenses` / `DS2_CODE_DEFENSES` apply DS2.EXE's decoded
special-defense codes (not the books: see "DS2 codes applied" in
[Monster defenses](/reference/2e-dark-sun/monster-defenses.md)) plus DS2 magic resistance, now parsed from charrec
+0x23 (`ds1_parsers.parse_ds2_monsters` `magic_resist`; `extract/ds2/records/monsters.json` redumped, no other field
changed), and the undead 0x65 list on race 9. Built CREs checked: Mind Flayer MR 90; Magma Golem fire/cold 100,
elec 50; Grt Air Elem MR 25; Shambling Mound fire 100, slash/pierce/missile 50; SkeletonWarrior cold 100, MR 90.
Scenario `ds2_greater_elemental_weapon_immunity` (--ds2): plain and +1 axe do nothing to a Grt Air Elem, +2 hurts it;
`--prove`: main's game FAIL, this build PASS. Psionic immunity filed as
[monster-psionic-immunity](/tasks/monster-psionic-immunity.md) (proposed).
