---
type: task
title: 'Rules: audit every rule where DS1 and BG2 differ, and file what is missing'
description: 'Walk through each rules area (level-up, resting and healing, encumbrance, spell memorisation, XP sharing, death and raising, criticals, morale, surprise) and record what DS1 does, what BG2 does, what the port does now, and which way it should go.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [.okf/gameplay, .okf/decisions/ds-vs-gemrb.md, .okf/engine/gemrb-facts.md]
tags: [rules, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Rules: audit every rule where DS1 and BG2 differ, and file what is missing

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
A complete rules table in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md) and [Character rules](/gameplay/character-rules.md), following the decision: DS numbers where DS1 has them, BG2 systems fill the gaps, content as-is, deadlier than BG for careless players ([BG2-like rules](/ideas/bg2-like-rules.md), [Setting content as-is](/ideas/setting-content-as-is.md)).

## Do
- For each area, check the port in play (a scenario run or the built tables), DSUN.EXE / the cluebook for DS1, and GemRB's BG2 behaviour.
- Record the row; file one concrete task per gap (open, with a priority), and a needs-user question only where the decisions above do not settle it.

## Done when
Every area has a row with sources, and each gap has a task or a recorded reason to leave it.

## Result (2026-12-05)
Table "Rules where DS1 and BG2 differ" in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md): level-up, spell memorisation, resting, encumbrance, XP sharing, death, raising, criticals, flank/backstab, morale and surprise, each with DS1 sources (manual, cluebook, opends combat-flow) and GemRB behaviour. Gaps filed as proposed tasks: [ds-spell-known-casts](/tasks/ds-spell-known-casts.md), [rest-fire-rings-healing](/tasks/rest-fire-rings-healing.md), [death-unconscious-band](/tasks/death-unconscious-band.md) (user question), [raise-dead-con-loss](/tasks/raise-dead-con-loss.md), [combat-crit-no-double](/tasks/combat-crit-no-double.md), [combat-flank-backstab](/tasks/combat-flank-backstab.md), [xp-share-dead-members](/tasks/xp-share-dead-members.md). Morale and surprise need no work (neither game has a morale flee or a surprise round).
