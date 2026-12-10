---
type: task
title: 'DS2: multi-unit area init resume blocks run after leaving the area'
description: 'Multi-unit area init resume blocks (e.g. D2RG32.baf PD2RG32 = 1) lack an AreaCheckObject guard, so leaving D2RG32 before its init finishes lets its remaining ticks overwrite shared globals like TU2976 in the new area.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/ds2_area_init_leave.json, .okf/engine/gemrb-practicalities.md]
tags: [ds2, translator]
verify: [ds2_area_init_leave]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-03T23:33:00-05:00
---

# DS2: multi-unit area init resume blocks run after leaving the area

**Opened (agent, 2026-12-03):** from [ds2-fight-over-scenario](/tasks/ds2-fight-over-scenario.md).

## Context
- In `D2RG32.baf`, the first init block checks `!Global("DS_AREA","GLOBAL",1050)` and `AreaCheckObject("D2RG32",Player1)`, then sets `PD2RG32 = 1` and `DS_AREA = 1050`.
- Resume unit 1 (`D2RG32.baf:2525`, `Global("PD2RG32","GLOBAL",1)`) has no `AreaCheckObject("D2RG32",Player1)` guard. When a scenario (or fast travel) leaves `D2RG32` via `LeaveAreaLUA("D2RG45",...)` before `D2RG32`'s multi-unit init finishes, `D2RG32.BCS` keeps ticking in GemRB's loaded-map list and executes `SetGlobal("TU2976","GLOBAL",1)` after `D2RG45`'s init already set `TU2976 = 2`, silently disabling `D2RG45`'s death handler.

## Done when
Area-init resume blocks in `bafbuild.py` guard on `AreaCheckObject("<area>",Player1)` (or `Global("DS_AREA","GLOBAL",<id>)`), so leaving an area mid-init cannot clobber the destination area's globals.

## Result
Result (2026-12-10): done with no translator change. The premise does not hold in GemRB 0.9.5: `Map::UpdateScripts` (ship `gemrb/core/Map.cpp:698-714`) evaluates an area's script blocks only `if (has_pcs)`; a loaded master area with no party member runs just `ProcessActions()` (actions already queued). So D2RG32's resume blocks cannot run after the party leaves.
- Evidence: new scenario `ds2_area_init_leave` (start D2RG32, wait until `PD2RG32` != 0 with TU2976 not yet 1, `LeaveAreaLUA` to D2RG45, then wait): on main's game (`--prove` base run `20261210-115757`) PASS 4/4, TU2976 = 11 and `PD2RG32` still non-zero after the travel, so D2RG32's init stayed at its resume point. Marked `covers_existing`, kept as a guard of that engine behaviour.
- A trial `resume_guard=[AreaCheckObject(...)]` in `bafbuild.py` (the generated `D2RG32.baf` resume blocks gained the guard) was reverted: it guards against something the engine already prevents.
- Corrected `.okf/engine/gemrb-practicalities.md` ("Area-script execution"), which said master areas keep running their scripts without PCs.
- Left open: a response already queued when the party travels (an init block `FadeToColor ... SetGlobal ... FadeFromColor`) can still finish in the background: [ds2-area-init-queued-actions-travel](/tasks/ds2-area-init-queued-actions-travel.md) (proposed).
