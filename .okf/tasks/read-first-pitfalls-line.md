---
type: task
title: 'Make the READ FIRST pitfalls line fire for matching tasks'
description: 'kb.read_first never printed a pitfalls line in 40 worker runs: one pitfall bullet cannot hold half of a task''s 8-13 query words.'
status: draft
task_state: proposed
parent: read-first-usage-check
priority: 3
size: S
touches: [tools/kb.py]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T22:00:00Z
---

# Make the READ FIRST pitfalls line fire for matching tasks

**Opened (agent, 2026-12-04):** from [read-first-usage-check](/tasks/read-first-usage-check.md).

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
