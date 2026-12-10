---
type: task
title: 'walk_jog_toggle, ui_portrait_column, ds2_exit_d2rg01 fail on main: in-game key and click input'
description: 'Both scenarios fail every run on main (b0cd4d2b) under dummy video with in-game input: the R key never reaches the KeyMap and the portrait double click opens no inventory.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
parent: harness-start-probe-silent-skip
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios]
tags: [harness, scenarios, suite-fix]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T06:00:00Z
---

# walk_jog_toggle and ui_portrait_column fail on main

## Goal
Make `walk_jog_toggle` and `ui_portrait_column` pass again in `harness.py --all`.

## Context
- Found by harness-start-probe-silent-skip (2026-12-10). That branch made no code changes; its DS1 `--all` run on main's tree (b0cd4d2b) failed only these two, and both fail the same way when run alone:
  - `walk_jog_toggle`: `video dummy (no step needs the window, input in game)`; `expect FAIL R runs the keymap's Toggle Always Run`, then `Always Run 1 after one R, want 0`. The posted `r` never runs `Game::ToggleAlwaysRun`.
  - `ui_portrait_column`: step 9 `no inventory window after the double click`, step 11 `'NoneType' object has no attribute 'Close'` (follows from step 9).
  - DS2 `--all --ds2` (33/34): `ds2_exit_d2rg01` failed twice (with rerun): `UNTIL timeout: AreaCheckObject("D2RG32",Player1)` after its `{"click": [6090, 4224]}` on Exit0, all 29 DS2 runs were dummy video. [ds2-exit-walk-in](/tasks/ds2-exit-walk-in.md) says a real click on that exit works, so the click may not be landing either.
- Suspect: aec58401 "harness: send clicks, keys and text from inside GemRB on dummy-video runs" and 3c0779da's "harness double press" (both 2026-12-10). In-game `SDL_PushEvent` key events may not go through the KeyMap path, and the double click may not arrive as a double click.

## Approach
Compare one scenario with the window run (if the harness can force it) against the in-game input path. Fix the in-game key and double-click delivery, or mark these steps as needing the window.

## Done when
All three scenarios pass in `harness.py --all` / `--all --ds2` and in a single run (or `ds2_exit_d2rg01` is shown to fail for another reason and gets its own task).
