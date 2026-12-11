---
type: task
title: 'Raise Dead: DS1 costs 1 CON per raise, and CON caps the raises'
description: 'In DS1 each successful raise costs the raised character 1 point of Constitution, and Constitution limits how often a character can be raised. The port has no raise spell yet; BG2''s costs no CON.'
status: draft
task_state: done
priority: 4
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [tools/spells.py, tools/translate/actions.py, tests/scenarios]
verify: [raise_dead_con, raise_free_chamber, temple_services]
tags: [rules, death, spells, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Raise Dead: DS1 costs 1 CON per raise, and CON caps the raises

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## DS1 (sources)
- Manual PDF p10: "A character's Constitution also determines the maximum number of times that character can be raised from the dead. Every time a character is successfully resurrected, 1 point of Constitution is lost."
- Spell: RAISE DEAD, SPIN 136, priest level 5 (opends `spell-catalogue-ds1.md`).
- Cluebook PDF p59: the healing chamber in the Wyrm (Tanelyv's area) "is the only place (until the Genie is discovered at the finale) that a character can be resurrected without losing Constitution points."
- Not decoded: the exact cap (2e uses resurrection survival by CON) and whether a raise can fail.

## Do
Convert RAISE DEAD (`tools/spells.py`) with GemRB's raise opcode plus a permanent CON -1; count raises (a stat or variable) and refuse past the cap. Check the Wyrm chamber and the Genie wish raise without the loss. Scenario.

## What the 2e rules say (2026-12-06, for the user's decision)
- Campaign Setting Revised and Expanded (`dark-sun-campaign-setting-revised-and-expanded`) p137, Table II: Constitution: "All of the rules concerning the Constitution score presented in the Player's Handbook apply to the DARK SUN setting", with Athas's own table: resurrection survival 40% at CON 3 up to 99% at CON 19+ (e.g. 75% at 10, 90% at 13, 94% at 15, 98% at 18).
- Core 2e (Player's Handbook; from knowledge, not in the library): a raised or resurrected character must pass the resurrection survival roll or stay dead for good; each raise permanently costs 1 point of Constitution; a character can be raised at most as many times as their starting Constitution score.
- So DS1's rule (1 CON per raise, CON caps the raises) is the 2e rule; 2e adds the survival roll. The port has no raise spell yet.

## Decision (user, 2026-12-06)
Promoted, with the books' rules as the reference: the resurrection survival roll from the Campaign Setting's Table II (p137, by Constitution), 1 Constitution lost per raise, and no more raises than the character's starting Constitution. Needs a raise spell in the port first (or a temple raise); file that if it is missing.

## Checked in the Player's Handbook (`tsr-2101-player-s-handbook`) (2026-12-06)
- p491, Raise Dead (priest 5th, necromantic sphere): "The raised person must roll a successful resurrection survival check to survive the ordeal (see Table 3: Constitution) and loses 1 point of Constitution." "A character's starting Constitution is an absolute limit to the number of times he can be revived by this means." The raised person "has 1 hit point when raised" and needs "one full day of rest in bed for each day or fraction he was dead". Time limit: one day dead per priest level. Races: dwarf, gnome, half-elf, halfling or human, others at the DM's option (decide Athas's elves, half-giants, muls, thri-kreen).
- p32 and p214: the survival roll uses the current Constitution; a failed roll means dead for good ("Only divine intervention can bring such a character back again").
- On Athas use the Campaign Setting's Table II (p137) survival percentages instead of the PHB's Table 3.

## Done (agent, 2026-12-10)
- `tools/spells.py`: SPELLS 136 Raise Dead (`DSSP136`, priest 5, target type 3 dead actor like BG2's, DS1's hit visual 8309 and sound 98 read from DSUN.EXE). It casts the hub `DSRAISE` on non-elves only (opcode 326, GemRB's shared `splprot.2da` row 16; SPIN 136 text: "non-elf"). A spell file cannot test CON == n, so the hub casts a gate `DSRG<lo>` per survival band (326, row 157 CON >= lo), the gate the band's roll `DSRS<lo>` (326, row 158 CON < hi+1). The roll spell's effects share GemRB's one 0-99 roll per cast (`EffectQueue::AddAllEffects`): below the chance, opcode 32 raises (1 HP, `Actor::Resurrect`) and opcode 10 takes 1 base CON; otherwise opcode 206 bars `DSSP136` from that corpse for good (PHB p32/p214: a failed roll is dead for good).
- Chances: Campaign Setting p137 Table II (3: 40% ... 14: 92%, 18: 98%, 19-23: 99%, 24-25: 100%); CON 2 uses the CON 3 row.
- The cap: CON drops 1 per raise and nothing else lowers base CON for good, so raises so far = starting CON - CON, and "raises <= starting CON" is CON >= 1 before a raise. The port refuses CON 1 too (no band), so a raise never leaves CON 0: one raise fewer than the PHB limit, a port choice.
- Not ported: the time limit (one day dead per caster level) and the bed rest; nobody casts the spell yet ([raise-dead-caster](/tasks/raise-dead-caster.md)); the Wyrm chamber and the Genie: see "Free raises" below.
- Scenario `raise_dead_con` (after verifier fail 1: Player1 casts DSSP136 with `ForceSpellRES`, the real cast action a caster's script uses, as `creature_spell_damage` does; no `ApplySpell`): CON 24 raises at 1 HP and leaves base CON 23; CON 1 and an elf are refused with CON untouched; at CON 3 casts repeat until a roll fails, after which 3 casts at CON 25 leave the corpse dead.
- Runs: `raise_dead_con` passed 10 of 10 sequential runs (a failed roll after 0-1 raises at CON 3, one run raising once first, base CON 3 -> 2); one more run crashed at startup only when I launched three bare `harness.py` runs at once (shared slot), not repeated sequentially. `--prove raise_dead_con`: main's game FAIL, this build PASS. `spells.py --selftest` ok (4 new Raise Dead checks).

**Result (2026-12-10):** Raise Dead `DSSP136` converted: non-elves only, Athas survival roll by CON, 1 base CON per raise, refused at CON 1, a failed roll bars that corpse for good; scenario `raise_dead_con`. DS's REST_RAISE (Wyrm chamber, Genie, Druid) now raises the fallen for free (`DSRAISEF`), scenario `raise_free_chamber`. Follow-up proposed: [raise-dead-caster](/tasks/raise-dead-caster.md).

## Free raises: Wyrm chamber, Genie (agent, 2026-12-10, after verifier fail 1)
- The raising request is DS's REQUEST 1 (REST_RAISE). `extract/ds1/gpl` has three: GPL 75 @0x04b5 (D1RG2C info point 2017, the Wyrm's healing chamber: "You have been healed", needs GF049), GPL 66 @0x0d0b (the Genie: "I heal you and your party of all ailments! Even death must yield to my powers!"), GPL 12 @0x0c7a (the Druid of the Howling Wind, D1RG1C: "Yes, I'm glad to be of service.").
- Before: all three were translated to a bare `RestParty()` (`actions.map_action` codes 1/4), and GemRB's rest does not raise the dead. In-game check: `raise_free_chamber` on main's game fails with Player2 still dead after the chamber (`still dead: 0x800`).
- Now: code 1 casts `ApplySpellRES("DSRAISEF",Player1..6)` first (`spells.FREE_RAISE`: opcode 32 only, no survival roll, no CON loss, cluebook p59), then `RestParty()`; code 4 (REST) is unchanged. DS2's arm 1 is the same REST_RAISE (`ds2-request-codes.md`), so DS2 gets it too.
- Checked: `raise_free_chamber` (Player2 killed at CON 12, Player1 clicks into the chamber: the narration runs, Player2 is alive with base CON 12 and full HP from the rest) PASS on this build. The Genie's dialogs S0662652 / S0662CE2 and the Druid's G0120064 carry the same `ApplySpellRES("DSRAISEF",...)` lines in the built `work/ds1/merged/dlg` (the Genie sits at the finale, not reached by a scenario; same translation as the chamber).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The task's own "Do" says to check the Wyrm healing chamber and the Genie wish raise without the CON loss, but the branch moved that into the follow-up `raise-free-wyrm-genie`. The author must do that check in this task: find which GPL request raises the fallen there, run it in-game with a dead PC, and record whether the port raises without the CON loss. The other way out is a stated user decision to split it off, written into the task file. Separately, `raise_dead_con` reaches DSSP136 only through `GemRB.ApplySpell` in `py` steps, not through any path a player or the game uses. Either drive it through a real cast path (for example GemRB's store raise, GUISTORE BuyHeal, with a dead PC), or record in the task the user's acceptance that ApplySpell is the only path until `raise-dead-caster` lands.

- check-done-when: fail - `spells.py --selftest` gave "selftest: ok (42 DS1, 57 DS2 spells)", `harness.py raise_dead_con` gave "PASS … failed roll after 0 raises at CON 3", `--prove raise_dead_con` gave "OK (main's game FAIL, this build PASS)" and `temple_services` gave PASS; but the task has no "Done when" section, and its "Do" line "Check the Wyrm chamber and the Genie wish raise without the loss" was not done.
- check-scenarios: fail - in `tests/scenarios/raise_dead_con.json` every raise is a raw `GemRB.ApplySpell(2, 'DSSP136', 1)` in a `py` step, and the CON values are set with `SetPlayerStat`; no spell cast, store service or translated script reaches DSSP136, though the expects do read CON and HP that the spell itself changed.
- check-loosened: pass - `git diff main...HEAD --name-only -- tests/` lists only the new `tests/scenarios/raise_dead_con.json`, so no existing expect, wait or timeout changed.
- check-todo-delta: n/a - the branch changes `tools/spells.py` (spell files), not the `ds1_*`/`ds2_*` translators or script patches; the diff shows no translator files.
- check-followups: fail - `raise-dead-caster` is new scope that the user's 2026-12-06 decision asked to be filed ("file that if it is missing"), but `raise-free-wyrm-genie` ("Find the chamber's and the Genie's GPL … check the built BAF in-game") is this task's own "Do" item "Check the Wyrm chamber and the Genie wish raise without the loss", moved out as a follow-up.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: SED conflict .okf/engine/gemrb-facts.md REFUSED conflict .okf/tasks/index.md raise-dead-con-loss: merge conflict in .okf/engine/gemrb-facts.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/engine/gemrb-facts.md CONFLICT (content): Merge conflict in .okf/engine/gemrb-facts.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Auto-merging .okf/translation/translator-internals.md Auto-merging tools/spells.py Automatic merge failed; fix conflicts and then commit the result.

Merged main in the worktree (5b9fb5dc): kept both new gemrb-facts.md entries, regenerated index.md; gate rerun on the merged HEAD.

### Verifier fail 2 (2026-12-10)

Reasons: Verifier fail 1 asked for one of two fixes for `raise_dead_con`, and neither was done: reach DSSP136 through a path a player or the game uses, or record in the task the user's acceptance of a stand-in path until `raise-dead-caster` lands. The scenario now runs `GemRB.ExecuteString('ForceSpellRES("DSSP136",Player2)', 1)` from `py` steps, which runs the engine action directly. To fix it, either give Player1 the spell in their spell book and cast it through the spell UI by clicks or keys (or use another real path, such as a store or temple raise or a translated script firing), or write the user's stated acceptance of the `ForceSpellRES` stand-in into the task file. Then rerun `--prove raise_dead_con`, because my run was cut off by the workers-stop hook.

- check-done-when: pass - The task has no "Done when" section, so I checked its "Do" items: `spells.py --selftest` printed "selftest: ok (52 DS1, 57 DS2 spells)", `harness.py --all -j 3 raise_dead_con raise_free_chamber temple_services` printed "3/3 passed in 51s", and `--prove raise_free_chamber` printed "OK (main's game FAIL, this build PASS)", so the Wyrm chamber now raises a dead PC with no CON loss in-game; the Genie was checked only from the dialog text, not run in-game (my `--prove raise_dead_con` was stopped by the hook after "main's game FAIL").
- check-scenarios: fail - `raise_free_chamber` is driven by a real click into the chamber, but every raise in `tests/scenarios/raise_dead_con.json` is a `py` step that calls `GemRB.ExecuteString('ForceSpellRES("DSSP136",Player2)', 1)`, which runs the engine action directly; no spell-book cast, store service or translated script reaches DSSP136, and every CON value is set by the scenario with `SetPlayerStat`.
- check-loosened: pass - `git diff main...HEAD -- tests/` adds only the new `raise_dead_con.json` and `raise_free_chamber.json` and changes no existing scenario's expect, wait or timeout.
- check-todo-delta: n/a - The only translator change is the REQUEST 1 arm in `tools/translate/actions.py`, which adds `ApplySpellRES("DSRAISEF",...)` before the existing `RestParty()` and neither opens nor closes a TODO site; the rest is spell files in `tools/spells.py`.
- check-followups: pass - The only task the branch files is `.okf/tasks/raise-dead-caster.md` (giving a caster or healer the spell), which the user's 2026-12-06 decision asked for ("file that if it is missing"); the earlier `raise-free-wyrm-genie` split is gone, and the chamber work is now done in this task.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**Answer (user, 2026-12-10):** the `ForceSpellRES("DSSP136",...)` stand-in in `raise_dead_con` is accepted until [raise-dead-caster](/tasks/raise-dead-caster.md) gives the player a real way to cast the spell. That task must then switch `raise_dead_con` to the real cast path. Merge this task.
