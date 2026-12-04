---
type: pattern
title: "Dialog evaluation order"
description: "GemRB evaluates a state's triggers before the incoming transition's queued actions run."
status: draft
tags: [dialog, gemrb, stale-read]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-5d916e75809e63a942dc104bab36cdd7ab36e68f
    resource: git:5d916e75809e63a942dc104bab36cdd7ab36e68f
    last_modified: 2026-11-23T18:56:35Z
  - id: git-e12aaa1b63942bd753783414ed1ffeb8124188c3
    resource: git:e12aaa1b63942bd753783414ed1ffeb8124188c3
    last_modified: 2026-11-23T22:04:43Z
---

# Dialog evaluation order

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/DialogHandler.cpp` ([map](/engine/index.md#gemrb-side-map)).

A runtime `Global()` check in a target state's triggers runs before the incoming transition's queued actions, so it can read a stale value. The translator therefore keeps variables written by pending actions when widening ([Dialog translation](/translation/dialog-translation.md)), and `dlint.py` reports remaining stale reads ([Dialog verification tools](/testing/dialog-verification-tools.md)). The harness reproduces the engine's rule for which replies are offered (`Options()` in DSHarness, [Play-test harness](/testing/play-test-harness.md)). The rules are noted in [GemRB reference](/reference/gemrb-reference.md) and [GemRB practicalities](/engine/gemrb-practicalities.md).
