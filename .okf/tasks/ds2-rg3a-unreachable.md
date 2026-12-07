---
type: task
title: 'DS2: D2RG3A unreachable from D2RG32 (D2RG39 has no exits)'
description: 'tools/area_reach.py on a DS2 build (main 2026-12-04 and the ds2-ward-door-stairs branch) reports D2RG3A not reachable: its only edge is D2RG3A -> D2RG39 (S09607F2), and D2RG39 has no outgoing edge. ds2-region-reachability reported 17/19 with only D2RG43/44 out, so this is new or was hidden.'
status: draft
task_state: done
verify_none: translator change checked by tools/area_reach.py (from D2RG32 19/19 areas reachable); no scenario reaches D2RG3A yet
parent: ds2-ward-door-stairs
priority: 3
size: S
depends_on: [/tasks/ds2-region-reachability.md]
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/driver.py, tools/area_reach.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2: D2RG3A unreachable from D2RG32 (D2RG39 has no exits)

**Opened (agent, 2026-12-04):** while finishing [ds2-ward-door-stairs](/tasks/ds2-ward-door-stairs.md). `area_reach.py work/ds2/merged`: `D2RG39 -> ` (empty), `D2RG3A -> D2RG39 (S09607F2 +12)`, `from D2RG32: 18/19 areas reachable; not reachable: ['D2RG3A']` (main's own build: 16/19 with D2RG43/44 also out).

## Do
- Find the DS2 way into region 0x3A (GPL/MAS TELEPORT to region 58) and why it is not translated: a regression since ds2-region-reachability (bisect with an older build) or an edge area_reach does not see.

## Done when
`tools/area_reach.py` reaches D2RG3A from D2RG32.

## Result (agent, 2026-12-06)
- **The ways in** (GPL listings, `TELEPORT(32766, 58, ...)`): GPL 95@0x02b1 runs inside region 58 (the barrier), so only two ways lead in from outside: the Old Digs passage in D2RG39 (GPL 269@0x0187 -> @0x01fc "Go down?", @0x031d) and Winchester's tunnel (GPL 82@0x0dba, menu entry "Yes, let's go now." of his talk @0x0689, reached from the tremor handler @0x01ad that his whistle's NOORDERS trigger starts).
- **Passage**: its move box (D2RG390B, a mid-map wide strip) is gated on walker facing `== 0/1/7/2/6`; `walk_in_facing` gives {0, 4}, so `== 0` stays a TODO and the body is skipped. Not fixed here: [ds2-rg39-passage-facing](/tasks/ds2-rg39-passage-facing.md).
- **Winchester (fixed)**: the tremor dialog branches on `gname[4] == 58` / `== 56` (current region). One dialog S082F8A8 was started from the area scripts of regions 0x37 and 0x39 (hosts `('area', 5111, 55)`, `('area', 5836, 57)`), so the region stayed unknown, "assumed true" took the region-58 branch (GPL 83's return trip), and the menu path to 0x0dba was never built. Now (a) area-script and sensor hosts make gname[4] static like move boxes (`core.REGION_HOSTS`, `bafbuild.build_handler`, `driver`), and (b) `Ctx.script_dialog` keeps one copy per region when the started code reads gname[4] (`core.reads_reg_from`): S082F8A8 (0x39), S082F8A9 (0x37), S082F8AA (0x3E), each with a LeaveAreaLUA to D2RG3A.
- **Check**: `area_reach.py work/ds2/src`: `from D2RG32: 19/19 areas reachable` (was 18/19); D2RG37/38/39 -> D2RG3A.
- **Side effects**: DS2 script dialogs 1412 -> 1414 (the two new Winchester copies; S200383D/S200B383 are gone and other GPL 200 dialogs changed), and area scripts of 0x3D/0x3E/0x3F/0x37 now resolve `gname[4]` tests (e.g. GPL 196's NPC walks in 0x3E). DS1 gets three new per-region copies of GPL 66 dialogs (S0662652, S0662CE2, S066A281), no names lost; every dialog a scenario names still exists.
- **After verifier fail 1** (2026-12-06, 1d8e98f9, both games rebuilt): `harness.py --all` 136/136; `--all --ds2` 20/20 (ds2_death_give and ds2_journal_end failed in parallel and passed on rerun; both are in main's baseline-regression-2026-12-06 tasks).
- **TODO sites** (`todo_summary.py`, Stage A of base cff913f5 vs this branch, same worktree, 2026-12-06): DS1 1895 -> 1881 (-14; bodies skipped 391 -> 374); DS2 4878 -> 4909 (+31; assumed true 1202 -> 1205, bodies skipped 855 -> 856). The DS2 rise is code now reached, not new gaps: in region 0x3E the tests `gname[4] == 62` / `== 61` / `!= 63` (GPL 197@0x0100/0x04df/0x054e/0x0712, GPL 200@0x0df3/0x0e07/0x0fca, GPL 218@0x005b/0x01ec) were "body skipped" because the region was unknown; they now resolve, so their bodies translate, and the statements inside that the translator cannot express show up as their own sites (GPL 196@0x0c71..0x0d1c WORD `/=` `*=` and SET of lnum, GPL 197 `>` chains, RANGE, RAND, CLONE of a computed object). By (site, reason) pairs: 3553 -> 3569, 9 region tests gone, 25 inner sites new.
- **Tests** (final code): `harness.py --all` 136/136; `--all --ds2` 19/20: `ds2_death_give` fails (no done event on the D2RG44 trip; pitfalls.md, [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md)). Not this change: the same tree with the three translator files reverted to main failed `ds2_death_give` once and `ds2_journal_end` 3/3 the same way (load timeout entering D2RG44), while the fixed build passed `ds2_journal_end` on rerun.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: Add the TODO-site delta that `.okf/tasks/todo-burndown-metric.md` and AGENTS.md ask translator tasks to record: run `tools/todo_summary.py ds2` and `tools/todo_summary.py ds1` on this branch's Stage A and on main's (same base commit), and put the before/after totals in the task's Result. My read-only count shows DS2 going from 4878 sites (main's build) to 4909 (branch build), so if the rise holds on a same-base comparison, explain it in the Result (for example, the new per-region dialog copies each listing their own TODO sites) or fix it.

- check-done-when: pass - `tools/area_reach.py work/ds2/src` (build stamp 7120be70, same translator code as HEAD) prints `from D2RG32: 19/19 areas reachable; not reachable: none`, while main's build prints `18/19 ... not reachable: ['D2RG3A']`.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty, so no scenario was added or changed.
- check-loosened: pass - `git diff main...HEAD -- tests/` is empty, so no existing expect, wait or timeout was touched.
- check-todo-delta: fail - the task's Result records no before/after TODO totals, and `todo_summary.py ds2` gives 4909 sites on this branch against 4878 for main's build (+31), with no reason given.
- check-followups: pass - the new task ds2-rg39-passage-facing covers the D2RG39 passage's facing test, which is separate from this task's reachability goal that Winchester's tunnel now meets.

### Verifier fail 2 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: ds2-rg3a-unreachable: ds2: flaky (passed only on rerun): ds2_death_give, ds2_journal_end ds2-rg3a-unreachable: merge refused (nothing merged), the suite gate (finish-suite-gate): task ds2-rg3a-unreachable has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `tools/area_reach.py work/ds2/src` (build stamp c377618f; translator code is unchanged since 7120be70) prints `from D2RG32: 19/19 areas reachable; not reachable: none`.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/ tools/` lists only the three tools/translate files, so no scenario was added or changed.
- check-loosened: pass - nothing under tests/ differs from main, so no existing expect, wait or timeout was loosened or removed.
- check-todo-delta: pass - the Result now records DS1 1895 -> 1881 and DS2 4878 -> 4909 with a stated reason; I got 4909/1881 from `todo_summary.py ds2`/`ds1` on this branch and 4878/1895 from `--main`, and comparing `todo_rgn3E.txt` with main's build shows the GPL196 `lnum[11] ==/!= gname[4]` and GPL197 `gname[4] == 62` "body skipped" sites gone, replaced by the GOXY, CLONE, RAND and `>` sites inside those bodies, as the Result says.
- check-followups: pass - the only task this branch files, ds2-rg39-passage-facing, covers the D2RG39 passage's facing test, which is separate scope because reaching D2RG3A is already met through Winchester's tunnel.

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
