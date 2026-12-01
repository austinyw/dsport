---
type: task
title: 'Resting advances the DS clock by DS hours'
description: 'GemRB rest adds 8 IE hours = 36,000 ticks = 1 DS hour on the DS clock timers; DS rest adds 8 DS hours. Long DS waits (GPL 136: 8 h 05 min) need eight rests.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/ds-time-guards.md]
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/build_game.py, tests/scenarios/rest_clock.json, gemrb/override/drmtxt2.2da]
tags: [translator, time, rest]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T18:00:00Z
---

# Resting advances the DS clock by DS hours

## Goal
A rest moves the DS clock timers on as far as a DS rest moves the DS clock (8 DS hours).

**Result (2026-12-01):** done. The global script `BALDUR.baf` (`bafbuild.rest_baf`) moves every running clock timer on by 7 DS hours on the Game's `PartyRested` trigger (rest length is hardcoded in GemRB). Found on the way: every rest with a dream (the `RestParty()` action and the rest button) crashed GemRB, which reads `drmtxt2.2da` without a null check; fixed with an empty `gemrb/override/drmtxt2.2da` ([upstream task](/tasks/drmtxt2-upstream-mr.md)). Scenario `rest_clock`.

## Context
Since ds-time-guards a DS second is 10 GemRB ticks (`core.CLOCK_TICKS`: the DS clock runs 1.5 s a real second on the map, GameTime 15 ticks a real second; [Translator internals](/translation/translator-internals.md)). GemRB's rest adds 8 IE hours (hour = 4,500 ticks), 36,000 ticks = 3,600 DS seconds = 1 DS hour, while the DS rest adds the hours rested × 3,600 seconds (ref/opends chargen-flow.md section 4). Waits measured in DS hours (GPL 136@0x0032, gbignum[4] + 60 × 485: Kurzak's recall) then take eight GemRB rests instead of one.

## Approach
- Native first: check whether GemRB's rest length or the hour size are data (gem-*.ini, `unhardcoded/`, Time settings) so a rest can add 8 DS hours of ticks; else an AfterRest-style script hook (`PartyRested` trigger) that pushes the GB*T* timers back by 7 DS hours ([GemRB reference](/reference/gemrb-reference.md)).
- Changing the day length also changes the IE time of day: check what the port shows for it.

## Done when
A scenario rests once and a timer of 4 DS hours set before has expired.

## Depends on
- [DS time guards as GemRB timers](/tasks/ds-time-guards.md).
