---
type: task
title: 'Scenario follow_clone fails "232 walked up to the party" under load'
description: 'follow_clone failed 1 of 3 full harness --all -j4 runs on 2026-12-03 (expects 4/7, UNTIL timeout Global("FTNEAR","GLOBAL",1) three times) while other workers loaded the machine.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/follow_clone.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T07:40:00Z
---

# Scenario follow_clone fails "232 walked up to the party" under load

## Goal
In trap-request-flaky's second `harness.py --all -j4 --retry 0` run (2026-12-03, other workers busy), `follow_clone` failed with expects 4/7, after 101 s: `UNTIL timeout: Global("FTNEAR","GLOBAL",1)` three times, and "232 walked up to the party" (follow 1), "232 followed again" (follow 2) and "232 followed a third time" (follow 3) all failed. It passed in the other two runs.

## Context
[Scenario format](/testing/scenario-format.md) (waits under `-j4` load), [non-actor-followers](/tasks/non-actor-followers.md).

## Approach
Run `harness.py --all -j4 --retry 0 follow_clone follow_clone follow_clone follow_clone` and read a failing run's `events.jsonl`. Did creature 232 never start following (a missed script tick, or the clone not created), or was it too slow to come within the `FTNEAR` range before the `until` timed out?

## Done when
`follow_clone` passes 4/4 in parallel and in three `harness.py --all` runs in a row without reruns.
