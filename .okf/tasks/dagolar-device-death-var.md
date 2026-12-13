---
type: task
title: 'Dagolar killed by the Device of Tectuktitlay counts as dead'
description: 'When the Device of Tectuktitlay dissolves Dagolar (DestroySelf), set his death var too, so the Draj rumours and any later check see him dead.'
status: draft
task_state: open
parent: tavern-rumours-quest-state-more
priority: 8
size: S
touches: [tools/translate/actions.py, tests/scenarios]
tags: [content, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Dagolar killed by the Device of Tectuktitlay counts as dead

## Goal
Dagolar (object 26, script name DS26) can die two ways: in combat (GemRB increments `SPRITE_IS_DEADDS26`) or when the party plays the Device of Tectuktitlay (S049B0C1, region 27, `@7335` "A beam of dazzling light strikes Dagolar! He screams and dissolves into a pile of dust"), which the translation renders as `ActionOverride("DS26",DestroySelf())`. DestroySelf sets no death var, so after the device kill Serf's rumours (`rumours.DAGOLAR_ALIVE`, DSRUMDRJ 7/8) still call him alive.

## Justification
Found while giving the Draj rumours quest triggers ([tavern-rumours-quest-state-more](/tasks/tavern-rumours-quest-state-more.md)): DS1 sets no flag on Dagolar's death, so the death var is the only marker, and one of his two deaths leaves it unset.

## Context
- The device's `DestroySelf` sites are in S049B0C1 (and S04873C8, check which of those is Dagolar's death and which a teleport, `@7343` "Dagolar teleports away!").
- Options: translate the GPL that dissolves him as an `IncrementGlobal("SPRITE_IS_DEADDS26","GLOBAL",1)` beside the DestroySelf, or as a Kill. Check the GPL kill command first (`tools/kb.py DestroySelf kill`).

## Done when
A scenario plays the device on Dagolar and then draws DSRUMDRJ without the two Dagolar-alive rumours.
