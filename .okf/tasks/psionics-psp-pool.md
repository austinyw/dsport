---
type: task
title: 'Psionics: PSPs as a spendable pool (max, spend, refuse when short, regain)'
description: 'Give each PC and psionic creature a PSP maximum and a current value, spend the cost when a power is used, refuse a power the PSPs cannot pay for, and regain PSPs as DS1 does.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/psionics-ds1-rules.md]
touches: [tools/pregens.py, tools/actors.py, gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/GUIScripts/darksun/Game.py, tests/scenarios/psionics_psp_pool.json, .okf/gameplay/psionics.md]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Psionics: PSPs as a spendable pool (max, spend, refuse when short, regain)

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
PSPs behave as in DS1, within GemRB's innate-SPL stand-in.

## Approach
- Store max and current PSPs where GUIScript and scripts can both read them (a LOCALS variable per actor, or a spare stat), set from the PC formula and `monsters.json` `psp`.
- Using a power checks and subtracts its cost (a casting hook or the power's own SPL effect running a script); a power that cannot be paid is refused with a feedback line.
- Regain per [psionics-ds1-rules](/tasks/psionics-ds1-rules.md) (rest, time or power 249).

## Done when
A scenario uses a power until the PSPs run out, sees the next use refused, rests (or waits) and uses it again; all scenarios pass.
