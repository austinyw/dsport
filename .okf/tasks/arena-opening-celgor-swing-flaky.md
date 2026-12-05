---
type: task
title: 'arena_opening "Celgor fights" expect fails on some dice'
description: 'arena_opening failed 4 of 7 runs on 2026-12-04 at "Celgor fights" (23/24): with some rng seeds Celgor only casts and never swings at the rampager inside the window. Unrelated to the store change that saw it. Result: the fixed 2 s wait is now an until on a foe hurt or dead; 10/10 runs pass.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tests/scenarios/arena_opening.json, tests/baf/celgorhit.baf]
verify: [arena_opening]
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
- Suites on 103ece4: DS1 `--all` 135/135 (arena_opening failed once in parallel on the stage-2 pen until, `UNTIL GN003 = 2`, which is [arena-stage2-until-flaky](/tasks/arena-stage2-until-flaky.md), with Celgor fights passing; passed on rerun). DS2 `--all --ds2` 16/18: ds2_death_give ([ds2-death-give-handler-id](/tasks/ds2-death-give-handler-id.md)) and ds2_journal_end (follow-up [ds2-journal-end-temple-quest](/tasks/ds2-journal-end-temple-quest.md)) fail the same way in main's own build.
- `until` now takes a list of trigger lines with `OR(n)` groups, like `expect` (DSHarness; scenario-format.md).

## Result 2 (after verifier fail 1, 2026-12-05)
- Cause of the verifier's run 9 (seed 1460415880): Celgor did fight. He cast magic missile (`dssp009`, five hits of 2-4 damage, `resistance to 64`) inside the window, on the *second* copy of DS269. A name in a trigger finds only the first copy, so `HPPercentLT("DS269",100)` stayed false and the until timed out. No seed replay was needed (and none is possible yet, [harness-rng-pin](/tasks/harness-rng-pin.md)): the run.log shows it.
- Object functions don't help in the harness's own triggers: `GemRB.EvaluateString` runs in the area's context, where `Nearest([ENEMY])`, `SecondNearest([ENEMY])` and `NearestEnemyOf(Player1)` came back false and a name inside a function (`NearestEnemyOf("DS296")`) is not parsed (`ParseText.cpp` `ParseObject`).
- Fix: `tests/baf/celgorhit.baf` (`CGHIT`), installed on the rampager right after the bout starts, sets `DTCGHIT` when `Myself`, `Nearest([ENEMY])` or `SecondNearest([ENEMY])` is below 100% HP (IDS targeting skips the Sender, so `[ENEMY]` there is the two copies of 269), and `DTCGSEE` once `SecondNearest([ENEMY])` resolves. The hurt until/expect is now `OR(5)` with `DTCGHIT`. A guard until/expect checks `DTCGSEE` (or a foe already dead) first, so a probe that sees nothing fails the run instead of passing on the name checks alone.
- Not on Celgor: the first try installed the probe on him, and `ActionOverride` releases the target's current action (`HandleActionOverride`), which cost his first cast (DSCOMBAT then waits out its 6 s `DSCASTRD` timer); the until then ran 8-9 s and once timed out. On the rampager the until is back to 1.2-2.8 s.
- Probe runs (with temporary expects, since removed): on Celgor, 2 of 5 runs had `DTCGHIT` true with both name checks false (hits on the second copy that the old until would have missed). On the rampager `DTCGSEE` was true in 3 of 3 runs.
- Pitfall line and a scenario-format paragraph added.
- Verified: `harness.py arena_opening` 10 runs in a row, 10 passed (25/25 each, seeds 186417273 ... 2112332877); the DTCGSEE guard until ended about 1.2 s after the bout started, the hurt until 0.6-1.5 s after that.
- Suites after merging main (54cd8e3, both games rebuilt): DS1 `--all -j4` 136/136. DS2 `--all --ds2 -j4` 17/18: ds2_journal_end fails as in main's baseline ([ds2-journal-end-temple-quest](/tasks/ds2-journal-end-temple-quest.md)); ds2_intr_speech passed on rerun. Before the merge (f32d54b) ds2_death_give also failed; main's baseline passes it now.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: arena_opening still fails at "Celgor fights" on some dice: in my 10 runs in a row, run 9 (rng_seed 1460415880, archived at build/harness/runs/20261205-051044-arena_opening) waited the whole 8 s with no foe hurt or dead, even though Celgor's spell dssp059 and its projectile dspc360.pro were loaded, so "passes 10 runs in a row" is not met. The cause is still open, since in some runs Celgor's first cast does not land within 8 s or misses the foes. The author should replay that seed (harness-rng-pin), find out whether Celgor casts at all, casts at the wrong target or gets interrupted, fix it or widen the window or trigger for that cause, and then show 10 passes in a row.

- check-done-when: fail - Running `harness.py arena_opening` 10 times in a row gave 9 passes and one fail (`build/verify/summary.txt`: "run 9 exit 1"); run 9 scored 23/24 with rng_seed 1460415880, hit "UNTIL timeout: ['OR(4)', 'HPPercentLT(\"DS171\",100)', …]" after the full 8 s, then "expect FAIL Celgor fights: a foe is hurt or dead…", so "passes 10 runs in a row" is not met.
- check-scenarios: pass - The changed arena_opening step waits on the game's own bout, where Celgor's combat AI and spells hurt the foes (HP below 100 or the SPRITE_IS_DEAD counters), and it reads values the game sets, not ones the scenario wrote.
- check-loosened: pass - `git diff main...HEAD -- tests/` swaps the fixed `wait 2000` and the combat "Damage" expect for an 8 s `until` and an expect on foe HP or death, which is about as strict, and the task's Result says why and that bout_pacing still covers the spell-damage logging.
- check-todo-delta: n/a - The branch changes only a scenario, the DSHarness `until` list support and docs, with no translator or script-patch change.
- check-followups: pass - The only new task, ds2-journal-end-temple-quest.md, covers a ds2_journal_end until timeout that also fails in main's build, which is separate from this task's arena_opening "Done when".
