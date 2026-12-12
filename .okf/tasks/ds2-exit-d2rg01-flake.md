---
type: task
title: 'ds2_exit_d2rg01 sometimes keeps the road-to-Tyr prompt open after Yes'
description: 'In a loaded suite run the scenario chose Yes (trans 15, end) in S0304D5A but the dialog stayed open and no variable changed, twice in a row; alone it passes on the same build.'
status: draft
task_state: done
priority: 4
size: S
parent: ds2-talk-locals-persist
depends_on: []
touches: [tests/scenarios, tools/harness.py]
verify_none: no game, tool or scenario change (the cause was already fixed on main by 69a928d6); only this task file and a pitfalls.md sentence, checked by 3 loaded --all --ds2 runs in Result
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

## Result
**Result (agent, 2026-12-12):** not a choice-timing flake, and already fixed on main. Every archived failing run of `ds2_exit_d2rg01` with this symptom (main's `build/harness/runs`: 18 runs from 2026-12-04 to 2026-12-12 07:15, plus `transform-queue-order`'s `20261212-105627`) fits one of these. 14 have `Found 's045d078.dlg'` in their `run.log` and never load `s0304d5a.dlg`: object 3508's NOORDERS encounter dialog opened instead of the road prompt. 2 (12-04 13:54, 12-10 04:55) load both: the encounter took over after the prompt. 2 (12-07 21:44, 21:46) load only `s0304d5a.dlg` and predate cd160272 (21:58), which gave the prompt its real Yes/No replies. The driver's `[S0304D5A s0]` page and `chose Yes` came from the scenario's named dialog, not the engine, so it looked like a lost reply. All 18 (and the 10:56 one) used a scenario copy without `start.pre_globals` `PN3508_1 = 9`. Commit 69a928d6 (baseline-regression-2026-12-12-1, 07:29) added that line to hold the encounter loop off. The task's own runs (01:23, 01:28) predate it. The one later failure (10:56) came from a worktree forked before it.
Check: on this branch (which has 69a928d6), 3 `harness.py --all --ds2 -j4` runs while other workers built and tested on the machine all passed `ds2_exit_d2rg01` (15-16 s). Runs `20261212-160623` and `-161520` loaded `s0304d5a.dlg` and set GF083 0->1, GN022 0->256, L030F01 0->1, TU2975 0->4. No driver or scenario change was needed. The pitfalls.md entry on `[DLG sN]` labels now says how to tell which dialog opened from an archived run.
Side note: all 3 runs failed `ds2_chargen_levels` ("single 7"). The worktree's DS2 Stage A was seeded from main at 4212fb95, before ds2-chargen-levels (df32969d) added STARTLEV in `tools/rules.py` (seeded `clskills.2da` has no STARTLEV column; main's Stage A is now 804feeb5 with the new `rules.py`). This is the seed gap that [stage-a-seed-gap-fail-hint](/tasks/stage-a-seed-gap-fail-hint.md) already proposes to flag, so no new task.
