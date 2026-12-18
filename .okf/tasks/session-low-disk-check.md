---
type: task
title: 'Tools: check free disk space before a claim or build, and free finished proof copies'
description: 'Worktrees filled D: to 0 GB and a long DS2 build failed at the end; warn or wait when space is low and delete copies nobody needs.'
status: draft
task_state: rejected
parent: items3d-wrong-gear-model
priority: 4
size: S
depends_on: []
touches: [tools/session.py, tools/build_game.py, tools/build_ds2.py, tools/harness.py]
tags: [tools, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Tools: check free disk space before a claim or build, and free finished proof copies

**Why:** on 2026-12-17 D: reached 0 GB free while six workers ran. The `.claude/worktrees` folders held about 92 GB (2.8-11 GB each), three dated 2026-12-12 to 12-16 among the larger ones (installer-gemrb-macos-brew-deps 7.1 GB, mac-gemrb-ship-build 4.3 GB, master-dialog-start 6.2 GB). A DS2 Stage A build failed with `OSError: [Errno 28]` while writing dialogs, and any other session's build could have failed the same way.

## Do
- `session.py start` and the builds check the free space first and stop with a clear message (or wait) below a limit.
- Delete `build/prove-base` (1.15 GB for DS1) when the gate passes, and a failed build's `src.next`.
- `session.py` lists old worktrees with their size, so the user can decide which to drop.

## Done when
A selftest covers the low-space refusal and the cleanup, and a worktree no longer keeps its proof copy after the gate.

**Rejected (2026-12-17):** folded into [build-disk-space-preflight](/tasks/build-disk-space-preflight.md) (user), which now covers the claim check, the worktree list and the cleanup.
