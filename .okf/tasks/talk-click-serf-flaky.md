---
type: task
title: 'Scenario talk_click_serf is flaky under parallel runs'
description: 'talk_click_serf failed once in harness --all -j4 --retry 0 with "click: the creature is off screen" (DS66_4 at 1008,1728, mouse 368,1368), so no dialog started; it passed in two other full runs.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/talk_click_serf.json, gemrb/GUIScripts/darksun/DSHarness.py, .okf/testing/scenario-format.md]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Scenario talk_click_serf is flaky under parallel runs

## Goal
In task arena-opening-flaky (2026-12-02), run 1 of three `harness.py --all -j4 --retry 0` failed `talk_click_serf` with 0/1 expects: step 0 "click: the creature is off screen" (who DS66_4 at (1008, 1728), mouse (368, 1368)), then "dialog did not start". Runs 2 and 3 passed. Other workers were building and testing at the same time.

Result (2026-12-03): mouse (368,1368) is the view centre, far from the party (1150,1600): the view had not moved yet. A creature click aimed as soon as the view stood still for one tick, before the queued `MoveViewObject` ran (late under load). `DSHarness.Aim` now gives creature clicks the same 3 s settle as area-point clicks (target within a quarter screen of the centre) and keeps aiming until `aim_timeout` instead of failing at once on "off screen". With 5 workers loading the machine, three `harness.py --all -j4 --retry 0` runs of 4× talk_click_serf + talk_click_far_serf passed 15/15; the full suite passed 118/120 (widescreen: [widescreen-dspause-centre](/tasks/widescreen-dspause-centre.md); trap_request, no click step: [trap-request-flaky](/tasks/trap-request-flaky.md)).

## Approach
Reproduce with several `harness.py --all -j4 talk_click_serf talk_click_serf talk_click_serf talk_click_serf` runs and compare the failing run's view position with a passing one: did the view not centre yet (wait for the viewport before the click), or did the serf walk off (it wanders)? Compare with [harness-start-pos-drift](/tasks/harness-start-pos-drift.md).

## Done when
`talk_click_serf` passes in three `harness.py --all` runs in a row without reruns.

## Seen again (2026-12-03, mind-field-read worktree)
Failed 3 runs in a row (one in `--all`, two alone) with the same "creature is off screen" (DS66_4 at 1008,1728, mouse 368,1368) while 4 unattended workers ran builds and scenarios on the machine; the branch touched nothing of DS66 or G0600001. Load may make it reproducible.
