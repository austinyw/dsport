---
type: task
title: 'A script that empties Claude Code''s temp folder'
description: 'tools/clean_temp.py deletes every session folder in %TEMP%\claude; the user runs it by hand when no session or worker is active.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/clean_temp.py, .okf/project/task-workflow.md]
verify_none: Maintenance tool only, not used by the build or the game; checked against a fake temp folder (see Result).
tags: [workers, harness-infra]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T09:00:00Z
---

# A script that empties Claude Code's temp folder

**Opened (user, 2026-12-17):** the user asked whether workers clean up their temp folders. No cleanup was found in `workers.py` or `session.py`, and 3,590 session folders dating back to 2026-11-21 were there, one of them 6.3 GB of a live worker's test builds.

**Decided (user, 2026-12-17):** no automatic cleanup in `workers.py`, since workers of several `workers.py` processes may be running. Instead a script in `tools/` that deletes everything, which the user runs only when nothing is active.

## Result
`tools/clean_temp.py [--dry-run] [--force]`. It refuses while a Claude or `workers.py` process runs, or a process whose command line names the folder (the refusal and `--force` were the agent's addition, not the user's request).

Checked 2026-12-17 with `TEMP` pointed at a fake folder: `--dry-run` deleted nothing; a plain run refused, listing the live sessions; `--force` removed a read-only file, a path over 260 characters and a junction, and left the junction's target and the files beside the folder alone. Not yet run on the real folder, as sessions were live.
