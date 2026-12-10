---
type: task
title: 'Harness: let a talk step speak as PlayerN'
description: 'The talk step always speaks as Player1, so a recorded talk by Player2-4 replays differently when the dialog tests LastTalkedToBy (162 Gender(LastTalkedToBy,...) triggers in DS1). Add "pc": N to the talk step and have play2scenario pass the recorded pc.'
status: draft
task_state: in-progress
parent: harness-record-click-vs-talk
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tools/play2scenario.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:45:00Z
sources:
  - id: parent
    resource: /tasks/harness-record-click-vs-talk.md
    title: 'Harness: check when a recorded click on an actor must replay as "click", not "talk"'
---

# Harness: talk as PlayerN

Follow-up of [harness-record-click-vs-talk](/tasks/harness-record-click-vs-talk.md).

## Goal
A recorded talk by any party member replays with that member as the talker.

## Context
- The talk step runs `ActionOverride(X,StartDialogNoSet(Player1))`. `BeginDialog` swaps speaker and target only when the target is the protagonist or (the speaker is not) and the target is in the party, so `StartDialogNoSet(Player2)` should also make Player2 the speaker; check it.
- `dialog_open` already records `pc`; play2scenario now notes "player N started it, but the talk step speaks as Player1" when the dialog tests `LastTalkedToBy` ([Play-test harness](/testing/play-test-harness.md), "Talk vs click").
- DS1 dialogs test the talker with `Gender(LastTalkedToBy,...)` (162 triggers) and `Range(LastTalkedToBy,n)` (5 dialogs).

## Done when
`{"talk": X, "pc": 2}` makes Player2 the talker (a scenario checks `Gender(LastTalkedToBy...)` or `LastTalkedToBy(Player2)`), and play2scenario drafts it from a recorded `pc`.
