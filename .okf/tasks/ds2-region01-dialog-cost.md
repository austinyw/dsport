---
type: task
title: 'DS2 region 01 scripts take 6.5 minutes (script-started dialogs)'
description: 'translate_inits for DS2 region 01 takes 390 s of the ~10 min full DS2 translation: about 24 script dialogs of GPL 46/47 at ~9 s each, many hitting MAX_STATES before a retry passes.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/dlgbuild.py, tools/translate/driver.py]
tags: [ds2, translation, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T01:00:00Z
---

# DS2 region 01 scripts take 6.5 minutes (script-started dialogs)

## Goal
DS2 region 01's script translation costs well under its current 390 s (all other DS2 regions take under 70 s; DS1's full translation takes ~350 s).

## Context
- Measured in [ds2-script-translation-stall](/tasks/ds2-script-translation-stall.md) (2026-12-03).
- The time is in dialogs the region's scripts start: G0460001 (talk) and S046xxxx / S047xxxx (GPL 46 @0x1, 0x14a, 0x2a3, 0x448, 0x4b4, 0x4da, 0x546, 0x5bc, 0x612, 0x984, 0x1d5b, 0x1dc0; GPL 47 @0x71, 0x298): ~35,000-60,000 runs, ~175,000-335,000 memo copies and 1,000-1,500 states each, 7-10 s per try; several hit `MAX_STATES` (1500) on the first try and pass on the second.
- Many start at different offsets of the same chunk and reach the same states: the builds may share most of their work.
- Since [dialog-merge-alts-everywhere](/tasks/dialog-merge-alts-everywhere.md) (2026-12-03) all DS2 talk dialogs translate in 184 s with G0460001 at 17 MB; re-measure region 01 (talk and scripts) before working on this.

## Approach
Profile one (e.g. S0465BEF) with cProfile; check whether the dialogs from one chunk could share a memo or be merged, or whether the first try could start at a lower widen when a sibling already needed it.

## Done when
Region 01's `translate_inits` takes under ~2 minutes with the same dialogs built, and DS1 sources stay identical.
