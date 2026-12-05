---
type: task
title: 'DS2 build: SPL files for the spells DS2 creatures cast'
description: 'tools/spells.py writes DSSP<DS1 SPIN id>.SPL for the 18 DS1 set spells only. DS2 ids differ (Ice Storm 46 -> 44, Hold Person 87 -> 137), so the DS2 build needs its own SPLs for the spells in DS2''s creature sets.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ds2-spell-set-table.md]
touches: [tools/spells.py, tools/build_ds2.py]
tags: [ds2]
verify_none: build-time files only; proved by tools/spells.py --selftest and the DS2 build's CRE/SPL cross-check (in-game DS2 casting waits for ds2-dscombat)
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: SPL files for the spells DS2 creatures cast

**Opened (agent, 2026-12-03):** follow-up of [ds2-creature-spells](/tasks/ds2-creature-spells.md).

## Goal
The DS2 game's override holds an SPL for every spell a DS2 creature set lists, so the memorised spells from [ds2-spell-set-table](/tasks/ds2-spell-set-table.md) can be cast.

## Context
- DS2 ids: `extract/ds2/records/spells.json` (number, name, desc) = RESOURCE.GFF `DATA` records 0..268 + 1; stats in `ref/opends/docs/catalogues/spell-catalogue-ds2.md`. 1..114 wizard, 115..234 cleric, 235..268 psionics.
- `tools/spells.py` keys `SPELLS` by DS1 SPIN id; reuse its effect definitions by spell name where DS2's spell is the same one, and check the DS2 catalogue for changed numbers.
- Decide the DS2 resref scheme (the DS2 game is a separate install, so `DSSP<DS2 id>` cannot clash with DS1's) and record it in `.okf/gameplay/creature-spell-sets.md`.

## Done when
`build_ds2.py b` writes an SPL for every spell in DS2's creature sets; a selftest checks a DS2-only id (e.g. Hold Person 137) against the catalogue.

**Note (ds2-spell-set-table, 2026-12-04):** DS2 CREs now memorise `DSSP<DS2 SPIN id>` (34 CREs), and `build_game.compile_game` no longer writes DS1's 18 SPLs into the DS2 build (`if lay.name != 'ds2'`); turn it on for DS2 with DS2's spells here.

**Result (2026-12-04):** `spells.DS2_SPELLS` (49 spells, resref `DSSP<DS2 SPIN id>`) and `write(ovr, strref, 'ds2')`; `build_ds2.py ab` writes all 49, and every one of the 47 `DSSP` resrefs DS2 CREs memorise has its SPL (Charm Person 3 and Charm Monster 40 are set 5's, which no DS2 creature uses). 23 carry damage or condition effects (DS1's for the shared spells), 26 have none yet ([ds2-spell-effects](/tasks/ds2-spell-effects.md)). `spells.py --selftest` checks levels and fixed dice against the DS2 catalogue, the id set against `CastRules('ds2')`, and Cause Serious Wounds 172 (DS2 only; Hold Person 137 is in no DS2 set). Details: `.okf/gameplay/creature-spell-sets.md`, "DS2 spell files".
