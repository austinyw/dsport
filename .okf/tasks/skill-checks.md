---
type: task
title: 'Skill checks'
description: 'Use IE skill checks where DS scripts and objects allow them, so skill points matter in the port.'
status: draft
task_state: done
priority: 2
size: L
depends_on: [/tasks/ds1-party-chargen.md]
touches: [tools/translate/core.py, tools/translate/driver.py, tools/doors.py, tools/rgn2area.py, tests/scenarios/skill_lockpick.json, tests/scenarios/skill_dialog_pickpocket.json, tests/scenarios/skill_dialog_trap.json, tests/scenarios/usewith_object.json, tests/scenarios/click_look.json, tests/scenarios/fullscreen_toggle.json]
tags: [rules, translator, skills]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T05:00:00Z
---

# Skill checks

## Goal
User request (2026-11-26): add skill checks wherever the port can, so skill points do something. Fits [Rules closer to BG1/BG2](/ideas/bg2-like-rules.md) (skill-point choices).

**Result (2026-11-29):** Translated DS1 `REQUEST(3)` thief skill checks (13 sites), `STAT_ROLL` (3 sites), `.71.17` class bitmasks (12 sites), and direct/`RAND`-rolled `.23..28` ability checks (~30 sites) in `core.py` to party-best (`Player1..4`) `CheckStatGT` + `LevelInClassGT` triggers (BG2-style `darksun` lacks IWD2 `skillsta.2da`, so `CheckSkill*` always returns 0; thief checks require `LevelInClassGT(PlayerK,0,4)` because GemRB adds `skilldex`/`skillrac` to non-thieves too), and turned DS1's 19 `LOCKED` (`0x02`) door pairs into native pickable ARE locks (`LockDifficulty = 25`, `doors.LOCK_DIFF`, `DoorRef.stuck` `0x0E`). Recorded decision in [Skill, ability, class and lock checks](/decisions/skill-checks.md); 0 `TOO BIG`/CNF errors, `dlint` 0 issues, TODOs 5,496 → 5,444. Scenarios `skill_lockpick`, `skill_dialog_pickpocket`, `skill_dialog_trap` (plus updated `usewith_object`, `click_look`, `fullscreen_toggle`); 61/61 pass.

## Approach
- Survey where DS tests the party in GPL (stat/field conditions, RAND rolls on locks, traps, hidden objects, persuasion-like dialog branches) and where IE has a native mechanism: lock difficulty and trap detection/removal on ARE doors, containers and trap regions; `CheckSkill`/`CheckSkillGT` triggers in dialog replies and scripts (open lock, find traps, pick pockets, stealth, lore).
- Pick a mapping for each kind and record it as a decision; keep DS's original outcome reachable when no one has the skill (no dead ends).
- Translate: generated triggers/locks in `core.py`/`dlgbuild.py`/door building.

## Done when
At least one lock or trap and one dialog branch use a skill check; scenarios cover skill high and low (needs a custom party, see [Harness: custom parties](/tasks/harness-custom-party.md)); all scenarios pass.

## Depends on
- [DS1 party creation](/tasks/ds1-party-chargen.md): skill points are assigned there.
