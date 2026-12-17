---
type: task
title: 'Push and open the PR: Upstream: GameControl viewport follows its frame size'
description: 'The user pushes pr-gamecontrol-viewport-size and opens the issue and PR prepared by upstream-gamecontrol-viewport-follows-frame; a short session records the links.'
status: draft
task_state: rejected
parent: upstream-gamecontrol-viewport-follows-frame
priority: 3
size: XS
depends_on: [/tasks/upstream-gamecontrol-viewport-follows-frame.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Push and open the PR: Upstream: GameControl viewport follows its frame size

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-gamecontrol-viewport-follows-frame](/tasks/upstream-gamecontrol-viewport-follows-frame.md) prepared the commit and texts.

## Goal
The PR for `pr-gamecontrol-viewport-size` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Why it matters
Port reason: the DS UI docks a BG2-style portrait column beside the map; with this fix in a GemRB release, the column can shrink the GameControl so the area's east strip (edge exits such as D2RG01 Exit0) stays reachable without hiding the column (parent: portrait-column-hides-area-edge).

## Steps
1. Rebase `pr-gamecontrol-viewport-size` (worktree `D:\Downloads\gemrb\gemrb-wt\pr-gamecontrol-viewport-size`) onto current `upstream/master`, push it to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-gamecontrol-viewport-size.md`, then the PR from `pr-gamecontrol-viewport-size.md` with `Fixes #<issue>` (and the issue's last line with the PR number).
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.

## Status (2026-12-11, worker check)
Still waiting on the user (step 1). Checked: `git ls-remote https://github.com/austinyw/gemrb.git refs/heads/pr-gamecontrol-viewport-size` returns nothing (not pushed); `gh pr list` / `gh issue list -R gemrb/gemrb --author austinyw` show no viewport PR or issue (latest are #2677/#2676). The local branch is ready: `4334fe40f GameControl::SizeChanged: resize the viewport with the frame`, 1 ahead of `upstream/master`; drafts `issue-gamecontrol-viewport-size.md` and `pr-gamecontrol-viewport-size.md` are in `D:\Downloads\gemrb\pr-text\`.

## Status (2026-12-12, user review round)
The user asked for the `ScaleViewport` follow-ups from the review (origin not re-clamped, listener not moved) to go in before submitting. Folded into the one commit: `d71ff2169 GameControl: resize the viewport with the frame, clamp it after resize and zoom` (signed `G`). New `RefitViewport` runs after `SizeChanged` and `ScaleViewport`; the clamp moved out of `MoveViewportTo` into `ClampViewportOrigin`.
- `tools/gemrb_viewport_size_test.py` now also grows the frame back (logged with no scroll) and has `VP_ZOOM=1000 VP_ZOOMOUT=1` (BG:EE, `ZoomLock(TRUE)` at the east edge); the classic games moved to `E:\games`. Matrix in `build/vp_matrix3.log` (main checkout).
- Grow, all six games: origin back to the full-width clamp (BG1/BG:EE 4384, BG2 4192, IWD 3104, IWD2 2464, PST 3616). Zoom 25% -> 100% at the east edge on BG:EE AR2600: master origin 4684 (364 px past the edge), fix 4384 (edge + 64). Shrink results unchanged from the first round.
- clang-format 17 clean, `upstream_check.py lint` 0 findings, unit tests 284 passed. PR text updated (title and the refit paragraph); the issue text is unchanged.
- Not measured: the audio listener (the test runs with `AudioDriver=none`).
- `/code-review medium` on `d71ff2169`: 3 findings, no code change. (1) `WillDraw` clips the zoomed draw by screen size x scale: not a mismatch, `DrawSelf` draws `area->DrawMap(viewport, ...)`, and the clip only bounds the game window's scale buffer. (2) `GlobalTimer::currentVP` goes stale when the refit moves the origin during a pan: master's `ScaleViewport` already moves the origin (`Region::Scale`/`Unscale`) without telling the timer, and `DoStep` clamps through `MoveViewportTo`, so the next step lands on the same point either way. (3) A zoom during a screen shake re-clamps a shaken origin once; master's zoom also moves the origin, and the shake goes on from there.

## Rejected (user, 2026-12-12)
Not sent. The port does not need it: for [portrait-column-hides-area-edge](/tasks/portrait-column-hides-area-edge.md) the user chose (b) only on 2026-12-10 (a Python hide toggle for the column, "no upstream engine change"), and that shipped on 2026-12-11. No stock GUI script resizes the GameControl (grep of `GUIScripts` for `GetView("GC")`: only existence checks in `GUILOAD.py` / `GUIOPT.py`), so only a mod or the console hits the resize part; the zoom part (BG:EE zoom back in at the east edge shows up to 364 px of void until the next scroll) is cosmetic. Port-scope rule: neither needed nor critical. The branch `pr-gamecontrol-viewport-size` (d71ff2169) is kept locally, unpushed.
- Play-test note: BG:EE's GUI is drawn for 1024x768. At 800x600 GemRB clips every window to 0..688 x 0..516 (seen by the user, and in a hidden shot of stock master), so the PR text's BG:EE rows at 800x600 would have needed re-measuring at 1024x768. The launcher `gemrb-build\playtest-viewport\play.ps1` now uses 1024x768.
