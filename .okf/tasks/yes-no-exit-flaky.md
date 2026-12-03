---
type: task
title: "yes_no_exit: 'Yes' does not teleport the party under -j4 load"
description: "yes_no_exit failed once in --all -j4 on 2026-12-03 (passed on rerun): expect FAIL 'Yes' teleports the party to region 28."
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/yes_no_exit.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T07:45:00Z
---

# yes_no_exit: 'Yes' does not teleport the party under -j4 load

## Goal
`yes_no_exit` passes under `--all -j4` without a rerun.

## Context
- Seen in [spell-area-cone-flaky](/tasks/spell-area-cone-flaky.md)'s first `--all -j4` run (2026-12-03, run `20261203-073636-yes_no_exit`, gone after finish): `expect FAIL 'Yes' teleports the party to region 28`; it passed alone on the rerun.
- Likely a fixed `wait` before the `expect`: replace it with an `until` on the teleport's own result ([Scenario format](/testing/scenario-format.md), load notes).

## Done when
Three `--all -j4` runs in a row pass it without a rerun.
