---
type: task
title: 'Translator: keep RANGE mirrors that only an area init script reads'
description: 'bafbuild keeps a creature''s RANGE mirror blocks (DSRG<oid>_<r>) only when a handler block reads them; the area init scripts (area_text) are not scanned, so a mirror read only there (D2RG3E: DSRG72_897, MAS 62 entry) is never maintained and stays 0.'
status: draft
task_state: proposed
parent: ds2-allegiance-full-build
priority: 4
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translate]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T02:20:00-05:00
---

# Translator: keep RANGE mirrors that only an area init script reads

**Opened (agent, 2026-12-05):** found in [ds2-allegiance-full-build](/tasks/ds2-allegiance-full-build.md).

## Found
- D2RG3E's init (MAS 62) tests `GlobalGT("DSRG72_897","MYAREA",0)` in 66 blocks (the story path with
  `GN098` bit 1024), but `DS72.baf` only keeps the 1200 mirror: nothing maintains `DSRG72_897`.
- `bafbuild.py` (~line 2030): `read` = the `GlobalGT("DSRG...")` names in `blocks`, which holds handler
  blocks only; the init scripts are in `area_text` (built ~line 1744) and are not scanned.
- Fix tried (reverted to keep the parent's scope): add `''.join(area_text.values())` to the text the regex
  scans. Not built or tested.
- Object 72 is not placed in D2RG3E (it arrives by TRANSFORM/CLONE), so the count also needs it present.

## Do
- Scan the init scripts too; check that `DS72.baf` then has the 897 mirror and the other init-only mirrors.
- Build both games (the code is shared) and run both suites.

## Done when
Every `DSRG` name an area init script reads has its mirror blocks in the creature's script.
