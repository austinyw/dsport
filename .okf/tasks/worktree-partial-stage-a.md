---
type: task
title: 'Worktrees: prefer a partial Stage A while iterating'
description: 'A partial Stage A (named regions on top of the seeded src) takes ~1 min (DS1) / ~5 min (DS2) against ~18 / ~39 min for a full one, yet worktrees run full ab builds for most changes. Make iteration builds partial by default and keep one full build for the gate.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/build_game.py, tools/build_ds2.py, tools/session.py, AGENTS.md, .okf/project/task-workflow.md]
tags: [build, workflow]
verify_none: Build workflow; proof is build_times.py / worker-log numbers before and after, plus gate builds still being full.
---

# Worktrees: prefer a partial Stage A while iterating

**Opened (user, 2026-12-18)**, from the build-speed review.

## Numbers
- `tools/build_times.py` (2026-12-17): median full Stage A 1,088.6 s DS1 / 2,315.1 s DS2 (incl. pool wait); partial (`A-partial`, 1 worker, no pool) 68.9 s DS1 / 282.4 s DS2.
- [build-time-usage-survey](/tasks/build-time-usage-survey.md) (2026-12-12): worktrees ran ~52 `ab` builds a day, ~29 h/week, even though `start` seeds Stage A from main.

## Today
`build_game.py a <regions>` / `build_ds2.py a <regions>` build only those regions (`extract(regions)`, phase label `A-partial`); a partial without the start region starts at its entry. AGENTS.md/task-workflow say a one-region build is for iteration only and the gate needs the full build.

## Approach (suggested)
1. Find why worktrees build full: a touched Stage A input (`buildstamp.changed(..., 'a')`) forces `ab`. For a translator change, the regions worth rebuilding while iterating are the ones the task's scenarios load (their `area`/region), plus any the worker names.
2. Make the default iteration build in a worktree partial for those regions (e.g. `build_game.py a` with no regions in a worktree picks them from the claimed task's `verify:` scenarios, printing which; `--full` forces the whole build), and run partial builds without a pool slot when they are serial anyway.
3. Keep the gate honest: `session.py gate --build` / `harness.py --gate` still require a full Stage A (the receipt must not accept a partial src); say so where the build prints it.
4. Update AGENTS.md (Tests) and task-workflow so workers iterate partial and build full once before the gate.

## Done when
In a worktree, a translator change plus `build_game.py ab` (and the DS2 equivalent) builds only the task's scenario regions and says so; `--full` and the gate build everything; a gate on a partial src is refused. The Result gives full vs partial Stage A builds per worktree over the next day of workers (worker logs or `build_times.py`) against the numbers above.

## Result
**Result (2026-12-18):** in a worktree, `build_game.py a|ab` / `build_ds2.py a|ab` with no region ids build only the regions the task's `verify:` scenarios and the branch's added/edited scenarios name (every `D1RG..`/`D2RG..` string in them; the start region for one with no `start.area`), picked by the new `tools/partialstage.py` and printed (`ds1: partial Stage A for <slug>: regions 27 (actor_region_palette_cycle); --full builds every region, and the gate needs the full build`); hex ids name regions, `--full` builds all, the main checkout and a task with no scenario of that game build full. A partial of 4 regions or fewer translates serial with no pool slot (`build pool (ds1 Stage A): serial, no pool slot`). The Stage A stamp names a partial's regions (`buildstamp.write_a(partial=)`); `buildstamp.stale(full=True)` calls it stale, `harness.py --gate` refuses it (`PARTIAL BUILD (ds2): Stage A is partial (regions 32): the gate needs the full Stage A (--full)`, exit 2, even with `--stale-ok`), and `session.py gate --build/--missing`, its seed-gap rebuild and workers.py's gate retry build `ab --full`. Ordinary harness runs print a `NOTE` that the build is partial. `partialstage.py` is in `buildstamp.NOT_BUILD`, so it is no build input. Docs: AGENTS.md session loop (BUILD line), task-workflow (`verify:` bullet), pitfalls.md.

Evidence: DS1 `ab` in this worktree picked region 27: Stage A-partial 42.8 s serial (48.7 s with a 2-worker pool, same `D1RG27.yaml`), Stage B 4.2 s (`DS_JOBS=1`; the first try waited for a Stage B slot until the session's time limit stopped it), against the 1,088.6 s full median. DS2 `a 32`: 346.9 s (scripts 283.9 s), Stage B 6.6 s, stamp `partial [50]`. Both gate refusals above were run. Selftests: `partialstage.py --selftest` and `buildstamp.py --selftest` OK, `workers.py --selftest` passes with the new PARTIAL/`--full` rebuild cases, `session.py --selftest` passes its new `a stale Stage A is built full (no partial)` case; its 4 `overlap:` failures also fail on main ([session-selftest-worker-env](/tasks/session-selftest-worker-env.md)).

Limits found: a partial region is not the full build's region (exits to unbuilt regions and cell doors from other regions' scripts are left out): `actor_region_palette_cycle` (PASS in main's baseline) fails on the region-27 partial at `start.pos [4464, 4100] is not a free walkable point`; the NOTE, AGENTS.md and the pitfall say to rerun a fail on `ab --full` before debugging ([partial-stage-a-cross-region](/tasks/partial-stage-a-cross-region.md)). DS2's scripts phase dominates a partial and region 3E ran >10 min, once ending with exit -1 ([ds2-partial-scripts-phase](/tasks/ds2-partial-scripts-phase.md)). The per-worktree full vs partial count over a day of workers cannot be taken in this session: [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md).

Players notice nothing: build tooling only, the shipped (full) build is unchanged.