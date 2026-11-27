---
type: task
title: 'Assignments from RAND, SEARCH, NAMETONUM'
description: 'Express "assignment not expressible" cases: variables set from RAND, SEARCH or NAMETONUM.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tools/translate/core.py, tools/translate/driver.py, tools/gen_ids.py, gemrb/override/action.ids]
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

**Result (2026-11-27):** SEARCH and small RAND assignments split the path (scripts) or the transitions (dialogs), one case per value; RandomNum is exact because GemRB rolls once per script pass. Wider RANDs use the native `SetGlobalRandom` (added to action.ids). NAMETONUM folds to its object. "Assignment not expressible" TODOs 1,683 → 1,157, all TODOs 8,099 → 7,560. Too-big dialogs get a last retry without these splits (3 GPL 211 merchants). Scenarios `rand_wander` and `search_flag`. Details: [Translator internals](/translation/translator-internals.md) ("Assignments that split").

SEARCH: `core.search_formula` already turns a boolean SEARCH into a trigger (`PartyHasItem`/`HasItem`/`InParty`), so `lflag[k] = SEARCH(…)` (about 170 TODOs in DS1, the largest group) needs only a conditional SetGlobal: a path split in bafbuild, a transition split in dlgbuild.

## Done when
The "assignment not expressible" TODO count drops; a scenario covers one random case.

## Depends on
- Nothing: this task can start now.
