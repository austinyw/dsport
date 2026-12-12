---
type: task
title: 'DS1 translation gap: SETRECORD of fields other than .75 (10 sites)'
description: 'SETRECORD obj.74 = 2 (8) and (special 40).86 = lnum (2) after setrecord-disposition mapped .75.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/translate/actions.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py]
verify: [setrecord_allegiance, hostile_turn]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: remaining SETRECORD

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `no mapping for SETRECORD` 10: `SETRECORD((obj 214).74, 2)` 8 (rgn0B D1RG0B.baf `GPL177@0x046f`, S177BC83), `((special 40).86, lnum[0])` 2 (S16404E5 `164@0x014d`).
- [setrecord-disposition](/tasks/setrecord-disposition.md) mapped .75 (the mind); allegiance-hostility.md has the field notes. Field 74 is also tested in [gap-cond-pc-fields](/tasks/gap-cond-pc-fields.md).

## Approach
1. Identify fields 74 and 86.
2. Map them (allegiance / state) like .75.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

Result (2026-12-12): field 74 is the combat-record allegiance, the byte SET_ALLEGIANCE writes. `SETRECORD`/`SET` `obj.74 = a` (DS1) now goes through `actions.allegiance_field_actions` → `set_allegiance` (`ChangeEnemyAlly` + the template's `AL<oid>` for every copy), in scripts and dialogs. `todo_summary.py ds1 --top 300`: `no mapping for SETRECORD` 10 → 8, all sites 1,335 → 1,331 (GPL 177@0x046f in D1RG0B.baf and S177BC83 now read `ChangeEnemyAlly("DS214",255)` + `SetGlobal("AL214","GLOBAL",255)`). Scenario `setrecord_allegiance` (Drajian army in D1RG0B: soldier 214 and its clones turn ENEMY): `--prove` main FAIL 1/4, this build PASS 4/4. Field 86 was not mapped here: it is an object's item-record charges (Ruins 1642: charges 3, counted down per rock by GPL 164), used by ~50 TODO sites in GPL 86/124/164/191/198, filed as [gap-field86-object-charges](/tasks/gap-field86-object-charges.md); the other 2 SETRECORD sites left are field 67, filed as [gap-setrecord-field67](/tasks/gap-setrecord-field67.md).
