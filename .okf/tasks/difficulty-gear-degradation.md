---
type: task
title: 'Difficulty: wood, bone and obsidian weapons and leather armor degrade on Hard and Hideous'
description: 'On Hard and Hideous, non-magical wood/bone/obsidian weapons and leather armor get a small chance to degrade on use, and enough degradation breaks the item.'
status: draft
task_state: proposed
parent: difficulty-settings
priority: 5
size: L
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/items.py, tests/scenarios/]
tags: [rules, combat, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: wood, bone and obsidian weapons and leather armor degrade on Hard and Hideous

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (Hard = slider 3, `Difficulty(4)` in scripts; Hideous = slider 4, `Difficulty(5)`).

## Why
Part of the umbrella's Hard level: Athas's poor materials wear out. Nothing degrades today.

## Do
- Native first ([rules direction](/decisions/ds-vs-gemrb.md)): check GemRB 0.9.5 for item breakage (ITM flags, item charges/depletion, on-hit effects in ITM headers) before scripting.
- Tag the eligible items in `tools/items.py` from the DS item records (material, not magical).
- A degradation counter with a small chance per hit, gated by `Difficulty(4)`/`Difficulty(5)`; the item breaks at the limit. The user sets the chance and limit.

## Done when
Scenario: on Hard an eligible weapon breaks after enough hits; on Balanced it never does; a magical or metal weapon never does.
