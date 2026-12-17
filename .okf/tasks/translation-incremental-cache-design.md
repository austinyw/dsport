---
type: task
title: 'Document cache keys, invalidation and equivalence requirements before implementation.'
description: 'Document cache keys, invalidation and equivalence requirements before implementation.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [.okf/pipeline/plaintext-sources-pipeline.md, .okf/pipeline/translation-cache-design.md]
verify_none: design document only, no tool or game file changes; a throwaway probe of a full DS1 Stage A backs its claims (Result)
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Document cache keys, invalidation and equivalence requirements before implementation.

## Result (2026-12-17)
- [Incremental translation cache (design)](/pipeline/translation-cache-design.md) sets the cached unit (one dialog job), the key parts, what is validated at replay instead of hashed, invalidation and storage, and the equivalence cases and gate rule. Nothing is implemented.
- A probe of DS1 Stage A (1,457 jobs, each built three times) backs it: 0 results depended on earlier dialogs in the process, 280 depended on shared `Ctx` state, 21 failed validation. DS2 was not probed.
- Reading the code found reads that the worker log misses and one unstamped input (`requests.toml`).
- Filed as proposed: [dialog-job-recording-gaps](/tasks/dialog-job-recording-gaps.md), [translation-result-cache](/tasks/translation-result-cache.md), [stamp-requests-toml](/tasks/stamp-requests-toml.md). [build-incremental-equivalence](/tasks/build-incremental-equivalence.md) has no incremental build to compare until the second one lands.
