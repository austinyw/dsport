---
type: task
title: 'Capture DS sprite colours in two regions'
description: 'The user captures Notaku (region 07) and the mirrors (region 0D) in the original game to compare with our shots.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [sprite-palettes.md]
touches: []
tags: [art, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:00:00Z
---

# Capture DS sprite colours in two regions

## Goal
Confirm that sprites in the port show the same colours as in Dark Sun: Shattered Lands.

**Result (2026-12-04):** done, with region 07 only (the user had already destroyed the mirrors of region 0D). Capture `dsun_026.png` (Notaku's tent, DOSBox Ctrl+F5, live palette) against GPLDATA PAL 7: 169 of 185 on-screen indexes equal; the 16 others are all in 224-248 and hold the same colours shifted, i.e. palette cycling, not a different sprite block. So sprites drawn with the region palette are right. Details: [DS1 screen captures](/reference/ds1-captures.md).

## Question for the user
Please take two screenshots in the original game (DOSBox): Notaku's tent in region 07 (the tent area with the merchants' stalls) and the mirrors in region 0D, and drop them in the scratchpad or name their path here. Agents cannot run the original game.

## Then compare (agent)
Compare them with the harness shots of `sprite_palette_rg07` (`notaku_rg07.png`) and `sprite_palette_rg0d` (`mirrors_rg0d.png`). Our BAMs carry the region palette (GPLDATA PAL <region>) in full; a mismatch would mean DS loads other entries for sprites at runtime (e.g. a fixed sprite block).

## Depends on
- [sprite-palettes](/tasks/sprite-palettes.md)
