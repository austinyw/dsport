---
type: task
title: 'Skill-check scenarios: negative class tests and accurate setup'
description: 'No scenario proves that a non-thief with a high skill stat fails a REQUEST 3 check (the reason for the LevelInClassGT pairing), STAT_ROLL and rolled ability checks are untested, and skill_lockpick''s about text disagrees with its steps.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tests/scenarios/skill_lockpick.json, tests/scenarios/skill_dialog_pickpocket.json, tests/scenarios/skill_dialog_trap.json, .okf/decisions/skill-checks.md, .okf/tasks/stat-roll-scenarios.md]
tags: [testing, skills, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-30T12:00:00Z
---

# Skill-check scenarios: negative class tests and accurate setup

## Goal
Make the skill-check scenarios (commit 5d65dee) fail when the design choices in [Skill checks](/decisions/skill-checks.md) break.

Result (2026-12-01): items 1, 2 and 4 are covered (non-thief Torvak above the DC in pickpocket and trap; a thief-less party sees no pick-pockets reply; skill_lockpick's text fixed and Player1's OL asserted). Each new negative was checked by mutating `core.py` and fails as intended. Item 3 moved to [stat-roll-scenarios](/tasks/stat-roll-scenarios.md).

## Context
Found by [review-gemini-work-claude](/tasks/review-gemini-work-claude.md).

1. **The thief gate is never tested.** Every REQUEST 3 check pairs `CheckStatGT` with `LevelInClassGT(PlayerK, 0, 4)` because GemRB gives non-thieves skill bonuses from skilldex/skillrac. No scenario raises a *non-thief's* stat above the DC and expects failure, so dropping the pairing would still pass. Add that case to `skill_dialog_trap` or `skill_dialog_pickpocket`: set Navo's stat low and a fighter's high, and expect failure.
2. **The BITSNOOP option gate is never tested negatively.** `skill_dialog_pickpocket` only checks that the thief-only reply exists with a thief in the party. Add a run without a thief (another pregen party, or the protagonist alone) and expect the reply to be missing.
3. **STAT_ROLL and rolled ability checks** (`stat_roll_formula`, `_ability_roll_cmp`, about 30 sites) have no scenario. Add one site of each kind, e.g. `gpl031` STAT_ROLL(gname[5], 1, 5) and a CHA check. *Split into [stat-roll-scenarios](/tasks/stat-roll-scenarios.md): the gpl031 site is never built, and the reachable one (Dagger, gpl135) needs its own area setup.*
4. **`skill_lockpick` describes the wrong setup.** Its `about` says Navo has OL 10, then 50, and the dialog part uses 10, then 45. The steps actually set 0 and 40 (door), then 0 and 35 (dialog). It also says Player1 has OL 0 but never asserts it, and the decision concept says non-thieves can get large skill bonuses. Add the assert and correct the text.

## Done when
The new negative cases fail when the `LevelInClassGT` pairing or the BITSNOOP translation is removed (try it locally), and they pass as written.

## Depends on
- None
