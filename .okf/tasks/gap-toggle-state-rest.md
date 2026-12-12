---
type: task
title: 'DS1 translation gap: TOGGLE_STATE left after toggle-state-objects (15 sites)'
description: 'REQUEST 5 on named objects (9) and on gname[8] / NUMTONAME(lnum) (6) is still a TODO.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py, tools/translate/driver.py, tools/actors.py, tools/build_game.py, tools/gen_ids.py, gemrb/override/action.ids]
verify: [toggle_actor, toggle_scenery, use_toggle]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: remaining TOGGLE_STATE

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `TOGGLE_STATE: toggle the object's state and play its animation` 15: `REQUEST(5, name(-1308), 0, 0)` 9 (rgn05 DS1308.baf `GPL154@0x01b7`), `REQUEST(5, gname[8], 0, 0)` 5 (rgn03 DS116.baf `GPL206@0x04b9`), NUMTONAME 1.
- [toggle-state-objects](/tasks/toggle-state-objects.md) and [door-toggle-and-cells](/tasks/door-toggle-and-cells.md) (done) cover doors and objects with a second state picture.

## Approach
1. Find why the 9 named objects were not covered (no second SCMD state? not placed?).
2. gname[8]: resolve per registration.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Findings
- Named objects: 1308, 2537, 1113 live in storage region 0xFF and 2006/2024/2025 are multi-placed actors (lava bubbles; their gname[8] is the handler's own object), so no scenery door fits: they are actors. 62, 2257, 1108, 1252 have no second picture (no SCMD toggle sequence, or it ends on the rest frame). No GPL reads object flag 0x40 (the one `BITSNOOP(.., 64)` tests gnum[32]).
- Actor toggle: `ChangeStat(<who>,205,-32768,1)` against a second animation at id + 0x8000 (`actors.ActorBuilder.build_toggled`). GemRB uses `id & 0xffff` and clamps stat 205 at 65535 only when positive as signed, so -0x8000 flips statelessly; +0x8000 would stick at 0xFFFF (checked in the ship source, [GemRB facts](/engine/gemrb-facts.md)).

**Result (2026-12-12):** TOGGLE_STATE sites 17 → 5 (`tools/todo_summary.py ds1 --top 200`, main vs this branch). Toggled actors get `ChangeStat` and an `X<n>` animation (6 built: 1113, 1308, 2006, 2024, 2025, 2537); pictureless toggles translate to nothing. Scenario `toggle_actor`. Left: [gap-toggle-state-last](/tasks/gap-toggle-state-last.md) (proposed).
