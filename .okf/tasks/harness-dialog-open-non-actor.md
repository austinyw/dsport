---
type: task
title: 'Harness: dialog_open names a stale actor for container/door dialogs and script-started ones'
description: 'DSHarness.TrackDialogOpen reads the speaking PC''s LastTalker, which InitDialog only updates for an actor target; a dialog with a container, door or region names the previous actor, and play2scenario cannot tell a script''s StartDialog from a player''s talk.'
status: draft
task_state: open
priority: 3
size: S
depends_on: [/tasks/harness-record-manual-clicks.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/play2scenario.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T09:10:00Z
sources:
  - id: parent
    resource: /tasks/harness-record-manual-clicks.md
    title: 'Harness: record the player''s clicks on actors in manual runs'
---

# Harness: dialog_open names a stale actor for non-actor dialogs

Follow-up of [harness-record-manual-clicks](/tasks/harness-record-manual-clicks.md).

## Goal
A recorded `dialog_open` never names the wrong actor, and play2scenario writes a `dialog` step for a script-started dialog instead of a `talk`.

## Context
- `DialogHandler::InitDialog` sets `spk->objects.LastTalker = targetID` for every target but the target's own `LastTalker` only for actors; the PC's value is overwritten either way, so check whether a non-actor target leaves a usable trace (e.g. `Name()` fails and `who` becomes null, which is fine) before changing anything.
- Script-started dialogs (`StartDialog`/`StartDialogNoSet` from an NPC script) also make the PC the speaker after `BeginDialog`'s swap. A way to tell them apart: whether the player gave an order just before (e.g. the PC's current action was `Dialog`/`MoveToObject` toward the target), or the target's script ran the action; or record the GUI click on the actor.
- [Play-test harness](/testing/play-test-harness.md), "Dialog speaker in recorded play".

## Done when
A recorded run with a container/door dialog and a script-started dialog converts to a draft whose steps replay without edits, or the draft notes say exactly which step to change.
