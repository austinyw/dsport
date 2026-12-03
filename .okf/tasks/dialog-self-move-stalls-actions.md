---
type: task
title: 'Dialog actions that move their own speaker stall the rest of the dialog'
description: 'Notaku''s dialog (G1570001) runs ActionOverride("DS264",MoveToPoint(..)) on himself; no one walks while a dialog freezes scripts, so every later transition''s actions (and their DT trace) wait until the dialog ends, and triggers read stale variables meanwhile.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/translate]
tags: [translator, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T22:30:00Z
---

# Dialog actions that move their own speaker stall the rest of the dialog

## Goal
Actions a dialog transition runs after a GPL "walk to point" on the speaker itself run when their transition is chosen, not after the dialog closes, so later triggers see the variables they set.

**Result (2026-12-02):** a GOXY inside a dialog now sets `WK<oid>` (plus the OR order) and the walker's own DS<oid>.baf walks with a plain `MoveToPoint` after the talk (`bafbuild.walk_blocks`; 75 scripts, 8 points for Notaku). Scenario `dialog_self_move`: both Notaku talks trace with no mismatch, the pith job gives DI30111, and WK264 is reset after the talk. Notes in [Translator internals](/translation/translator-internals.md) ("GOXY inside a dialog is deferred").

## Context
- Found in [harness-talk-lasttalkedtoby](/tasks/harness-talk-lasttalkedtoby.md) ([Play-test harness](/testing/play-test-harness.md), "A dialog action that moves its owner stalls the rest").
- G1570001 s11 / s731 and many other states: `SetGlobal("TN264",..) SetGlobal("OR264",15) ActionOverride("DS264",MoveToPoint([3000.3864]))`. GemRB runs dialog actions on the dialog owner (DS264); the self-`ActionOverride` queues a blocking `MoveToPoint` behind them. During a dialog without bits 0-2 in the DLG flags GemRB sets `DF_FREEZE_SCRIPTS`, and `Map::UpdateScripts` (ship `Map.cpp:720`) returns before actors step, so DS264 never arrives: later transitions' actions sit behind the walk until the dialog ends.
- Measured (scenario with `say 0`, continue, `say 48`, then 15 s): DS264 not at [3000,3864], s309's `SetGlobal("GF319",0)` not run, every page after s309 "trace var mismatch". Same in the real game, not only under the harness.
- Likely affects every dialog whose GPL moves the NPC (the OR<n>/TN<n> order pattern).

## Approach
In the dialog translator, defer a speaker's own movement action to the end of the talk: e.g. emit it in a non-blocking form, or move it out of the dialog into the NPC's script (set the order globals in dialog; let DS264.baf's OR264 handler do the walk once the dialog ends, which it may already do). Check what the original game does (does Notaku walk mid-talk?). Prefer the existing OR/TN order mechanism over a new one.

## Done when
A scenario through Notaku's talk (GF586 = 1; `say 0`, continue, `say 48` <L157S02>, …) shows no trace var mismatch, and a path to "I'll take the pith to Father Garyn." (s48/s50 → s719 → s720) gives the party DI30111 (`GiveItemCreate("DI30111",LastTalkedToBy,..)`), and `harness.py --all` passes.
