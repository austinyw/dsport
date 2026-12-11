---
type: task
title: 'DS1: D1RG0A handler 3 of object 1297 never translates COMPARE(gnum[49]) cases 2 and 3'
description: 'GPL 62@0x0114 cases 2 (wave 2 at 0x111c: clones, companions back to region 10) and 3 are missing from D1RG0A.baf.'
status: draft
task_state: proposed
parent: gap-teleport-return-cross-area
priority: 5
size: M
depends_on: []
touches: [tools/translate/bafbuild.py, tests/scenarios]
tags: [translation, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Handler 1297/3: missing COMPARE cases

**Opened (agent, 2026-12-10):** from [gap-teleport-return-cross-area](/tasks/gap-teleport-return-cross-area.md).

## Context
- D1RG0A.baf `CREATE_NOORDERS_TRIGGER handler 3 of object 1297: GPL 62@0x00ef` (79 units) tests `GN049` only for 0 and 1: no block has `Global("GN049","GLOBAL",2)` or `3`, though GPL 62 sets gnum[49] = 2 (0x0f3f, 0x13a8) and 3 (0x1047).
- Case 2 calls 0x111c: the arena's second wave (CLONE 272/271/295/258, CREATE_ATTACK_TRIGGER), the party TELEPORT to region 10 cell 85,20, and the companion returns at 0x1303 (19), 0x1328 (75), 0x134e (273), ... selected by gnum[50] bits. None of it (`D1C272`, `DS75`) appears in the build.

## Approach
1. Find why bafbuild drops the cases (static gnum[49] from the init env, branch budget, or a cut resume unit that never re-enters the COMPARE).
2. Translate them; check the companion returns come out as `Activate` + `MoveGlobal` (returning objects, see the parent task).

## Justification
Without it the arena's later waves and the companions' return to region 10 never happen.

## Done when
A scenario with gnum[49] = 2 sees the wave-2 clones and object 75 back in D1RG0A; `storage_return_cross_area` drives that real return (GPL 62@0x1328) instead of its `py` step that runs the same actions; `harness.py --all` passes.
