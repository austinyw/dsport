---
type: task
title: 'Area init: queued response actions finishing after a travel'
description: 'An area-init response already queued when the party leaves (FadeToColor ... SetGlobal ... FadeFromColor) is still run by ProcessActions in the left master area, so its SetGlobals could land after the new area''s init; check whether this happens in play and matters.'
status: draft
task_state: done
parent: ds2-area-init-resume-guard
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/ds2_area_init_queued_travel.json, tests/scenarios/ds2_area_init_leave.json, .okf/engine/gemrb-practicalities.md, .okf/project/pitfalls.md, .okf/engine/gemrb-facts.md]
verify: [ds2_area_init_queued_travel, ds2_area_init_leave]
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

## Result
Result (2026-12-10): done, no bug: a left area's queued init response finishes before the new area's init runs, so its SetGlobals cannot overwrite the new area's. The test that checks this had a flaw, now fixed: the parent's scenario moved only Player1.
- Why: an init response starts with `FadeToColor`; while a fade runs, GemRB's `GlobalTimer::Update` runs no scripts. So the party's queued `LeaveAreaLUA`s and the rest of D2RG32's response run in the same tick after the fade. D2RG45's init matches only on a later tick, after its own arrival fade.
- Evidence: new scenario `ds2_area_init_queued_travel` (`--prove`: this build PASS 7/7; main SKIP as `covers_existing`). It orders all four PCs to D2RG45 at once and prints the globals (run `20261210-131723`): on arrival `DS_AREA` = 1050 (D2RG32's leftover response done), later 1069 (D2RG45's init), `PD2RG32` = 2 and TU2976 = 11 up to 6 s after arrival.
- Found on the way: `LeaveAreaLUA` with `who` 1 moves only Player1. With one `do` (as in `ds2_area_init_leave`), Players 2-4 stayed in D2RG32, its init went on (`PD2RG32` 2 -> 7 -> 0) and set TU2976 back to 1 within 6 s; that scenario passed only because it checked after 3 s. `ds2_area_init_leave` now moves all four PCs, waits 6 s and checks Player4's area (`--prove`: PASS 5/5). Real exits move every PC (`ActionOverride(PlayerN,LeaveAreaLUA(...))`), so play is not affected. Pitfall added.
