---
type: task
title: 'RANGE distance between the party and another object'
description: 'About 150 DS1 sites test RANGE(gname[5], X) < n where the script owner is neither side (and ~20 RANGE(gname[6], gname[7])); IE''s Range() measures only from Myself, so the bodies are skipped. NextTriggerObject(X) may fix it.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/translate/core.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T03:30:00Z
---

# RANGE distance between the party and another object

## Goal
`RANGE(a, b) < n` (and `<=`, `>`, `>=`) translates when neither side is the script's owner, so these handler bodies run instead of being skipped.

## Context
- After [range-placed-object](/tasks/range-placed-object.md), the presence tests (`!= 999`, `< 900`) are handled; what is left is distance (count from a stale main build, 2026-12-01): `RANGE(gname[5], name(-N)) < n` in area scripts ~100 and in info-point/sensor handlers ~50 (e.g. D1RG02 info point 2009, GPL 96@0x081b `RANGE(gname[5], name(-248))`; D1RG0300 GPL 73@0x06c5 `name(-35)`), `RANGE(gname[6], gname[7])` in creature scripts ~20 (DS19.baf GPL 76@0x0082), and a few on gname[8]/[12]/`name(-55)` pairs. Most common bounds: < 20, < 10, < 100, < 15, < 25.
- `core.range_formula`: IE `Range(o, r)` measures from Myself (3 search-map units per DS cell). Recount with `grep -h "RANGE between" work/ds1/src/todo/*.txt` on a fresh build.
- GemRB 0.9.5 has `NextTriggerObject(O)` (GameScript.cpp:1619, ParseBCS.cpp:175): the next trigger is evaluated with O as Sender. `NextTriggerObject("DS248") Range([PC],3n)` could express "a party member is within n cells of 248". Check that our trigger.ids lists it and how it reads in OR blocks; the harness cannot evaluate it in `expect` (DSHarness.py:217: compiled scripts only).
- `gname[5]` in a script is the active party member: `[PC]` (any) vs `Player1` is a choice to note in the result.

## Done when
A scenario shows one such body running only when the party is near the object (e.g. a D1RG02/D1RG03 site), all scenarios pass, and the RANGE TODO count drops by the translated sites.
