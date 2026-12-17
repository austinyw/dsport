---
type: task
title: 'Run builds, proofs and required gates from the supervisor using task metadata.'
description: 'Run builds, proofs and required gates from the supervisor using task metadata.'
status: draft
task_state: done
parent: workflow-improvement-plan
priority: 2
size: L
depends_on: []
touches: [tools/workers.py, tools/session.py, tools/kb.py, AGENTS.md, .okf/project/task-workflow.md, .okf/project/working-rules.md]
verify_none: Tooling and process changes only, checked by workers.py --selftest and session.py --selftest
tags: [workflow, automation]
generated:
  by: codex
  at: 2026-12-17T00:00:00Z
---

Run builds, proofs and required gates from the supervisor using task metadata.

**Result (claude, 2026-12-17)** After a worker's `done`, `workers.gate_work` runs the new `session.py gate <slug> --missing` in the worktree before the verifier: the builds, gates and proofs finish's own check still lacks, read from `verify:` / `verify_none:` and the scenario files. A failure goes under `## Gate` and reopens the task without paying for a verifier; a stop request keeps the work for the next resume. The worker prompt no longer asks for the gate, and the task brief prints `## Gate` and `## Finish` in full. How it works: "Supervisor gate" in [Task workflow](/project/task-workflow.md).

Checked: `workers.py`, `session.py` (15 `gate --missing` cases) and `kb.py` selftests. Real run through `gate_work` on throwaway commits with a copy of `ds2_new_game` as a new scenario (dropped again): built DS2, gated 13/13, proved, and refused it because it also passes on main's game; with `covers_existing` it passed in 1.1 min without a rebuild; run again on the same commit it ran nothing (0.1 min). The first run took 33 min, 30 of them waiting for a build slot. Not run: a whole live `workers.py` loop with a paid worker and verifier session (the selftests replay it).
