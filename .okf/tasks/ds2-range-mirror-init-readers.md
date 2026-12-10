---
type: task
title: 'Translator: keep RANGE mirrors that only an area init script reads'
description: 'bafbuild keeps a creature''s RANGE mirror blocks (DSRG<oid>_<r>) only when a handler block reads them; the area init scripts (area_text) are not scanned, so a mirror read only there (D2RG3E: DSRG72_897, MAS 62 entry) is never maintained and stays 0.'
status: draft
task_state: done
verify: [range_mirror, range_mirror_leave, range_creature_pair]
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

## Work (agent, 2026-12-10)
- `translate_inits` now also scans the area init scripts (`area_text`) and the move-trigger region scripts
  (new `region_text`, the proximity/travel `<AREA><nn>` handlers) for `GlobalGT("DSRG...")` reads. The region
  scripts had the same gap and held most of the unmaintained names (e.g. D2RG3D06 reads `DSRG72_57`).
- Check (every `DSRG` name a generated `.baf` reads vs. the names some `.baf` writes): main's output had
  DS1 39/47 maintained (8 missing, all region/init scripts: DSRG13_297, DSRG25_27, DSRG322_24, DSRG52_90,
  DSRG54_87, DSRG55_57, DSRG55_90, DSRG71_300), DS2 60/76 (16 missing, incl. DSRG72_897 from D2RG3E and
  DSRG72_57); this branch: DS1 47/47, DS2 76/76. `DS72.baf` now keeps the 897 and 57 mirrors besides 1200.
- Suites on f20f696f: DS1 175/176 (ui_portrait_column, a known main failure owned by
  ui-portrait-column-double-click), DS2 37/38 (ds2_exit_d2rg01, the known main failure); range_mirror,
  range_mirror_leave and range_creature_pair pass. After merging main (72d19cac, which fixed
  ds2_exit_d2rg01's click): `session.py gate --build` passed DS1 17/17, DS2 12/12; ds2_exit_d2rg01 alone
  passed on its rerun (first try failed, flaky like main's 07:26/07:29 runs).
- Changed generated scripts: DS1 7 (`DS13 DS25 DS322 DS52 DS54 DS55 DS71`), DS2 13 creature scripts.

## Done when
Every `DSRG` name an area init script reads has its mirror blocks in the creature's script.

**Result (2026-12-10):** done. Every `DSRG` name any generated script reads (init, region, handler) is now
maintained by a mirror: DS1 47/47, DS2 76/76 (main: 39/47, 60/76). Untranslated sites
(`todo_summary.py ds1 ds2`, this build at dbd30e15 vs main's build of the same base): DS1 1543 → 1543,
DS2 4270 → 4270 (delta 0; the change adds mirror blocks only, no Stage A site changes). Main's later
merges (f803970a) put main's DS2 at 4232, which is not this branch's change.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The task changes `tools/translate/bafbuild.py`, and AGENTS.md says such a task records its before/after untranslated-site totals in its result line. The result line in `.okf/tasks/ds2-range-mirror-init-readers.md` has none. My runs give an unchanged delta of 0 (DS1 1543 → 1543, DS2 4270 → 4270 from `tools/todo_summary.py ds1 ds2` against `--main`), so the author only needs to add that line; the code change and its done-when are otherwise verified.

- check-done-when: pass - After `build_game.py ab` and `build_ds2.py ab` at HEAD (both rc=0), my checker of `DSRG` reads against `SetGlobal`/`IncrementGlobal` writes in `work/<game>/src/baf` gives DS1 47/47 and DS2 76/76 maintained (main's output: 39/47 and 60/76, with `DSRG72_897` read by D2RG3E among the missing), and `DS72.baf` now has 10 `DSRG72_897` lines against 0 on main.
- check-scenarios: n/a - `git diff main...HEAD --name-only -- tests/` is empty, so no scenario was added or changed (the existing `range_mirror`, `range_mirror_leave` and `range_creature_pair` pass 3/3 on DS1, and the DS2 gate passes 12/12).
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout was touched.
- check-todo-delta: fail - The branch touches `tools/translate/bafbuild.py`, but the task's result line records no before/after totals; `todo_summary.py` gives the same counts on this build and on main's (DS1 1543 sites, DS2 4270), so the delta is 0 but not recorded.
- check-followups: n/a - The only file this branch changes under `.okf/tasks/` is the task's own file; it files no new tasks.
