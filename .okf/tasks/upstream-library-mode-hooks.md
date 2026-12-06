---
type: task
title: 'Upstream: make GemRB''s UseAsLibrary mode run game logic (script engine, GameControl, dialogs, area actors)'
description: 'Library mode (UseAsLibrary=1) cannot tick a game without workarounds: a null GUI script engine is called unchecked, a GameControl must exist, dialogs crash on the null WindowManager, and Map::InitActors returns early so area actors never get their map. Check each on master and propose the smallest engine change upstream.'
status: draft
task_state: proposed
parent: gemrb-library-logic-runner-build
priority: 6
size: M
touches: []
tags: [gemrb, upstream, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Upstream: library mode hooks

## Goal
A GemRB PR (or issue) that lets a library-mode host tick game logic without reaching private members, and the library runner drops its 0.9.5 layout hacks where master has the change.

## Context
- Found in [gemrb-library-logic-runner-build](/tasks/gemrb-library-logic-runner-build.md) and [GemRB as a library](/testing/gemrb-library-mode.md). On the 0.9.5 ship tree:
  - `Interface::guiscript` is null in library mode but called unchecked (`pcf_xp`, `Game::UpdateScripts`, ...). The runner sets a stub through a member pointer.
  - `Interface::StartGameControl` is private; `Scriptable::TickScripting` and `Map::UpdateScripts` need a GameControl.
  - `BeginDialog` -> `Interface::SetCutSceneMode` -> `GameControl::SetCutSceneMode` -> `WindowManager::SetCursorFeedback` on a null window manager: access violation. `Interface::QuitGame` calls `SetCutSceneMode(false)` too.
  - `Map::InitActors` returns at once when `UseAsLibrary` is set (`core/Map.cpp:1967`), so the area's actors never get `SetMap` and `Map::UpdateScripts` skips them (`actor->GetCurrentArea() != this`). The runner sets the map itself for the start area only.
- Follow the upstream workflow: [upstream PR task workflow] in `.okf/reference/gemrb-upstream-mrs.md`; verify on a stock setup through the real path.

## Approach
1. Check each point on GemRB master (the code may have moved).
2. Decide with the user which ones are worth a PR (the InitActors early return looks like a plain bug for library hosts).
3. Write the smallest change and a repro, review with `/code-review medium <target>`.

## Done when
The user has a ready branch and PR text for the points worth sending, or a recorded reason for each one not sent.
