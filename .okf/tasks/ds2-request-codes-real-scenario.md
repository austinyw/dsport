---
type: task
title: 'DS2 REQUEST codes scenario: test translated DS2 scripts instead of raw do actions'
description: 'tests/scenarios/ds2_request_codes.json runs raw IE do actions and checks a self-set global instead of exercising translated DS2 REQUEST 37/38/44/49 scripts.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tests/scenarios/ds2_request_codes.json]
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
