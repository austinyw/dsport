---
type: task
title: 'Report the specific conflicting task and overlapping paths.'
description: 'Report the specific conflicting task and overlapping paths.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: S
depends_on: []
touches: [tools/session.py, tools/okf_tasks.py, .okf/project/task-workflow.md]
verify_none: session tooling only, no game change; checked by `session.py --selftest` (the `conflict:` lines).
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Report the specific conflicting task and overlapping paths.

Result (2026-12-17): `session.py start --task` used to list every held task on an overlap; it now names only the
tasks that hold the files, each with the shared paths (`mac-launcher-cocoa-defaults touches files held by:
installer-test-gemrb-ship (tools/install.py)`, on the real claims). "No free ready task" lists the blockers of the
first 10 ready tasks, and the suspended-claim refusal and `session.py status` show the paths too. Where a folder
contains a file, the file is shown. Checks: `session.py --selftest` (4 new `conflict:` lines, all pass).
