---
type: task
title: 'Rendered sprites: kiln 2 becomes the game''s thri-kreen figure'
description: 'Make the sheet-built kiln 2 thri-kreen (tools/blender/kiln_sheet.py) a render_sprites.py figure of its own, render its full set with weapons, and point the thri-kreen entry of gemrb/sprite3d.json at it in place of the scripted figure.'
status: draft
task_state: open
parent: sprite3d-kiln-sheet-fidelity
priority: 5
size: S
depends_on: []
touches: [tools/blender/render_sprites.py, tools/blender/kiln_sheet.py, gemrb/sprite3d.json]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T00:30:00Z
---

# Rendered sprites: kiln 2 becomes the game's thri-kreen figure

**Opened (user, 2026-12-19).** BG2's figures (`work/review/ie-sprite-scale/ie_vs_ours_x3_tight.png`) get their detail from texture noise, strong light and dark contrast, hard edges and a cast shadow, not geometry: at 61-88 px their models are a handful of blocky shapes. Our thri-kreen draws at 89 px, smooth, evenly lit, soft-edged and shadowless. The user keeps kiln 2 (the sheet-built thri-kreen, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)) and asked for these steps in order: game view, lighting and shadow, seams and noise, silhouette, sheet projection.

## Why
User decision (2026-12-19): keep kiln 2 as the thri-kreen. It is an exception to [sprite3d-kiln-route-choice](/tasks/sprite3d-kiln-route-choice.md) answer 1 (no kiln for figures): this one figure stays, no new kiln figures. Today kiln 2 only renders through `kiln_sheet.py render`, which patches render_sprites.py at run time (LEG, build_figure).

## Do
1. Give render_sprites.py a `--body sheetkreen` that builds kiln 2 (import its volumes, rigid parts and SHEET_LEG from kiln_sheet.py, or move them), with LEG taken per figure instead of patched. Keep the walk's foot fix (the foot bone points -Y).
2. Render every sequence with `--gear weapons` (thri-kreen wear no shield or helmet), check the two-handed grips (GRIP lines) and the weapon overlays.
3. Point sprite3d.json's thri-kreen entry at the new frames; build DS1 and run `sprite3d_thrikreen_pc` plus the gate.

## Done when
`render_sprites.py --body sheetkreen` renders every sequence, sprite3d.json uses it, the thri-kreen PC scenario passes, and a contact sheet (`sprite3d.py sheet`) is in `work/review/sprite3d-thrikreen-kiln2-adopt/`.

## Verify
- `tests/scenarios/pilot/sprite3d_thrikreen_pc.json` passes on the new BAMs.
