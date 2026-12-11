---
type: task
title: 'DS1 areas: the canyon/cliff edge pieces are drawn upside down'
description: 'The rim pieces along canyon and cliff edges in DS1 areas (seen on D1RG02) are still upside down after image-orientation-by-encoding; find which chunk type they come from, flip it by the right rule, and prove it with a before/after shot.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/dsimg.py, tools/region.py, tools/rgn2area.py]
verify_none: area art orientation; no scenario sees wall pixels, proven by the before/after shots in work/ds1-canyon-edges for the user
tags: [ds1, art, areas, bug]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS1 areas: the canyon/cliff edge pieces are drawn upside down

**Opened (user, 2026-12-11):** looking at the SDXL trial of a D1RG02 crop (`build/art-trial/sdxl_output.png`, made from `work/ds1/merged/areas/D1RG02.png`): "the edges of the canyon are STILL upside-down".

## Context
- [image-orientation-by-encoding](/tasks/image-orientation-by-encoding.md) (done) set the rule: an RLE frame is flipped unless its chunk is TILE or WALL. It kept TILE and DS1 WALL unflipped because "the built areas look right, and the user reports walls fine", and planned to "confirm tiles with one oriented tile in the shot". The canyon rims were not checked on their own, and the user says they are wrong.
- The rims are the ochre striated pieces with a ragged edge along the dark-brown cliff blocks (D1RG02 around native pixel (1050, 620), in the 3x merged PNG around (3160, 1860)). They may be WALL frames, TILE frames, or region objects (`region._blit_obj`), each with its own path.

## Do
- Find which chunk and draw path the rim pieces come from (`rgn2area` / `region.py`), and check one rim frame by eye against how DS1 draws it (a DS1 screenshot or the game's own logic). Light comes from the upper left, and only the south faces of cliffs show (sprite3d-camera-angle).
- Fix the orientation for that kind only, rebuild, and check other areas with cliffs (at least D1RG03 and one city area) for regressions.
- A before/after shot of the same spot for the user; a scenario or a check in `check_anims`-style tooling if one fits (e.g. a test that a known rim frame is drawn the right way up).

## Done when
The user agrees the rims are the right way up on the shot, the build is rebuilt, and the gate passes.

## Findings (2026-12-11)
- The rims are **DS1 WALL frames** (GMAP low 5 bits; D1RG02 walls 1-4 and 9-12 along the diagonal cliff edges), drawn by `region._blit_wall`, which used `dsimg.decode` with no orientation rule.
- WALL chunks **mix both row orders**, with no flag in the frame header, the RLE row stream or the GMAP byte (bit 0x20 is never set on a wall cell):
  - D1RG02 wall 9's stream starts with a 1-pixel row that widens row by row (a top tip), and flipped, the rim pieces join into one seamless ridge (`D1RG02_before_after.png`).
  - D1RG03 wall 17 (a 16x16 brick piece) joins the tile-layer bricks beside it only as decoded; flipped, its mortar lines step by 2 px (`junc03.png`).
- Rule (`dsimg.wall_upright`, used by `region.wall_frame` and `dsimg.upright(f, 'WALL')`): a wall stands on its cell's bottom edge, so its foot row is at least as wide as its top. Flip when the decoded bottom row has fewer opaque pixels than the top row. 529 of 664 DS1 WALL frames flip, 58 keep, and 77 tie (kept, e.g. full squares like wall 17).
- Rejected: flipping every WALL (the first try) broke D1RG03's brick walls.

## Shots for the user
In `D:\Downloads\gemrb\dsport\work\ds1-canyon-edges\` (left: before, as decoded; right: after, `wall_upright`; region render at 2x, which is the same draw path as the built areas):
- `D1RG02_before_after.png`: the reported spot (native ~(880-1240, 480-740)).
- `D1RG03_before_after.png`, `zoom03b.png`: a house. The bricks stay right, but **the cobble coping (walls 13/14) flips**: big stones now sit below the small ones (`zoom03b.png`, top = before).
- `D1RG28_before_after.png` (city, brick wall 8 is a tie, so it is unchanged), `D1RG0E_before_after.png`.

## Questions for the user
1. Are D1RG02's canyon rims right way up now (right half of `D1RG02_before_after.png`)?
2. D1RG03's cobble coping (`zoom03b.png`): is the top (before) or the bottom (after) right? If before, the foot rule is wrong for some frames, and the fix needs a per-frame list instead.
3. Then play-check one built canyon area (D1RG02) and one town in the game.

## Result (user, 2026-12-11)
Closed as good enough; `wall_upright` stays. The user's answers on the shots:
- "After" is mostly right. On D1RG02, the rims running NW-SE are right; the ones running SW-NE look **mirrored horizontally** (and possibly the reverse on the canyon's other side). Not fixed: the foot-row rule only decides up/down, and no left/right rule was found.
- D1RG03's cobble coping: the bottom ("after") is right, so the foot rule holds there.
- Not perfected on purpose: the user expects the areas to be re-rendered from 3D and exported ([area3d-pilot](/tasks/area3d-pilot.md)) rather than built from the DS1 wall frames, so a per-frame mirror list would be wasted work. The play-check was not done.
