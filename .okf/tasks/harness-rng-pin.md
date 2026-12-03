---
type: task
title: 'Pin combat dice in scenarios through a GemRB seed hook'
description: 'Once GemRB can be seeded (upstream-rng-seed), make the harness seed it from rng_seed so the same seed replays the same combat.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/upstream-rng-seed.md]
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py]
tags: [testing, harness, gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
sources:
  - id: harness-rng-seed
    resource: /tasks/harness-rng-seed.md
    title: 'Let the harness seed GemRB''s RNG per run'
---

# Pin combat dice in scenarios through a GemRB seed hook

## Goal
With the seed hook the user chose in [upstream-rng-seed](/tasks/upstream-rng-seed.md) (an upstream MR first, its own needs-user submit task, as in [upstream MRs](/reference/gemrb-upstream-mrs.md)), seed GemRB from the run's `rng_seed` instead of `DSHarness.SpreadRandom`'s roll skipping, and feature-detect it so stock GemRB without the hook still spreads runs.

## Done when
Two runs of `bout_pacing` with the same `"seed"` give the same combat log, runs without one differ even when started in the same second, and the report prints the seed.

## Depends on
[upstream-rng-seed](/tasks/upstream-rng-seed.md), and the hook being in the GemRB the harness runs.
