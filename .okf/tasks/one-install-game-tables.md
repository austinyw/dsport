---
type: task
title: 'One install: per-game start data, tables, master script and saves'
description: 'Make the data that differs between DS1 and DS2 selectable at new game / load in one install: DS2 as GemRB''s expansion play mode (start.2da EXPANSION row), SetMasterScript for script and world map, one base GAM, the 24 differing 2DAs merged or branched, and a separate SaveDir per game.'
status: draft
task_state: proposed
parent: game-select-one-install
priority: 6
size: M
depends_on: [/tasks/ds2-resref-namespace.md]
touches: [tools/rules.py, tools/build_ds2.py, gemrb/GUIScripts/darksun/]
tags: [build, ds2, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# One install: per-game data

Split from [game-select-one-install](/tasks/game-select-one-install.md) (steps 4 and 5).

## Engine hooks (read in ship source, [gemrb-facts](/engine/gemrb-facts.md) "Two games in one install")
- Start area and positions: `PlayMode` 2 reads `start.2da`'s `EXPANSION` row. Our `start.2da` has only `NORMAL`; add `EXPANSION  D2_XPOS D2_YPOS D2_AREA *` with those rows in `startpos.2da` / `startare.2da` (DS1 `D1RG2A` 1416,342...; DS2 `D2RG32` 3576,4482...).
- New game GAM: `GameNameResRef` is fixed (`darksun.gam`), so both games start from one GAM; DS2's starting globals/party state must come from its master script's first run (or a GUIScript step after `LoadGame(None)`), like BG2 ToB.
- Master script and world map: `GemRB.SetMasterScript(...)` per game (both now `BALDUR.BCS` + `worldmap.wmp`; the namespace task renames DS2's).
- Saves: the `SaveDir` token per game (e.g. `save` / `save2`), set wherever our GUIScripts call `GUICommon.SetSaveDir`, so Load lists only the chosen game's saves.
- Check what `Game.GameExpansion` (run on `EF_EXPANSION`) does in our GUIScripts before using `PlayMode` 2.

## The 24 differing tables (2026-12-10 inventory)
`ability aligns avatars clabglad classes clastext dsitems dsparty dspregen dspsion dspspool kitlist mastarea races racetext skills songlist startare startpos strings weapprof wspatck xpcap xplevel` (.2da) and `projectl.ids`. For each: merge rows (songlist, mastarea, projectl, dsitems), unify after the TLK merge (strref-only differences), or branch in the GUIScripts on the game variable (level cap 9 vs 15: `xpcap`, `xplevel`; pregens; psionic tables). Record the choice per table.

## Done when
In one install, a new DS1 game and a new DS2 game each start at their own area with their own rules and save into separate folders (scenarios for each).
