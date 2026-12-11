---
type: task
title: 'DS2: check the spellbook icons (ICON 21000 + SPIN id - 1) against DS2'
description: 'DSSpellbook shows spell DSSP<n> as DSI<21000 + n - 1>, matched on DS1 captures only. DS2 has 287 ICONs from 21000 too; check the offset holds there (a capture of a DS2 spell list) and open the book in a DS2 scenario.'
status: draft
task_state: proposed
parent: ui-spellbook-windows
priority: 6
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSSpellbook.py, tests/scenarios]
tags: [ds2, ui, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:30:00Z
---

# DS2: spellbook icons

**Opened (agent, 2026-12-10):** follow-up of [ui-spellbook-windows](/tasks/ui-spellbook-windows.md).

`DSSpellbook.SpellIcon` maps spell `DSSP<n>` to `DSI<21000 + n - 1>`, the offset [ds1-default-party-powers-spells](/tasks/ds1-default-party-powers-spells.md) matched pixel for pixel on DS1's captures. DS2's spells use the same resref scheme with DS2 SPIN ids and its build has ICONs from 21000 as well (287 `DSI2*.bam`), so the window shows them, but nobody has checked they are the right pictures.

## Do
- Compare a DS2 spell list capture (`ref/captures/`) or DS2.EXE's icon lookup with the offset; fix `SpellIcon` for DS2 if it differs.
- A DS2 scenario opening the book on a DS2 caster (Aravinda's priest book), with a shot.

## Justification
A wrong icon on every DS2 spell would be a visible bug; the DS1 scenario cannot catch it.
