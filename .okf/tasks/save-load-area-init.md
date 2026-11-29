---
type: task
title: 'Area init after loading a save'
description: 'Loading a save inside an area does not re-run the init (DS_AREA is saved); check what DS did.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translator, saves]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Area init after loading a save

## Goal
Area-init semantics match DS on load.

Result (2026-11-28): verified in DS1/DS2 `DSUN.EXE` — DS does **not** re-run `MAS <region>` when loading a save (`7155:0DDE(0)` restores the saved trigger table `4356:42CC`, creature scripts `3972:08A6`, GPL globals and ETAB objects `DS:1F72 > 4`; `1587:21DC` skips `region_enter_scripts` `039D:0000` when `DS:1F72 > 4`). `DS_AREA` saved in GemRB `.gam` already matches DS1 on new game, save/load, same-region teleport and cross-region travel; no code fix needed. Documented in [Translator internals](/translation/translator-internals.md) and [Area conversion](/conversion/area-conversion.md).

## Done when
Behaviour documented, and fixed if DS re-ran init on load.

## Depends on
- Nothing: this task can start now.
