---
type: task
title: 'Submit upstream GemRB PR: GlobalTimer::DoFadeStep FadeFromColor underflow and Update startTime'
description: 'Rebase pr-fadefromcolor-underflow onto upstream/master, push to origin, open the GitHub issue and PR on gemrb/gemrb.'
status: draft
task_state: needs-user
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
- Branch: `pr-fadefromcolor-underflow` (2 signed commits on `upstream/master` `26e6e4401`):
  - `3751e2567` `GlobalTimer::DoFadeStep: clamp fadeFromCounter instead of fadeToCounter`
  - `b24d77387` `GlobalTimer::Update: update startTime while fading or shaking`
- Checks: `clang-format` 17 clean (empty `<replacements>`), `tools/upstream_check.py lint` 0 findings, `ctest` 283/283 passed, verified before/after on stock BG:EE.
- Draft texts:
  - Issue: `D:\Downloads\gemrb\pr-text\issue-fadefromcolor-underflow.md`
  - PR: `D:\Downloads\gemrb\pr-text\pr-fadefromcolor-underflow.md`

## Steps for the user (PowerShell)
1. Rebase onto current `upstream/master` and push:
   ```powershell
   cd D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow
   git fetch upstream
   git rebase upstream/master
   git push -u origin pr-fadefromcolor-underflow
   ```
2. Open the issue on `gemrb/gemrb` from `D:\Downloads\gemrb\pr-text\issue-fadefromcolor-underflow.md`, fill in `#<issue>` in `pr-fadefromcolor-underflow.md`, open the PR, and update `#<number>` in the issue body.
