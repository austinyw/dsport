---
type: task
title: 'build_game.py runs on one core: parallelize its independent steps'
description: 'A build uses 100% of one core while the machine (16 cores / 32 threads) sits at ~15%; independent per-file steps (script compiles, sprites, CRE/ITM/area conversion) could run in a process pool.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches:
  - tools/build_game.py
  - tools/translate/driver.py
  - tools/translate/instances.py
  - tools/plain/dsrc.py
  - tools/plain/baf.py
  - tools/plain/areasrc.py
tags: [build, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:50:00Z
---

# build_game.py runs on one core

## Goal
`build_game.py ab` and `b` finish clearly faster by using several cores, with byte-identical output.

## Context
- Measured 2026-12-03 (click-scenarios-flaky-j4): during a main `build_game.py ab` its process held 100.3% of one core while total CPU was 14.8% and disk idle. Only `tools/music.py`, `harness.py`, `session.py` and `mainbuild.py` use concurrency today.
- Several builds run at once with 5+ workers; a process pool per build should be capped (e.g. `min(8, cpu_count // 4)`) so parallel workers do not oversubscribe.

## Approach
1. Profile one `ab` build (`python -m cProfile -o build/prof.out tools/build_game.py ab`) and list the stages by time.
2. Move the largest independent per-item loops to `concurrent.futures.ProcessPoolExecutor` (Windows: spawn, so workers need picklable, top-level functions); keep output order deterministic.
3. Compare the built `build/` tree byte for byte against a serial build.

## Done when
`ab` wall time drops by at least a third, the output is identical to a serial build, and the full `--all -j4` suite passes.

## Result
Done 2026-12-04: parallelized Stage A (`driver.drain` via speculative workers with deterministic queue-order commit + conflict fallback, plus `instances.expand_sources`) and Stage B (`dsrc.compile_dir`, `baf.compile_dir`, `areasrc.compile_dir`, `pack_area_art`) behind a capped `BUILD_WORKERS = min(8, cpu_count // 4)` pool (`DS_JOBS` override). `ab` dropped from 340.65s to 193.90s (-43.1%) and Stage B from 44.70s to 17.37s (-61.1%); 10,836/10,836 output files are byte-identical to serial; `harness.py --all -j4` passed 130/130.
