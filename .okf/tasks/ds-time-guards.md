---
type: task
title: 'DS time guards as GemRB timers'
description: 'Handlers that wait on the DS clock (gname[9], e.g. 248 attacks 30 DS seconds after its warning) now wait forever (bafbuild.clock_wait): translate them to GemRB global timers.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/runtime-other-register.md]
touches: [tools/translate/bafbuild.py, tools/translate/core.py, tools/translate/dlgbuild.py, tools/translate/driver.py, tests/scenarios/clock_guard.json]
tags: [translator, time]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T18:00:00Z
---

# DS time guards as GemRB timers

## Goal
Translate the DS clock pattern: a handler stores the time (`gbignum[k] = gname[9] / c`) and a later handler exits while `(gbignum[k] + n) > gname[9] / c`.

Result (2026-11-28): every `v = gname[9] / d + c` SET becomes one `SetGlobalTimer` per offset the game compares v with, each test a `GlobalTimerNotExpired` on its timer (core.CLOCK, [Translator internals](/translation/translator-internals.md)); unparenthesised `cmp / d` chains fold as GPL evaluates them. 248 says "did not heed" and turns hostile 20 real seconds (30 DS seconds) after "I will leave": scenario `clock_guard`. DS1 clock TODOs 118 -> 3 (runtime divisor, GPL 206), "condition on the time" 10 -> 1; 56/56 scenarios.

## Context
gname[9] is the DS time register ([Translator internals](/translation/translator-internals.md), object registers). It is not translated. Since runtime-other-register, an `IF` on it whose body is `EXIT_GPL` is taken as true (`bafbuild.clock_wait`, 9 sites in todo_*.txt, "condition on the time"), so those handlers never act. Example: GPL 96@0x00ad/0x00ce, object 248 in D1RG02 ("You were told to leave and you did not heed!", 30 DS minutes after its warning; scenario `move_trigger` walks past it).

## Approach
- Native first: GemRB `SetGlobalTimer(name, area, seconds)` / `GlobalTimerExpired`/`GlobalTimerNotExpired` ([GemRB reference](/reference/gemrb-reference.md)). Find how DS minutes map to game seconds (DS clock units, ref/opends).
- The SET of `gbignum[k] = gname[9] / c` becomes SetGlobalTimer; the guard becomes `!GlobalTimerExpired`.

## Done when
248's attack handler waits the right time and then fires (scenario), and the "condition on the time" TODOs drop.

## Depends on
- [OTHER register set at runtime](/tasks/runtime-other-register.md).
