---
type: task
title: 'Art: pick which free weapon and shield shapes replace the placeholder gear'
description: 'User picks per item (sword, axe, spear, bow, shield) from the art-trial-free-gear sheet (placeholder, KayKit, Quaternius a/b) and says whether to fetch KayKit Fantasy Weapons Bits by hand; then the picks go into render_sprites.py GEAR as imported meshes with the procedural materials.'
status: draft
task_state: in-progress
parent: art-trial-free-gear
priority: 7
size: M
depends_on: []
touches: [tools/blender/render_sprites.py, tools/blender/free_gear.py, tools/blender/gear_trial.py, tools/blender/render_items.py, art/gear3d, art/items3d, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, gear, needs-user]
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
