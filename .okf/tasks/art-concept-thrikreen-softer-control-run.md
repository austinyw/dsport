---
type: task
title: 'Art: run the softer thri-kreen ControlNet sheets'
description: 'With ComfyUI up, queue the 12 softer depth sheets (strengths 0.4 and 0.5, and 0.7 ending at 0.55 and 0.6 of the steps) and record whether four arms survive with an organic chitin body.'
status: draft
task_state: proposed
priority: 8
size: S
parent: art-concept-thrikreen-softer-control
depends_on: [/tasks/art-concept-thrikreen-softer-control.md]
touches: [art/concept]
verify_none: art output only (12 ComfyUI sheets in work/review, not committed); no code, game data or scenario changes
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Art: run the softer thri-kreen ControlNet sheets

## Why
[art-concept-thrikreen-softer-control](/tasks/art-concept-thrikreen-softer-control.md) added `make_sheets.py --cn-end` and the text/doodle negative, but ComfyUI was down and a worker cannot start it (pitfalls.md), so no sheet was made.

## Do
- Only with ComfyUI already up (`tools/art_style.py --check` passes); if it is down, set needs-user at once.
- Run these from the main checkout's root (in a worktree, give the output folder and the control image as absolute paths into the main checkout's `work/`):
  - `.venv/Scripts/python.exe art/concept/make_sheets.py work/review/art-concept-sheets thrikreen --control work/review/art-concept-sheets/control/kreen_blockout_depth.png --cn-type depth --strengths 0.4,0.5`
  - `.venv/Scripts/python.exe art/concept/make_sheets.py work/review/art-concept-sheets thrikreen --control work/review/art-concept-sheets/control/kreen_blockout_depth.png --cn-type depth --strengths 0.7 --cn-end 0.55`
  - the same with `--cn-end 0.6`
- Look at each sheet: count arms per view (the side view shows only the near pair, so two is right there), and say whether tube limbs, segment joints and the ball abdomen are gone. Check that seed 424242 no longer draws captions or doodles.
- Note the lowest setting that still keeps four arms front and back.

## Done when
A sheet with four arms front and back and an organic body (no tube segments) exists, or the record says at which setting the arms are lost.
