---
type: task
title: 'Remaining REQUEST codes'
description: 'Map the other GPL REQUEST codes (rest, activate, set state, coordinate place, set quantity, ...).'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/translate/core.py, tools/translate/driver.py, tools/sprites.py, tools/build_game.py, tests/scenarios/place_effect.json]
tags: [translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Remaining REQUEST codes

## Goal
Each REQUEST code used in DS1 maps to IE actions or is documented as out of scope.

Result (2026-11-27): mapped 15 MOVE_CURSOR (no-op), 16 MUSIC_LEVEL (no-op until [music-and-sound](/tasks/music-and-sound.md)), 1/4 REST_RAISE/REST (`RestParty()`; GemRB has no action that raises the dead), 17 PLACE_OBJECT (one-shot effect BAM `D1E<oid>` played with `CreateVisualEffect`/`CreateVisualEffectObject`: 7 effects). TODOs: talk dialogs 1,311 → 1,139, script dialogs 3,865 → 3,508; PLACE_OBJECT 253 → 13 (computed cell), MUSIC_LEVEL 1,001 → 0, MOVE_CURSOR 56 → 0, REST_RAISE 3 → 0. Scenario `place_effect`. Every other code is mapped elsewhere or has its own task; the table is in [Translator internals](/translation/translator-internals.md) ("REQUEST codes").

## Context
Code table: `ref/opends/tools/gpl-disasm/syms/requests.toml` and gpl-vm.md (0x22 Request).

## Done when
The "other REQUEST codes" TODO group is gone or explained.

## Depends on
- Nothing: this task can start now.
