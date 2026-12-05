---
type: task
title: 'Creatures with a psionic set use their powers'
description: 'DS1 monsters with a psionic set (+0x46: Psurlons, Screamer Beetle, Blind One, ...) get the set''s DSPS powers and use them in combat, once psionic powers have effects.'
status: draft
task_state: done
priority: 5
size: L
depends_on: [/tasks/creature-spell-ai.md]
touches: [tools/actors.py, gemrb/baf/DSCOMBAT.baf]
tags: [creatures, psionics, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Creatures with a psionic set use their powers

## Goal
Creatures whose record has a psionic set know its powers and use them in combat, picked like DS (the set's 10 bytes are the AI's weighted pick list).

## Context
- The sets and the creatures: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md). The powers are the `DSPS139-172.SPL` stubs from `tools/pregens.py` and have no effects yet ([Port decisions](/decisions/port-decisions.md): psionics stubbed until Phase 4), so this waits for real power effects.
- PSPs: `monsters.json` `psp`.

## Done when
Split when picked up; at least a Psurlon uses a power in a scenario.

Closed (user, 2026-12-05): epic split into real tasks; no "later" tasks remain. Replaced by creature-psionic-use (after the psionics PSP and effect tasks).
