---
type: task
title: 'DS1 translation gap: FIGHT turns only the speaker hostile (40 sites)'
description: 'DS FIGHT starts a combat at a cell (every creature of the group fights); the port maps it to Enemy() on the speaker only.'
status: draft
task_state: done
verify: [fight_no_spurious_enemy]
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios/fight_no_spurious_enemy.json, .okf/gameplay/allegiance-hostility.md]
tags: [translation, ds1, todo-gap, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: FIGHT on the speaker only

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `FIGHT mapped to Enemy() on the speaker only (DS starts a combat at a cell)`: 40 sites, all `FIGHT()` (e.g. rgn03 G0690001 `72@0x1d60`).
- The statement is translated, so it plays, but a dialog that starts a fight with a group (guards, raiders) turns only the one creature hostile.
- Related: [instance-hunt-copies](/tasks/instance-hunt-copies.md) and [mind-all-copies](/tasks/mind-all-copies.md) for name-wide hostility.
- Same mechanism (added by [ds1-translator-gaps](/tasks/ds1-translator-gaps.md), 2026-12-04): `FIGHT with no creature speaker (DS starts a combat at a cell)` 58 sites (31 only in script dialogs, S217F2FC `217@0x0ca1`; region D1RG05.baf `GPL154@0x0223`), where no Enemy() target exists at all. A combat-at-the-cell mapping fixes both groups.

## Approach
1. Find what DS treats as the combat's participants (the speaker's group or allegiance, creatures near the cell) from the GPL notes in the bundle.
2. Turn that set hostile (allegiance-wide `Enemy()`, or the group's members by name), keeping the speaker case as now.
3. A scenario: a dialog FIGHT with a group of three; all three become hostile.

## Done when
FIGHT turns the whole group hostile (group before/after count in the result line), the scenario and `harness.py --all` pass.

## Result (2026-12-06)
Confirmed from `ref/opends/docs/reference/combat-flow.md` §3 (DS1 `0xacfb` -> `ovr22:0x30b`, DS2 `0xd70c` -> `ovr19:0x4a0`) that GPL `FIGHT` (opcode `0x35`) never changes any creature's allegiance: it only switches DS from exploration mode into turn-based combat mode (`GSTATE[0x19] = 1`) and starts combat music when a hostile is already present (scripts always call `REQUEST(18, ...)` beforehand, which already maps to `ChangeEnemyAlly` + `AL<oid>` across all copies). Mapped `FIGHT` in `tools/translate/actions.py` to `[], None` (keeping termination in `dlgbuild`/`bafbuild`/`core`), removing the spurious `Enemy()` on `Myself` that broke fleeing summoners like `DS194` (`G05801C3`, `GPL 58@0x033e`), and documented it in `.okf/gameplay/allegiance-hostility.md`. `todo_summary.py`: DS1 **1685 -> 1609** (-76; both `FIGHT` TODO groups -> 0), DS2 **4642 -> 4538** (-104; both `FIGHT` TODO groups -> 0). Proved `tests/scenarios/fight_no_spurious_enemy.json` (main FAIL 3/4, head PASS 4/4); DS1 `harness.py --all` 150/150, DS2 `harness.py --all --ds2 -j 2` 25/25.
