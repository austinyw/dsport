---
type: task
title: 'DS2: BCS scripts still over 2 MB after the side-block change (DS438/467/434/433, D2RG3E/3D/32, DS562, DS73/156/194x)'
description: 'ds2-bafbuild-sequential-if-unroll fixed the 2^N unroll of plain IF runs (DS406..429, DS523), but 13 DS2 BCS still exceed 2 MB, driven by other patterns (budget-cut units with many creature-state literals in GPL 245/246, area init paths).'
status: draft
task_state: proposed
priority: 4
size: M
parent: ds2-bafbuild-sequential-if-unroll
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size, performance]
generated:
  by: claude
  at: 2026-12-10T00:00:00Z
---

# DS2: BCS scripts still over 2 MB

## Goal
Find and fix the patterns behind the DS2 BCS that still exceed 2 MB after [ds2-bafbuild-sequential-if-unroll](/tasks/ds2-bafbuild-sequential-if-unroll.md), so no DS2 BCS is over 2 MB (that task's "done when", not met by it alone).

## Justification
These scripts are loaded and evaluated by GemRB every script pass of their actor or area; 10 MB scripts cost load time and memory, and the remaining size is mostly duplicated trigger lists, not behaviour.

## Context (worktree build, 2026-12-10, after the side-block change)
- BCS sizes: `DS438` 10.98 MB, `D2RG3E` 8.0, `DS467` 5.3, `DS434` 4.7, `D2RG3D` 4.5, `DS433` 3.8, `DS562` 2.6, `DS73`/`DS156`/`DS1941`/`DS1943`/`DS1944` 2.57 each, `D2RG32` 2.5 (on main these were the same or larger; DS406..429 and DS523 went from 4.1/6.6 MB to under 70 KB).
- `DS438` is one handler, CREATE_ATTACK_TRIGGER GPL 246@0x011b: 138 resume units of ~36 blocks, 1,771 "branch budget" cuts, 122 "loop" cuts. Its block triggers are long lists of `InMyArea("DSnnn")` / `!StateCheck("DSnnn",2048)` / `GlobalGT("DSRG<oid>_<n>_<m>","MYAREA",0)` literals. GPL 246 calls GPL 245@0x04ed and runs a CLONE loop (`WHILE lnum[0] > 0` with a 15-case COMPARE, 0x02b6..0x0417), not a run of plain IFs, so the side blocks do not apply.
- Side blocks need a run of at least two plain IFs (`InitBuilder.side_next`): a lone one only splits a path into Continue() blocks that cannot merge, which made `DS438` grow 10.1 -> 11.0 MB in a first try.

## Approach
Per script, count blocks per resume unit and the instruction behind each budget cut (`// resume: branch budget` lines), then decide per pattern: e.g. side blocks for IFs whose body is a call to straight-line code, or a cheaper existence test per creature.

## Done when
No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass.
