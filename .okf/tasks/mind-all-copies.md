---
type: task
title: 'Mind change on every copy of an object'
description: 'SETRECORD obj(n).75 maps to ForceAIScript("...","DSn",7), which reaches one object of the name; TRANSFORM/CLONE copies keep their old AI script.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/setrecord-disposition.md]
touches: [tools/translate/actions.py, tools/translate/bafbuild.py]
tags: [actions, ai, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Mind change on every copy of an object

## Goal
A mind change (`obj.75 = v`) on a template object (`ctx.templates`: copied by TRANSFORM/CLONE) reaches every copy, as SET_ALLEGIANCE does since [transform-allegiance](/tasks/transform-allegiance.md).

## Context
- [Allegiance and hostility](/gameplay/allegiance-hostility.md) "Mind" and "Allegiance of copies": `set_allegiance` writes `AL<oid>` and `bafbuild.allegiance_blocks` applies it per instance in the template's CRE script. The same pattern fits the mind: a GLOBAL `MD<oid>` and a per-instance block that runs `ChangeAIScript(<script>,7)` once.
- First check whether DS sets a copy's mind at all: SETRECORD writes the combat record of one object (index by id?), so copies may not share it (yuan-ti `GameWorld.Mind`, `GplMachine` SETRECORD).
- Sites: GPL 171 (152, 214 copied by CLONE; value 9 = fight, a no-op on mind 2), GPL 172 (`.75 = 8` on 203, 214 and the CLONE copy in gname[12]).

## Done when
Either copies follow the change (a scenario with a cloned object standing by after `.75 = 8`) or the task records why DS does not change copies.
