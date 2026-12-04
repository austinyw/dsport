---
type: task
title: 'Workers park within a minute of work/workers.stop instead of finishing their task'
description: 'A stop request reaches a worker only between tasks; one waiting on a build or suite takes up to an hour to stop. Park it: hook tells the session, workers.py kills its long jobs, session.py park keeps the worktree for an immediate resume.'
status: draft
task_state: in-progress
priority: 3
size: M
depends_on: []
touches: [tools/workers.py, tools/session.py, tools/hooks/claude_guard.py, .okf/project/task-workflow.md]
tags: [workers, harness-infra, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:20:00Z
---

# Workers park within a minute of work/workers.stop

## Goal
After the user creates `work/workers.stop`, every running worker saves its progress and exits within about a minute, and the next `session.py start` resumes the parked work at once.

## Context
- User request (2026-12-03): stopping is either fast (next turn) or very slow (mid build or suite); they do not want to Ctrl+C and want workers to save progress instead.
- Today `workers.py` checks the stop file only between tasks (line ~252), and a session waiting on a background `build_game.py` / `harness.py --all` cannot see anything until that job ends, then still finishes the whole task.
- Orphans are resumed only after `ORPHAN_H` = 2 h idle (`session.py`).

## Approach
1. `workers.py` sets an env var (e.g. `DSPORT_WORKER=1`) for its `claude -p` sessions.
2. `claude_guard.py`: when that env var is set and `work/workers.stop` exists (main checkout), deny `build_game.py`, `harness.py` and other long commands with: "stop requested: rewrite SESSION.md (Next step), commit WIP, ExitWorktree keep, run `session.py park <slug>` in main, then end". Allow git, edits and `session.py`. Keep `--selftest` passing with new cases.
3. `workers.py`: once the stop file appears, kill the `build_game.py` / `harness.py` / `gemrb.exe` descendants of its own `claude.exe` children (not other sessions'), so a session waiting on a background job wakes up and hits the hook. Builds and suites are restartable.
4. `session.py park <slug>`: signed WIP commit on `task/<slug>` if dirty (SESSION.md stays, gitignored), mark the claim parked; `start` (no option) resumes a parked worktree before claiming new work, with no idle wait; `status` shows it as parked. Keep the claim so no other session takes the same files.
5. Worker prompt (workers.py) and `.okf/project/task-workflow.md` "Unattended workers": describe the park path. A WIP commit must not be merged by `finish` without the task being complete (the resuming session continues on the same branch).

## Progress
- 2026-12-04 (user request, interactive session): step 2 done early, straight in main, because the user wanted running workers stopped. `claude_guard.py pre` uses the existing `CLAUDE_HEADLESS_WORKER=1` (no new env var) and, while `work/workers.stop` exists, refuses `harness.py` / `build_game.py` / `build_ds2.py` / `gemrb_build.py` / `mainbuild.py` / blender with a "write SESSION.md, commit WIP, ExitWorktree keep, end; no finish/drop" message (selftest cases added). Step 3 was done by hand (killed workers' suites); `session.py park` (step 4) and the resume path are still open: a parked worker's claim stays held until `start --task <slug>` or the 2 h orphan rule.
- 2026-12-04: [workers-parked-status](/tasks/workers-parked-status.md) added the `parked` outcome (summary.log `PARKED`) and made every `workers.py` wait end within 5 s of the stop file (step 5's prompt part done).
- 2026-12-04 (worker): steps 3-5 done. `workers.py` `launch` runs `kill_jobs_on_stop` beside each session: once the stop file exists it finds the session's descendant `harness.py` / `build_game.py` / `build_ds2.py` / `gemrb_build.py` pythons (by command line, one CIM query) and `gemrb.exe` / `blender.exe` and `taskkill /T`s them every 5 s (not `mainbuild.py`, main's shared rebuilder). `session.py park <slug>` commits the worktree's uncommitted work (signed WIP), marks the claim `parked`; plain `start` resumes parked claims first (oldest), `start --task <slug>` resumes a parked one, `finish` refuses a parked claim, `status` marks it. The guard's stop message now says to run `park`. Checked: a fake `harness.py` grandchild was found and killed and its waiting parent woke (build/parktest/t.py); park/status/finish-refusal/dry-run/resume run on this task's own claim (build/parktest/p.py). Not checked: the full "Done when" run with 3 live workers (costs three sessions; see follow-up [worker-park-live-check](/tasks/worker-park-live-check.md)).

## Done when
With 3 workers running (at least one mid-build, one mid-suite), `New-Item work/workers.stop` leaves no `claude -p` running within ~2 min, each claim shows parked with its SESSION.md, and a fresh `workers.py -n 3` resumes those worktrees first.
