---
type: task
title: 'Neutralize Poison does not stop the port''s DS Poison spell'
description: 'The Poison spell (DSSP120) kills by a delayed 1000 damage, which Neutralize Poison (opcode 11) does not remove.'
status: draft
task_state: done
parent: temple-services
priority: 4
size: S
touches: [tools/spells.py]
tags: [spells, shops]
verify: [neutralize_poison_ds_poison]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Neutralize Poison does not stop the port's DS Poison spell

## Goal
Buying Neutralize Poison from Linara (task temple-services) should save a character hit by DS1's Poison spell, as DS1's "Detoxifies any sort of poison or venom" says.

## Context
- `tools/spells.py` SPELLS 120 (Poison) is a 1000 damage effect with timing 4 (delayed 10 rounds), not a poisoned state; DSSP119 Neutralize Poison is opcode 11 (`fx_cure_poisoned_state`), which removes `STATE_POISONED` and opcode 25 effects only. So a poisoned PC still dies.
- Options: give Poison a poisoned state (opcode 25 + the delayed kill under one source) and have Neutralize Poison also remove the spell (opcode 321 "remove effects by resource" DSSP120), or something DS1's own handling suggests (DS Poisoned condition).

## Done when
A scenario: Poison on a PC, Neutralize Poison bought before the count runs out, the PC lives.

## Result (2026-12-06)
`tools/spells.py` DSSP119 Neutralize Poison now carries, after opcode 11, opcode 321 `RemoveEffectsByResource` with resource DSSP120 and parameter 2 = 0 (all timings). GemRB's `fx_remove_effects` -> `EffectQueue::RemoveAllEffects(res, MAX_TIMING_MODE + 0)` marks every effect whose source is DSSP120 expired, the delayed (timing 4) 1000 damage included; the next game tick drops it. The port's `gemrb/override/effects.ids` (bg2 copy) maps 0x141. `spells.py --selftest` checks the two effects (ok, 41 DS1 / 57 DS2 spells). Poison itself is unchanged (no `STATE_POISONED`), so other poison cures (none in DS1 yet) would not see it.

Scenario `neutralize_poison_ds_poison`: Player1 and Player2 (save vs death 30) take DSSP120 (`CountEffects` Damage from DSSP120: [1, 1]); Player1 buys Neutralize Poison at Linara's store (talk DS118, row 13, Heal, 200 -> 140 gold); after the store closes the count is [0, 1]; when the 10 rounds run out Player2 dies and Player1 lives. `harness.py --prove neutralize_poison_ds_poison`: main's game FAIL, this build PASS (81 s).

Suites on this commit's build: DS1 `harness.py --all` 153/153 (`dialog_trace_stale`, `set_door` flaky in parallel, passed on rerun). DS2 `--all --ds2` 22/25: `ds2_journal_end` (timeout), `ds2_death_give` and `ds2_death_clone_loot` (no done event) failed on rerun too, all three the D2RG44 trip (pitfalls.md, the open ds2-d2rg44-load-hang); this build's DS2 `override/` is identical to main's (`diff -rq` empty, 7092 files each), as the change touches only DS1's SPELLS table.

After verifier fail 1 (2026-12-07): added `verify:`, merged main (137 commits, clean), rebuilt both games. `--prove neutralize_poison_ds_poison`: main's game FAIL ([1, 1], Player1 died), this build PASS. DS1 `--all` 160/160; DS2 `--all --ds2` 28/28 (`ds2_intr_first_visit` flaky in parallel, passed on rerun).

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: t forked (gemrb/GUIScripts/darksun/DSCharGenScreens.py, gemrb/GUIScripts/darksun/DSHarness.py, gemrb/override/drmtxt2.2da, gemrb/override/trigger.ids, tests/scenarios/custom_party_chargen.json, ...), so main may have fixed them: run `git merge main` in the worktree, rebuild, then run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task neutralize-poison-ds-poison has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `harness.py --prove neutralize_poison_ds_poison` printed "main's game FAIL … this build PASS", where the pending DSSP120 damage after the cure read [1, 1] on main and [0, 1] on this build, and the report shows Player2 (Seline) dying from the 1000 damage while Player1 lived; `spells.py --selftest` gave "ok (41 DS1, 57 DS2 spells)".
- check-scenarios: pass - Neutralize Poison is bought the way a player does it: talk to DS118, pick "Can you tend to our wounds and ills?", click store row 13, then Heal; only the Poison and save setup uses `ApplySpell`, and the expects read engine results (CountEffects [0,1], gold 140, STATE_DEAD, HP), not values the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the new `neutralize_poison_ds_poison.json`; no existing scenario is changed.
- check-todo-delta: n/a - the change is to the SPELLS table in `tools/spells.py`, not a ds1_*/ds2_* script translator or a script patch.
- check-followups: pass - `git diff --name-status` shows no new files under `.okf/tasks/`; only this task's own file was changed.
