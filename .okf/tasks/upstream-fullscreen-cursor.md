---
type: task
title: 'Upstream PR: cursor lands outside the game after a fullscreen switch'
description: 'After Ctrl+F (either direction) the OS cursor is left outside the game picture (beside the window, or in the fullscreen black bars), so the view edge-scrolls for seconds. Keep the cursor over the same game point across the switch and submit it to gemrb/gemrb.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-upstream-fullscreen-cursor, gemrb-wt/test-upstream-fullscreen-cursor, tools/gemrb_fullscreen_probe.py]
tags: [gemrb, upstream, display, input, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Upstream PR: cursor lands outside the game after a fullscreen switch

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.


## Goal
After a fullscreen switch the mouse pointer is over the same game point it was before (or the centre), and the view does not scroll by itself.

## Context
- Reported by the user (2026-12-01, 5120x1440 monitor, 1024x768 game): "it then puts my mouse cursor way off to the side, causing seconds of scrolling before i can recover. This happens when I switch in either direction."
- Cause (from source): `SDL20VideoDriver::SetFullscreenMode` does not move the cursor. Going fullscreen, the 4:3 picture is pillarboxed in the middle of 5120 px, so a pointer that was over the window can end up in a black bar, which maps to the screen edge and edge-scrolls. Going windowed, the pointer can end up outside the window.
- Likely fix: remember the pointer's game coordinates before the switch and `SDL_WarpMouseInWindow` to the same game point after it (window events settle asynchronously: may need to warp on the resize event). Check GemRB master first.
- Our side, no engine change: [cfg-gui-enhancements](/tasks/cfg-gui-enhancements.md) stops edge scrolling while the pointer is outside the window (windowed only).
- Work in a worktree of `..\gemrb` from upstream master; [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md). The user opens the PR.
- Upstream status: No open PR or master commit since b33f0e7 touches the fullscreen code (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Status (2026-12-01): fix committed, needs the user
- **Fix:** commit `b06153845` (signed) on `pr-upstream-fullscreen-cursor` (worktree `gemrb-wt\pr-upstream-fullscreen-cursor`, from `upstream/master` 1900789bd), ready to push to `origin` (`austinyw/gemrb`). `SetFullscreenMode` remembers the pointer's game point (a pointer in a black bar is sent to the centre) when the pointer is inside the window; the `SDL_WINDOWEVENT_SIZE_CHANGED` handler warps it back with `SDL_RenderLogicalToWindow` + `SDL_WarpMouseInWindow`. SDL >= 2.0.18 only (both parts under `SDL_VERSION_ATLEAST(2, 0, 18)`).
- **Pitfall found:** the first version gated on `SDL_GetMouseFocus() == window`, which read false while the pointer was over the window (debug log: focus false, pointer events arriving), so it warped only sometimes. Now it compares `SDL_GetGlobalMouseState` with the window rectangle.
- **Edge clamp dropped:** the first try clamped a black-bar pointer to the nearest screen edge. That edge is the edge-scroll zone, so the view scrolled after the switch (the very symptom) and `fullscreen_toggle` failed every time (the first click after the toggles missed the statue). The centre fixes both.
- **Probe** (`tools/gemrb_fullscreen_probe.py <install> 800x600 2 --cursor=100,500 --cursor-full=-200,300 --fg`, demo game, 5120x1440): game (100,500) stays (100,500) going fullscreen; a pointer moved to the black bar (game -200,300) landed on game (0,300) after going windowed with the edge-clamp version; the centre version was not probed with `--fg` (the user was using the mouse), so the black-bar case is checked only by `fullscreen_toggle`. Baseline without the fix: (100,500) jumps to (278,385), and windowed leaves the pointer 1000 px left of the window. Two later `--fg` runs were spoiled by the real mouse moving (the "moved to" point did not match); the last clean run was on the same logic before the `#if` guard was widened.
- clang-format 17.0.6 clean; unit tests passed on the earlier version of the commit (193, 2 VFS failures also on the sibling build: [gemrb-ctest-local](/tasks/gemrb-ctest-local.md)).
- **Dark Sun suite** on the 0.9.5 backport `9f3bb823d` (`gemrb-wt\test-upstream-fullscreen-cursor`, install `gemrb-build\test-upstream-fullscreen-cursor-install`): 83/83 pass (with the edge-clamp version `fullscreen_toggle` failed every time, see above).

### PR text (draft)
Title: `SDL20VideoDriver: keep the pointer in place on fullscreen switches`

> Toggling fullscreen (Ctrl+F) resizes the window, which changes the scaling and letterboxing of the logical screen, but the OS pointer stays where it was on the desktop. On a wide monitor it ends up in a letterbox bar or beside the window, where it maps to the screen edge, so the view edge-scrolls for seconds.
>
> Now, if the pointer is over the window when switching, it is warped back onto the same logical point once the window reports its new size (a pointer in a letterbox bar goes to the centre: on the edge it would scroll). Needs SDL 2.0.18 (`SDL_RenderLogicalToWindow`); older SDL behaves as before.
>
> Tested on Windows 10, SDL 2.0.22, 5120x1440 monitor, demo game at 800x600: the pointer stays on the same game point in both directions.

### Open questions for the user
1. **Adversarial review still owed:** unattended workers may not run `/code-review medium`. Run it on `pr-upstream-fullscreen-cursor` in an interactive session (or say to skip it).
2. Check in-game on your monitor, both directions (also from a black bar: the pointer should land in the centre), with the backport install `D:\Downloads\gemrb\gemrb-build\test-upstream-fullscreen-cursor-install` (Dark Sun) or the master install `...\pr-upstream-fullscreen-cursor-install` (demo).
3. Then push `pr-upstream-fullscreen-cursor` to `origin` and open the PR with the text above; [upstream-fullscreen-cursor-submit](/tasks/upstream-fullscreen-cursor-submit.md) records the link.

## Done when
Tested in-game on our build (the user checks both directions on their monitor), PR open on github.com/gemrb/gemrb, link recorded in [GemRB reference](/reference/gemrb-reference.md).

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-fullscreen-cursor-submit](/tasks/upstream-fullscreen-cursor-submit.md). Any "for the user" steps above that are review or checks now belong here.
- Decide the `mouseWarpPending` case (stays set when a switch causes no `SIZE_CHANGED`; clear it, e.g. on the next mouse motion), amend, and redo the 0.9.5 backport cherry-pick on `test-upstream-fullscreen-cursor`. The `--fg` centre-case probe moves the real mouse: leave it to the user (in the -submit task).
- rebase `pr-upstream-fullscreen-cursor` on current `upstream/master` (it is on 1900789bd or a6e366082), rebuild with `tools/gemrb_build.py`, rerun the test above; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-fullscreen-cursor.md` / `pr-fullscreen-cursor.md` (from the draft below, if any); then set this task `done`.

## Result (2026-12-02): done, ready to push
- **Branch** `pr-upstream-fullscreen-cursor`, one signed commit `e38ace9d6` on `upstream/master` a6e366082 (+42/-1 in `SDL20Video.cpp`/`.h`). Backport `test-upstream-fullscreen-cursor` `8d96e16b4` on 0.9.5 (same +/- lines, checked). Texts: `D:\Downloads\gemrb\pr-text\issue-fullscreen-cursor.md`, `pr-fullscreen-cursor.md`. The push is [upstream-fullscreen-cursor-submit](/tasks/upstream-fullscreen-cursor-submit.md).
- **Changed since b06153845:**
  - The logical point now comes from `SDL_RenderWindowToLogical` on the real pointer position, not from `EventMgr::MousePos()`. With `Fullscreen=1`, `Interface.cpp` switches right after creating the window, before any mouse event, so the pointer would have been warped to game (0,0), the scrolling corner.
  - `/code-review medium` found the warp firing too early (several resize steps, e.g. X11) and a flag that could stay set (no size change, e.g. Android). Fix: the warp follows every `SIZE_CHANGED` for 500 ms after the switch (`SDL_TICKS_PASSED` on the event timestamp). This settles the `mouseWarpPending` question.
  - Rounding: the float coordinates are checked before the cast, so −0.4 no longer counts as inside the picture.
  - Not changed: a pointer outside the window when going fullscreen (it may be on another monitor), and Wayland/mixed-DPI coordinates (on Wayland SDL can't warp the pointer, so nothing changes).
- **Tested:**
  - `--fg` probe, with the user's OK (5120x1440, demo 800x600, game coordinates):
    - master: (100,500) → fullscreen (−625,208); bar (−200,300) → windowed (1145,737) → fullscreen (707,478).
    - fix: (100,500) → (100,500); bar → windowed (399,300); → fullscreen (399,300).
  - Dark Sun `harness.py --all -j3` on the backport: 106/106 (`fullscreen_toggle` passes; `search_flag` passed only on its rerun, an unrelated start-point flake, filed as [search-flag-start-flaky](/tasks/search-flag-start-flaky.md)).
  - clang-format 17 on the changed lines: 0 replacements; `git diff --check` clean; `upstream_check.py lint` 0.
  - No upstream issue or PR on this found (`gh search`). Open PR #2580 also edits `SDL20Video.cpp`, but only `GetScreenshot`.
- **Not tested:** the `Fullscreen=1` startup case (the probe places the cursor only after the window exists), Linux/macOS.

