---
type: task
title: 'Partial Stage A: translate its regions'' scripts as the full build does'
description: 'Since partial-stage-a-cross-region a partial region''s area (yaml, art) equals the full build''s, but its scripts (<AREA>.baf, <AREA><nn>.baf) still differ: dialog calls that other regions'' dialogs host in it are missing, and creatures that other regions CLONE are known from the start instead of in translation order. Make them match, or decide the difference is harmless.'
status: draft
task_state: proposed
parent: partial-stage-a-cross-region
priority: 3
size: M
depends_on: []
touches: [tools/crossregion.py, tools/build_game.py, tools/translate/bafbuild.py]
tags: [build]
---

# Partial Stage A: translate its regions' scripts as the full build does

**Found by** [partial-stage-a-cross-region](/tasks/partial-stage-a-cross-region.md) (2026-12-18).

## Evidence
- Region-27 partial (`build_game.py a 27`) over a worktree full Stage A that wrote `cross_region.json`: `D1RG27.yaml` and its pngs equal the full build's, but 29 of the 33 `D1RG27*.baf` differ (about 8,000 changed lines).
- `D1RG27.baf`: the full build has the dialog call block `PW2786A4F6` from dialog `S0540927` (another region's dialog, hosted on region 27's "first idle host"); the partial lacks it.
- `D1RG2700.baf`: the partial translates `RANGE(gname[5], name(-232))` into `Exists(LastTrigger[...])` + `GlobalGT("DSRG232_897",...)` and `ActionOverride("DS232",DestroySelf())`, where the full build keeps a TODO: the partial preloads the full build's final `ctx.creatures`, while the full build translated region 27 before the dialog that CLONEs 232 was drained. Without the preload the diff was about as large.

## Why it matters
A scenario that runs a region-27 script can still pass or fail differently on a partial build than on the full one. The harness NOTE and the pitfall say to rerun a fail on `--full`.

## Approach (suggested)
1. Record in `cross_region.json` the dialog calls (`ctx.dialog_calls`, `ctx.dialog_hosts`) and RANGE mirrors that other regions' dialogs host in each region, and replay those blocks.
2. Record, per region, the creature set as it was when bafbuild translated that region (not the final set), and preload that.
3. Done when the `D1RG27*.baf` of a region-27 partial equal the full build's, or the remaining differences are listed as harmless in the pitfall.
