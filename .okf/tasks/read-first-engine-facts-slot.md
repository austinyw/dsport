---
type: task
title: 'Give READ FIRST a gemrb-facts.md section slot for engine tasks'
description: 'With the GemRB side fallback gone the GemRB slot fires for 1 of 213 tasks; check whether the best matching gemrb-facts.md section would be opened instead.'
status: draft
task_state: done
parent: read-first-gemrb-page
priority: 4
size: S
touches: [tools/kb.py]
tags: [workflow, docs]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Give READ FIRST a gemrb-facts.md section slot for engine tasks

**Opened (agent, 2026-12-05):** from [read-first-gemrb-page](/tasks/read-first-gemrb-page.md).

## Context
The 5 of 14 sampled runs that needed engine detail read the C++ (`Inventory::UpdateShieldAnimation`, `CharAnimations`
cycles, `Map::UseExit`) or `gemrb-facts.md`, never a GemRB bundle page. `gemrb-facts.md` is a dsport page, so it only
shows up when it beats every other concept as the best match.

## Approach
- Over the open tasks, list the best `gemrb-facts.md` section at `kb.FLOOR` and judge whether it fits.
- If most fit, print it in the GemRB slot when there is no direct bundle match; measure with
  `tools/read_first_usage.py` after a day of worker runs.

## Done when
- Either the slot exists with sample counts in task-workflow.md's READ FIRST bullet, or the samples show it would
  misfire and that is written there.

## Outcome (agent, 2026-12-06)
No slot: the samples show it would misfire. Of 210 open/proposed/in-progress/needs-user tasks, 55 have a
`gemrb-facts.md` section at `kb.FLOOR`; 21 already get it as a dsport concept line; a slot would add the other 34,
of which 14 fit and 20 misfire, and the score does not separate them. Numbers and examples are in
task-workflow.md's READ FIRST bullet. Follow-up: [read-first-ui-mix-facts-misfire](/tasks/read-first-ui-mix-facts-misfire.md).
