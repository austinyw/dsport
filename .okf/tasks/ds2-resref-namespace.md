---
type: task
title: 'One install: give DS2 its own resref namespace in the build writers'
description: 'DS1 and DS2 builds write 1482 override files under the same name with different content (BAM 913, CRE 193, BCS 149, ITM 74, SPL 52, PNG 44, DLG 31); move every hard-coded resref prefix into one per-game naming module so DS2 writes D2-prefixed names and the two overrides can share one folder.'
status: draft
task_state: rejected
parent: game-select-one-install
priority: 6
size: L
depends_on: []
touches: [tools/actors.py, tools/items.py, tools/spells.py, tools/pregens.py, tools/uimixui.py, tools/translate/core.py, tools/harness.py, tools/build_ds2.py]
tags: [build, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# One install: DS2 resref namespace

Split from [game-select-one-install](/tasks/game-select-one-install.md) (step 2), which has the inventory.

## Why
`tools/oneinstall_inventory.py` (2026-12-10, main's builds): 1482 override names exist in both games with different content. By prefix: animations `D00*`/`D01*` (591 BAM), item icons `DSI*`/`DIB*` (284 BAM), portraits `DPC*` (24), creatures `D1C<oid>` (174 CRE) and `D1N*`, global scripts `DS<n>.BCS` (149) and `BALDUR.BCS`, items `DI3*`/`DI0*`/`DN*` (74), spells `DSPS<id>`/`DSS*` (52), UI PNGs `DSB*`/`DSP*`/`DSU*` (44), dialogs `G<nnn>0001` (31). Areas (`D1RG`/`D2RG`), `data/` and `music/` already do not clash.

## Do
- One module (e.g. `tools/resnames.py`, keyed by the game being built) owns every prefix now hard-coded: `actors.py:237,283,371` (`DPC`, `D1C`), `translate/core.py:39`, `spells.py:341`, `items.py:105` (`DIB`), `pregens.py:425,451` (`DSPS`), `uimixui.py:105` (`DSI`), `harness.py:118`, `portrait_gaps.py`, the animation, dialog and global-script writers. DS1 names stay as they are (existing DS1 saves keep working); DS2 gets a D2 form that fits 8 characters (`D2C<oid:05>`, `D2PS<id>`, `D2I<n>`; dialogs `G...` need another leading letter).
- Files that are identical in both builds (1165, mostly BMP/PNG/2DA UI art) stay shared; the 24 differing 2DAs/IDS are per-game tables and belong to [one-install-game-tables](/tasks/one-install-game-tables.md), not here.
- creature-spell-sets.md records that `DSSP<id>` was chosen for separate installs: update it.

## Done when
`oneinstall_inventory.py` lists no differing shared override names except the per-game tables (and `darksun.gam`), and the DS1 and DS2 suites pass.
