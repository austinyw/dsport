---
type: task
title: 'New scenarios must fail on the build without the change'
description: 'Only about 4% of done runs showed their new scenario failing without the fix; let the harness prove it against main and the finish gate require it.'
status: draft
task_state: in-progress
priority: 2
size: M
depends_on: [/tasks/finish-suite-gate.md]
touches: [tools/harness.py, tools/receipt.py]
tags: [testing, workflow, audit]
verify_none: workflow tooling; proven by `tools/receipt.py --selftest` (7 new cases) and a real `harness.py --prove` run
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# New scenarios must fail on the build without the change

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Approach
- `harness.py --prove <scenario>`: run the scenario from the worktree against main's built game (`paths.MAIN`'s `build/`, which is the state before the change) and require FAIL; then against the worktree's build and require PASS. Write both into the receipt.
- A scenario for behaviour that already worked (pure coverage) is marked `"covers_existing": "<reason>"` and skips the first half.
- `finish` ([finish-suite-gate](/tasks/finish-suite-gate.md)) requires a prove entry for every scenario file the branch adds. Harness/GUIScript-only changes run main's game with the worktree's scripts synced, so document that limit.

## Done when
A branch that adds a scenario which already passes on main's game is refused by `finish` unless it is marked `covers_existing`; shown in the gate's self-test.
