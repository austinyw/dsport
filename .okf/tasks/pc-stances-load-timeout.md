---
type: task
title: 'pc_stances times out on the area change under load'
description: 'pc_stances failed in both -j4 --all runs of 2026-12-03 (passed alone on rerun): UNTIL timeout Global("DS_AREA","GLOBAL",1026) after LeaveAreaLUA to D1RG1A, 8 s.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/pc_stances.json]
tags: [harness, flaky]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T04:30:00Z
---

# pc_stances times out on the area change under load

## Goal
`pc_stances` passes under `--all -j4`. Found by [party-member-vanishes-load-timeout](/tasks/party-member-vanishes-load-timeout.md): in two `--all` runs in a row on 2026-12-03 it failed in parallel with only `UNTIL timeout: Global("DS_AREA","GLOBAL",1026)` (step after `LeaveAreaLUA("D1RG1A",...)`, `timeout` 8000) and passed on the rerun alone, so `--all` listed it as flaky.

## Context
- [Scenario format](/testing/scenario-format.md): harness timeouts are wall-clock; an area load under `-j4` load can take longer than 8 s.

## Approach
- Raise that `until` timeout (e.g. 20000) and the scenario `timeout` (60) to leave room; check the later steps' fixed `wait`s after the area change too.

## Done when
Three `--all` runs in a row pass it without a rerun.

## Result (2026-12-03): done
Not a slow area load: the 20 s `until` still timed out. The shots showed 'Step forward' (S002C980) already open at the stance steps, so Player1's LeaveAreaLUA never ran; `GF016` stays 0 while that dialog waits (only its reply sets it), so the old `expect` passed anyway. `ChangeAIScript("",7)` as the area did not hold: under load even three calls in a row left the area script on (the action is only queued on the area: `GameScript::ExecuteString` uses `AddActionInFront`, and `GameScript::Update` `Stop()`s the area's queue when its script fires another block). `pc_stances` now removes the bout's fighters with `ActionOverride("DS171"/"DS269"/"DS296",DestroySelf())` through Player1: no fighter dies, so the bout never ends, `DSBOUT` stays 1 and the stage machine opens no dialog. It checks the fighters are gone and `DSBOUT` = 1 (twice), and no dialog window is open. The area-load `until`s got 15 s / 20 s and the scenario 90 s. Three `--all -j4` runs in a row passed it (118/118 each; other flakes filed as [click-off-screen-under-load](/tasks/click-off-screen-under-load.md) and [spell-area-cone-flaky](/tasks/spell-area-cone-flaky.md)). Pitfall updated in [Scenario format](/testing/scenario-format.md).
