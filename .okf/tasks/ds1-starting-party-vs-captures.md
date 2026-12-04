---
type: task
title: 'Check the starting party and its spells against the DS1 captures'
description: 'The user captured the original DS1 default party (Gerakis, K''Ratchek, Cermak, Cilla): inventory, VIEW CHARACTER and USE spell lists. Compare the port''s pregen party value by value and fix or file every difference.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tests/scenarios/, tools/rules.py, tools/actors.py]
tags: [ds1, chargen, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# Starting party vs the DS1 captures

**Opened (agent, 2026-12-04):** the user took DOSBox captures of the original DS1 party ([DS1 screen captures](/reference/ds1-captures.md), `ref/captures/ds1-gog-2026-12-04/`).

## Do
- Read the values off captures 009-016 (STR/DEX/CON/INT/WIS/CHR, race, sex, alignment, classes and levels, EXP and next, HP, PSI, AC, weapon and damage dice) and 017-019 (Cilla's level-1 mage and cleric spells, K'Ratchek's psionic powers). Write them into a scenario as expects (one table per PC), not into the task: the scenario is the record.
- Run it on the port's new game with the default party; fix differences in our data (`parties` / pregen sources, `rules.py`) or file a task for each that needs work.
- Captures 020/021 show the DS1 options panel (sound, music, GAME DIFFICULTY): link them from [options-menu-display](/tasks/options-menu-display.md) as the layout to follow.

## Done when
A scenario checks every captured value for the four PCs and passes, or each remaining difference has its own task.
