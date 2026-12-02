---
type: task
title: 'Chargen cleanups: dead branch, voice by sex, finalizer side effect, skill caps'
description: 'Small issues in the chargen code: an unreachable "not yet wired" branch, every PC gets the male001 voice, FinalizePC sets a global difficulty var, and thief skills have no per-skill cap.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSCharGen.py, gemrb/GUIScripts/darksun/DSCharGenRules.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py]
tags: [chargen, cleanup, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-30T12:00:00Z
---

# Chargen cleanups

## Goal
Tidy the chargen code from commits e545b95–1f56006.

**Result (2026-12-02):** (1) `HubStepPressed` dropped the dead "not yet wired" branch; a missing handler is now a KeyError. (2) `FinalizePC` gives men `male001` and women no voice (the demo ships no female set); follow-up [PC voice sets](/tasks/pc-voice-sets.md). (3) The `Difficulty Level` guard is gone: GemRB fills the var from `unhardcoded/shared/defaults.ini` (3) before GUIScripts run, so nothing needs to move to `SetupGame`. (4) No per-skill thief cap, recorded as intended (BG2 model) in [Character rules](/gameplay/character-rules.md). `chargen_rules` now asserts the voice by sex and the difficulty default; chargen_rules, chargen_hub, chargen_clicks, chargen_race_class, chargen_abilities_skills, custom_party_chargen and pregen_party pass.

## Context
Found by [review-gemini-work-claude](/tasks/review-gemini-work-claude.md).

1. `DSCharGen.HubStepPressed`: the `else` branch ("subscreen is not yet wired; use Quick Fill to test") can no longer run, because `DSCharGenScreens.Register()` registers all 8 steps. Remove it, or make a missing handler an error.
2. `DSCharGenRules.FinalizePC` calls `GemRB.SetPlayerSound(slot, "male001")` for every PC, including the female-only thri-kreen. Pick the voice by sex (the demo has a female set), or leave it unset, until DS voices exist.
3. `FinalizePC` sets `"Difficulty Level"` to 2 when it is unset, a global side effect inside a per-PC finalizer. Move it to `SetupGame`/game start, next to [Support difficulty settings](/tasks/difficulty-settings.md).
4. Thief skill allocation (`OpenThiefSkills`, `max: None`) lets one skill take every point (40 into Open Locks). Check the DS1 per-skill limit and cap it, or note in [Character rules](/gameplay/character-rules.md) that there is none.

## Done when
All four are fixed or recorded as intended, and the chargen scenarios pass.

## Depends on
- None
