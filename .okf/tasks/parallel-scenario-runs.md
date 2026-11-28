---
type: task
title: 'Run the scenario suite in parallel'
description: 'The full suite (34 scenarios, ~15 s each) takes ~8–9 min run one at a time. Give each run its own folder, cache and log so 3–4 GemRB instances can run at once, and add a one-command full-suite runner.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, .okf/testing/scenario-format.md, .okf/testing/play-test-harness.md, .okf/project/working-rules.md, .okf/project/task-workflow.md, .okf/project/resume.md]
tags: [harness, verification, speed]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T14:30:00Z
---

# Run the scenario suite in parallel

## Goal
Run the full scenario suite (required before every translator/build commit, and the user wants the full suite every time to catch regressions) in a few minutes instead of ~8–9, by running several scenarios at once. Same results, no scenario dropped.

**Result (2026-11-27):** `harness.py --all [-j N] [--retry N]` runs all 41 scenarios 4 at a time in 176 s (sequential `-j1`: 658 s, same 41/41 PASS). Each slot has its own folder, cache, saves and hidden desktop (`build/harness/slot<n>`, passed to DSHarness as `$DS_HARNESS_DIR`); failures are rerun alone and reported as flaky. Fixed on the way: a log-handle inheritance race between parallel CreateProcess calls, and a dialog page race in DSHarness (wait up to 3 s for the next page). `-j6` (128 s) shows more dialog-model drift, now [its own task](/tasks/harness-dialog-drift.md). Step 5 (condition-based waits) not done: the 2 s shutdown sleep only applies on timeout, so the gain is smaller than estimated.

## Context
- Measured 2026-11-27 (build/harness/runs): a scenario takes 8–30 s, ~15 s on average: ~4 s start-up (GemRB start plus area load, including fixed 1.5 s + 1.0 s settle waits in DSHarness.py), 4–18 s of steps, ~2 s shutdown (`time.sleep(2)` in harness.py `run`). Runs are sequential.
- Each run already gets its own hidden desktop, so windows don't clash. What blocks parallel runs is shared state:
  - `build/harness/current` (harness.py `CUR`): scenario.json, harness.cfg, events.jsonl, run.log, shots. It's wiped at each start (`shutil.rmtree(CUR)`). DSHarness.py finds it at a fixed path relative to itself (`DIR = .../harness/current`).
  - `CachePath` in the cfg (`build/cache`): GemRB clears and fills it at start-up.
  - `paths.LOG` (GemRB.log), which `archive_old_log` copies to playlogs before each run. Check whether GemRB writes it per instance or into the GemRB folder that all worktrees share.
  - `SavePath` (`build/saves`), if any scenario saves or loads.
  - `sync_guiscripts()` copies DSHarness.py and friends into the build's GUIScripts before each run (harmless if done once before the batch).
- Today there's no full-suite command: sessions loop over `tests/scenarios/*.json` by hand (some with retries).

## Approach
1. Per-run folder: `build/harness/run-<n>/` (or a temp dir) for scenario.json, cfg, events, log and shots. Pass its path to DSHarness through the cfg (a `DSHarnessDir=` key, or an env var) instead of the fixed `current` path. Keep `current` as the default for single runs so existing habits still work.
2. Per-run `CachePath` (inside the run folder), and per-run `SavePath` if scenarios touch saves.
3. A `--all` (or `tools/run_scenarios.py`) mode: sync GUIScripts once, run N at a time (default 3–4, `-j`), print one line per scenario plus a summary of failures with their report paths, exit non-zero on any failure. Archive each run as today.
4. Check CPU/GPU load: GemRB on hidden desktops may still render, so measure the best N, and check timing-sensitive scenarios (fixed waits) don't start failing under load.
5. Afterwards, maybe in its own task: swap fixed waits for condition checks (quit as soon as `done` is emitted instead of sleeping 2 s; settle on area loaded / party idle). That saves ~3–6 s per scenario on top.

## Done when
One command runs all scenarios in parallel, reports the same pass/fail as the sequential run (compare once), and the full suite takes under ~4 min.

## Depends on
- Nothing: this task can start now. It touches the same harness files as [harness-click-actor](/tasks/harness-click-actor.md); don't run the two at the same time.
