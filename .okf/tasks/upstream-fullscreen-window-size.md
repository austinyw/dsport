---
type: task
title: 'Upstream PR: window shrinks after leaving fullscreen'
description: 'Each fullscreen->windowed switch (Ctrl+F) shrinks the GemRB window by its frame size (16x14 px on Windows). Fix SDL20VideoDriver::SetFullscreenMode to restore the windowed size and submit it to gemrb/gemrb.'
status: draft
task_state: needs-user
priority: 2
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-fullscreen-window-size]
tags: [gemrb, upstream, display]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Upstream PR: window shrinks after leaving fullscreen

**Needs the user (2026-12-01):** every upstream MR/PR task waits for the user (user instruction): the user decides when and whether it is offered to GemRB and submits it. Workers must not take it.


## Goal
Toggling fullscreen any number of times leaves the window at its original size, in an upstream GemRB PR.

## Context
- Seen on the harness desktop and confirmed by the user on their monitor (2026-12-01): "that is unacceptable. It will need to be fixed."
- `gemrb/plugins/SDLVideo/SDL20Video.cpp`, `SetFullscreenMode`: with no custom fullscreen size it only calls `SDL_SetWindowFullscreen(window, 0)` and never restores the size; SDL then gives back a window whose client area is the old outer size. The soft-fullscreen branch already calls `SDL_SetWindowSize(window, screenSize.w, screenSize.h)`; doing the same (and re-centring) after leaving desktop fullscreen is the likely fix. Check GemRB master first: it may be fixed already.
- No cfg key or GUIScript call avoids it: it needs an engine change.
- Work in a worktree of `..\gemrb` branched from upstream master ([gemrb-folder-layout](/tasks/gemrb-folder-layout.md)); follow [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).
- Submitting is outward-facing and goes out under the user's name: confirm with the user before opening the PR.
- Until upstream releases it, the fix only reaches the game through our own build ([ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)).
- Upstream status: No open PR or master commit since b33f0e7 touches the fullscreen code; the 2026 `Video.cpp` commits are elsewhere (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Done when
Tested in-game on our build (scenario `fullscreen_toggle`: window size unchanged after the round trips), PR open on github.com/gemrb/gemrb, link recorded in [GemRB reference](/reference/gemrb-reference.md).
