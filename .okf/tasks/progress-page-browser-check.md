---
type: task
title: 'Check the progress graph page in a browser'
description: 'progress-report was finished unattended: its page script ran only against a stub DOM. Open work/progress/index.html once, check both charts and a refresh after a rerun.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/progress-report.md]
touches: [tools/progress.py]
tags: [workflow, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:10:00Z
---

# Check the progress graph page in a browser

## For the user
1. In `D:\Downloads\gemrb\dsport`: `.venv\Scripts\python.exe tools\progress.py`
2. Open `work\progress\index.html` in a browser. Expect two line charts (DS1/DS2 untranslated sites; tasks done / not done / needs user / total) from 11-23 to today, hover tooltips with value and commit, hollow points for carried days.
3. Run step 1 again after a task commit, press F5: the last point should move without reopening the page.

Write anything that looks wrong under "Answer" and set `task_state: open` so a worker fixes it in `tools/progress.py` (`PAGE`); if all is fine set `done`.

## Answer

## Result (user, 2026-12-04)
The user opened `work/progress/index.html`: "looks like exactly what I wanted". Closed.
