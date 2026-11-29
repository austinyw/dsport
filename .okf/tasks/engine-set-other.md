---
type: task
title: 'Engine-set OTHER (gname[8])'
description: 'gname[8] written by the engine (GETPARTY loops, nearest-object searches, combat) is unknown at translation time: 358 TODO lines act on it (REQUEST 20, TAKE, GETXY, HUNT, SET_ALLEGIANCE).'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/runtime-other-register.md]
touches: [tools/translate/core.py, tools/translate/actions.py, tools/translate/dlgbuild.py, tools/translate/driver.py]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:00:00Z
---

# Engine-set OTHER (gname[8])

## Goal
Translate actions on gname[8] when an engine call (not CLONE) set it.

**Result (2026-11-28):** `RANGE`/`NEXTTO`/`GET_LOS` now set `gname[8]` (`core.REG_SETTING_CALLS`), `NAMETONUM`/`NUMTONAME`/`GIVE`/`TAKE` preserve it (`core.REG_KEEPING_CALLS`), `actions.accum_effects` substitutes pre-call `gname[8]`, `dlgbuild` caps constant-true `WHILE` loops to one pass, and `core.reads_reg_from` drops dead `_reg8` across `dlgbuild` and `driver.script_dialog`. `gname[8]`/`obj_special(0x28)` TODOs dropped 461 → 372 (42 sites eliminated across 19 GPL chunks; 0 TOO BIG, `dlint` 0 issues; GPL 62's `TAKE 32767` was after `CLONE`, not a `GETPARTY` loop). Scenario `range_other` added; 57/57 scenarios pass.

## Context
[OTHER register set at runtime](/tasks/runtime-other-register.md) found that its headline case (GPL 47@0x0676) was a script-set OTHER (CLONE in a random switch). The engine-set cases remain: in todo_*.txt (2026-11-27) 358 lines mention gname[8], led by `SET(gnum[85], REQUEST(20, gname[8], 0, 0))` (GPL 120@0x0a3f, 124@0x01b1, 116@0x12d2, 200@0x0783/0x025f), `TAKE(32767, name(-31011), gname[8], 9999)` (GPL 62, 4 sites x 11), `GETXY(gname[8])` (GPL 116, 56) and HUNT/SET_ALLEGIANCE in GPL 6 and 56. `core.clobber_registers` forgets OTHER on any call except READORDERS/RAND/ASK_YES_NO (`REG_KEEPING_CALLS`). Read [Translator internals](/translation/translator-internals.md) (object registers).

## Approach
- Per site, see which call sets gname[8] just before (decompile with `extract/ds1/gpl/gplNNN.gpl`).
- GETPARTY loops (`it = GETPARTY(it)`): the loop visits Player1..6, so the body can be unrolled per slot with gname[8] = PlayerN (like `bafbuild.party_scan`).
- A SEARCH over a fixed set of objects: fork per candidate, guarded by a runtime test (as `set_alternatives` does for SEARCH).
- Check which other calls also leave gname[8] alone (RANGE? NAMETONUM?) and add them to `REG_KEEPING_CALLS`; ref/opends gpl-vm may say.

## Done when
The gname[8] TODO count drops for at least the GETPARTY loops, with a scenario showing one translated action (e.g. GPL 62's TAKE from each party member).

## Depends on
- [OTHER register set at runtime](/tasks/runtime-other-register.md).
