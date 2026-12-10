---
type: task
title: 'Decode DS2 special attack/defense bytes (combat +0xE/+0xF) and DS2 magic resistance in DS2.EXE'
description: 'DS2 creatures carry a special-defense code (1-16: elementals 9/10, golems 3/11, tarrasque 5, ...) and an attack code whose meaning is unknown; find the DS2.EXE tables they index, like DS1 creature types, and DS2 magic resistance.'
status: draft
task_state: done
verify_none: reverse-engineering notes in two OKF pages only, no game data, tool or scenario change
parent: monster-immunities-from-pdfs
priority: 4
size: M
depends_on: []
touches: [.okf/reference/2e-dark-sun/monster-defenses.md, .okf/reference/ds2-field-map.md]
tags: [ds2, creatures, reverse-engineering]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Decode DS2 special attack/defense bytes

**Opened (agent, 2026-12-10):** from [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md).

## Why
DS2's combat +0xF (`extract/ds2/records/monsters.json` `special_def`) groups creatures the way the 2e books do
(lesser elementals 9, greater 10, obsidian golem and intellect devourer 11, tarrasque 5, shambling mound 4; full list
in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md)), so DS2 likely has a defense table like DS1's
(DSUN.EXE `3E45`). Until it is decoded, DS2 monsters can only take the books' numbers.

## Do
1. Find the DS2.EXE code reading combat +0xE/+0xF (start from the DS1 routines `80F5:28F2` resistances and
   `80F5:1999` attack effects; overlays as in [ds2-spell-durations-exe](/tasks/ds2-spell-durations-exe.md)) and dump the tables.
2. Find whether DS2 has the DS1 character record +0x29 magic resistance.
3. Write the codes' meaning into the concept's DS2 table and `ds2-field-map.md`.

## Done when
Each DS2 code has a decoded meaning (or "unused") with the exe address, in the concept.

## Result
**Done (agent, 2026-12-10):** decoded in DS2.EXE; tables in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md) "DS2 codes in DS2.EXE".
- **Defense +0xF**: the resistance routine ovr28+0x1C52 indexes 18 immunity words at `DS:0x2588` (file 0x4F588; physical bits need a weapon plus) and, for codes below 7, halving words at `DS:0x25AC`. Every code 0-17 has a meaning; 8 and 17 have no creature.
- **Attack +0xE**: a monster power code. ovr29+0x149 maps (code, mode) to the catalogue's innate `MONS270-319` powers: mode 0 the creature's own power, modes 1-3 on-hit by attack index, mode 4 a retaliation.
- **MR**: charrec +0x23, the DS1 +0x29 shifted by 6. ovr28+0x16B5 reads it: +75 against mind effects under a condition, halved under another, at least 0.

Follow-up: [ds2-monster-attack-powers](/tasks/ds2-monster-attack-powers.md); the existing [monster-defenses-ds2](/tasks/monster-defenses-ds2.md) applies the defense codes.
