---
type: task
title: 'Measure concurrent builds; cap heavy stages machine-wide only if it helps'
description: 'With unattended workers several worktree builds and main''s background rebuild overlap. Measure wall time and peak memory for 1, 2 and 4 builds at once and add a counting lock for Stage A only if queuing beats running side by side.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/build_game.py, tools/buildlock.py]
tags: [workflow, build, sessions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T06:30:00Z
---

# Measure concurrent builds; cap heavy stages machine-wide only if it helps

## Goal
Know whether 4 builds at once (worker sessions in their worktrees plus main's background rebuild from `tools/mainbuild.py`) finish sooner side by side or queued, and cap them only if queuing wins.

Result (2026-12-02): no cap. Four builds at once finish in 711 s against 2640 s queued, peak 45 GB of 64.

## Context
- Split off [concurrent-main-rebuilds](/tasks/concurrent-main-rebuilds.md) (its optional item): main's rebuild no longer blocks `finish`, but it still runs beside the sessions' own builds.
- First number (concurrent-main-rebuilds, 2026-12-01, machine busy with other sessions): two `build_game.py ab` at once with separate `DS_OUT`/`DS_WORK` took 638 s each; one alone 621 s. So two at once cost almost nothing; 4 is unmeasured.
- A full build once peaked at 10.8 GB ([resume notes](/project/resume.md)); the machine has 64 GB and 32 logical CPUs.
- Builds in different checkouts share nothing but CPU, disk and memory (`paths.OUT`/`paths.WORK` per checkout, `WORK/.build.lock` per work folder, `buildstamp` uses a unique temp index).

## Approach
- In one worktree, run `build_game.py ab` with 1, 2 and 4 separate `DS_OUT`/`DS_WORK` pairs at once; record wall time per build and peak total memory (e.g. sample `Get-Process python` working sets every second).
- If 4 at once takes longer in total than 4 queued, or memory gets near the limit, add a machine-wide counting lock (N slot files under the main checkout's `.git/`, `buildlock`-style) around Stage A; otherwise record the numbers and close.

## Done when
- The measurements are written here, and either a cap is in place with its slot count justified, or the task says why none is needed.

## Measurements (2026-12-02)
`build_game.py ab` in this worktree, each build with its own `DS_OUT`/`DS_WORK` under `build/conc/`, all started together; memory = machine-wide used RAM (GlobalMemoryStatusEx) sampled every second. The machine was busy with other worker sessions (24-28 GB used before each run, about 22 python processes).

| builds at once | wall per build | queued equivalent | used RAM before -> peak |
|---|---|---|---|
| 1 | 660 s | 660 s | 24.2 -> 35.4 GB |
| 2 | 683, 683 s | 1320 s | 28.0 -> 38.0 GB |
| 4 | 711 s each | 2640 s | 26.9 -> 45.0 GB |

All seven builds exited 0. The four finished within 70 ms of each other. That is not a shared lock: file mtimes show them drifting by up to 2 s mid-Stage A, all ending Stage A within 1 s, and Stage B is 43 s of deterministic work.

## Decision: no cap
Side by side wins by 3.7x at four builds (each build is single-threaded Python on a 32-thread machine), and the peak left 19 GB free beside the other sessions. A counting lock would only make builds wait. Revisit if a build goes multi-process ([faster-builds](/tasks/faster-builds.md)) or `workers.py` runs well over four builds at once.