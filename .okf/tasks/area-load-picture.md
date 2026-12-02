---
type: task
title: 'DS picture on the area load screen'
description: 'A darksun LoadScreen.py that shows the DS transition picture (converted to MOS) while GemRB loads an area.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/LoadScreen.py, tools/build_game.py, tools/loadui.py, tests/scenarios/area_load_screen.json]
tags: [art, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T20:00:00Z
---

# DS picture on the area load screen

## Goal
An area change shows the DS transition picture instead of nothing (today the demo's empty `LoadScreen.py`).

**Result (2026-12-02):** `tools/loadui.py` renders BMP 11004 with PAL 1002 as 11 frames `DSLD<k>[S].png` (bar and orb fill at k/10), and `GUIScripts/darksun/LoadScreen.py` shows them modal, follows `LoadProgress` through a `LOAD_PROG` button and closes 500 ms after 100%. Scenario `area_load_screen`. Stock GemRB calls the load screen only for the first area of a game, not on area changes (party moves load with `loadscreen = false`), so the area-change part waits on the user's choice: [area-change-load-screen](/tasks/area-change-load-screen.md) → [area-change-load-screen-build](/tasks/area-change-load-screen-build.md).

## Context
- [Area transition screens](/engine/area-transition-screens.md): GemRB calls `StartLoadScreen`/`SetLoadScreen` from `Game::LoadMap` for uncached maps only, with progress through `LoadProgress`.
- Art, confirmed by the user (2026-12-01): DS2 `BMP` 11004/11015 with `PAL` 1002. The orb does not move; a progress bar runs left to right along the bottom and fills the orb as it advances. DS1 shows nothing on a region change. Art sets offer both DS1 and DS2 versions ([Port decisions](/decisions/port-decisions.md)).

## Approach
Convert the picture (scaled, letterboxed for 16:9 like the dialog panels) to MOS at build time; add `gemrb/GUIScripts/darksun/LoadScreen.py` with a modal window holding it and a progress bar bound to `Progress` along the bottom, filling the orb as it advances (as in DS2). A cached area shows nothing, as in GemRB's other games.

## Done when
A scenario that leaves an area (`exit_side_effects` style) takes a screenshot during the load and shows the picture; all scenarios pass.

## Depends on
- None (the picture was confirmed 2026-12-01 in [area-transition-confirm](/tasks/area-transition-confirm.md)).
