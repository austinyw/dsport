---
type: task
title: 'Upstream PR: window moves a few px down-right after leaving fullscreen'
description: 'With the window-size fix the window keeps its size, but each fullscreen->windowed switch (Ctrl+F) still moves it 8x4 px down and right on the user''s PC (WindowBlinds frame). Restore the position too, and add it to PR #2598 or a follow-up PR.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [gemrb-wt/pr-upstream-fullscreen-window-size, gemrb-wt/test-fullscreen-both, tools/gemrb_fullscreen_probe.py]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Upstream PR: window moves a few px down-right after leaving fullscreen

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): change, test, commit on a `pr-<slug>` branch ready to push to `origin`, `/code-review medium`, `tools/upstream_check.py lint` exit 0, issue/PR texts in `D:\Downloads\gemrb\pr-text\`, then `done`; the push is [upstream-fullscreen-window-position-submit](/tasks/upstream-fullscreen-window-position-submit.md).

## Goal
Toggling fullscreen any number of times leaves the window at its original position as well as its original size.

## Context
- **User's check (2026-12-03, [fullscreen-toggle](/tasks/fullscreen-toggle.md), build `test-fullscreen-both-install`):** "The window DOES keep its size but it also moves the same few pixels down and to the right." The size fix works; the drift was left alone on purpose.
- **Cause, known from [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md):** Stardock WindowBlinds draws a frame of 12/36/12/14 px while `AdjustWindowRectEx` reports 4/32/4/4. SDL 2.0.22 (`WIN_SetWindowFullscreen` in `SDL_windowswindow.c`) restores the window by the reported frame, so the client area comes back 8x4 px further right/down each round trip.
- **Already tried and dropped there:** remembering the position and calling `SDL_SetWindowPosition` after leaving fullscreen "only took effect on every second round trip". Find out why before retrying. Leads: Windows applies the restore asynchronously (a later `WM_WINDOWPOSCHANGED` or SDL's own deferred restore overrides ours); SDL caches `window->x/y` and skips a "same" position (`SDL_SetWindowPosition` returns early when `x,y` equal the cached value, which SDL may not have updated yet). Possible routes: compare against `SDL_GetWindowPosition` after an `SDL_PumpEvents`, set the position on the next `SDL_WINDOWEVENT_MOVED`/`SIZE_CHANGED` after leaving fullscreen, or set position and size together through the native HWND (`SetWindowPos` via `SDL_GetWindowWMInfo`), if upstream would accept a Windows-only native call.
- Measure with `tools/gemrb_fullscreen_probe.py` (it reads window size; extend it to record the position too). The run on a desktop where WindowBlinds did not skin the window kept size and position on master, so the bug is skinner-only, as with the size.
- PR [#2598](https://github.com/gemrb/gemrb/pull/2598) (issue #2597) is open and its text says "The window still moves by the frame difference (8x4 px) per round trip; I left that alone." Prefer a second commit on `pr-upstream-fullscreen-window-size` (same function, same cause) and an updated PR text; if #2598 was merged meanwhile, a new branch from master. Check its review comments first (`gh pr view 2598 --comments`).
- Also add the commit to the 0.9.5 test branch `test-fullscreen-both` (`D:\Downloads\gemrb\gemrb-wt\test-fullscreen-both`), rebuild `test-fullscreen-both-install`, and rerun scenario `fullscreen_toggle` on it, so the user can recheck with `D:\Downloads\gemrb\pr-text\fullscreen-check.ps1`.
- The sibling [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md) PR (#2596) edits the same function.

## Done when
The position fix is committed and tested (probe numbers before/after), reviewed with `/code-review medium`, in the PR text, and in `test-fullscreen-both-install`; `task_state: done`. The user's recheck is step 5 of [fullscreen-toggle](/tasks/fullscreen-toggle.md).
