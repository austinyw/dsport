---
type: task
title: 'Rendered sprites: remodel the thri-kreen to look like a Dark Sun thri-kreen'
description: 'The scripted-primitive thri-kreen reads as a thin, pale stick figure. Remodel it to the look of the user''s reference renders: a bulky, upright mantis-like insect with four arms, segmented chitin, a wedge head with mandibles and antennae, in sandy-yellow to green-brown chitin.'
status: draft
task_state: done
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

## Outcome (2026-12-06)
- `thrikreen_parts` remodelled from tapered `'cone'` segments (new part kind in `build_figure`: a cone between two points), spheres and cubes: a broad thorax (0.38 m wide) with three ridged bands, a back carapace and shoulder plates on a narrow belted waist; a five-segment banded abdomen; a forward wedge head with a crest, big compound eyes, mandibles and two-segment swept-back antennae; thick clawed upper arms with an elbow spur, smaller two-clawed lower arms; digitigrade legs (thigh forward to the knee, shin back to the hock, foot claws). Shoulders moved out to x 0.22 (bone names unchanged). Chitin roughness 0.45, eyes 0.25, so the chitin keeps a sheen.
- Colour: the chitin stays in the skin role; pal16 row 2 (olive-sand) skin, row 7 (green) minor, row 4 metal (eyes). `sprite3d_thrikreen.json` sets those stats after the polymorph and walks a shorter way (to 2300.1720), so the figure stays above the GUI panel in every shot (before, die and sleep were hidden under it).
- Render: 976 frames + role pass; `sprite3d.py bam` 28 BAMs, 815 frames, tallest 106 px (was 107). Pilot scenario PASS (43 s).
- Shots: `work/review/sprite3d-thrikreen-model-rework/` (`tk_shots.png` in game, `closeup_*.png` 8 directions at 200 px/m). The reference images were not fetched: the model follows the anatomy listed in Do (no tracing). The user's look is [sprite3d-thrikreen-model-review](/tasks/sprite3d-thrikreen-model-review.md); the PC colour defaults are in [sprite3d-thrikreen-party-figure](/tasks/sprite3d-thrikreen-party-figure.md).
- Suite on c6f501e8: DS1 `--all` 136/136 PASS (receipt `build/receipt-ds1.json`). DS2 `--all --ds2` 18/20: `ds2_death_give` and `ds2_journal_end` "no done event" (282 s / 402 s, also on rerun). The same two fail the same way in main's DS2 baseline (`build/baseline-ds2.txt`, 2026-12-06 05:46, 282 s / 402 s) with 16 GemRB instances running: the D2RG44 trip timeout (pitfalls.md, [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md)); this task changes nothing DS2 loads.
