---
type: task
title: 'DS2: Yuan-ti attack each other around D2RG36/D2RG37'
description: 'A short run through D2RG37 and down the hole to D2RG36 logs dozens of "Yuan-ti -> Yuan-ti" attacks with no party involvement; check whether the original has two hostile Yuan-ti groups there or the port sets allegiances wrong.'
status: draft
task_state: in-progress
parent: ds2-ask-yes-no-assigned
priority: 5
size: S
depends_on: []
touches: []
tags: [ds2, combat, allegiance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# DS2: Yuan-ti attack each other around D2RG36/D2RG37

## Evidence
- `ds2_ask_yes_no_set` (start D2RG37 [4968,3700], into Exit2, No, then Yes to D2RG36; 27 s): the harness report lists `combat 118 attack(s)`, all `Yuan-ti -> Yuan-ti` (Hit / Missed / Critical Hit) plus `Damage (12 unknown)`, with D2RG37's init skipped (`pre_globals DS_AREA = 1055`); 39 attacks with the init run. The party is attacked by none of them.

## Do
- Find which area and which Yuan-ti (script names, EA, Specifics) fight, from the run's `run.log` / a scenario `watch`.
- Check the GPL: does the original set two groups hostile to each other here (a story fight), or is it the port's allegiance mapping ([Allegiance and hostility](/gameplay/allegiance-hostility.md))?

## Done when
The infighting is explained: either the original does it (recorded in the concept), or the allegiance is fixed and a scenario shows the Yuan-ti no longer fight each other.
