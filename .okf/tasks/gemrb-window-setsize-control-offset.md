---
type: task
title: 'Find why a GemRB window shrunk with SetSize draws its controls'' content off by ~29 px'
description: 'On GemRB 0.9.5 (ship-install) GUIINV window 9 shrunk from 278 to 203 px draws label/button texts and button images ~29 px left of the controls.'
status: draft
task_state: open
priority: 4
size: S
touches: []
tags: [engine, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:30:00Z
sources:
  - id: pause-menu-text-centering
    resource: /tasks/pause-menu-text-centering.md
    title: 'Centre the pause menu''s label and button texts'
---

# Find why a GemRB window shrunk with SetSize draws its controls' content off by ~29 px

## Goal
Find the GemRB cause, and whether it is an upstream bug worth a fix (then file the upstream PR tasks), or a misuse on our side.

## Context
- [pause-menu-text-centering](/tasks/pause-menu-text-centering.md) found it: `LoadWindow(9, "GUIINV")`, then `win.SetSize(203, 238)` and `win.SetPos(x + 37, y)`. GetPos/GetSize of the window and controls are right (window 538,241 203x238 at 1280x720; buttons at 23,130 156x24; a label at 20,50 163x24), the window background is drawn at the window's left edge, but every text is drawn ~29 px left of its control at any alignment (left, right, centre), and the BTNHOR button images moved too. With `SetSize(278, 238)` again the texts land right. DSPauseMenu now avoids `SetSize`.
- `Window::SizeChanged` calls `RecreateBuffer()`; `View::DrawBackground` and `Font::Print` look fine in the GemRB clone (`D:\Downloads\gemrb\gemrb`); the harness runs `gemrb-build\ship-install` (v0.9.5).

## Approach
A probe scenario (as in the parent task: build a label at a known x, shot) with SetSize only, SetPos only, and both in each order; then read `Window::RecreateBuffer` / control draw origin in the ship branch.

## Done when
The cause is written down (in this task or a concept), and either an upstream fix task exists or it is shown to be expected behaviour.
