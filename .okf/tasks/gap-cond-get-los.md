---
type: task
title: 'DS1 translation gap: GET_LOS conditions (53 sites, plus 14 in comparisons)'
description: 'Conditions on line of sight are skipped (44) or assumed true (9); GemRB has See() / LOS triggers that may cover them.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: GET_LOS conditions

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `condition: condition on command GET_LOS`: 53 sites; body skipped 44 (rgn02 DS19.baf `GPL76@0x003a`), assumed true 9 (rgn04 G0950001 `95@0x08fc`).
- 14 more sites compare it: `GET_LOS(gname[N], name(-N), N) == N` in the comparison group (rgn03 info point 1112 `GPL71@0x1442`).
- GemRB side: `See()`, `LOS(object, range)` triggers (read the GemRB triggers page through `tools/kb.py LOS` before choosing).

## Approach
1. Find what GET_LOS's arguments mean (third argument: range?) from the DSUN notes or the GPL docs in the bundle.
2. Map it to `LOS(target, range)` (or `See`) with the object resolved as other object conditions are.
3. A scenario where a creature reacts only with line of sight.

## Done when
Both forms translate (group before/after count in the result line), the scenario and `harness.py --all` pass.
