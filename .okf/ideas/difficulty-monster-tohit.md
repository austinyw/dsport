---
type: idea
title: 'Difficulty raises monster to-hit'
description: 'User note (2026-11-26): on harder difficulty settings monsters should hit more often. Open; research first: [difficulty-tohit-options](/tasks/difficulty-tohit-options.md).'
status: draft
idea_state: open
tasks: [/tasks/monster-proficiency-levels.md, /tasks/difficulty-tohit-options.md]
tags: [rules, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T21:00:00Z
---

# Difficulty raises monster to-hit

User note while deciding [Monster proficiency by class and level](/tasks/monster-proficiency-levels.md): at normal difficulty monsters hit exactly as often as in DS1 (THAC0 offset by their star bonus); harder difficulties should make them more likely to hit.

## Findings so far
- GemRB's native difficulty mods (`gamedata->GetDifficultyMod`, difflvls.2da: damage, luck, saves) apply party luck, damage and save changes; none directly raises enemies' to-hit. Party luck is added to the party's rolls, not the enemies'.
- Options to weigh: a difflvls.2da luck/damage setup (native, check how luck enters attack rolls), or a difficulty-gated to-hit effect on monsters from a script (less native).

## Tasks
- [Difficulty and monster to-hit: options](/tasks/difficulty-tohit-options.md) (research; the build task follows the user's choice)
