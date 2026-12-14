---
type: task
title: 'Art 3D: render portraits from the NPCs'' MPFB heads'
description: 'Render dialog and party portraits from MakeHuman (MPFB) heads at a portrait camera, matched to each DS portrait''s look, so portraits fit the rendered figures.'
status: draft
task_state: rejected
priority: 8
size: M
depends_on: []
touches: [tools/blender/portrait_render.py, art/portraits3d/, tools/actors.py]
tags: [art, portraits, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: render portraits from the NPCs' MPFB heads

**Opened (user, 2026-12-11):** part of the 3D art route the user chose (see [area3d-pilot](/tasks/area3d-pilot.md)); upscaling failed worst on portraits (ESRGAN changed faces, the pixel scalers looked like enlarged pixels).

## Do
- Blender runs headless, no Blender MCP or kiln (see [area3d-pilot](/tasks/area3d-pilot.md)).
- For each DS1 PORT face (112, `extract/ds1/img/gpldata/port/`): an MPFB head matched by eye (age, build, hair, skin, headband or jewellery), rendered at a fixed portrait camera with `art/style.json` light; thri-kreen and other non-humans from their own models.
- Start with the six faces of the upscale sheets; show the user before doing the rest.
- Commit the renders under `art/` and have the portrait step (`actors.set_portraits` and the party portraits) use them.

## Done when
The user approves the first six, all portraits are rendered, the build uses them, and the gate passes.

**Rejected (user, 2026-12-14):** Removed at user request alongside [art-portraits-dark-fantasy-oil](/tasks/art-portraits-dark-fantasy-oil.md).
