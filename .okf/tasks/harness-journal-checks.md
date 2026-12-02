---
type: task
title: 'Harness: journal and quest checks'
description: 'Scenarios cannot check journal/quest state yet.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/journal_entries.json, .okf/testing/scenario-format.md]
tags: [harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Harness: journal and quest checks

## Goal
A step that asserts journal entries.

Result (2026-12-02): a `journal` expect step (strref or text, optional section, `absent`); `journal_entries` adds, solves and erases an entry (passes 6/6; starts in D1RG29, since D1RG2A's opening dialog holds queued actions).

## Done when
A scenario uses it.

## Depends on
- Nothing: this task can start now.
