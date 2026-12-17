---
type: task
title: 'DS2 build: import a DS1 party into a DS2 new game (CHARTRAN)'
description: 'DS2 ships CHARTRAN.EXE to bring a DS1 party into Wake of the Ravager. Offer the same in the port: start a DS2 new game with the party of a DS1 GemRB save, at the levels it has.'
status: draft
task_state: done
verify: [ds2_import_party, ds2_new_game, start_menu]
priority: 7
size: L
depends_on: [/tasks/ds2-new-game-party.md]
touches: [gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/DSImportParty.py, gemrb/GUIScripts/darksun/SetupGame.py, tools/ds1import.py, tools/build_ds2.py, tools/build_game.py, tools/harness.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: import a DS1 party (CHARTRAN)

**Result (agent, 2026-12-17):** done. CHARTRAN.EXE unpacked (LZEXE 0.91) and read: it copies a DS1 character's record as it is (levels, XP, HP, stats, saves; no level cap), keeps psionic powers and ranks, maps wizard spells (with two off-by-one slips) and items (`ITEMS.BIN`, others become a money bag of the item's value), and carries no priest spells and no party gold. In the port, DS2's start-menu picker goes on from DS2's party to the parties of DS1's GemRB saves (`DSImportParty.py`, tables `dsd1item.2da` / `dsd1spel.2da` from `tools/ds1import.py`, the DS1 folders through the DS2 cfg). Spells go by name, so the slips are not copied. The picker also no longer opens on DS1's party number 6, which DS2 does not have: Begin from DS2's real menu used to start with no party. Scenario `ds2_import_party` (a real DS1 save in `tests/fixtures/ds1-saves`) checks the picker, levels, HP, faces, spells, power ranks, items and money. Details: [character rules](/gameplay/character-rules.md) "DS1 party import". Follow-up: proposed [ds2-ds1-import-missing-spells](/tasks/ds2-ds1-import-missing-spells.md) (DS2 builds no SPL for some DS1 spells it shares, so an imported preserver loses e.g. Shield).

**Opened (agent, 2026-12-03):** follow-up of [ds2-new-game-party](/tasks/ds2-new-game-party.md), which gave the DS2 game DS2's own pre-made roster.

DS2's install has `CHARTRAN.EXE` (24 761 bytes, packed: its strings are compressed) and a `d1save/` folder with a DS1 `CHARSAVE.GFF` (CHAR ids 1-19, DS1's record size). DS2 itself reads the DS1 party through it.

## Do
- Find what CHARTRAN carries over (levels, items, money, psionics) and what it drops or caps (DS2's level cap is 15, README.TXT). Unpacking the EXE or running it in DOSBox on `d1save/` and diffing the output are both options.
- In the port: a DS2 Start.py choice that reads a DS1 GemRB save's party (the DS1 and DS2 games keep separate save folders, `paths.DS1.saves` / `DS2.saves`) and starts DS2 with those CREs, cut down the same way.

## Done when
A DS2 new game can start with the party of a chosen DS1 save, and the pregen start still works.
