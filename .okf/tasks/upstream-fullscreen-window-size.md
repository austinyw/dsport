---
type: task
title: 'Upstream PR: window shrinks after leaving fullscreen'
description: 'Each fullscreen->windowed switch (Ctrl+F) shrinks the GemRB window by 16x14 px on the user''s PC. Cause: WindowBlinds skins the window frame, and SDL restores the window by the unskinned frame size. Fix rebased on a6e366082, retested, reviewed; issue and PR texts ready for the -submit task.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb-wt/pr-upstream-fullscreen-window-size, tools/gemrb_fullscreen_probe.py]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T05:30:00Z
---

# Upstream PR: window shrinks after leaving fullscreen

**Upstream workflow (user decision, 2026-12-01):** do the change, test it, and commit it on `pr-<slug>` ready to push to `origin` (`austinyw/gemrb`), with the adversarial self-review in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Perfect commits"). Then set `needs-user`: the user pushes and opens the PR.


## Goal
Toggling fullscreen any number of times leaves the window at its original size, in an upstream GemRB PR.

**Result (2026-12-02, work done): ready for [upstream-fullscreen-window-size-submit](/tasks/upstream-fullscreen-window-size-submit.md).**
- `pr-upstream-fullscreen-window-size` rebased on upstream master `a6e366082` (no SDLVideo changes upstream in between): one signed commit `7618334c1`. The only change from `cb261da6d` is the code comment, reworded so it no longer claims SDL fails on every Windows ("SDL sizes the restored window by the frame Windows reports, so with a larger real frame (window skinners) it would shrink"), in line with the commit message.
- clang-format 17 on the changed lines: no replacements. `tools/upstream_check.py lint`: 0 findings.
- Built into `gemrb-build\pr-fsws-retest-install`, **not** `pr-upstream-fullscreen-window-size-install`: the [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md) worker was running `harness.py --all` on that install (its task names it as "the master build"), so its install step failed on a locked `SDLVideo.dll` and was left alone (the DLL there is still the `cb261da6d` build: same code, only the comment differs).
- Probe rerun (hidden desktop, demo, 800x600): PR build 800x600 after 5 round trips, 976x650 resized window after 2, maximized stays maximized, `--startfull` 800x600 after 3. Master+cursor baseline (`pr-upstream-fullscreen-cursor-install`): 720x530 and 944x622, as before. **Evidence for question 1:** in one baseline run WindowBlinds did not skin the window (real frame = reported 4/32/4/4) and master kept 992x664 exactly over 2 round trips: the shrink comes only from the skinned frame. Added to the issue text.
- `/code-review medium` on the branch: 5 possible issues, none confirmed, no code change. (1) Maximized flag maybe unset right after the restore: the probe shows a maximized window stays maximized; the Win32 switch is synchronous. (2) Monitor/DPI change while fullscreen: SDL's own restore uses the same stale size, no worse than master. (3) Minimized window: Ctrl+F cannot reach one; skipping there would bring the shrink back. (4) Unconditional `SDL_SetWindowSize` on stock Windows: same size is a no-op apart from one extra `SIZE_CHANGED` event (#2596 warps the pointer onto the same point there). (5) Size saved before success: `fullscreen` only turns true on success.
- Upstream search (`gh`, 2026-12-02): no open issue or PR on the window shrink; only our own #2595/#2596 (pointer). With #2596 the `.cpp` auto-merges, `SDL20Video.h` conflicts trivially (both add a member at the same place): whichever is merged second gets a rebase. Said in the PR text.
- Texts: `D:\Downloads\gemrb\pr-text\issue-fullscreen-window-size.md`, `D:\Downloads\gemrb\pr-text\pr-fullscreen-window-size.md` (video backend from `CMakeCache.txt`: SDL2, `OPENGL_BACKEND=OpenGL`).

**Earlier result (2026-12-02): route (b), submit it.** The user: "yes it is worth an upstream MR." Question 1 (does the shrink go away without WindowBlinds) was not answered, so the PR text keeps the honest WindowBlinds description. Next: [upstream-fullscreen-window-size-submit](/tasks/upstream-fullscreen-window-size-submit.md), route (b).

Result (2026-12-01): the fix works and is committed, but the shrink is very likely not a stock-Windows bug: it comes from WindowBlinds on this PC. Not handed over as a ready PR; the user decides below.

## Needs the user (2026-12-01)
**What was found.** Stardock WindowBlinds is loaded into `gemrb.exe` on this PC (`WBLIND64.dll`, `wbhelp64.dll`; service `WBSrv`) and draws a larger window frame than Windows reports: the real frame is 12/36/12/14 px (left/top/right/bottom), `AdjustWindowRectEx` reports 4/32/4/4. When SDL 2.0.22 leaves desktop fullscreen it sizes the restored window by the reported frame (`WIN_SetWindowFullscreen` in `SDL_windowswindow.c`), so the client area comes back 16x14 px smaller and 8x4 px further right/down. That difference is exactly the shrink the harness and the user saw. On a PC without a window skinner the two frames are the same and SDL's restore should be exact, so GemRB's maintainers will most likely not be able to reproduce the bug. This was not checked on a stock Windows: none is available here.

**Questions.**
1. Does the shrink go away without WindowBlinds? Add `gemrb.exe` to WindowBlinds' per-application exclusions (or pause WindowBlinds), start the game, press Ctrl+F a few times. If the window keeps its size, that is also the fix for your own play, with no engine change.
2. Then choose:
   - **(a) No upstream PR (recommended if 1 confirms it).** The first PR to GemRB should not be a workaround for a third-party skinner that maintainers cannot reproduce. Close this task and [upstream-fullscreen-window-size-submit](/tasks/upstream-fullscreen-window-size-submit.md).
   - **(b) Submit it anyway** as a small robustness fix, with the honest description below. Risk: closed as "not a GemRB bug".
   - **(c) Keep it only in our own build** ([ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)) for players who run a skinner. The 0.9.5 backport is on branch `test-fullscreen-window-size`.
3. If the shrink is still there without WindowBlinds, say so: then it is a real SDL/Windows bug, the commit message needs a new first paragraph, and (b) becomes the clear choice.

**FYI.**
- The fix only restores the size. With WindowBlinds the window still moves 8x4 px per round trip (with and without the fix). Also restoring the position was tried and dropped: `SDL_SetWindowPosition` only took effect on every second round trip.
- A newer SDL was not tested: both local SDL2.dll copies are 2.0.22, and running a downloaded 2.32.10 was blocked by the permission classifier. The restore code path would need the same check.
- The sibling PR [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md) edits the same function: whichever is merged second needs a rebase.
- `/code-review medium` and the final PR text review were not run; they wait in [upstream-fullscreen-window-size-submit](/tasks/upstream-fullscreen-window-size-submit.md) for the answer.

## What is ready
- Branch `pr-upstream-fullscreen-window-size` in `D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-window-size`, one signed commit `cb261da6d` on `upstream/master` 1900789bd: `SDL20VideoDriver: keep the window size when leaving fullscreen` (15 lines in `SDL20Video.cpp`/`.h`, Windows only: remember the window size when entering desktop fullscreen, `SDL_SetWindowSize` after leaving unless maximized). Not pushed.
- Build `gemrb-build\pr-upstream-fullscreen-window-size-install` is that commit. clang-format (19.1.5, the only one installed; CI uses 17) leaves the changed lines alone.
- Tested on the master build with GemRB's demo game and real Ctrl+F presses (`tools/gemrb_fullscreen_probe.py`, hidden and visible desktop give the same numbers):

| case | without the fix | with the fix |
|---|---|---|
| 800x600, 5 round trips | 720x530 | 800x600 |
| window resized to 976x650, 2 round trips | 944x622 | 976x650 |
| maximized | stays maximized | stays maximized |
| `Fullscreen=1`, then 3 times to windowed | 752x558 | 800x600 |

  "Without" is `gemrb-build\pr-upstream-fullscreen-cursor-install` (master plus the cursor fix only).
- Tested on 0.9.5 with Dark Sun (branch `test-fullscreen-window-size`, the same change without the `#ifdef`): scenario `fullscreen_toggle` ends with a 1280x720 window instead of 1200x650, 82/82 scenarios pass.
- GemRB's unit tests: 6 of 7 ctest entries pass. `Test_gemrb_core` does not start under ctest and has 2 failing VFS tests when run by hand, the same on the build without this change: [gemrb-ctest-local](/tasks/gemrb-ctest-local.md).
- Dark Sun does not start on a master build (crash while loading `classes.2da`), so the in-game check of the master build uses the demo: [ds-on-gemrb-master](/tasks/ds-on-gemrb-master.md).

## PR text draft (for choice b)
```
## Description
With a window skinner that draws a larger frame than Windows reports (seen with Stardock WindowBlinds on Windows 10:
real frame 12/36/12/14 px, AdjustWindowRectEx says 4/32/4/4), the window gets smaller on every fullscreen -> windowed
switch (Ctrl+F twice): SDL 2.0.22 sizes the restored window by the reported frame. An 800x600 window is 720x530 after
five round trips.

This remembers the window size when entering desktop fullscreen and sets it again after leaving (Windows only; a
maximized window is left to SDL). Tested with the demo on Windows 10, SDL 2.0.22: 800x600 stays 800x600 after five
round trips; a resized window, a maximized one and Fullscreen=1 keep their size too. Not tested with a newer SDL or
without the skinner, where I expect no change in behaviour. The window still moves by the frame difference (8x4 px)
per round trip; I left that alone.

AI assistance: the change and its tests were written with Claude Code; I have read and understood them.

## Checklist
- [x] Commit messages are descriptive and explain the rationale for changes
- [x] I used the same coding style as the surrounding code
- [x] I have tested the proposed changes
- [ ] I extended the documentation, if necessary
- [ ] The proposed change builds also on our build bots (check after submission)
```

## Context
- Seen on the harness desktop and confirmed by the user on their monitor (2026-12-01): "that is unacceptable. It will need to be fixed."
- `gemrb/plugins/SDLVideo/SDL20Video.cpp`, `SetFullscreenMode`: with no custom fullscreen size it only calls `SDL_SetWindowFullscreen(window, 0)` and never restores the size. The soft-fullscreen branch already calls `SDL_SetWindowSize(window, screenSize.w, screenSize.h)`.
- No cfg key or GUIScript call avoids it: it needs an engine change (or the WindowBlinds exclusion).
- Work in a worktree of `..\gemrb` branched from upstream master ([gemrb-folder-layout](/tasks/gemrb-folder-layout.md)); follow [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).
- Submitting is outward-facing and goes out under the user's name: the user pushes and opens the PR.
- Until upstream releases it, the fix only reaches the game through our own build ([ship-own-gemrb-build](/tasks/ship-own-gemrb-build.md)).
- Upstream status: No open PR or master commit since b33f0e7 touches the fullscreen code; the 2026 `Video.cpp` commits are elsewhere (check 2026-12-01, [check-gemrb-prs](/tasks/check-gemrb-prs.md)).

## Done when
The user has answered the questions above. If (b): PR open on github.com/gemrb/gemrb, link recorded in [GemRB reference](/reference/gemrb-reference.md) (task [upstream-fullscreen-window-size-submit](/tasks/upstream-fullscreen-window-size-submit.md)).

## Reshaped (2026-12-02): open work task
Per the two-task shape in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what", user decision 2026-12-02): this task does everything Claude can do, including the owed `/code-review medium` (unattended workers may now run it, at medium only); the push and PR are [upstream-fullscreen-window-size-submit](/tasks/upstream-fullscreen-window-size-submit.md). Any "for the user" steps above that are review or checks now belong here.
- The user chose (b), a PR (2026-12-02): rerun the probe cases after the rebase; update the commit message if the user saw the shrink without WindowBlinds (see the -submit task).
- rebase `pr-upstream-fullscreen-window-size` on current `upstream/master` (it is on 1900789bd or a6e366082), rebuild with `tools/gemrb_build.py`, rerun the test above; clang-format 17 on the changed lines (`D:\Downloads\gemrb\tools-cf17\clang_format\data\bin\clang-format.exe`, see the conventions); `/code-review medium` on the branch (commit first) and fix the real findings; `tools/upstream_check.py lint` exit 0; search open upstream issues/PRs for the same fix (`gh`); write the issue and PR texts to `D:\Downloads\gemrb\pr-text\issue-fullscreen-window-size.md` / `pr-fullscreen-window-size.md` (from the draft below, if any); then set this task `done`.
