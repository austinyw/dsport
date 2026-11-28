---
type: task
title: 'Handlers of creatures made by handlers'
description: 'translate_inits fixes its actor set before the handler loop, so a handler owned by a creature that a later handler CLONEs/TRANSFORMs may be hosted on the area instead of the creature: check and fix.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/non-actor-followers.md]
touches: [tools/translate/bafbuild.py, tests/scenarios/follow_clone.json]
tags: [translator, objects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T19:00:00Z
---

# Handlers of creatures made by handlers

## Goal
Every object-trigger handler of a creature that exists only through CLONE/TRANSFORM runs in that creature's DS<oid> script, wherever the CLONE/TRANSFORM was translated.

Result (2026-11-27): 20 handlers of 12 objects were hosted on the area; translate_inits now reads the creature set live and redoes late area-hosted handlers as actor (items excluded). Build check prints 0; follow_clone clears 232's trigger vars (its greeting now fires). Full suite 43/43.

## Context
`bafbuild.translate_inits` builds `actors` (placed objects plus `ctx.creatures`) once, before the handler loop. Handlers record more creatures (`ctx.creature`), but `host = 'actor' if oid in actors else 'area'` still reads the old set. [Followers that are no actor](/tasks/non-actor-followers.md) fixed only the follow check. See [Translator internals](/translation/translator-internals.md) (order actions).

## Approach
- Count handlers whose owner joins `ctx.creatures` only during the loop (e.g. 209, 232 in region 255).
- Recompute `actors` inside the loop; a handler already hosted on the area would need redoing, so check the order first.

## Done when
No handler of a creature in `ctx.creatures` is hosted on the area (a build check or a count in the TODO report), and all scenarios pass.

## Depends on
- [Followers that are no actor](/tasks/non-actor-followers.md).
