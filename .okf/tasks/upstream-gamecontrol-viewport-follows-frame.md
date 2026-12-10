---
type: task
title: 'Upstream: GameControl viewport follows its frame size'
description: 'GameControl sizes its viewport only in the constructor, so a GameControl shrunk beside an overlay window (our portrait column) still clamps scrolling to the full screen width and hides the area edge.'
status: draft
task_state: proposed
priority: 3
size: M
depends_on: []
parent: portrait-column-hides-area-edge
touches: []
tags: [upstream, ui, portrait-column]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:30:00Z
---

# Upstream: GameControl viewport follows its frame size

## Goal
A GameControl whose frame is resized at runtime scrolls and clamps by its new size, so a UI that docks a window beside the map (BG2-style column) can show the area up to its edge.

## Context
- Found by portrait-column-hides-area-edge (2026-12-10). In 0.9.5 and on `ship`, `GameControl::viewport` is set from `frame.size` only in the constructor (`core/GUI/GameControl.cpp:116`) and rescaled in `ScaleViewport`. GameControl has no `SizeChanged` override, so `MoveViewportTo` (`:1740`) keeps clamping with the old width, with a hard-coded 64 px overflow past the east and west edges.
- Only worth doing if the user picks option (a) in the parent task. Players get it only with a GemRB release that has it (we never ship our own GemRB).

## Why it matters
Without it, the portrait column hides the last 86 px of every area's east edge, including edge exits such as D2RG01 Exit0.

## Approach
Override `SizeChanged` in GameControl to resize `viewport` (keeping the scale) and re-clamp the origin. Verify it on a stock setup through the real path (a BG2 or EE window docked beside a resized GameControl). Then open an upstream issue and PR, following `.okf/reference/gemrb-upstream-mrs.md`.

## Done when
The PR is open upstream, and a GameControl resized from GUIScript scrolls to the area edge on a `ship` build.
