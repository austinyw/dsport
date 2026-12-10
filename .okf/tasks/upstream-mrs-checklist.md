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
verify_none: "Docs and kb.py READ FIRST lookup; verified with kb.py --read-first on upstream-gear-palette-shift, drmtxt2-override-remove, and ds2-d2rg44-load-hang"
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
- The carried-token figure needs a few days of worker runs after merge (cannot be measured pre-merge): tracked in [upstream-mrs-checklist-measure](/tasks/upstream-mrs-checklist-measure.md) (kept `proposed` so workers don't claim it before ~10 post-merge upstream sessions run).
- **Carried figure (agent, 2026-12-10, from [upstream-mrs-checklist-measure](/tasks/upstream-mrs-checklist-measure.md)):** `token_report.session()` over `work/worker-logs/*.jsonl`, calls whose command or path names the page (Grep/Glob excluded), split at the merge (2026-12-06 07:40; log mtime):
  - Before (2026-12-04 to merge, 371 logs, 64 claimed an `upstream*` task): `gemrb-upstream-mrs.md` 68 calls in 47 sessions (42 upstream), **7.40 M tokens carried**, ~0.12 M per upstream session.
  - After (merge to 2026-12-10, 326 logs, 16 upstream): `gemrb-upstream-mrs.md` 9 calls in 7 sessions (5 upstream), **0.42 M**; `gemrb-upstream-checklist.md` 8 calls in 8 sessions (7 upstream), 0.66 M. Both pages 1.08 M, ~0.07 M per upstream session (-42 %); the long page alone ~0.03 M per upstream session (-77 %).
  - Long-page sections still read after the merge: "Everything verified for real" with its "Driving a GemRB build on a stock EE install" paragraph (upstream-equip-item-clears-shield, upstream-hotkey-unregister-all), checklist items 2-3 (full clang-format command; upstream-globaltimer-tests), the two-task rule (line 100, once), and two whole-page `kb.py --section` reads (upstream-dim-spoken-dialog-choices, upstream-win32-opendir-long-path-leak). Moved into the checklist: the full clang-format command line and a pointer to `tools/gemrb_nto_bgee_test.py` as the stock-EE template.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: The task's "Done when" requires that "this note gets the new carried figure", but the author marked the task `done` without that figure and moved the measurement into a new task, `upstream-mrs-checklist-measure`, which is part of this task's own "Done when" rather than new scope. Either keep `upstream-mrs-checklist` open (for example blocked or waiting) until a `tools/token_report.py --since <merge date>` figure is in its Outcome, or have the user agree to change the "Done when" so the measurement officially becomes a separate task. The checklist page, the pointer from `gemrb-upstream-mrs.md`, the index entry and the `UPSTREAM_CHECKLIST` change in `kb.read_first` are fine as they are.

- check-done-when: fail - Two of three are met: the checklist exists (57 lines including frontmatter, about 41 must lines), and `kb.py --read-first` lists `.okf/reference/gemrb-upstream-checklist.md` first for `upstream-gear-palette-shift` and `drmtxt2-override-remove` but not for `ds2-d2rg44-load-hang`; the third line, "this note gets the new carried figure", is not met, because the Outcome has no post-merge figure and defers it to `upstream-mrs-checklist-measure`.
- check-scenarios: n/a - `git diff main...HEAD -- tests/` is empty (0 lines); this is a docs and `kb.py` change with no scenarios.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: n/a - This is a process and docs task, not a translator task (no `tools/ds1_*` or `tools/ds2_*` files are touched).
- check-followups: fail - The filed `.okf/tasks/upstream-mrs-checklist-measure.md` has "Done when: The parent task has the before/after figure", which is this task's own third "Done when" line, not new scope.
