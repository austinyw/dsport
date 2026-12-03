---
type: task
title: 'Harness: record the player''s clicks on actors in manual runs'
description: 'Manual runs do not record which actor the player clicked or talked to, so play2scenario has to guess the speaker (ARE/CRE dialog lookup) and cannot find actors created in play; record the click target so a draft gets the right talk/click step.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/harness-play-to-scenario.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/play2scenario.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T21:55:00Z
sources:
  - id: parent
    resource: /tasks/harness-play-to-scenario.md
    title: 'Harness: turn a recorded session into a scenario'
---

# Harness: record the player's clicks on actors in manual runs

Follow-up of [harness-play-to-scenario](/tasks/harness-play-to-scenario.md).

## Goal
A manual run's events say which actor started each dialog the player opened (and other actor clicks), so `tools/play2scenario.py` emits `talk`/`click` on that actor instead of guessing.

## Context
- Today `play2scenario` takes the speaker from a scripted run's `talk`/`click` events. A manual run has neither: it looks for an actor of the current area whose ARE entry (or CRE) has the dialog, and falls back to a `dialog` step with a note. Actors made in play (the freed prisoner DS319, a CLONE) have no ARE entry and their CRE dialog field does not name G0051982, so the draft gets `{"dialog": "G0051982"}`, which waits forever on replay unless edited.
- Options: in `DSHarness.TrackPlay`, when a dialog starts (the DSDialogUI hooks already see it), log the speaker (`GemRB.GetVar`/the dialog's target actor, by script name) as a `talk` event with `"manual": true`; or hook the game's action on actor click. Keep the per-tick cost as it is.

## Done when
A `--manual` (or simulated: events without the scripted talk/click) prisoner_free run converts to a draft whose 319 dialog is `click DS319` / `talk DS319`, and it passes when replayed.
