---
type: task
title: 'Short checklist page for upstream PR tasks'
description: 'gemrb-upstream-mrs.md (23 KB, ~5.8 k tokens) is paged through by most upstream PR sessions; it is the top doc by carried tokens since 2026-12-04. Give upstream tasks a ~1 k token checklist and keep the rationale on demand.'
status: draft
task_state: done
priority: 5
size: S
parent: token-usage-review
depends_on: []
touches: [.okf/reference/gemrb-upstream-mrs.md, .okf/reference/gemrb-upstream-checklist.md, .okf/reference/index.md, tools/kb.py]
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

## Outcome (agent, 2026-12-06)
- New page [GemRB upstream PR checklist](/reference/gemrb-upstream-checklist.md): the musts in 41 short lines (about 1.2 k tokens vs ~5.8 k for the full page), grouped as who does what, branch, commits, style and CI, verify for real, review, texts, after submission; each group names the `gemrb-upstream-mrs.md` section with the why. The full page now opens with a pointer to it ("a new must goes in both").
- Instead of adding `reads:` to the 35 live upstream tasks (none had any) and every future one, `kb.read_first` puts the checklist first for any task tagged `upstream` or named `upstream-*` (`UPSTREAM_CHECKLIST` in `tools/kb.py`). Checked: `kb.py --read-first upstream-gear-palette-shift` and `drmtxt2-override-remove` (tag only) list it first; `ds2-d2rg44-load-hang` does not.
- The carried-token figure needs a few days of worker runs: [upstream-mrs-checklist-measure](/tasks/upstream-mrs-checklist-measure.md).
