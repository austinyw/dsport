---
type: task
title: 'Harness: tell a script-started dialog from a player''s talk in recorded play'
description: 'play2scenario writes "talk X" for every recorded dialog_open with an actor, also when X''s script ran StartDialog; record whether the player ordered the talk so the draft gets a "dialog" step instead, and check dialog_open''s new same flag live.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/harness-dialog-open-non-actor.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/play2scenario.py, tests/scenarios/record_dialog_starts.json]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
sources:
  - id: parent
    resource: /tasks/harness-dialog-open-non-actor.md
    title: 'Harness: dialog_open names a stale actor for container/door dialogs and script-started ones'
---

# Harness: tell a script-started dialog from a player's talk

Follow-up of [harness-dialog-open-non-actor](/tasks/harness-dialog-open-non-actor.md).

## Goal
A recorded dialog that an NPC's script started (`StartDialog`/`StartDialogNoSet`) converts to a `dialog` step, a player's talk to a `talk` step, without the draft note asking the user to choose.

**Result (2026-12-03):** `dialog_open` now carries `ordered` (the speaking PC had an action queued within 0.5 s before the dialog started; `DSHarness.PollOrders`, every frame) and is emitted from a wrapped `GUIWORLD.DialogStarted` (the Tick-polled window missed chained dialogs and came ~1.5 s late). play2scenario drafts `dialog` / `talk` from it with no note. Scenario `record_dialog_starts` (a real click on DS318, then his script-started dialog) asserts true/false; its run with the click event removed converted to a draft that passed 5/5 unedited. Follow-up: [harness-record-click-vs-talk](/tasks/harness-record-click-vs-talk.md).

## Context
- After `BeginDialog`'s swap the PC is the speaker either way, and `InitDialog` sets `LastTalker` the same way, so `dialog_open` cannot tell them apart.
- No script trigger works from `GemRB.EvaluateString` (it runs on the area, not an actor), so the PC's current action is not readable there. Ideas: a GemRB Python call that returns an actor's current action or the GameControl's last click target (check `GUIScript.cpp` for one), a `GameControl` click hook in the DS GUIScripts, or the time from the last player input to the dialog.
- Also run a live `harness.py <scenario> --record` once and check `dialog_open` events carry `same` (added by the parent; checked only through a synthetic `play2scenario.convert` run). A scenario with a container/door/region dialog would check the `same` drop end to end.
- [Play-test harness](/testing/play-test-harness.md), "Dialog speaker in recorded play".

## Done when
A recorded run with one player-started and one script-started dialog with actors converts to a draft that replays without edits.
