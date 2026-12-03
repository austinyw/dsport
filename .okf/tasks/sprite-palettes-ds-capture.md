---
type: task
title: 'Capture DS sprite colours in two regions'
description: 'The user captures Notaku (region 07) and the mirrors (region 0D) in the original game to compare with our shots.'
status: draft
task_state: needs-user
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

## Question for the user
Please take two screenshots in the original game (DOSBox): Notaku's tent in region 07 (the tent area with the merchants' stalls) and the mirrors in region 0D, and drop them in the scratchpad or name their path here. Agents cannot run the original game.

## Then compare (agent)
Compare them with the harness shots of `sprite_palette_rg07` (`notaku_rg07.png`) and `sprite_palette_rg0d` (`mirrors_rg0d.png`). Our BAMs carry the region palette (GPLDATA PAL <region>) in full; a mismatch would mean DS loads other entries for sprites at runtime (e.g. a fixed sprite block).

## Depends on
- [sprite-palettes](/tasks/sprite-palettes.md)
