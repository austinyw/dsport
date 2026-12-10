---
type: task
title: 'Harness: send clicks, keys and text from inside GemRB, not as Windows messages'
description: 'The 80 DS1 scenarios with click/key/type/hover steps need a real (hidden) window because harness.py posts Windows messages to it. Injected from DSHarness inside GemRB, they could run on the dummy video driver too, and lose the mouse-garbage flakes.'
status: draft
task_state: done
verify: [talk_click_serf, chargen_clicks, cinematic_screen]
priority: 4
size: M
depends_on: [/tasks/harness-dummy-video.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T01:15:00Z
---

# Harness: input from inside GemRB

## Goal
Every scenario can run without a real window: input reaches the game from inside GemRB, so the [dummy video driver](/tasks/harness-dummy-video.md) covers all of them.

## Context
- `harness.py` handles the `click`, `hover`, `key` and `type` events with `find_window` + `post_click` / `post_move` / `post_key` / `post_text` (Windows messages to the game window on the hidden desktop) and takes `shot`s with PrintWindow. With SDL's dummy driver there is no window: these steps become "driver: no game window" notes, so the scenarios cannot pass.
- The mouse route is also where [click-offscreen-flaky-j8](/tasks/click-offscreen-flaky-j8.md) comes from: the game's mouse point is sometimes garbage under load, so aimed clicks land off screen.
- Find out what 0.9.5's GUIScript can inject (an event API, `GameControl` / window `OnPress`-style calls, `GemRB.GameControlSetTargetMode` + `ExecuteString` for the action a click would issue) and where a click must really go through GemRB's event path (GUI buttons, dialog replies, inventory drag) to test what it claims.
- Screenshots: on the dummy driver, PrintWindow has nothing to grab; check whether GemRB can write its own frame (its screenshot key path) to a file for `shot` and `shots_differ`.

## Done when
The click/key/type scenarios pass on the dummy driver with in-game input, the hidden-desktop route stays as a fallback, and the task says which steps still need a real window and why.

## Result (Claude, 2026-12-10)
- **Verify**: `talk_click_serf` (click), `chargen_clicks` (click + type), `cinematic_screen` (key): one scenario per in-game input kind.
- **How**: on a dummy-video run `harness.py` writes `"input": "game"` + `"ctypes_dir"` into the run's `scenario.json`. `DSHarness.Emit` still logs `click`/`hover`/`key`/`type`/`shot` to `events.jsonl`, then `_InputQueue` turns each into timed `SDL_PushEvent` calls (ctypes on the loaded `SDL2.dll`), run by a per-frame timer (`_InputTick`), and writes `driver.ack` itself; the driver skips those events. 0.9.5's GUIScript has no event-injection call, and pushed SDL events go through GemRB's real path (`SDLVideoDriver::ProcessEvent` -> `EventMgr`) with positions from the event, so no window and no WM_MOUSELEAVE garbage. `ctrl+` keys use `SDL_SetModState` (GemRB reads `SDL_GetModState`). GemRB's python310 (3.10.5) lacks `_ctypes.pyd`: borrowed from a local CPython 3.10 `DLLs` folder (`paths.PY310_DLLS`, test-only, nothing shipped).
- **Fallback**: `DS_HARNESS_INPUT=window` or scenario `"input": "window"` (or no 3.10 `_ctypes`) keeps the posted-message route; `talk_click_serf` with `DS_HARNESS_INPUT=window`: PASS on the hidden desktop ("step 'click' needs the window").
- **Suites**: DS1 `--all -j4` 170/170 in 801 s, video 159 dummy / 1 hidden (was 107 dummy), all 159 dummy reports say "input in game"; DS2 `--all --ds2 -j4` 33/33 in 208 s, 28 dummy / 0 hidden (was 18).
- **Still needs a window**: `continue_shown` and `shots_differ` (only `store_window`): they compare screenshots, and GemRB 0.9.5 cannot write its own frame (`WindowManager::GetScreenshot` only feeds the save preview, game window only). A dummy run's plain `shot`s are still skipped with a note. Follow-up proposed: [harness-shots-in-game](/tasks/harness-shots-in-game.md).
- Docs: play-test-harness "Window handling" (In-game input paragraph), scenario-format `video`/`input` keys.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED verify-missing harness-input-in-game harness-input-in-game: merge refused (nothing merged), the suite gate (finish-suite-gate): task harness-input-in-game has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit
