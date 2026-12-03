---
type: task
title: 'Rendered sprites: non-human figures (thri-kreen first)'
description: 'Model, rig and animate a non-human figure (thri-kreen: four arms, insect body), which the MakeHuman body cannot provide, and render it through the same pipeline.'
status: draft
task_state: open
priority: 7
size: L
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/blender/]
tags: [art, sprites, blender, thri-kreen, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites: non-human figures (thri-kreen first)

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
A thri-kreen PC figure rendered from a 3D model plays every stance in game, and the pipeline takes figures that are not MakeHuman bodies.

## Notes
- MakeHuman covers the humanoid races (human, elf, half-elf, dwarf, halfling, mul, half-giant by proportions and scale); thri-kreen and the DS monsters need their own models and rigs.
- `render_sprites.py` today builds either the mannequin or an MPFB body and keys poses by mannequin bone names. Generalise: a figure module per creature (build function + pose set), with the camera, render loop and frames.json shared.
- Modelling a thri-kreen: by script from primitives and metaballs, or a free model (CC0/CC-BY; each download needs the user's OK). Four arms need their own pose set (the mannequin poses map only two).
- Reference: DS1's thri-kreen party figure (OJFF 313, `tools/sprites.py`) and the box art for proportions and colour.

## Done when
The thri-kreen figure plays stand, walk, attack, cast, hit and die in game (shots), rendered by the shared pipeline.
