---
type: task
title: 'Art: run the softer thri-kreen ControlNet sheets'
description: 'With ComfyUI up, queue the 12 softer depth sheets (strengths 0.4 and 0.5, and 0.7 ending at 0.55 and 0.6 of the steps) and record whether four arms survive with an organic chitin body.'
status: draft
task_state: done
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

## Result (2026-12-17)
Done: 12 sheets made (9-11 s each where timed) in `work/review/art-concept-sheets/`, looked at by eye.
- **Arms**: four arms front and back in all 12, so they are not lost at any setting tried; the lowest was strength 0.4. The side view is worse than at 0.7 full length: seed 18071995 reaches forward with an extra hand or arm at every setting.
- **Mannequin look**: not gone in any sheet. Tube limbs and segment joints stay everywhere; 0.4 softens hands and feet only. Ending the control at 0.55 or 0.6 gives almost the same picture. The ball abdomen stays on seed 18071995; seed 1066 grows a thin tail at 0.7 with an early end.
- **Text**: seed 424242 still draws a fake caption (lower right) at every setting, and seed 1066 a fake signature at 0.4 and 0.5, despite the negative prompt.
- **So**: softer control does not give an organic body from this blockout. The browser-Gemini turnarounds `art/turnaround_sheets/ds1_00291_thrikreen_stocky.jpg` and `_slim.jpg` already have four arms and a chitin body in four views; use one of those for image-to-mesh instead.
