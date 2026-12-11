---
type: task
title: 'Rendered sprites: look at the long-armed orange thri-kreen shots'
description: 'The user looks at the thri-kreen with long gangly arms, a short abdomen and orange chitin in work/review/sprite3d-thrikreen-arms-colour/ and says whether it still reads as a grasshopper, or what to change.'
status: draft
task_state: done
parent: sprite3d-thrikreen-arms-colour
priority: 5
size: S
depends_on: [/tasks/sprite3d-thrikreen-arms-colour.md]
touches: []
tags: [art, sprites, thri-kreen, review]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Rendered sprites: look at the long-armed orange thri-kreen shots

Follow-up of [sprite3d-thrikreen-arms-colour](/tasks/sprite3d-thrikreen-arms-colour.md), on the user's review in [sprite3d-thrikreen-model-review](/tasks/sprite3d-thrikreen-model-review.md) ("looks much more like a grasshopper ... longer, more gangly arms, more orange than green").

## For the user
Open `work/review/sprite3d-thrikreen-arms-colour/` (main checkout):
- `closeup_stand.png`, `closeup_attack.png`, `closeup_walk.png`: the model in the 8 directions (S, SW, W, NW, N, NE, E, SE) at about 3x game scale, Blender's lit colours.
- `tk_shots.png`: the in-game pilot shots, DS1's own thri-kreen party figure first, then stand, ready, walk, attack, cast, damage, die, sleep, in the game's colours: skin our pal16 row 88 (sandy orange), minor row 89 (rust orange-brown).

What changed: all four arms long and thin with knobbly elbows and wrists, hanging loose to mid-thigh and swinging with the walk (no longer folded); the abdomen cut to a short stub under the carapace; the chitin orange. The demo palette has no orange ramp, so the port now ships its own `pal16.png` with two extra rows (88, 89; `tools/pal16.py`).

Questions:
1. Does it still read as a grasshopper? If yes, what part (head, legs, abdomen, posture)?
2. Is the orange right, or should it be more sandy-yellow / more red-brown? (Rows 88/89 are ours, any ramp is possible.)
3. Arms: long enough? Should they splay out more from the body?

## Answer (user, 2026-12-10)
"Good enough for now." The long arms, short abdomen and orange chitin stand as they are. The figure is not called final, so [sprite3d-build-route](/tasks/sprite3d-build-route.md) keeps waiting.
