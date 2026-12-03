---
type: task
title: 'PR #2596 review round 2: mouse position as a Point'
description: 'Rebase #2596 onto master (it conflicts with the merged #2598) and, as lynx asks, make mouseX/mouseY a Point in SetFullscreenMode; amend, rebuild, retest. lynx also says the touch input concern needs no change.'
status: draft
task_state: open
priority: 3
size: XS
depends_on: []
touches: [gemrb-wt/pr-upstream-fullscreen-cursor]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# PR #2596 review round 2: mouse position as a Point

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md); the push is [upstream-fullscreen-cursor-review2-submit](/tasks/upstream-fullscreen-cursor-review2-submit.md).

## Context
- PR [#2596](https://github.com/gemrb/gemrb/pull/2596), branch `pr-upstream-fullscreen-cursor` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-cursor`), pushed head `b98d1add4` (round 1: window as a `Region`, `mouseWarpPos` invalid instead of a `mouseWarpPending` bool).
- lynx, inline on `SDL20Video.cpp`, 2026-12-03: "Ideally also mouseX/mouseY would be a Point, since you later construct it anyway."
- lynx on the "too mouse-centric" question, after looking at #2580 again: "I don't think you have to change anything." Nothing to do there.

- GitHub reports #2596 as conflicting (`mergeable_state: dirty`, 2026-12-03) since #2598 (window size, same `SetFullscreenMode` and `SDL20Video.h` members) was merged.

## Steps
0. `git -C D:\Downloads\gemrb\gemrb fetch upstream`, rebase `pr-upstream-fullscreen-cursor` onto `upstream/master` and resolve the conflict with the merged size fix (keep both sets of members and both blocks in `SetFullscreenMode`). Rebuild and rerun the fullscreen probe (`tools/gemrb_fullscreen_probe.py <install> 800x600 2 --cursor=100,500`, hidden desktop) to see size and cursor both still behave.
1. In `SDL20VideoDriver::SetFullscreenMode`: `Point mouse; SDL_GetGlobalMouseState(&mouse.x, &mouse.y);`, then `winRgn.PointInside(mouse)` and `mouse.x - winRgn.x`, `mouse.y - winRgn.y`.
2. clang-format 17 on the changed lines, `tools/upstream_check.py lint` exit 0, build (`tools/gemrb_build.py ... pr-upstream-fullscreen-cursor`), amend the single signed commit.
3. Draft the reply facts in `D:\Downloads\gemrb\pr-text\review-replies-2594-2596.md` and update `push-review-fixups.ps1` with the lease on `b98d1add4`.

## Done when
The amended commit builds and passes lint; reply facts and push command written; `task_state: done`.
