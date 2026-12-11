---
type: task
title: 'PC spell slots: set them at chargen, pregen setup and level-up, not only when the spellbook opens'
description: 'No PC got spell slots (GemRB sets them from GUIScripts at chargen and level-up, DS did not). DSSpellbook.SetupSlots now fills them at EnterGame and when the book opens; chargen, SetupGame and the level-up should call it, and why a fighter reports priest slots should be found.'
status: draft
task_state: proposed
parent: ui-spellbook-windows
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/SetupGame.py, gemrb/GUIScripts/darksun/DSSpellbook.py, tests/scenarios]
tags: [rules, spells, chargen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:30:00Z
---

# PC spell slots at chargen, pregen setup and level-up

**Opened (agent, 2026-12-10):** follow-up of [ui-spellbook-windows](/tasks/ui-spellbook-windows.md).

## Found
- GemRB sets a PC's memorisation slots only from GUIScripts (BG2 chargen `Spellbook.SetupSpellLevels`, `LevelUp.py` `SetMemorizableSpellsCount` from `MXSPL*`). DS chargen (`DSCharGenRules`), the pregens (`SetupGame.py`) and any level-up set none: in party 6, Cilla (preserver/cleric, 4 known wizard spells) had 0 wizard slots.
- `DSSpellbook.SetupSlots(pc)` (ui-spellbook-windows) raises the base slots to the classes' `clskills.2da` tables at `Game.EnterGame` (whole party) and when the book opens (the PC shown). That covers memorising, but a PC who levels up and rests without opening the book keeps the old count, and a save made before the fix gets slots only on load.
- Pregen fighters report priest slots of level 1 (party 6: Gerakis 3; party 1: Torvak 1, with bonus), which no class grants; `DSSpellbook.Slots` ignores them. Cause not looked for (CRE writer? WIS bonus code?).

## Do
- Call `DSSpellbook.SetupSlots` where a PC is made or levels up: `DSCharGenRules` finalise, `SetupGame` after the pregens, and the level-up path (wherever the port raises a level).
- Find where the fighters' priest slots come from; remove them if they are a conversion artefact.
- Scenario: a preserver levels from 2 to 3 and has 2 + 1 slots without opening the book.

## Justification
The spellbook works today only because it fixes slots on open; rests and the AI read the slots directly.
