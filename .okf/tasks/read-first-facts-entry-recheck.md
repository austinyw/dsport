---
type: task
title: 'READ FIRST: re-check the gemrb-facts.md bullet gate against worker runs'
description: 'After about 40 worker runs, check whether the gemrb-facts.md READ FIRST lines (one bullet with 4 task words at 0.25 share) were opened and fit, and whether the dropped 3-word fits (dex-ac-table) matter.'
status: draft
task_state: done
parent: read-first-ui-mix-facts-misfire
priority: 4
size: S
touches: [tools/kb.py]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# READ FIRST: re-check the gemrb-facts.md bullet gate against worker runs

**Opened (agent, 2026-12-06):** from [read-first-ui-mix-facts-misfire](/tasks/read-first-ui-mix-facts-misfire.md).

**Result (2026-12-10):** gate kept. 0 of 36 runs since the merge got a facts line; at 3 words the runs would gain 1 misfire (`harness-start-pos-null-probe`) and the 182 live tasks 1 fit (`ds2-exit-walk-in`); 4 words give 8 lines, all on point. Counts in task-workflow.md.

## Context
`kb.PER_ENTRY` / `ENTRY_WORDS` / `ENTRY_SHARE` cut the `gemrb-facts.md` lines from 14 to 8 over 194 live tasks. All 8
are on point, but the gate also dropped 3 marginal fits whose bullet held only 3 words (`dex-ac-table` -> DEX AC at
0.40). The sample is small, and the thresholds were picked on it.

## Approach
- `tools/read_first_usage.py --since <merge time> --runs`: which runs got a `gemrb-facts.md` line, did they open it
  before the first edit, and did the bullet fit? Did any run without one read the facts file or GemRB source for a
  fact that a 3-word bullet held?

## Done when
- The gate is kept or retuned, with the run counts written in task-workflow.md's READ FIRST bullet.
