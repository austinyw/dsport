---
type: task
title: 'Neutralize Poison does not stop the port''s DS Poison spell'
description: 'The Poison spell (DSSP120) kills by a delayed 1000 damage, which Neutralize Poison (opcode 11) does not remove.'
status: draft
task_state: proposed
parent: temple-services
priority: 4
size: S
touches: [tools/spells.py]
tags: [spells, shops]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Neutralize Poison does not stop the port's DS Poison spell

## Goal
Buying Neutralize Poison from Linara (task temple-services) should save a character hit by DS1's Poison spell, as DS1's "Detoxifies any sort of poison or venom" says.

## Context
- `tools/spells.py` SPELLS 120 (Poison) is a 1000 damage effect with timing 4 (delayed 10 rounds), not a poisoned state; DSSP119 Neutralize Poison is opcode 11 (`fx_cure_poisoned_state`), which removes `STATE_POISONED` and opcode 25 effects only. So a poisoned PC still dies.
- Options: give Poison a poisoned state (opcode 25 + the delayed kill under one source) and have Neutralize Poison also remove the spell (opcode 321 "remove effects by resource" DSSP120), or something DS1's own handling suggests (DS Poisoned condition).

## Done when
A scenario: Poison on a PC, Neutralize Poison bought before the count runs out, the PC lives.
