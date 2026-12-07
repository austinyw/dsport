---
type: task
title: 'Record the upstream PRs submitted 2026-12-07: gear palette shift and text action parameter'
description: 'The user submitted pr-gear-palette-shift and pr-text-action-param-overrun with pr-text\batch-2026-12-07\submit.ps1; check both on GitHub, record the links and close the prep and -submit tasks.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-gear-palette-shift.md, .okf/tasks/upstream-gear-palette-shift-submit.md, .okf/tasks/upstream-text-action-param-overrun.md, .okf/tasks/upstream-text-action-param-overrun-submit.md, .okf/tasks/upstream-pr-submit-1207.md]
tags: [gemrb, upstream]
verify_none: 'docs and board only: no build input, scenario or run tool changed'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T08:00:00Z
---

# Record the upstream PRs submitted 2026-12-07

**Opened (agent, 2026-12-07):** the user asked for the PRs ready to push bundled into one script, ran it, and pasted its summary.

## Result
- **Script:** `D:\Downloads\gemrb\pr-text\batch-2026-12-07\submit.ps1` (built from the 2026-12-04 batch; preflight checks each branch is at its verified commit, signed, and still merges into a freshly fetched upstream/master).
- **Rebase on the way:** the first dry run stopped: `pr-gear-palette-shift` no longer merged into master `26e6e4401`. The only conflict was the test list in `gemrb/CMakeLists.txt`, where #2630 added `Test_Game.cpp` on the line this branch adds `Test_CharAnimations.cpp`. Rebased, kept both (alphabetical): `d8e700aa6` -> `282f8c040` (signed `G`; same 3 files, 50 lines added; fix and test unchanged). `gemrb_build.py --only build` ok, `--only test` 284 passed, 0 failures (`CharAnimationsTest.GearPartsUseTheirOwnColorBytes` and #2630's `GameTest.GetPCOnlyAliveSkipsDeadPCs` OK; the 2 old VFS failures are gone since #2626). The BG:EE in-game check stays the one on `d8e700aa6` (fix code identical).
- **Checked on GitHub after submitting** (`gh pr view` / `gh issue view`):
  - PR https://github.com/gemrb/gemrb/pull/2649 open, head `pr-gear-palette-shift` `282f8c040`; issue https://github.com/gemrb/gemrb/issues/2648 open, ends `A fix is ready: PR #2649.`, image attached.
  - PR https://github.com/gemrb/gemrb/pull/2651 open, head `pr-text-action-param-overrun` `90042dcb5`; issue https://github.com/gemrb/gemrb/issues/2650 open, ends `A fix is ready: PR #2651.`
- Recorded in [GemRB reference](/reference/gemrb-reference.md); [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md), [upstream-text-action-param-overrun](/tasks/upstream-text-action-param-overrun.md) and their `-submit` tasks set `done`.
