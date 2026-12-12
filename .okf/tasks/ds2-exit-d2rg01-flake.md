---
type: task
title: 'ds2_exit_d2rg01 sometimes keeps the road-to-Tyr prompt open after Yes'
description: 'In a loaded suite run the scenario chose Yes (trans 15, end) in S0304D5A but the dialog stayed open and no variable changed, twice in a row; alone it passes on the same build.'
status: draft
task_state: proposed
priority: 4
size: S
parent: ds2-talk-locals-persist
depends_on: []
touches: [tests/scenarios, tools/harness.py]
tags: [harness, ds2, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T02:00:00Z
---

# ds2_exit_d2rg01 flakes under load

**Opened (agent, 2026-12-12):** seen in [ds2-talk-locals-persist](/tasks/ds2-talk-locals-persist.md).

## Context
- `harness.py --all --ds2` (machine busy with other workers' builds) failed `ds2_exit_d2rg01` twice (runs `20261212-012317-...` and the rerun `20261212-012851-...`, worktree build): `chose` Yes (trans 15, `end: true`) in S0304D5A, "trace var mismatch", no var changed (GF083, GN022, L030F01 stay 0), then "steps finished while still in dialog".
- The same build, run alone right after, passed 5/5 (`GF083 0->1, GN022 0->256, L030F01 0->1`); main's build passed too. S0304D5A.DLG and every BCS were byte-identical between the two builds, so the change under test did not cause it.

## Approach
1. Reproduce under load (e.g. the suite at -j4 with a build running) and read the `chose` timing vs. the dialog's reply handling in the run log.
2. Fix the scenario wait or the driver's choice click, whichever loses the reply.

## Justification
A suite flake blocks `session.py finish` gates for unrelated tasks and wastes reruns.

## Done when
`ds2_exit_d2rg01` passes in several loaded `--all --ds2` runs.
