---
type: task
title: 'Window-position fix as its own PR (#2598 merged without it)'
description: 'PR #2598 was merged with only the window-size commit. Put the window-position commit on a new branch from upstream master, retest, and draft a new issue and PR.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [gemrb-wt/pr-upstream-fullscreen-window-position]
tags: [gemrb, upstream, display, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:40:00Z
---

# Window-position fix as its own PR (#2598 merged without it)

**Upstream workflow:** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md); the push is [upstream-fullscreen-window-position-submit](/tasks/upstream-fullscreen-window-position-submit.md).

## Context
- [upstream-fullscreen-window-position](/tasks/upstream-fullscreen-window-position.md) made commit `5e74316a8` "SDL20VideoDriver: keep the window place when leaving fullscreen" as a second commit on `pr-upstream-fullscreen-window-size`, meant for PR #2598. It was never pushed.
- PR [#2598](https://github.com/gemrb/gemrb/pull/2598) was merged on 2026-12-03 (merge `8c0c2a20a`) with only `7618334c1` (window size); issue #2597 is closed. lynx: "Alright, thanks!"
- The user's recheck on `test-fullscreen-both-install` passed (window keeps its size and place: [fullscreen-toggle](/tasks/fullscreen-toggle.md)), so the change itself is settled.
- Open PR #2596 (cursor) also changes `SetFullscreenMode` and `SDL20Video.h`: the second of the two to merge needs a rebase.

## Steps
1. `git -C D:\Downloads\gemrb\gemrb fetch upstream`, then a worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-window-position` on a new branch `pr-upstream-fullscreen-window-position` from `upstream/master`; cherry-pick `5e74316a8` (should apply on top of the merged size fix).
2. Commit message stands alone (no "second commit" wording); clang-format 17, `tools/upstream_check.py lint` exit 0, build with `tools/gemrb_build.py`, rerun the fullscreen probe on the hidden desktop (client area x,y unchanged after windowed round trips; compare with master).
3. `/code-review medium` on the branch (never another level), fix real findings.
4. Draft a new issue (the 8x4 px drift per round trip, on Windows with a window skinner such as WindowBlinds; refer to #2597/#2598) and a PR (`Fixes #<issue>`) in `D:\Downloads\gemrb\pr-text\` (`issue-fullscreen-window-position.md`, `pr-fullscreen-window-position.md`), AI assistance disclosed.

## Done when
Branch ready to push, texts written, `task_state: done`.

## Outcome (2026-12-03)
- Worktree `D:\Downloads\gemrb\gemrb-wt\pr-upstream-fullscreen-window-position`, branch `pr-upstream-fullscreen-window-position` from `upstream/master` (`5d6d54150`); `5e74316a8` cherry-picked cleanly onto the merged size fix and reworded to stand alone (refers to #2598, lines under 72): head `ffca9c81f`, signed. clang-format 17 clean on the changed lines, `upstream_check.py lint` 0 findings, `gemrb_build.py` ok. No `.okf/` path in the diff.
- Probe (hidden desktop, demo, client area top left): 800x600 2168,424 after each of 5 round trips; `--resize=1000x700` 2168,424 and 976x650 kept; `--startfull` 2168,424 every time; `--max` stays maximized. Before (master + size fix, same day on the cursor branch): 2168,424 -> 2176,428 -> 2184,432.
- `/code-review medium`: no change. Its three "important" findings are speculative: a display change while fullscreen (SDL 2.0.22 restores to its own saved windowed rect, so the correction only adds the 8x4 px it is meant to and is not worse than master), a stale `SDL_GetWindowPosition` (updated synchronously by `WM_WINDOWPOSCHANGED`; the probe lands exactly), mixed DPI (the toggle stays on one monitor; not testable here). The other two: a hypothetical path and pre-existing KMSDRM code.
- Merges with #2596's branch without conflicts (`git merge-tree`).
- Texts: `D:\Downloads\gemrb\pr-text\issue-fullscreen-window-position.md` (follow-up to #2597; skinner-only, stated plainly) and `pr-fullscreen-window-position.md` (video backend checkbox from `CMakeCache.txt`: SDL2 + OpenGL). The push command is in step 1 of the -submit task.
