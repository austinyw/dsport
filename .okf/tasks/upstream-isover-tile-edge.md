---
type: task
title: 'Upstream: a click on a small creature standing on its tile edge selects nobody'
description: 'On GemRB master Selectable::IsOverCircle leaves out the left column and top row of the search-map tile a circle-size-1 actor stands on, so clicking its Pos selects nobody. Fails talk_click_serf, talk_click_far_serf and prisoner_free there.'
status: draft
task_state: proposed
parent: master-dialog-start
priority: 5
size: S
depends_on: [/tasks/master-dialog-start.md]
touches: [gemrb-wt/pr-isover-tile-edge]
tags: [gemrb, upstream, compatibility, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Upstream: a click on a small creature standing on its tile edge selects nobody

**Upstream workflow (user decision, 2026-12-01):** as in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md).

## Context
- Cause, trace and proof: [master dialog recheck](/reference/gemrb-reference.md#master-dialog-recheck) (upstream 5a9dff654; introduced by 5552ade1d and 2035b3004, not in 0.9.5).
- The port needs it: three DS1 scenarios fail on master, and players cannot talk to those creatures by clicking their feet.

## Approach
- In `gemrb/core/Scriptable/Selectable.cpp`, `IsOverCircle`, `csize < 2`: make the lower bounds inclusive (`d.x < -SEARCHMAP_TILE_WIDTH / 2`, `d.y < -SEARCHMAP_TILE_HEIGHT / 2`) and keep the upper bounds. The box is then exactly the tile.
- `IsOverConsistentFromEveryPixelOfItsTiles` (`gemrb/tests/core/Test_Movement.cpp`) only tests the tile centre as "over". Extend it to every pixel of the tile, and check that its neighbour points still pass (not run in master-dialog-start).
- The smaller box itself (15x11 px instead of 33x25) is upstream's choice for bumping. Don't revert it in this PR.
- Verify on a stock game too: click a circle-size-1 creature whose `Pos` is on a tile edge, before and after.

## Done when
A commit on `pr-isover-tile-edge` is ready with the extended unit test failing before and passing after, the three scenarios pass on that build, and the `-submit` task is filed; or the task is closed because upstream fixed it.
