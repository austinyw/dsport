---
type: task
title: 'DS2: check the spellbook icons (ICON 21000 + SPIN id - 1) against DS2'
description: 'DSSpellbook shows spell DSSP<n> as DSI<21000 + n - 1>, matched on DS1 captures only. DS2 has 287 ICONs from 21000 too; check the offset holds there (a capture of a DS2 spell list) and open the book in a DS2 scenario.'
status: draft
task_state: done
parent: ui-spellbook-windows
priority: 6
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSSpellbook.py, tests/scenarios]
verify: [ds2_spellbook_icons]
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

**Result (2026-12-11):** DS2 keeps the offset; `SpellIcon` needed no change (only its comment now names DS2). Capture `ref/captures/ds2-gog-2026-12-04/dsun_016.png` (Terrannus, CLERIC LEVEL 1) was searched for every DS2 RESOURCE.GFF ICON 21000-21268 (palette PAL 1000, opaque pixels within 8 per channel). Its 12 icons are ICON 21115-21126 in reading order, which is DS2 SPIN 116-127 (Bless, Curse, Cure Light Wounds, Cause Light Wounds, Entangle, Invisibility to Undead, Magical Stone, Protection from Evil, Remove Fear, Cause Fear, Sanctuary, Shillelagh): every level-1 priest spell, so the icon is `21000 + id - 1` as in DS1. DS2 has 269 spells (`extract/ds2/records/spells.json`) and 269 ICONs 21000-21268, one per spell. Two slots also match another ICON with the same picture: 21182 (Protection from Evil 10' radius, id 183) and 21041 (Fear, id 42). New scenario `ds2_spellbook_icons` (covers_existing) opens Terrannus's Priest book through `GUIPR.OpenPriestWindow` and checks that each known level-1 spell shows `DSI<21000 + n - 1>`: PASS, and the hidden-video shot shows the capture's pictures. The port's Terrannus knows no priest spell, and DS2 has SPLs for only 4 of the 12 (116, 119, 120, 122). The scenario teaches him those 4 first. Giving him the captured book is follow-up `ds2-default-party-priest-books`.
