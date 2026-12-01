---
type: task
title: 'Chargen scenarios press the real buttons'
description: 'All chargen scenarios call DSCharGen/DSCharGenScreens functions directly (STEP_HANDLERS, SelectIndex, DonePressed), so a wrong GUICG.CHU control ID or OnPress binding goes unnoticed; menu_steps have no press step.'
status: draft
task_state: in-progress
priority: 3
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, gemrb/GUIScripts/darksun/Start.py, tools/harness.py, .okf/testing/scenario-format.md, tests/scenarios/chargen_clicks.json]
tags: [testing, harness, chargen, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-30T12:00:00Z
---

# Chargen scenarios press the real buttons

## Goal
At least one end-to-end chargen scenario reaches the game only through button presses on the GUICG windows, so it checks the CHU layout (`tools/chargenui.py`) and the control wiring in `DSCharGen.py` / `DSCharGenScreens.py`.

## Context
Found by [review-gemini-work-claude](/tasks/review-gemini-work-claude.md), for commits e545b95, 644f187, c52f044, 1f56006 and c46a2b6.

- `chargen_hub`, `chargen_race_class`, `chargen_abilities_skills` and `custom_party_chargen` drive chargen from `menu_steps` `py` blocks. They call `Start.OpenCustomParty()`, `DSCharGen.OpenHub(0)`, `DSCharGen.STEP_HANDLERS[...](draft, _SubscreenDone)`, `Sc.SelectIndex(...)`, `Sc.DonePressed()` and `DSCharGen.HubAcceptPressed()` directly. Nothing exercises `GetControl(n).OnPress(...)`, button states (an Accept left disabled would still "work"), window visibility or focus. The screenshots are not asserted.
- `DSHarness._MenuTick` only supports `py`, `shot`, `wait` and `key`.

## Approach
Add a `press` menu step: `{"press": ["WIN_CG_HUB", 10]}` finds the window by alias and calls the control's press handler through GemRB's own event path. It must fail if the control is missing, disabled or invisible. Then convert `custom_party_chargen` (or a new `chargen_clicks`) to presses only. Document the step in [Scenario format](/testing/scenario-format.md).

## Done when
A scenario builds at least one PC and starts the game with `press` steps only, and it fails when a control ID in `DSCharGen.py` is changed.

## Depends on
- None
