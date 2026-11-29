---
type: task
title: 'TRANSFORM reaches every placed instance'
description: 'REQUEST 9 on a multiply placed object (drummers DS322, DS322_2, DS322_3 in D1RG02) transforms only the instance named DS322.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios/hostile_turn.json]
tags: [translator, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T19:45:00Z
---

# TRANSFORM reaches every placed instance

## Goal
A TRANSFORM of object N replaces every instance of N in the area, as DS does (`0F1C`: each match).

**Result (2026-11-29):** TRANSFORM (`actions.py`) now emits `_who_actions(who, CreateCreatureObjectOffset(cre, Myself, [0.0]))` + `_who_actions(who, DestroySelf())`, so `instances.py` expands both across every placed instance (+1,182 lines) and missing instances are no-ops instead of falling back to `Sender->Pos`. `hostile_turn` expects `!Exists("DS322_2")`, `!Exists("DS322_3")`, and `NumCreature([ENEMY],18)`; 64/64 scenarios pass (`dlint` 0 issues, 0 TOO BIG).

## Context
Found in [TRANSFORM copies keep the template allegiance](/tasks/transform-allegiance.md). D1RG02 places drummer 322 three times (DS322, DS322_2, DS322_3), 323-325 twice or once each ([Translator internals](/translation/translator-internals.md), instance names from `translate/instances.py`). GPL 59 TRANSFORMs `name(-322)` into 248; we emit `CreateCreatureObjectOffset("D1C00248","DS322",[0.0])` + `ActionOverride("DS322",DestroySelf())`, so DS322_2 and DS322_3 keep drumming. The `RANGE(..) < 12` guards are untranslatable and assumed true.

## Approach
Where the area's instance names of N are known (as SET_ALLEGIANCE already expands to DS248_2.._8), emit the create + DestroySelf per instance. Check what the range guard should do once there are several instances (DS tests the range per instance only for the first match).

## Done when
`hostile_turn` expects all drummers gone (`!Exists("DS322_2")`) and the enemy count rises by the extra copies.

## Depends on
- Nothing: this task can start now.
