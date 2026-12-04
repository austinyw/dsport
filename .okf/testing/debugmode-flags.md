---
type: reference
title: "GemRB DebugMode flags"
description: "What each DebugMode bit logs, and which ones the play and test cfgs set (play: 4 in traced builds; tests: none)."
status: draft
tags: [harness, debugging, gemrb, cfg]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
sources:
  - id: manpage
    resource: https://gemrb.org/Manpage.html
    title: "GemRB manpage (local copy: ../man/man6/gemrb.6, DebugMode)"
---

# GemRB DebugMode flags

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/runbooks/debugging.md`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/Debug.h` ([map](/engine/index.md#gemrb-side-map)).

`DebugMode=n` in a GemRB cfg is a bitfield (manpage; default 0):

| Bit | Logs / enables |
|---|---|
| 1 | count references |
| 2 | cutscene warnings |
| 4 | variable warnings: every `Setting variable(...)` and `CheckVariable ...` as `[GameScript/DEBUG]` |
| 8 | action warnings: `Executing` / `Compiling:` / `[GameScript/WARN]: Action: n name(...)` for every script action |
| 16 | trigger warnings |
| 32 | views debug mode |
| 64 | window debug mode |
| 128 | font debug mode |
| 256 | text debug mode |
| 512 | pathfinding debug mode |
| 1024 | projectiles debug mode |

Map debug drawing is a separate setting, `GCDebug` (infopoints, containers, doors, walls, searchmap, fog layers).

## What dsport sets (2026-11-27, debugmode-flags)
`build_game.write_cfgs` writes:
- **Play cfg** (`build/darksun-ds1.cfg`): `DebugMode=4` in traced builds (`DS_TRACE`, default on), nothing with `DS_TRACE=0`. Bit 4 is what lets `tools/plain/dlgtrace.py` read the `DT<dialog>` writes of a manual play session from GemRB.log ([Dialog path tracing](/testing/dialog-path-tracing.md)).
- **Test cfg** (`build/darksun-ds1-test.cfg`): no DebugMode. The harness never parses variable lines: DSHarness reads `DT<dialog>` and the global diff in-engine, so bit 4 there was only log volume. Exception (2026-12-02, harness-record-play): a `--manual` or `--record` run adds `DebugMode=4` to its own cfg, and `harness.py play_log` turns the variable lines into the play transcript ([Play-test harness](/testing/play-test-harness.md)).

Measured on the full suite (43 scenarios, -j6, all passing in each case):

| Test cfg | run.log total | Notes |
|---|---|---|
| `DebugMode=4` (before) | 4.1 MB, 75k lines | 54k of them `CheckVariable` debug lines |
| `DebugMode=24` (8+16) | 56 MB | 380k `Executing`, 230k `Compiling:` lines; no new real warnings found |
| `DebugMode=0` (now) | 1.5 MB | remaining lines: CharAnimations/ResourceManager errors, plugin loading |

A scenario whose checks need a bit's log lines says so with `"debugmode": n` ([Scenario format](/testing/scenario-format.md)); the harness writes `DebugMode=n` into that run's own `harness.cfg` only, so parallel slots and other scenarios stay at 0 (2026-12-03, scenario-debugmode). To debug a failing scenario's script flow, run it once with `harness.py <name> --debugmode 8` (or 24); expect ~10x log size.
