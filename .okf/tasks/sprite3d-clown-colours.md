---
type: task
title: 'Rendered sprites: recolourable clothing (clown-colour palette ranges)'
description: 'Render each material of a 3D-rendered figure as a 12-shade luminance gradient into the IE palette ranges (metal, minor, major, skin, leather, armor, hair), so PCs keep their colour choices and CREs their colours.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py, tools/sprite3d.py, gemrb/sprite3d.json, tests/scenarios/pilot/sprite3d_clown.json]
tags: [art, sprites, blender, palette, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: recolourable clothing (clown-colour palette ranges)

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
A rendered figure's BAMs use the IE clown-colour layout, so GemRB recolours them from the CRE's (or the PC's) 7 colour stats.

**Result (2026-12-03):** done. The render adds a Workbench flat role pass (`<frame>_id.png`); `sprite3d.py bam` puts each pixel in its role's range by stretched lit luminance; `gemrb/sprite3d.json` PALETTE is now 0. The engine's ranges start at index 4, not 2 (the Facts below follow the wiki; [the asset reference](/reference/gemrb-asset-creation.md) now has the engine layout). `tests/scenarios/pilot/sprite3d_clown.json` passes and its shots show the tunic and skin recolour after `SetPlayerStat` 210/211; `sprite3d_pilot` still passes. Follow-up: [sprite3d-role-regions](/tasks/sprite3d-role-regions.md).

## Facts
- Layout ([GemRB asset creation notes](/reference/gemrb-asset-creation.md)): index 0 transparent, 1 shadow, then 12 entries each for metal (2-13), minor (14-25), major (26-37), skin (38-49), leather (50-61), armor (62-73), hair (74-85); the rest is ignored. The hue does not matter, only the luminance order within each range; gradients are combined with the area lightmap.
- The pilot (`tools/sprite3d.py`) quantizes one free palette from all frames: replace that for figures that should recolour.

## Steps
1. In the render, tag each material with its colour role (skin, major = tunic, minor, leather = belt/boots, metal = sword, hair) and render a second pass per frame that says which role each pixel has (e.g. an emission/ID pass or flat-colour material override), besides the lit pass for luminance.
2. In `sprite3d.py`, map each pixel to its role's range by luminance (12 steps, darkest to lightest as GemRB's gradients expect: check `pal16.bmp`/`clowncol.2da` ordering), and write the fixed range palette.
3. avatars.2da PALETTE column and the CRE colour stats: check what TYPE 9 needs to recolour (CharAnimations palette handling for MMR types).
4. Scenario: Player1 polymorphed into the figure, `SetPlayerStat` major/skin colours changed, shots show the change.

## Done when
Changing a PC's major and skin colour recolours the rendered figure in game (shots), and the pilot figure still reads well.
