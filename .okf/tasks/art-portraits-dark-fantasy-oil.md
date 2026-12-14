---
type: task
title: 'Art: convert DS1 and DSO portraits to @dark_fantasy_oil_portrait style'
description: 'Convert all 295 extracted portraits from extract/ds1/img/gpldata/port/ (112) and extract/dso/img/gpldata/port/ (183) into painted portraits under art/portraits/ using art/portraits/dark_fantasy_oil_portrait.md; DS2 is skipped because it is a subset of DSO.'
status: draft
task_state: rejected
priority: 7
size: L
depends_on: []
touches: []
verify_none: 'dev art portraits in art/portraits/, not a game build input'
tags: [art, portraits, gemini-only]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T08:43:00Z
---

# Art: convert DS1 and DSO portraits to `@dark_fantasy_oil_portrait` style

**Opened (user, 2026-12-14):** convert all portraits in `extract/ds1/img/gpldata/port/` and `extract/dso/img/gpldata/port/` using the portrait-specific style guide at `art/portraits/dark_fantasy_oil_portrait.md`. DS2 portraits are intentionally skipped because DS2 is a subset of DSO here.

## Source portraits
- **DS1**: `extract/ds1/img/gpldata/port/` — 112 PNGs (`00001.png`..`00120.png`, all unique)
- **DSO**: `extract/dso/img/gpldata/port/` — 183 PNGs (`00001.png`..`00184.png`, all unique)
- **Total**: 295 unique portraits (0 shared hashes between DS1 and DSO, even though filenames `00001.png`..`00120.png` overlap — keep DS1 and DSO outputs separate, e.g. `art/portraits/ds1/` and `art/portraits/dso/`).

## Approach
1. Read `art/portraits/dark_fantasy_oil_portrait.md` (`@dark_fantasy_oil_portrait`) before generating any portrait.
2. Because this covers 295 portraits, work in manageable batches (or split into atomic per-batch/per-portrait `gemini-only` follow-up tasks as needed).
3. For each source portrait:
   - Upscale the source sprite cleanly (e.g. nearest-neighbor) for visual inspection and as the subject reference.
   - Use `image-generator` (Nano Banana) following every Do/Don't in `art/portraits/dark_fantasy_oil_portrait.md` (broad simplified color planes, long sweeping directional brushwork, economy of detail, unblended impasto highlights, heavy chiaroscuro, raw umber/burnt sienna/weathered ochre/dusty crimson palette, visible coarse canvas tooth, lost-and-found edges, faithful facial features/proportions; no pixel-grid/dither mimicry, no hyper-detailed pores/strands, no clean lineart/airbrushing, no unrequested grit/stubble/scars, no overpronounced lips/philtrum/eyelids, and never copy characters/poses/layouts/labels from a style reference image).
   - Visually inspect each generated portrait against the source and style spec before saving.
4. Save outputs under `art/portraits/ds1/` and `art/portraits/dso/` (gitignored via `.gitignore`) preserving the source portrait IDs (e.g. `art/portraits/ds1/00001.jpg`, `art/portraits/dso/00001.jpg`).

## Done when
- All 112 DS1 portraits (`extract/ds1/img/gpldata/port/`) and all 183 DSO portraits (`extract/dso/img/gpldata/port/`) have converted painted portraits under `art/portraits/ds1/` and `art/portraits/dso/` that pass visual inspection against their sources and `art/portraits/dark_fantasy_oil_portrait.md`.

**Rejected (user, 2026-12-14):** Removed at user request (drop portrait conversion tasks for `extract/dso/img/gpldata/port` and DS1 portraits; keep turnaround-sheet tasks).
