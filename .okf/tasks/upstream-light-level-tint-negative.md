---
type: task
title: 'GemRB: Map::GetLightLevel goes negative (as unsigned) under a night, dusk or dream tint'
description: 'GetLightLevel subtracts the global tint from the lightmap colour without clamping, so dark spots at night, dusk or in dream areas return a negative sum as a huge unsigned. Its only caller, Actor::TryToHide, then gives up to about 2 x skill (after upstream-hide-light-unsigned-wrap) and, in IWD2, a certain first hide.'
status: draft
task_state: done
parent: upstream-hide-light-unsigned-wrap
priority: 7
size: S
touches: []
verify_none: decision only (no PR); no game file, tool or scenario changes
tags: [upstream, thief, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T16:30:00Z
---

# GemRB: Map::GetLightLevel goes negative under a tint

## Found (upstream-hide-light-unsigned-wrap, `/code-review medium`, 2026-12-12; read, not yet run)
- upstream `core/Map.cpp` `Map::GetLightLevel` (`:3415-3424`, documented "[0-100]"): with a global tint (`Game::GetGlobalTint`: NightTint/DuskTint in AT_OUTDOOR|AT_DAYNIGHT areas, DreamTint in AF_DREAM areas) it returns `((c.r - tint->r) * 114 + (c.g - tint->g) * 587 + (c.b - tint->b) * 299) / 2550`, negative for a lightmap pixel darker than the tint, returned as `unsigned int`. Its only caller is `Actor::TryToHide`.
- After PR `pr-hide-light-unsigned-wrap` (signed `lightness`) such a spot gives a light bonus beyond the lightmap curve: about 1.78 x skill on a (100,100,100) pixel under DreamTint, about 2 x at (0,0,0) under NightTint (review arithmetic, not run).
- IWD2 (`third`) first hide: `chance = skill - (lightness * hideMod * skill) / 10000 + 10` mixes the negative int with the unsigned skill and wraps, so the hide always succeeds.
- Not in this task's scope, seen in the same review: `TryToHide` does not return after `HideFailed(this, 1)` (seen by an enemy), so a watched non-shadowdancer can still hide; and GetLightLevel weights R 114 / B 299 (Rec.601 has them the other way round; `ref_lightness` 43 matches the swapped weights). Both need the original engine's behaviour before any change.

## Do
- Port scope (memory "Upstream: port scope only"): only worth a PR if the port's thieves hide in tinted areas (outdoor day/night areas at night or dusk). Check that first; otherwise record a decision not to.
- If in scope: prove it on a stock BG2 outdoor area at night (a dark lightmap spot, low-skill thief), then clamp the result to 0-100 in `GetLightLevel` (its documented range), one commit, same workflow as upstream-hide-light-unsigned-wrap.

## Done when
An upstream PR (work task + `-submit` task) or a recorded decision not to.

## Result (2026-12-12): decision, no upstream PR
Out of port scope (memory "Upstream: port scope only"): no Dark Sun area ever has a global tint, so `GetLightLevel` never subtracts one in the port.
- Engine (ship tree `core/Game.cpp:2220-2237` `Game::GetGlobalTint`): DreamTint only with `AF_DREAM` (8) in the area flags; Night/DuskTint only with `AT_OUTDOOR|AT_DAYNIGHT` (1|2) and no `AT_EXTENDED_NIGHT`, or `AT_PST_DAYNIGHT` (0x400) with PST state flags; weather tint also needs `AT_OUTDOOR`.
- Port areas: `tools/ie/formats.py:172` defaults `area_type` to `AT_CITY|AT_CAN_REST_INDOORS` (0x88) and `flags` to 0; `build_game.py:223` only clears 0x80. All 173 area sources (`grep -hE '^(area_type|flags):' work/ds{1,2}/src/areas/*.yaml | sort | uniq -c`): 141 x `area_type: 136`, 32 x `area_type: 8`, 173 x `flags: 0`. No port tool or translated script sets area flags or type at runtime (grep of `tools/` for SetAreaFlags/SetAreaType/ChangeAreaFlags/AreaType: only the upstream test `gemrb_rest_dream_test.py`).
- So `GetGlobalTint` returns nullptr in every port area and `GetLightLevel` returns the plain lightmap value (0-100). Reconsider only if a port area ever gets `AT_OUTDOOR|AT_DAYNIGHT` or `AF_DREAM`.
