---
type: task
title: 'Short checklist page for upstream PR tasks'
description: 'gemrb-upstream-mrs.md (23 KB, ~5.8 k tokens) is paged through by most upstream PR sessions; it is the top doc by carried tokens since 2026-12-04. Give upstream tasks a ~1 k token checklist and keep the rationale on demand.'
status: draft
task_state: proposed
priority: 5
size: S
parent: token-usage-review
depends_on: []
touches: [.okf/reference/gemrb-upstream-mrs.md, tools/upstream_check.py]
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Short checklist page for upstream PR tasks

**Opened (agent, 2026-12-05):** from [token-usage-review](/tasks/token-usage-review.md). Since 2026-12-04 (258 worker sessions), reads of `.okf/reference/gemrb-upstream-mrs.md` carried ~6.3 M tokens (44 calls in ~30 sessions, ~5% of all carried tool output), more than any other file. The page is 116 lines of long paragraphs (history, what succeeds or fails, who does what, verified for real, perfect commits). Upstream sessions page through most of it with `Get-Content | Select-Object -Skip N -First 140` or `Select-String '^#|...'`, mostly to find the checklist.

## Do
- Put a short pre-submission checklist (the musts only: commit style, PR text, CI checks, verify for real, `/code-review medium`, who pushes) in its own section or concept, about 40 short lines.
- Point upstream tasks' `reads:` (READ FIRST) at that section as `path:line`; keep the rest as reference read on demand.
- A few days later, check with `tools/token_report.py --since <merge date>`.

## Done when
The checklist exists, upstream tasks point at it, and this note gets the new carried figure.
