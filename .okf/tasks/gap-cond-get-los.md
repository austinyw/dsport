---
type: task
title: 'DS1 translation gap: GET_LOS conditions (53 sites, plus 14 in comparisons)'
description: 'Conditions on line of sight are skipped (44) or assumed true (9); GemRB has See() / LOS triggers that may cover them.'
status: draft
task_state: done
verify: [get_los_druid_greets, stat_roll_dagger, range_other]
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

## Result
**Result (agent, 2026-12-12):** `core.get_los_formula` (in `BOOL_CALLS`, so the bare call and `GET_LOS(..) == 0|1` both translate): `GET_LOS(a, b, r)` is the distance test `range_formula(RANGE(a, b) <= r)` plus `See(X)` beside a `Range(X, 3r)` result in scripts; in dialogs distance only (the owner stands in for the talker). DS1 TODO lines naming GET_LOS 161 → 23; group `condition on command GET_LOS` 69 → 0, untranslated sites 1,313 → 1,228 (also counts main's lnum merge). Left: 16 lines of GPL 137@0x10bc `GET_LOS(gname[12], ..) == 0 && ..` ([gap-cond-other1-runtime](/tasks/gap-cond-other1-runtime.md)) and 7 non-owner sites ([get-los-visual-range](/tasks/get-los-visual-range.md), which also covers GemRB `See` capping at the visual range: measured See 0 / Range 1 for DS6 at ~580 px). Scenario `get_los_druid_greets` (`--prove`: main FAIL, this build PASS; 4/4 in parallel): the Wind Druid (DS6, D1RG1C) greets only once the party is in sight. Faithful dialog changes: `range_other` (DS140 absent, the healing page is skipped: one continue) and `stat_roll_dagger` (states renumbered: 11001 / 177002) updated. Mow's DS25 GET_LOS exit (gpl56-get-los-exit) is translated now; its bodies stay skipped.
