---
type: task
title: 'Find out why workers never open the READ FIRST GemRB page'
description: 'In 40 worker runs the GemRB bundle page was listed 10 times and opened 0 times: check whether it was wrong or just skipped.'
status: draft
task_state: done
parent: read-first-usage-check
priority: 3
size: S
touches: [tools/kb.py, tools/workers.py]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T22:00:00Z
---

# Find out why workers never open the READ FIRST GemRB page

**Opened (agent, 2026-12-04):** from [read-first-usage-check](/tasks/read-first-usage-check.md).

**Result (2026-12-05):** the page was wrong, not skipped: the `GemRB side:` fallback named a whole area's overview page that held none of the facts the 14 runs needed; dropped it from `kb.read_first` (cause written next to the READ FIRST bullet in task-workflow.md).

## Samples
`read_first_usage.py --since '2026-12-04 12:30' --runs`: GemRB lines 14, opened before 0 / after 0 / never 14. Per run (page; what it read instead):
- combat-bmp-hit-die-frames, ds2-cbmp-hit-die-frames (x2): ie-file-formats.md; frame cycles live in `CharAnimations::AddTwoFiles5Suffix` / `SetSequence` (C++ read in 1 run), not in file formats.
- sprite3d-armour-clears-shield (x2): ie-file-formats.md; needed `Inventory::UpdateShieldAnimation` (inventory.cpp read; the other run used gemrb-facts.md).
- identify-algernon-scribe: ie-file-formats.md; needed store/identify GUIScript (guiscript.cpp read).
- ds2-ward-door-stairs (x2), ds2-spell-spl (x2), ds1-translator-gaps, progress-report: gamescript.md; suite-fix, translator or report work with no engine lookup.
- upstream-trigger-override-false-alarm, one unnamed run: gamescript.md; the first edited gamescript.cpp itself, the second read map.cpp `UseExit`.
Open tasks (213 open/proposed): GemRB lines 67 before (66 fallback: gamescript.md 51, ie-file-formats.md 9, guiscript.md 4, supported-game-types.md 2), 1 after (a direct match). A GemRB `doc/en` search at `kb.FLOOR` would add 1 task, so it stays out.
## Context
`tools/read_first_usage.py --since '2026-12-04 12:30' --runs`: GemRB page lines 10, opened before or after the first
edit 0. Most came from the `GemRB side:` fallback (e.g. `data/ie-file-formats.md` for combat-bmp-hit-die-frames),
which is broad.

## Approach
- For the 10 runs, judge whether the page fit the task and whether the run read GemRB source instead
  (`tools/doc_usage.py --runs`).
- Then drop the fallback, point it at a section line, or reword the worker prompt line.

## Done when
- The cause is written next to the READ FIRST bullet in task-workflow.md and any change is committed with samples.
