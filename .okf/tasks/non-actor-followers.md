---
type: task
title: 'Followers that are no actor'
description: 'Five objects (140, 144, 195, 209, 232) receive FOLLOW/GO orders but are no placed or created actor, so they get no follow loop: find out what they are and give them one.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/movement-orders.md]
touches: [tools/translate/bafbuild.py, tools/translate/driver.py]
tags: [translator, objects, movement]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T14:30:00Z
---

# Followers that are no actor

## Goal
Every object the scripts order to FOLLOW gets the follow loop in its own script, so it keeps following instead of walking to the party once.

Result (2026-11-27): 140, 209 and 232 are CLONE/TRANSFORM creatures that the follow check missed (it used the actor set from before the handlers ran); they follow now (scenario `follow_clone`). 195 and 144 stay TODO with a reason: no translated script creates them (details in [Translator internals](/translation/translator-internals.md)). Follow-up: [creature-handler-hosts](/tasks/creature-handler-hosts.md).

## Context
[Movement orders](/tasks/movement-orders.md) maps FOLLOW to `MoveToObject` plus a follow loop that `bafbuild.follow_blocks` writes into the follower's DS<oid>.baf. That needs the follower to be an actor (`actors` in `bafbuild.translate_inits`: objects placed in an area, plus `ctx.creatures` from CLONE/TRANSFORM). Five followers are neither; each gets a TODO line `follow: GPL FOLLOW object N -- the follower is no actor` in `todo/todo_rgnFF.txt`. They come from story scripts, e.g. `FOLLOW(gname[5], name(-144))` in GPL 193/197 and `GO(gname[5], name(-140))` in GPL 217. Read [Translator internals](/translation/translator-internals.md) (order actions).

## Approach
- For each of 140, 144, 195, 209, 232: find how DS brings it into play (placed in a region the build skips, moved in from region 255 (`ctx.returning`), created by a REQUEST the translator does not record, or a party NPC).
- Make the build treat it as an actor (CRE with the DS<oid> script) where it really is a creature, or record why it can't be.
- `MoveToObject` itself already runs, so the first walk works today. Only the lasting follow is missing.

## Done when
The `no actor` follow TODOs are gone or each one has a recorded reason; a scenario shows one of these objects following the party across several moves.

## Depends on
- [Movement orders](/tasks/movement-orders.md) (done).
