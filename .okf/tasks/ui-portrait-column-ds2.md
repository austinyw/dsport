---
type: task
title: 'UI mix: check the portrait column in DS2'
description: 'Run the portrait column in the DS2 game with a DS2 scenario and a shot: DS2 faces are 72x72 (portraits.py S size), the DS1 frame opening is about 68 px at 2x, so the face may cover the frame rim.'
status: draft
task_state: done
verify: [ds2_ui_portrait_column, ui_portrait_column, ui_mix_art]
parent: ui-portrait-column
priority: 6
size: S
depends_on: [/tasks/ui-portrait-column.md]
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, tests/scenarios/ds2_ui_portrait_column.json]
tags: [ui, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T02:00:00Z
---

# UI mix: check the portrait column in DS2

**Proposed (agent, 2026-12-10)** from [ui-portrait-column](/tasks/ui-portrait-column.md).

## Goal
The portrait column looks right and works in DS2 too.

## Why
`ui_portrait_column` runs only in DS1 (it starts in D1RG2A). `DSPortraitColumn.Face` shows DS1 faces as their 2x `D1PnnnM` (64x64) inside the `DSUPFRM` frame; DS2's small portraits are 72x72 already, and the frame's opening is about 68 px, so a DS2 face may cover the frame's inner rim. No one has looked at the column in DS2.

## Do
- A DS2 copy of the scenario (a DS2 start area, a real click selects, a real double click opens the inventory) with a shot of the column.
- If the DS2 faces overlap the frame, pick a fitting picture in `Face` (or crop) and say how in [UI mix](/ideas/ui-mix.md).

## Done when
The DS2 scenario passes and its shot shows the faces inside the frames.

## Result
Done (2026-12-10). DS2's BMP 12000 is its own 73x73 frame (opening about 55x57, made for its 72x72 faces), not DS1's 48x47 one: at 2x (146 px) it was clipped to DS1's 96x94 slot and could not fit the column (126 px inside the rim). `uimixui` now writes DS1's frame at 2x and DS2's at 1x; `DSUIMix.PortraitFrameSize()` gives the slot size (DS2 = the game with `D2RG01.ARE`). Faces of either game fit either frame (the frame on top hides the face's outer 4-9 px). New scenario `ds2_ui_portrait_column` (D2RG32, party of 4): passes; `--prove` OK (main's game FAIL on the 96x94 slot size, this build PASS). Shot: four DS2 faces inside their frames, gold rim on PC 2, PC 3 reddened at 24/72; inventory opens on PC 3. Seen: PC 4's line `165/165 Okay` is cut to `165/165` (follow-up [ui-portrait-column-hp-line-width](/tasks/ui-portrait-column-hp-line-width.md)). Documented in [UI mix](/ideas/ui-mix.md).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED conflict .okf/ideas/ui-mix.md ui-portrait-column-ds2: merge conflict in .okf/ideas/ui-mix.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/ideas/ui-mix.md CONFLICT (content): Merge conflict in .okf/ideas/ui-mix.md Automatic merge failed; fix conflicts and then commit the result.

Resolved (2026-12-10): merged main; `ui-mix.md` keeps this task's DS2 portrait text and main's new map-window line. After the merge `ds2_ui_portrait_column` failed its `[DSUIMix] no ` check on main's new action bar, which logs `no icon DSI6001/6003/6005/6010` in DS2 on purpose (DS2 has no such ICONs; `DSActionBar` falls back to the slot box). The check now matches only frame lines (`[DSUIMix] no \S+ frame`). Gate: ds1 17/17, ds2 13/13. `--prove` OK: main's game fails the 73x73 slot check (96x94), this build passes.
