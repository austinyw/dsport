---
type: task
title: 'Difficulty: gear degradation, build'
description: 'Build the wood/bone/obsidian weapon and leather armour wear and breakage on Hard and Hideous with the design, chance and limit the user picks in difficulty-gear-degradation.'
status: draft
task_state: proposed
parent: difficulty-gear-degradation
priority: 5
size: M
depends_on: [/tasks/difficulty-gear-degradation.md]
touches: [tools/items.py, tests/scenarios/]
tags: [rules, combat, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Difficulty: gear degradation, build

## Why
[difficulty-gear-degradation](/tasks/difficulty-gear-degradation.md) found no native GemRB 0.9.5 route that fits the spec and put the design, the chance, the limit and what a broken item becomes to the user. This is the work once they answer.

## Do
- Read the answers in the parent's "Questions for the user" and its "Findings" (source evidence and the proposed design).
- Tag the eligible items in `tools/items.py` (material, non-magical, per the user's eligibility answer) for DS1 and DS2.
- Build the chosen mechanism (for the proposed one: the opcode 187 on-hit effect with the chance, the `DSWEAR` party script gated by `Difficulty(4)`/`Difficulty(5)`, the broken item or removal and the message), with the chance and limit in one table in the code.

## Done when
Scenario: on Hard an eligible weapon breaks after enough hits; on Balanced it never does; a magical or metal weapon never does; leather armour wears the same way. All scenarios pass.
