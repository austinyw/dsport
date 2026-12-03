---
type: task
title: 'Find why SpellRES never casts during the arena bout'
description: 'A scripted or ActionOverride SpellRES by Celgor runs for the whole arena bout without casting; ForceSpellRES works. Find the cause (our data or GemRB) and move DSCOMBAT back to SpellRES if it is ours.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/creature-spell-ai.md]
touches: [gemrb/baf/DSCOMBAT.baf, tests/scenarios/]
tags: [combat, spells, ai, investigation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:00:00Z
---

# Find why SpellRES never casts during the arena bout

## Goal
Know why `SpellRES` cannot cast in the arena bout, and fix it on our side if the cause is our data, so DSCOMBAT can use the plain BG casting action (range walk, disruption, spent memorisation) instead of `ForceSpellRES` + `RemoveSpellRES`.

## Context
- What was seen: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI". In `bout_pacing` Celgor's `SpellRES` ran 401 ticks in 40 s (DebugMode 8 logs `Action: 31` per tick) with nothing spent; a harness `ActionOverride("DS296",SpellRES("DSSP009",Player1))` during the bout did nothing either, even after `JoinParty` (stats clean: spell failure 0, HELD 0, CASTERHOLD 0, state 0). The same ActionOverride outside the bout, at the same spot, cast at once and spent a copy. `ForceSpellRES` casts in the bout. `SF_NO_LOS` on the SPLs did not help.
- Differences left to test: the harness reports the arena dialog (S002E051) still open during the bout (`DSHarness.InDialog`: `GUIWORLD.ContinueWindow`); SpellCore's `InMove()` wait (crowded pen: is Celgor's path ever cleared?), the aura wait (`AuraPolluted`), `CanCast`. A debug build of the shipped GemRB (`D:\Downloads\gemrb\gemrb-wt\ship`, read-only: build elsewhere) with a log line per early return in `SpellCore` would settle it in one run.
- Never modify GemRB (working-rules): if the cause is the engine, write it down and file an upstream task.

## Done when
The cause is written into the concept, and either DSCOMBAT uses `SpellRES` with `bout_pacing` still passing, or the task file records why it can't.
