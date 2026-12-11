---
type: task
title: 'Art 3D: a kit of materials and props for DS terrain'
description: 'A reusable Blender library of materials and props for each DS terrain and scenery class (sand, rock floor, cliff, obsidian, scrub, cactus, walls), so every 3D area shares one look.'
status: draft
task_state: done
priority: 8
size: M
depends_on: []
touches: [tools/blender/, art/]
verify_none: art library only; nothing in the build reads art/area3d yet, and the gate still runs because tools/blender/ is a run tool
tags: [art, areas, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: a kit of materials and props for DS terrain

**Opened (user, 2026-12-11):** part of the 3D art route the user chose (see [area3d-pilot](/tasks/area3d-pilot.md)).

## Why
Without one shared kit, about a hundred areas would each be modelled by hand and drift apart in look.

## Do
- Before starting: ask the user to turn the Blender tools back on (see area3d-pilot).
- List DS1's terrain and scenery classes from the tile and object sets (sand, packed earth, rock floor, cliff face and rim, obsidian, scrub, cactus, bones, city walls and floors), with one sample of each.
- One Blender material per terrain class and one prop per scenery class, in the `art/style.json` palette (sun-bleached ochre, rust, bone, obsidian). CC0 materials and models are fine ([Free 3D art assets](/reference/free-art-assets.md)); NC licences are not (the art ships under CC BY-SA 4.0).
- A contact-sheet render of the kit at the game camera for the user.

## Done when
The kit file is committed under `art/`, the contact sheet is shown to the user, and [area3d-pilot](/tasks/area3d-pilot.md) can use it.

## Result (2026-12-11)
- The user chose headless scripts over turning the Blender tools back on. `tools/blender/area_kit.py` builds `art/area3d/kit.blend` (405 KB): 22 materials and 11 props, all procedural and marked as assets. Classes and colours are in the script's `TERRAIN` table and in [art-tools](/ideas/art-tools.md).
- Surveyed all 32 DS1 areas (a scratch overview sheet), and cropped one sample per class from `work/ds1/merged/areas` to measure its colours.
- Contact sheet at the figures' camera and light (50 degrees, 60 px/m, stretch 1.1, upper-left sun): `D:\Downloads\gemrb\dsport\work\area3d-kit\kit_sheet.png` (1215x1191).
- Checked: a fresh Blender loads the file with `libraries.load(..., assets_only=True)` and lists all 22 `mat_*` and 11 `prop_*` names, which is how the pilot will append them.
- Left for the pilot: the props are simple first shapes (the mesa is a displaced block, the cactus is ribbed cones). The pilot refines whichever the canyon needs, against the real D1RG02 layout.
