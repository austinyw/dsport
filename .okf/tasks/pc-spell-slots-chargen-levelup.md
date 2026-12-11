---
type: task
title: 'PC spell slots: set them at chargen, pregen setup and level-up, not only when the spellbook opens'
description: 'No PC got spell slots (GemRB sets them from GUIScripts at chargen and level-up, DS did not). DSSpellbook.SetupSlots now fills them at EnterGame and when the book opens; chargen, SetupGame and the level-up should call it, and why a fighter reports priest slots should be found.'
status: draft
task_state: done
verify: [pc_spell_slots, ui_spellbook_windows]
parent: ui-spellbook-windows
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/SetupGame.py, gemrb/GUIScripts/darksun/DSSpellbook.py, gemrb/GUIScripts/darksun/DSMenuButtons.py, gemrb/GUIScripts/darksun/DSStore.py, tools/pregens.py, tests/scenarios]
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

## Work (agent, 2026-12-11)
- Fighters' priest slots: the GemRB demo `protagon.cre` (template of every pregen and of DSBASE) has a priest level 1 memorisation entry with 1 slot (dumped: `(0, 1, 1, 0, 0, 0)`); the engine's Wisdom bonus (`Actor.cpp` AddBonusSpells, cleric/druid only, and only on entries with a slot) then lifted it for some. `pregens.clear_slots` zeroes every entry's counts in `make_cre` and `make_base_cre`.
- `DSSpellbook.SetupSlots` is now called by `DSCharGenRules.FinalizePC` and `SetupGame.CreateParty`; `DSSpellbook.SetupPartySlots` (EnterGame) also runs before a GUI rest (`DSMenuButtons.Rest`, `DSStore` room rent).
- Level-up: the port has no level-up path yet (no GUILVL CHU, nothing raises IE_LEVEL; [rules-level-up-all-classes](/tasks/rules-level-up-all-classes.md) is open). The shared `LevelUp.py` sets slots itself (`SaveNewSpells`); a note in that task says a port-made level-up must call `SetupSlots`. Until then the rest hook covers a raised level.
- Scenario `pc_spell_slots`: a custom preserver is made at level 3 (DS chargen's start XP) and has MXSPLWIZ's 2 + 1 slots, a custom fighter none in either book (was 1 priest slot from the template); raised to level 4, the real rest button (refused in the arena) gives 3 + 2 slots without the book being opened. Passed.
- `ui_spellbook_windows` now asserts Gerakis has no priest slot (main's run: 3; now 0). It also failed on the Priest press after `ds1-default-party-uncaptured-books` gave Cermak (PC 3) wizard spells: the book opened on him, and `GameSelectPC(2)` does not move `GameGetSelectedPCSingle` (what `DSSpellbook.PC` reads), so the book stayed on Cermak with no priest book. The step now selects Cilla with `GameSelectPCSingle(4)` too. Passed.

Result: slots are set at chargen, pregen setup, EnterGame and before a GUI rest; template priest slot removed; scenarios pass.

## Justification
The spellbook works today only because it fixes slots on open; rests and the AI read the slots directly.
