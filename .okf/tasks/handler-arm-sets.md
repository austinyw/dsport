---
type: task
title: 'Shared trigger arms in handler scripts'
description: 'bafbuild.ArmSets only covers area inits; handler scripts (D1RG0B03: 0.72 MB, TP1309 47 arms in each of 3 paths) still repeat the same arms per path.'
status: draft
task_state: done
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

## Result (2026-12-02)
- Region scripts `<AREA><nn>` now use ArmSets: GemRB runs a proximity/travel region's script every tick (`Map::UpdateScripts` -> `InfoPoint::Update` -> `TickScripting`), so their arm blocks land on the next tick as in area inits.
- Dispatch scripts: `units_baf(arm_out=...)` returns a handler's arm blocks separately; the writer puts the blocks of all `click` / `area` hosted handlers at the top of the script (for areas above the bout and init blocks). Actor and sensor hosts keep arms inline (an arm block would `Stop()` the queue their handler ordered).
- Sizes: D1RG0B03 BAF 261,916 -> 226,560 B, BCS 727,214 -> 587,671 B. D1RG28 unchanged (322,351 B BAF): TP1309's 3 paths no longer carry trigger arms; what they repeat is 46 local-variable resets per path, filed as [handler-local-resets](/tasks/handler-local-resets.md). No other script changed (all BAF 9.80 -> 9.77 MB).
- Untested edge: a click handler that deactivates its own info point would delay its arms until the point is active again (no current script has click-hosted arm blocks).
- `tools/harness.py --all`: 96/96 passed (follow_clone, init_arm_sets flaky in parallel, passed on rerun).