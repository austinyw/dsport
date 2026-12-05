---
type: task
title: 'New scenarios must fail on the build without the change'
description: 'Only about 4% of done runs showed their new scenario failing without the fix; let the harness prove it against main and the finish gate require it.'
status: draft
task_state: done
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

## Outcome
- `harness.py --prove <scenario> [--ds2]` runs the scenario on a mirror of main's built game (`build/prove-base/`, must FAIL), then on this checkout's build (must PASS); both go to `build/prove.json`.
- `receipt.check_proves` (via `receipt.check`, so `session.py finish` enforces it) refuses an added `tests/scenarios/*.json` without a matching prove entry unless the scenario has `"covers_existing": "<reason>"`. `receipt.py --selftest`: 19/19 OK (7 new prove cases).
- Real run: `harness.py --prove esc_menu` printed NOT PROVEN (PASS on both), exit 1, as it should.
- DS1 suite: 131/131 passed (place_effect and talker_look flaky in parallel, passed on rerun).
- Limits (test-driver changes are on both sides) are in `.okf/testing/scenario-format.md`, "Proving a new scenario".
