---
type: task
title: 'Shrink the Stage A pool worker start state'
description: 'Cut the ~0.74 GB OpenBLAS thread buffers every build process commits on import of numpy (OPENBLAS_NUM_THREADS=1, per build-worker-memory-profile) so more workers fit in the commit limit: two full pools without hitting the cap, or room for a third slot.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/build-worker-memory-profile.md]
touches: [tools/paths.py, tools/resources.py, tools/build_ds2.py]
tags: [build, memory]
verify_none: Build tooling; proof is identical Stage A output (byte compare of WORK/<game>/src against a build before the change) plus the commit numbers.
---

# Shrink the Stage A pool worker start state

**Opened (user, 2026-12-18)**, from the build-speed review. Do what [build-worker-memory-profile](/tasks/build-worker-memory-profile.md) found worth doing; if it rejected this, close as rejected.

## What the profile found (2026-12-18)
The start state is OpenBLAS, not translator data: `import numpy` (via `items.py`, which `driver.py` imports) commits ~755 MB in every process on this 32-thread machine (a ~23.6 MB buffer per thread); with `OPENBLAS_NUM_THREADS=1` it is 16 MB, and a worker after `_init_worker` holds 34-35 MB. The GPL, records and `Ctx` copies are ~3 MB together, so the old candidates (loading less GPL, shared memory) save nothing. Numbers: [plaintext-sources-pipeline](/pipeline/plaintext-sources-pipeline.md), "Pool worker memory".

## Do
- Set `OPENBLAS_NUM_THREADS=1` (`os.environ.setdefault`) before numpy is first imported, in a module every build entry point loads first (e.g. `paths.py`), so the build parent, Stage A and Stage B pool workers (spawned children inherit the environment) and other tools get it. Check no tool needs multi-threaded BLAS (numpy here is image and array work; `sprite3d_paint.py` has the only `@`, a 3-vector).
- Lower `resources.WORKER_PEAK_GB` by what the remeasure shows (expected ~2.0 -> ~1.3 GB) and the parent's share if `resources` counts it.

## Done when
- Stage A output for DS1 and DS2 is byte-identical to the build before the change (diff `WORK/<game>/src` of two builds from the same commit's inputs).
- Peak commit per worker is measured again and `resources.WORKER_PEAK_GB` updated; the Result says how many workers two DS2 pools now get with the 16 GB reserve, and whether `DS_POOL_SLOTS=3` now fits (if so, raise the default and say so).
- DS1 and DS2 gate builds pass.

## Result (2026-12-18)

Done. `paths.py` sets `OPENBLAS_NUM_THREADS=1` with `os.environ.setdefault` (an explicit value still wins); `build_game.py` loads `paths` before numpy through `buildstamp`, and `build_ds2.py` now imports `paths` first (`rgn2area` loaded numpy before it). Spawned pool workers inherit the setting. No tool needs threaded BLAS: the only matrix products are 3-vector luminance dots (`sprite3d_paint.py`, `ui3d.py`), and Blender scripts run in Blender's own Python.

- **Byte-identical Stage A**: `build_game.py a` and `build_ds2.py a` from this commit, once with `OPENBLAS_NUM_THREADS=32` (the old default on this 32-thread machine) and once without it. `diff -rq` of `work/<game>/src` finds no difference: DS1 5,866 files, DS2 8,131 files.
- **Start state**: process commit after `from translate import driver` is 760 MB with 32 threads and 21 MB with 1.
- **Peak commit per process**: the build's process tree was polled every 0.3 s through `resources.process_info`.
  - DS1 (old run: 4 workers; new run: 3): workers 2.35-2.55 -> 1.67-1.87 GB, parent 4.73 -> 4.02 GB.
  - DS2 (old run: 2 workers; new run: 4): workers 2.02-2.07 -> 0.94-1.31 GB, parent 4.19 -> 3.53 GB.
- **`resources.WORKER_PEAK_GB` 2.0 -> 1.3**: the DS2 peak, the same basis as the 2026-12-11 value. DS1 workers run about 0.5 GB over it, as they ran over 2.0 before (2.55), and the 16 GB reserve absorbs that. `COMMIT_RESERVE_GB` stays 16; parents drop ~0.7 GB inside it. The selftest now pins 2.0, which its numbers assume (`resources.py --selftest` passes).
- **Two DS2 pools**: a pool gets `(available - 16) // peak` workers, at most 8. Two full 8-worker pools now need 36.8 GB of available commit (16 + 2 x 8 x 1.3), down from 48 GB. At the 20.2 GB free seen during this session, a new pool gets 3 workers instead of 2. A full pool now needs 26.4 GB available instead of 32 GB.
- **Machine-wide**: 66 python processes held 40.6 GB during this session, and 23 of them were over 0.7 GB. On main's code, that is ~17 GB of OpenBLAS buffers, which come back as sessions move to this code.
- **`DS_POOL_SLOTS=3` does not fit yet; the default stays 2.** Three full pools need 47.2 GB available (16 + 24 x 1.3) plus three parents of ~4 GB. This session saw 20-23.5 GB free with two small pools running. Even with the ~17 GB saving, that is ~40 GB. The cap would keep a third pool commit-safe by giving it fewer workers. Pool-slot waits this session were 6.8, 18.5 and 28.2 min, and one 30 min timeout made a build run serial. So [build-pool-third-slot](/tasks/build-pool-third-slot.md) re-measures free commit once all workers run this code.
- **Players notice nothing**: this is build tooling only, and the game files are byte-identical.

## Gate

### Gate failure 1 (2026-12-18)

Reason: `session.py gate build-worker-memory-shrink --missing` exit 1, output in D:\Downloads\gemrb\dsport\work\worker-logs\w8-20261218-093406-gate.log, its end:  61.1, dialogs 11.4, check-anims 9.0, areas 5.6, scripts 4.4, assets 3.6, area-art-pack 2.9, merge 0.7, stores-pregens-spells 0.5, start-gui-cfg 0.1 built D:\Downloads\gemrb\dsport\.claude\worktrees\build-worker-memory-shrink\build\ds2 | start area D2RG32 | cfg D:\Downloads\gemrb\dsport\.claude\worktrees\build-worker-memory-shrink\build\darksun-ds2.cfg GATE ds2: tools\harness.py --gate build-worker-memory-shrink --ds2 --gate build-worker-memory-shrink (ds2): 12 scenario(s): ds2_area_load_screen, ds2_dscombat_draxan, ds2_faction_matrix, ds2_journal, ds2_new_game, ds2_npc_walk, ds2_pc_death, ds2_shake, ds2_spell_conditions, ds2_travel, ds2_walk, ds2_west_gate PASS (lib) ds2_faction_matrix 0.9s PASS (lib) ds2_pc_death 1.0s PASS (lib) ds2_shake 0.5s PASS ds2_journal 8s PASS ds2_new_game 13s PASS ds2_area_load_screen 17s PASS ds2_npc_walk 17s PASS ds2_dscombat_draxan 28s PASS ds2_travel 16s PASS ds2_spell_conditions 21s PASS ds2_west_gate 13s PASS ds2_walk 15s 12/12 passed in 58s (-j4, 3 lib) video: 9 dummy (no window), 0 hidden desktop gate receipt: D:\Downloads\gemrb\dsport\.claude\worktrees\build-worker-memory-shrink\build\receipt-ds2.json GATE build-worker-memory-shrink: failed: ds1

Fixed (2026-12-18): DS1 failed only on `clone_getxy_dialog`, the main-wide regression filed as baseline-regression-2026-12-18-1 and fixed on main (441c092e, the scenario now expects the wine bottles in the pack). Merged main into this branch, rebuilt DS1 and ran `harness.py clone_getxy_dialog`: PASS (both expects ok). This task's change was not the cause; DS2's 12 gate scenarios had already passed.
