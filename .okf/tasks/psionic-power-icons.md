---
type: task
title: 'Psionics: icon BAMs for the psionic power SPLs'
description: 'The port''s psionic SPLs carry no icon BAM (SetSpellIcon raises "BAM not found"), so the action bar''s abilities chooser shows a slot box with the power''s name instead of an icon.'
status: draft
task_state: in-progress
parent: ui-action-bar
priority: 6
size: S
tags: [ui, psionics, art]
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
