---
type: task
title: 'DS2: D2RG44 creature scripts of 27-60 MB freeze the game for minutes on entry'
description: 'DS438.BCS is 60 MB, and 13 more DS2 scripts are over 5 MB (438 MB in all). Most of it is clone allegiance lines repeated thousands of times. Entering the Temple of the Cosmos (D2RG44) parses them byte by byte and hangs for 2-6 minutes, so ds2_journal_end runs past its 360 s timeout.'
status: draft
task_state: proposed
priority: 2
size: M
parent: ds2-journal-end-temple-quest
depends_on: []
touches: [tools/translate]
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
