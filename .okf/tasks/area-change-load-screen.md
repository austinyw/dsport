---
type: task
title: 'Choose how area changes get the DS load screen'
description: 'Stock GemRB shows the load screen only for the first area of a game: every later area loads with loadscreen = false. The user picks the route: upstream MR, a port-side picture on entering a new area, or first load only.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [.okf/tasks/area-change-load-screen.md]
tags: [art, gui, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T01:00:00Z
---

# Choose how area changes get the DS load screen

## Goal
The user picks how a region change shows DS2's picture (the clawed hand and orb), now that [area-load-picture](/tasks/area-load-picture.md) shows it only when a game starts or loads.

**Result (2026-12-02): option 3, first load only.** The user keeps things as they are (game start and loading a save), as DS1 does. No engine change, no port-side screen; [area-change-load-screen-build](/tasks/area-change-load-screen-build.md) is closed unbuilt.

## Context
- [Area transition screens](/engine/area-transition-screens.md), "What the port does".
- Found while working area-load-picture (2026-12-02): in GemRB 0.9.5 only `GameControl::ChangeMap` loads with `loadscreen = true`. A party move loads the destination first, without a load screen: `Map::MoveToNewArea` calls `game->GetMap(newArea, false)` (`core/Map.cpp:515`, with the comment "add a GUIEnhancement bit for this if anyone ever complains we only show the first loadscreen"), and so does `MoveBetweenAreasCore` (`GSUtils.cpp:1409`; also `LeaveAreaLUA` and the other scripted moves). By the time `ChangeMap` runs, the map is cached, so `StartLoadScreen` is never called. The harness confirmed it: leaving D1RG2A for D1RG29 loaded the area with no `[LoadScreen]` line.
- An area loads in well under a second, so whatever route is chosen, the picture is up about `HOLD_MS` (500 ms) per new area. The user found DS2's long region-change waits tedious.

## Question for the user
How should a region change show the picture?
1. **Upstream MR**: add a `GUIEnhancements` bit (say `GE_ALWAYS_LOADSCREEN`) that makes `Map::MoveToNewArea` and `MoveBetweenAreasCore` load with `loadscreen = true`; we set the bit in our cfg. It works in stock GemRB only after the MR is merged and released. Until then, only a custom build would have it.
2. **Port-side**: `LoadScreen.py` (or a GUI hook in `Game.py`) notices that the party entered an area it has not visited yet in this game and shows the full frame for `HOLD_MS`. It runs on stock 0.9.5 today, but the picture would show after the load rather than during it (the bar has nothing to track).
3. **First load only**: keep things as they are (game start and loading a save), which is closest to DS1, since DS1 shows nothing on a region change.

My suggestion: 2 now, plus 1 if you want the engine to do it properly later.

## Done when
The user's answer is recorded here and the work is filed as [area-change-load-screen-build](/tasks/area-change-load-screen-build.md) (or that task is closed if the answer is 3).

## Depends on
- None.
