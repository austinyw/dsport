---
type: task
title: 'Upstream SDL2 fix: check GetCursorPos in the WM_MOUSELEAVE handler'
description: 'SDL2 sends a mouse motion to an uninitialised POINT when GetCursorPos fails in WM_MOUSELEAVE (off the input desktop). Prepare a one-line SDL2 patch so posted clicks on a hidden desktop keep their position; only if the user picks this route.'
status: draft
task_state: done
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

**Result:** closed without upstream work (user decision, 2026-12-02): no workaround of SDL's no-AI rule, and the bug only affects the test harness's hidden-desktop mouse, so it is not worth a priority fix. The signed branches stay local in `D:\Downloads\gemrb\SDL`.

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

## Result (2026-12-02)
**Needs the user: SDL refuses any AI-assisted contribution, issues included.** SDL's root `CLAUDE.md`: "Generative AI, including large language models (LLMs), should not be used in any way when contributing to SDL ... Please don't submit AI-generated comments or code in bug reports or pull requests." The PR template also asks the author to confirm they wrote the code and that it holds no LLM output. So no agent-written PR, and no agent-drafted issue text. Choices: (a) the user reports it to SDL in their own words, if they want to (the facts are below; the pre-existing unchecked `GetCursorPos` in `WIN_UpdateFocus`, `SDL_windowsevents.c` ~line 511, is the same bug on focus gain); (b) drop the upstream step. The shipped DLL stays either way, and the harness does not need SDL to change. Respect this for any future SDL work: SDL tasks stay local.

**SDL3 is no help here.** SDL3 `main` replaced `GetCursorPos` with `GetMessagePos()` in this handler (a82f70dc2, PR #12887, 2025-04), never backported to SDL2. GemRB master has no SDL3 backend (only `SDL12Video`/`SDL20Video`); sdl2-compat would load SDL3 under GemRB unchanged, but the probe on a backport of that commit shows the leave motion still lands on (639,479), now every time: the position Windows reports for the leave on the hidden desktop is outside the window. It removes the uninitialised read, not the jump.

**Branches** in the SDL clone `D:\Downloads\gemrb\SDL` (partial clone of libsdl-org/SDL, base `origin/SDL2` 0000a4b07, 2026-11-28), both signed:
- `sdl2-mouseleave-check` 310a06c71 `Windows: Don't send a mouse motion from an unset point on WM_MOUSELEAVE`: `POINT cursorPos` moved up, the motion block runs only `&& GetCursorPos(&cursorPos) && ScreenToClient(hwnd, &cursorPos)`; `SDL_SetMouseFocus(NULL)` and `mouse_tracked = SDL_FALSE` unchanged.
- `sdl2-mouseleave-getmessagepos` 116f87527: `cherry-pick -x a82f70dc2` (first hunk only; the second only adds a comment to code SDL2 lacks).

Build: `D:\Downloads\gemrb\gemrb-build\sdl2-mouseleave` (VS 2022 x64, RelWithDebInfo, `-DSDL_STATIC=OFF -DSDL_TEST=OFF`; the DLL there is now the check variant). Probe `tools/sdl_hidden_probe.py <dll>` (640x480 window, posted move/down/up at the centre 320,240; `GetCursorPos` fails with err 5 every time):

| SDL2.dll | runs | after down/up, SDL's mouse state |
|---|---|---|
| unpatched SDL2 head | 3 | 639,479 (leave motion from the unset POINT) |
| GetMessagePos backport | 2 | 639,479 (already after move1) |
| success check | 2 | 320,240, no leave motion |

## Lessons
- Read the target project's contribution rules (`CONTRIBUTING.md`, PR template, a root `CLAUDE.md`/`AGENTS.md`) before preparing anything for it: SDL refuses all AI-generated contributions, bug reports included.
- `GetMessagePos()` for a `WM_MOUSELEAVE` on a non-input desktop gives a point outside the window, so SDL3's handler still moves the mouse there.
- `/code-review medium` on `sdl2-mouseleave-check` (2026-12-02): no correctness bug; nits left as is since the commit is not going upstream: the success check now also skips the `was_touch_mouse_events` reset when the cursor calls fail, and the message's "the mouse focus is still cleared" holds only outside relative mode (as before).
