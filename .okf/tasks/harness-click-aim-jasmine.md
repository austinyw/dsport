---
type: task
title: 'Harness: a "click" on Jasmine (DS249, D1RG02) cannot aim'
description: 'The click step on DS249 failed twice with "click: cannot aim at the target", pos 0, mouse [4058, 0]: SaveObjectLocation gave no position. Find why and fix the click step.'
status: draft
task_state: proposed
parent: harness-record-click-vs-talk
priority: 6
size: S
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T23:45:00Z
sources:
  - id: parent
    resource: /tasks/harness-record-click-vs-talk.md
    title: 'Harness: check when a recorded click on an actor must replay as "click", not "talk"'
---

# Harness: click on Jasmine cannot aim

Follow-up of [harness-record-click-vs-talk](/tasks/harness-record-click-vs-talk.md).

## Goal
`{"click": "DS249"}` in D1RG02 clicks Jasmine like any other creature.

## Context
- In two runs (start [4698, 330], GF328/GF327/GF277/GF326 = 0) a `move` step, then a `do` of `ActionOverride("DS249",StartDialogNoSet(Player1))` on the area, then `{"click": "DS249"}` failed after 60 aim ticks: `"pos": 0, "mouse": [4058, 0]`. The view went to x 4058, y 0, not to her (4698, 213).
- The click step's `SaveObjectLocation("GLOBAL<AIM_VAR>","","DS249")` runs with `ExecuteString(..., 1)`, on Player1's queue; Player1 may still have the move queued, or a dialog had just been opened by the queued talk (in one run the dialog opened right after the aim failed).
- A `SaveObjectLocation("GLOBALP1POS","",Player1)` `do` step (who 1) right after a move also read 0.

## Done when
A scenario clicks DS249 after a move and opens G0760063, or the trap is recorded in the [scenario format](/testing/scenario-format.md).
