---
type: task
title: 'PR #2596: round the logical pointer position (1 px drift per round trip)'
description: 'The --fg probe after review round 2 showed the pointer creeping 1 px up-left per fullscreen round trip: the logical point was truncated. Round it with std::lround, amend, rebuild, reprobe.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: [/tasks/upstream-fullscreen-cursor-review2.md]
touches: [gemrb-wt/pr-upstream-fullscreen-cursor]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T22:00:00Z
---

# PR #2596: round the logical pointer position

Found by the optional `--fg` probe of [upstream-fullscreen-cursor-review2-submit](/tasks/upstream-fullscreen-cursor-review2-submit.md), which the user ran before pushing (2026-12-03).

## Finding
`tools/gemrb_fullscreen_probe.py <install> 800x600 2 --cursor=100,500 --fg` (5120x1440, demo game): going fullscreen kept the game point, but each return to windowed lost 1 px: (100,500) -> (99,499) -> (98,498). Fullscreen scales by 2.4 (1440/600), which a float does not hold exactly, so `SDL_RenderWindowToLogical` gives 99.99... for 100 and `static_cast<int>` truncated it; SDL's own logical-to-window step truncates too, which compounds it.

## Fix
`mouseWarpPos = Point(std::lround(logicalX), std::lround(logicalY));` plus `#include <cmath>` in `SDL20Video.cpp` (GemRB already builds `Point`s from `std::lround` in `PathFinder.cpp`; its "don't use lround" comments are about hot loops, this runs once per switch). Amended into the single commit: head `39058288f` (signed). clang-format 17 clean, `upstream_check.py lint` 0 findings, MSVC build without new warnings in the file.

## Result
The user reran the `--fg` probe: `game (100, 500)` on all five lines (start, two fullscreen, two windowed). Reply text in `D:\Downloads\gemrb\pr-text\review-replies-2594-2596.md` mentions the rounding; the push script's lease (`b98d1add4`) is unchanged.
