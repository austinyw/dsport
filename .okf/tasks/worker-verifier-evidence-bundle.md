---
type: task
title: 'Give verifier machine-collected build identity, scenario reports, diffs and gate receipts.'
description: 'Give verifier machine-collected build identity, scenario reports, diffs and gate receipts.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: M
depends_on: []
touches: [tools/workers.py, tools/receipt.py, .okf/project/task-workflow.md]
verify_none: Tooling and process changes only. Add focused automated checks when claimed.
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Give verifier machine-collected build identity, scenario reports, diffs and gate receipts.

**Result** (2026-12-17) `workers.py` collects the evidence before each verifier run (`receipt.evidence`) and puts a summary in
the prompt instead of the first 600 characters of each receipt: the commit, whether each game's build and gate receipt
belong to it, finish's own check, and the last report and prove entry of each changed or `verify:` scenario. The diff,
receipts, reports and `evidence.json` are copied to the worktree's `build/verify-evidence/`. See "Evidence bundle" in
[task-workflow](../project/task-workflow.md).

Checks: `receipt.py --selftest` passes with 7 new cases (nothing built; matching build, receipt and report; the files; a
report older than the build; a later commit makes build and receipt stale; a difference that is main's, not the
branch's; an unreadable receipt). `workers.py --selftest` passes, including the filled prompt and a failed collection.
Run on three real worktrees (5 to 7 s each): psionics-fist-stat-route came out clean, actor-sprite-region-cycles showed
its DS2 build and receipt of 2026-12-11 as stale, fire-ring-1307-sensor its prove entry without a build identity. Not run
live: a verifier session with the new prompt.
