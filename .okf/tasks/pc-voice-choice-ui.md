---
type: task
title: 'Chargen: let the player pick a PC voice set'
description: 'Women can have female1, female2 or female3 through a draft''s voice key, but the chargen screens offer no voice choice; add a picker (with a play-sample button) that sets draft["voice"].'
status: draft
task_state: done
parent: pc-voice-female-import
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSCharGenScreens.py, tools/chargenui.py, gemrb/override/guicg.chu]
verify: [custom_party_chargen]
tags: [chargen, audio, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T18:00:00Z
---

# Chargen voice picker

## Goal
The player chooses a custom PC's voice set in chargen instead of always getting the sex's default.

Result (2026-12-06): the Portrait & Name screen has a Voice row: a button that steps through `PC_VOICE_SETS` for the draft's sex, plus Play, which plays the set's `i` clip (command 1, the one clip that `male001` and `female1`-`female3` all have). Done stores `draft["voice"]`; a sex change on Gender & Race drops it. The new controls are 15, 16 and `LBL+3` in `tools/chargenui.py` (`guicg.chu` was regenerated). In `custom_party_chargen`, Lyris picks `female2` and the scenario checks `GetPlayerSound` gives slots 1-3 `male001` / `female1` / `female2`; it passed in-engine.

## Context
- [pc-voice-female-import](/tasks/pc-voice-female-import.md) added `DSCharGenRules.PC_VOICE_SETS` (`{1: ("male001",), 2: ("female1", "female2", "female3")}`) and an optional draft key `voice`, checked by `ValidateDraft` and applied by `FinalizePC` through `SetPCVoice(slot, voice)`. No chargen screen sets the key, so women always get `female1`.
- Clips per set: csound letters a, e, i, j, k, l, m (battle cry, hurt, command 1-3, damage, dying); `male001` has d, f-k.

## Approach
1. Add a voice step or a row on the name/portrait screen of `DSCharGenScreens.py`: list `PC_VOICE_SETS[sex]`, play a sample (`GemRB.PlaySound(set + "a")` or the set's first clip) on select.
2. Store the pick in `draft["voice"]`; reset it when the sex changes.
3. Extend `chargen_rules` or a chargen UI scenario to pick `female2` and check `GetPlayerSound`.

## Done when
A custom woman made in the chargen screens can get `female2` or `female3`, and the scenario checks it.
