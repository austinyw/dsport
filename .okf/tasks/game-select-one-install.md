---
type: task
title: 'One install for both games: build DS1 and DS2 into one game folder'
description: 'Build DS1 and DS2 into a single GemRB game folder (one dialog.tlk, one chitin.key, one override) with clashing resrefs namespaced, so one launch can offer either game; prerequisite of the start-menu game choice.'
status: draft
task_state: open
priority: 6
size: L
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/paths.py, tools/harness.py]
tags: [build, ds2, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T14:00:00Z
---

# One install for both games: build DS1 and DS2 into one game folder

**Opened (user, 2026-12-10):** "the player should be able to load one game and have a selection for which one they want to play: 1 or 2", like BG2's SoA / ToB choice. The menu is [game-select-menu](/tasks/game-select-menu.md); this task is what it needs first.

## Why this comes first
- Today each game is its own GemRB game folder (`OUT/ds1`, `OUT/ds2`, each with `dialog.tlk`, `chitin.key`, `darksun.ini`, `override/`, its own cfg, saves and cache; `tools/paths.py`). Both use GameType `darksun` and share the GUIScripts.
- GemRB reads `GamePath`, `ModPath` and the TLK once at startup (`core/InterfaceConfig.cpp`); no GUIScript call switches them at run time (ship `GUIScript.cpp` has no such call). BG2's choice works because SoA and ToB share one data set and differ only in the master script and world map (`GUIScripts/bg2/Start.py` `RunStart2`).
- Measured (2026-12-10, main's builds): 7084 DS1 and 7515 DS2 override files, **2639 names in both** (939 BAM, 870 BMP, 198 CRE, 163 BCS, 143 PNG, 91 2DA, 78 ITM, 57 SPL, 32 DLG, 15 OGG, 14 PRO, 13 IDS, 8 CHU). Many are probably identical (shared UI art, the same tables); the rest clash. DS2's spell resrefs `DSSP<id>` were chosen on the assumption of separate installs (creature-spell-sets.md).

## Do
1. Inventory: hash both overrides and split the 2639 shared names into identical (keep one) and different (must be renamed or chosen per game). Same for `data/` (KEY/BIF), `music/`, `sounds/`.
2. Choose a namespace for DS2's clashing resrefs (e.g. a `D2` prefix where the 8-character limit allows, as DS2 areas already use `D2RG..`) and apply it in the DS2 build (translator, actor, item, spell and UI writers), not as a rename pass afterwards.
3. One `dialog.tlk`: DS2's strings appended after DS1's (an offset on every DS2 strref), or GemRB's string handling checked for a cleaner way; record which.
4. Per-game data the game reads at new game / load: start area and position (`startare.2da`, `startpos.2da`), the base `.gam`, master script, world map, game-specific tables (XP and level cap 9 vs 15, `rules.tables`), `darksun.ini` differences. List each and how the chosen game selects it (a global, `SetMasterScript`, a 2DA column, or a GUIScript branch on a game variable).
5. Saves: keep each game's saves apart or tag them, so Load shows the right ones (BG2 uses `PlayMode` / the GAM's expansion field).
6. Build: one build command produces the combined folder; the harness runs DS1 and DS2 scenarios against it (`--ds2` picks the game, not the folder); the suites still pass.
Split out follow-up tasks where a step turns out large (the TLK merge and the namespacing are likely candidates).

## Done when
One game folder holds both games; DS1 and DS2 suites pass on it (`harness.py --all`, `--all --ds2`), and a scenario starts each game from the same install.
