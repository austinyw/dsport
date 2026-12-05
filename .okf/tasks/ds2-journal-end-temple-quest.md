---
type: task
title: 'ds2_journal_end: "the temple added its quest" until times out'
description: 'On full DS2 builds ds2_journal_end now fails 27/28 at UNTIL Global("JQD2TMP1","GLOBAL",1) / "the temple added its quest", in main''s build (2026-12-05 04:24) and in worktrees, alongside the older trace-mismatch failure.'
status: draft
task_state: proposed
priority: 3
size: S
parent: arena-opening-celgor-swing-flaky
depends_on: []
touches: [tests/scenarios/ds2_journal_end.json]
tags: [harness, ds2, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T05:00:00Z
---

# ds2_journal_end: "the temple added its quest" until times out

## Goal
ds2_journal_end passes all 28 expects on a full DS2 build, or the expect states why the temple quest no longer appears there.

## Context
- Seen while running the DS2 suite for [arena-opening-celgor-swing-flaky](/tasks/arena-opening-celgor-swing-flaky.md) (2026-12-05): `UNTIL timeout: Global("JQD2TMP1","GLOBAL",1)`, `expect FAIL the temple added its quest`, in the run and its rerun. Main's own `build/harness/runs/20261205-042434-ds2_journal_end` and another worktree's 02:33 run fail the same way, so it is not that branch's change (it changes only arena_opening and lets `until` take a list).
- Earlier runs failed 28/28 on the trace mismatch tracked in [ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md); check whether both have one cause.

## Approach
Read a failing run's report and run.log: does the temple dialog open, and which state sets JQD2TMP1? Compare with the last 28/28 run's dialog path.

## Done when
ds2_journal_end passes 3 full-DS2 runs in a row, or the failure is pinned to a cause with a task of its own.
