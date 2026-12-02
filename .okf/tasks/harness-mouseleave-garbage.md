---
type: task
title: 'Make the harness''s clicks independent of SDL''s WM_MOUSELEAVE garbage'
description: 'On the hidden desktop every posted mouse move is followed by a WM_MOUSELEAVE that moves SDL 2.0.22''s mouse to an uninitialised POINT; the click scenarios pass with the shipped SDL2.dll only by luck. Make post_click robust so any SDL2.dll (vcpkg''s, a newer SDL) passes.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/sdl2-vcpkg-clicks.md]
touches: [tools/harness.py, tools/gemrb_build.py]
tags: [harness, sdl, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T18:00:00Z
---

# Make the harness's clicks independent of SDL's WM_MOUSELEAVE garbage

## Goal
The 13 click scenarios (list in [sdl2-vcpkg-clicks](/tasks/sdl2-vcpkg-clicks.md)) pass with vcpkg's SDL2.dll as well as the shipped one, so `tools/gemrb_build.py` can drop `use_shipped_runtime` (or keep it for another stated reason).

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
