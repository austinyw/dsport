---
type: task
title: 'Why object functions are false in the harness''s EvaluateString triggers'
description: 'In arena_opening, Nearest([ENEMY]), SecondNearest([ENEMY]) and NearestEnemyOf(Player1) evaluated false through GemRB.EvaluateString (area context) while Exists([ENEMY]) was true. Find out why, and whether DSHarness''s talker check Name(n,LastTalkedToBy(PlayerN)) is affected.'
status: draft
task_state: done
parent: arena-opening-celgor-swing-flaky
priority: 4
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, engine-facts]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Why object functions are false in the harness's EvaluateString triggers

## Goal
Know which object forms work in `expect`/`until` lines, and whether the harness's own talker check is affected.

Result (2026-12-10): GemRB's text parser breaks every `Func([spec])`: `ParseText.cpp:154-156` calls `ParseIdsTarget` without skipping the `[`, so the spec matches nobody (also in v0.9.5 and master). Chains without a spec work, so the talker check `Name("X",LastTalkedToBy(PlayerN))` is fine (`record_dialog_starts` asserts `who == 'DS318'`); no DSHarness change. Probe results: `Nearest([PC])`/`Nearest([ENEMY])`/`Nearest([2])` false, `Nearest(Player1)` and `StrongestOf([PC])` true. `ActionOverride(Nearest([ENEMY]),...)` is rejected as malformed (`'nemy]...'`). `NearestEnemyOf(Player1)` was false through `ActionOverride` too, so the context is not the cause there (likely Player1's sight). Written to gemrb-facts.md (Triggers), scenario-format.md and pitfalls.md.

## Context
- Found in [arena-opening-celgor-swing-flaky](/tasks/arena-opening-celgor-swing-flaky.md) (2026-12-05), with probe expects during the bout in D1RG2A: `Exists([ENEMY])`, `HPGT([ENEMY],0)` and `Exists([255])` were true; `Exists(Nearest([ENEMY]))`, `Exists(SecondNearest([ENEMY]))`, `Exists(NearestEnemyOf(Player1))` and `Exists(LastTalkedToBy(Player1))` were false. A quoted name inside a function (`NearestEnemyOf("DS296")`) is not parsed at all: `ParseText.cpp` `ParseObject` takes only nested functions or a `[spec]` inside one. The two `Nearest([ENEMY])` results are not explained: with the area as Sender, `DoObjectChecks` returns true (`Matching.cpp`), so the list should hold the foes.
- The same objects work in a compiled BAF on an actor (`tests/baf/celgorhit.baf`), which is how arena_opening checks both copies of DS269 now.
- `DSHarness.py` (talker detection, around `Name("%s",LastTalkedToBy(Player%d))`) relies on an object function in this context. If those are always false, that check never names a talker.

## Approach
Run a small scenario with `py` steps that print `GemRB.EvaluateString(...)` for these forms, plus `Exists(Myself)`, `Exists(Player1)` and `Exists(Nearest([PC]))`. Read `GetScriptableFromObject` / `GetActorFromObject` in 0.9.5 for the filter path with a Map Sender. Record the rule in `.okf/engine/gemrb-facts.md` and scenario-format.md, and fix DSHarness's talker check if it is dead.

## Done when
The rule is written down with its source line, and the talker check either works (shown in a scenario) or is fixed.
