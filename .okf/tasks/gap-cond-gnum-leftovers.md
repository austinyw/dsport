---
type: task
title: 'DS1 translation gap: remaining engine-computed gnum conditions (14 sites)'
description: 'After COUNT_CREATURES = 0, 14 condition sites on gnum[62]/[85] (after a cull loop), gnum[27], gnum[58], gnum[51], gnum[97..100] still assume true; plus 1 arithmetic site (lnum += sum of lflags).'
status: draft
task_state: done
parent: gap-cond-engine-gnum
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
verify: [healer_party_hurt]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:30:00Z
---

# DS1 gap: remaining engine-computed gnum conditions

**Opened (agent, 2026-12-10)** from [gap-cond-engine-gnum](/tasks/gap-cond-engine-gnum.md), counts from `tools/todo_summary.py ds1` on its branch.

## Sites
- gnum[85]/gnum[62] in GPL 114@0x0316/0x0343/0x0366/0x0a76: after `gnum[62] = 0; CALL_GLOBAL(@016a, 74)` (the cull loop counts teleported copies into gnum[62]) and `gnum[85] -= gnum[62]`. With the count 0 these are only reached on paths that still cull (`gnum[27] < gnum[85]`, GPL 114@0x00f5: two globals compared, no REQUEST before it).
- gnum[27] (GPL 12@0x009d, 37@0x013a, 40@0x0f26), gnum[58] (GPL 155@0x0004, 157@0x0202), gnum[97]/[99]/[100] (GPL 159), gnum[51] (GPL 80): find what sets each (`SET(gnum[52], gnum[51] | 256)` in MAS 3 is the bit-or form).
- Arithmetic: GPL 70@0x0321 `WORD+=(lnum[1], lflag[7] + lflag[2] + lflag[8])` (a sum of variables: a chain of AddGlobals).

## Approach
Variable-to-variable comparisons have GemRB triggers (`GlobalsGT`/`GlobalsLT`/`GlobalsEqual`, merged strings: check action/trigger ids). Per site, find the setter first.

## Result
**Result (agent, 2026-12-11):** `work/ds1/src/todo` on this branch, before -> after the change (same worktree, two builds): `gnum[N] holds a value the engine computed` 6 -> 1 unique GPL sites, `todo_summary.py ds1` all sites 1343 -> 1335, conditions assumed true 465 -> 460. (Main's tree had already dropped gnum[58]/[85]/[97..100] before this task started; only 12@0x009d, 37@0x013a, 40@0x0f26, 80@0x07d4/0x080f and 114@0x0a76 were left.)
- gnum[27] at GPL 12/37/40 is the result of GPL 74@0x0588, the healers' party walk (GETPARTY; 1 at the first member below full hp or not Okay, else 255). `core.KNOWN_ROUTINES` / `known_routine` skips that call in dialogs and scripts and `cases_formula` turns `gnum[27] == 1` into OR(HPPercentLT(PlayerN,100), StateCheck(PlayerN,STUNNED)). Before, "Will you heal our wounds?" was offered to a party at full hp. Scenario `healer_party_hurt` (`--prove` OK: main FAIL, this build PASS; screenshot `menu_hurt` shows the reply resolved and Torvak at 19/22, then healed to 22/22).
- gnum[51] at GPL 80@0x07d4/0x080f: `gnum[51] = gnum[51] & 8` is now `BitGlobal(..,8,1)` (AND; `core.BIT_MODES`).
- Not done here: gnum[62] (the cull count) -> [gap-cull-count-gnum62](/tasks/gap-cull-count-gnum62.md); the lflag sums (GPL 70, 12) -> [gap-local-flag-sum](/tasks/gap-local-flag-sum.md); a stale read after AddGlobals in dialogs, found reading the code -> [dlg-addglobals-stale](/tasks/dlg-addglobals-stale.md).
