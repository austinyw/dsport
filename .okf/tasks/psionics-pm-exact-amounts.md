---
type: task
title: 'Psionics: exact amounts for the Psychometabolism powers the SPLs approximate'
description: 'Life Draining, Lend Health, Share Strength, Absorb Disease, Animal Affinity and Body Weaponry depend on values an SPL cannot read (the damage done, the target''s missing HP or Strength, whether it is diseased, the natural attack); the port uses fixed or separately rolled amounts.'
status: draft
task_state: in-progress
parent: psionics-effects-psychometabolism
priority: 5
size: M
depends_on: [/tasks/psionics-effects-psychometabolism.md]
touches: [tools/spells.py, tests/scenarios]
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
