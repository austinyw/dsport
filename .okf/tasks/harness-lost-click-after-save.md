---
type: task
title: 'Find why a click right after a save and a window open is lost'
description: 'In pause_save_name a Cancel click on DSSAVENAME posted 800 ms after Save game (just after a save) never reached the button; with more delay it did.'
status: draft
task_state: done
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/DSHarness.py]
tags: [harness]
verify: [pause_save_name, chargen_clicks, pause_save_quit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T06:00:00Z
sources:
  - id: pause-menu-save-name
    resource: /tasks/pause-menu-save-name.md
    title: 'Let the player name a save from the pause menu'
---

# Find why a click right after a save and a window open is lost

## Goal
Know why the press step can be lost, so scenarios need no padded waits.

Result (2026-12-04): the driver held the posted button 100 ms, and SDL's garbage `WM_MOUSELEAVE` motion could come between down and up, so the up went to another view; press clicks are now posted with no hold (`"hold": 0`) and `pause_save_name` passes with 800 ms (see [Scenario format](/testing/scenario-format.md), "Lost press clicks").

## Context
- [Esc guard](/engine/esc-guard.md), "Save name window": in `pause_save_name` the third Save game press (800 ms "time"), right after an overwrite save, opened the save-name window, but the following `press` on `DSSAVENAME` "Cancel" (a real click at the right spot, events.jsonl) never ran its callback, twice. A `shot` step between them made it pass; the scenario now waits 1500 ms.
- Possibly the save's disk write stalls the frame loop and the posted mouse down/up are coalesced or arrive before the window is laid out; or the press sentinel (F11) is taken before the click is handled.

## Approach
Set the wait back to 800 ms, log `GemRB.GetView("DSSAVENAME")` frame and the event times in DSHarness's press handler, and see whether the click arrives before the window is drawn.

## Done when
The cause is written into [Scenario format](/testing/scenario-format.md) and either fixed in the press step or documented as a wait rule.
