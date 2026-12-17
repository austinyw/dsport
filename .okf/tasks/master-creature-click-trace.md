---
type: task
title: Trace creature clicks that time out on GemRB master
description: Trace creature clicks that time out on GemRB master.
status: draft
task_state: proposed
parent: master-dialog-start
priority: 5
size: M
depends_on: [/tasks/master-dialog-start.md]
touches: [gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/talk_click_serf.json, tests/scenarios/talk_click_far_serf.json, tests/scenarios/prisoner_free.json]
tags: [gemrb, compatibility, harness]
---
# Trace creature clicks that time out on GemRB master

## Goal
Instrument the hidden harness to distinguish hovered actor, queued talk and GUIWORLD window detection on DS66_4 and freed DS319. Compare a direct talk control and ship. Preserve actual mouse input. Done when both serf clicks and prisoner_free pass on both builds or an engine reproducer is documented for upstream review.

See [six-case reproduction](/reference/gemrb-reference.md#master-dialog-recheck).
