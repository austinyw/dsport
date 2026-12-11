---
type: task
title: 'Start menu: choose Dark Sun 1 or 2 after the intro, like BG2''s SoA / ToB screen'
description: 'darksun Start.py plays the intro movies, then shows a window to pick Shattered Lands or Wake of the Ravager; the pick sets the master script, world map, intro, music and a game variable that the rest of the GUI and new-game/load read.'
status: draft
task_state: rejected
priority: 6
size: M
depends_on: [/tasks/game-select-one-install.md]
touches: [gemrb/GUIScripts/darksun/Start.py]
tags: [ui, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T14:00:00Z
---

# Start menu: choose Dark Sun 1 or 2

**Opened (user, 2026-12-10):** "the player should be able to load one game and have a selection for which one they want to play: 1 or 2".

## How BG2 does it (ship `gemrb/GUIScripts/bg2/Start.py`)
- `OnLoad` plays the logo movies once (`SeenIntroVideos`), then, if ToB is installed (`GameCheck.HasTOB`: resource `worldm25.wmp` exists), opens window 7 of `START.CHU` with SoA / ToB / Exit buttons (`Start.py:164-183`).
- Each button calls `RunStart2(isTOB)`: `GemRB.SetMasterScript("BALDUR25", "WORLDM25")` or `("BALDUR", "WORLDMAP")`, sets `oldgame` (0 ToB, 1 SoA), plays that campaign's intro and theme, then `GemRB.SetNextScript("Start2")` (the main menu).
- Later scripts read `oldgame` for the menu background, chargen extras and save upgrades (`Start2.py`, `CharGenEnd.py`, `Game.py:160`).

## Do
- `darksun/Start.py`: after the intro movies, a window with "Dark Sun: Shattered Lands" and "Dark Sun: Wake of the Ravager" (and Exit). Each sets a game variable (e.g. `DSGame` 1 or 2), the master script and world map, plays that game's intro and title music, then moves on to the main menu.
- Everything that today differs by install reads the variable instead: new game start (area, position, base GAM), chargen differences, the DS2-only UI pieces (e.g. `DSUIMix.HasIcon`), the load screen's save list (only that game's saves).
- Art: each game's title picture where we have one; plain buttons are enough to start.
- Remember the last pick (an ini value) only if it does not skip the choice.

## Done when
From one launch, the choice screen shows after the intro; scenarios pick DS1 and DS2 through it and reach each game's start area, and Load lists only that game's saves (shots).

## Rejected (user, 2026-12-11)
The goal is 8 games (DS1, DS2 and the six of `2e pdfs/adventure-series.md`). The user: if 8 in one install needs hacks, each game stays its own game folder, nothing merged. It would: the actor rules tables (`xpcap`, `clskills`, ...) load once per run (`InitActorTables`, `core/Scriptable/Actor.cpp:270-275`), and the eight level caps differ (9, 15, 13, 13, 18, 10, 11, 8), so one install needs a shared table plus scripted caps; PlayMode 2 only gives two slots; every game would need its own resref prefix and TLK base. Instead: [installer-all-games](/tasks/installer-all-games.md) builds one folder per game found.
