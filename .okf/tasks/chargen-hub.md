---
type: task
title: 'Chargen UI shell, party formation and hub'
description: 'Generate guicg.chu/cgwin.png on demo widgets, add Custom party to Start.py and SetupGame.py, and implement the 4-slot party formation and BG2-style chargen hub.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/chargen-tables.md]
touches: [tools/chargenui.py, gemrb/override/guicg.chu, gemrb/override/cgwin.png, gemrb/GUIScripts/darksun/Start.py, gemrb/GUIScripts/darksun/SetupGame.py, gemrb/GUIScripts/darksun/DSCharGen.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/chargen_hub.json]
tags: [chargen, ui]
generated:
  by: antigravity/gemini
  at: 2026-11-28T22:05:00Z
---

# Chargen UI shell, party formation and hub

## Goal
Result (2026-11-29): done. `tools/chargenui.py` generates `gemrb/override/guicg.chu` (5 reusable windows: Party Formation, Character Hub, List Picker, Points Allocator, Portrait/Name Picker) and `cgwin.png` on demo widgets (`BTNHOR`, `BTNPLSMN`, `INVSLOTB`, `SCRLBAR1`, `CAROT`); `Start.py` adds "Custom party" alongside the pregen picker and `SetupGame.py` finalizes `Start.CustomParty` via `DSCharGenRules.FinalizePC`; `DSCharGen.py` implements the 4-slot Party Formation screen and BG2-style Character Hub (with `RegisterStep` hooks for subscreens); `DSHarness.py` gained `menu_steps` for pre-game UI scenarios. Scenario `chargen_hub` passes (8/8 expects, screenshots verified); full suite 65/65 passed.

Build the reusable Dark Sun chargen window pack (`guicg.chu` + `cgwin.png`) and the entry flow: `Start.py` -> Custom party -> 4-slot Party Formation screen -> BG2-style Character Hub -> `SetupGame.py` entering the arena pen with the custom party.

## Context
- [DS chargen screens](/tasks/ds-chargen-ui.md)
- [Chargen tables, psionic SPLs and rules helper](/tasks/chargen-tables.md)
- `tools/storeui.py` and `gemrb/GUIScripts/darksun/DSStore.py` (existing CHU + placeholder background pattern)

## Approach
- `tools/chargenui.py`: writes `gemrb/override/guicg.chu` and `gemrb/override/cgwin.png` (matching `storeui.py`: demo `BTNHOR`, `BTNPLSMN`, `INVSLOTB`, `SCRLBAR1`, `CAROT` BAMs) with reusable windows for Party Formation, Chargen Hub, scrollable List Picker, Points Allocator, and Portrait/Name picker.
- `Start.py`: keep pregen party picker intact ("Next party" / "Begin") and add a "Custom party" button opening `DSCharGen`.
- `DSCharGen.py`: 4-slot Party Formation screen (Create / Edit / Clear per slot, Back, Begin when >= 1 slot filled) and BG2-style Character Hub (portrait preview, summary TextArea, step buttons, Accept / Start Over / Back).
- `SetupGame.py`: if `Start.CustomParty` is set, instantiate those drafts via `DSCharGenRules.FinalizePC` instead of a pregen party.

## Done when
Scenario `chargen_hub` opens the custom party formation and chargen hub windows, creates a quick default custom party, enters `D1RG2A` via `SetupGame`, and captures screenshots of both screens.

## Depends on
- [Chargen tables, psionic SPLs and rules helper](/tasks/chargen-tables.md).
