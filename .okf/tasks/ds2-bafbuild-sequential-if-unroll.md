---
type: task
title: 'DS2: bafbuild unrolls sequential independent IFs into 2^N blocks (DS438/DS406..429)'
description: 'After instances.py factored out expanded actions (420 MB -> 57.3 MB across the 12 temple BCS), DS438 (10.1 MB), DS523 (6.6 MB), DS467 (5.1 MB) and DS406..429 (4.1 MB each) still have 3,300-5,000 IF blocks because bafbuild unrolls sequential independent IF Range(...) branches in GPL 123/245/246 into their full Cartesian product.'
status: draft
task_state: open
priority: 4
size: M
parent: ds2-temple-creature-script-size
depends_on: [/tasks/ds2-temple-creature-script-size.md]
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size, performance]
generated:
  by: antigravity/gemini
  at: 2026-12-07T08:30:00Z
---

# DS2: bafbuild unrolls sequential independent IFs into 2^N blocks

## Goal
Emit sequential independent `IF` statements in GPL handlers (e.g. GPL 123's 8 independent `IF Range(DSnnn, 19)` checks in `DS406..429`, GPL 245/246 in `DS438`/`DS467`/`DS434`/`DS433`) as linear chained blocks (or `Continue()` blocks) instead of their `2^N` Cartesian product, shrinking every remaining DS2 BCS under 2 MB.

## Context
- Found in [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md): after `instances.py` deduplicated `ChangeSpecifics`/`SetGlobal` and factored repeated instant/expanded actions into `BitCheck` atoms, the 12 D2RG44 temple scripts dropped from 420 MB to 57.3 MB (`DS438` 60.8 -> 10.1 MB, `DS467` 48.1 -> 5.1 MB, `DS434` 44.9 -> 4.5 MB, `DS523` 39.9 -> 6.6 MB, `DS433` 38.6 -> 3.8 MB, `DS406..429` 27.3 -> 4.1 MB each, `DS562` 23.0 -> 2.6 MB).
- Almost all of the remaining size is the `3,300–5,000` `IF` trigger blocks per creature: e.g. `DS406.baf` has 3,490 blocks with all combinations of `Range(Player1,57)`, `GlobalGT("DSRG407_57","MYAREA",0)`, `GlobalGT("DSRG552_57",...)`, `DSRG428_57`, `DSRG429_57`, `DSRG426_57`, `DSRG427_57`, `DSRG523_33`.

## Approach
In `tools/translate/bafbuild.py`, detect sequential `IF` statements whose condition does not depend on variables modified by earlier siblings (or cut at a step-variable stage between independent `IF`s) so `N` sequential `IF`s emit `O(N)` blocks instead of `2^N`.

## Done when
No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass.
