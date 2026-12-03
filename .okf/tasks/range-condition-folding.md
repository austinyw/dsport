---
type: task
title: 'Fold range conditions on one variable'
description: 'core.simplify keeps OR(GlobalGT(x,11), GlobalLT(x,7)) next to Global(x,1) and chains of !Global(x,k) that an equality already decides; fold conjunctions per variable into intervals.'
status: draft
task_state: done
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

## Result (2026-12-03)
Done: `core._fold_ranges` in `simplify` ([translator internals](/translation/translator-internals.md), range folding). Trigger lines (main's `work/` -> this branch): D1RG2A 3801 -> 3308, D1RG0B 3229 -> 2793, D1RG0A 10210 -> 10197 (its GF flags mostly sit in separate blocks, little to fold), D1RG1D unchanged; all BAF 9.66 -> 9.62 MB. Never-true dialog roots/replies become `False()` instead of `True()`. `stat_roll_lie` (DTG 6002/6003 -> 5002/5003) and `cinematic_screen` (resume point 13 -> 12) hard-code numbers that moved and were updated; 112/112 scenarios pass (`pickup_pile` flaked once under -j4, passed on rerun).
