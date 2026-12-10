---
type: task
title: 'Check whether opcode 7 applied through ApplyEffectQueue ever repaints a creature (base vs modified colours)'
description: 'GemRB.ApplyEffect opcode 7 changes the colour stats but not the drawn palettes (body and gear), because effects applied outside RefreshEffects skip pcf_color; find out which colour array the part palettes read after SetAnimationID, whether a stock trigger shows the missed repaint, and whether the gear-palette-shift PR text must stop crediting the items equip effects.'
status: draft
task_state: done
parent: upstream-gear-recolour-refresh
priority: 6
size: S
depends_on: []
touches: [tools/gemrb_gear_colour_bgee_test.py]
tags: [upstream, gemrb, sprites, claude-only]
verify_none: 'investigation on stock BG:EE with the upstream fix build plus a standalone upstream repro tool; no dsport game, scenario or build input changed'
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

## Result (2026-12-10)
Result: the drawn palettes read the **modified** colour stats, so the parent's claim that the items' opcode 7 equip effects colour the gear is right; but the issue/PR texts named the wrong shield (fixed). A stock spell's opcode 7 is not repainted either: it shows only when a stance change rebuilds the body palette; gear parts never until re-equipped. No upstream task filed (outside port scope, see below).

All runs: `tools/gemrb_gear_colour_bgee_test.py D:\Downloads\gemrb\gemrb-build\pr-gear-palette-shift-install <name> "<BG:EE dir>" 50 <mode> [<arg>]` on stock BG:EE (new modes `repoint`, `fxrepoint`, `fxplus`, `fxplusbody`, `spell`, `spellrepoint`; the log now lists the item slots). Comparisons are 3x crops of shot1/shot2 around the actor, plus a count of shot2 actor pixels whose colour never occurs in shot1 (noise ~15-30 px).
- **Which array (Done when 1):** `repoint` nudges only the base hair gradient (colour 6 byte 0, 04 -> 05), which runs `pcf_color` and rebuilds every part palette from `Modified`: sword, shield and helmet unchanged (22 new-colour px, noise). `fxrepoint` (gear opcode 7 gradient 50, then the same nudge): gear turns yellow (265 px). So at shot1 the palettes already show `Modified`, not `BaseStats` (`0ed7631b` vs `1c1c1c1c`: weapon 0x63 vs 0x1c would differ). Code: `CharAnimations::Colors` is a pointer; `SetAnimationID` points it at `BaseStats`, every `pcf_color` (the first `RefreshEffects` runs them all) at `Modified`.
- **Equip effects match:** scan of BG:EE ITM/SPL (chitin + override): `SW1H01` sets 0x10 -> 99 (0x63), `HELM01` 0x30 -> 14 (0x0e), `SHLD03` 0x20 -> 215 (0xd7) = Khalid's modified `IE_METAL_COLOR` 0x0ed7631b. The new slot log: `1:HELM01 2:CHAN04 3:SHLD03 10:SW1H04 11:SW1H01 ... 23:SHLD05 24:HELM01`, equipped weapon slot 11. Khalid already wears HELM01 and SHLD03, so the script's `SHLD05` and second `HELM01` went to the backpack and never drew. Fixed `D:\Downloads\gemrb\pr-text\issue-gear-palette-shift.md` (step 1: his own HELM01/SHLD03 + wielded SW1H01; step 2 names the item per byte) and `pr-gear-palette-shift.md` (test sentence). The script's docstring says the same now. The master-gold vs fix-steel result is unaffected.
- **Stock spell, real path (Done when 2):** spells reach the target by `Projectile` -> `AddAllEffects`, the same direct path as `GemRB.ApplyEffect`.
  - Barkskin (`SPPR202`, on self): only the hair byte changed (04 -> 0x35). Its "all colours" effect uses location 0xFF, which `Actor::SetColor` drops (index 15 > 6) before the shift-15 branch. `SPWI414`, `SPWM108` and `POTN46` also use 0xFF.
  - `SPSD02` (gradient 136 on body and gear bytes): the stats changed, but the spell greys the screen and hides the actor, so it can't be judged.
  - Color Spray (`SPWI105@2`: party member JAHEIR casts it at Khalid with ReallyForceSpellRES): Khalid is drawn in the new green/yellow body colours, so it *looks* like it follows.
  - Why it follows: Color Spray also puts the target to sleep. `fxplusbody State:Helpless,0,1` (body opcode 7 via ApplyEffect, then sleep) turns the fallen body yellow. `body` (the same opcode 7, no sleep) stays unchanged. `fxplus State:Helpless,0,1` (gear opcode 7 + sleep): the body falls but the sword and shield stay steel.
  - `VisualSpellHit` and `PauseTarget` change nothing (24 and 15 px).
  - Cause: on a stance change `CharAnimations::MaybeUpdateMainPalette` finds the stored (recoloured) MAIN palette differs from the new BAM's and calls `SetupColors(MAIN)`, which reads the current `Modified` bytes through the pointer. Gear palettes are only rebuilt when the part is re-equipped (its palette is dropped) or `pcf_color` runs.
- **Minimal repro of the missed repaint:** `... 50 body` (opcode 7 body bytes on a standing actor: stats `...32`, picture unchanged) vs `... 50 fxplusbody State:Helpless,0,1` (same, then a stance change: repainted). Gear: `... 50` (default mode) vs `fxrepoint`.
- **No upstream issue task, by the port-scope rule:** dsport uses opcode 7 only as item equip effects (`tools/items.py:47`). Those are applied inside `RefreshEffects`, so `pcf_color` runs and they show (this task's shot1). No Dark Sun spell recolours. Filing it upstream is the user's call; the repro above is ready. Fact added to `.okf/engine/gemrb-facts.md` (opcode 7 / ApplyEffectQueue entry).
