---
type: task
title: 'READ FIRST: stop the UI mix tasks matching unrelated gemrb-facts.md entries'
description: 'ui-journal-window, ui-map-window, ui-hotkeys and ui-portrait-column get a gemrb-facts.md line (CaseSensitive, death screen, reverb) at 0.76-0.90 that has nothing to do with the window.'
status: draft
task_state: done
parent: read-first-engine-facts-slot
priority: 4
size: S
touches: [tools/kb.py]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# READ FIRST: stop the UI mix tasks matching unrelated gemrb-facts.md entries

**Opened (agent, 2026-12-06):** from [read-first-engine-facts-slot](/tasks/read-first-engine-facts-slot.md).

## Context
`kb.search` scores a whole file, then shows its best line. `gemrb-facts.md` is long, so a few common task words
spread over unrelated entries carry 0.76-0.90 of the query weight: `ui-journal-window` and `ui-map-window` ->
`CaseSensitive` cfg key (line 98), `ui-hotkeys` -> whole party dead (58), `ui-portrait-column` -> area reverb (120),
`read-first-engine-facts-slot` -> `GemRB.SaveGame` (81). 16 of the 21 such lines over the open tasks were on point.

## Approach
- Score `gemrb-facts.md` per entry (bullet) rather than per file, like pitfalls.md, and check the 21 again.

## Done when
- The loose lines are gone and the 16 good ones stay (or the sample shows why not), written in task-workflow.md's
  READ FIRST bullet.

**Result (agent, 2026-12-06):** `kb.read_first` now needs a `gemrb-facts.md` bullet with 4 distinct task words at 0.25 of the query weight and points at it: 14 lines -> 8, all 8 on point; 3 loose and 3 marginal fits dropped. Per-bullet scoring alone lost 11 of 13. The UI mix tasks had already lost the line after their `touches` change; their old words are checked in `kb.py --selftest`. Numbers are in task-workflow.md's READ FIRST bullet. Follow-up: [read-first-facts-entry-recheck](/tasks/read-first-facts-entry-recheck.md).
