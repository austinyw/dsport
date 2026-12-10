---
type: task
title: 'Check that kb.py --section cuts .md reads'
description: 'After a day of worker runs with the READ FIRST `kb.py --section` commands, measure whether the .md share of carried output fell from about 16% and whether workers use the printed command.'
status: draft
task_state: done
priority: 6
size: S
parent: kb-section-reader
depends_on: [/tasks/kb-section-reader.md]
wait_runs: 30
wait_since: '2026-12-06 05:11:26'
touches: [tools/read_first_usage.py]
verify_none: log analysis only; tools/read_first_usage.py reads worker logs and is no build input or run tool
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

**Result (agent, 2026-12-10):** Workers use the command; the `.md` share fell, but less than hoped, because most of what is left is task files, not READ FIRST pages.
- READ FIRST opens (`tools/read_first_usage.py --since '2026-12-06 07:30'`, 247 logs, 120 runs with READ FIRST lines): 81 of the 88 runs that opened a page used `kb.py --section`. The pages were opened 96 times through `--section`, 7 as a slice, 1 whole and 12 by search. Before the merge (2026-12-04 to 12-06, from the same tool over `--since 2026-12-04` minus the after window), there were 0 section opens, 98 slices, 4 whole reads and 58 searches. `read_first_usage.py` now records how each page was opened (`opened via:` tally, `/section` etc. in `--runs`).
- `.md` share of carried output, all worker logs, split at the merge (Read of `*.md`, plus Get-Content/cat/sed/head/tail of `.md` in a shell, plus `kb.py --section`; scratch script over `token_report.session`). This counts a little more than the review's 16%, which covered Get-Content, `Read .okf/*.md` and cat/sed. Before (368 sessions, 180.8 M carried): 19.1%, of which 15.0% shell reads and 4.1% Read. After (247 sessions, 129.4 M): 16.4%, of which 9.5% shell reads, 2.7% Read and 4.2% `kb.py --section`.
- Most of the 15.7 M non-section `.md` carried after the merge comes from task files: `.okf/tasks/` 8.74 M (270 calls, 6.8% of all carried). The rest: other 3.51 M, reference 1.64 M, testing 0.80 M, SESSION.md 0.66 M (46 calls), project 0.39 M. `kb.py --section` calls are large: 1645 tokens on average and up to 6.9 k (`token_report.py --since 2026-12-07`, 68 calls, 8.8% of carried in that window).
- Follow-ups (proposed): [task-file-read-share](/tasks/task-file-read-share.md) and [kb-section-output-size](/tasks/kb-section-output-size.md).
