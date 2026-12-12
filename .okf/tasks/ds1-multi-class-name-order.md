---
type: task
title: 'The record screen lists a multi-class in DS1''s order (Cilla: Preserver/Druid/Thief)'
description: 'DS1 capture 015 names Cilla "Preserver/Druid/Thief"; the port''s row DRUID_MAGE_THIEF (rules.NAME_ORDER) makes DSRecord show "Druid 2 / Preserver 2 / Thief 3".'
status: draft
task_state: proposed
parent: ds1-dual-class-name-order
priority: 8
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSRecord.py, tests/scenarios/ds1_default_party.json]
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
