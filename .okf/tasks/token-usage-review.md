---
type: task
title: 'Review token-heavy work'
description: 'Periodically find token-heavy tasks and replace them with local tools that print compact results.'
status: draft
task_state: open
priority: 3
size: S
depends_on: []
touches: [tools/]
tags: [process]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Review token-heavy work

## Goal
Recurring: list what cost most context recently (large file reads, logs, transcripts) and propose tools; tell the user if the prompting style is the cause ([idea](/ideas/token-usage-review.md)).

## Done when
Each review leaves a short note here (date, findings, tools added).

## Depends on
- Nothing: this task can start now.
