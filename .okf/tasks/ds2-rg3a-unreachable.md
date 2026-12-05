---
type: task
title: 'DS2: D2RG3A unreachable from D2RG32 (D2RG39 has no exits)'
description: 'tools/area_reach.py on a DS2 build (main 2026-12-04 and the ds2-ward-door-stairs branch) reports D2RG3A not reachable: its only edge is D2RG3A -> D2RG39 (S09607F2), and D2RG39 has no outgoing edge. ds2-region-reachability reported 17/19 with only D2RG43/44 out, so this is new or was hidden.'
status: draft
task_state: proposed
parent: ds2-ward-door-stairs
priority: 3
size: S
depends_on: [/tasks/ds2-region-reachability.md]
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/area_reach.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: D2RG3A unreachable from D2RG32 (D2RG39 has no exits)

**Opened (agent, 2026-12-04):** while finishing [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md). `area_reach.py work/ds2/merged`: `D2RG39 -> ` (empty), `D2RG3A -> D2RG39 (S09607F2 +12)`, `from D2RG32: 18/19 areas reachable; not reachable: ['D2RG3A']` (main's own build: 16/19 with D2RG43/44 also out).

## Do
- Find the DS2 way into region 0x3A (GPL/MAS TELEPORT to region 58) and why it is not translated: a regression since ds2-region-reachability (bisect with an older build) or an edge area_reach does not see.

## Done when
`tools/area_reach.py` reaches D2RG3A from D2RG32.
