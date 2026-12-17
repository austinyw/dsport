---
type: task
title: 'Flag removed expectations and increased timeouts in changed scenarios for verifier review.'
description: 'Flag removed expectations and increased timeouts in changed scenarios for verifier review.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/receipt.py, tools/workers.py]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Flag removed expectations and increased timeouts in changed scenarios for verifier review.

## Result

`receipt.loosened` compares each edited, renamed or deleted scenario with its version at the fork point. `workers.py` puts the lines in the verifier's prompt, whose `loosened` check must judge each one; `tools/receipt.py --loosened [REV]` prints them. What is listed and what is not seen: "Loosened list" in [Task workflow](/project/task-workflow.md), Unattended workers.

- `receipt.py --selftest` and `workers.py --selftest` pass, with new cases for each kind of line, for edits that must give none, and for the prompt (empty, over 60 lines, not computed).
- Run over the last 487 merges that touched `tests/scenarios/`: 232 edited, renamed or deleted a scenario, 102 of them get lines, 249 in all, and every scenario could be compared. Known loosenings are found: the `until` raised from 6000 to 45000 ms (arena-stage2-until-flaky), the dropped "Damage" check (arena-opening-celgor-swing-flaky), the dropped `until DSBOUT=2` (creature-spell-pick-flaky-j4).
- Not run: a live verifier session with the new prompt (this task's own verifier starts from main's `workers.py`).

Process note: a mistyped shell command (`cat > "$TMPDIR/x"`) emptied `C:\Users\austi\AppData\Local\Temp\x`, a file created on 2026-11-24 that was not this task's. Its content is unknown and was not recovered; the empty file was left in place.
