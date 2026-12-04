---
type: task
title: 'Rendered sprites: match the camera to DS1''s perspective'
description: 'Check the render camera (orthographic, 45 degrees down, 62 px/m) against the perspective and scale of DS1''s area art and figures, and adjust it so rendered creatures sit naturally in the converted areas.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, camera, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: match the camera to DS1's perspective

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
Rendered figures look like they stand in the DS1 areas: same view angle as the area art, same scale as doors, walls and the original figures.

## Notes
- The pilot camera: orthographic, 45 degrees below the horizon, looking from the south, 62 px per metre (a 1.8 m figure is about 80 px, the current DS human PC 78 px). The GemRB wiki's IE value is X 45, Y 0, Z 45, i.e. also looking down a diagonal of the world grid; DS1's areas may use a different elevation (a steeper top-down 3/4 view) and a different ground axis.
- Measure from the converted areas: the visible top vs. front faces of walls and doors, the foreshortening of round objects (wells, pillars, the selection circles), and the original figures' proportions (`tools/sprites.py`, 3x upscaled). Compare in game side by side (a scenario that places a rendered figure next to DS figures and walls).
- Light direction: the pilot lights from the upper left; check the area art's shading.

## Done when
The camera elevation, scale and light are set from these measurements (values recorded with how they were measured), and side-by-side shots look consistent to the user.

## Measurements (2026-12-03, on `work/ds1/src/areas/D1RG02.png`, 3x area pixels)
- **Ground axis:** DS1 tiles are square (16x16 DS px), cliff edges run horizontally and show only their south faces: the view looks straight from the south along the world grid, not down the IE diagonal. The pilot camera already did this (world -Y = screen down); kept.
- **Elevation:** the two painted stone rings on the ground (area px ~(2520,2820) and ~(4260,1140)) measure about 255x195 and 195x155 px by eye (outer edge), height/width ~0.77 = sin(elev), so **50 degrees** below the horizon (45 gives 0.71). A colour-mask bounding box gave 0.86-0.92, but it caught the stones' own upright height; the outer-edge reading is the one used. Caveat: 1993 pixel art is not a true orthographic projection, so this is the ground foreshortening only.
- **Scale:** **68 px/m** keeps a 1.8 m figure at 1.8 x 68 x cos 50 = 79 px, the DS human PC's 78 px. Rendered `stand` bounding boxes: 86/91/94 px tall (S/W/N, incl. sword), 40 px wide at S; the old 45/62 camera gave 85/89/88 tall, 36 wide. So height matches; the figure is about 10% wider (vertical:horizontal 0.64 vs 0.71). If it reads squat next to DS figures, the fix is a vertical stretch (Blender `pixel_aspect`) rather than a different elevation, since DS art draws figures less foreshortened than its ground.
- **Light:** DS1 boulders (D1RG02 ~(1100,1330)) and the ruined statue (~(4100,2900)) are lit from the upper left, dark on the right: the pilot's sun is kept.
- Feet anchor at 256 px frames is now (128, 161).
- **In game (2026-12-03):** re-rendered all 408 frames at 50/68, `sprite3d.py bam` + `install`, `sprite3d_pilot` passes in D1RG1A (only the known STON10L warning); the mannequin stands between the DS party figures at about their height. Shots and an old (45/62) vs new (50/68) `stand` sheet (S, W, N, E; left of each pair old): `D:\Downloads\gemrb\dsport\work\review\sprite3d-camera-angle\` (outside git; the run is reproducible with the steps in [sprite-3d-pilot](/tasks/sprite-3d-pilot.md)).

## Commands for the user (PowerShell)
The old/new comparison sheet, then the folder with the in-game shots:
```
Invoke-Item "D:\Downloads\gemrb\dsport\work\review\sprite3d-camera-angle\stand_45-62_vs_50-68.png"
Invoke-Item "D:\Downloads\gemrb\dsport\work\review\sprite3d-camera-angle"
```

## User answer (2026-12-03)
Keep 50 degrees / 68 px/m and **stretch the figures taller** (they read ~10% wide at the same height). Applied by [sprite3d-camera-signoff](/tasks/sprite3d-camera-signoff.md) (2026-12-04): stretch 1.1, ppm trimmed to 60 so `stand` stays ~79 px.

## Needs the user (answered above)
- Look at the shots and `stand_45-62_vs_50-68.png`: does the 50 degree / 68 px/m figure sit naturally next to the DS figures and walls? Answer one of: keep it; go back to 45/62; or keep 50 but stretch figures vertically (they are ~10% wider for the same height). The follow-up [sprite3d-camera-signoff](/tasks/sprite3d-camera-signoff.md) applies the answer.
