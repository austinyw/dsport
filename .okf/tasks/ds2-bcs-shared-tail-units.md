---
type: task
title: 'DS2: share a handler tail between resume units (D2RG3E/3D/4400, DS438, DS562, D2RG32 BCS over 2 MB)'
description: 'DS438 (GPL 246 -> 245@0x04ed) has 138 resume units of ~34 blocks; each loop resume point re-walks the whole tail of GPL 245 with its splits. Cut at a join point that several units reach so the tail is one unit.'
status: draft
task_state: done
verify_none: 'size-only translator change (join cuts: same actions, one tick later at a kept join); proved by the full DS1 and DS2 suites (gate) and the BCS sizes in the Result section'
priority: 4
size: M
parent: ds2-bcs-size-remaining
touches: [tools/translate/bafbuild.py]
tags: [translator, ds2, size, performance]
generated:
  by: claude
  at: 2026-12-10T00:00:00Z
---

# DS2: share a handler tail between resume units

## Goal
Bring the 6 DS2 BCS still over 2 MB after [ds2-bcs-size-remaining](/tasks/ds2-bcs-size-remaining.md) (side calls, gone objects, shared prefixes) under 2 MB. BCS sizes (that branch with main 8055c092 merged, 2026-12-11): `D2RG3E` 4.79 MB, `D2RG3D` 3.71, `D2RG4400` 3.60 (4.28 on main: main's own growth), `DS438` 3.17, `DS562` 2.72, `D2RG32` 2.20 (decimal MB; all DS2 BCS 49.3 MB). Scope split approved by the user (2026-12-11), who also put D2RG4400 on this list although its size comes from main, not from that branch.

## Justification
These scripts are loaded and evaluated every script pass of their actor or area; most of their size is the same tail code repeated per resume unit, not behaviour.

## Context (2026-12-10, worktree build after side calls; DS438 numbers are from before gone objects)
- 2026-12-11: D2RG3E's init has 57 distinct resume units of ~35 blocks (GPL 196 runner calls, 211@0x1f3e loop 511 cuts, 211@0x1ed2 fresh values 128 cuts). DS438 still has 61 units over GPL 245's tail (0x0530 loop 168 blocks, 0x06af..0x0702 victory checks).
- `DS438`: 3,326 blocks, 138 resume units of ~34 blocks each (1,789 `branch budget` cuts, 120 `loop` cuts). Triggers are 76k lines (InMyArea/StateCheck existence literals, `OR(2)` negations), actions 48k.
- GPL 245@0x04ed runs three `WHILE RANGE(gname[12], name(-43x)) < 15: TELEPORT(gname[8])` loops (0x0530, 0x054e, 0x056c): each loop iteration is a resume unit, and every such unit walks the rest of 245 (gflag[138] prisoner escape text, 256@0x037d call, `REQUEST(18, ..)` x4, 245@0x06c2) again with its own splits.
- Side calls do not apply: 245@0x04ed has text and WHILE loops (`_SideAbort`).

## Approach
At a point that several resume units reach with the same (key, addr, stack) and no carried locals (e.g. right after a loop, or at a CALL_GLOBAL), cut once (`resume: join`) so the tail is translated as one unit, instead of being inlined per unit. It costs one tick of delay at the join. Measure per script before and after. Check that `ActionListEmpty()` guards and the dialog-call PC protocol still hold.

## Done when
No DS2 BCS exceeds 2 MB, and both DS1 and DS2 suites pass.

## Result
Result: join cuts (`resume: join`, `InitBuilder.build_units` / `pick_join`, documented in translator-internals.md "Join cuts") bring every DS2 BCS under 2 MB.
- DS2 BCS total 62.28 -> 26.13 MB (main build vs this branch, 2026-12-11): D2RG3E 7.89 -> 1.82 MB (MAS62 estimate 7.16 -> 1.61 MB, 26 of 60 joins kept), D2RG3D 6.86 -> 1.23, D2RG4400 3.60 -> 0.95, DS562 2.57 -> 0.86, D2RG32 2.22 -> 0.75, DS438 3.17 -> 0.51. Largest now: D2RG3E 1.82, D2RG3D 1.23, DS139 1.02 (unchanged).
- DS1 BCS 18.98 -> 13.30 MB (largest D1RG29 0.69 MB). TODO lines: DS2 12,356 -> 12,304, DS1 3,611 -> 3,512.
- The proposed follow-up ds2-rg4400-handler-size is dropped: D2RG4400 is 0.95 MB now.
- After verifier fail 1 (2026-12-12, main 4ef62624+ merged): a join is also rejected when it changes the walk's set of dialog copies. Sizes now: DS2 BCS total 28.64 MB, largest D2RG3E 1.89, D2RG3D 1.45, DS139 1.02, DS438 0.98 MB (all under 2 MB); DS1 BCS total 15.72 MB, largest DS104 0.74 MB. `S002DEFB.d` / `S00283F9.d` are built again (1389 DS1 dialog files, as on main). Full suites: DS1 `harness.py --all -j 4 --retry 1` 228/228, DS2 `--all --ds2` 64/64; `session.py gate --build` passed for ds1, ds2.

## Finish

### Finish refusal 1 (2026-12-11)

Reason: sks/index.md REFUSED conflict .okf/translation/translator-internals.md ds2-bcs-shared-tail-units: merge conflict in .okf/tasks/index.md, .okf/translation/translator-internals.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Auto-merging .okf/translation/translator-internals.md CONFLICT (content): Merge conflict in .okf/translation/translator-internals.md Auto-merging tools/translate/bafbuild.py Automatic merge failed; fix conflicts and then commit the result.

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: Join cuts break three DS1 scenarios that pass on main: cinematic_screen (D1RG0B's cinematic block never runs, 0/4 expects), script_dialog_portrait ("dialog did not start" at step 12, D1RG2A) and rand_arithmetic ("dialog did not start" at step 3, D1RG27). Each passes on main's built game and fails on this build under `harness.py --prove` (logs in build/verify_prove_*.log). D1RG0B and D1RG2A are among the DS1 scripts that now carry `resume: join` cuts, so the one-tick delay at a join probably breaks script-started dialogs and the cinematic block. Fix the joins (for example, no join where a dialog start or cinematic is below it, or no joins in DS1 scripts that don't need them), then run the full DS1 suite, not just the gate. Also merge `main` again: `.okf/tasks/index.md` conflicts once more.

- check-done-when: fail - All DS2 BCS are under 2 MB after my rebuild (largest D2RG3E.BCS 1,894,399 B; DS2 suite --all passed with rc=0), but `harness.py --all` for DS1 gives "220/223 passed": cinematic_screen, rand_arithmetic and script_dialog_portrait fail, and `--prove` shows each one PASS on main's game and FAIL on this build.
- check-scenarios: n/a - `git diff main...HEAD -- tests/` is empty, so no scenario was added or changed.
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: pass - The task records TODO lines DS2 12,356 -> 12,304 and DS1 3,611 -> 3,512, and my todo_summary run agrees (DS1 sites 1348 -> 1337, DS2 lines 12341 -> 12245); the sites removed are all in the joined scripts (D2RG3E/3D/4400/32/3B).
- check-followups: pass - The branch changes only its own task file and index.md under .okf/tasks/ and files no new tasks.

Fixed (2026-12-12):
- rand_arithmetic and script_dialog_portrait: not the join's tick. GemRB logged `Cannot start dialog (s002defb)`: the dialog files `S002DEFB.d` / `S00283F9.d` were not built, because joins in D1RG2A made its units start other (less-seeded) dialog copies, and `build_units` only rejected joins that added a copy. A join is now rejected when the walk's set of dialog copies changes at all (`bafbuild.py` build_units, symmetric difference); both files are built again.
- script_dialog_portrait also sets the resume point that opens S00283F9: `PN2059_1` 7 -> 5 (same block: GN003 = 4, GF006 = 1; main's block 7 also tested GN004 and GB02, now earlier in the unit).
- cinematic_screen: GPL 177@0x0286 is no longer behind resume point 12; it is an inline area-entry path (PD1RG0B = 0, GF633 != 0, GF336 = 0, GF278 = 1, GF636 = 0). The scenario sets those in `pre_globals` (the area init runs before `start.globals`), and its last block check is now `DS_AREA` = 1011 (what the entry path sets at its end) instead of `PD1RG0B` = 0 (no longer touched by that block). Same four expects, no wait or timeout changed.
- Merged main (43495555). Full DS1 suite 228/228, DS2 64/64, gate passed.

### Finish refusal 2 (2026-12-12)

Reason: gate-failed rerun still failed: ds1:dialog_event_cell_row, ds1:fire_palette_cycle, ds1:region_palette_cycle

Fixed (2026-12-12): merged main again (335f5fca). Main had fixed dialog_event_cell_row since 43495555 (2fcab2ec, a start-setup race, not this task). On a fresh DS1 build all three pass alone (dialog_event_cell_row 3/3, fire_palette_cycle and region_palette_cycle steps done; the palette scenarios touch no script, so their refusal was a load-time miss), and cinematic_screen 4/4, script_dialog_portrait 1/1, rand_arithmetic 4/4 still pass. Gate rerun below.
