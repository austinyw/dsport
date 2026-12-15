---
type: task
title: 'Rendered sprites: grime 0.5 as the default look'
description: 'The user picked grime 0.5 for the rendered figures: make it the default of render_sprites.py --grime, re-render the human and thri-kreen BAMs with it and check them in the sprite3d pilot scenarios.'
status: draft
task_state: open
priority: 7
size: S
parent: sprite3d-sd-textures-judge
depends_on: [/tasks/sprite3d-sd-textures-judge.md]
touches: [tools/blender/render_sprites.py, tests/scenarios/pilot]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-15T00:00:00Z
---

# Rendered sprites: grime 0.5 as the default look

**Opened (user, 2026-12-15):** answer to [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md): grime 0.5, not the SDXL-painted look. The pass itself is from [sprite3d-grime-pass](/tasks/sprite3d-grime-pass.md).

## Do
- `tools/blender/render_sprites.py`: `GRIME = opt('--grime', 0.5)`; update the comment above it and the usage text (0 still turns it off).
- Check what else the new default reaches: `GRIME > 0` also decides the material path near line 818 and whether `grime_attrs` runs, for every body and for the gear renders. Gear overlays must still match the body.
- Re-render the human (`--body mpfb`) and thri-kreen figures and their gear, and rebuild their BAMs (`tools/sprite3d.py bam`). The BAMs stay uncommitted until the user calls a figure final ([sprite3d-build-route](/tasks/sprite3d-build-route.md)).

## Done when
A render with no `--grime` option equals one with `--grime 0.5`, and the sprite3d pilot scenarios (`tests/scenarios/pilot/sprite3d_*.json`) pass with the new BAMs, with shots of both figures.
