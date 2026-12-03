---
type: task
title: 'DS2 region 37 loop dialogs build tens of MB'
description: 'After the loop cut, G2540001 (63 MB, 16427 transitions), G2560001 (6 MB) and G25600B9 (3.6 MB) still fork on guard IFs inside the GPL 256/245 loop even in collapse mode.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [ds2, translation, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T02:00:00Z
---

# DS2 region 37 loop dialogs build tens of MB

## Goal
The region 37 dialogs that run the GPL 256@0x38d / 245@0x511..0x680 combat loop build at a size comparable to DS1's largest (G1840007: 13 MB, 13841 transitions), ideally far smaller.

**Result (2026-12-03):** done. The forks were not the loop but join-free paths: a chain of nested guard IFs (245@0x6c2, text only in the innermost body) hands the code after it one copy per way out, and each later chain multiplies them. In collapse mode `branch` now merges alternatives with the same actions and target (OR of conditions, if the CNF stays small; not with RandomNum) and drops ones `core.unsat` shows contradictory (`!A & !B & (A | B)`). Region 37: same 961 states, `.d` 83 MB -> 6.5 MB; G2540001 16427 -> 1142 transitions (63 MB -> 1 MB), G2560001 1751 -> 135, G25600B9 1004 -> 64. DS1 dialog and script sources byte-identical (full `translate_regions` + `translate_inits`, 2049 files), so `harness.py --all` was not rerun. Full DS2: 524 s (one DS1 run in parallel part of the time), 1 TOO BIG (was 2), still 4.3 GB of `.d` (23 files over 20 MB, region 01's dialogs are not built in collapse mode). Merging in every mode cuts G0460001 279 MB -> 17 MB: [dialog-merge-alts-everywhere](/tasks/dialog-merge-alts-everywhere.md). The 63 MB Stage B question is moot now.

## Context
- Found in [ds2-loop-dialogs-too-deep](/tasks/ds2-loop-dialogs-too-deep.md); see "Loop cut" in [Translator internals](/translation/translator-internals.md).
- With the cut, the loop no longer nests, but G2540001's states fork ~1000 transitions each (s29 "receives experience points!": 1066). Their conditions are guard pairs `!InMyArea("DS4xx") | StateCheck("DS4xx",2048)` and `Range("DS562",87/102)` / `Range("DS438",87)`, and each transition repeats the 4x3 OpenDoor/CloseDoor cell block (REQUEST 11/10) and Attack/ChangeEnemyAlly actions.
- Collapse mode (`DialogBuilder.collapse`) only moves an IF into a script when `silent_body` accepts its body; these guard IFs are not moved (likely IF/ELSE bodies, or bodies that reach the loop or a LOCAL_RET at depth 0). Find which and why.
- Repro: the scratch `build/try_ds2.py 37` (copy of `tools/translate/try_region.py` with `Game(paths.DS2_DATA)` and `items.converted_ids` stubbed to `{}`), ~30 s; per-dialog transition count: `grep -c '^  IF ~\|^  +' build/tmp_src/dlg/G2540001.d`.
- Not from this loop but the same problem: a full DS2 translation (2026-12-03) writes 24 `.d` files over 20 MB, 4.2 GB in all; the biggest are region 01's G0460001 (279 MB) and S047BCA0 (268 MB), whose build time is [ds2-region01-dialog-cost](/tasks/ds2-region01-dialog-cost.md). A dialog-wide size budget (TooBig past N transitions or actions) may serve both; DS1's biggest are G2010001 (16403 transitions, 9.7 MB) and G1840007 (13841, 13 MB).
- Unknown: whether a 63 MB `.d` compiles in Stage B in reasonable time; check before deciding how far to go.

## Approach
Let collapse mode script those guard IFs (extend `silent_body` to IF/ELSE bodies, or treat the whole loop body from 245@0x511 as one script block like a dynamic WHILE), so each state keeps one transition through the loop.

## Done when
G2540001, G2560001 and G25600B9 build with at most a few thousand transitions each, DS1 sources stay byte-identical, and the full DS2 translation stays under ~10 minutes.
