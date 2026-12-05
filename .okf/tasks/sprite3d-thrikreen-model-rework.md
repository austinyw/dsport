---
type: task
title: 'Rendered sprites: remodel the thri-kreen to look like a Dark Sun thri-kreen'
description: 'The scripted-primitive thri-kreen reads as a thin, pale stick figure. Remodel it to the look of the user''s reference renders: a bulky, upright mantis-like insect with four arms, segmented chitin, a wedge head with mandibles and antennae, in sandy-yellow to green-brown chitin.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/blender/render_sprites.py, tests/scenarios/pilot]
tags: [art, sprites, blender, thri-kreen, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:30:00Z
---

# Rendered sprites: remodel the thri-kreen

**Opened (user, 2026-12-05)**, on the shots in `work/review/sprite3d-nonhuman-rigs/tk_shots.png`: "looks pretty bad". Reference renders the user gave for the look:
- https://shopontheborderlands.co.uk/wp-content/uploads/2019/02/73294-Thri-Kreen.png
- https://mitznsimz.com/cdn/shop/files/REN-008aJan25R51Thri-KreenWarrior04-MER_a85040ab-fa9b-47aa-8d07-ea8975268dd9.jpg?v=1750003701&width=2048

They are commercial miniature photos: use them for anatomy, proportions, posture and colour only; do not trace, texture from or redistribute them.

## Context
- Today: `render_sprites.py --body thrikreen` builds the figure from primitives and metaballs by script ([sprite3d-nonhuman-rigs](/tasks/sprite3d-nonhuman-rigs.md)). In game it is thin and pale (its chitin takes the clown skin role, pale on Player1) and hard to see at sprite size.
- Keep the rig contract: the mannequin's leg and upper-arm bone names, so every shared sequence still keys it; the lower arm pair keeps its own poses.

## Do
- Look at both references (web-fetch) and DS1's thri-kreen party figure (OJFF 313) and box art; note the traits to match: mass and silhouette at sprite size, segmented thorax and abdomen, four arms, head shape, mandibles, antennae, digitigrade legs, chitin colour.
- Remodel (sculpted or better-shaped primitives; a free CC0/CC-BY model only with the user's OK, filed as a needs-user question), give the chitin a material that reads as chitin, and a sandy-to-green default colour range.
- Render the stance set and review shots side by side with the human figure and DS sprites at game zoom.

## Done when
New shots in `work/review/sprite3d-thrikreen-model-rework/` show the figure reading clearly as a Dark Sun thri-kreen at game size in every stance; the pilot scenario passes; a short `needs-user` task asks the user to look at the shots.
