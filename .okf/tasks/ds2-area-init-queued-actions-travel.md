---
type: task
title: 'Area init: queued response actions finishing after a travel'
description: 'An area-init response already queued when the party leaves (FadeToColor ... SetGlobal ... FadeFromColor) is still run by ProcessActions in the left master area, so its SetGlobals could land after the new area''s init; check whether this happens in play and matters.'
status: draft
task_state: proposed
parent: ds2-area-init-resume-guard
priority: 5
size: S
depends_on: []
touches: []
tags: [ds2, translator]
---

# Area init: queued response actions finishing after a travel

**Opened (agent, 2026-12-10):** from [ds2-area-init-resume-guard](/tasks/ds2-area-init-resume-guard.md).

## Context
- GemRB runs no script blocks in an area without a party member, but `Map::UpdateScripts` still calls `ProcessActions()` for a master area with actors (`.okf/engine/gemrb-practicalities.md`, "Area-script execution"). D2RG32's init blocks queue long responses (`FadeToColor([1.0])`, dozens of SetGlobals including `TU2976 = 1`, `FadeFromColor([20.0])`).
- If the party travels while such a response is still queued, the rest of it could run in D2RG32 after D2RG45's init and overwrite shared globals (TU2976). `ds2_area_init_leave` travels only after the first response has finished, so it does not cover this.

## Justification
The original report behind the parent task (TU2976 overwritten after leaving D2RG32) may have come from this path, not from resume blocks. In play a travel during the init's fade is unlikely, so this is a probe, not a known bug.

## Done when
A scenario travels while an init response is still queued and shows whether the left area's queued SetGlobals land after the new area's init; if they do, a fix task is filed.
