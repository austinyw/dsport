---
type: task
title: 'Dark Sun behaviour or GemRB behaviour? Review the choices'
description: 'Review the decisions and done tasks: where did the port keep the original Dark Sun way of doing things and where did it take the GemRB/Infinity Engine way, and is each choice deliberate?'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [.okf/decisions/]
tags: [fidelity, decisions, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Dark Sun behaviour or GemRB behaviour? Review the choices

## Goal
A clear statement of the port's policy (faithful to Dark Sun, GemRB-native, or which one per area) and a list of every place where the port departs from the original, each marked deliberate (with the reason) or to fix (with a follow-up task).

## Context
- Read first: [Port decisions](/decisions/port-decisions.md), [Click interaction model](/decisions/click-interaction-model.md), [Combat model](/decisions/combat-model.md).
- Where the two differ: interaction (DS clicks vs IE actions), combat (DS turn-based vs IE real time), dialog window look ([dialog-window-look](/tasks/dialog-window-look.md)), party size ([max-party-size-4](/tasks/max-party-size-4.md)), fonts ([darksun-fonts](/tasks/darksun-fonts.md)), UI layout, music and sound.

## Approach
1. Go through the decisions and the done tasks; tabulate feature, DS behaviour, what the port does, why.
2. Put the open policy questions to the user (`needs-user` while waiting) and record the answers in port-decisions.
3. File tasks for the departures that should be fixed.

## Done when
The table and the policy are in `.okf/decisions/`, the user has answered the open questions, and the follow-up tasks exist.

## Depends on
- Nothing.
