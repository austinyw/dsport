---
type: task
title: 'Harness: take screenshots from inside GemRB on the dummy video driver'
description: 'continue_shown and shots_differ (scenario store_window) are the last steps that need the hidden desktop: they compare PrintWindow screenshots. DSHarness already has ctypes on SDL2.dll; SDL_RenderReadPixels could write the frame itself.'
status: draft
task_state: done
priority: 5
size: S
parent: harness-input-in-game
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py]
tags: [harness, testing]
verify: [store_window]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T01:30:00Z
---

# Harness: screenshots from inside GemRB

## Goal
`shot`, `continue_shown` and `shots_differ` work on a window-free (dummy video) run, so every scenario can run without the hidden desktop, and dummy runs stop skipping their `shot` steps.

## Context
- [harness-input-in-game](/tasks/harness-input-in-game.md) moved clicks, keys and text into DSHarness (SDL_PushEvent through ctypes). After it, DS1 `--all` ran 159 scenarios on the dummy driver and 1 (`store_window`, `continue_shown`) on the hidden desktop, because the picture steps compare PrintWindow screenshots.
- GemRB 0.9.5 has no screenshot-to-file path: `WindowManager::GetScreenshot` only feeds the save preview, and that is the game window alone.
- Idea to try: from DSHarness's per-frame timer, `SDL_GetRenderer(SDL_GetWindowFromID(1))` + `SDL_RenderReadPixels` through the same ctypes handle, written as a PNG the driver reads like its PrintWindow shots. Check what the read returns between frames (GemRB draws to its own target texture and presents at the frame's end; the back buffer may hold the last frame or nothing).

## Justification
Low priority: it frees one scenario and the skipped `shot`s (which no expect reads), but it would let the hidden-desktop route become a pure fallback.

## Done when
`store_window` passes on `--video dummy`, a dummy run's `shot` steps write PNGs, and the shots match a hidden-desktop run's by eye.

## Result
Done 2026-12-11. DSHarness `_Shot` reads the last presented frame with `SDL_RenderReadPixels` (ctypes, render target NULL) into `shots/<name>.bgra`; `harness.py game_shot` writes the PNG and feeds `shots_differ`; `PICTURE_STEPS` is empty. `store_window --video dummy`: PASS 5/5, 5 PNGs at 1280x720; they match a `DS_HARNESS_INPUT=window --video hidden` PrintWindow run's shots by eye (store_open, browse_end / browse_end_hidden checked).
