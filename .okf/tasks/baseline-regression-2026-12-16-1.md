---
type: task
title: 'DS2 baseline regression: ds2_level1_priest_effects now fails on main'
description: 'main''s DS2 baseline lost 1 scenario(s) that passed before; merged since: ship-hide-light-unsigned-wrap, portraits-local-override.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tests/scenarios/ds2_level1_priest_effects.json, tests/scenarios/ds1_level1_priest_effects.json, .okf/project/pitfalls.md]
tags: [testing, regression, baseline]
verify: [ds2_level1_priest_effects]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-16T10:13:52Z
---

# DS2 baseline regression on main (2026-12-16)

**Opened (mainbuild, 2026-12-16):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its targeted `--gate` receipt before
merging; main's post-merge full suite caught the regression.

## Context
- Lost scenarios: `ds2_level1_priest_effects`
- Merged since the previous baseline: ship-hide-light-unsigned-wrap, portraits-local-override
- Previous baseline: 2026-12-15 17:30:46 at main 211a5787eda0a82e065bc5c7cfa12737842cbb73 (83/83 passed in 524s (-j4, 7 lib))
- This baseline: 2026-12-16 05:13:52 at main 600bfadc2b379ac3f82d0273ef7bed22705ff79b (82/83 passed in 521s (-j4, 7 lib), reruns 114s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. More than one merge landed since the previous baseline (ship-hide-light-unsigned-wrap, portraits-local-override). Bisect over those merge commits in a worktree: check out each merge commit (or revert one merged slug at a time), rebuild with `tools/build_ds2.py`, and run `tools/harness.py --ds2 <scenario>` on each build to isolate the breaking merge.
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Result
Done (2026-12-16): races in the scenario, not a regression. Neither merge caused it: the scenario passed on the same
GemRB (`5a5b6d48d`) at 01:55 that day, portraits-local-override only changes `tools/portraits.py`, and the baseline run
and its rerun failed at different steps. No bisect was needed. Causes, from the archived logs and diagnostic runs:
- **Rerun, "the Giant Skeleton finds no warded PC"**: the first probe's Attack was still running at the second probe.
  `ActionOverride` only appends and the ward does not end a running Attack. Diagnostic runs with the first target
  forced failed 2 of 2. Fix: `ClearActions` on both monsters until they are idle, before the wards are cast.
- **First run, "Protection from Evil effects [0, 0, 0]"**: the allied Preserver (DS12, 360 px from the start) joined the
  fight, and an area Dispel Magic (`DSMN027`, opcode 58) went off during the wait; no other archived run of the scenario
  loads its projectile. Uncontested, the effects arrived within 0.7 s in 40 of 40 casts. Unwarded, the Preserver is also
  a legal target for the skeleton (2 of 12 runs with only its scripts removed). Fix: the scenario removes it.
- `ds1_level1_priest_effects` had the same stale Attack and a fixed 40 s wait for Shillelagh: `ClearActions` and an
  `until !HasItem` there too.

Proof: 24 shortened runs at `-j4` (up to the Protection from Evil check): 8 of 8 as written, 15 of 16 with the first
target forced to Player2 or Player3. The one failure is the first probe's Attack dropped on an abandoned path (the
known pitfall; seen only with the forced Player2, in 0 of 19 archived real runs); no run failed at either step above.
