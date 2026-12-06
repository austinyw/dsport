---
type: task
title: 'Recalibrate the machine-wide GemRB slot cap now that hidden runs render at 30 fps'
description: 'The 8-slot default was calibrated with every GemRB at 144 fps (VSync). At 30 fps each uses about a quarter of the CPU and half the GPU, so more slots may fit: rerun the calibration and adjust paths.GEMRB_SLOTS if it pays.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/paths.py]
verify_none: 'a harness concurrency default; checked by 17 full DS1 suites at N = 8..24 (calibration tables in harness-instance-cap), no scenario tests the slot count'
tags: [harness, performance, testing, claude-only, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:40:00Z
---

# harness-slots-recalibrate-fps: does the slot cap still fit at 30 fps?

## Context
[harness-instance-cap](/tasks/harness-instance-cap.md) set `paths.GEMRB_SLOTS = 8` from a calibration
(`DS_GEMRB_SLOTS=N harness.py --all -j N`, see [Harness instance cap](/testing/harness-instance-cap.md)), when
each hidden GemRB rendered at 144 fps. [paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md) capped hidden runs at
30 fps (`harness.HIDDEN_FPS`): one idle GemRB went from 19.8% to 4.8% of a core and from 1.2% to 0.5% of the
3D engine ([GPU use of harness runs](/reference/gpu-usage.md)).

## Approach
Repeat the calibration (three runs per N, N = 8, 12, 16, no other GemRB running, so it needs a quiet machine:
no workers) and compare wall time and rerun-passes with the table in the instance-cap page. Raise the default
only if a larger N is faster without more rerun-passes. Record the new table in the same page.

## Done when
The calibration table has a 30 fps row set and `GEMRB_SLOTS` matches it (changed or confirmed).

## Needs user (2026-12-04)
An unattended worker claimed this task while 8 other task worktrees were checked out and 4 GemRB
and 9 claude processes were running. A slot calibration under that load would measure the other
workers, not the slot cap, so no runs were made and `GEMRB_SLOTS` is unchanged.

- Open question: when can the machine be quiet (no `tools/workers.py`, no other GemRB)? Run this
  task then, in an interactive session, not from a worker.
- Follow-up filed: [workers-skip-quiet-tasks](/tasks/workers-skip-quiet-tasks.md), so a worker does not claim it again.

## Result (2026-12-05, done)
The user made the machine quiet (no workers, "take on the quiet machine necessary tasks"), so the question above is answered. Calibration on main's game `d132d86` with `ship-install` `db591ffa3`, 136 DS1 scenarios, N interleaved, full tables in [Harness instance cap](/testing/harness-instance-cap.md#recalibration-at-30-fps-2026-12-05):
- Quiet, 3 runs each: N = 8 ~347 s, 12 ~249 s, 16 ~202 s, all with **no** rerun-pass; N = 20 and 24 no faster (parallel phase floors at ~170 s) and 1-2 reruns (chargen_clicks, fullscreen_toggle, creature_spell_pick) that add 40-100 s.
- Under back-to-back `build_game.py ab` (8 builds, none slower): N = 12 255-287 s, N = 16 205-247 s, one rerun-pass in three runs each.
- CPU averaged 7-14%; GPU at N = 16 averaged 13%, peak 36% (N = 8: 9%, peak 55%), so [gpu-spikes-recheck](/tasks/gpu-spikes-recheck.md)'s spikes do not argue against 16.
- `paths.GEMRB_SLOTS` 8 -> **16** (`DS_GEMRB_SLOTS` still overrides). Each full suite gets about 40% faster when several run at once.
