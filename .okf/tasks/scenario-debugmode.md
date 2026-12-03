---
type: task
title: 'Scenario-requested DebugMode'
description: 'A scenario can name the GemRB DebugMode bits it needs ("debugmode": n); the harness sets them for that run only.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/debugmode-flags.md]
touches: [tools/harness.py, .okf/testing/scenario-format.md, .okf/testing/debugmode-flags.md, tests/scenarios/]
tags: [harness, debugging]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T19:00:00Z
---

# Scenario-requested DebugMode

## Goal
A scenario that depends on log lines only a DebugMode bit produces says so in its JSON and gets that bit; every other run stays at DebugMode 0.

Result (2026-12-03): scenario key `"debugmode": n` and `harness.py <name> --debugmode N` write `DebugMode=n` into that run's harness.cfg (ORed with the 4 of `--manual`/`--record`; an explicit `cfg.DebugMode` wins). `esc_menu --debugmode 4` got `DebugMode=4` and `Setting variable` lines; the full suite passed 112/112 and only `prisoner_free` (`record`) had a DebugMode line.

## Context
- [GemRB DebugMode flags](/testing/debugmode-flags.md): the bits, and why the test cfg sets none (debugmode-flags, 2026-11-27).
- `harness.run` already writes a per-run `harness.cfg` from the test cfg (filtering keys it owns: DSAutoTest, DSHarness, and for slots CachePath/SavePath), so each run, parallel slots included, can carry its own value.
- [Scenario format](/testing/scenario-format.md) for the JSON keys.
- No current scenario needs a bit: this guards future ones (otherwise a log-based check fails silently for lack of lines).

## Approach
1. Scenario key `"debugmode": n` (int, default absent = 0). In `run`, add `DebugMode` to the owned keys and append `DebugMode=n` when set.
2. Optionally a `--debugmode N` command-line override for one-off debugging of a failing scenario (replaces the "edit the test cfg by hand" tip).
3. Document the key in scenario-format and update the tip in debugmode-flags.

## Done when
A scenario with `"debugmode": 4` gets `DebugMode=4` in its harness.cfg and its run.log has `Setting variable` lines, while the other scenarios' harness.cfg have none; full suite passes.

## Depends on
- [DebugMode flags in tests](/tasks/debugmode-flags.md) (done).
