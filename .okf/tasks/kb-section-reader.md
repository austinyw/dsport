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
The option exists with a selftest and READ FIRST shows it. (The token measurement moved to [kb-section-usage-check](/tasks/kb-section-usage-check.md), user 2026-12-07.)

## Result (2026-12-07)
Done: `kb.py --section` and its READ FIRST lines are on main (`319e5656`); the verifier's other checks passed. The user agreed to move the `.md` share measurement to kb-section-usage-check (open).

## Open questions (agent, 2026-12-06, needs-user)

Verifier fail 1 is only about the third "Done when" clause (a later token review shows the `.md` share falling). Nothing can measure it before this branch merges: workers claim tasks from `main`, so no run uses `kb.py --section` or sees the new READ FIRST lines until the merge. If this task stayed open until that is measured, it would never close. The `--section` option, the selftest and the READ FIRST lines already pass the verifier's checks.

**Question for the user:** may the measurement clause move to [kb-section-usage-check](/tasks/kb-section-usage-check.md) (already filed `proposed`, `wait_runs: 30` after the merge), so that this task's "Done when" becomes "the option exists with a selftest and READ FIRST shows it"? If yes: edit "Done when", then merge (`session.py finish kb-section-reader`) or set `task_state: open` for a verifier, and promote kb-section-usage-check. If no: say how the share should be measured before the merge.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: The `--section` option, its selftest and the READ FIRST `(read: tools/kb.py --section ...)` commands all work: `task-workflow.md:40` prints lines 40-50, and `scenario-format.md:40` stops with `more: ...:120 (64 more lines in this section)`. But the "Done when" also asks for a later token review showing the `.md` share falling. That is not met, and the author moved it into the follow-up task `kb-section-usage-check`, which that task's own text says comes from this task's "Done when". The author must do one of two things: keep this task open, not done, until the token measurement is in its result; or change this task's "Done when" so the measurement belongs to `kb-section-usage-check`, giving a reason the user accepts, and stop marking it done while that clause is still unmet.

- check-done-when: fail - `kb.py --selftest` printed `selftest ok` and `kb.py --read-first` lines end in `(read: tools/kb.py --section ...:N)`, but the third clause ("a later token review shows the `.md` share falling") has no measurement; the task result itself says it "waits for the next token review".
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` prints nothing, so the branch adds or changes no scenario.
- check-loosened: n/a - `git diff main...HEAD --stat -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: n/a - the branch touches only `tools/kb.py`, `tools/workers.py`, AGENTS.md and `.okf` pages, none of them translator code.
- check-followups: fail - the new `.okf/tasks/kb-section-usage-check.md` says it was opened because kb-section-reader's "Done when" asks for a later token review showing the `.md` share falling, so it holds part of this task's own "Done when", not new scope.
