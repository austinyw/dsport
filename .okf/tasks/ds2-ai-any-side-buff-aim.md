---
type: task
title: 'DS2 AI: an aim rule for any-side buffs (Haste), if a creature should cast them'
description: 'The DSCOMBAT AI never casts an any-side buff (shape O, DS2 Haste 30): DSUN.EXE weighs it 0 and its 480 px circle is wider than a creature''s sight. If new content (adventure series) gives a creature Haste to use, it needs a real aim rule, e.g. cast at an ally with no enemy within Range 30 of it.'
status: draft
task_state: proposed
priority: 8
size: S
parent: ds2-haste-any-side
touches: [tools/dscombat.py]
tags: [ai, spells, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2 AI: an aim rule for any-side buffs

## Context
[ds2-haste-any-side](/tasks/ds2-haste-any-side.md) made Haste hit any side in its circle (DSPO160, Range 30) and made `dscombat.castable()` drop every 'O' spell (`any_side_buff`). The first rule it tried (cast on itself only with no enemy within Range 30) could never fire: the pick starts only on `Detect(NearestEnemyOf(Myself))`, and sight is `VISUAL_RANGE` 28.

## Why
Today it costs nothing: no DS2 set holds Haste and DSUN.EXE weighs it 0. It matters only if new games (the adventure-series plan) want a caster that hastes its side.

## Approach
Cast at an ally of the caster (e.g. `NearestMyGroupOfType` or a LOCALS-picked friend) whose nearest enemy is not within Range 30, or accept hasting distant foes on Hideous only. Needs a port weight and a scenario with a real DSCOMBAT run (as `ds2_haste_ai_never`).

## Done when
A DS2 scenario shows a creature's own DSCOMBAT hasting its side and not the party.
