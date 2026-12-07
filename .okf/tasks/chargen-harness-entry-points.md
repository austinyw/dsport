---
type: task
title: 'custom_party_chargen uses the real portrait and name controls; drop the test-only chargen entry points'
description: 'DSCharGenScreens.py ships SelectPortrait and SetCharacterName, called only by custom_party_chargen.json, which set the portrait and name without pressing the controls.'
status: draft
task_state: proposed
parent: store-harness-helpers
priority: 3
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSCharGenScreens.py, tests/scenarios/custom_party_chargen.json]
verify: [custom_party_chargen]
tags: [testing, chargen, audit]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# custom_party_chargen uses the real portrait and name controls; drop the test-only chargen entry points

**Opened (agent, 2026-12-06):** from [store-harness-helpers](/tasks/store-harness-helpers.md), whose grep for GUIScript functions that only `tests/` calls found two in chargen.

## Context
`gemrb/GUIScripts/darksun/DSCharGenScreens.py` `SelectPortrait(base)` (jumps the portrait index, switching the filter to All) and `SetCharacterName(name)` ("callable from harness": sets TextEdit 30's text). No GUIScript calls either; only `tests/scenarios/custom_party_chargen.json` does. A player instead steps through portraits with the arrow buttons / filter and types the name into the field.

## Approach
Replace the calls with `press` steps on the portrait arrows (or filter) and a `press` on the name TextEdit followed by a `type` step (see `.okf/testing/scenario-format.md`, "press"), then delete both functions.

## Done when
Neither function is left, and `custom_party_chargen` passes with the portrait and name set through the controls.
