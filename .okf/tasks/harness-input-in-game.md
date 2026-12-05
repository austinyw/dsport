---
type: task
title: 'Harness: send clicks, keys and text from inside GemRB, not as Windows messages'
description: 'The 80 DS1 scenarios with click/key/type/hover steps need a real (hidden) window because harness.py posts Windows messages to it. Injected from DSHarness inside GemRB, they could run on the dummy video driver too, and lose the mouse-garbage flakes.'
status: draft
task_state: open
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
