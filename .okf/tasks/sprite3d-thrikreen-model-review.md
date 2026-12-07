---
type: task
title: 'Rendered sprites: look at the remodelled thri-kreen shots'
description: 'The user looks at the remodelled thri-kreen in work/review/sprite3d-thrikreen-model-rework/ and says whether it reads as a Dark Sun thri-kreen at game size, or what to change.'
status: draft
task_state: done
parent: sprite3d-thrikreen-model-rework
priority: 5
size: S
depends_on: [/tasks/sprite3d-thrikreen-model-rework.md]
touches: []
tags: [art, sprites, thri-kreen, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Rendered sprites: look at the remodelled thri-kreen shots

Follow-up of [sprite3d-thrikreen-model-rework](/tasks/sprite3d-thrikreen-model-rework.md).

## Answer (user, 2026-12-07)
"it looks BETTER but it looks much more like a grasshopper. thri-kreen have longer, more gangly arms, are more orange than green." Follow-up: [sprite3d-thrikreen-arms-colour](/tasks/sprite3d-thrikreen-arms-colour.md).

## For the user (answered above)
Open `work/review/sprite3d-thrikreen-model-rework/` (main checkout):
- `closeup_stand.png`, `closeup_attack.png`: the model in the 8 directions at about 3x game scale.
- `tk_shots.png`: the in-game pilot shots (stand, ready, walk, attack, cast, damage, die, sleep) beside the DS PCs and DS1's thri-kreen figure, coloured skin pal16 row 2 (olive-sand), minor row 7 (green).

Questions:
1. Does it read as a Dark Sun thri-kreen at game size? If not, what is most off (head, mass, legs, arms, colour)?
2. Is the abdomen length right (it sticks out behind; the references show a shorter one under the wings/carapace)?
3. OK to keep primitives, or try a sculpted mesh or a free CC0/CC-BY model (your OK needed for a download)?

## Done when
The user answered; any change they ask for is filed as a task.
