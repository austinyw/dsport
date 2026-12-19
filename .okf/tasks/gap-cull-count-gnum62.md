---
type: task
title: 'DS1 translation gap: the cull loop count gnum[62] (GPL 74@0x016a) and its subtractions'
description: 'GPL 74@0x016a teleports every copy of object gnum[4] off the map and counts them in gnum[62]; the count stays OPAQUE, so GPL 114@0x0a76 `gnum[62] != 0` is assumed true and 11 `WORD-=(gnum[95|85], gnum[62])` sites are not expressible.'
status: draft
task_state: done
verify: [cull_count_no_respawn]
parent: gap-cond-gnum-leftovers
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS1 gap: the cull loop count gnum[62]

**Opened (agent, 2026-12-11)** from [gap-cond-gnum-leftovers](/tasks/gap-cond-gnum-leftovers.md), sites from `work/ds1/src/todo` on its branch.

## Sites
- GPL 114@0x0a76 `IF(gnum[62] != 0)` (G1200001, assumed true) after `gnum[62] = 0; gnum[4] = NAMETONUM(name(-156)); CALL_GLOBAL(@016a, 74)` in the local at 0x0a5e, which 114's handler calls unconditionally (0x00f2): it culls object 156 and sets gflag[429] (respawn later) only when a copy was there.
- `WORD-=(gnum[85], gnum[62])` GPL 114@0x0303/0x0a79, `WORD-=(gnum[95], gnum[62])` GPL 193@0x0722 (10 script dialogs), 195@0x0639.

## Approach
GPL 74@0x016a: `while RANGE(gname[5], NUMTONAME(gnum[4])) < 999 { TELEPORT(gname[8], 255, 99, 99); gnum[62]++ }`. `gnum[62] != 0` is "a copy of gnum[4] was on the map before the loop", i.e. `Exists("DS<n>")`/`InMyArea` evaluated before the teleports (triggers run before the queued actions). A `core.KNOWN_ROUTINES` entry (added by the parent) can give gnum[62] the cases (nonzero: exists, 0: not); the subtractions only feed the creature cap, which the port takes as 0 (gap-cond-engine-gnum), so they can be dropped with the count. Check first how the translation runs the loop today (dialog vs script).

## Why
G1200001 always sets gflag[429], so 114's handler respawns object 156 even when none was culled.

## Result
**Result (2026-12-18):** done. The loop is not run anywhere in the port: its `lnum[0] = RANGE(gname[5], NUMTONAME(gnum[4]))` was never expressible, so every dialog call / script unit (DS7, DS1139, DS1140, DS1149, DS1150, DS1161, DS1162, D1RG1E, D1RG1E0C) skipped the body and culled nothing. Presence cases (`InMyArea("DS156")`) without a cull would respawn three slimes next to the ones still standing, so the call is now an explicit no-op (`core.NOOP_ROUTINES`): gnum[62] keeps its static 0, `gnum[62] != 0` folds to false and the 11 subtractions become `-= 0`. Real cull filed as [ds1-cull-loop-runtime](/tasks/ds1-cull-loop-runtime.md) (proposed). `todo_summary.py ds1`: 945 -> 906 sites (assumed true 194 -> 193, bodies skipped 221 -> 218, arithmetic not expressible 12 -> 7, assignment not expressible 282 -> 252); no gnum[62] site of GPL 74/114/193/195 left (3 GPL 157/159 SEARCH sites remain, another group). Player-visible: after agreeing to help the Warren Chief, the temple respawn no longer clones three extra Tyrian Slimes on top of the three placed ones; scenario `cull_count_no_respawn` (expect `GN085 = 2`: the handler's last CLONE batch was the two Tari, main's 3 = three slimes; proven: main FAIL, branch PASS).