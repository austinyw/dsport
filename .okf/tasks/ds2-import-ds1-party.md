---
type: task
title: 'DS2 build: import a DS1 party into a DS2 new game (CHARTRAN)'
description: 'DS2 ships CHARTRAN.EXE to bring a DS1 party into Wake of the Ravager. Offer the same in the port: start a DS2 new game with the party of a DS1 GemRB save, at the levels it has.'
status: draft
task_state: in-progress
priority: 7
size: L
depends_on: [/tasks/ds2-new-game-party.md]
touches: [gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/DSImportParty.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: import a DS1 party (CHARTRAN)

**Opened (agent, 2026-12-03):** follow-up of [ds2-new-game-party](/tasks/ds2-new-game-party.md), which gave the DS2 game DS2's own pre-made roster.

DS2's install has `CHARTRAN.EXE` (24 761 bytes, packed: its strings are compressed) and a `d1save/` folder with a DS1 `CHARSAVE.GFF` (CHAR ids 1-19, DS1's record size). DS2 itself reads the DS1 party through it.

## Do
- Find what CHARTRAN carries over (levels, items, money, psionics) and what it drops or caps (DS2's level cap is 15, README.TXT). Unpacking the EXE or running it in DOSBox on `d1save/` and diffing the output are both options.
- In the port: a DS2 Start.py choice that reads a DS1 GemRB save's party (the DS1 and DS2 games keep separate save folders, `paths.DS1.saves` / `DS2.saves`) and starts DS2 with those CREs, cut down the same way.

## Done when
A DS2 new game can start with the party of a chosen DS1 save, and the pregen start still works.
