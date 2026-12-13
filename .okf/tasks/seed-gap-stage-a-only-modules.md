---
type: task
title: 'seed_gap: count only modules Stage A runs, not Stage B compilers'
description: 'buildstamp.seed_gap treats every tools/ file in the Stage A stamp as a Stage A input, including Stage B-only compilers such as tools/plain/dsrc.py, so a gate fail can trigger an ab rebuild that Stage B alone would have fixed.'
status: draft
task_state: proposed
parent: stage-a-seed-gap-fail-hint
priority: 4
size: S
depends_on: []
touches: [tools/buildstamp.py]
tags: [build, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T22:50:00Z
---

# seed_gap: Stage A modules only

## Approach
1. The Stage A stamp's `files` covers every module that build_game.py / build_ds2.py import (`build_modules`), Stage B compilers included. In this worktree (seed 59a29b0c, fork f0d84c67), all 7 gap scenarios came from b703b980 through `tools/plain/dsrc.py`, which only Stage B runs. Because `session.py gate` always builds `b` before the gate, a dsrc.py change is already in the game.
2. Narrow the gap check to the modules Stage A imports. For example, run `build_modules` from Stage A's entry functions, or keep a list of Stage B-only modules. Then a fail caused only by a Stage B module gets neither the `stale seed:` line nor the `ab` rebuild.

## Justification
Each false match costs one needless `ab` (~5-6 min, holding a build-pool slot) and a misleading `stale seed:` line. This happens only when a gap scenario fails, so the cost is rare. That is why it has priority 4.

## Done when
- With the 59a29b0c seed, `seed_gap()` no longer lists the scenarios that b703b980 changed only through `tools/plain/dsrc.py`, while a gap commit that changes a Stage A translator (for example `tools/translate/dlgbuild.py`) is still listed.
