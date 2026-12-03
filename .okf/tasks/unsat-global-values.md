---
type: task
title: 'Drop dialog states whose condition needs two values of one Global'
description: 'core.unsat only catches A & !A by unit resolution; Global("X",..,2) & Global("X",..,0) survives, so merged alternatives can leave dead states (DS1 G055014B s2).'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [ds1, ds2, translation, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Drop dialog states whose condition needs two values of one Global

## Goal
`core.unsat` also treats unit clauses `Global(X,S,a)` and `Global(X,S,b)` (a != b) as a contradiction, so `merge_alts` drops such alternatives and no dead state is emitted.

## Context
- Found in [dialog-merge-alts-everywhere](/tasks/dialog-merge-alts-everywhere.md): DS1 G055014B s2 is `Global("GN042","GLOBAL",2) Global("GN042","GLOBAL",0)`, never true. Harmless (s3 covers the case), just dead output.
- See "Merged alternatives" in [Translator internals](/translation/translator-internals.md). Range literals folded by range-condition-folding (`GlobalGT`/`GlobalLT`) could be checked the same way.

## Approach
In `unsat`, collect the equal-value Global unit literals per (var, scope); two different values, or a value with its own negation, is unsat. Compare DS1 `.d` output (only dead states should go) and run `harness.py --all`.

## Done when
G055014B has no contradictory state, other DS1 output changes only by dropped dead states, and the harness passes.

## Outcome (2026-12-03)
- `core.unsat`: a unit `Global(X,S,a)` (var/scope compared case-insensitively) also falsifies a `Global(X,S,b)` literal, b != a, in the unit-resolution check, so two values of one Global (as units, or a unit against a clause of other values) are unsat.
- DS1 `.d` vs main's Stage A: 7 dialogs change (G0520001, G055014B, S054021E, S0545458, S055FE19, S055FE1A, S055FE1B), all only by dropping `GN042 == 2 & GN042 == 0` states/transitions (plus renumbering). The dropped root's body survives as an unreferenced trigger-less state (G055014B s5): filed [dlg-prune-orphan-states](/tasks/dlg-prune-orphan-states.md).
- `harness.py --all`: 119/120; `widescreen` fails (DSPAUSE not centred), the same on another unrelated worktree, so it is from main: filed [widescreen-dspause-centre](/tasks/widescreen-dspause-centre.md).
