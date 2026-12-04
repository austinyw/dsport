---
type: reference
title: "GPU use of harness runs"
description: "What the GPU % in Task Manager and nvidia-smi means for our GemRB test runs, how to measure one GemRB's GPU and CPU share, and why hidden runs are capped at 30 fps (harness.HIDDEN_FPS)."
status: draft
tags: [harness, performance, testing, gpu]
resource: tools/harness.py
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:00:00Z
sources:
  - id: task
    resource: /tasks/paranoia-gpu-usage.md
    title: "Task paranoia-gpu-usage"
  - id: cap
    resource: /testing/harness-instance-cap.md
    title: "Harness instance cap"
---

# GPU use of harness runs

## Findings (2026-12-04, paranoia-gpu-usage)
- **The GPU work is ours, and it is small per instance.** Each GemRB the harness runs on a hidden desktop uses
  the NVIDIA RTX 5070 Ti's 3D engine (adapter LUID `..._0x0e97d9ae`); nothing outside the project stood out.
- **Why it uses any**: GemRB's default `CapFPS=0` asks for VSync, and VSync on a hidden desktop still paces
  to the monitor's refresh rate: **144 fps** here (the NVIDIA display's `CurrentRefreshRate`). Nobody sees
  those frames.
- One idle GemRB in `D1RG2A`, 10 s, measured by its own `GPU Engine(pid_N_*engtype_3D)\Running Time` and
  `TotalProcessorTime` (8 other GemRB running at the time):

  | CapFPS | 3D engine busy | CPU (100% = one core) |
  |---|---|---|
  | 0 (default, VSync at 144 Hz) | 1.2% | 19.8% |
  | -1 (no limit) | 10.5% | 89.4% |
  | 30 | 0.5% | 4.8% |

  Launch shows no burst: ~1-2% busy per second from the first second on.
- **No 100% spikes now.** With the machine-wide slot cap at 8 ([harness instance cap](/testing/harness-instance-cap.md),
  added the same day as the observations), 8-9 GemRB plus a `--all -j4` suite gave a 3D engine peak of 27%
  (mean 12%), copy engine peak 4.5%, every other engine below 1% (60 samples). The 100% in Task Manager
  (2026-12-03) came with ~16 GemRB at once (4 workers x `-j4`, no cap yet), plus a main rebuild.
- **Counters vs nvidia-smi**: nvidia-smi `utilization.gpu` (share of time *any* kernel ran) read 18% on
  average against a 10% sum of the per-process 3D `Utilization Percentage` counters, with 8 GemRB. Expect
  nvidia-smi and Task Manager's adapter graph to read about twice the per-process sum, so the "rows add up to
  14% but the total is 100%" gap is partly how the totals are counted, not a hidden process.

## The fix: `HIDDEN_FPS`
`harness.py` writes `CapFPS=30` (GemRB's lowest cap) into the cfg of every hidden run (`background and not
keep_open`). `--foreground`, `--keep-open` and manual runs keep VSync. Override: `DS_HARNESS_FPS=N`
(`0` = VSync); a scenario's own `"cfg": {"CapFPS": ...}` wins. Safe because game time runs on its own 15
ticks/s clock (GemRB bundle `architecture/main-loop.md`; cap handling in `core/Interface.cpp`), GemRB scales edge-scroll speed by the cap, and DSHarness
counts frames where frames matter (`ORDER_KEEP`).

## How to measure
Scripts used (rebuild them from this page when needed; they lived in the task worktree's `build/gpu/`):
- **One GemRB**: start a scenario that idles (`{"steps": [{"wait": 25000}]}`), find its `gemrb.exe` by
  command line (`Get-CimInstance Win32_Process`, `CommandLine -like '*<worktree>*'`: other workers' GemRB
  start at the same time), then take two readings 10 s apart of
  `Get-Counter "\GPU Engine(pid_<pid>_*engtype_3D)\Running Time"` (RawValue, 100 ns units, sum the
  instances) and `(Get-Process -Id <pid>).TotalProcessorTime` (call `.Refresh()` first).
- **Which engine peaks**: sum `\GPU Engine(*)\Utilization Percentage` per `luid ... eng_N_engtype_X` over all
  processes, per sample; Task Manager's headline GPU % is the busiest engine.
- **Adapter total**: `nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits -lms 500`.
- A `run_all` slot may wait for a free machine-wide GemRB slot, so give a probe minutes to find its process.
