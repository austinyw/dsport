---
type: task
title: 'DS2 pregens: the roster''s spellbooks (SPST) and the rest of its character record'
description: 'Decode SPST (15 bytes, a bitmask) and the character record''s saves/THAC0/proficiency/thief-skill bytes for DS2''s roster, and teach the preservers their stored spells once DS2 SPLs exist.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/ds2-spell-spl.md]
touches: [gemrb/pregens/parties_ds2.txt, tools/pregens.py, gemrb/GUIScripts/darksun/SetupGame.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 pregens: the roster's spellbooks (SPST) and the rest of its character record

**Opened (agent, 2026-12-03):** follow-up of [ds2-roster-fidelity](/tasks/ds2-roster-fidelity.md). `tools/pregens.py --ds2-roster <CHARSAVE.GFF>` prints what the roster stores; record layout in [Dark Sun data formats](/reference/dark-sun-data-formats.md).

## Known
- `SPST` is 15 bytes (120 bits) in DS2 (9 on two NPCs; much longer in the DS1 party save `Dark Sun 2/d1save/CHARSAVE.GFF`). Only Meggyn (`09 29 41 28`) and Ar'Anda (`09 29 02 29`) have bits set. Ar'Anda is a preserver with no cleric class, so SPST is the wizard spellbook (114 DS2 wizard spells, SPIN 1..114), not a cleric list (DS2 clerics know their whole sphere). Bit order (LSB/MSB first) not checked: compare with a save after learning one known spell.
- DS2 has no SPLs for its own spell ids yet ([ds2-spell-spl](/tasks/ds2-spell-spl.md)); the pregens can't carry spells until then. SetupGame.py teaches only the PSI columns.
- Record bytes +49..53 look like the five saving throws: Gerakis `0b 0c 0b 0d 0d` = the port's derived [11, 12, 11, 13, 13], but Borzak (mul) stores 11/12/11/13/13 where the port derives [5, 6, 5, 7, 7], and Zontorra (halfling) stores 6/8/7/8/9. Check the offsets, then take the stored saves (and THAC0, proficiencies, thief skills if the record holds them) instead of the derived ones.

## Done when
The preservers know their stored spells in `ds2_new_game` (or a DS2 pregen scenario), and `parties_ds2.txt` takes saves etc. from the record where it stores them.
