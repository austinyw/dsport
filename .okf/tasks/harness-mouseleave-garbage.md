---
type: task
title: 'Make the harness''s clicks independent of SDL''s WM_MOUSELEAVE garbage'
description: 'On the hidden desktop every posted mouse move is followed by a WM_MOUSELEAVE that moves SDL 2.0.22''s mouse to an uninitialised POINT; the click scenarios pass with the shipped SDL2.dll only by luck. Make post_click robust so any SDL2.dll (vcpkg''s, a newer SDL) passes.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/sdl2-vcpkg-clicks.md]
touches: [tools/harness.py, tools/gemrb_build.py, tools/sdl_hidden_probe.py]
tags: [harness, sdl, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T18:00:00Z
---

# Make the harness's clicks independent of SDL's WM_MOUSELEAVE garbage

## Goal
The 13 click scenarios (list in [sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md)) pass with vcpkg's SDL2.dll as well as the shipped one, so `tools/gemrb_build.py` can drop `use_shipped_runtime` (or keep it for another stated reason).

**Result (2026-12-02): options 1 and 2 together.** The user: "yes to making an upstream MR there, though I don't think we'll rely on it getting merged, and so we'll also keep our current shipped DLL." Source builds keep the shipped `SDL2.dll` (as `gemrb_build.py` does); the SDL fix goes to libsdl-org/SDL through [sdl-mouseleave-upstream-fix](/tasks/sdl-mouseleave-upstream-fix.md).

Result (2026-12-02, needs-user): no harness-side fix exists with posted messages and any SDL2 build; analysis in [Building GemRB from source](/reference/gemrb-source-build.md), "No posted-message click sequence fixes it". Code unchanged except `tools/sdl_hidden_probe.py`, which now also prints SDL's keyboard/mouse focus, capture flag and whether the window is foreground.

## Question for the user
The harness cannot keep SDL's mouse at a posted point across a frame on the hidden desktop: every posted move is followed by a `WM_MOUSELEAVE` whose garbage motion is the last position GemRB sees before it draws, and GemRB decides what a click means (talk, pick, door) from that per-frame cursor. No SDL2 release fixes it (2.26.5 and 2.30.9 still read the uninitialised `POINT`), no hint avoids it, and the escape hatches (mouse capture, relative mode, minimised window) are unreachable off the input desktop. Which do you want?
1. **Keep the shipped SDL2.dll** for source builds (what `gemrb_build.py` does now) and close this task: the stated reason is "the harness's clicks depend on its stack garbage; real play is unaffected". Cheapest; stays luck-based for any future DLL.
2. **Fix SDL upstream**: a one-line SDL2 patch (`if (GetCursorPos(&cursorPos) && ScreenToClient(hwnd, &cursorPos))` in `WM_MOUSELEAVE`, as `WIN_UpdateMouseCapture` already does) to libsdl-org/SDL's SDL2 branch; once released, any DLL from it works. Filed as [sdl-mouseleave-upstream-fix](/tasks/sdl-mouseleave-upstream-fix.md), waiting on this answer.
3. **Change how the harness runs GemRB** so `GetCursorPos` succeeds (its own input desktop: another Windows session or a VM). Large; not filed.

## Context
- Cause, from [sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md) ([Building GemRB from source](/reference/gemrb-source-build.md), SDL2.dll): each posted `WM_MOUSEMOVE` arms `TrackMouseEvent`; the `WM_MOUSELEAVE` that follows at once makes SDL call `GetCursorPos`, which fails off the input desktop (`ERROR_ACCESS_DENIED`); SDL ignores that and moves its mouse to the uninitialised `POINT`, clamped to a window edge. Button events use SDL's stored position. With vcpkg's DLL that is GemRB's top left, so GemRB edge-scrolls and clicks miss.
- `tools/sdl_hidden_probe.py <SDL2.dll> [HINT=value ...]` replays the click on a bare SDL window on a hidden desktop and prints SDL's events: a quick way to test a new click sequence without GemRB. In it, posting move+down back to back gives a correct `down` (the leave lands after it); the `up` 0.1 s later and the state afterwards are garbage.

## Approach (ideas, untested)
- Post move, down, up back to back (leave lands after the up): check whether GemRB accepts a press and release in one frame, and what the trailing garbage motion does (edge scrolling while the scenario waits).
- Stop the edge scrolling the garbage position causes (a GemRB cfg/ini setting for edge scroll in harness runs?), so only the click's own events need correct positions.
- Do the click inside GemRB through DSHarness (Python side) instead of OS messages, if GemRB exposes a way.
- Newer SDL2 (2.26+) may check `GetCursorPos`'s result; a newer DLL would also be a fix, but must not change real play.

## Done when
The suite passes with vcpkg's SDL2.dll installed, and the reference says which DLL `gemrb_build.py` installs and why.
