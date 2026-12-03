---
type: task
title: 'Harness: dialog_open names a stale actor for container/door dialogs and script-started ones'
description: 'DSHarness.TrackDialogOpen reads the speaking PC''s LastTalker, which InitDialog only updates for an actor target; a dialog with a container, door or region names the previous actor, and play2scenario cannot tell a script''s StartDialog from a player''s talk.'
status: draft
task_state: done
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

Result: a stale partner (container/door/region dialog) is flagged (`same`) and dropped, so the draft gets a `dialog` step; script-started dialogs with actors moved to [harness-script-dialog-start](/tasks/harness-script-dialog-start.md).

## Context
- `DialogHandler::InitDialog` sets `spk->objects.LastTalker = targetID` for every target but the target's own `LastTalker` only for actors; the PC's value is overwritten either way, so check whether a non-actor target leaves a usable trace (e.g. `Name()` fails and `who` becomes null, which is fine) before changing anything.
- Script-started dialogs (`StartDialog`/`StartDialogNoSet` from an NPC script) also make the PC the speaker after `BeginDialog`'s swap. A way to tell them apart: whether the player gave an order just before (e.g. the PC's current action was `Dialog`/`MoveToObject` toward the target), or the target's script ran the action; or record the GUI click on the actor.
- [Play-test harness](/testing/play-test-harness.md), "Dialog speaker in recorded play".

## Done when
A recorded run with a container/door dialog and a script-started dialog converts to a draft whose steps replay without edits, or the draft notes say exactly which step to change.

## Outcome (2026-12-03)
- Confirmed in GemRB source: `InitDialog` (DialogHandler.cpp:77-82) writes `LastTalker` only when the target is an actor, so a container/door/region dialog leaves the PC's previous partner and `Name("X",LastTalkedToBy(PlayerN))` still matches it. No other trigger gives the live target: `NullDialog` is not in DS's trigger.ids (adding an id risks a clash, see hplost-trigger-id-clash), `InteractingWith` needs an actor Sender and `GemRB.EvaluateString` runs on the area, and object filters (`Gabber`, `Protagonist`) give only the speaker.
- DSHarness `TrackDialogOpen` now remembers each PC's partner at its last `dialog_open` and emits `same=True` when it did not change. play2scenario drops a `same` partner whose ARE/CRE dialog is not the one that ran (notes it) and falls back to the area's speakers, else a `dialog` step. A changed partner with another dialog still gets `talk X` + `"dlg"` (an actor given a dialog in play).
- Checked with a synthetic run through `play2scenario.convert` (main's build/ds1 and work/ds1/src): DS249 (G0760063) then a dialog no actor has (G005092C): `same=True` -> `talk DS249`, `dialog G005092C` + the "ignored" note; `same=False` -> `talk DS249` + `"dlg"` as before. Not run live: the worktree had no build (main's Stage A was being rebuilt) and no scenario has a container/door dialog.
- Not done: telling a script's `StartDialog` from a player's talk with an actor (the `talk` note still says to switch to `dialog`); filed as [harness-script-dialog-start](/tasks/harness-script-dialog-start.md), with the live check of `same`.