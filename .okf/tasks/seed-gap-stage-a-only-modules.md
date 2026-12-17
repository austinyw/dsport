---
type: task
title: 'seed_gap: count only modules Stage A runs, not Stage B compilers'
description: 'buildstamp.seed_gap treats every tools/ file in the Stage A stamp as a Stage A input, including Stage B-only compilers such as tools/plain/dsrc.py, so a gate fail can trigger an ab rebuild that Stage B alone would have fixed.'
status: active
task_state: done
parent: stage-a-seed-gap-fail-hint
priority: 4
size: S
depends_on: []
touches: [tools/buildstamp.py]
verify_none: 'tools/buildstamp.py is in NOT_BUILD (not a game build input); verified stage_a_modules() and seed_gap() with unit checks against 59a29b0c..f0d84c67 and synthetic Stage B-only / DS2-only commits.'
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

## Result
- Added `buildstamp.stage_a_modules(lay)` (AST reachability from `extract()` in `build_game.py` / `build_ds2.py`, skipping `__main__` guards and `selftest()` helpers) and narrowed `seed_gap(lay)` to it: excludes Stage B-only modules (`tools/plain/baf.py`, `tools/check_anims.py`, `tools/resolution.py`, `tools/pregens.py`) and, for DS1, DS2-only Stage A modules (`tools/build_ds2.py`, `tools/translate/submaps.py`, etc.). Kept `tools/plain/dsrc.py` in Stage A because `translate/dlgbuild.py` (`immediate`) and `translate/driver.py` (`TraTable`, `write_d`) import and execute it in Stage A (proven by `dlg-token-replies-unset`), and sorted dual-stage `tools/plain/` modules after pure Stage A modules when naming the culprit so `b703b980` reports `tools/translate/actions.py` (it also changed `actions.py`/`bafbuild.py`/`core.py`/`dlgbuild.py`). Verified with unit checks on `59a29b0c..f0d84c67` and synthetic Stage B-only / DS2-only commits.
