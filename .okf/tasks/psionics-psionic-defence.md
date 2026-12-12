---
type: task
title: 'Psionics: the psionic defence and the defence modes'
description: 'DS1 rolls a psionic defence (Wis − 7, raised by a kept-up defence mode) before the save of every psionic-element attack (Domination, Psychic Crush, Ego Whip, Id Insinuation, Psionic Blast); the port has no defence step, and the five defence modes only set a scripting-state marker.'
status: draft
task_state: done
parent: psionics-effects-telepathy
priority: 5
size: M
depends_on: [/tasks/psionics-effects-telepathy.md, /tasks/psionics-power-check-maintenance.md]
touches: [tools/spells.py, gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/override/splprot.2da, tests/scenarios]
verify: [psionics_psionic_defence, psionics_telepathy, psionics_power_check, psionics_psp_pool, psionics_use_ui, creature_psionic_psurlon, creature_psionic_check_range]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Psionics: the psionic defence and the defence modes

**Opened (agent, 2026-12-10):** found by [psionics-effects-telepathy](/tasks/psionics-effects-telepathy.md).

## Finding
[DS1 psionics](/gameplay/psionics.md) "Psionic defence and saves": an effect whose element is exactly psionic (0x400: 159 Domination, 160 Mass Domination, 161 Psychic Crush, 164 Ego Whip, 165 Id Insinuation, 170 Psionic Blast) first meets the target's psionic defence (`6698:0E68`): defence = Wis − 7, or a kept-up defence mode's rank + cost ÷ 2 if better (paid again), or a monster's level; two rolls of 1..defence both over the attacker's kept power-check roll resist it outright. The port's SPLs skip this step and keep DS's save only, so Ego Whip and Id Insinuation can never be resisted.

The five defence modes (163 Tower of Iron Will, 166 Intellect Fortress, 167 Mental Barrier, 169 Mind Blank, 172 Thought Shield) do nothing but raise that defence. Today each sets `SCRIPTINGSTATE<n+1>` = 1 on its user for an hour (`spells.py` `PSI_MARK`), and Synaptic Static (171) sets `SCRIPTINGSTATE5`, which the power check ([psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md)) should read to block everyone else's powers.

## Why
Without the defence a psionic attack lands far more often than in DS1, and the defence modes have no game effect.

## Do
- Decide how GemRB 0.9.5 can roll the defence per attack (an effect-level check such as opcode 326/318 with a stat condition, or a script step before the SPL applies), using the attacker's check roll once the power check exists.
- Make the defence modes raise it (read the markers) and charge their cost again when used.
- A scenario: a target with a defence mode up resists a psionic attack that lands on one without.

## Done when
A psionic-element attack meets the defence before its save, and a defence mode measurably raises it.

**Result (2026-12-12):** done. The six psionic-element attacks meet DS1's defence before their save, in effects only (.okf/gameplay/psionics.md "Port psionic defence"): the target's D and the caster's kept roll R meet in scripting-state stats, a target-9 bridge writes the land chance on the caster, and GemRB's stat-based chance (probability 100/stat) casts the power's effects DSPS<id>H. DSPsionics writes each party member's D (Wis - 7 or its best payable defence mode's rank + cost / 2) and its shared attack roll, and charges a mode its cost per attack mark; a monster's attack counts R as 19 (its LOCALS roll cannot reach the SPL: ChangeStat in its check script is not instant and stalled the check; follow-up creature-psionic-defence-roll). Scenario psionics_psionic_defence PASS: with Tower of Iron Will at rank 30 Player2's D is 33, the caster's land stat 5 (6%) on each of 3 Ego Whips, 0 of 3 landed, the mode paid 6 three times (20 -> 14 -> 8 -> 2); mode gone: D 1, land stat 99, the Ego Whip landed; a target with D 0 got 18 from the hub (Wis 25), land stat 10. psionics_telepathy still PASS. Follow-ups: ds2-monster-psionic-defence, creature-psionic-defence-roll (proposed).
