---
type: task
title: 'Phase 6: new art'
description: 'Epic: replace placeholder upscaled art.'
status: draft
task_state: done
priority: 3
size: L
depends_on: []
touches: []
tags: [epic, art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Phase 6: new art

## Goal
Better art; see the tooling answer in [Art tools](/ideas/art-tools.md).

## Tasks
- [Sprite pilot: one humanoid rendered from a 3D model in Blender](/tasks/sprite-3d-pilot.md): 3D-rendered sprites chosen over hand-drawn poses (2026-12-02); done 2026-12-03: a MakeHuman body plays every stance in game, 46 s to render a figure; the user: "they look wonderful". Follow-ups:
  - [Recolourable clothing (clown-colour ranges)](/tasks/sprite3d-clown-colours.md)
  - [Equipment overlays (weapon, shield, helmet)](/tasks/sprite3d-equipment-overlays.md): done 2026-12-03, TYPE 6 with gear BAMs. Follow-ups:
    - [Gear colours (item colour effects)](/tasks/sprite3d-gear-colours.md)
    - [Gear models for every weapon type](/tasks/sprite3d-gear-models.md)
    - [Armour without a code hides the shield](/tasks/sprite3d-armour-clears-shield.md)
  - [Rendered sprites in the build](/tasks/sprite3d-build-integration.md)
  - [Better animation (more keys or motion capture)](/tasks/sprite3d-animation-quality.md)
  - [Non-human figures (thri-kreen first)](/tasks/sprite3d-nonhuman-rigs.md)
  - [Match the camera to DS1's perspective](/tasks/sprite3d-camera-angle.md)

## Done when
Replaced by concrete tasks.

## Depends on
- Nothing: this task can start now.

Closed (user, 2026-12-05): epic split into real tasks; no "later" tasks remain. Sprites run as the sprite3d-* tasks; the rest: art-upscale-trial, art-areas-rescale, art-portraits-icons-rescale, art-ui-panels.
