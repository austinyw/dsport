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
verify: [psionics_psychometabolism, psionics_fist_slot_reset, rest_cures_poison, temple_services]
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
**Result (2026-12-12):** done. Life Draining exact: damage k and a 326 casting `DSP147G<k>` (+k max HP on the user) share band k of the target's roll (scenario: did 5, gave 5). Absorb Disease exact: the port's disease is now `DSDISEAS` (opcode 78 + spell state 150 via `State:Set` 0x148), the power's 326 on SPLSTATE 150 gives the user `DSP148G`; every cure also removes both by resource (scenario: healthy target gives nothing; diseased target (0,0,1,1) → (1,1,0,0); Cell Adjustment clears the user). Lend Health: PST's TransferHP (0x1B2) moves min(target missing, 999) — exact while the user has HP − 5 to spare (scenario: 4 moved, 27 → 23, target 6 → 10); floor via opcode 208 set 5 keeps the user at 5, but the target still gains its whole missing HP (approximate, why in psionics.md). Share Strength stays a = 3 (both Strengths on both sides is beyond any effect). Animal Affinity / Body Weaponry stay +4 / +3, why in psionics.md (after verifier fail 1, the fist-item route tried and dropped): opcode 143 puts a 1d10 / 2d4 item in the fist slot, but any GemRB.SetPlayerStat (DSPsionics.py's PSP pool writes, every cast and maintenance round) runs CreateDerivedStats → SetupFist and puts FIST back (scenario psionics_fist_slot_reset: 143 → DN10100 in slot 0, SetPlayerStat → FIST; a real DSPS145 cast with the 143 route left its delayed effects on Player1 but FIST in the slot). The folded task psionics-natural-attack-dice is deleted; the untried FistStat + fistweap.2da route is [psionics-fist-stat-route](/tasks/psionics-fist-stat-route.md) (proposed).

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: Animal Affinity (145) and Body Weaponry (151) are neither exact with a scenario check nor explained in the concept. `psionics.md` says "for now +4 / +3" and calls the opcode 143 fist-item route untested, and the work went into the new task `psionics-natural-attack-dice`, although this task's "Do" asked for that check. The author must either build the timed 1d10 / 2d4 fist items, with a scenario showing the unarmed damage range during the power and the default fist after it ends, or test the opcode 143 route and write in `psionics.md` why it cannot work, so the two powers stay +4 / +3. In either case `psionics-natural-attack-dice` should then be dropped or folded into this task.

- check-done-when: fail - My runs pass for Life Draining (3 HP taken, `gained == lost` passed), Lend Health (Torvak 23→19, Seline 6→10/10; floor stops Torvak at 5) and Absorb Disease ((1,1,0,0), then cleared), but for 145/151 `psionics.md` only says "for now +4 / +3" and points to a proposed task, without saying why they stay approximate.
- check-scenarios: pass - `psionics_psychometabolism` casts the real `DSPS147/148/152/157` SPLs with `ForceSpellRES` (the innate SPLs `DSPsionics.py` casts) and checks the HP and effect counts the powers produce, and the three verify scenarios passed 3/3 in my run.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows `rest_cures_poison` only renaming the disease resref `DSSP098` to `DSDISEAS`, and Life Draining's check going from 1..6 to `gained == lost`, which is stricter.
- check-todo-delta: n/a - The branch changes `tools/spells.py` SPL generation and `effects.ids`, not a ds1/ds2 script translator.
- check-followups: fail - The new `psionics-natural-attack-dice` task covers Animal Affinity/Body Weaponry, which this task's "Done when" (exact or explained) and its "Do" (check the fist item's dice) already required, so it is deferred scope, not new scope.
