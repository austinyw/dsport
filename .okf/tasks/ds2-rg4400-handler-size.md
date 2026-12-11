---
type: task
title: 'DS2: D2RG4400 BCS over 2 MB (GPL 124@0x05c9 move handler, wide conditions)'
description: 'D2RG4400 (move-trigger handler GPL 124@0x05c9, region 44) is 3.6 MB BCS from 458 blocks in 16 units with 2963 TODOs; join cuts do not shrink it.'
status: draft
task_state: proposed
priority: 4
size: M
parent: ds2-bcs-shared-tail-units
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size]
generated:
  by: claude
  at: 2026-12-11T00:00:00Z
---

# DS2: D2RG4400 BCS over 2 MB

## Goal
Bring D2RG4400.BCS (3,596,941 B on main's build and with join cuts alike) under 2 MB.

## Justification
It is a proximity region script, run every tick while the region is loaded; the parent task's join cuts left it
unchanged because its size is not a tail repeated per resume unit: 16 units, 458 blocks (114 `Continue()`),
59 `branch budget` cuts, 1.44 MB BAF (about 7.8 KB BCS per block: wide conditions), and 2963 TODO notes.

## Approach
Find what makes its triggers wide (`tools/translate/bafbuild.py` paths of GPL 124@0x05c9) and whether the 2963
TODOs hide one untranslated construct repeated per path; measure per block before and after.

## Done when
D2RG4400.BCS is under 2 MB and the DS2 suite passes.
