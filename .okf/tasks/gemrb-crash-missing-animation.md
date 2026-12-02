---
type: task
title: 'GemRB crashes when an actor stance has no animation BAM'
description: 'With CHMB1G1.BAM removed, Player1 in READY stance logged 421 "Couldn''t create animationfactory" errors and then GemRB died with an access violation (0xC0000005); find where and whether it is an upstream bug.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [D:/Downloads/gemrb/gemrb/gemrb/core/CharAnimations.cpp]
tags: [animation, gemrb, crash]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T23:10:00Z
---

# GemRB crashes when an actor stance has no animation BAM

## Goal
Know why GemRB crashes when an actor's stance animation is missing, and fix it upstream (or guard against it in the port) so a missing sprite only logs an error.

## Context
- Found in [missing-animation-chmb1](/tasks/missing-animation-chmb1.md): the `pc_stances` scenario with `build/ds1/override/CHMB1G1.BAM` removed logs 421x `[CharAnimations/ERROR]: Couldn't create animationfactory: CHMB1g1 (0xc800)` and then GemRB exits 3221225477 (0xC0000005) a few seconds after `SetSequence(7)` (READY). The archived run was in that task's worktree, `build/harness/runs/20261201-230027-pc_stances`. The port now ships placeholders for all CHMB1 stances, so to reproduce it you have to delete one again.
- The user's manual session logged 26,940 such lines without crashing, so the crash may depend on the stance or on the next step (`SetSequence(4)` = DAMAGE, also missing then?). Only G1 was removed in the repro, and G14 existed.
- Get a stack: a debug GemRB build, or the harness under a debugger. If upstream, the workflow for upstream PRs applies (claude-only, then needs-user).

## Done when
The cause is known; a missing stance BAM no longer crashes GemRB (fix upstream, or a port guard plus an upstream issue); a scenario covers it.
