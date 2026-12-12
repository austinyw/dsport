---
type: task
title: 'Art: run the four-armed thri-kreen ControlNet sheets'
description: 'Queue the depth and canny thri-kreen sheets (strengths 0.6-0.8, 3 seeds) over the blockout from art-concept-thrikreen-four-arms while ComfyUI is up, and record which strength gives four arms in all three views.'
status: draft
task_state: proposed
priority: 7
size: S
parent: art-concept-thrikreen-four-arms
depends_on: [/tasks/art-concept-thrikreen-four-arms.md]
touches: [art/concept]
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
