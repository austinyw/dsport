---
type: task
title: 'Why vcpkg''s SDL2.dll breaks the harness''s clicks'
description: 'Our GemRB source build with vcpkg''s SDL 2.0.22 fails all 13 click scenarios (mouse stuck at the window''s top left on the hidden desktop); the shipped SDL2.dll of the same version passes. Find the difference and whether real play is affected.'
status: draft
task_state: open
priority: 3
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [tools/harness.py, tools/gemrb_build.py]
tags: [gemrb, build, harness, sdl]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T10:00:00Z
---

# Why vcpkg's SDL2.dll breaks the harness's clicks

## Goal
Know why the harness's posted clicks miss with vcpkg's SDL2.dll, so `tools/gemrb_build.py` can drop its copy of the shipped SDL2.dll (`D:\Downloads\gemrb\gemrb-build\runtime\SDL2.dll`), or keep it for a stated reason.

## Context
- Found in [gemrb-source-build](/tasks/gemrb-source-build.md) ([Building GemRB from source](/reference/gemrb-source-build.md)). With vcpkg's SDL2.dll (2.0.22#1, MSVC), 13 scenarios fail the same way every run: click_far_object, click_look, click_use_creature, exit_side_effects, fullscreen_toggle, guarded_talk, pickup_pile, prisoner_free, set_door, talk_click_far_serf, talk_click_serf, usewith_infopoint, usewith_object. The screenshots show the cursor at the window's top left, and DSHarness reports "click: the creature is off screen" with the area point under the mouse about (822, 560) away from the view centre.
- The renderer is not the cause: the same failures happen with direct3d11 (`OPENGL_BACKEND=None`) and opengl.
- The shipped SDL2.dll (also 2.0.22, MSVC, dated 2026-03-23) in the same install passes. The harness's click mechanics: `center_on_cursor`/`post_click` in `tools/harness.py` (SDL moves its mouse to the real cursor on WM_MOUSELEAVE, and button events use SDL's stored position).

## Approach
Compare the two builds' behaviour on WM_MOUSELEAVE / WM_MOUSEMOVE (vcpkg port patches for 2.0.22#1, build options such as raw input or `SDL_HINT_MOUSE_*` defaults). Check whether a real (visible, user-driven) session with vcpkg's DLL behaves differently. If only the harness is affected, a harness change (e.g. an SDL hint in the cfg's environment) may make it work with both.

## Done when
The cause is written into [Building GemRB from source](/reference/gemrb-source-build.md), and the suite passes with whichever SDL2.dll `gemrb_build.py` installs.
