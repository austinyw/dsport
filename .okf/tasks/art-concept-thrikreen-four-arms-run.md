---
type: task
title: 'Art: run the four-armed thri-kreen ControlNet sheets'
description: 'Queue the depth and canny thri-kreen sheets (strengths 0.6-0.8, 3 seeds) over the blockout from art-concept-thrikreen-four-arms while ComfyUI is up, and record which strength gives four arms in all three views.'
status: draft
task_state: done
priority: 7
size: S
parent: art-concept-thrikreen-four-arms
depends_on: [/tasks/art-concept-thrikreen-four-arms.md]
touches: [art/concept]
verify_none: art output only (18 ComfyUI sheets in work/review, not committed); no code, game data or scenario changes
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Art: run the four-armed thri-kreen ControlNet sheets

## Why
[art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md) built the blockout control images and `make_sheets.py --control`, but a worker cannot start ComfyUI (pitfalls.md), so no sheet was made.

## Do
- Only with ComfyUI already up (`tools/art_style.py --check` passes); if it is down, set needs-user at once.
- Run the two `make_sheets.py ... --control` commands listed in the parent's "Open questions" (depth and canny, strengths 0.6,0.7,0.8, the 3 seeds) into `work/review/art-concept-sheets/`.
- Look at each sheet: count arms per view; note body drift (blockout look leaking in at high strength, extra figures).

## Done when
A sheet with four arms in all three views exists, or the record says which strengths failed and why (the parent's "Done when").

## Result
Done (2026-12-12): **every one of the 18 sheets has four arms in the front and back views**, so no strength failed. `art_style.py --check` passed; both commands ran unchanged into `work/review/art-concept-sheets/thrikreen_{depth,canny}{0.6,0.7,0.8}_{seed}.png` (10-100 s each, log: all 18 written). I looked at each sheet on a 3x3 contact grid per ControlNet type, plus the side views cropped and enlarged.
- **Side view**: the blockout's side view shows only the near pair (upper and lower arm), and the sheets follow it: two arms on the near side, the far pair hidden. That is the right count for a side view, not a lost pair.
- **Best**: `thrikreen_depth0.7_1066.png` and `thrikreen_depth0.8_1066.png`: clean, one figure per view, four arms front and back, both near arms in the side view, no text. `thrikreen_canny0.7_1066.png` is a close second.
- **Seed 18071995**: the best painted look (chitin, mandibles), but in the side view one arm reaches forward with spread fingers at depth 0.6 and at every canny strength. Depth 0.7 and 0.8 hold it to the blockout pose.
- **Seed 424242**: draws fake caption text under each view and stray doodles (leaf or orb shapes) at every strength and both types. Not usable without a negative prompt for text and doodles.
- **Drift from the blockout**: its look carries through at every strength from 0.6 up: tube limbs with visible segment joints and a ball-shaped abdomen, like a wooden mannequin. Higher strength stiffens it slightly. Canny keeps the shapes the same way and adds orange colour bands at the segment joints. There are no extra figures besides the 424242 doodles.
- Follow-up proposed: [art-concept-thrikreen-softer-control](/tasks/art-concept-thrikreen-softer-control.md), to try lower strength or an earlier ControlNet end so the mannequin look goes away while the arms stay.
