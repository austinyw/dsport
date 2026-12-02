---
type: task
title: 'Show the start menu in the play cfg'
description: 'The build cfg sets SkipIntroVideos=1, and Start.py then skips the start menu and starts a new game; players never see the menu or LOAD SAVED GAME.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/Start.py, tools/build_game.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:30:00Z
sources:
  - id: start-menu-load-game
    resource: /tasks/start-menu-load-game.md
    title: 'Load saved game from the start menu'
---

# Show the start menu in the play cfg

## Goal
Players launching the built game see the DS1 start menu ([startup-menu](/tasks/startup-menu.md)) and can reach LOAD SAVED GAME ([start-menu-load-game](/tasks/start-menu-load-game.md)).

## Context
- `tools/build_game.py` `write_cfgs()` writes `SkipIntroVideos=1` into the cfg. `Start.OnLoad` calls `NewGame()` at once when `SkipIntroVideos` is set and the harness has no menu steps ("shortcircuiting support for easier development"), so the menu is skipped, also after a quit to the menu.
- Found while working start-menu-load-game (2026-12-02); not checked in a live play session whether the user's cfg differs.
- Options: drop `SkipIntroVideos` from the play cfg only (keep it in the harness cfg, whose scenarios rely on the short cut), or key the short cut on a dsport-only var. The intro videos question itself is separate.

## Done when
The play cfg opens on the start menu; harness scenarios without `menu_steps` still start the game directly (`tools/harness.py --all`).

## Depends on
none
