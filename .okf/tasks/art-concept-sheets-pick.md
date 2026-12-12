---
type: task
title: 'Art: pick or reject the SDXL concept sheets'
description: 'The user looks at the 12 concept sheets of art-concept-sheets (thri-kreen, templar guard, bone shield, obsidian sword; 3 seeds each) and keeps or rejects each, so the 3D tasks know which references they may trace.'
status: draft
task_state: proposed
priority: 6
size: S
parent: art-concept-sheets
depends_on: [/tasks/art-concept-sheets.md]
touches: [.okf/tasks/art-concept-sheets-pick.md]
tags: [art, sprites, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:00:00Z
---

# Art: pick or reject the SDXL concept sheets

## Why
[art-concept-sheets](/tasks/art-concept-sheets.md) made 12 sheets with our own prompts (no IE art in the inputs); only the user can judge which read as Dark Sun and are worth tracing or feeding to image-to-3D ([sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md)).

## Do (user)
- Open `work/review/art-concept-sheets/contact.png` (all 12 in a grid; full size as `NAME_SEED.png`, the exact ComfyUI graph as `NAME_SEED.json`).
- For each subject (`thrikreen`, `templar_guard`, `bone_shield`, `obsidian_sword`) write keep / reject per seed (18071995, 424242, 1066) and what is wrong, into this file.
- Known faults: the thri-kreen has two arms in all three (four-arm fix proposed in [art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md)); no sword has an obsidian edge; two templars have hair or a hood.

## Done when
Every sheet is marked keep or reject, and any re-run wanted is filed as a task.
