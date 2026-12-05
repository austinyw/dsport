---
type: task
title: 'DS2 pregens: the roster''s spellbooks (SPST) and the rest of its character record'
description: 'Decode SPST (15 bytes, a bitmask) and the character record''s saves/THAC0/proficiency/thief-skill bytes for DS2''s roster, and teach the preservers their stored spells once DS2 SPLs exist.'
status: draft
task_state: in-progress
priority: 7
size: M
depends_on: [/tasks/ds2-spell-spl.md]
touches: [gemrb/pregens/parties_ds2.txt, tools/pregens.py, gemrb/GUIScripts/darksun/SetupGame.py, tools/spells.py, tests/scenarios/ds2_new_game.json]
tags: [ds2]
verify: [ds2_new_game, pregen_party]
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

**Result (2026-12-04):** SPST is the wizard spellbook with bit n LSB first = DS2 SPIN n + 1 (Meggyn 1 4 9 12 14 17 23 28 30, Ar'Anda 1 4 9 12 14 18 25 28 30: Armor, Chill Touch, Magic Missile, Wall of Fog, Detect Invisibility, Glitterdust/Invisibility, Stinking Cloud/Web, Fireball, Haste; MSB first gives a less likely book with Hold Undead). Record +0x31..0x35 are the five saves (stored without the racial bonus the port's tables add, which is why Borzak's derived saves were 5-7) and combat +0x16 the THAC0; the record holds no thief skills or proficiencies (CACT/PREF absent on most members), so those stay the port's picks. `parties_ds2.txt` gains `saves`, `thac0` and `spells`; `pregens.build` takes them (stored-level members only; spells only on a preserver, ids from `spells.DS2_SPELLS`), `compile` appends the book's `DSSP<id>` after the powers in DSPREGEN's learn columns, and SetupGame.py's LearnSpell puts them in the wizard book. `spells.DS2_SPELLS` adds the 8 book spells no creature set lists (`DS2_ROSTER_BOOK`; Chill Touch 1d4, Stinking Cloud = DS1 23, the rest no effect yet). `pregens.py --ds2-roster` prints saves, THAC0 and spells. Scenario `ds2_new_game` checks Meggyn's book and Borzak's saves/THAC0.
