---
type: task
title: 'Harness: check when a recorded click on an actor must replay as "click", not "talk"'
description: 'play2scenario drafts a player''s ordered dialog_open as "talk X", which replays as X''s StartDialogNoSet(Player1); find dialogs whose triggers differ for a real click (NIDSpecial1, PC as Sender) and draft "click" for them, or show none exist.'
status: draft
task_state: open
priority: 8
size: S
depends_on: [/tasks/harness-script-dialog-start.md]
touches: [tools/play2scenario.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
sources:
  - id: parent
    resource: /tasks/harness-script-dialog-start.md
    title: 'Harness: tell a script-started dialog from a player''s talk in recorded play'
---

# Harness: recorded click vs talk

Follow-up of [harness-script-dialog-start](/tasks/harness-script-dialog-start.md).

## Goal
A recorded player's talk replays the way the player started it, when that matters.

## Context
- `dialog_open ordered: true` becomes `{"talk": X}`; the harness's talk step runs `ActionOverride(X,StartDialogNoSet(Player1))` (X is the Sender, swapped to the PC), while a real click queues `NIDSpecial1` on the PC (`GameControl::TryToTalk`, BD_TARGET, CHECKDIST: the PC walks first).
- In `record_dialog_starts` both opened the prisoner's USEWITH root the same way. A PC-sent `StartDialogOverride` did not (the root's `Name("DS318",Myself)` failed), so dialogs testing `Myself`/`LastTalkedToBy` may differ.
- [Play-test harness](/testing/play-test-harness.md), "Dialog speaker in recorded play".

## Done when
A scenario shows a dialog whose talk and click replays differ (then play2scenario drafts `click` for it), or the concept records that none was found and why.
