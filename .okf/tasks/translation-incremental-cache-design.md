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
- Filed as proposed: [dialog-job-recording-gaps](/tasks/dialog-job-recording-gaps.md), [stamp-requests-toml](/tasks/stamp-requests-toml.md).
- The implementation stays in the existing [translation-dialog-cache](/tasks/translation-dialog-cache.md), which now links the design, waits for dialog-job-recording-gaps and has a "Done when". [build-incremental-equivalence](/tasks/build-incremental-equivalence.md) now waits for it: before that there is no incremental build to compare.

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: The board would hold two tasks for the same dialog cache. The older one, `translation-dialog-cache`, is Ready with empty `depends_on` and no link to the design, so a worker could claim it now and build the cache without the design's rules or the recording-gap fixes that must land first. Keep one task: either move the content of `translation-result-cache.md` (design link, `depends_on: dialog-job-recording-gaps`, touches, Done when) into `translation-dialog-cache.md` and delete the new file, or close `translation-dialog-cache` as superseded by the new one. Then update the links in this task's Result and regenerate `.okf/tasks/index.md`. The design document itself needs no change.

- check-done-when: pass - the task has no "Done when" list, but the document covers keys, invalidation and equivalence. My own full DS1 Stage A probe (4 workers) matched its evidence: 1,457 jobs, 0 history-dependent, 280 dependent on shared state, 21 failed validations, 558 s of job time with 84% in the 10 slowest. The 30-file closure and the 111 fully hitting commits (of 304; the doc says 305) also matched.
- check-scenarios: n/a - the branch changes only `.okf/` files, with no scenario added or changed.
- check-loosened: pass - `git diff main...HEAD --stat -- tests tools` is empty, so no expect, wait or timeout was touched.
- check-todo-delta: n/a - this is a design document, with no translator or script patch change.
- check-followups: fail - `translation-result-cache.md` (P2, L, proposed) repeats the scope of `translation-dialog-cache.md` ("Cache individual dialog translations with dependency and side-effect tracking", P2, L, touches `tools/translate/driver.py`), which is open on main and listed as Ready; no other file on the branch except the index mentions the older task. The other two follow-ups, `dialog-job-recording-gaps` and `stamp-requests-toml`, are new scope.
