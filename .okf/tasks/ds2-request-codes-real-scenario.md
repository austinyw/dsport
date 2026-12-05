---
type: task
title: 'DS2 REQUEST codes scenario: test translated DS2 scripts instead of raw do actions'
description: 'tests/scenarios/ds2_request_codes.json runs raw IE do actions and checks a self-set global instead of exercising translated DS2 REQUEST 37/38/44/49 scripts.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [tests/scenarios/ds2_request_codes.json]
verify: [ds2_request_codes]
tags: [testing, ds2, translation, audit]
generated:
  by: antigravity/gemini
  at: 2026-12-03T23:01:00Z
---

# DS2 REQUEST codes scenario: test translated DS2 scripts instead of raw do actions

## Goal
Make `tests/scenarios/ds2_request_codes.json` (`2cd0cf8`) actually exercise translated DS2 REQUEST 37/38/44/49 handlers and assert their observable effects.

Result (2026-12-05): the scenario now starts in D2RG33, waits for its translated init (FADE pair, DS_AREA = 1051) and walks Player1 onto Move9, whose translated handler D2RG3304 plays SPCH77 and turns DS168 (created and made NEUTRAL as setup; its CRE is ALLY) to ALLY and sets AL172 = 4. Passes 13/13. VIEW_CELL and facing have no readable effect yet: [ds2-view-facing-probe](/tasks/ds2-view-facing-probe.md).

## Context
- Filed from [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).
- Currently `tests/scenarios/ds2_request_codes.json` runs raw IE actions via `do` (`PlaySoundNotRanged("SPCH87")`, `FadeToColor`, `FadeFromColor`, `Face(0)`, `MoveViewPoint([696.360],0)`), never triggers a single translated DS2 script or dialog, moves the viewport to the start coordinates `[696, 360]` where the camera already is, never verifies that `Face` changed orientation or that `ds_facing_ie` mapped DS facing correctly, and only asserts `Global("DSTREQ","GLOBAL",1)` which the scenario itself sets.

## Approach
- Trigger at least one real translated DS2 script/dialog that emits REQUEST 44 (`SPEECH`), REQUEST 49 (`SET_FIELD` facing/allegiance), and/or REQUEST 37/38 (`FADE`/`VIEW_CELL`), and assert the resulting state (played sound, actor orientation/EA, moved viewport) rather than raw `do` actions.

## Done when
- `ds2_request_codes` triggers real translated DS2 REQUEST code output and verifies its observable game effects.

## Depends on
- None

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: ds2-request-codes-real-scenario: ds2: accepted failures (they fail in main's baseline too): ds2_death_give, ds2_journal_end ds2-request-codes-real-scenario: merge refused (nothing merged), the suite gate (finish-suite-gate): task ds2-request-codes-real-scenario has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `tools/harness.py ds2_request_codes --ds2` at HEAD 8fd4ee4 and got `scenario ds2_request_codes: PASS  expects 13/13`: D2RG33's translated init reached DS_AREA = 1051, and D2RG3304 (merged BAF: `PlaySoundNotRanged("SPCH77")`, `ChangeEnemyAlly("DS168",4)`, `SetGlobal("AL172","GLOBAL",4)`) set GF394, played spch77, turned DS168 to ALLY and set AL172 = 4.
- check-scenarios: pass - The checked effects come from the translated Move9 handler firing on `Entered(Player1)` after Player1 walks there with `MoveToPoint` (a player-style move); the only raw `do` actions are setup (creating DS168 and making it NEUTRAL), and every expect reads a value the translated scripts set, not one the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows the old raw-action steps and the self-set DSTREQ expect replaced, and the timeout raised from 90 to 120 s for the walk; the task file explains why, and its follow-up ds2-view-facing-probe now holds the dropped VIEW_CELL/Face coverage.
- check-todo-delta: n/a - The branch changes only a scenario and .okf docs, with no tools/ds1_*/ds2_* translator change and no script patch.
- check-followups: pass - The new .okf/tasks/ds2-view-facing-probe.md covers VIEW_CELL and Face observation, which the task's Approach listed only as "and/or" options and its Done when line does not require.
