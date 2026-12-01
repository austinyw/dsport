---
type: task
title: 'Chargen scenarios press the real buttons'
description: 'All chargen scenarios call DSCharGen/DSCharGenScreens functions directly (STEP_HANDLERS, SelectIndex, DonePressed), so a wrong GUICG.CHU control ID or OnPress binding goes unnoticed; menu_steps have no press step.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSHarness.py, gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py, tools/harness.py, .okf/testing/scenario-format.md, .okf/testing/play-test-harness.md, tests/scenarios/chargen_clicks.json]
tags: [testing, harness, chargen, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-30T12:00:00Z
---

# Chargen scenarios press the real buttons

## Goal
At least one end-to-end chargen scenario reaches the game only through button presses on the GUICG windows, so it checks the CHU layout (`tools/chargenui.py`) and the control wiring in `DSCharGen.py` / `DSCharGenScreens.py`.

**Result (2026-12-01):** new menu steps `press` (F12 window hotkey on the button + driver key, with an F11 sentinel so the step waits until GemRB dispatched it) and `type`; scenario `chargen_clicks` builds a Human Fighter "Kai" with presses only and starts the game. Binding Accept to control 2 instead of 1 in `DSCharGen.py` makes it fail (step 38). It found a real bug: Reroll crashed (`RerollAbilities(rng=None)` got the button as `rng`). The "clicks lost after ~7.5 s" blocker was `MenuTick` re-arming with `SetTimer(..., 1)`, which fires twice: ticks doubled until GemRB stalled; MenuTick now runs on one repeating timer. Not covered: the CHU frames / mouse hit test (a hotkey, not a click): [chargen-press-mouse-click](/tasks/chargen-press-mouse-click.md). Details: [Play-test harness](/testing/play-test-harness.md), [Scenario format](/testing/scenario-format.md).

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
