---
type: task
title: 'Chargen screens: gender, race, class and alignment'
description: 'Implement the BG2-style Gender/Race (mul male, thri-kreen female), Class/Gladiator kit/Multi-class, and Alignment subscreens.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/chargen-hub.md]
touches: [gemrb/GUIScripts/darksun/DSCharGen.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py, tests/scenarios/chargen_race_class.json]
tags: [chargen, ui]
generated:
  by: antigravity/gemini
  at: 2026-11-28T22:05:00Z
---

# Chargen screens: gender, race, class and alignment

## Goal
Implement the Gender & Race, Class / Kit / Multi-class, and Alignment subscreens plugged into `DSCharGen`'s hub, enforcing all DS1 race/sex/class/alignment rules from the 2DAs.

**Result (2026-11-29):** Implemented `gemrb/GUIScripts/darksun/DSCharGenScreens.py` (Gender & Race, Class / Gladiator kit / Multi-class, and Alignment on `guicg.chu` `WIN_LIST`), registered it in `DSCharGen.py` (preserving chosen alignment in Quick Fill), and added `tests/scenarios/chargen_race_class.json` (screenshots visually verified; `chargen_race_class`, `chargen_hub`, and `chargen_rules` all pass).

## Context
- [DS chargen screens](/tasks/ds-chargen-ui.md)
- [Character rules](/gameplay/character-rules.md)
- [Chargen UI shell, party formation and hub](/tasks/chargen-hub.md)

## Approach
- Gender & Race screen: Male/Female toggle + 8 DS1 races from `races.2da` with descriptions; enforces `SEXES` (Mul male-only, Thri-Kreen female-only).
- Class screen: Single classes (with Gladiator kit selectable for Fighter) and Multi-class combos allowed by the chosen race from `classes.2da` / `kitlist.2da`, with descriptions and ability minimums; humans see single classes only.
- Alignment screen: 9 alignments from `aligns.2da`, filtered by `alignmnt.2da` for the chosen class/combo (e.g. Druid = True Neutral only, Ranger = Good only, Thief = non-LG).
- Changing an earlier step invalidates dependent later steps (BG2 style).

## Done when
Scenario `chargen_race_class` drives the gender/race, class/kit/multi-class, and alignment screens, verifying Mul/Thri-Kreen sex enforcement, race-class restrictions, Gladiator kit selection, and alignment restrictions.

## Depends on
- [Chargen UI shell, party formation and hub](/tasks/chargen-hub.md).
