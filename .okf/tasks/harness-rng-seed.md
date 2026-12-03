---
type: task
title: 'Let the harness seed GemRB''s RNG per run'
description: 'GemRB seeds its RNG from time(), so harness --all runs that start in the same second roll identical dice; a seed knob would let combat scenarios pin their dice and spread parallel runs over different seeds.'
status: draft
task_state: in-progress
priority: 6
size: M
depends_on: []
touches: [tools/harness.py]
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

## Approach
Check whether GemRB already takes a seed (a cfg key, an env var, or a debug console command). If not, a small local patch in `RNG.cpp` that reads an env var (for example `GEMRB_RNG_SEED`) would work. It could go upstream as a test hook, but ask first: see `.okf/reference/gemrb-upstream-mrs.md`. Then the harness passes a per-run seed (the scenario's `"seed"` if it sets one, else a random one written to the report so a failure can be replayed).

## Done when
Two runs of a combat scenario with the same seed give the same combat log, runs without a seed differ even when started in the same second, and the report prints the seed.
