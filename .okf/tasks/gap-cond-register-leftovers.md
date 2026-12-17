---
type: task
title: 'DS1 translation gap: register-identity leftovers (17 sites)'
description: 'What is left of `condition: field of (...)` after gap-cond-register-is-object: GPL 137 gname[12]/gname[8] identity, GPL 114 script-dialog gname[6]/[7], and single sites.'
status: draft
task_state: done
parent: gap-cond-register-is-object
priority: 4
size: S
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tests/scenarios]
verify: [register_owner_dialog, give_computed, usewith_infopoint, use_register_other, range_other]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS1 gap: register-identity leftovers

**Proposed (agent, 2026-12-11)** by [gap-cond-register-is-object](/tasks/gap-cond-register-is-object.md), which took the group from 32 to 17 sites by giving object-trigger handlers gname[8] = their object.

## Why
17 `condition: field of (...)` sites still assume true or skip a body (`tools/todo_summary.py ds1`), so the scripts behind them run the wrong branch.

## Context (DS1 todo at the parent's branch)
- GPL 137@0x11c6 / 0x1170 / 0x119e: `(special 44).72 != name(-29)` (gname[12], 9 lines), where SET_OTHER took a computed object.
- GPL137@0x10bc: `(special 40).72 == name(-37)` in DS90.baf (4 copies, body skipped): gname[8] after an engine call.
- GPL 114@0x004a/0x0067/0x0099/0x00a8 in script dialogs S124E127, S122FDE9, S122616E: gname[6]/[7] of a dialog started from a handler (the dialog does not get the handler's object).
- One each: GPL 122@0x0260, 46@0x0903, 57@0x0876/0x0b0b, 47@0x0d7a, 26@0x0108, 86@0x0291, 164@0x03a4, 141@0x04de.

## Approach
1. GPL 114: pass the starting handler's object (gname[6]/[7]/[8]) into the script dialog seed, like `_reg8` already is (`driver` dialog seed).
2. GPL 137: read what sets gname[12]/[8] before each site; resolve where it is a fixed object.
3. Record the rest.

## Done when
The group shrinks (before/after from `tools/todo_summary.py ds1`), a scenario covers the most common form, and the suite passes.

## Result (2026-12-12)
`tools/todo_summary.py ds1` (main ee67d513 Stage A → this branch): `field of (...)` 17 → 8, sites 1331 → 1325, assumed true 460 → 454, TODO lines 3363 → 3352; script dialogs 1127 → 1131.
- `bafbuild.start_dialog` seeds `_owner` (gname[6]/[7] = the handler's object) into a script dialog when the handler is area-hosted (no IE object for gname[6]/[7] in `gname_maps`) and the dialog can reach an identity test (`.72`) of gname[6]/[7] (`_owner_read`, via `reads_reg_from(hit=...)`). Seeding for any read (plain object use, creature fields) made 19 identical copies (S137A2F8 → S137A2F9 broke `usewith_infopoint`); with identity only, 4 copies (S057A8F7/8, S0869C03/04: one per info-point owner of GPL 57@0x0876 / 86). `dlgbuild.widen` keeps `_owner`.
- `core.reads_reg_from` follows MENU replies (each reply calls its function and comes back after the menu, as `dlgbuild` builds it) and tests their text/condition: before, GPL 122@0x01f5's menu hid the reply that reaches GPL 114@0x003e.
- `core.field_formula`: a non-creature owner's identity == the active party member's (`gname[5].72`) is false (114@0x004a).
- Resolved: GPL 114@0x004a/0x0067/0x0099/0x00a8 (S122FDE9, S122616E, S124E127), 122@0x0260, 57@0x0876, 47@0x0d7a. Moved to `creature field of non-creature` (3 → 6): 86@0x0291, 57@0x0b0b (the owner is an info-point object), and 114@0x00ea (`gname[7].73 > 2` of an item, newly reached).
- Effect: S124E127 (the temple's Obj1371_0, "I do as I wish!") no longer sets GF425 and attacks: GPL 114 is code for a party member's fight, and the owner is neither the party member nor creature 7/8. Scenario `register_owner_dialog` (`harness.py --prove`: main FAIL 2/3, this build PASS 3/3).
- Recorded, not fixed (no fixed object): GPL 137@0x10bc tests gname[8] after `GET_LOS(gname[12], name(-88|-37|-90))` in an `&&`: which GET_LOS ran last (short-circuit) decides it. 137@0x115c (`CREATE_NOORDERS_TRIGGER(4444, 137, name(-2145))`) / 0x1170 / 0x119e and 0x11c6 (called from GPL 138's door handlers at 0x0022/0x004a/0x032a/0x035b/0x03d1) test gname[12], which holds whatever the last SET_OTHER anywhere left: runtime VM state. Same for 46@0x0903 (gname[12]), 141@0x04de (gname[12].74), 26@0x0108 (gname[8].19), 164@0x03a4 (gname[7].86). Follow-ups: [gap-cond-other1-runtime](/tasks/gap-cond-other1-runtime.md), [gap-cond-noncreature-fields](/tasks/gap-cond-noncreature-fields.md).
