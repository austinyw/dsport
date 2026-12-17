---
type: task
title: 'Upstream: a click on a small creature standing on its tile edge selects nobody'
description: 'On GemRB master Selectable::IsOverCircle leaves out the left column and top row of the search-map tile a circle-size-1 actor stands on, so clicking its Pos selects nobody. Fails talk_click_serf, talk_click_far_serf and prisoner_free there.'
status: draft
task_state: done
verify_none: 'upstream GemRB fix; its proof is stock BG1/BG:EE runs of tools/gemrb_isover_edge_test.py and three existing scenarios on the PR build (results below); no port game input changed'
parent: master-dialog-start
priority: 5
size: S
depends_on: [/tasks/master-dialog-start.md]
touches: [gemrb-wt/pr-isover-tile-edge, tools/gemrb_isover_edge_test.py]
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

## Result (2026-12-17)
Result: PR ready on branch `pr-isover-tile-edge` (D:\Downloads\gemrb\gemrb-wt\pr-isover-tile-edge, signed commit 583b63806 on upstream/master 5a9dff654: the two lower bounds in `Selectable.cpp`, plus the unit test). Issue and PR texts: `D:\Downloads\gemrb\pr-text\pr-isover-tile-edge.md`. The user pushes and opens them: [upstream-isover-tile-edge-submit](/tasks/upstream-isover-tile-edge-submit.md).
- Stock games, `tools/gemrb_isover_edge_test.py`: Melicamp (`MELICA`, AR3700) is placed at (4628, 468), the top row of their tile. One posted click on the hidden desktop, game paused:

| Game | click | master | fix |
|---|---|---|---|
| BG:EE | (4628, 468) = `Pos` | nothing, blocked cursor | name tooltip, dialog |
| BG:EE | (4628, 470) | dialog | dialog |
| BG1 | (4628, 468) = `Pos` | nothing, blocked cursor | name tooltip, dialog |
| BG1 | (4628, 470) | dialog | dialog |

- Unit tests: with the extended test and no fix, 279 passed, 1 failed (5184 failed checks = the 27 pixels of the left column and top row x 192 positions); with the fix 280 passed, 0 failed.
- Checks: clang-format 17 empty replacements, `upstream_check.py lint` 0 findings, `/code-review medium` no findings.
- DS1 scenarios `talk_click_serf`, `talk_click_far_serf`, `prisoner_free`, DS1 built and run with `DS_GEMRB` on the PR build: 3/3 pass; unfixed master (same game build, `--stale-ok`): 0/3, "dialog did not start".
