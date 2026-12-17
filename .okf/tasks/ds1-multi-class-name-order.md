---
type: task
title: 'The record screen lists a multi-class in DS1''s order (Cilla: Preserver/Druid/Thief)'
description: 'DS1 capture 015 names Cilla "Preserver/Druid/Thief"; the port''s row DRUID_MAGE_THIEF (rules.NAME_ORDER) makes DSRecord show "Druid 2 / Preserver 2 / Thief 3".'
status: draft
task_state: done
parent: ds1-dual-class-name-order
priority: 8
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSRecord.py, tools/pregens.py, tests/scenarios/ds1_default_party.json, tests/scenarios/ui_record_window_ds2.json, .okf/gameplay/character-rules.md]
verify: [ds1_default_party, ui_record_window_ds2]
tags: [ds1, ui, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Multi-class name order on the record screen

**Opened (agent, 2026-12-12):** follow-up of [ds1-dual-class-name-order](/tasks/ds1-dual-class-name-order.md). Captures 014 and 015 (ref/captures/ds1-gog-2026-12-04, class line) read K'Ratchek "Fighter/Druid/Psionic" and Cilla "Preserver/Druid/Thief". The port's class row order (`tools/rules.py` NAME_ORDER: ranger, fighter, cleric, druid, preserver, thief, psionicist; BG2 row names kept) gives K'Ratchek the same order but Cilla `DRUID_MAGE_THIEF`, so `DSRecord.Classes` reads "Druid 2 / Preserver 2 / Thief 3". BG2's CLERIC_MAGE row would read "Cleric / Preserver" too, likely against DS1.

Two samples do not fix DS1's rule (it fits fighter < preserver? < druid < thief < psionicist, but also "the order the record's class slots are stored in", i.e. creation pick order). Find the rule first: the DS1 record's class slot order in SEGOBJEX.GFF records 32002/32003 and in a CHARSAVE.GFF multi-class made at creation, or DSUN.EXE's class-line draw loop. Then order the record's display only (keep the row and level stats; the row order is the level-stat order GemRB uses).

Justification: same screen, same fidelity class as the dual fix; the player reads the class line on every record.

## Done when
DSRecord lists a multi-class in DS1's order (Cilla "Preserver 2 / Druid 2 / Thief 3"), with the rule's source cited; `ds1_default_party` checks Cilla and K'Ratchek.

## Result (2026-12-12)
The rule: DS1's record lists a character's class slots **as stored** (character record +0x21-0x23), and creation stores them as picked, with no fixed class order. Evidence: SEGOBJEX 32001 K'Ratchek [9 fighter, 7 druid, 12 psionicist] and 32003 Cilla [11 preserver, 6 druid, 17 thief] (DS1 class ids, `tools/actors.py` DS_PROF_CLASS) read as captures 014/015 show them; 32002 Cermak [11 preserver, 10 gladiator] as capture 016; DS1's `E:/Games/Dark Sun/cloud_saves/CHARSAVE.GFF` holds creation-made multi-classes in both "air cleric, fighter" and "fighter, psionicist, earth cleric" order (so no type order fits); DS2 agrees (ds2-captures.md: Ar'Anda "Preserver/Psionic/Thief 6/6/7", her stored +27..29 order).
The port keeps the row (level-stat order) and orders the display only: `pregens.class_order` writes each pregen multi-class's `class` list order as a new dspregen.2da ORDER column (level-stat indexes, Cilla `102`, K'Ratchek `012`), and `DSRecord.PregenOrder` reads it through the PC's script name (its CRE, DSPGpm, saved in the CRE). Chargen-made characters pick a row, so its order is their pick order. `ds1_default_party` checks Cilla "Preserver 2 / Druid 2 / Thief 3" and K'Ratchek "Fighter 2 / Druid 2 / Psionicist 2"; `ui_record_window_ds2` now expects Ar'Anda "Preserver 6 / Psionicist 6 / Thief 7" (the capture's order; it had asserted the row order).
