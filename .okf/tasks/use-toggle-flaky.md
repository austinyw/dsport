---
type: task
title: 'Scenario use_toggle is flaky under parallel runs'
description: 'use_toggle failed once in harness --all -j4 --retry 0 (6/8): the lever 2254 never closed and its gate DR2177 never opened within the until timeouts; it passed in two other full runs.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/use_toggle.json]
tags: [testing, harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Scenario use_toggle is flaky under parallel runs

## Goal
In task arena-opening-flaky (2026-12-02), run 2 of three `harness.py --all -j4 --retry 0` failed `use_toggle` with 6/8 expects: `UNTIL timeout: OpenState("DR2254",FALSE)` ("using the lever toggled it") and `UNTIL timeout: OpenState("DR2177",TRUE)` ("pulling lever 2254 opened its gate DR2177"). Runs 1 and 3 passed. Other workers were building and testing at the same time.

**Result:** done 2026-12-03: the until waits are wall-clock and click→toggle took 3.0-3.7 s (alone and at `-j12`, 18/18 passed) against a 6 s budget, so a heavily loaded machine could exceed it; the failing run's log was gone, so a lost click cannot be ruled out, but nothing reproduced one. Lever untils raised 6 → 15 s, gate untils 4 → 10 s; three `--all -j4 --retry 0` runs in a row passed 121/121.

## Approach
Reproduce with several parallel `use_toggle` runs and read the failing run's report: did the party reach the lever (walk time under load vs the use step's time), or did the use never fire? Poll with a longer `until` if it is only slow; a real miss is a bug.

## Done when
`use_toggle` passes in three `harness.py --all` runs in a row without reruns.
