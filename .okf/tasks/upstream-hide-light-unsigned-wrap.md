---
type: task
title: 'GemRB: hiding on a spot darker than 43 always succeeds (unsigned wrap in TryToHide)'
description: 'Actor::TryToHide computes light_diff and chance in ieDword: below lightness 43 (lightness - ref_lightness) wraps, so the chance is about 10^7 and any thief hides there whatever the skill. Port stealth (thief-stealth-mode) inherits it.'
status: draft
task_state: proposed
parent: thief-stealth-mode
priority: 6
size: S
touches: []
tags: [upstream, thief, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T17:00:00Z
---

# GemRB: hiding on a dark spot always succeeds (unsigned wrap in TryToHide)

## Found (thief-stealth-mode, 2026-12-11; read, not yet run)
- ship `core/Scriptable/Actor.cpp` `Actor::TryToHide` (`:11032-11033`; master has the same two lines): `ieDword light_diff = int((lightness - ref_lightness) * 100 / (100 - ref_lightness)) / 2; ieDword chance = (100 - light_diff) * skill / 100;` with `lightness`, `ref_lightness` (43) and `skill` unsigned.
- For lightness < 43 the subtraction wraps; the same 32-bit arithmetic gives chance 24865823 at lightness 0 and skill 162 (and 10549317 for skill 200, 31647168 for skill 30): every d100 roll passes. At 43 and above it is sane (skill 162: 162 at 43, 139 at 60, 81 at 100).
- Darker should help a thief, but not to a certainty whatever the skill.

## Do
- Prove it on a stock game first (memory "Upstream: verify for real"): a thief with low Hide in Shadows in a dark spot of a BG2 area hides every time; then the fix (signed arithmetic, chance clamped to 0-100 or the intended curve).
- Port scope check (memory "Upstream: port scope only"): the port's thieves hide through this code, so it applies; the user decides whether it is worth a PR.

## Done when
An upstream PR (work task + `-submit` task per the upstream workflow) or a recorded decision not to.
