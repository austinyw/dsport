---
type: task
title: 'Rendered sprites: review frames as the game draws them (after the BAM step)'
description: 'Add a preview to sprite3d.py that decodes the BAMs it wrote back to images, so review sheets show the figure as the game draws it (hard alpha edge, 12-shade role ramps recoloured from a CRE palette, shadow slot) next to BG2 sprites at the same zoom, plus one in-game harness shot.'
status: draft
task_state: open
parent: sprite3d-kiln-sheet-fidelity
priority: 5
size: S
depends_on: []
touches: [tools/sprite3d.py]
tags: [art, sprites, blender]
verify_none: 'review tooling; its output is review images'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T00:30:00Z
---

# Rendered sprites: review frames as the game draws them (after the BAM step)

**Opened (user, 2026-12-19).** BG2's figures (`work/review/ie-sprite-scale/ie_vs_ours_x3_tight.png`) get their detail from texture noise, strong light and dark contrast, hard edges and a cast shadow, not geometry: at 61-88 px their models are a handful of blocky shapes. Our thri-kreen draws at 89 px, smooth, evenly lit, soft-edged and shadowless. The user keeps kiln 2 (the sheet-built thri-kreen, [sprite3d-kiln-sheet-fidelity](/tasks/sprite3d-kiln-sheet-fidelity.md)) and asked for these steps in order: game view, lighting and shadow, seams and noise, silhouette, sheet projection.

## Why
Review sheets so far show the raw PNG frames: soft anti-aliased edges, the material colours. The game draws something else: `sprite3d.py bam` keeps pixels at least 50 % opaque (ALPHA_MIN), and a recolourable figure keeps only each pixel's brightness inside its role's 12-shade range, recoloured from the CRE. Every look decision below should be judged on that.

## Do
1. `sprite3d.py preview <bam dir> <out png> [--palette CRE-colours]`: decode the written BAMs (stand d0/d2/d4, a walk and an attack frame), apply a typical PC palette (DS1 pal16 rows, as `apply_pc_figures` does), write 1x and 3x sheets. Include BG2 reference sprites at the same zoom (read from `E:/games/Baldurs Gate 2` at run time, as `tools/ie_area_export.py` reads areas; reference only, never copied into the repo or the game).
2. One in-game shot: a harness scenario step `shot` with the thri-kreen PC standing in a DS1 area (tests/scenarios/pilot/sprite3d_thrikreen_pc.json is the starting point).
3. Sheets for the current scripted thri-kreen and kiln 2 into `work/review/sprite3d-game-view-preview/`.

## Done when
`sprite3d.py preview` exists with a `--selftest` round trip (write a BAM, decode it, same pixels), and the sheets plus the in-game shot are in the review folder.
