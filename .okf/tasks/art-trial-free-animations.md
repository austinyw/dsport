---
type: task
title: 'Art: trial the free animation sets on the MPFB figure'
description: 'Download KayKit Character Animations, Quaternius UAL 1+2 (free parts), a few CMU BVH subjects and a few 100STYLE BVHs; retarget stand/walk/attack/cast/hit/die onto MPFB and compare them with today''s clips.'
status: draft
task_state: open
parent: art-free-assets-downloads
priority: 7
size: M
depends_on: []
touches: [tools/sprite3d.py, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, animation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T23:30:00Z
---

# Art: trial the free animation sets

Approved by the user (2026-12-10) in [art-free-assets-downloads](/tasks/art-free-assets-downloads.md), items 1-4. Licences and links: [Free 3D art assets](/reference/free-art-assets.md), "Animations".

## Do
- Download into `extract/art-free/<pack>/` (never committed): KayKit Character Animations free tier, Quaternius UAL 1 and UAL 2 free Standard parts, a few CMU (cgspeed BVH) walk/idle subjects, a few 100STYLE BVHs.
- Map their bone names to `MPFB_BONES` and retarget stand, walk, attack, cast, hit and die onto the MPFB pilot figure (the `Retarget` sampling `render_sprites.py` uses, or a Blender retarget add-on).
- Render the pilot's stances with the best clip per stance, beside today's renders.
- Record the bone maps, which set wins per stance, and credit lines (CMU appreciated, 100STYLE required) in the reference page.

## Done when
A side-by-side review sheet in `work/review/art-trial-free-animations/` and a `needs-user` follow-up asking the user which clips to adopt.
