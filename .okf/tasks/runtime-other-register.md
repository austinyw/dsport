---
type: task
title: 'OTHER register set at runtime'
description: 'gname[8] (OTHER) set by engine calls (GETPARTY, nearest-object searches, combat) is unknown at translation time: 52 FOLLOW TODOs in GPL 47@0x0676 plus the HUNT/SET_ALLEGIANCE/GETXY leftovers of other-object-register.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/other-object-register.md, /tasks/movement-orders.md]
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tools/translate/driver.py, tests/scenarios/zombie_follow.json, tests/baf/zombiepos.baf]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T14:30:00Z
---

# OTHER register set at runtime

## Goal
Translate actions on gname[8] (OTHER) when the engine, not the script, set it.

**Result (2026-11-27):** at GPL 47@0x0676 the script, not the engine, sets OTHER: `lnum[1] = CLONE(..)` inside a `RAND(20)` switch (the steam tank's zombie powder). The switch was skipped (RAND too wide to split), so no copy and no OTHER. Now a wide RAND right before `COMPARE` on it splits (`bafbuild.switch_follows`, in its own unit with a larger budget), `v = CLONE(..)` makes the copy (`actions.set_call`), script dialogs start from the script's registers (`driver.script_dialog(regs=)`), state-reading calls (READORDERS, RAND, ASK_YES_NO) no longer forget OTHER, and an id test on a register with a known object folds. The FOLLOW cases now give their orders (OR266/OR157 = 11) and DS266.baf/DS157.baf get follow blocks. TODOs 6,784 -> 6,684. Side effect: handlers registered on a now-known register can run earlier than DS lets them; the 9 time guards (`IF <time not up> EXIT_GPL`) now wait for good ([DS time guards](/tasks/ds-time-guards.md)). The 55 FOLLOW TODOs left at 47@0x0676 are all on impossible stale-local paths (the other lflag left set by an earlier run): [Fresh GPL locals in script handlers](/tasks/script-fresh-locals.md). OTHER set by the engine (GETPARTY loops, searches, combat: 358 gname[8] TODO lines, e.g. GPL 120/124/200 REQUEST(20, gname[8]), GPL 62 TAKE, GPL 56/116 GETXY) is not handled: [Engine-set OTHER](/tasks/engine-set-other.md). Scenario `zombie_follow`.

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
