---
type: task
title: 'Worker log labels by outcome'
description: 'summary.log labels each worker session DONE / NEEDS-USER / FAILED / NO-TASK / NO-SUMMARY / ERROR instead of ok/ERROR.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/worker-supervisor.md]
touches: [tools/workers.py, .okf/project/task-workflow.md, .okf/tasks/main-rebuild-race.md]
tags: [workflow, sessions, automation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T15:00:00Z
---

# Worker log labels by outcome

## Goal
A `workers.py --task main-rebuild-race` run claimed nothing (its `touches` overlapped held tasks) yet `summary.log` said `ok`. Label each line by what the session did.

Result (2026-12-01): labels `DONE`, `NEEDS-USER`, `FAILED`, `NO-TASK`, `NO-SUMMARY`, `ERROR`, from the session's `slug/outcome/why/filed` lines; a no-task answer now carries a `why:` line. Checked against the three earlier logs (done, needs-user, no-task). [main-rebuild-race](/tasks/main-rebuild-race.md) now lists `tools/translate/bafbuild.py` in `touches`, where its fix most likely is.
