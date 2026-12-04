---
type: task
title: 'DS1 translation gap: object identity conditions (43 sites)'
description: 'Conditions comparing two special objects (`(special, a).f == (special, b).f`, e.g. "is the speaker the active PC") are skipped (31) or assumed true (10).'
status: draft
task_state: open
priority: 6
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: object identity conditions

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `condition: object identity`: 43 sites. `('special', a).f == ('special', b).f` body skipped 22 (rgn02 DS248.baf `GPL96@0x0015`), assumed true 9 (rgn02 G0590001 `59@0x0015`); `!=` body skipped 9 (rgn05 DS162.baf `GPL74@0x0022`); against `gname[N]` 2.
- The specials are fixed engine objects (active PC, speaker, last attacker, ...): the pairs that occur are few.

## Approach
1. List the special pairs that occur (special ids and field) and what each means.
2. Translate each pair to the IE trigger with the same meaning (e.g. `InParty(LastTalkedToBy)`, `Name(...)` checks); leave a pair with no equivalent as TODO with a note.
3. A scenario for the most common pair.

## Done when
The pairs are listed here, the common ones translate (group before/after count in the result line), the scenario and `harness.py --all` pass.
