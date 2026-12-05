---
type: task
title: 'Make the READ FIRST pitfalls line fire for matching tasks'
description: 'kb.read_first never printed a pitfalls line in 40 worker runs: one pitfall bullet cannot hold half of a task''s 8-13 query words.'
status: draft
task_state: done
parent: read-first-usage-check
priority: 3
size: S
touches: [tools/kb.py, .okf/project/task-workflow.md]
verify_none: 'docs lookup tool, no game or scenario input; before/after read_first samples over all open tasks in this file'
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T22:00:00Z
---

# Make the READ FIRST pitfalls line fire for matching tasks

**Opened (agent, 2026-12-04):** from [read-first-usage-check](/tasks/read-first-usage-check.md).

**Result (2026-12-05):** `kb.pitfall_hits` gives pitfalls its own rule (rare-in-bundle words, not half the
query); 16 of 228 open tasks now get a pitfalls line (before: 1), 14 checked right, 2 loose. Rule and samples in
`.okf/project/task-workflow.md` ("Taking a task", READ FIRST).

Before / after (`kb.read_first`, all 228 open/proposed/in-progress/needs-user tasks, 2026-12-05; bullet lines):
- before: only `ship-getpc-onlyalive` -> 75.
- after: aim-creature-click-player1-queue 26; arena-opening-celgor-swing-flaky 23; ds2-intr-speech-parallel-flake 23;
  ds2-portal-d2rg44-scenario 80; ds2-request-codes-rest 76; harness-aim-view-position 71; havespellres-workaround-drop 24;
  mind-all-copies 24 (loose); multi-platform-builds 63 (loose); ship-getpc-onlyalive 75; sprite3d-thrikreen-gear 27;
  task-verifier-gemini 63; upstream-getpc-onlyalive(-submit) 75; upstream-openal-efx-init-checks 72;
  upstream-openal-efx-state-reset 72. Dropped by the slug rule: upstream-dualclass-lookup-guards-submit -> 57
  (matched `guards` in `talk-range-guards`). One further-concept line lost to the 4-line cap (multi-platform-builds).

## Context
`kb.search` scores each `pitfalls.md` bullet as its own unit and keeps only units holding `need` = half the query's
words (`(len(pats)+1)//2`); `kb.task_words` gives 8-13 words, so a bullet needs 4-7 of them. In 40 worker runs
no READ FIRST pitfalls line was printed; even `search(words[:3], ('pitfalls',))` finds 0-2 bullets.

## Approach
- Give the pitfalls source its own rule in `read_first` (e.g. the bullets matching the task's rarest 2-3 words,
  or the section heading of the matching harness/build area), and check samples by hand for wrong pointers.

## Done when
- `kb.py --read-first` prints a pitfalls line for tasks whose area has entries (harness flakes, build), and none
  for the rest; before/after samples in the commit.
