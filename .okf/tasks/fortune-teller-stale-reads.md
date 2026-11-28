---
type: task
title: 'Stale reads in the fortune teller'
description: 'G0260001 has 18 stale reads: a self-looping state over a computed value.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Stale reads in the fortune teller

## Goal
dlint reports no stale reads for G0260001.

## Done when
`tools/plain/dlint.py work/ds1/src/dlg` is clean for G0260001.

## Depends on
- Nothing: this task can start now.

## Result (2026-11-28)
- Already fixed by earlier translator work (the size fixes of 2026-11-26, see [Translator internals](/translation/translator-internals.md)): a fresh worktree build gives `dlint.py work/ds1/src/dlg` 0 issues, G0260001 included. No code change.

## Lessons
- Before starting an old task, re-run its "Done when" check: other work may already have met it.
