---
type: task
title: 'DS1: translate the cull loop GPL 74@0x016a (remove every copy of object gnum[4])'
description: 'GPL 74@0x016a teleports every copy of object gnum[4] to region 255 and counts them in gnum[62]. The port runs it as nothing (core.NOOP_ROUTINES), so scene-clearing culls in GPL 114/191/193-200 never happen.'
status: draft
task_state: proposed
parent: gap-cull-count-gnum62
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-18T12:00:00Z
---

# DS1: translate the cull loop GPL 74@0x016a

**Opened (agent, 2026-12-18)** from [gap-cull-count-gnum62](/tasks/gap-cull-count-gnum62.md).

## What
GPL 74@0x016a: `while RANGE(gname[5], NUMTONAME(gnum[4])) < 999 { TELEPORT(gname[8], 255, 99, 99); gnum[62]++ }`. 44 calls (GPL 114: 15, 191: 3, 193: 1, 194: 4, 195: 7, 198: 4, 200: 4). Before gap-cull-count-gnum62 the translation ran it as a dialog call or script loop whose `lnum[0] = RANGE(.., NUMTONAME(gnum[4]))` was not expressible, so the body was skipped (2 TODOs per unit in DS7, DS1139, DS1140, DS1149, DS1150, DS1161, DS1162, D1RG1E, D1RG1E0C); gap-cull-count-gnum62 made it an explicit no-op (`core.NOOP_ROUTINES`), so gnum[62] stays 0 and `gnum[62] != 0` (GPL 114@0x0a76, 0x013d, 0x0360) is false.

Some culls are not tied to the creature cap: GPL 114@0x0272 (gflag[430] == 0, gnum[86] < 2) clears objects 242, 63, 61, 65, 214, 59, 156 unconditionally; GPL 195@0x0603 clears 147 when present. The port leaves those creatures standing.

## Approach
At the call gnum[4] is usually static (a `NAMETONUM(name(-n))` set just before): emit the TELEPORT(name(-n), 255, ..) actions (`DestroySelf`, or `Deactivate` for a returning object, as actions.map_action does) and give gnum[62] value cases with `KNOWN_ROUTINES`-style presence (nonzero: `here_formula("DS<n>")` evaluated before the actions run; 0: absent), so 114@0x0a76 sets gflag[429] (respawn of 156) only when copies were culled. Decide how "every copy" is reached (an IE name reaches one actor; see core.copy_walk's convention).

## Why
Faithful scene changes in the Skull Temple (region 28) and the GPL 191-200 regions; without the cull, the respawns gated on gnum[62] would duplicate creatures, which is why gap-cull-count-gnum62 took the count as 0.
