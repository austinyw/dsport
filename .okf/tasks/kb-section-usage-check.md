---
type: task
title: 'Check that kb.py --section cuts .md reads'
description: 'After a day of worker runs with the READ FIRST `kb.py --section` commands, measure whether the .md share of carried output fell from about 16% and whether workers use the printed command.'
status: draft
task_state: proposed
priority: 6
size: S
parent: kb-section-reader
depends_on: [/tasks/kb-section-reader.md]
wait_runs: 30
wait_since: '2026-12-06 05:11:26'
touches: []
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Check that kb.py --section cuts .md reads

**Opened (agent, 2026-12-06):** from [kb-section-reader](/tasks/kb-section-reader.md), whose "Done when" asks for a later token review showing the `.md` share falling.

## Do
- With the tool behind [token-usage-review](/tasks/token-usage-review.md), compare the `.md` share of carried output (Get-Content / Read / cat of `.okf/*.md`; about 16% before, since 2026-12-04) for worker runs after the kb-section-reader merge.
- `tools/read_first_usage.py --since <merge time> --runs`: how many runs opened a READ FIRST page through `kb.py --section` versus a whole-file read.

## Done when
The numbers are in the task result; if workers ignore the command, a follow-up says why (wording, line length, cap).
