---
type: task
title: 'Require every verifier check before a pass is merged'
description: 'workers.py merges a verifier pass only when all five check lines are answered and none failed.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 1
size: S
depends_on: []
touches: [tools/workers.py, .okf/project/task-workflow.md]
verify_none: Supervisor tooling only, no game path; covered by tools/workers.py --selftest
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

The task was filed with a path in place of its title, description and body. The scope below is read from its
slug, `touches` and the code: `verify()` parsed the five `check-*` lines but merged on `verdict: pass` alone.

## Done when
- A `verdict: pass` with a missing or unreadable check line is not merged and is no strike against the author.
- A `verdict: pass` with a check that says `fail` is recorded as a verifier fail.
- A complete pass still merges, and a `verdict: fail` is still recorded even with check lines missing.
- `tools/workers.py --selftest` covers these cases through `verify()`.

**Result** `workers.require_checks` holds a pass to its checklist: a failed check makes it a fail, an unanswered
one (also `n/a` for done-when) makes it `VERIFY-ERROR`. The verifier prompt states both rules. The selftest runs
ten closing texts through `verify()` with the session, merge and commit steps stubbed; no real verifier ran.
