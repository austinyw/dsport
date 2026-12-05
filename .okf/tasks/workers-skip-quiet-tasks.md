---
type: task
title: 'Keep unattended workers off tasks that need a quiet machine'
description: 'A worker claimed harness-slots-recalibrate-fps, a calibration that is only valid with no other GemRB running. Add a tag (for example needs-quiet) that session.py start skips when CLAUDE_WORKER or another worker marker is set, and tag such tasks with it.'
status: draft
task_state: done
parent: harness-slots-recalibrate-fps
priority: 5
size: S
depends_on: []
touches: [tools/session.py, tools/workers.py]
tags: [harness, workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T16:00:00Z
---

# workers-skip-quiet-tasks: keep workers off quiet-machine tasks

## Context
[harness-slots-recalibrate-fps](/tasks/harness-slots-recalibrate-fps.md) measures wall time with N GemRB
slots and needs no other GemRB running. `tools/workers.py` claimed it while other workers ran, so it went
straight to needs-user. Its `claude-only` tag lets any Claude worker take it.

## Approach
Add a tag (for example `needs-quiet`) that `session.py start` skips when it runs under `workers.py`,
and tag the calibration task with it.

Result: `session.py start` takes `--worker` (or `CLAUDE_HEADLESS_WORKER=1`) and then skips `needs-quiet`
tasks when picking or resuming and refuses them on `--task`; `workers.py` passes `--worker` to its dry
run; the calibration task is tagged `needs-quiet`. Dry runs checked: worker refused, interactive `WOULD CLAIM`.

## Done when
A worker never claims a `needs-quiet` task; an interactive session still can.
