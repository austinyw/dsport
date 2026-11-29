---
type: task
title: 'Adjacency tests for clicks'
description: 'DS handlers test NEXTTO(gname[5], obj); today a click works from any distance.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tools/translate/core.py, tests/scenarios/click_far_object.json]
tags: [translator, interaction]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Adjacency tests for clicks

## Goal
Clicks on far objects make the PC walk there first, then the handler runs on arrival: the GemRB way (user decision 2026-11-27, [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md)), not DS's refusal when far.

Result (2026-11-29): Clickable info points now set GemRB's native `TRAP_USEPOINT` (`0x400`) with a walkable `use_point` and guard on `WalkedToTrigger([ANYONE])` + `ObjectActionListEmpty(LastTrigger)` + `Range(LastTrigger,5)` (`bafbuild.py`), and `core.nextto_formula` translates `NEXTTO` (`True` for info-point click handlers and their `NEXTTO`-using script dialogs; `RANGE <= 1` elsewhere), clearing all 7 DS1 `NEXTTO` TODOs and verified by `click_far_object` (plus all 69 scenarios).

## Done when
A scenario clicks a far object and the effect waits until the PC is adjacent.

## Depends on
- Nothing: this task can start now.
