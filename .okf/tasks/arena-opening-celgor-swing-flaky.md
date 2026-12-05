---
type: task
title: 'arena_opening "Celgor fights" expect fails on some dice'
description: 'arena_opening failed 4 of 7 runs on 2026-12-04 at "Celgor fights" (23/24): with some rng seeds Celgor only casts and never swings at the rampager inside the window. Unrelated to the store change that saw it.'
status: draft
task_state: in-progress
priority: 3
size: S
depends_on: []
touches: [tests/scenarios/arena_opening.json]
tags: [harness, flaky, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# arena_opening "Celgor fights" expect fails on some dice

## Goal
arena_opening passes regardless of the run's dice.

## Context
- Seen in [identify-service-ds1-stores](/tasks/identify-service-ds1-stores.md) (2026-12-04): `harness.py --all -j4` 130/131, arena_opening failed and its rerun failed; alone it failed once more, then passed twice (rng seeds 1646522975 fail, 206014878 pass). Main's baseline (c6d9737) passed 130/130. The change only adds `id_price` to Kel's STO (ST000107), which the arena never loads, so this is dice, not the change.
- Failing expect: "Celgor fights: he casts his memorised spells first (DSCOMBAT; spell damage is logged without an attacker; creature-spell-ai), so he may not swing at the rampager in the first seconds (bout_pacing)". Earlier flakes of the same scenario: [arena-opening-flaky](/tasks/arena-opening-flaky.md), [bout-pacing-celgor-dies](/tasks/bout-pacing-celgor-dies.md). Replaying a seed needs [harness-rng-pin](/tasks/harness-rng-pin.md).

## Approach
Read a failing run's report (`build/harness/runs/*-arena_opening`): does Celgor cast for the whole window, die, or lose the rampager? Widen the expect (count spell damage on the rampager as fighting) or the window, as the cause says.

## Done when
arena_opening passes 10 runs in a row.

## Result (2026-12-05)
- Cause: the window, not Celgor. In the three failing runs kept in main's `build/harness/runs` (2026-12-03 21:37, 23:51, 2026-12-04 00:00) Celgor loaded his spell (`dssp046` / `dssp059`) but its projectile (`dspc360.pro`) never fired before the harness's three `Kill([ENEMY])` steps: the only damage animations and deaths in those logs are the kills. The `combat` expect is evaluated over the whole run.log, and Kill logs no "damage taken", so a cast that lands after the fixed `wait 2000` failed it. Passing runs fire the projectile within the 2 s and log 2-3 "unknown damage taken" lines.
- Fix: the fixed `wait 2000` is now an `until` (8 s timeout) on "a foe is hurt or dead" (`OR(4)` of `HPPercentLT` on DS171 / DS269 and the `SPRITE_IS_DEAD` counters), followed by an expect on the same trigger. A passing run's until ends about 2 s after the bout starts, as before. Spell damage logging stays covered by bout_pacing.
- Verified: 10 of 10 runs passed in a row; the until waited 1.5-2.1 s, and 3.0 s in one run (which the old fixed 2 s would have failed).
- `until` now takes a list of trigger lines with `OR(n)` groups, like `expect` (DSHarness; scenario-format.md).
