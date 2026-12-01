---
type: task
title: 'The game in main''s build/ goes stale after merges'
description: 'Sessions build in their worktrees; session.py finish merges code but never rebuilds dsport/build, and harness runs in main sync new GUIScripts over old game data. The user then plays a mismatched game.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: [tools/session.py, tools/build_game.py, tools/harness.py]
tags: [workflow, build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# The game in main's build/ goes stale after merges

## Goal
The game the user launches from `dsport\build` always matches main, or says loudly that it does not.

## Context
- 2026-12-01: `build\ds1` and `darksun-ds1.cfg` were from 2026-11-26 (1024x768, no `DSP<w>` dialog panels) while `build\gui` held GUIScripts synced on 11-29. The new DSDialogUI failed on `SetBackground("DSP1024")` before sizing the message box, and the next `SetText` on it hit an assertion in GemRB's font layout: the user's "click an item, game crashes" (cdb stack: `TextArea::SetText -> UpdateScrollview -> Font -> wassert`). Their fullscreen/ultrawide checks ran on that mismatched game. A full `build_game.py` fixed it.
- Options: `session.py finish` rebuilds main (stage B is enough when `work/ds1/src` exists; stage A when not); or `build_game.py` writes the commit it built into `build/BUILD_COMMIT`, and `harness.py` / a launch helper warn when it differs from HEAD, and the harness stops syncing GUIScripts over a stale build.

## Done when
After a `finish`, launching from main runs a game built from main's HEAD (or warns), with a check that proves it.
