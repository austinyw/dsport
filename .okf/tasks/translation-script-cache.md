---
type: task
title: 'Cache individual script translations with dependency and side-effect tracking.'
description: 'Cache individual script translations with dependency and side-effect tracking.'
status: draft
task_state: rejected
parent: workflow-improvement-plan
priority: 3
size: L
depends_on: [/tasks/translation-dialog-cache.md]
touches: [tools/translate/driver.py, tools/translate/bafbuild.py]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Cache individual script translations with dependency and side-effect tracking.

User decision (2026-12-18) — Skip the script cache.

## Question for the user (2026-12-17)

Should this cache be built, and if so after [translation-dialog-cache](/tasks/translation-dialog-cache.md) is merged? The measurements say it saves little:

- **Ceiling**: script jobs (`InitBuilder`) take 146 s of a serial 803 s DS1 Stage A and 286 s of a serial 4,343 s DS2 Stage A. The `scripts` phase of `build_times.py` looks like half of Stage A, but most of it is the dialogs that scripts start (DS1 about 457 of 607 s, DS2 over 3,100 of 3,460 s), and the dialog cache already covers those.
- **Hit rate**: the script code closure adds 9 files to the dialog closure, `bafbuild.py` among them. Only 61 of 272 main commits that rebuilt Stage A since 2026-12-03 (22%) leave it alone, against 42% for dialogs. Expected saving: about 32 s per DS1 rebuild and 63 s per DS2 rebuild.
- **Cost**: size L. Each job also writes `queue`, `script_dialogs`, `requested`, `dialog_hosts`, `range_mirrors`, `owner` and `_actor_ids`, and reads more state than a dialog job does. All of it needs logging and validation, on top of `dialogcache.py` (unmerged, so this cannot start before it).

Options: (a) reject the task; (b) keep it waiting for translation-dialog-cache and build it then; (c) narrow it to the slowest jobs (the 10 slowest are 71-72% of script time: DS1 region inits 1F, 0A, 23; DS2 handler A562 and region init 3E) instead of a cache.

I recommend (a). The work and the risk of a wrong cached result outweigh about 30-60 s per rebuild. The dialog cache plus [build-times-script-dialog-phase](/tasks/build-times-script-dialog-phase.md), which shows the real split, cover the measurable gain.

## Result (2026-12-17)
- Measured, nothing built: the numbers, what a job reads and writes, and why the `scripts` phase misleads are in [the cache design](/pipeline/translation-cache-design.md), "Scripts: measured, not built". A throwaway probe wrapped `InitBuilder.build` / `build_handler` in a full serial Stage A of each game (main 87bf9133, `DS_JOBS=1`).
- Now waits for translation-dialog-cache (its `dialogcache.Reads`, store and stamp label are what this would build on; that branch is unmerged and needs-user).
- Filed as proposed: [build-times-script-dialog-phase](/tasks/build-times-script-dialog-phase.md).
