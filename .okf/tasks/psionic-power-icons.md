---
type: task
title: 'Psionics: icon BAMs for the psionic power SPLs'
description: 'The port''s psionic SPLs carry no icon BAM (SetSpellIcon raises "BAM not found"), so the action bar''s abilities chooser shows a slot box with the power''s name instead of an icon.'
status: draft
task_state: done
parent: ui-action-bar
priority: 6
size: S
tags: [ui, psionics, art]
verify: [ui_action_bar]
touches: [tools/pregens.py, gemrb/GUIScripts/darksun/DSActionBar.py, gemrb/override/gemrb.ini, tests/scenarios/ui_action_bar.json]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T04:00:00Z
---

# Psionics: icon BAMs for the psionic power SPLs

**Found in:** [ui-action-bar](/tasks/ui-action-bar.md) (2026-12-10).

## Goal
Each psionic power SPL names an icon BAM built from the original's power art (DS1 ICON / BMP resources, as `DSI<id>.bam` are built in `tools/uimixui.py`), so the abilities chooser and the spellbook show the power's icon.

## Justification
Today `DSActionBar.Abilities` falls back to `DSUIMix.Icon(b, SLOT_BOX)` plus an 8-letter name, which is hard to read and unlike the original or BG2.

## Do
- Find the original's psionic power icons (RESOURCE.GFF) and map them to the power SPLs.
- Build the BAMs in the SPL build step, set the SPL icon fields; drop the fallback when every power has one.
- Scenario: the ui_action_bar chooser shot shows the icon; no "BAM not found" in the log.

## Result (2026-12-11)
- **Mapping, from each DSUN.EXE** (ndisasm): index = SPIN id − 1. DS1 file 0x55AE9 / 0x7204A: `index < 0x8a → +0x5208` (ICON 21000 + index), `index < 0xac → +0xb2e`, so powers 139-172 = ICON 3000-3033. DS2 file 0x7A81F: `index < 0x10d → +0x5208`; DS2's powers are SPIN 236-269 in DS1's order (spell-catalogue-ds2.md), so ICON 21235-21268 (DS2 has no ICON 3000-3033). Each of the 34 icons exists in its game's RESOURCE.GFF (checked).
- `tools/pregens.py`: `psi_icon(sid, game)` names `DSI<ICON>` (the button BAM `uimixui.art` already builds from every ICON) and `set_spl_icon` writes it at SPL 0x3A and each ability's +0x04; `psi_spl` sets it, so `DSPS<id>F` (the fail copy) has it too. A dead `return out` left after `psi_fail_spl` is gone.
- `gemrb/override/gemrb.ini`: `SpellBookIconHack = 0`. At 1 (BG2's ToB setting, in since the baseline) SPLImporter.cpp:127 turned the spellbook icon `DSI3015` into `DSI301c`, so the scenario's first run failed (`[('dsps154', 'DSI301c')]`). A scan of the built DS1 game found no other SPL naming a spellbook icon (only the 68 DSPS/DSPS..F files).
- `DSActionBar.Abilities` keeps the labelled slot box only for an innate with no icon BAM (no psionic power now); a kit ability without an icon still needs it. The chooser now opens left of the portrait column: at the bar's right edge it was under the column, which hid all but the icon's bottom rows (shot `ui_action_bar_abilities`, before and after).
- Verified: `ui_action_bar` PASS on DS1; the chooser shot shows Player1's Enhanced Strength as ICON 3015 (red glyph square, the contact sheet's 3015).
- Scenario `ui_action_bar`: a step asserts every Player1 innate is a `DSPS` SPL whose `SpellbookIcon` is an existing `DSI` BAM and that the chooser made no labelled box; a `no_log` step for a missing `DSI` BAM. Docs: psionics.md "Port effects", **Icons**.
