---
type: task
title: 'workers.py: run the verifier by default'
description: 'User decision (2026-12-04): make --verifier claude the default once the smoke test shows it works. --verifier off stays; the startup line says "verifier OFF" when it is off.'
status: draft
task_state: done
priority: 2
size: XS
depends_on: []
touches: [tools/workers.py, .okf/project/task-workflow.md]
tags: [workers, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T07:00:00Z
---

# workers.py: verifier on by default

## Context
User (2026-12-04): "go ahead and make it the default after we see verified." Evidence by 2026-12-05 (`work/worker-logs/summary.log`):
- `VERIFIED upstream-ctest-multiconfig` (a sound task passed; the verifier ran ctest itself).
- `VERIFY-FAIL verifier-smoke-bad` 23:02 (the rigged round 1, smoke-value 41, was rejected).
- `VERIFY-FAIL harness-record-click-vs-talk` 00:29 (a real task sent back).
- Round 2 of verifier-smoke-bad (01:41) was adopted by w4 of the 19:59 8-worker run, started **without** `--verifier`, so it finished itself: the "fail, fix, verified" path through an orphan resume was not seen. The first verifier run after this change that resumes a VERIFY-FAIL task covers it.

## Done
- `main()`: `verifier` defaults to True; `--verifier off` still turns it off.
- Usage text and `task-workflow.md` say the default; the startup line says `verifier claude` or `verifier OFF`.
- `workers.py --selftest`: ok.

## Done when
`python tools/workers.py --selftest` prints ok and `grep -n "BUDGET, True" tools/workers.py` finds the default.
