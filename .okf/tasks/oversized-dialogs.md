---
type: task
title: 'Oversized and recursive dialogs'
description: 'Six dialogs exceed the budgets and six hit recursion (Announcer G0040001, G0720001, G0290001, G2010001, G1680001, G1900001).'
status: draft
task_state: done
priority: 2
size: L
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/driver.py, tools/translate/try_dialog.py, tests/scenarios/big_dialog.json]
tags: [dialog, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Oversized and recursive dialogs

## Goal
All talk handlers produce complete dialogs.

Result (2026-11-26): 37 too-big/recursive dialogs -> 0 (run() memo with a copy budget, folded recursive call stacks, widening retries 3/1/0, text-free loops not run, last-resort collapse of text-free IFs and random switches); 166 talk + 834 script dialogs, dlint clean; scenario big_dialog (Cragg, G1680001). Details: [Translator internals](/translation/translator-internals.md). What it skipped (94 text-free loops in 76 dialogs, 3 collapses) is the follow-up [dialog-code-to-bcs](/tasks/dialog-code-to-bcs.md).

## Approach
Split via EXTERN into several DLGs at MENU boundaries, or raise budgets with better widening; find the recursion sources.

## Done when
No dialog reports too-big/recursion; dlint is clean for them.

## Depends on
- Nothing: this task can start now.
