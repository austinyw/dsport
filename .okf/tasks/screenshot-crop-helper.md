---
type: task
title: 'Smaller screenshots for visual checks'
description: 'Reading screenshots and sprite montages (build/*.png) is 4.3% of carried output since 2026-12-04 (~1.3-1.5 k tokens each, often wide montages). Offer a crop/scale step so a check reads only the region it needs.'
status: draft
task_state: done
priority: 7
size: S
parent: token-usage-review
depends_on: []
touches: [tools/imgcrop.py, tools/sprite_sheet.py, .okf/project/working-rules.md]
verify_none: "CLI image-crop helper and working-rules doc; verified directly with imgcrop.py and sprite_sheet.py on build/esc1/shot0.png and generated sprite sheets (no game build or scenario inputs changed)"
tags: [process, tokens]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T12:00:00Z
---

# Smaller screenshots for visual checks

**Opened (agent, 2026-12-05):** from [token-usage-review](/tasks/token-usage-review.md). Since 2026-12-04, `Read: build/*.png` carried 5.5 M tokens (102 calls, 4.3% of carried output; mostly sprite3d, combat-bmp and spell-hit tasks). Sample worktree images are wide montages (3270x1308, 2400x600, 2000x600), which the model downscales to ~1.3 k tokens each. The 2026-12-03 review called screenshots needed, and they are, but most checks look at one actor or one UI panel.

## Do
- A small helper (or `--crop x,y,w,h` / `--scale` on the screenshot and montage tools) that writes a cropped or half-size copy, plus a working-rules line: crop to the region you check before the Read.
- Measure the gain on a few existing montages (image tokens ~ w*h/750 after the 1568 px cap).

## Done when
The helper exists, the rule is in working-rules.md, and a later review shows the png share.

## Result
- Added `tools/imgcrop.py` (`--crop x,y,w,h`, `--scale F`, `--max-dim N`, `--nearest`, `--info`) with per-call image token estimates (`w*h/750` after the 1568 px longest-side cap) and added `--scale`, `--cols`, `--crop`, `--max-dim` to `tools/sprite_sheet.py`.
- Added the crop-before-Read rule to `.okf/project/working-rules.md`.
- Measured savings: `build/esc1/shot0.png` (1048x818, ~1144 tok) drops to ~284 tok (-75%) for a 1024x208 UI strip or ~286 tok (-75%) at `--scale 0.5`; `sprite_sheet.py upright` (24 objects) drops from 936x208 (~260 tok) to 516x124 (~86 tok, -67%) at `--scale 1`; wide montages (`3270x1308`, `2400x600`, `2000x600`) drop 71-80% when cropped to a single actor/panel.
