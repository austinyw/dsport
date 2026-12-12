---
type: task
title: 'Progress page: tasks chart back to a linear axis, without the needs-user and proposed lines'
description: 'User, 2026-12-12: the tasks chart of work/progress/index.html drops its needs-user and proposed series and goes back from the log axis (2026-12-10) to linear from 0.'
status: draft
task_state: done
verify_none: a page layout change in a dev report, no game input; checked by rendering the page headless from a scratch copy (Result)
priority: 4
size: XS
depends_on: []
touches: [tools/progress.py]
tags: [workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:30:00Z
---

# Progress page: tasks chart linear, three lines

**Opened (user, 2026-12-12):** stop showing the needs-user and proposed lines on the tasks chart and change it back from log to linear.

## Result (2026-12-12, interactive)
- `tools/progress.py` PAGE: the tasks chart plots done, not done and total; the log-axis code is gone, both charts use the linear axis from 0, and the note no longer describes a log axis. The data file and the `--table` output are unchanged (they still carry needs-user).
- Checked by writing the page to the scratchpad (`progress.OUT` patched, 19 days), `node --check` on its script, and a headless Edge screenshot: the tasks chart runs 0-2,000 in steps of 500 with the three series.
