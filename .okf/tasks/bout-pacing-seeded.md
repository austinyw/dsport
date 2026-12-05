---
type: task
title: 'bout_pacing checks pacing again, in a way dice cannot break'
description: 'bout-pacing-flaky removed the expects that proved the bout lasts more than a round; restore a pacing check that holds for any dice.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tests/scenarios/bout_pacing.json]
verify: [bout_pacing]
tags: [testing, combat, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# bout_pacing checks pacing again, in a way dice cannot break

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- Commit 270f66b (bout-pacing-flaky) deleted "the bout is still on after one round" and "Celgor still stands", and lowered the rampager's `min_count` from 4 to 1, because dice decide. The scenario for [combat-pacing](/tasks/combat-pacing.md) ("combat ends almost instantly") now only checks AC, Luck and the damage cap.
- A pinned seed is not available (corrected 2026-12-04): the scenario key `"seed"` only spreads runs by skipping rolls after GemRB's clock-based seeding, and the seed hook that would make dice repeatable was declined (harness-rng-pin, upstream-rng-seed). The check has to hold for any dice.

## Approach
Test the pace, not who wins:
- Take the kill out of the dice: in the scenario raise Celgor's and the rampager's hit points (an action or `py` step before the bout) so neither can die inside the measured window whatever is rolled.
- Measure a fixed window of two rounds (12 s game time) from the `combat` events: the rampager makes between 2 and 6 attack rolls on Celgor, no single hit exceeds 12 (2d6, the cap already checked), and `DSBOUT` is still 1 at the end of the window. Before the combat-pacing fix the bout was over in about 9 s with 15-18 damage hits, so this fails on the old behaviour.
- Then restore the hit points or kill the foes as arena_opening does, so the bout still ends and the rest of the scenario runs.
- Say in `about` that the window checks are the pacing proof and must not be dropped for flakiness: widen the attack-count band with evidence instead.

## Done when
`bout_pacing` passes 10 times in a row (5 alone, 5 inside `--all`) with the window checks, and fails when `Suppress Extra Difficulty Damage` is turned off in the build.

## Result (2026-12-05, claude-code/opus)
- `bout_pacing` now holds a window the dice cannot break: a `py` step finds the rampager (DS171) and Celgor (DS296) with `DSHarness.SpeakerID` and sets their max HP to 999, a second `py` step (after a 200 ms wait: HP is clamped to the old max until the next tick) sets their HP, an `HPGT(...,900)` expect checks it (GUIScript returns `'?'` for a monster's HP), then 24 s of game time, `DSBOUT` still 1, `Kill("DS171")`, Celgor's HP restored, and a `combat` expect: 2-7 rampager attack rolls (`result` Hit/Miss) on Celgor.
- Why 24 s, not the 12 s the Approach planned: the rampager's first round starts 9-15 s after the window opens (tick 36222-36307 in 10 runs; Celgor's spells and the sligs decide how long it takes to walk in), so 12 s held 1 round (2-3 attack lines) and 19 s gave 2-6. At 24 s, 2-3 rounds of 2 rolls fit: 5-6 rolls in 6 runs; a late start (36307) leaves 2 rounds = 4. Attack lines without a roll (`result` None) made 7-8 lines; the `result` filter drops them.
- The "Done when" clause about `Suppress Extra Difficulty Damage` is out of date: since difficulty-default-level that key stays off by design (tools/build_game.py), and the 0 % damage comes from the new-game slider 2 = DS Balanced. With 999 HP the window cannot see a damage multiplier (attack rate does not depend on it), and a per-hit cap only catches +25/50 % on a high roll. So the scenario also asserts `Difficulty Level` == 2 in its first `py` step; a copy that sets the slider to 3 (GemRB's old default) fails there (run below). The existing "no hit > 24" cap stays.
- Pitfalls added (.okf/project/pitfalls.md): SpeakerID, hidden monster HP, max HP before HP, the report's 20-attack listing.- Done-when runs on b22755b: 5 alone PASS, 5 inside `harness.py --all` PASS (each 135/135; door_stuck, creature_spell_pick, talk_click_far_serf, place_effect flaked once in parallel and passed on rerun, all tracked by existing tasks). The slider-3 copy (`build/bout_pacing_hard.json`) FAILs on the `Difficulty Level` assert.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: bout-pacing-seeded: merge refused (nothing merged), the suite gate (finish-suite-gate): task bout-pacing-seeded has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

**Fixed (2026-12-05, claude-code/opus):** added `verify: [bout_pacing]` to the frontmatter; no test or game change, so the receipt for b22755b still matches.

- check-done-when: pass - I ran `harness.py bout_pacing` 5 times (5/5 PASS, 11/11 expects) and full `harness.py --all` 5 times (all 135/135, bout_pacing PASS every time), and the Difficulty-3 copy `build/verify/bout_pacing_hard_v.json` FAILs on `AssertionError: slider 3, want 2`, which stands in for the outdated Suppress key (off by design, `tools/build_game.py:421`).
- check-scenarios: pass - the bout starts the way the game starts it (the S002E051 dialog fires REQUEST 14), and the proof expects read game behaviour (`DSBOUT` still 1 after 24 s, 2-7 rampager Hit/Miss rolls on Celgor), while the `py` HP raise, the `Kill` and the `HPGT` read-back are only setup and cleanup around that window.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds steps and rewrites `about`, and every earlier expect, wait and timeout (the 150000 `until`, the 24 cap, the slig and Celgor expects) is unchanged.
- check-todo-delta: n/a - this is a test-scenario task, not a translator change.
- check-followups: pass - `harness-combat-result-exact` asks for a new harness option (exact `result` matching for a 12-damage cap), which is not in this task's "Done when".
