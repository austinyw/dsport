---
type: task
title: 'Flag gate fails that come from a seeded Stage A older than the fork'
description: 'When a seeded worktree''s gate fails a scenario that a merge between the seed''s Stage A commit and the fork changed together with a Stage A input, say so (or rebuild ab and rerun) instead of reporting a regression.'
status: draft
task_state: done
parent: stage-a-seed-share-check
priority: 3
size: S
depends_on: []
touches: [tools/session.py, tools/buildstamp.py, tools/harness.py, .okf/project/pitfalls.md]
verify: [ds1_default_party, ds2_allegiance]
tags: [build, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T20:00:00Z
---

# Flag gate fails from a seed older than the fork

## Approach
1. In a seeded worktree (`work/<game>/seed.json`, which has `from` and `fork`), list the first-parent merges in `<from>..<fork>` whose diff changes a Stage A input (`buildstamp.build_modules`, limited to the stamp's `files`), and the scenarios those merges changed (`buildstamp` helper, e.g. `seed_gap()`).
2. Where `session.py gate` / finish's suite gate reruns a failed scenario: if the scenario is in that list, rebuild that game's Stage A (`ab`) once and rerun it. Otherwise print `stale seed: <scenario> changed in <merge> with <tools file>; Stage A is from <from>`, so the session or verifier does not call it a main regression.
3. Keep the seed itself unchanged. Judging `stale()` strictly against the fork would undo most seeds (49 of 58 seeded games on 2026-12-12 had such a merge in the gap).
4. Shorten the pitfalls.md entry ("A gate or suite fail in a seeded worktree...") to point at the new message.

## Justification
stage-a-seed-share-check found 1 confirmed false fail in about 30 seeded sessions (baseline-regression-2026-12-12-1, `ds2_money_debt_repay`, seed bb3e9bce vs fork ee67d513). It cost a `REFUSED gate-failed` and a verifier verdict of "separate regression". It also cost a merge of main to clear. Each such fail is rare, but the gap that causes it is present in most seeds. A targeted check costs one `ab` only when a failure matches.

## Done when
- In a worktree seeded from a Stage A older than a merge that changed a Stage A input and a scenario, a forced fail of that scenario gets the `ab` rebuild and rerun (or the message), shown in the gate output. A fail unrelated to the gap gets neither.

## Result
Result: done (2026-12-12). `buildstamp.seed_gap(lay)` lists the scenarios that a first-parent commit of main in `<from>..<fork>` changed together with a tools/ file in the seeded Stage A stamp's `files` (one `git log --first-parent --diff-merges=first-parent --name-only`; None once Stage A was rebuilt). `harness.py --all/--gate` prints `stale seed: <scenario> changed in <commit> with <tools file>; Stage A is from <from>` after the FAIL details; `session.py gate` rebuilds that game's Stage A (`ab`) once and reruns the gate when a failed scenario (gate receipt `failed`) is in the gap. pitfalls.md entry shortened to point at the message.
Evidence (this worktree, seed 59a29b0c, fork f0d84c67; gap = 7 scenarios changed with `tools/plain/dsrc.py` by b703b980):
- Forced fail of `give_items` (gap) and `ds1_default_party` (not gap), `harness.py --all --retry 0 give_items ds1_default_party`: both FAIL, one line `stale seed: give_items changed in b703b980 with tools/plain/dsrc.py; Stage A is from 59a29b0c`, nothing for ds1_default_party.
- `session.gate` with harness/build stubbed (receipt failed=[give_items]): `rebuilding Stage A (build_game.py ab) and running the gate again`, then build_game.py ab and a second harness run, passed (3 runs). With failed=[harness_aim_garbage]: one harness run, `failed: ds1`, no rebuild.
- Seed kept as is: `stale()` unchanged.
