---
type: task
title: 'Psionics: Animal Affinity / Body Weaponry dice through FistStat and fistweap.2da'
description: 'The opcode 143 fist item is undone by every SetPlayerStat (SetupFist); try making SetupFist itself pick the power''s 1d10 / 2d4 fist: gemrb.ini FistStat names a stat DSPsionics.py sets while the power is up, and a darksun fistweap.2da row per power.'
status: draft
task_state: open
verify: [psionics_natural_attack_dice, psionics_fist_slot_reset, psionics_psp_pool]
parent: psionics-pm-exact-amounts
priority: 6
size: M
depends_on: [/tasks/psionics-pm-exact-amounts.md]
touches: [tools/pregens.py, tools/spells.py, gemrb/override/gemrb.ini, gemrb/override/fistweap.2da, gemrb/GUIScripts/darksun/DSPsionics.py, tests/scenarios]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Psionics: Animal Affinity / Body Weaponry dice through FistStat and fistweap.2da

**Opened (agent, 2026-12-12):** found by [psionics-pm-exact-amounts](/tasks/psionics-pm-exact-amounts.md).

## Finding
- DS sets the natural attack to at least 1d10 / 2d4 for 145 Animal Affinity / 151 Body Weaponry; the port gives +4 / +3 damage on every attack ([Psionics](/gameplay/psionics.md), "Port effects").
- The opcode 143 fist item was tried and does not hold: `GemRB.SetPlayerStat` → `CreateDerivedStats` → `pcf_level` → `Actor::SetupFist` puts `fistweap.2da`'s item (`FIST`) back, and DSPsionics.py writes the pool that way each round (scenario `psionics_fist_slot_reset`).
- `SetupFist` picks `gamedata->GetFist(GetBase(fiststat), level)`: row by the base value of the gemrb.ini `FistStat` stat (default IE_CLASS), from `fistweap.2da` (darksun has none: `FIST`).

## Do
- Check whether the port can set `FistStat` for darksun with a released GemRB (gemrb.ini is the GemRB game type's file; no own GemRB ships) and which unused stat could carry it; if not, record that and close.
- If it can: a darksun `fistweap.2da` (row 0 `FIST`, rows for the two powers' 1d10 / 2d4 items); DSPsionics.py sets the stat's base on the cast and back to 0 when the power ends or is dropped; check the weapon cache (`Inventory::CacheAllWeaponInfo`) refreshes so attacks use the new dice.

## Done when
A scenario shows the unarmed attack's dice 1d10 / 2d4 during the power and FIST after it ends, surviving a pool write; or the concept says why this route fails too.

## Why
DS's rule makes these powers an unarmed-only boost; the port's flat bonus also boosts weapon attacks.

## Result
**Result (2026-12-17):** done. The route holds on the released GemRB: the port already ships its own `gemrb.ini`, so `FistStat` is now 164 (SCRIPTINGSTATE9, unused by the port and by GemRB but for opcode 282), and `gemrb/override/fistweap.2da` maps its base value to `FIST` (0), `DSFIST1` 1d10 (1, Animal Affinity) and `DSFIST2` 2d4 (2, Body Weaponry, which wins when both are up, as `80F5:2ACC`). `DSPsionics._fist` writes the row each pass and equips the fist again when it is in hand, which refreshes the cached dice. The SPLs only mark their user; the flat +4 / +3 is gone.
- `psionics_natural_attack_dice` (a psionicist with a club, 1d6): all by the player's route since verifier fail 1. Powers from the action bar's chooser, the club moved between pack and weapon slot in the inventory window, the powers ended by DSPsionics when the emptied pool cannot pay the maintenance. Under Animal Affinity the club keeps 1d6 and its damage bonus after a maintenance charge (a pool write); put away, the unarmed attack is 1d10 and after the power ends FIST 1d4. Body Weaponry gives 2d4, also with both up and after both were charged; it ends first and leaves 1d10, then FIST 1d4. `--prove`: main fails 5 checks (the flat +4 / +3 / +7), this build passes.
- Found: the port's plain FIST is the demo's 1d4, DS's is 1d2: [pc-fist-1d2](/tasks/pc-fist-1d2.md) (proposed).

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The game change works; only the scenario needs fixing. Make `psionics_natural_attack_dice` (or a second new scenario) use the powers as a player does: give a psionicist DSPS145 and DSPS151 as `psionics_use_ui` does, set `DSPsiCheck` to 1, open the chooser with `{"press": ["MSGWIN", 104]}` and press the power's `DSABIL` button, then check 1d10 and 2d4. Find the button from `DSActionBar.Shown`, because the order changes after a cast (Body Weaponry moved from index 1 to 0). Let the powers end through DSPsionics itself, for example by setting the pool to 0 so the maintenance cannot be paid, instead of `GemRB.RemoveEffects`, and check that FIST 1d4 is back; a maintenance charge while the power is up also covers surviving a pool write. `build/verify_fist_press3.json` in this worktree is a passing example of all this. The weapon-in-hand check can stay, but put the weapon away through the inventory UI rather than `SetEquippedQuickSlot` if the harness can do it. Then update `base_fails`, run `--prove` again and rerun the gate for both games.

- check-done-when: pass - My run of `psionics_natural_attack_dice` passed its asserts for 1d10 and 2d4 unarmed, 1d10 surviving a PSP pool write and FIST 1d4 after both powers end, and my action-bar probe gave the same dice.
- check-scenarios: fail - `psionics_natural_attack_dice` starts every power with a raw `{"do": "ForceSpellRES(\"DSPS145\"/\"DSPS151\",Player1)"}`, ends them with `GemRB.RemoveEffects` and swaps the weapon with `GemRB.SetEquippedQuickSlot` in `py` steps, so no player cast or game-driven end is exercised, although my probe shows the action bar route works.
- check-loosened: pass - `git diff main...HEAD -- tests/` removes only the DSPS145 +4 damage expect from `psionics_fist_slot_reset`; the task's Result says the flat bonus is gone, and the new scenario checks the dice and an unchanged damage bonus instead.
- check-todo-delta: n/a - the branch changes no `tools/ds1_*`/`tools/ds2_*` translator and no script patches, only `tools/pregens.py` and `tools/spells.py` item and spell data.
- check-followups: pass - the only task filed, `pc-fist-1d2` (proposed), changes the plain fist from the demo's 1d4 to DS's 1d2, which is not in this task's "Done when".

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED conflict .okf/engine/gemrb-facts.md REFUSED conflict .okf/tasks/index.md psionics-fist-stat-route: merge conflict in .okf/engine/gemrb-facts.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/engine/gemrb-facts.md CONFLICT (content): Merge conflict in .okf/engine/gemrb-facts.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Automatic merge failed; fix conflicts and then commit the result.

Resolved 2026-12-17: merged main at 328c489b; both sides kept. Still to do: rebuild if the stamp is stale, gate, finish.
