---
type: task
title: 'GemRB: Map::GetLightLevel goes negative (as unsigned) under a night, dusk or dream tint'
description: 'GetLightLevel subtracts the global tint from the lightmap colour without clamping, so dark spots at night, dusk or in dream areas return a negative sum as a huge unsigned. Its only caller, Actor::TryToHide, then gives up to about 2 x skill (after upstream-hide-light-unsigned-wrap) and, in IWD2, a certain first hide.'
status: draft
task_state: proposed
parent: upstream-hide-light-unsigned-wrap
priority: 7
size: S
touches: []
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
