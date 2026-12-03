---
type: task
title: 'Merge equal dialog alternatives outside collapse mode too'
description: 'DialogBuilder.merge_alts (OR of alternatives with the same actions and target) only runs in collapse mode; run everywhere it cuts DS2 G0460001 from 279 MB to 17 MB. Changes DS1 output, so it needs the harness.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [tools/translate/dlgbuild.py]
tags: [ds2, ds1, translation, dialogs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:00:00Z
---

# Merge equal dialog alternatives outside collapse mode too

## Goal
`branch` merges its equal alternatives (same actions and target, conditions OR-ed) in every mode, not only in collapse mode, so the biggest DS2 dialogs shrink and DS1's too.

## Context
- Added in [ds2-loop-dialogs-size](/tasks/ds2-loop-dialogs-size.md); see "Merged alternatives" in [Translator internals](/translation/translator-internals.md). It is collapse-only there to keep DS1 byte-identical.
- Experiment (2026-12-03, `(self.collapse or 1)` in `branch`, DS2 region 01 via scratch `build/try_full.py tools ds2 <out> 01`): G0460001 292161 → 25079 transitions (279 MB → 17 MB), S047BCA0 297576 → 24705 (268 MB → 15.5 MB). A full DS2 translation still writes 23 `.d` files over 20 MB, 4.3 GB in all; most are region 01's.
- Region 01's build time is [ds2-region01-dialog-cost](/tasks/ds2-region01-dialog-cost.md) (same file; may shrink with this).
- Risks: transition order changes (the merged alternative takes the place of the first one); conditions grow (OR in CNF, capped by `MAX_CLAUSES`); `dlint` stale-read checks may see new shapes. RandomNum forks are not merged (their fall-through relies on order).

## Approach
Drop the `self.collapse` gate, compare DS1 `.d` sizes and a sample of merged transitions, run `tools/plain/dlint.py` on the DS1 sources and `tools/harness.py --all`, then time a full DS2 translation.

## Done when
`harness.py --all` passes, dlint shows no new issues, and DS2's largest `.d` is under ~20 MB.
