---
type: task
title: 'Submit upstream GemRB PR: GlobalTimer::DoFadeStep FadeFromColor underflow and Update startTime'
description: 'Rebase pr-fadefromcolor-underflow onto upstream/master, push to origin, open the GitHub issue and PR on gemrb/gemrb.'
status: draft
task_state: done
priority: 4
size: S
parent: upstream-fadefromcolor-underflow
depends_on: [/tasks/upstream-fadefromcolor-underflow.md]
touches: []
tags: [upstream, gemrb, pr-submit]
generated:
  by: antigravity/gemini
  at: 2026-12-07T09:25:00Z
---

# Submit upstream GemRB PR: `pr-fadefromcolor-underflow`

## Ready for push & submission
- Worktree: `D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow`
- Branch: `pr-fadefromcolor-underflow` (2 signed commits, rebased 2026-12-07 on `upstream/master` `6e16a31c2`):
  - `f4e67e85a` `GlobalTimer::DoFadeStep: clamp fadeFromCounter instead of fadeToCounter`
  - `3100e2517` `GlobalTimer::Update: update startTime while fading or shaking`
- **Re-verified (Claude, 2026-12-07).** The first verification's probe (`build/fade_probe.py`, lost; its log was left as `GemRB.log` in the BG:EE folder) made its frame hitches with `time.sleep` in a GUI timer and timed fades by `GetGameTime()` seconds, so it did not count. New test: `tools/gemrb_fade_bgee_test.py` (only shipped actions on stock BG:EE, times the fade until the next action of Player1's queue runs):
  - `pace`: `FadeFromColor([60.0],0)` 0.885-0.893 s on master (`gemrb-build/fade-before-install`), 4.219-4.237 s on the branch.
  - `load:AR0700:4` (`LeaveAreaLUA` to an unloaded area, its load a real ~0.38 s frame, then `FadeFromColor([4.0],0)` as CH1CUT04 / CUTSKIP1 use): master froze 6/6 (and 6/6 with 3 ticks), the branch ended 6/6 (and 6/6) after 0.38-0.45 s. With 5 and 20 ticks neither build froze on this PC (the load is shorter than the fade).
  - Stock BG:EE FadeFromColor lengths (all BCS): 4 ticks x2, 10 x6, 20 x27, 30 x9, 80 x4, 160 x2.
- Checks on the rebased branch: clang-format 17 clean on the changed lines, `upstream_check.py lint` 0 findings, unit tests 284/284 (`gemrb_build.py --only test`). `/code-review medium` on the branch: no bug added; 2 pre-existing findings (fade-to factor reset on `count > fadeToCounter`, `startTime` truncation drift) and 2 nits (`fadeOutFallback` not count-aware, stale "goto" comment), all outside this fix's scope.
- Commit messages and both drafts rewritten with these numbers.
- Draft texts:
  - Issue: `D:\Downloads\gemrb\pr-text\issue-fadefromcolor-underflow.md`
  - PR: `D:\Downloads\gemrb\pr-text\pr-fadefromcolor-underflow.md`

## Steps for the user (PowerShell)
1. Push (if `upstream/master` moved on, ask Claude to rebase and retest first):
   ```powershell
   git -C D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow push -u origin pr-fadefromcolor-underflow
   ```
2. Open the issue on `gemrb/gemrb` from `D:\Downloads\gemrb\pr-text\issue-fadefromcolor-underflow.md`, fill in `#<issue>` in `pr-fadefromcolor-underflow.md`, open the PR, and update `#<number>` in the issue body.

## Submitted (2026-12-07)
Submitted by the user 2026-12-07 (`pr-text\batch-2026-12-07b\submit.ps1`): issue https://github.com/gemrb/gemrb/issues/2652, PR https://github.com/gemrb/gemrb/pull/2653, open; PR head `3100e2517` = local branch; PR body starts `Fixes #2652`; the issue ends with `A fix is ready: PR #2653.` Recorded in [GemRB reference](/reference/gemrb-reference.md).
