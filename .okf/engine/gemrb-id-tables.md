---
type: architecture
title: "GemRB id tables"
description: "Generated action.ids, trigger.ids, object.ids, ea.ids and script.2da overrides the darksun type needs."
status: draft
tags: [ids, gemrb, generator]
generated:
  by: okf-backfill/0.12.0
  at: 2026-11-24T08:00:00Z
sources:
  - id: git-36a672af2973a26915368f1971f0ea82423d4fef
    resource: git:36a672af2973a26915368f1971f0ea82423d4fef
    last_modified: 2026-11-23T18:35:45Z
  - id: git-c4180e82e4d6d14f89b3f18a337b137081109b88
    resource: git:c4180e82e4d6d14f89b3f18a337b137081109b88
    last_modified: 2026-11-24T01:07:46Z
  - id: git-841ddc15a907cf6cb32c00f4fc173ba775c5c456
    resource: git:841ddc15a907cf6cb32c00f4fc173ba775c5c456
    last_modified: 2026-11-24T04:15:17Z
  - id: git-6afee7b2250c8266b2fab070780236fca2cd3374
    resource: git:6afee7b2250c8266b2fab070780236fca2cd3374
    last_modified: 2026-11-24T04:49:03Z
---

# GemRB id tables

**GemRB side:** bundle `D:/Downloads/gemrb/gemrb/.okf/subsystems/gamescript.md`, `D:/Downloads/gemrb/gemrb/.okf/data/unhardcoded-tables.md`; doc `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/docs/en/Tables/script.txt`; source `D:/Downloads/gemrb/gemrb-wt/ship/gemrb/core/GameScript/` ([map](/engine/index.md#gemrb-side-map)).

- `tools/gen_ids.py` generates `action.ids` and `trigger.ids` from the IESDP reference, and `object.ids` from the BG2 `object.htm` (86 lines of object functions: Myself, LastTrigger, LastTalkedToBy, Player1..6, nearest-of variants). The demo `object.ids` only defined Myself and Player1, so object names failed to resolve.
- IESDP parameter fields are read with their quotes stripped, and IESDP's `148.yml` (BashDoor) types its Object parameter as `'0'` (a typo for `o`): `gen_ids.parse_yml` maps type `0` to `o`, so `action.ids` has `148 BashDoor(O:Object*)` (task gen-ids-bashdoor-fix). It is the only quoted or non-letter type among IESDP's 1,408 params; a malformed generated line can be the source data's fault.
- `EXTRA_ACTIONS` adds `400 RunToPoint(P:Point*)` and `401 SetDialogueRange`. RunToPoint is required by Always Run or GemRB logs an invalid action ([Movement run mode](/gameplay/movement-run-mode.md)).
- `EXTRA_TRIGGERS` adds GemRB triggers BG2's list lacks: HPLost/GT/LT at gemtrig.ids' own 0x4117-0x4119, LevelInClass/GT/LT 0x40E3-0x40E5, BitCheck 0x40E6. GemRB merges `unhardcoded/shared/gemtrig.ids` and `gemact.ids` over ours by code, so every extra code must be free there or name the same trigger/action; a clash logs `[GameScript]: X overrides existing trigger N Y` and compiled `Y` runs as `X` (task hplost-trigger-id-clash: HPLost at 0x40E0 ran as NextTriggerObject). No compiled DS1/DS2 BCS used HPLost yet. A same-name line (`hplost(...) overrides existing trigger 16663 hplost(...)`) is a GemRB false alarm (it compares flags before adding `TF_HAS_OBJECT`; [upstream task](/tasks/upstream-trigger-override-false-alarm.md)): same function, no effect. `tools/harness.py` fails a scenario whose `run.log` has an override line naming two different triggers/actions (`RE_ID_CLASH`; GemRB logs it at MESSAGE level, so the error/warning count never showed it).
- `ea.ids`: alignment/ally-state ids (ANYONE, PC, ENEMY, ...) used by object filters; `script.2da` sets `ADDITIONAL_RECT 1` and the object field layout for rectangles ([BAF compiler](/pipeline/baf-compiler.md)).
- `svtriobj.ids` (2026-11-27): GemRB stores a sent trigger's object as the receiver's `LastTrigger` only for triggers listed there (TF_SAVED, `Scriptable::AddTrigger`/`SetLastTrigger`). Without the file a region's `Entered([ANYONE])` left `LastTrigger` empty, so `Exists(LastTrigger[rect])` was always false. `gen_ids.py` writes BG2's event triggers only (codes < 0x4000: Entered, Clicked, Opened, Died, ...); its condition triggers (Exists, See, HP, ...) would also re-point `LastTrigger` while a translated handler's conditions run.

## History

- 2026-11-24: RunToPoint was first added as action 395. Moved to 400+ because GemRB's own `gemact.ids` uses 392-399, and a shared number would make one action run as another.
- 2026-12-01: HPLost/GT/LT moved from 0x40E0-0x40E2 (0x40E0 is gemtrig.ids' NextTriggerObject) to gemtrig.ids' 0x4117-0x4119.
