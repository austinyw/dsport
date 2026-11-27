---
type: task
title: 'OTHER register set at runtime'
description: 'gname[8] (OTHER) set by engine calls (GETPARTY, nearest-object searches, combat) is unknown at translation time: 52 FOLLOW TODOs in GPL 47@0x0676 plus the HUNT/SET_ALLEGIANCE/GETXY leftovers of other-object-register.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/other-object-register.md, /tasks/movement-orders.md]
touches: [tools/translate/core.py, tools/translate/actions.py]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T14:30:00Z
---

# OTHER register set at runtime

## Goal
Translate actions on gname[8] (OTHER) when the engine, not the script, set it.

## Context
[OTHER object register](/tasks/other-object-register.md) tracks gname[8]/[12] statically (`core.set_register`) when the script sets them (CLONE, SET_OTHER). Engine calls that set gname[8] (GETPARTY, nearest-object searches, combat) make it unknown (`REG_CLOBBERED_BY_CALLS`), so actions on it stay TODO. The largest group: `FOLLOW(gname[5], gname[8])` at GPL 47@0x0676, 52 lines in script dialogs (S055…), the follower script. Others: HUNT 40, SET_ALLEGIANCE 35 and GETXY on gname[8], and GPL 124's switch and RANGE loops. Read [Translator internals](/translation/translator-internals.md) (object registers, order actions).

## Approach
- First see what sets gname[8] before GPL 47@0x0676 (decompile the handler and the code before it). If the search is a fixed set of candidates (e.g. "nearest of these objects"), fork per candidate as `set_alternatives` does for SEARCH, guarded by a runtime test.
- When it is the party (GETPARTY), map to Player1..6 by the slot.
- Otherwise consider a runtime object variable: GemRB has no object-typed globals, so a per-candidate global is the likely encoding. Check [GemRB reference](/reference/gemrb-reference.md) for native options first (working rules: native features first).
- FOLLOW on a resolved object needs its follow loop (`ctx.follow`), so the target set must be static.

## Done when
FOLLOW-of-gname[8] TODOs at GPL 47@0x0676 are gone (or reduced with a recorded reason); a scenario shows the GPL 47 follower following after the order.

## Depends on
- [OTHER object register](/tasks/other-object-register.md) (done), [Movement orders](/tasks/movement-orders.md) (done).
