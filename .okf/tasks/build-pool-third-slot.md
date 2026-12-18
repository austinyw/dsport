---
type: task
title: 'Re-measure free commit for a third build pool slot'
description: 'Once every worker runs with OPENBLAS_NUM_THREADS=1, re-measure free commit under normal load and decide whether DS_POOL_SLOTS defaults to 3.'
status: draft
task_state: proposed
priority: 3
size: S
parent: build-worker-memory-shrink
depends_on: [/tasks/build-worker-memory-shrink.md]
touches: [tools/buildslots.py]
tags: [build, memory]
verify_none: Build tooling; proof is the free-commit readings and pool-wait sums (tools/pool_waits.py) before and after.
---

# Re-measure free commit for a third build pool slot

**What**: after [build-worker-memory-shrink](/tasks/build-worker-memory-shrink.md) is merged and the workers run its code, sample `tools/resources.py` during normal multi-worker load. Then set `buildslots.SLOTS` to 3 if three pools get useful widths.

**Why**: Stage A pool-slot waits in that task's runs were 6.8, 18.5 and 28.2 min, and one 30 min timeout made a build run serial. Three full pools need ~47 GB of available commit (16 GB reserve + 24 x 1.3 GB) plus ~4 GB per parent. On main's code, the machine showed 20-23.5 GB free with ~17 GB of OpenBLAS buffers still held by old-code processes, so the answer needs readings taken on the new code.

**Done when**: `pool_waits.py --hours 24` and the `build pool: N workers` lines are compared before and after. The default is raised only if a third pool usually gets 3 or more workers and no GemRB run hits commit exhaustion.
