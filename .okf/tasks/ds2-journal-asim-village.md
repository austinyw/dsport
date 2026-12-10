---
type: task
title: 'DS2 journal: Asim''s village and the chief''s daughter'
description: 'Add journal entries for the region 3B quest (the chief''s kidnapped daughter, GPL 40/64, gnum[41]; Asim, object 469, gflag 101) once ds2-field-scratch-bits makes its flags trustworthy.'
status: draft
task_state: proposed
parent: ds2-journal-side-quests
priority: 7
size: S
depends_on: [/tasks/ds2-field-scratch-bits.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ds2, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2 journal: Asim's village and the chief's daughter

**Opened (agent, 2026-12-10):** from [ds2-journal-side-quests](/tasks/ds2-journal-side-quests.md), which left this quest out.

## Why it waits
- In DS GPL 64 (the daughter, region 3B) sets gflag[101] only when Asim (object 469) is out of range at her talk (`gflag[101]==0 && RANGE(gname[5], name(-469)) > 900`, @0x0053), gflag[100] likewise for object 470, and stores gflags 31/93/114/129/95/96/100/101 as bits of object field 25 (`REQUEST(49, gname[8], 25, lnum[0])`, @0x0621-0x0674). Other region-3B talks (GPL 33/56/57/61/68/71/102, S0675DCA) decode the bits back.
- The port has no field 25 yet, so the decode's tests are "assumed true": every one of those dialogs sets all eight flags to 1 on its first state (G0640001 s0, G0560001 s0...). GF096/GF100/GF101 are thus set by any talk in the village and say nothing. gnum[41] = 22 ("you've thwarted Asim", @0x07a2) follows from the same false GF101 (756 SetGlobal sites).
- Fix: [ds2-field-scratch-bits](/tasks/ds2-field-scratch-bits.md) (mirror field 25 in per-object globals).

## Leads
- gnum[41] (`GN041`): 10/11 the daughter freed (GPL 40@0x046f), 20/21 her offer, 22 Asim thwarted or killed, 100 (GPL 99@0x0b96), 666 bad end (GPL 29/97).
- Asim's death var: `SPRITE_IS_DEADDS469` might serve without field 25.

## Done when
A scenario opens and solves the quest from flags that only its own events set.
