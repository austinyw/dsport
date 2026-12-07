---
type: task
title: 'custom_party_chargen uses the real portrait and name controls; drop the test-only chargen entry points'
description: 'DSCharGenScreens.py ships SelectPortrait and SetCharacterName, called only by custom_party_chargen.json, which set the portrait and name without pressing the controls.'
status: draft
task_state: done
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

## Result
**Done (agent, 2026-12-06):** `SelectPortrait` and `SetCharacterName` are gone from `DSCharGenScreens.py`; `custom_party_chargen` now sets all four portraits by pressing the DS1/DS2 filter (11/12) and Next (14) on `WIN_CG_PORTRAIT`, clicks the name field (30) and types the name, presses Done (1) for slot 1, and asserts series, index, field text and the draft (PASS, expects 9/9).
Suite (2026-12-06, on 17d0eddd): `harness.py --all` 152/152 (pickup_pile flaky, passed on rerun); `--all --ds2` 22/25, the three fails are the D2RG44 temple-load timeouts (ds2_journal_end, ds2_death_give, ds2_death_clone_loot; `ds2_death_give` alone fails the same, stopping after `LeaveAreaLUA("D2RG44")`), see pitfalls.md and the open [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md); no DS2 scenario opens chargen.
