---
type: task
title: 'Check whether opcode 7 applied through ApplyEffectQueue ever repaints a creature (base vs modified colours)'
description: 'GemRB.ApplyEffect opcode 7 changes the colour stats but not the drawn palettes (body and gear), because effects applied outside RefreshEffects skip pcf_color; find out which colour array the part palettes read after SetAnimationID, whether a stock trigger shows the missed repaint, and whether the gear-palette-shift PR text must stop crediting the items equip effects.'
status: draft
task_state: proposed
parent: upstream-gear-recolour-refresh
priority: 6
size: S
depends_on: []
touches: [tools/gemrb_gear_colour_bgee_test.py]
tags: [upstream, gemrb, sprites, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Check whether opcode 7 applied through ApplyEffectQueue ever repaints a creature

## Context
- [upstream-gear-recolour-refresh](/tasks/upstream-gear-recolour-refresh.md) (Result): on stock BG:EE with the gear fix build, `GemRB.ApplyEffect` opcode 7 on the body or gear bytes changes the modified colour stats but not the screen; `GemRB.SetPlayerStat` on the base colours repaints at once. Upstream FIXME `core/Interface.cpp:3694-3696` (upstream/master 2ef491df3): `ApplyEffectQueue` applies effects outside `Actor::RefreshEffects`, so pcfs may not run; `Actor::SetColor` writes `Modified` directly and the next refresh sees no change, so `pcf_color` -> `CharAnimations::SetColors` never runs.
- From reading only: `Actor::SetAnimationID` calls `anims->SetColors(&BaseStats[IE_COLORS])`, so the part palettes may read the base stats until a `pcf_color` runs. Base stats for Khalid: `1c1c1c1c 18181818 ...` (all four bytes equal); modified after the stock items' equip effects: `0ed7631b ca181818 ...`.
- The parent fix [upstream-gear-palette-shift](/tasks/upstream-gear-palette-shift.md) still shows (master gold vs fix steel), but its texts (`D:\Downloads\gemrb\pr-text\issue-gear-palette-shift.md`, `pr-gear-palette-shift.md`) say the items' opcode 7 equip effects set the gear bytes; if the palettes read the base stats, that is wrong and must be fixed before [upstream-gear-palette-shift-submit](/tasks/upstream-gear-palette-shift-submit.md).
- Repro: `tools/gemrb_gear_colour_bgee_test.py <install> <name> "<BG:EE dir>" 1 late|early|body|base` (decimal gradient; logs base and modified colour stats).

## Done when
- Which array the drawn part palettes read at the parent's shot1 (base or modified) is shown, e.g. with a CRE or SetPlayerStat change that differs between the two, and the parent's PR and issue texts are corrected if needed.
- A stock trigger (a spell or a mid-game equip carrying opcode 7) is tried through the real path: if the colours do not follow, a minimal repro and a proposed upstream issue task; if they do, why `ApplyEffect` differs.
