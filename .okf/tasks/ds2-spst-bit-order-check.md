---
type: task
title: 'DS2 SPST: confirm the spellbook bit order with a save'
description: 'ds2-roster-spells-records reads SPST LSB first (bit n = DS2 SPIN n + 1) because that gives the roster a canonical book; confirm with a DS2 save made after a preserver learns one known spell.'
status: draft
task_state: done
parent: ds2-roster-spells-records
priority: 8
size: S
touches: [tools/pregens.py, gemrb/pregens/parties_ds2.txt]
tags: [ds2, needs-dosbox]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 SPST: confirm the spellbook bit order with a save

**Opened (agent, 2026-12-04):** follow-up of [ds2-roster-spells-records](/tasks/ds2-roster-spells-records.md).

**Result (agent, 2026-12-05):** LSB first confirmed without DOSBox: the install's played save `games/Dark Sun 2/cloud_saves/CHARSAVE.GFF` has a debug preserver "Test" (CHAR 35) whose SPST `ff x14 07` sets 115 bits, exactly SPIN 1-115 (all DS2 wizard spells) only when read LSB first; MSB first would include priest spells 118-120. The save's other preserver books are level-sorted only LSB first. `ds2_roster` and `parties_ds2.txt` stay as they are; [dark-sun-data-formats](/reference/dark-sun-data-formats.md) records the evidence.

## Known
- `pregens.ds2_roster` reads CHARSAVE.GFF `SPST` LSB first: Meggyn `09 29 41 28` = SPIN 1 4 9 12 14 17 23 28 30 (Armor, Chill Touch, Magic Missile, Wall of Fog, Detect Invisibility, Glitterdust, Stinking Cloud, Fireball, Haste). MSB first would be 5 8 11 13 16 18 24 27 29 (Color Spray, Grease, Shocking Grasp, Blur, Fog Cloud, Invisibility, Strength, Dispel Magic, Flame Arrow). Both are 4/3/2 spells of levels 1/2/3, so the level spread does not decide it.
- Evidence check: in DOSBox, save, let a preserver learn one spell whose bit differs between the orders (e.g. scribe Grease, SPIN 8), save again and diff `SPST` (`pregens.py --ds2-roster <CHARSAVE.GFF>` prints the book).

## Done when
The bit order is confirmed (or `ds2_roster` flipped and `parties_ds2.txt` `spells` regenerated), and `.okf/reference/dark-sun-data-formats.md` drops "not yet checked".
