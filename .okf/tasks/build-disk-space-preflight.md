---
type: task
title: 'Refuse a build early when the drive has too little free space'
description: 'Builds check free disk space before they start, and say which worktrees hold the space, instead of failing halfway on a full drive.'
status: draft
task_state: proposed
parent: build-stage-timing-breakdown
priority: 2
size: S
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/buildslots.py]
verify_none: Build tooling only; a selftest with a faked free-space value covers it.
tags: [workflow, automation]
generated:
  by: claude
  at: 2026-12-17T00:00:00Z
---

# Goal
On 2026-12-17 drive D: reached 0 bytes free with 16 worktrees open (a worktree with both games built holds 9-12 GB).
A DS2 Stage B failed on it, after a 77 min Stage A.

1. Before Stage A or B clears any output, compare the drive's free space with what the stage writes (measured:
   DS1 `src` 1.7 GB, `merged` 1.7 GB, game 1.6 GB; DS2 1.1, 1.1 and 1.6 GB). Too little: exit with the free and needed GB
   and the size of each worktree. Never delete anything.
2. Consider removing `work/<game>/merged` after a good Stage B, or hard-linking it: it copies `src` (2.8 GB per
   worktree). Only documentation and art tools were found reading DS1's, and those read main's.

# Done when
A build on a nearly full drive (faked in a selftest) stops before it clears the previous game, with the message above.
