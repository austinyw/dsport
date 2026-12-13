---
type: task
title: 'Art: pick which free weapon and shield shapes replace the placeholder gear'
description: 'User picks per item (sword, axe, spear, bow, shield) from the art-trial-free-gear sheet (placeholder, KayKit, Quaternius a/b) and says whether to fetch KayKit Fantasy Weapons Bits by hand; then the picks go into render_sprites.py GEAR as imported meshes with the procedural materials.'
status: draft
task_state: done
parent: art-trial-free-gear
priority: 7
size: M
depends_on: []
verify_none: 'proven by pilot scenarios sprite3d_gear, sprite3d_gear_all, sprite3d_gear_ds2 (--ds2) and sprite3d_thrikreen_gear, all passing on the re-rendered D3HM/D3TK BAMs (pilot, not in --gate: they need rendered BAMs)'
touches: [tools/blender/render_sprites.py, tools/blender/free_gear.py, tools/blender/gear_trial.py, tools/blender/render_items.py, art/gear3d, art/items3d, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, gear]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T23:59:00Z
---

# Art: adopt free gear shapes

Follow-up of [art-trial-free-gear](/tasks/art-trial-free-gear.md). Sheet: `work/review/art-trial-free-gear/gear-sheet.png`. Licences: [Free 3D art assets](/reference/free-art-assets.md), "Gear".

## Questions for the user
1. Per item, which column: sword (placeholder / kaykit obsidian / quat_a obsidian / quat_b bone), axe (placeholder / kaykit obsidian / quat_a bone / quat_b double obsidian), spear (placeholder / quat_a obsidian), bow (placeholder / quat_a wooden recurve), shield (placeholder / kaykit wood / quat_a wood + bone rim / quat_b obsidian)? Or a different material per pick.
2. KayKit Fantasy Weapons Bits (the pack the trial was meant to use) needs itch.io's download button, which the unattended worker was not allowed to press. Download it by hand into `extract/art-free/kaykit-weapons/` if its spears and bows should be in the comparison; otherwise the KayKit Adventurers pack stands in.

## Attempts
- 2026-12-12 (unattended worker): claimed after the 2026-12-11 bulk promotion, but neither question has an answer and `extract/art-free/kaykit-weapons/` does not exist; no work done, set back to needs-user. Answer question 1 in this file (and download the pack for question 2 if wanted) before promoting it again.

## Do (after the answers)
- Load the picked meshes in `build_gear` (render_sprites.py) via gear_trial.py's import and fit, with the procedural materials mapped to the role pass (obsidian and bone as `metal`/`minor`, wood as `leather`, as today). The downloads stay in `extract/art-free/` (never committed): the build needs them present, so note them in the build inputs or copy the picked meshes into a committed, CC0-credited folder.
- Rebuild the gear overlays (sprite3d) and run the sprite3d gear scenarios.

## Answers (user, 2026-12-12)
1. Picks: **sword quat_b** (bone), **axe quat_b** (double obsidian), **spear quat_a** (obsidian), **shield quat_b** (obsidian). **bow quat_a** (wooden recurve; the user first said quat_b, but the sheet has no quat_b bow, and on being asked again picked quat_a).
2. KayKit Fantasy Weapons Bits: not needed (no KayKit pick), no download.

## Result (2026-12-12, unattended worker)
Done. The five picks (Quaternius CC0: Sword_b, Axe_Double, Spear, Wooden_Bow, Shield_b) are committed in `art/gear3d/` with `CREDITS.md` (about 340 KB), so renders need no download. `render_sprites.py` `FREE_GEAR` + `free_mesh`: `gear_object` builds the primitive, fits the GLB into its frame (`tools/blender/free_gear.py`, the trial's import/classify/fit moved there; `gear_trial.py` imports it and sets `FREE_GEAR = {}` to keep trialling against the primitives) and re-materials it: obsidian `metal` role, bone `minor`, wood `leather` (`FREE_MATS`), noise/wave grain without grime or paint. The hard-class material keeps the item's material name, so `render_items.py` recolours still apply. Other GEAR items stay primitives.
- Item icons re-rendered (`render_items.py --only sword,axe,spear,bow,shield`, 22 PNGs in `art/items3d`); `--only` used to overwrite `index.json` with just those items, fixed to merge into the existing index.
- Full renders: `--body mpfb` (all gear) -> D3HM, `--body thrikreen --gear weapons` -> D3TK, `sprite3d.py bam` into the worktree's `build/sprite3d/bam`, installed into the DS1 and DS2 builds. Pilot scenarios pass: sprite3d_gear, sprite3d_gear_all, sprite3d_gear_ds2 (--ds2), sprite3d_thrikreen_gear.
- Review sheets (user's eye): `work/review/art-free-gear-adopt/figure-gear-stand.png` (lit renders, 5 items x 5 directions), `item-icons.png`, `ingame-shots.png`.
- FYI: the icon "steel" variant (render_items `VARIANTS`, own colours) is now the item's own Athasian material (bone sword, obsidian axe/spear), so for the sword "steel" and "bone" look alike.
