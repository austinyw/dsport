---
type: task
title: 'Shared trigger arms in handler scripts'
description: 'bafbuild.ArmSets only covers area inits; handler scripts (D1RG0B03: 0.72 MB, TP1309 47 arms in each of 3 paths) still repeat the same arms per path.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/init-shared-tail.md]
touches: [tools/translate/bafbuild.py]
tags: [performance, scripts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T04:00:00Z
---

# Shared trigger arms in handler scripts

## Goal
Handler scripts whose paths no longer each repeat the same trigger arms.

## Context
- [init-shared-tail](/tasks/init-shared-tail.md) moved area-init arms into `bafbuild.ArmSets` (atoms + bitmask, `BitCheck` blocks with `Continue()` at the top of the script). See [translator internals](/translation/translator-internals.md), "Shared trigger arms".
- Not covered: region handler scripts (`<AREA><nn>`, e.g. D1RG0B03: 254 blocks, 1,640 arms, unchanged at 0.72 MB) and object-trigger handlers sorted into dispatch scripts (`TP1309`, `TP1254`, `TN1378` in D1RG28/D1RG1D).
- Open questions: in a dispatch script several handlers share one file, so the arm blocks must sit above all of that handler's blocks but may be below other handlers'; actor hosts need `ActionListEmpty()` on resume (a new block `Stop()`s their queue), so arm blocks there may wait; region scripts may only run while triggered (check GemRB InfoPoint script cadence).

## Done when
D1RG0B03 and D1RG28 sizes measured before and after; all scenarios pass.
