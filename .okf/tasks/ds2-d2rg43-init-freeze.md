---
type: task
title: 'DS2: D2RG43''s area init stops every action queue in the area'
description: 'After D2RG43''s init (MAS 67: three DS428 spawned at the stairs arrival, FadeToColor, ActionOverride Attack, MoveViewPoint, FadeFromColor([20.0],0)) no action runs in the area any more, the area''s or the PCs'': the party stays frozen after the stairs, and GiveItemCreate / SetGlobal never run. Skipping the init (DS_AREA = 1067) avoids it.'
status: draft
task_state: proposed
parent: ds2-portal-d2rg44-scenario
priority: 2
size: M
touches: [tools/translate, tests/scenarios]
tags: [ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2: D2RG43's area init stops every action queue in the area

**Opened (agent, 2026-12-06)** from [ds2-portal-d2rg44-scenario](/tasks/ds2-portal-d2rg44-scenario.md).

## Evidence
Probe scenarios (start D2RG43 [4632,1830], party 1, ds2 build of the parent's worktree):
- Without `pre_globals`: a `py` step running `ExecuteString('SetGlobal("DBGX","GLOBAL",5)', 0)` (and with slot 1) left DBGX at 0 after 1 s; `GiveItemCreate("DI30000",Player2,1,0,0)` added nothing (Player2's slots dumped by `GetSlotItem` before and after were the same); `GemRB.GamePause(0, 1)` did not help. `Exists("DS428")` / `InMyArea("DS428")` were true (the init ran its CreateCreatures), and `expect` triggers keep working, so only the action queues stop.
- With `"pre_globals": {"DS_AREA": 1067}` the same SetGlobals run, the relics arrive, and the portal click opens its dialog.
- The init's response (`work/ds2/src/baf/D2RG43.baf`, the blocks with `!Global("DS_AREA","GLOBAL",1067)`): SetGlobals, `FadeToColor([1.0],0)`, 3x `CreateCreature("D1C00428",[1608.4056],0)`, `ActionOverride("DS428",Attack(Player1))`, `ActionOverride("DS428_2",Attack(Player1))` (fails: "ActionOverride failed ... Object: DS428_2"), ChangeEnemyAlly/ChangeSpecifics, `MoveViewPoint([1656.4152],0)`, `FadeFromColor([20.0],0)`, `SetGlobal("DS_AREA","GLOBAL",1067)`.

## Suspects (untested)
1. GemRB's `GlobalTimer::DoFadeStep` underflow ([upstream-fadefromcolor-underflow](/tasks/upstream-fadefromcolor-underflow.md)): a frame hitch during the `FadeFromColor([20.0])` (three creatures and their animations load in the same frames) leaves `IsFading()` true and `UpdateScripts` blocked. Test: read `DS_AREA` after the init (set after the fade), and try the init with the CreateCreatures moved before the FadeToColor, or with the fade dropped.
2. `MoveViewPoint` with the harness's `SF_CENTERONACTOR` never finishing (the view stayed at (1656,4152) in ds2-ward-door-stairs).
3. The `DS428_2` name: the copies made by CreateCreature are not named `DS428_2`.

## Done when
`tests/scenarios/ds2_portal_d2rg44.json` runs without its `pre_globals` (or a new scenario walks from the stairs of `ds2_ward_door` to the portal) and passes; the cause is written here and in the pitfalls entry. Any engine-side fix is upstream only (players run a released GemRB): the port needs a translation-side workaround.
