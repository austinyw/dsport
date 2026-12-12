---
type: task
title: 'Psionics: exact amounts for the Psychometabolism powers the SPLs approximate'
description: 'Life Draining, Lend Health, Share Strength, Absorb Disease, Animal Affinity and Body Weaponry depend on values an SPL cannot read (the damage done, the target''s missing HP or Strength, whether it is diseased, the natural attack); the port uses fixed or separately rolled amounts.'
status: draft
task_state: done
parent: psionics-effects-psychometabolism
priority: 5
size: M
depends_on: [/tasks/psionics-effects-psychometabolism.md]
touches: [tools/spells.py, gemrb/override/effects.ids, tests/scenarios]
verify: [psionics_psychometabolism, rest_cures_poison, temple_services]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Psionics: exact amounts for the Psychometabolism powers the SPLs approximate

**Opened (agent, 2026-12-10):** found by [psionics-effects-psychometabolism](/tasks/psionics-effects-psychometabolism.md).

## Finding
The DS1 handlers (yuan-ti `Battle.Effects.cs`, `80F5` handler table; [Psionics](/gameplay/psionics.md), "Port effects") use values an SPL cannot read, so `DSPS<id>.SPL` approximates:
- **147 Life Draining**: the user gains the damage done as Extra Hit Points; the port rolls a second 1d6 (GemRB rolls the user's queue on its own).
- **157 Lend Health**: min(target's missing HP, user's HP − 5) moves; the port moves a fixed 5 (a user at 5 HP or less can drop to 0).
- **158 Share Strength**: a = min(24 − target Str, (user Str − 3) ÷ 2); the port uses a = 3. DS also ends the target's Borrowed when the user's Lent ends.
- **148 Absorb Disease**: the user takes the target's disease; the port only cures the target.
- **145 Animal Affinity / 151 Body Weaponry**: DS changes the natural attack's dice (at least 1d10 / 2d4, `Battle.Attacks.cs`); the port gives +4 / +3 damage on every attack, armed or not.

## Do
- Find a GemRB way to run code at the power's hit with both actors known (a script effect, `DSPsionics.py` running the power, or a GemRB opcode such as one that applies a SPL on a condition) and port the exact amounts; or record per power why it stays approximate.
- For the natural-attack powers, check what the port's unarmed attack is (fist item) and whether its damage dice can be changed for the duration.

## Done when
Each power above is exact with a scenario check, or the concept says why it stays approximate.

## Result
**Result (2026-12-12):** done. Life Draining exact: damage k and a 326 casting `DSP147G<k>` (+k max HP on the user) share band k of the target's roll (scenario: did 5, gave 5). Absorb Disease exact: the port's disease is now `DSDISEAS` (opcode 78 + spell state 150 via `State:Set` 0x148), the power's 326 on SPLSTATE 150 gives the user `DSP148G`; every cure also removes both by resource (scenario: healthy target gives nothing; diseased target (0,0,1,1) → (1,1,0,0); Cell Adjustment clears the user). Lend Health: PST's TransferHP (0x1B2) moves min(target missing, 999) — exact while the user has HP − 5 to spare (scenario: 4 moved, 27 → 23, target 6 → 10); floor via opcode 208 set 5 keeps the user at 5, but the target still gains its whole missing HP (approximate, why in psionics.md). Share Strength stays a = 3 (both Strengths on both sides is beyond any effect). Animal Affinity / Body Weaponry: fist-item route found (opcode 143 with duration), filed as [psionics-natural-attack-dice](/tasks/psionics-natural-attack-dice.md).