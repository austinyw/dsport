---
type: task
title: 'PC voice sets: female voices and DS voices for custom and pregen PCs'
description: 'Custom female PCs have no voice set and every pregen gets the demo male001 set; give PCs voice sets by sex, from converted DS audio where it exists.'
status: draft
task_state: done
priority: 7
size: M
depends_on: []
verify: [pc_voice_sets, chargen_rules]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/SetupGame.py]
tags: [chargen, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:10:00Z
---

# PC voice sets

## Goal
Every PC gets a voice set that matches its sex.

Result (2026-12-04): `DSCharGenRules.SetPCVoice` picks the set by `IE_SEX` (`PC_VOICES`: men `male001`, women none) for custom PCs, pregens and the demo protagonist. Neither DS game ships PC barks (DS1 BVOC = effects of at most 3 s, DS2 SPCH = loading-screen narration), so nothing to convert; the female-set choice is [pc-voice-female](/tasks/pc-voice-female.md) (needs-user). Scenario `pc_voice_sets` (pregen party 1: 2 men, 2 women) and `chargen_rules` pass.

## Context
- Found by [chargen-cleanups](/tasks/chargen-cleanups.md). `DSCharGenRules.FinalizePC` now gives men the demo's `male001` set and women none, because the GemRB demo ships only `male001` (`demo/sounds/male001*.ogg`).
- `SetupGame.CreateParty` (pregens) and the single-protagonist path still call `SetPlayerSound(slot, "male001")` for every PC, women included.
- [Music and sound](/tasks/music-and-sound.md): the DS audio pipeline; check whether DS1 has PC voice lines at all (selection/attack barks) before building sets.

## Approach
1. Find out whether DS1/DS2 ship PC barks that can fill an IE soundset (`SetPlayerSound` folder/prefix layout, `GemRB` `csound`/soundset tables).
2. If yes, convert a male and a female set in the build; if not, decide (user) between silent PCs and the demo placeholder.
3. Pick the set by `IE_SEX` in both `FinalizePC` and `CreateParty`.

## Done when
A scenario checks a male and a female PC (custom and pregen) get the matching set.

## Depends on
- None
