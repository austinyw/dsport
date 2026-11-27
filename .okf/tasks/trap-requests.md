---
type: task
title: 'Trap requests (REQUEST 7)'
description: 'Translate DS scripted traps (REQUEST 7, items 2030-2040 at a cell): avoided by find/remove traps or Detect Traps, else damage around the cell.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/rgn2area.py]
tags: [translator, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:00:00Z
---

# Trap requests (REQUEST 7)

## Goal
The 61 TRAP TODOs (`REQUEST(7, name(-20xx), x, y)`, 50 uses in the GPL) become working traps.

## Context
- Split off [Remaining REQUEST codes](/tasks/request-codes.md).
- dsun-exe-reference (`ref/yuan-ti/.github/instructions/dsun-exe-reference.md`, REQUEST table, code 7): makes item −who at cell (x, y); the party's find/remove traps check (situation 0), or Detect Traps on the active member unless the item's +0x0F has 0x80, avoids it (the item stays, the request returns 1). Otherwise +0x0F sets it off: bits 0–2 d6s to everyone of allegiance bit 1 and status below 3 within bits 3–4 cells in sight, bits 5–6 the element (poison, fire, slashing, electricity); the item goes. Shipped traps are 4d6 (1d6 for 2034) on their cell.
- Callers often branch on the result (`lnum[..]` cells), so check how many calls have static cells.

## Approach
Prefer the native IE trap: an ARE trap region (or trapped object) with detection/removal difficulty and a script that deals the damage (`Damage`/`ReallyForceSpell` with a generated SPL by element). The skill mapping should agree with [Skill checks](/tasks/skill-checks.md).

## Done when
TRAP TODOs are mapped or explained; a scenario shows a trap going off (HP drop) and one avoided.

## Depends on
- Nothing: this task can start now (coordinate the skill mapping with skill-checks).
