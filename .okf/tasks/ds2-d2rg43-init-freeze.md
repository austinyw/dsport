---
type: task
title: 'DS2: D2RG43''s area init stops every action queue in the area'
description: 'After D2RG43''s init (MAS 67: three DS428 spawned at the stairs arrival, FadeToColor, ActionOverride Attack, MoveViewPoint, FadeFromColor([20.0],0)) no action runs in the area any more, the area''s or the PCs'': the party stays frozen after the stairs, and GiveItemCreate / SetGlobal never run. Skipping the init (DS_AREA = 1067) avoids it.'
status: draft
task_state: done
verify: [ds2_portal_d2rg44]
parent: ds2-portal-d2rg44-scenario
priority: 2
size: M
touches: [tests/scenarios]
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
`tests/scenarios/ds2_portal_d2rg44.json` runs without its `pre_globals` (or a new scenario walks from the stairs of `ds2_ward_door` to the portal) and passes; the cause is written here and in the pitfalls entry. (Corrected 2026-12-07: no translation-side workaround is needed; the freeze is GemRB's fade bug, fixed in GemRB, see "Cause confirmed" below.)

## First finding: the GemRB fade bug (Claude, 2026-12-07; on 0.9.5 only, see "Result" for what remains on a fixed GemRB)
Suspect 1 was a cause on 0.9.5: GemRB's `FadeFromColor` overshoot/underflow ([upstream-fadefromcolor-underflow](/tasks/upstream-fadefromcolor-underflow.md), PR gemrb/gemrb#2653). The init creates three DS428 (`DS428.bcs` is 4 MB, which GemRB 0.9.5 parsed byte by byte; `ship` reads it buffered since #2588, so the frame is shorter there but the bug is the fade, not the frame) in the frames around `FadeFromColor([20.0],0)`; that long frame makes the fade counter overshoot and wrap, `IsFading()` stays true and `UpdateScripts` never runs again, while harness `expect` triggers (evaluated outside the script update) keep working.
- Probe: `ds2_portal_d2rg44` without `pre_globals`, plus `wait 8000` and `expect Global("DS_AREA","GLOBAL",1067)` (set by the init after its fade).
- On `ship-install` before the fade commits (0.9.5 based, `ship` = `f0df97be6`): the init's `SetGlobal` never runs, relics never arrive, no dialog, 2 of 2 runs (runs `20261207-112232`, `-113359`).
- On `ship` + the two fade commits (`f4e67e85a`, `3100e2517` cherry-picked; temporary build, `DS_GEMRB=...ship-fade-test-install`, `--stale-ok`, which only swaps `gemrb_core.dll`): `DS_AREA` set, relics arrive, the portal dialog S02098C2 opens, 2 of 2 (runs `-112809`, `-113931`). The last step still fails there: the dialog does not close ("steps finished while still in dialog"), likely the three DS428 attacking the party; separate from the freeze.
- **What this means for the port:** nothing port-side. The port may require a GemRB release newer than 0.9.5, so the GemRB fix is the fix: it is on `ship` since 2026-12-07 (`ship` = `d34105d13`, [ship-fadefromcolor-underflow](/tasks/ship-fadefromcolor-underflow.md)), and on the rebuilt `ship-install` the probe's init runs to its end (`DS_AREA` set, relics arrive). Players get it only once PR #2653 is merged upstream and in a release (still **open** on 2026-12-07, `gh pr view 2653`); the port's minimum GemRB version must then include it. (An earlier version of this note asked for a translation-side workaround because "players run 0.9.5": wrong, corrected by the user.)
- **Left for this task:** let `ds2_portal_d2rg44` start without `pre_globals` (or from the stairs). On the fixed build its last step still fails: the portal dialog S02098C2 does not close ("steps finished while still in dialog"), likely the init's three DS428 attacking the party (`ActionOverride("DS428",Attack(Player1))`); also `ActionOverride("DS428_2",...)` fails (suspect 3).

## Result (Claude, 2026-12-07)
- On the fixed GemRB (`ship-install`, built 12:41 after `d34105d13`) the remaining "freeze" is not a bug: it is DS200's "Intruders! Leave now..." dialog. The init sets `TN200 = 1`, which arms DS200's no-orders handler (GPL 17@0x0297, `DS200.baf`, `Global("TN200")`, `GN026 = 0`): `MoveViewObject(Myself,0)`, a narrator, `ActionOverride(Player1,StartDialogOverride("S017E7F5","DSNAR000"))`. While that dialog is open GemRB freezes every script (`DF_FREEZE_SCRIPTS`), so `do` steps, GiveItemCreate and the portal dialog's actions wait; the harness notes "a dialog opened during the start setup" (and earlier tries clicked the portal over it).
- How it was found (probes in `build/verify/`, all on this worktree's DS2 build of main): init with both fades removed, with the DS428 spawns/attacks removed, or with `MoveViewPoint` removed: still frozen; the init skipped but its 72 SetGlobals preset in `pre_globals`: frozen; bisecting those (7 runs) gave `TN200` alone; `pre_globals {DS_AREA: 1067, TN200: 1}` opens S017E7F5 at once.
- `ds2_portal_d2rg44` now starts without `pre_globals`: it waits for S017E7F5, checks `DS_AREA` = 1067, continues it (OR200 = 15, the GB02 timers set), then the relics, the portal dialog and the trip to D2RG44: PASS 5/5 in 15 s.
- No translation change. The init's `ActionOverride("DS428_2",Attack(Player1))` still fails (only one copy attacks): [ds2-createcreature-copy-names](/tasks/ds2-createcreature-copy-names.md). Pitfalls entry corrected.
