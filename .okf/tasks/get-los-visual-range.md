---
type: task
title: 'GET_LOS / INLOS sight beyond a creature''s GemRB visual range, and the 7 non-owner GET_LOS sites'
description: 'GemRB''s See() caps the distance at the sender''s visual range (under 12 DS cells for the Wind Druid), so GET_LOS(a, b, r) and the INLOS sight guards with r of 12 to 20 cells fire later than in DS; 7 GET_LOS sites with neither side the owner stay TODO.'
status: draft
task_state: proposed
parent: gap-cond-get-los
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T13:40:00Z
---

# GET_LOS beyond the GemRB visual range

## Context
- [gap-cond-get-los](/tasks/gap-cond-get-los.md) translates `GET_LOS(a, b, r)` to `See(X)` + `Range(X, 3r)` (translator-internals "Line of sight"). GemRB 0.9.5 `CanSee` (GSUtils.cpp) checks `WithinRange(target, Sender->Pos, snd->GetVisualRange())` before the LOS test, for `See` and `LOS` alike.
- Measured on the live DS1 game (gemrb-live, D1RG1C, DS6 at 720,288): Player1 at (1300,300): `Range(Player1,45)` 1, `See(Player1)` 0; at (1000,300): `See(Player1)` 1. DS ranges in GET_LOS and CREATE_INLOS_TRIGGER go up to 20 cells (GPL 71 `GET_LOS(gname[5], name(-32), 20)`), so those fire only once the party is inside the visual range.
- 7 TODO lines left: `RANGE between objects the owner is not one of: GET_LOS(gname[5], name(-198), 6)` (DS202, 4), `name(-144), 10` (2), `GET_LOS(gname[7], name(-215), 7)` (DS215, 1); `mirror_formula` returns None for them (no mirror registered for a GET_LOS key).
- The 16 `GET_LOS(gname[12], ..) == 0 && ..` lines (GPL 137@0x10bc) belong to [gap-cond-other1-runtime](/tasks/gap-cond-other1-runtime.md).

## Approach
1. Find what sets the visual range of a DS creature (CRE / `VISUALRANGE` stat, or a game-wide default) and whether raising it to 20 cells has side effects (combat target pick, `SeeAnyOne` stealth lock).
2. If it can't be raised: weigh dropping `See` for ranges beyond the visual range (open sight is the common case outdoors) against keeping it.
3. Register GET_LOS keys in `driver.range_mirrors` so the 7 non-owner sites get a mirror global (a distance test, as RANGE).

## Justification
Greetings and ambushes keyed to a 12-20 cell sight range start late or not at all in the port; the measurement above shows the gap is real, not theoretical.

## Done when
A scenario where a creature reacts to the party at a range beyond its current visual range passes, and the 7 non-owner GET_LOS TODOs are gone (or each has a recorded reason).
