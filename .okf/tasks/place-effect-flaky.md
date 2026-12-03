---
type: task
title: 'place_effect: TL32 flash handler times out under -j4 load'
description: 'place_effect failed once in --all -j4 on 2026-12-03 (passed on rerun): UNTIL timeout Global("TL32","GLOBAL",1), "the handler ran the flash block".'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/place_effect.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T07:45:00Z
---

# place_effect: TL32 flash handler times out under -j4 load

## Goal
`place_effect` passes under `--all -j4` without a rerun.

## Context
- Seen in [spell-area-cone-flaky](/tasks/spell-area-cone-flaky.md)'s first `--all -j4` run (2026-12-03, run `20261203-073239-place_effect`, gone after finish): `UNTIL timeout: Global("TL32","GLOBAL",1)`, then `expect FAIL the handler ran the flash block`; it passed alone on the rerun.
- Check first for a cause that is not load (spell-area-cone-flaky's turned out to be a random damage roll killing the target), then for a fixed `wait`, an `until` timeout too short for a slowed game, or a dialog freezing the queue ([Scenario format](/testing/scenario-format.md), load notes).

## Done when
Three `--all -j4` runs in a row pass it without a rerun.
