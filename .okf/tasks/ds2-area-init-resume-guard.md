---
type: task
title: 'DS2: multi-unit area init resume blocks run after leaving the area'
description: 'Multi-unit area init resume blocks (e.g. D2RG32.baf PD2RG32 = 1) lack an AreaCheckObject guard, so leaving D2RG32 before its init finishes lets its remaining ticks overwrite shared globals like TU2976 in the new area.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translator]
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
