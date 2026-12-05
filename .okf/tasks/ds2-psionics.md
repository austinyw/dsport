---
type: task
title: 'DS2: psionic powers and creature psionic sets on the DS1 mechanism'
description: 'Port DS2s psionic powers (its own catalogue) and its creature psionic sets (+0x40) onto the PSP pool, effects and AI built for DS1.'
status: draft
task_state: open
priority: 6
size: M
depends_on: [/tasks/creature-psionic-use.md, /tasks/psionics-use-ui.md]
touches: [tools/spells.py, tools/pregens.py, tools/dscombat.py, tests/scenarios]
tags: [ds2, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# DS2: psionic powers and creature psionic sets on the DS1 mechanism

**Opened (user, 2026-12-05):** split from the epic [phase-5-ds2](/tasks/phase-5-ds2.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Do
- DS2 powers from `ref/opends/docs/catalogues/spell-catalogue-ds2.md` (and DS2.EXE where it differs), DS2 roster psionics, DS2 creature sets ([Creature spell and psionic sets](/gameplay/creature-spell-sets.md), DS2 section).
- A DS2 scenario: a DS2 creature with a psionic set uses a power.

## Done when
DS2 powers have effects and costs, DS2 creatures use their sets, and the DS2 scenario passes.
