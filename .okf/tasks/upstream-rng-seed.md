---
type: task
title: 'Ask: propose a GemRB RNG seed hook upstream?'
description: 'GemRB seeds its RNG from time() with no way to set a seed; dsport may not patch GemRB, so pinning combat dice in scenarios needs an upstream change. Needs the user to decide whether to propose one.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: []
tags: [testing, harness, gemrb, upstream]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
sources:
  - id: harness-rng-seed
    resource: /tasks/harness-rng-seed.md
    title: 'Let the harness seed GemRB''s RNG per run'
---

# Ask: propose a GemRB RNG seed hook upstream?

**Decision (user, 2026-12-04): no.** No seed hook proposed upstream: it would pin only the dice, not GemRB's timing, and the parallel "same dice" problem is already solved by [harness-rng-seed](/tasks/harness-rng-seed.md). Revisit only if combat scenarios start failing in ways that cannot be reproduced.

## Goal
Decide whether to offer GemRB upstream a way to seed its RNG, so harness scenarios can pin combat dice and replay a failed run.

## Context
- `gemrb/core/RNG.cpp` (`RNG::RNG()`) seeds a `thread_local` `mt19937` from a hash of `time(NULL)`, once per thread. No cfg key, env var, command-line flag or console command sets it (checked in `gemrb-wt/ship` and every `gemrb-wt/pr-*` tree, 2026-12-03).
- dsport may not modify GemRB locally ([Working rules](/project/working-rules.md), "Never modify GemRB"), so the only route is an upstream MR ([upstream MRs](/reference/gemrb-upstream-mrs.md)).
- [harness-rng-seed](/tasks/harness-rng-seed.md) already spreads parallel runs (each skips `rng_seed % 4096` rolls), which fixed the "same second, same dice" problem. What is still missing is replay: the same seed does not give the same combat.

## Question for the user
Propose upstream a seed knob? Options: (a) an env var such as `GEMRB_RNG_SEED` read in `RNG::RNG()`; (b) a cfg key; (c) a GUIScript `GemRB.SeedRandom(n)` (the harness could call it from DSHarness, no env needed; only the main thread's RNG would be seeded, which is where game logic rolls). (c) fits GemRB's style best. Or don't bother: rule checks without pinned dice are enough.

## Done when
The user has answered; if yes, [harness-rng-pin](/tasks/harness-rng-pin.md) does the work.
