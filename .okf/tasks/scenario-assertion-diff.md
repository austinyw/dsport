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
- Verifier fail 1 fixed: `store` is in `EXPECT_KINDS`. Removing the `store` step of merchant_store, store_window or widescreen gives a `removed:` line, and weakening its item to `true` a `changed:` line (all six tried). The selftest now derives the expectation kinds from DSHarness.py's source and fails when they differ from `EXPECT_KINDS`, or when an expectation is emitted outside any known step kind; they match, 12 kinds.
- Not run: a live verifier session with the new prompt (this task's own verifier starts from main's `workers.py`).

Process note: a mistyped shell command (`cat > "$TMPDIR/x"`) emptied `C:\Users\austi\AppData\Local\Temp\x`, a file created on 2026-11-24 that was not this task's. Its content is unknown and was not recovered; the empty file was left in place.

## Verifier

### Verifier fail 1 (2026-12-17)

Reasons: `EXPECT_KINDS` in tools/receipt.py omits the `store` step, which gemrb/GUIScripts/darksun/DSHarness.py:1647 defines as an expectation (it emits an `expect` event: a store is open and stocks the named item). Deleting that step from tests/scenarios/merchant_store.json, store_window.json or widescreen.json, or weakening its item, makes `scenario_loosened` return [], so the verifier is told "(none found)"; the "Loosened list" docs do not name this blind spot either. Add `store` to `EXPECT_KINDS`, add selftest cases for a removed and a changed `store` step, and ideally have the selftest compare `EXPECT_KINDS` with the step kinds for which DSHarness.py emits an expectation, so a new kind cannot be missed silently.

- check-done-when: fail - both selftests and the 487-merge replay pass, but removing the `store` expectation step from merchant_store, store_window or widescreen gives an empty list, so removed expectations are not all flagged.
- check-scenarios: n/a - `git diff main...HEAD --name-status -- tests` is empty, so no scenario is new or changed.
- check-loosened: pass - the branch changes nothing under tests/, and `tools/receipt.py --loosened` prints "(none found)".
- check-todo-delta: n/a - the branch changes only tools/receipt.py, tools/workers.py and .okf docs, with no translator or script patch.
- check-followups: pass - the branch adds no task files; under .okf/tasks/ only its own task file and index.md are modified.
