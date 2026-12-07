---
type: task
title: 'Neutralize Poison does not stop the port''s DS Poison spell'
description: 'The Poison spell (DSSP120) kills by a delayed 1000 damage, which Neutralize Poison (opcode 11) does not remove.'
status: draft
task_state: in-progress
parent: temple-services
priority: 4
size: S
touches: [tools/spells.py]
tags: [spells, shops]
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
