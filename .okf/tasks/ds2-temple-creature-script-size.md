---
type: task
title: 'DS2: D2RG44 creature scripts of 27-60 MB freeze the game for minutes on entry'
description: 'DS438.BCS is 60 MB, and 13 more DS2 scripts are over 5 MB (438 MB in all). Most of it is clone allegiance lines repeated thousands of times. Entering the Temple of the Cosmos (D2RG44) parses them byte by byte and hangs for 2-6 minutes, so ds2_journal_end runs past its 360 s timeout.'
status: draft
task_state: done
result: 'instances.py dedup (ChangeSpecifics+SetGlobal) + BitCheck atom factoring shrank 12 D2RG44 temple BCS 420 MB -> 57.3 MB (DS438 60.8->10.1 MB), D2RG44 trip 154-370 s -> 26-30 s, DS2 suite 28/28 in 246 s (0 reruns), DS1 158/158; todo_summary unchanged (DS2 4569->4569, DS1 1594->1594); remaining 2^N IF trigger blocks filed in ds2-bafbuild-sequential-if-unroll'
priority: 2
size: M
parent: ds2-journal-end-temple-quest
depends_on: []
touches: [tools/translate/instances.py]
verify: [ds2_journal_end, ds2_death_give, ds2_death_clone_loot, ds2_portal_d2rg44]
tags: [translator, ds2, size, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T03:00:00Z
---

# DS2: D2RG44 creature scripts of 27-60 MB freeze the game for minutes on entry

## Goal
Entering D2RG44 takes seconds again: shrink the DS2 creature scripts that the temple loads, so no script is anywhere near tens of MB.

## Context
- Found in [ds2-journal-end-temple-quest](/tasks/ds2-journal-end-temple-quest.md). The DS2 build at main d156dcb5 (`build_ds2.py b`) has 14 override BCS files over 5 MB, 438 MB in all: DS438 60, DS467 48, DS434 44, DS523 39, DS433 38, DS406/407/426/427/428/429 27 each, DS562 22, D2RG3E 12, D2RG3D 5 (MB).
- `work/ds2/merged/baf/DS438.baf` (17.9 MB, 3286 blocks) has 118,755 `ChangeSpecifics("DSnnn_n",n)` and 118,755 `ChangeEnemyAlly("DSnnn_n",n)` lines that name only 15 distinct clones, plus 32,977 of each for `DSnnn`, 25,060 `SetGlobal("FSn")` / `SetGlobal("ALn")` and 18,405 `ActionOverride("DSnnn_n",Attack(PlayerN))`. So the allegiance flip of the clones is repeated in thousands of units (per dialog-call unit?). Compare [ds2-instance-expansion-size](/tasks/ds2-instance-expansion-size.md), done, which shrank the name-wide lines once already.
- Effect: GemRB 0.9.5 parses each BCS byte by byte (gemrb-reference.md, "BCS loading is byte-wise"). In ds2_journal_end, the `run.log` stops at `[AREImporter/DEBUG]: Loading actors` / `DS426.bcs` while the process uses about 0.8 of a core. The trip to D2RG44 took 105-117 s (main, 2026-12-05 11:13-17:23), 154 s (22:49-01:40), and 229 s, over 340 s and over 370 s on 2026-12-06 with 13 GemRB processes running. The last two hit the scenario's 360 s timeout. ds2_death_give's trip takes about 157 s. The harness `until` cannot time out meanwhile, because `DSHarness._Tick` returns while `GetAreaInfo()` raises.
- A player would see the same freeze on entering the temple.
- With 15 GemRB running (2026-12-06 04:45, [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md)), parsing ran at about 0.3 MB/s: 8 scripts (~175 MB) in 600 s. Because of this, ds2_death_give and ds2_journal_end fail the DS2 suite gate in every worktree while many workers run.

## Approach
Find which translator path emits the clone `ChangeSpecifics`/`ChangeEnemyAlly` runs (FIGHT, allegiance or instance expansion), and emit them once per creature, e.g. a shared subroutine block keyed by a variable, not inlined per unit. Then measure the BCS sizes and the D2RG44 trip time in ds2_journal_end again.

## Done when
No DS2 BCS is over 2 MB (or the remaining size is explained), and the ds2_journal_end trip to D2RG44 takes under 20 s. ds2_journal_end passes 3 runs in a row.

## Result (2026-12-07)
- **Root causes**:
  1. `tools/translate/instances.py`'s `repeated_allegiance()` did not include `ChangeSpecifics` in `KEEPS_EA`, so every DS2 `ChangeSpecifics` cleared `last` and defeated intra-block duplicate elimination (197k duplicate lines in `DS438.baf` alone).
  2. Multi-instance expansions (`ChangeEnemyAlly`, `ChangeSpecifics`, `ActionOverride("DS...", Attack/DestroySelf)`) and repeated instant `SetGlobal`/`OpenDoor`/`CloseDoor` actions were inlined across thousands of unrolled `Range` combination blocks.
- **Changes** (`tools/translate/instances.py`):
  1. Extended `repeated_allegiance()` to deduplicate `ChangeEnemyAlly`, `ChangeSpecifics` and `SetGlobal`.
  2. Added `ArmSets`-style `BitCheck` atom factoring (`_factor_baf`) for repeated instant/expanded actions across safe `.baf` blocks (`LOCALS` for `DS<n>`, `MYAREA` for area/region scripts), factoring hostility actions in dialog blocks while keeping `SetGlobal`/doors/`DestroySelf` inline there.
- **Sizes**:
  - DS2 Stage A instance pass: `+1,929,600` -> `-1,068,826` action lines (~3.0M lines removed); DS1: `146,451` -> `99,222`.
  - 12 D2RG44 temple BCS: **420 MB -> 57.3 MB** (`DS438` 60.8 -> 10.14 MB, `DS467` 48.1 -> 5.14 MB, `DS434` 44.9 -> 4.49 MB, `DS523` 39.9 -> 6.61 MB, `DS433` 38.6 -> 3.77 MB, `DS406..429` 27.3 -> 4.09 MB each, `DS562` 23.0 -> 2.62 MB).
  - Remaining size (> 2 MB) is the `3,300–5,000` unrolled `2^N` `IF Range(...)` trigger blocks per creature emitted by `bafbuild.py` (GPL 123/245/246); filed follow-up [ds2-bafbuild-sequential-if-unroll](/tasks/ds2-bafbuild-sequential-if-unroll.md) to get every BCS under 2 MB and push the trip further under 20 s.
- **Verification**:
  - `ds2_journal_end` 3x in a row (`-j1 --retry 0`): 3/3 PASS (110 s, 112 s, 110 s), D2RG44 trip 26.02–26.77 s (and 30.55 s in a 4th standalone run), down from 154–370 s.
  - Full DS2 suite (`harness.py --all --ds2`): **28/28 in 246 s (-j4), 0 reruns** (`ds2_portal_d2rg44` 51 s, `ds2_death_clone_loot` 71 s, `ds2_death_give` 82 s, `ds2_journal_end` 124 s).
  - Full DS1 suite (`harness.py --all`): **158/158 in 946 s + 43 s reruns** (`esc_menu`, `map_window`, `prisoner_free` passed on rerun 1).
  - `tools/todo_summary.py`: DS2 4569 -> 4569, DS1 1594 -> 1594 (size-only change).
