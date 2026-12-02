---
type: task
title: 'Harness: a talk step leaves LastTalkedToBy unset'
description: 'The harness talk has the NPC start the dialog, so actions on LastTalkedToBy (GiveItemCreate, TakePartyItem…) fail and their transition never sets its trace variable: those dialog paths cannot be tested.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/harness.py, tests/scenarios/talk_lasttalkedtoby.json, tests/scenarios/field_conditions.json]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:00:00Z
---

# Harness: a talk step leaves LastTalkedToBy unset

## Goal
A scenario's `talk` should start a dialog the way a player's click does, with the PC as `LastTalkedToBy`, so transitions whose actions name it run in full.

**Result (2026-12-01):** the premise was wrong: the talk already sets it. `BeginDialog` swaps speaker and target when the target is the protagonist and `InitDialog` sets both sides' `LastTalker`, so Notaku's LastTalkedToBy is the male Player1 (raw `GemRB.EvaluateString` in the new scenario `talk_lasttalkedtoby`). The Notaku trace mismatches come from his own `ActionOverride("DS264",MoveToPoint(..))`: no one walks while the dialog freezes scripts, so every later transition's actions wait behind the walk. That is filed as [dialog-self-move-stalls-actions](/tasks/dialog-self-move-stalls-actions.md) (its Done when now holds this task's Notaku check). Fixed on the way: the harness's `Eval` turned `LastTalkedToBy(<object>)` into `Player1(<object>)`; it now rewrites only a bare `LastTalkedToBy`. Notes corrected in [Play-test harness](/testing/play-test-harness.md), [Scenario format](/testing/scenario-format.md), translator-internals and `field_conditions`. `harness.py --all`: 84/84.

## Context
- Seen in [g1570001-forks](/tasks/g1570001-forks.md): in Notaku's talk (DS264, D1RG07, G1570001) the "I'll take the pith" path runs `GiveItemCreate("DI30111",LastTalkedToBy,0,0,0)` (s720); after it the harness reports "trace var mismatch" on each following page, so the scenario fails.
- [field_conditions](/testing/scenario-format.md) notes the same cause: `Gender(LastTalkedToBy,..)` reads the wrong side.
- A `click` on the NPC is the workaround, but it aims at the actor's stored position: Notaku stands inside his stall and the click missed (dialog did not start).

## Approach
Find how DSHarness starts a talk (likely `ActionOverride(npc, StartDialog(.., Player1))` or similar) and start it from Player1 instead (`Dialog`/`StartDialogNoSet` from the PC), or set the talker explicitly. Check that existing talk scenarios keep their page labels.

## Done when
A scenario through Notaku's ranike task (GF586 = 1, `say` 0 on the "not delivered" root s11, then "take the pith") has no trace mismatch, and `harness.py --all` passes.
