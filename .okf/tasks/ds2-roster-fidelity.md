---
type: task
title: 'DS2 pregens: the roster''s own portraits, powers, spells and default party'
description: 'gemrb/pregens/parties_ds2.txt takes race, sex, alignment, abilities, classes, levels and XP from DS2''s shipped CHARSAVE.GFF roster, but its portraits, psionic powers, proficiencies, spells and the grouping into three parties are the port''s picks. Decode the rest of the roster (PSST, SPST, the portrait id) and DS2''s own new-game party.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/ds2-new-game-party.md]
touches: [gemrb/pregens/parties_ds2.txt, tools/pregens.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 pregens: the roster's own portraits, powers, spells and default party

**Opened (agent, 2026-12-03):** follow-up of [ds2-new-game-party](/tasks/ds2-new-game-party.md).

The DS2 game's pregens are DS2's ten-character roster (shipped `CHARSAVE.GFF` CHAR ids 34-43; record layout in [Dark Sun data formats](/reference/dark-sun-data-formats.md)). Read from the data: race, sex, alignment, abilities, classes, levels, XP. The port's picks, to replace with DS2's own where the data has them:

## Do
- Portrait: find the roster member's portrait (PORT id) in its CHAR RDFF (not the 66-byte record's obvious fields; maybe the combat block +4/+6, or another entry) and set `portrait` to its `D2Pnnn`.
- Psionics: `PSIN` is the discipline bitmask; decode `PSST` (34 bytes, not in SPIN-id order 139-172) and give each member its own powers.
- Spells: `SPST` (15 bytes each) for the clerics, druids and preservers; teach them like the DS1 chargen does, if the port's pregens can carry spells.
- Default party: which four does DS2's new game offer (or does its chargen screen pick from the roster)? Check in DSUN.EXE or DOSBox; regroup `parties_ds2.txt` to match.
- HP: the port derives HP from its tables (Gerakis 46); the roster stores its own (Gerakis 165, +8). Decide whether a pregen keeps the stored HP.

## Done when
`parties_ds2.txt` names which fields are still the port's picks, and every field the roster stores comes from it.
