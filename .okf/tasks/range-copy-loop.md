---
type: task
title: 'RANGE(name(-55), name(-55)): the loop over copies of one object'
description: 'WHILE RANGE(gname[8], name(-55)) < n loops in GPL 10@0x00f3 and GPL 14@0x06eb (5 TODO lines in D1RG1D, D1RG1D01) measure from one Castle Guard copy to the next; find what DS returns and translate the loop.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T22:40:00Z
---

# RANGE(name(-55), name(-55)): the loop over copies of one object

## Goal
Result (2026-12-03): done. `core.copy_walk` takes RANGE(other, name(-X)) with other a copy of X as true and bafbuild runs its loop once (the body already acts on every copy): D1RG1D's GF076 init now sends all DS55 copies hunting (OR55 = 18, Attack), D1RG1D01 turns them hostile; the 5 TODO lines and 3 dialog notes are gone, D1RG1D.baf +3 lines. Scenario `range_copy_loop` passes; the old build lacked OR55 = 18 there (checked by diff, not by a failing run). Details in translator-internals "Copy walks".

The 5 TODO lines "RANGE between objects the owner is not one of: RANGE(name(-55), name(-55))" (D1RG1D GPL 10@0x0100, D1RG1D01 GPL 14@0x06f8) translate.

## Context
- Found by [range-creature-pair](/tasks/range-creature-pair.md), which handles two distinct creatures but leaves a pair with the same object.
- GPL 10 (after `CLONE(name(-55), ...)`) and GPL 14 (after `RANGE(gname[5], name(-55)) < 20`): `WHILE RANGE(gname[8], name(-55)) < n` then `HUNT(gname[8])` / `obj_special(0x28).72 = name(-261)`. RANGE sets gname[8] to the found 55, so the loop walks from one Castle Guard to the next and turns each hostile. DS must skip the source itself (else distance 0 and an endless loop); check the DS1 RANGE handler (ref/opends) for whether it skips the source or already-flagged objects.
- Likely translation: "every Castle Guard copy within n of the first one (or of the party) attacks", e.g. per-copy ActionOverride on the `DS55_<k>` names the build already lists (D1RG1D01 does `ActionOverride("DS55_7",Attack(Player1))`).

## Done when
A scenario shows the guards near the first one turn hostile in D1RG1D, and the 5 TODO lines are gone.
