---
type: task
title: 'Library runner: move creature_equipment to "runner": "lib"'
description: 'Its D1RG04 StartDialogOverride no longer crashes the runner (SetCursorFeedback no-op from library-runner-death-crash) and it passed once (15 ticks); prove it 3/3 and against a broken expect, then mark it "runner": "lib".'
status: draft
task_state: done
verify: [creature_equipment]
parent: library-runner-death-crash
priority: 4
size: S
depends_on: [/tasks/library-runner-death-crash.md]
touches: [tests/scenarios/creature_equipment.json, .okf/testing/gemrb-library-mode.md]
tags: [harness, testing, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Library runner: creature_equipment

## Context
- `creature_equipment` was the runner's known dialog crash (a D1RG04 guard's `StartDialogOverride` → `BeginDialog` → `SetCutSceneMode` → null `WindowManager`). [library-runner-death-crash](/tasks/library-runner-death-crash.md) made `WindowManager::SetCursorFeedback` a no-op in the runner; one run then gave `PASS creature_equipment: setup 0.36s run 0.04s ticks 15` (2026-12-10).
- Justification: one more scenario off the slow windowed harness (about 10 s of suite time), and the survey table in `.okf/testing/gemrb-library-mode.md` still lists it as the dialog crash.

## Approach
- `tools/lib_ticks.py run creature_equipment` 3 times, then a copy with one expect inverted (must FAIL). Check the scenario's checks still mean the same thing when the dialog freezes scripts at tick ~9 (the windowed run has the same dialog).
- Add `"runner": "lib"`, update the survey/move lists in the concept page.

## Done when
`creature_equipment` passes on the runner 3/3, fails with an expect broken, and is marked `"runner": "lib"`.

## Result
Done 2026-12-10: `lib_ticks.py run creature_equipment` PASS 3/3 (15 ticks, setup 0.26-0.47 s); a copy with the long-sword wield and AC 8 expects inverted FAILs on both; `harness.py creature_equipment` passes through the runner. Marked `"runner": "lib"`; the concept page's move list and survey table updated. The checks read items and stats set up at load, so the guard's dialog freezing scripts does not change what they test.
