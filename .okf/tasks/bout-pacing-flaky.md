---
type: task
title: 'Scenario bout_pacing is flaky under parallel runs'
description: 'bout_pacing failed once in harness --all -j4 (Celgor died in round 1, so the "bout still on after one round" expects failed) and passed on the rerun: its expects depend on dice rolls.'
status: draft
task_state: done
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

## Result (2026-12-02)
It is dice, plus a shared seed. GemRB seeds its RNG from `time()`, so the four `--all -j4` copies started in the same second rolled identical dice. With one seed, all four failed the same way: the two sligs (bout fighters, see arena-bout-sligs) hit Celgor with three criticals in a row (8+6+8 = 22 against 18 HP) in round 1, after a single rampager swing (a miss). The rerun one at a time got a new seed and passed. Six sequential runs (six seeds) all passed, lasting 25-53 s, with the sligs nearly always missing. No RNG seed is available, so the scenario now checks only what DS guarantees: the `wait 6000` with "bout still on" and "Celgor still stands" is gone, and the rampager-on-Celgor count is `min_count` 1 (was 4). The checks on the real causes stay: AC signed, Luck 0, no rampager hit above 24. Verified with `harness.py --all -j4 --retry 0` over four copies of bout_pacing, three times in a row: 12/12 PASS, no reruns. These were scenario-only runs on the worktree's own build; a full-suite `--all` was not run, since only this scenario changed. Follow-up: [harness-rng-seed](/tasks/harness-rng-seed.md).