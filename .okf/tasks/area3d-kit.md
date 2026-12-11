---
type: task
title: 'Art 3D: a kit of materials and props for DS terrain'
description: 'A reusable Blender library of materials and props for each DS terrain and scenery class (sand, rock floor, cliff, obsidian, scrub, cactus, walls), so every 3D area shares one look.'
status: draft
task_state: open
priority: 8
size: M
depends_on: []
touches: [tools/blender/, art/]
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
