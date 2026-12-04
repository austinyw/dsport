---
type: task
title: 'GPU spikes to 100% during builds and test runs, but no process accounts for it'
description: 'Diagnose who uses the NVIDIA 3D engine while workers build and run scenarios (something else on the machine, or our own harness/GemRB setup using GPU it does not need), and cut that use if it is ours so builds and tests run more efficiently.'
status: draft
task_state: done
verify_none: harness run setting (cfg CapFPS for hidden runs); proven by a passing `harness.py --all` and `--all --ds2` receipt and the per-process GPU/CPU readings in the outcome
priority: 4
size: M
depends_on: []
touches: [tools/harness.py]
tags: [harness, performance, investigation, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# paranoia-gpu-usage: GPU at 100% with nothing to show for it

## Goal
Find out what keeps the GPU at 100% in short, regular spikes while workers build and run scenarios, and decide from the evidence which of these it is:
1. **Something else on the machine** uses the GPU (not ours: name it, the user decides what to do about it); or
2. **Our build or test process** uses GPU resources it does not need (GemRB instances, their hidden desktops, the screenshot path, launch/teardown churn), in which case reduce it so builds and tests take fewer resources and run faster and more reliably.

This is a diagnosis task first. A fix only when the evidence points at our own process.

## Observations (2026-12-03, during click-scenarios-flaky-j4, 4-5 workers + main rebuild running)
- User's Task Manager (screenshots `ref/captures/gpu-3d-spikes-20261203.png` and `ref/captures/gpu-taskmgr-processes-20261203.png` in the main checkout, gitignored, 19:43): the GPU 3D graph spikes to 100% every few seconds, between ~25% baselines. At the same moment the Processes tab totals GPU 100% while the rows add up to ~14%: six `gemrb.exe (2)` rows at 0.4-3.2%, Desktop Window Manager 1.6%, System 1.4%, Firefox 0.2%.
- The 100% is the NVIDIA GeForce RTX 5070 Ti (counter LUID `0x00000003_0x0e97d9ae`, 5.5 GB dedicated in use). Other adapters: AMD Radeon iGPU (`..._0x0001904f`) and a 33-engine software adapter (`..._0x0001901b`, 0 MB dedicated, likely WARP / Basic Render).
- `Get-Counter '\GPU Engine(*engtype_3D)\Utilization Percentage'` sampled every ~0.5 s for 20 s on the NVIDIA LUID: per-process values summed to 20-30% at peak (median 20%), 8-9 GemRB processes at 4-5% each. The counters never showed the 100%: most of the busy time is charged to no process alive at sampling time.
- CPU at the same time: 15% total, disk idle. `build_game.py` itself is CPU-only (one core at 100%, see [build-game-parallel](/tasks/build-game-parallel.md)); the GPU users are the scenario runs (GemRB on private desktops, `harness.py`).
- Startup is slower in parallel: `pickup_pile` reached `ready` in 2.6 s alone vs 6.5 s under -j8 (with spare CPU), which fits GPU queuing at launch.

- **Heavy-load failures with idle CPU** (same session, same build, engine unchanged): `harness.py --all -j4` runs 1 and 2 (19:00-19:26, overlapping three other workers' `--all` suites and a main rebuild, ~16 GemRB at once) left 5 and 13 scenarios failing even on their serial rerun (`start_menu` / `load_game` "control is hidden", `store_window` "no store window", `chargen_clicks`, `pause_save_*`, `prisoner_free`, `pickup_pile` aim off screen). Runs 3 and 4 (19:27-19:46, workers stopping) passed 129/129. CPU stayed ~15% overall, so the shared bottleneck is something else: the GPU is the prime suspect. Logs: `build/all1.log`..`all5.log` in the click-scenarios-flaky-j4 worktree (gone after finish; numbers here).

- **nvidia-smi (use it: user instruction 2026-12-03)**, 19:55, only this session's `--all -j4` running (4 GemRB), workers stopped: `nvidia-smi --query-gpu=utilization.gpu,utilization.memory --format=csv,noheader -lms 500` gave GPU 7-37% (median ~22%), memory 2-5%; P0, 2347 MHz, 54 W. `nvidia-smi pmon -s u` showed each gemrb.exe at 0-7% SM, the rest (Firefox, Steam, Discord, PowerToys, terminal) at 0-2%: nothing outside the project stood out at that moment. So **~5-6% of an RTX 5070 Ti per GemRB instance**, for a 2D game at 1280x720 on a desktop nobody sees. At ~16 instances (4 workers x `-j4`) that adds up to the 100% seen in Task Manager: the GPU saturates linearly with the GemRB count. Strong lead for "our process uses GPU it does not need" (uncapped frame rate on hidden desktops is the first suspect).

## Hypotheses to test
- **Launch/teardown churn**: with 8 scenarios at once a GemRB starts or exits every few seconds; context creation, first-area texture upload or shutdown bursts, by processes gone before they are sampled. Matches the spike rhythm.
- **Context switching** between ~10 GPU contexts on separate hidden desktops: busy time with no owning process.
- **DWM / hidden desktop composition** or the PrintWindow screenshot path (`shot` steps) doing GPU work charged to System/DWM.
- **Unneeded rendering**: GemRB drawing uncapped frames, or at full resolution, on a desktop nobody sees (check its frame rate and any FPS cap / vsync behaviour on the private desktop).
- **Something outside the project** (browser, overlays, drivers, other apps) that happens to coincide.

## Approach
1. Measure with `nvidia-smi` first (`--query-gpu=utilization.gpu,... -lms 500` for the total, `pmon -s u` per process; GPUView / PresentMon only if those cannot attribute it). On a quiet machine (no workers), record the GPU total over time while: (a) nothing runs, (b) one GemRB idles in a scenario, (c) 8 GemRB start one at a time with a few seconds between, (d) `harness.py --all -j4`.
2. Line the spikes up with GemRB start/exit times and `shot` steps.
3. If ours: try the cheapest fixes and measure suite wall time and spike rate before and after, e.g. stagger launches in `run_all`, cap the harness frame rate, a smaller harness resolution, a different SDL renderer/driver for hidden runs, fewer screenshots.
4. Record the findings in a reference concept (what the GPU % in Task Manager means here, how to measure it) and file follow-ups.

## Done when
The source of the 100% spikes is named with a recording that shows it. If it is our process, a measured change reduces it (spike rate or suite wall time) without new scenario failures; if it is not ours, the culprit is written down for the user.

## Outcome (2026-12-04)
**It is ours: every hidden GemRB renders at the monitor's 144 Hz.** GemRB's default `CapFPS=0` requests VSync,
and VSync on a hidden desktop still paces to the NVIDIA display's refresh rate (144 Hz). Details, numbers and
how to measure: [GPU use of harness runs](/reference/gpu-usage.md).
- One idle GemRB, own 3D `Running Time` + CPU time over 10 s: default 1.2% 3D / 19.8% of a core; `CapFPS=-1`
  10.5% / 89.4%; `CapFPS=30` 0.5% / 4.8%. No launch burst (1-2% per second from the first second).
- Under today's load (8-9 GemRB at the machine-wide slot cap, plus this worktree's `--all -j4`), the busiest
  engine peaked at 27% 3D (mean 12%), every other engine below 5%, across 60 samples: **no 100% spikes now**.
  The 2026-12-03 spikes came with ~16 GemRB at once (before [harness-instance-cap](/tasks/harness-instance-cap.md)
  set the cap to 8). nvidia-smi `utilization.gpu` reads about twice the per-process counter sum (18% vs 10%), so
  part of the "rows add to 14%, total 100%" gap is how the totals are counted. I could not reproduce 16
  instances without taking other workers' slots, so the user's Task Manager recheck is a follow-up.
- **Fix**: `harness.HIDDEN_FPS` (default 30, `DS_HARNESS_FPS`, 0 = VSync) writes `CapFPS` into every hidden
  run's cfg; `--foreground` / `--keep-open` / manual runs keep VSync; a scenario's own cfg `CapFPS` wins. That
  cuts each hidden GemRB to ~1/4 of its CPU and ~1/2 of its GPU.
- Suites with the cap: DS1 `--all -j4` 131/131 passed (1449 s, under other workers' load); DS2 `--all --ds2 -j4` 14/17,
  the same three as the DS2 baseline (`ds2_allegiance` crash, `ds2_death_give`, `ds2_journal_end`, see
  [ds2-allegiance-full-build](/tasks/ds2-allegiance-full-build.md)); with `DS_HARNESS_FPS=0` (VSync)
  `ds2_allegiance` and `ds2_death_give` fail the same way, so the cap does not cause them.
  An uncapped DS1 `--all -j4` just before passed 108/108 before its 30 min background limit cut it off; wall
  times are not comparable (machine load changed between runs).
- Follow-ups: [gpu-spikes-recheck](/tasks/gpu-spikes-recheck.md) (user looks at Task Manager under full worker
  load), [harness-slots-recalibrate-fps](/tasks/harness-slots-recalibrate-fps.md) (the cap was calibrated at
  144 fps per instance; more slots may fit now).
