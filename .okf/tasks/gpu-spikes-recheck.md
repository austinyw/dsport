---
type: task
title: 'Recheck the Task Manager GPU spikes with the 8-slot cap and the 30 fps harness cap'
description: 'User check: during a full worker session, does the NVIDIA 3D graph in Task Manager still spike to 100%? paranoia-gpu-usage could not reproduce it with the current caps.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: []
tags: [harness, performance, investigation, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:40:00Z
---

# gpu-spikes-recheck: do the 100% GPU spikes still happen?

## Context
[paranoia-gpu-usage](/tasks/paranoia-gpu-usage.md) found that each hidden GemRB rendered at the monitor's
144 Hz (VSync), and capped hidden runs at 30 fps (`harness.HIDDEN_FPS`). With the machine-wide slot cap of 8
([harness instance cap](/testing/harness-instance-cap.md)) the busiest GPU engine peaked at 27% in 60 samples;
the 100% spikes of 2026-12-03 (~16 GemRB, no cap) did not come back. A worker cannot take 16 slots to
reproduce them without slowing the other workers.

## For the user
During a busy session (4-5 workers, a main rebuild), open Task Manager > Performance > the NVIDIA GPU for a
minute. Note whether the 3D graph still reaches 100% and roughly how often. Write the answer here.
- No spikes: set `task_state: done`.
- Still spiking: set `task_state: open`; the next worker measures with the scripts in
  [GPU use of harness runs](/reference/gpu-usage.md) (engine peaks, per-process share) while the spikes show.

## Result (user, 2026-12-04)
With at least 8 workers running, the NVIDIA 3D graph in Task Manager still spikes to 100% now and then. So the spikes are real under a full worker load with the 8-slot cap and the 30 fps harness cap; they are occasional, not sustained. No change made here: [harness-slots-recalibrate-fps](/tasks/harness-slots-recalibrate-fps.md) (needs a quiet machine) is where the slot cap gets measured again, and it should take this into account before raising `GEMRB_SLOTS`.
