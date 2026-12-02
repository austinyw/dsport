---
type: task
title: 'Translate party-to-creature RANGE distances by the chosen route'
description: 'Build step after range-party-distance: translate the ~65 RANGE(gname[5], X) op n script sites (X a creature, owner neither side) by the route the user picks there (mirror global in X''s CRE script, or NextTriggerObject on a fixed GemRB).'
status: draft
task_state: in-progress
priority: 3
size: L
depends_on: [/tasks/range-party-distance.md]
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Translate party-to-creature RANGE distances by the chosen route

## Goal
The skipped bodies behind `RANGE(gname[5], name(-N)) op n` (and the `gname[12]` / `gname[7]` variants) run when the party is (not) within n DS cells of the creature.

**Route (user decision, 2026-12-01): A, the mirror global in X's CRE script.** Route B below is kept only as the later swap if the engine fix reaches a GemRB release.

## Context
- Read [range-party-distance](/tasks/range-party-distance.md) (findings, the user's answer) and the "No native trigger for a distance between two non-owner objects" note in [Translator internals](/translation/translator-internals.md).
- Route A (mirror): `core.range_formula` raises today at "RANGE between objects the owner is not one of"; instead record (X oid, n) in the env (a callback like `_door`) and return the global test; `bafbuild` must write the mirror blocks into X's CRE script, so the region scripts have to be translated (or pre-scanned) before the actor scripts are written. Multiply placed X share one CRE script (see the copies pitfall in `.okf/project/resume.md`).
- Route B (engine fix): add `0x40E0 NextTriggerObject(O:Object*)` to `gen_ids.EXTRA_TRIGGERS`, emit a two-line literal (`NextTriggerObject(X)` + `Range(Player1,3n)`; negation goes on the second line, and it does not count in `OR(n)`), and require the fixed GemRB.
- Use `Player1` for `gname[5]`.

## Done when
A scenario on D1RG1A02 (creature 105, GPL 28@0x0672) shows the body running only when the party is within 20 cells, all scenarios pass, and `grep -rh "RANGE between" work/ds1/src/baf | wc -l` drops by the translated sites.
