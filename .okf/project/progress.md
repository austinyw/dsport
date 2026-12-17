---
type: reference
title: "Project progress"
description: "Tasks done and filed per day (from git) next to untranslated GPL sites per game (work/todo-history.csv): tools/progress.py, its per-day table and the local line-graph page."
status: draft
tags: [workflow, audit, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:00:00Z
---

# Project progress

`tools/progress.py` joins two series, one row per day:
- **Tasks** by `task_state` at each day's last first-parent commit that touched `.okf/tasks` (task files are in git since 2026-11-24), plus today's working tree. Counted with `git ls-tree` + one `git cat-file --batch`, cached per `.okf/tasks` tree hash in `work/progress/cache.json` (first run about 3 s, a rerun about 0.4 s).
- **Untranslated GPL sites** per game: the last `ok` row of `work/todo-history.csv` ([todo metric](/tasks/todo-burndown-metric.md), backfilled by `tools/todo_history.py`) on or before the day. A day with no measurement carries the last value forward ("carried" in the table, a hollow point on the graph). Days with neither a task commit nor a measurement (2026-11-25) have no row.

The page also graphs the unattended workers per day (worker-performance-report, 2026-12-17): median minutes per finished task, first-verdict pass and retry shares, median full Stage A minutes per game, dollars per model. The figures come from `tools/worker_report.py`, which prints them in full (see "Unattended workers" in [Task workflow](/project/task-workflow.md)). They are only on the page, not in the table below. `progress.write()` adds them itself, so a board write refreshes them too; if the worker logs cannot be read it prints `worker_report: <error>` and writes the rest. `tools/progress.py --selftest` checks both through `okf_tasks.write_index`.

## Commands (from dsport/)
- `.venv/Scripts/python.exe tools/progress.py` writes `work/progress/progress-data.js` and, when missing or older than the script, `work/progress/index.html` (both in the main checkout), and prints the last rows.
- `… tools/progress.py --table` prints the full markdown table below (writes only the cache).
- `tools/okf_tasks.py` (every board write) runs the same refresh in the main checkout and adds the **Progress** line to the board's Translation gaps list; in a worktree it only computes the line, so the page always shows main.
- Open `work/progress/index.html` in a browser. It loads the data with `<script src>` (a `file://` page cannot `fetch()` JSON), so after a rerun a browser refresh shows the new point. Plain SVG, no network. Hover a point for the value and commit.

## Reading it
Most tasks are filed by other tasks (audit-2026-12-04: 477 of 581), so "not done" rises on busy days. Tasks done shows work; untranslated sites show what is left. Backfilled rows before 2026-12-04 come from sampled commits ([todo history](/tasks/todo-burndown-metric-historical.md)).

## Table (2026-12-04)

| Date | Tasks | Done | Not done | Needs user | DS1 sites | DS2 sites |
|---|---|---|---|---|---|---|
| 2026-11-23 | - | - | - | - | 3297 | - |
| 2026-11-24 | 49 | 3 | 46 | 0 | 3325 | - |
| 2026-11-26 | 82 | 37 | 45 | 0 | 3508 | - |
| 2026-11-27 | 133 | 76 | 57 | 2 | 2596 | - |
| 2026-11-28 | 167 | 106 | 61 | 6 | 2261 | - |
| 2026-11-29 | 174 | 128 | 46 | 6 | 2234 | - |
| 2026-11-30 | 181 | 129 | 52 | 6 | 2234 (carried) | - |
| 2026-12-01 | 256 | 185 | 71 | 6 | 2050 | - |
| 2026-12-02 | 358 | 270 | 88 | 12 | 1987 | - |
| 2026-12-03 | 576 | 438 | 138 | 19 | 1927 | 4986 |
| 2026-12-04 | 641 | 483 | 158 | 16 | 1910 | 4934 |
