---
type: task
title: 'Let the harness seed GemRB''s RNG per run'
description: 'GemRB seeds its RNG from time(), so harness --all runs that start in the same second roll identical dice; a seed knob would let combat scenarios pin their dice and spread parallel runs over different seeds.'
status: draft
task_state: done
priority: 6
size: M
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, harness, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
sources:
  - id: bout-pacing-flaky
    resource: /tasks/bout-pacing-flaky.md
    title: 'Scenario bout_pacing is flaky under parallel runs'
---

# Let the harness seed GemRB's RNG per run

## Goal
`gemrb/core/RNG.cpp` seeds its `mt19937` from a hash of `time(NULL)`, once per process. In bout-pacing-flaky (2026-12-02), four `--all -j4` copies of `bout_pacing` started in the same second and produced the same combat log, attack for attack: one bad seed failed all four, and the rerun one at a time (a new second) passed. So parallel runs are not independent samples, and combat scenarios can't pin their dice. They can only loosen their expects, as bout_pacing now does.

Result (2026-12-03): done in part. GemRB has no seed knob (no cfg key, env var or console command) and dsport may not patch it, so the harness now writes a per-run `rng_seed` (the scenario's `"seed"`, else random) and `DSHarness.SpreadRandom` skips `rng_seed % 4096` rolls; the report prints `rng_seed N (skipped K rolls)`. Four `--all -j4` copies of `bout_pacing` launched in the same second (08:54:02) now gave four different combat logs (5-7 attacks, 23-29 s). Pinning/replaying dice by seed is not possible without a GemRB hook: asked in [upstream-rng-seed](/tasks/upstream-rng-seed.md) (needs-user), the work filed as [harness-rng-pin](/tasks/harness-rng-pin.md). Details: [Scenario format](/testing/scenario-format.md), "Dice".

## Approach
Check whether GemRB already takes a seed (a cfg key, an env var, or a debug console command). If not, a small local patch in `RNG.cpp` that reads an env var (for example `GEMRB_RNG_SEED`) would work. It could go upstream as a test hook, but ask first: see `.okf/reference/gemrb-upstream-mrs.md`. Then the harness passes a per-run seed (the scenario's `"seed"` if it sets one, else a random one written to the report so a failure can be replayed).

## Done when
Two runs of a combat scenario with the same seed give the same combat log, runs without a seed differ even when started in the same second, and the report prints the seed.
