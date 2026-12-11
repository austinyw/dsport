---
type: task
title: 'DS2: share a handler tail between resume units (D2RG3E/3D/4400, DS438, DS562, D2RG32 BCS over 2 MB)'
description: 'DS438 (GPL 246 -> 245@0x04ed) has 138 resume units of ~34 blocks; each loop resume point re-walks the whole tail of GPL 245 with its splits. Cut at a join point that several units reach so the tail is one unit.'
status: draft
task_state: in-progress
priority: 4
size: M
parent: ds2-bcs-size-remaining
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size, performance]
generated:
  by: claude
  at: 2026-12-10T00:00:00Z
---

# DS2: share a handler tail between resume units

## Goal
Bring the 6 DS2 BCS still over 2 MB after [ds2-bcs-size-remaining](/tasks/ds2-bcs-size-remaining.md) (side calls, gone objects, shared prefixes) under 2 MB. BCS sizes (that branch with main 8055c092 merged, 2026-12-11): `D2RG3E` 4.79 MB, `D2RG3D` 3.71, `D2RG4400` 3.60 (4.28 on main: main's own growth), `DS438` 3.17, `DS562` 2.72, `D2RG32` 2.20 (decimal MB; all DS2 BCS 49.3 MB). Scope split approved by the user (2026-12-11), who also put D2RG4400 on this list although its size comes from main, not from that branch.

## Justification
These scripts are loaded and evaluated every script pass of their actor or area; most of their size is the same tail code repeated per resume unit, not behaviour.

## Context (2026-12-10, worktree build after side calls; DS438 numbers are from before gone objects)
- 2026-12-11: D2RG3E's init has 57 distinct resume units of ~35 blocks (GPL 196 runner calls, 211@0x1f3e loop 511 cuts, 211@0x1ed2 fresh values 128 cuts). DS438 still has 61 units over GPL 245's tail (0x0530 loop 168 blocks, 0x06af..0x0702 victory checks).
- `DS438`: 3,326 blocks, 138 resume units of ~34 blocks each (1,789 `branch budget` cuts, 120 `loop` cuts). Triggers are 76k lines (InMyArea/StateCheck existence literals, `OR(2)` negations), actions 48k.
- GPL 245@0x04ed runs three `WHILE RANGE(gname[12], name(-43x)) < 15: TELEPORT(gname[8])` loops (0x0530, 0x054e, 0x056c): each loop iteration is a resume unit, and every such unit walks the rest of 245 (gflag[138] prisoner escape text, 256@0x037d call, `REQUEST(18, ..)` x4, 245@0x06c2) again with its own splits.
- Side calls do not apply: 245@0x04ed has text and WHILE loops (`_SideAbort`).

## Approach
At a point that several resume units reach with the same (key, addr, stack) and no carried locals (e.g. right after a loop, or at a CALL_GLOBAL), cut once (`resume: join`) so the tail is translated as one unit, instead of being inlined per unit. It costs one tick of delay at the join. Measure per script before and after. Check that `ActionListEmpty()` guards and the dialog-call PC protocol still hold.

## Done when
No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass.
