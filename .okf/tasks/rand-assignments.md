---
type: task
title: 'Assignments from RAND, SEARCH, NAMETONUM'
description: 'Express "assignment not expressible" cases: variables set from RAND, SEARCH or NAMETONUM.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tools/translate/core.py]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Assignments from RAND, SEARCH, NAMETONUM

## Goal
`v = RAND(n)` and similar become IE code (e.g. RandomNum-ordered SetGlobal blocks).

SEARCH: `core.search_formula` already turns a boolean SEARCH into a trigger (`PartyHasItem`/`HasItem`/`InParty`), so `lflag[k] = SEARCH(…)` (about 170 TODOs in DS1, the largest group) needs only a conditional SetGlobal: a path split in bafbuild, a transition split in dlgbuild.

## Done when
The "assignment not expressible" TODO count drops; a scenario covers one random case.

## Depends on
- Nothing: this task can start now.
