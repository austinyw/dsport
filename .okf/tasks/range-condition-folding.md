---
type: task
title: 'Fold range conditions on one variable'
description: 'core.simplify keeps OR(GlobalGT(x,11), GlobalLT(x,7)) next to Global(x,1) and chains of !Global(x,k) that an equality already decides; fold conjunctions per variable into intervals.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:00:00Z
---

# Fold range conditions on one variable

## Goal
Path conditions without triggers that other triggers of the same block on the same variable already decide.

## Context
- Found by [Giant area scripts](/tasks/area-script-size.md) (2026-12-01). D1RG2A's GPL 2 call units (L002N11 is a loop counter) have blocks like `Global("L002N11","GLOBAL",1)` together with `OR(2) GlobalGT(…,11) GlobalLT(…,7)` and up to six `!Global("L002N11",…,k)`; the equality makes all of them true. D1RG0A has the same pattern on GF flags (`Global(GF268,0)` …).
- Conditions are built by `core.formula` and reduced by `core.simplify`; it does not reason about values.

## Approach
In `simplify`'s conjunction case, gather per variable the facts (==, !=, <, >) and drop each literal or OR member the others imply; a conjunction whose facts contradict is `const False` (that path disappears). Keep it exact: only integer comparisons on the same var key.

## Done when
Trigger counts of D1RG2A/D1RG0A measured before and after, all scenarios pass.

## Depends on
- Nothing.
