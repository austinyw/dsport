---
type: task
title: 'Partial Stage A: build its regions as the full build does'
description: 'A partial Stage A leaves out what other regions add to its regions (exits to unbuilt regions, cell doors other regions'' scripts block), so its doors, search map and script numbers differ from the full build and scenarios that pass on main fail on it. Make a partial region match the full build''s.'
status: draft
task_state: in-progress
parent: worktree-partial-stage-a
priority: 2
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/rgn2area.py]
tags: [build]
---

# Partial Stage A: build its regions as the full build does

**Found by** [worktree-partial-stage-a](/tasks/worktree-partial-stage-a.md) (2026-12-18), which made worktree `a|ab` builds partial by default.

## Evidence
- `build_game.py ab 27` in a worktree (serial and with a 2-worker pool: identical output) against main's full `work/ds1/src/areas/D1RG27.yaml`: the entrance `E020_095` and region `Exit0` are missing, 13 doors differ each way, 11 extra `Obj*` regions, and every script name after them is renumbered (`D1RG2710` -> `D1RG270F`). The build printed `2 cell doors in 1 areas` and `0 exits`.
- `harness.py actor_region_palette_cycle` on that build: `FAIL start.pos [4464, 4100] is not a free walkable point: the engine placed Player1 at [4504, 4074]`; main's baseline has it `PASS` (11 s).

## Why it matters
Workers now iterate on partial builds. Every fail that comes only from the partial costs a full `ab --full` (~18 min DS1 / ~39 min DS2) or a wrong debugging path. The harness `NOTE` and the pitfall tell them to rerun on a full build, but a faithful partial makes that unneeded.

## Approach (suggested)
1. Find which translate_game inputs come from all regions: `ctx.cell_doors` (BLOCK/UNBLOCK_CELL from any region's scripts), exits whose destination region is not built, script numbering per area.
2. Translate every region's scripts for the cross-region facts (or read them from the seeded full Stage A), but write only the named regions' areas; keep exits to unbuilt regions with their destination.
3. Done when the partial `D1RG27.yaml` equals main's (ignoring nothing) and `actor_region_palette_cycle` passes on a region-27 partial.
