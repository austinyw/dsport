---
type: tool
title: "Dialog path tracing"
description: "DT<dialog> globals and dlgtrace.py recover which dialog path was taken from the GemRB log."
status: draft
tags: [dialog, tracing, debug]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    resource: git:df9ac586bc25f6ecca5b6e53d6a2dde0809cae95
    last_modified: 2026-11-23T19:06:45Z
  - id: session-3e63db86-3ecc-4503-96aa-b3372f5e25a6.jsonl-10
    resource: session:3e63db86-3ecc-4503-96aa-b3372f5e25a6.jsonl:10
    last_modified: 2026-11-23T21:21:36Z
  - id: git-b46b2d5cb305b941a6084e5bb65e59fa6d906347
    resource: git:b46b2d5cb305b941a6084e5bb65e59fa6d906347
    last_modified: 2026-11-23T21:57:24Z
  - id: git-e12aaa1b63942bd753783414ed1ffeb8124188c3
    resource: git:e12aaa1b63942bd753783414ed1ffeb8124188c3
    last_modified: 2026-11-23T22:04:43Z
---

# Dialog path tracing

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/DialogHandler.cpp` ([map](/engine/index.md#gemrb-side-map)).

GemRB only records variable writes, so in dev builds every dialog transition sets `DT<dialog>` (value state*1000 + transition + 1, so 0 means it never ran; before 2026-11-26 it was without the +1, and state 0 transition 0 could not be told from an unset variable). `DebugMode=4` (play cfg only, see [GemRB DebugMode flags](/testing/debugmode-flags.md)) logs the write; `tools/plain/dlgtrace.py` parses the `SetVar` lines of GemRB.log, resolves states from the `.d` sources, prints the conversation (flagging `(jump: expected ..., now at ...)` when the state is not the expected one) and archives the log to `build/playlogs/`. The trace is switched by `DS_TRACE` (default on) in `build_game.py` and `dsrc.compile_dir`. The harness uses the same variable diff to attribute global changes to a choice ([Play-test harness](/testing/play-test-harness.md)).

## Pinned randomness (2026-11-27, harness-dialog-drift)
Traced builds also compile every dialog `RandomNum(n,k)` (all are top-level, positive trigger lines: 296 in state triggers, 24915 in transitions) as `OR(2) Global("DSRAND","GLOBAL",k) Global("DSRAND","GLOBAL",0)` + `OR(2) Global("DSRAND","GLOBAL",k) RandomNum(n,k)`, i.e. (DSRAND = k) or (DSRAND = 0 and RandomNum). Play leaves DSRAND at 0, so nothing changes; the harness sets it (scenario `"random"`, default 1) and its own trigger evaluation reads `RandomNum(n,k)` as DSRAND = k, so the engine and the harness take the same random root and reply branch. Cost: DLG total 112.3 -> 114.7 MB. `dsrc.pin_random`, `DSHarness.PinRandom`.

**Stale trace values** (task harness-dt-trace-stale-value, 2026-12-06): `DSHarness.Choose` sets `DT<dlg>` of the dialog it believes is open to 0 just before each scripted choice (after flushing `CheckEffects`), so only that choice's own write can match. Before, a step naming a dialog whose transition had already run earlier in the scenario (`ds2_journal_end` naming `S124BBDC` for the second and third statues, which open `S124BBDE` / `S124BBE0`) was reported traced on the old value. The 0 writes show up in `DebugMode=4` logs; `harness.py play_log` and `tools/plain/dlgtrace.py` skip them. Scenario `dialog_trace_stale` (`"expect_trace_mismatch": true`) checks that a wrong dialog with a stale value now fails the trace check.
