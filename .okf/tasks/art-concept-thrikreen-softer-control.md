---
type: task
title: 'Art: soften the thri-kreen ControlNet so the blockout mannequin look fades'
description: 'Try depth strength 0.4-0.5 or an earlier ControlNet end on the four-arm blockout, plus a text/doodle negative, and keep four arms front and back with an organic chitin body instead of tube limbs.'
status: draft
task_state: done
priority: 8
size: S
parent: art-concept-thrikreen-four-arms-run
depends_on: [/tasks/art-concept-thrikreen-four-arms-run.md]
touches: [art/concept]
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Art: soften the thri-kreen ControlNet so the blockout mannequin look fades

## Why
[art-concept-thrikreen-four-arms-run](/tasks/art-concept-thrikreen-four-arms-run.md) got four arms in all 18 sheets at strengths 0.6-0.8, but every sheet keeps the blockout's tube limbs, segment joints and ball abdomen (a wooden mannequin). Seed 424242 also draws caption text and doodles. A concept sheet that feeds image-to-mesh and painted textures should look like a chitin insect, not like the primitives.

## Do
- Needs ComfyUI up (`tools/art_style.py --check`); otherwise needs-user.
- Run `make_sheets.py ... --control .../kreen_blockout_depth.png --cn-type depth --strengths 0.4,0.5` and, if `art_style.graph` supports it, a ControlNet end percent of about 0.5-0.6 at strength 0.7 (add an option to make_sheets.py if needed).
- Add "text, caption, lettering, doodles" to the concept negative (style.json `jobs.concept` or make_sheets.py's BODY_NEG).
- Count arms per view as before. Note the lowest setting that still keeps four arms front and back.

## Done when
A sheet with four arms front and back and an organic body (no tube segments) exists, or the record says where the arms are lost.

## Result so far (2026-12-17)
- **Script done:** `art/concept/make_sheets.py` has `--cn-end F` (the job's `controlnet_end`, which `art_style.graph` already supported; default 1.0) and names those sheets `thrikreen_depth0.7_end0.55_SEED.png`. "text, caption, lettering, doodles" is in `BODY_NEG`.
- **Dry run** (upload and queue stubbed, 12 graphs written): against the recorded `thrikreen_depth0.7_1066.json`, the new graph differs only in the negative text and the uploaded hint's file name; `--cn-end 0.55` changes only `end_percent` 1.0 -> 0.55. Values 0 and 1.5 are refused.
- **Not run:** ComfyUI was down (`art_style.py --check`: connection refused, checked twice) and a worker may not start it (pitfalls.md). No new sheet exists, so whether the arms survive a softer control is still unknown.

## Open questions (user)
1. Start ComfyUI (`run_nvidia_gpu.bat`), then either promote [art-concept-thrikreen-softer-control-run](/tasks/art-concept-thrikreen-softer-control-run.md) for a worker while the server is up, or run its three commands yourself from the main checkout (12 sheets; the last run took 10-100 s a sheet).

## Result (2026-12-17)
Done: the user started ComfyUI and the 12 sheets were made. Four arms hold down to strength 0.4, but the mannequin look stays at every setting: see [art-concept-thrikreen-softer-control-run](/tasks/art-concept-thrikreen-softer-control-run.md). The Gemini thri-kreen turnarounds replace these sheets as the concept.
