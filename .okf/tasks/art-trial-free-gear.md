---
type: task
title: 'Art: trial free weapon and shield shapes in place of the placeholder gear'
description: 'Download KayKit Fantasy Weapons Bits (free tier) and the Quaternius Modular Weapons Pack (CC0), re-material the sword, axe, spear, bow and shield shapes as bone/obsidian/wood, and render them on the pilot figure.'
status: draft
task_state: done
verify_none: 'art trial only: standalone Blender trial and sheet scripts, nothing in the build or tests reads them'
parent: art-free-assets-downloads
priority: 7
size: M
depends_on: []
touches: [tools/blender/gear_trial.py, tools/gear_trial_sheet.py, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, gear]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T23:30:00Z
---

# Art: trial the free gear shapes

Approved by the user (2026-12-10) in [art-free-assets-downloads](/tasks/art-free-assets-downloads.md), item 5. Licences and links: [Free 3D art assets](/reference/free-art-assets.md), "Gear".

## Do
- Download into `extract/art-free/<pack>/` (never committed): KayKit Fantasy Weapons Bits free tier, Quaternius Modular Weapons Pack.
- Swap the primitive placeholder sword, axe, spear, bow and shield for these shapes, re-materialed as bone, obsidian or wood (procedural shaders). Slings and Athasian specials stay hand-made.
- Render the pilot figure holding each, beside today's placeholders.

## Done when
A review sheet in `work/review/art-trial-free-gear/` and a `needs-user` follow-up asking the user which shapes to adopt.

## Result
Done 2026-12-11. Sheet: `work/review/art-trial-free-gear/gear-sheet.png` (rows sword, axe, spear, bow, shield; columns placeholder, kaykit, quat_a, quat_b; each stand SW / attack SW / stand E on the MPFB figure; frames and README beside it).
- KayKit Fantasy Weapons Bits was not downloaded: itch.io's free-download POST was refused by the worker's permission classifier. Stand-in: the CC0 KayKit Adventurers Character Pack 1.0 from GitHub, which carries the same style's sword, axes, dagger, shields, staff, crossbow (`extract/art-free/kaykit-adventures/`, licence file kept). It has no spear or bow.
- Quaternius Modular Weapons Pack: its Google Drive download is over quota (as in art-trial-free-creatures), so 11 CC0 Quaternius weapons came from Poly Pizza into `extract/art-free/quaternius-weapons/` (ids in `SOURCES.txt`).
- New `tools/blender/gear_trial.py` imports each model, fits it into the placeholder item's frame (long axis and tip matched, uniform scale), sorts faces into hard / soft / accent (Quaternius material names, else KayKit atlas texel colour) and re-materials them with procedural obsidian, bone and wood; `tools/gear_trial_sheet.py` builds the sheet. Nothing in sprite3d.py / render_sprites.py changed: adoption is the follow-up.
- Seen on the sheet: all fit the fist; KayKit's chunky shapes read best at 60 px/m (an obsidian sword and axe show as clear black silhouettes); Quaternius blades are thin (2-3 px); the Quaternius double axe's head turns face-on in SW; the Quaternius round shield's bone rim reads white-heavy; the Quaternius bow is a real recurve where our placeholder is two sticks.
- Follow-up: [art-free-gear-adopt](/tasks/art-free-gear-adopt.md) (needs-user: which shapes to adopt, and whether to fetch Fantasy Weapons Bits by hand).
