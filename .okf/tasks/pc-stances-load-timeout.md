---
type: task
title: 'pc_stances times out on the area change under load'
description: 'pc_stances failed in both -j4 --all runs of 2026-12-03 (passed alone on rerun): UNTIL timeout Global("DS_AREA","GLOBAL",1026) after LeaveAreaLUA to D1RG1A, 8 s.'
status: draft
task_state: in-progress
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/pc_stances.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T04:30:00Z
---

# pc_stances times out on the area change under load

## Goal
`pc_stances` passes under `--all -j4`. Found by [party-member-vanishes-load-timeout](/tasks/party-member-vanishes-load-timeout.md): in two `--all` runs in a row on 2026-12-03 it failed in parallel with only `UNTIL timeout: Global("DS_AREA","GLOBAL",1026)` (step after `LeaveAreaLUA("D1RG1A",...)`, `timeout` 8000) and passed on the rerun alone, so `--all` listed it as flaky.

## Context
- [Scenario format](/testing/scenario-format.md): harness timeouts are wall-clock; an area load under `-j4` load can take longer than 8 s.

## Approach
- Raise that `until` timeout (e.g. 20000) and the scenario `timeout` (60) to leave room; check the later steps' fixed `wait`s after the area change too.

## Done when
Three `--all` runs in a row pass it without a rerun.
