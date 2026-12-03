---
type: task
title: 'Prune dialog states nothing reaches'
description: 'When merge_alts drops a contradictory alternative, the state it pointed to is still emitted: a trigger-less state no transition targets (DS1 G055014B s5).'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/dsrc.py]
tags: [ds1, ds2, translation, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Prune dialog states nothing reaches

## Goal
A dialog's `.d` has no state that is neither a root (has a trigger) nor the target of a transition (in this dialog or, via EXTERN, another one).

Result (2026-12-03): `driver.dialog_source` writes only the states its roots reach along GOTOs. DS1: 1,810 of 68,546 states gone, in 54 files (many in chains or cycles, e.g. 388 of 1,269 in G1900001), no orphan left, all other output identical up to renumbering and tra ids; harness 125/125.

## Context
- Found in [unsat-global-values](/tasks/unsat-global-values.md): `core.unsat` now drops `Global("GN042","GLOBAL",2) & Global("GN042","GLOBAL",0)` alternatives, but the state built for the dropped alternative is still written. DS1 G055014B: the old root s2 is gone, and its body comes back as `IF ~~ THEN BEGIN s5`, with no GOTO to it (also G0520001). Harmless (a state without a trigger is never an entry point), just dead output.
- Probably also happens for alternatives dropped by plain unit resolution (`!A & !B & (A | B)`), see "Merged alternatives" in [Translator internals](/translation/translator-internals.md).

## Approach
After a dialog's states are built (before `dsrc.write_d` numbers them), walk from the root states along GOTO/EXTERN targets and drop states not reached; keep any state another dialog refers to. Renumbering must stay consistent with traces (`merge_transitions` notes). Compare DS1 `.d` output against a baseline (only unreachable states should go) and run `harness.py --all`.

## Done when
No DS1 `.d` file has an unreferenced trigger-less state, other output is unchanged apart from renumbering, and the harness passes.
