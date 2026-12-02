---
type: task
title: 'Upstream SDL2 fix: check GetCursorPos in the WM_MOUSELEAVE handler'
description: 'SDL2 sends a mouse motion to an uninitialised POINT when GetCursorPos fails in WM_MOUSELEAVE (off the input desktop). Prepare a one-line SDL2 patch so posted clicks on a hidden desktop keep their position; only if the user picks this route.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/harness-mouseleave-garbage.md]
touches: [.okf/reference/gemrb-source-build.md]
tags: [sdl, harness, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Upstream SDL2 fix: check GetCursorPos in the WM_MOUSELEAVE handler

## Goal
A patch for libsdl-org/SDL's SDL2 maintenance branch that skips the leave motion when `GetCursorPos` or `ScreenToClient` fails, ready for the user to push and open as a PR. Do this only if the user picks option 2 in [harness-mouseleave-garbage](/tasks/harness-mouseleave-garbage.md).

## Context
- [Building GemRB from source](/reference/gemrb-source-build.md), SDL2.dll: the cause and why no harness-side sequence fixes it.
- `src/video/windows/SDL_windowsevents.c`, `case WM_MOUSELEAVE`: `POINT cursorPos; GetCursorPos(&cursorPos); ScreenToClient(hwnd, &cursorPos);` unchecked (2.0.22 through 2.30.9). `WIN_UpdateMouseCapture` in the same file already does `if (GetCursorPos(&pt) && ScreenToClient(data->hwnd, &pt))`.
- Upstream-PR workflow: commit ready to push, then `needs-user` (the user pushes and opens the PR).

## Approach
- Clone SDL next to the GemRB clone, branch from the current SDL2 branch (check SDL3 has the same code; if so, a fix there too).
- Wrap the motion in the success check; keep `SDL_SetMouseFocus(NULL)` unconditional.
- Test: build SDL2.dll, run `tools/sdl_hidden_probe.py <dll>`: after the move the state stays at the posted point.

## Done when
A signed commit on a local SDL branch, probe output in this task, task set to `needs-user` for the push.
