---
type: task
title: 'Upstream PR: cursor lands outside the game after a fullscreen switch'
description: 'After Ctrl+F (either direction) the OS cursor is left outside the game picture (beside the window, or in the fullscreen black bars), so the view edge-scrolls for seconds. Keep the cursor over the same game point across the switch and submit it to gemrb/gemrb.'
status: draft
task_state: needs-user
priority: 2
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-fullscreen-cursor]
tags: [gemrb, upstream, display, input]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Upstream PR: cursor lands outside the game after a fullscreen switch

**Needs the user (2026-12-01):** every upstream MR/PR task waits for the user (user instruction): the user decides when and whether it is offered to GemRB and submits it. Workers must not take it.


## Goal
After a fullscreen switch the mouse pointer is over the same game point it was before (or the centre), and the view does not scroll by itself.

## Context
- Reported by the user (2026-12-01, 5120x1440 monitor, 1024x768 game): "it then puts my mouse cursor way off to the side, causing seconds of scrolling before i can recover. This happens when I switch in either direction."
- Cause (from source): `SDL20VideoDriver::SetFullscreenMode` does not move the cursor. Going fullscreen, the 4:3 picture is pillarboxed in the middle of 5120 px, so a pointer that was over the window can end up in a black bar, which maps to the screen edge and edge-scrolls. Going windowed, the pointer can end up outside the window.
- Likely fix: remember the pointer's game coordinates before the switch and `SDL_WarpMouseInWindow` to the same game point after it (window events settle asynchronously: may need to warp on the resize event). Check GemRB master first.
- Our side, no engine change: [cfg-gui-enhancements](/tasks/cfg-gui-enhancements.md) stops edge scrolling while the pointer is outside the window (windowed only).
- Work in a worktree of `..\gemrb` from upstream master; [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). Confirm with the user before opening the PR.
- Upstream status: No open PR or master commit since b33f0e7 touches the fullscreen code (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Done when
Tested in-game on our build (the user checks both directions on their monitor), PR open on github.com/gemrb/gemrb, link recorded in [GemRB reference](/reference/gemrb-reference.md).
