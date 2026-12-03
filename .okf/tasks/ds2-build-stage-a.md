---
type: task
title: 'DS2 build: a Stage A and translator run that produce a playable DS2 game'
description: 'Give tools/build_game.py a DS2 mode: extract DS2_DATA, run the translator over the DS2 GPL scripts and areas, and write a DS2 game folder GemRB can start.'
status: draft
task_state: later
priority: 4
size: L
depends_on: [/tasks/phase-5-ds2.md]
touches: [tools/build_game.py, tools/paths.py]
tags: [epic, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: a Stage A and translator run that produce a playable DS2 game

## Goal
`tools/build_game.py` (or a DS2 sibling) builds a DS2 game folder from the user's DS2 install that GemRB starts into the first area.

## Context
- On 2026-12-03 `tools/build_game.py` builds DS1 only; DS2_DATA is read just for the extra portraits and the load screens (`loadui.main(DS2_DATA, ...)`).
- [Phase 5: Dark Sun 2](/tasks/phase-5-ds2.md) is the epic (`later`); this is the build part of it and is too big for one task: split it before starting (Stage A extraction, translator over DS2 GPL, area/ARE conversion, start-up `Start.py`).
- Waiting on it: [ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md) (the INTR lines need a DS2 Stage A to install into).

## Done when
A DS2 build starts a new game in GemRB and a scenario walks the party in the first region.
