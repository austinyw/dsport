---
type: task
title: 'bout_pacing fails about 1 run in 3: the rampager outlives Celgor''s spells and kills him'
description: 'On main after spell-area-size-check, bout_pacing failed "the rampager dies" and "Celgor survives" in 3 of 6 single runs (with and without the spell-hit-animations override files): Celgor''s spells did 120 damage, the rampager lived and a critical for 18 killed him.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/harness.py, tests/scenarios/bout_pacing.json]
tags: [spells, combat, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# bout_pacing fails about 1 run in 3

## Goal
Find out whether the arena bout outcome is as DS1 has it: does Celgor reliably win in DS1 (then the port's rampager HP, Celgor's spell choice/ranges or the rampager's damage are off), or is losing possible in DS1 too (then the expects should not require his win).

## Context
- Found in spell-hit-animations (2026-12-03), on the worktree's build of main 2e1dfd3 (spell-area-size-check merged: a cone's range is now its reach). Sequential `harness.py tests/scenarios/bout_pacing.json`: 3 FAIL out of 6 runs; with the spell-hit-animations files (damage.2da, silent hit WAVs) removed from the override, 1 FAIL out of 3, so not caused by that task.
- A failing run (rng_seed 1107499718): spell damage without attacker 43, 29, 31, 3, 17 (on the rampager and sligs), the rampager survived, then `Rampager -> Defiler: Critical Hit (18)`, Celgor's full 18 HP.
- [bout-pacing-flaky](/tasks/bout-pacing-flaky.md) (dice, shared seed), [harness-rng-pin](/tasks/harness-rng-pin.md) (no replayable seed yet), [spell-area-size-check](/tasks/spell-area-size-check.md).

## Done when
`bout_pacing` passes in three `harness.py --all` runs in a row without reruns, with expects that match DS1.

## Result (2026-12-03)
Losing is possible in DS too, as far as the data shows, so the expects no longer require Celgor's win.
- DS's script has no branch on the winner: REQUEST 14 waits for the fight's end and the announcer then says the same "Gladiators: Step forward" (@6623) either way; no DS text mentions the bout's outcome, and object 296 is a generic "Celgor-type Defiler" used elsewhere, so nothing later depends on him living. Celgor's Dex 25 / AC -9 make a win likely, not certain. DS itself was not run.
- Why the port's Celgor loses: in a failing run (2026-12-03 17:32) the bout ended after about 12 s. His first spell (Fireball) killed both sligs (37, 31), the second did 15 to the rampager, then the rampager reached him and a critical did 16. The port casts at the nearest enemy, not where DS's area scoring would aim (the most enemy HP): [creature-spell-area-score](/tasks/creature-spell-area-score.md), which now also asks for Celgor's win rate.
- A second bug made "no rampager hit above 24" fail: `harness.parse_combat` added every damage line after a hit to that hit until the next attack, so the critical's 16 and a 20 crushing hit in the same tick (most likely Celgor's Ice Storm, 3d10 crushing) read as one 36-point rampager hit. A weapon hit is one damage effect (`Actor::UseItem`), so a hit now takes only its first damage line and later ones are unattributed `Damage`.
- `bout_pacing`: "the rampager dies" and "Celgor survives" became one expect, `OR(2) Dead("DS171") Dead("DS296")`; the slig expect became `OR(2) Dead("DS269") Dead("DS296")` (the sligs may outlive a Celgor who falls first). The checks on AC, Luck, the damage cap and his spell damage stay.
- Verified: `harness.py --all -j4 --retry 0` over four copies of bout_pacing, three times in a row: 12/12 PASS, no reruns (before the change: 3/4 in the first run). Scenario-only runs on the worktree's build; the full suite was not run, since only this scenario and the combat parser changed; the other four scenarios with `combat` expects (arena_opening, hostile_turn, mind_flee, range_copy_loop) pass with the new parser.

## Seen again (2026-12-03, ship-fullscreen-fixes, before the expects changed)
- The old two expects failed in `harness --all -j4` (and its rerun) on the new `ship-install` (0.9.5 + fullscreen fixes). Single runs: 3 of 7 passed on `ship-install`, 6 of 8 on `test-playsequence-missing-anim-install` (0.9.5 without the fullscreen fixes), so GemRB's video code plays no part.
