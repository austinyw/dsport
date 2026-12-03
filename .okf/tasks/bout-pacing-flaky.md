---
type: task
title: 'Scenario bout_pacing is flaky under parallel runs'
description: 'bout_pacing failed once in harness --all -j4 (Celgor died in round 1, so the "bout still on after one round" expects failed) and passed on the rerun: its expects depend on dice rolls.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/bout_pacing.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
sources:
  - id: arena-bout-sligs
    resource: /tasks/arena-bout-sligs.md
    title: 'Arena bout sligs'
---

# Scenario bout_pacing is flaky under parallel runs

## Goal
In task init-arm-sets-flaky (2026-12-02), run 1 of `harness.py --all` failed `bout_pacing` with expects 6/9: "one round (6 s) later the bout is still on", "Celgor still stands after one round (he died in round 1 before)" and "the rampager attacked Celgor at least 4 times". It passed on the automatic rerun. Celgor (18 HP) died in round 1, so the outcome rests on dice rolls (and maybe on the sligs of [Arena bout sligs](/tasks/arena-bout-sligs.md) joining in), not on timing.

## Approach
Recount the attacks in a failing run (`harness.parse_combat(run.log)`, group by attacker and target) to see who killed Celgor in round 1. If the sligs did it, this waits on arena-bout-sligs; otherwise loosen the expects to what DS guarantees (or pin the roll, if the harness can seed GemRB's RNG).

## Done when
`bout_pacing` passes in three `harness.py --all` runs in a row without reruns.
