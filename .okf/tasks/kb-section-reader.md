---
type: task
title: 'kb.py prints one doc section'
description: 'Workers read .okf pages whole or by guessing a Select-Object -Skip/-First window around the READ FIRST line; .md reads are the largest kind of carried output since 2026-12-04. Add kb.py --section PATH:LINE that prints exactly that heading section.'
status: draft
task_state: done
priority: 5
size: S
parent: token-usage-review
depends_on: []
touches: [tools/kb.py, tools/workers.py, AGENTS.md, .okf/project/task-workflow.md]
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# kb.py prints one doc section

**Opened (agent, 2026-12-05):** from [token-usage-review](/tasks/token-usage-review.md). Since 2026-12-04 (258 worker sessions, 128.7 M tokens carried), `PowerShell: Get-Content` is the top kind (11.1%), and 9.9 M of its 14.3 M are `.md` files. With `Read: .okf/*.md` (5.9 M, 4.6%) and `cat` / `sed` of docs, reading docs is about 16% of carried output. 5.8 M of the Get-Content total was whole-file reads; the sliced ones guess the window (`-Skip 31 -First 40`, `-First 140`, `sed -n 90,200p`) and overshoot. Large pages: `.okf/testing/scenario-format.md` 36 KB (55 calls in 27 sessions), `task-workflow.md` 31 KB.

## Do
- `tools/kb.py --section PATH[:LINE]` (or `PATH "Heading"`): print the heading section that holds LINE, up to the next heading of the same or higher level, capped at about 80 lines with a `more: --section PATH:N` tail.
- Have `session.py start` print each READ FIRST line with that command, and name it in AGENTS.md's token must next to `pydef.py`. Doc lookups stay exempt from the token economy; this only trims the window.

**Result (agent, 2026-12-06):** `kb.py --section PATH[:LINE] | PATH "Heading" | PATH:L1,L2 [--bullets]` with `--selftest` (10 checks); every READ FIRST line now ends in `(read: tools/kb.py --section ...)` from the owning heading (pitfalls: `--bullets`), so `session.py` needed no change; AGENTS.md and task-workflow name it. Checked: `task-workflow.md:40` gives lines 40-50, `pitfalls.md:23,85 --bullets` gives the two bullets, `scenario-format.md:40` stops at 80 lines with `more: ...:120`. The `.md` share falling waits for the next token review.

## Done when
The option exists with a selftest, READ FIRST shows it, and a later token review shows the `.md` share falling.
