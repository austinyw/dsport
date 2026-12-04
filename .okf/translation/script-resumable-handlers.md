---
type: pattern
title: "Script resumable handlers"
description: "Long translated handlers are cut into resumable units tracked by P state globals."
status: draft
tags: [translator, scripts, state]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-063e0df07b1d35ca783acaad92e75817828b5b41
    resource: git:063e0df07b1d35ca783acaad92e75817828b5b41
    last_modified: 2026-11-24T02:39:17Z
  - id: git-453df361bf72e2af82b4735cab6907e156275675
    resource: git:453df361bf72e2af82b4735cab6907e156275675
    last_modified: 2026-11-24T02:39:37Z
---

# Script resumable handlers

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/architecture/main-loop.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

A handler can be cut at a branch budget, a loop, or a stale read, and must continue later from saved state. `bafbuild.py` emits resumable units with a `P<..>` state global (PC globals), one block per tick, so that a loop or a stale-variable condition never becomes a runtime check. See [GemRB script execution](/engine/gemrb-script-execution.md) and [Object triggers](/translation/object-triggers.md).
