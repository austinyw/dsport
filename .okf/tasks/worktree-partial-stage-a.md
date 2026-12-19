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
In a worktree, a translator change plus `build_game.py ab` (and the DS2 equivalent) builds only the task's scenario regions and says so; `--full` and the gate build everything; a gate on a partial src is refused. (The day-of-workers count moved to [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md), per user, 2026-12-18.)

## Result
**Result (2026-12-18):** in a worktree, `build_game.py a|ab` / `build_ds2.py a|ab` with no region ids build only the regions the task's `verify:` scenarios and the branch's added/edited scenarios name (every `D1RG..`/`D2RG..` string in them; the start region for one with no `start.area`), picked by the new `tools/partialstage.py` and printed (`ds1: partial Stage A for <slug>: regions 27 (actor_region_palette_cycle); --full builds every region, and the gate needs the full build`); hex ids name regions, `--full` builds all, the main checkout and a task with no scenario of that game build full. A partial of 4 regions or fewer translates serial with no pool slot (`build pool (ds1 Stage A): serial, no pool slot`). The Stage A stamp names a partial's regions (`buildstamp.write_a(partial=)`); `buildstamp.stale(full=True)` calls it stale, `harness.py --gate` refuses it (`PARTIAL BUILD (ds2): Stage A is partial (regions 32): the gate needs the full Stage A (--full)`, exit 2, even with `--stale-ok`), and `session.py gate --build/--missing`, its seed-gap rebuild and workers.py's gate retry build `ab --full`. Ordinary harness runs print a `NOTE` that the build is partial. `partialstage.py` is in `buildstamp.NOT_BUILD`, so it is no build input. Docs: AGENTS.md session loop (BUILD line), task-workflow (`verify:` bullet), pitfalls.md.

Evidence: DS1 `ab` in this worktree picked region 27: Stage A-partial 42.8 s serial (48.7 s with a 2-worker pool, same `D1RG27.yaml`), Stage B 4.2 s (`DS_JOBS=1`; the first try waited for a Stage B slot until the session's time limit stopped it), against the 1,088.6 s full median. DS2 `a 32`: 346.9 s (scripts 283.9 s), Stage B 6.6 s, stamp `partial [50]`. Both gate refusals above were run. Selftests: `partialstage.py --selftest` and `buildstamp.py --selftest` OK, `workers.py --selftest` passes with the new PARTIAL/`--full` rebuild cases, `session.py --selftest` passes its new `a stale Stage A is built full (no partial)` case; its 4 `overlap:` failures also fail on main ([session-selftest-worker-env](/tasks/session-selftest-worker-env.md)).

Limits found: a partial region is not the full build's region (exits to unbuilt regions and cell doors from other regions' scripts are left out): `actor_region_palette_cycle` (PASS in main's baseline) fails on the region-27 partial at `start.pos [4464, 4100] is not a free walkable point`; the NOTE, AGENTS.md and the pitfall say to rerun a fail on `ab --full` before debugging ([partial-stage-a-cross-region](/tasks/partial-stage-a-cross-region.md)). DS2's scripts phase dominates a partial and region 3E ran >10 min, once ending with exit -1 ([ds2-partial-scripts-phase](/tasks/ds2-partial-scripts-phase.md)). The per-worktree full vs partial count over a day of workers cannot be taken in this session: [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md).

Players notice nothing: build tooling only, the shipped (full) build is unchanged.

## Verifier

### Verifier fail 1 (2026-12-18)

Reasons: The mechanism works and I checked it myself. A DS1 `a 27` built one region, ran serial with no pool slot and took 44.9 s. `harness.py --gate` then refused the partial src with exit 2, even with `--stale-ok`. The session.py and workers.py gate paths rebuild with `ab --full`. The task still fails because its Done when ends with "The Result gives full vs partial Stage A builds per worktree over the next day of workers (worker logs or build_times.py) against the numbers above." The Result does not give those numbers. It moves them to the follow-up task partial-stage-a-usage-measure, which says itself that it exists because the parent's Done when asks for them. A follow-up may not carry part of a task's own Done when. These numbers can only exist after the change is merged and workers have run on it for a day. So the author should either have the user change this task's Done when, making the post-merge measurement a separate requirement that partial-stage-a-usage-measure owns, or keep the task open until the measurement is in the Result. Note: my check left a partial DS1 Stage A (region 27) in this worktree's work/ds1/src. A gate or finish here will rebuild it with `ab --full`.

- check-done-when: fail - Most of the task works. In this worktree, `build_game.py a 27` built only that region and printed `build pool (ds1 Stage A): serial, no pool slot` and `ds1 Stage A-partial 44.9 s`. Then `harness.py --gate worktree-partial-stage-a --stale-ok` was refused with `PARTIAL BUILD (ds1): Stage A is partial (regions 27)` and exit 2. `partialstage.py --selftest` passed, and the session.py and workers.py gate paths now pass `ab --full`. But the last Done when line (the Result gives full vs partial Stage A builds per worktree over the next day of workers) is not met: the Result moves it to partial-stage-a-usage-measure.
- check-scenarios: n/a - `git diff main...HEAD --stat` shows no file under tests/scenarios/, and the task names no verify: scenario.
- check-behavior: n/a - The diff only touches build and gate tooling (partialstage.py, buildstamp, build_game/build_ds2, harness check_build, session/workers) and docs. The shipped build is a full build, which `--full` and the gate still produce, so players see no change.
- check-loosened: n/a - The branch changes nothing under tests/, and `receipt.py --loosened` lists nothing.
- check-todo-delta: n/a - This is a build-workflow task. It changes no translator (tools/ds1_*/ds2_*) or script patches.
- check-followups: fail - Of the three tasks filed, partial-stage-a-cross-region and ds2-partial-scripts-phase are new scope. But .okf/tasks/partial-stage-a-usage-measure.md says itself that it exists because the parent's "Done when" asks for these numbers, so it carries part of this task's own Done when rather than new scope.

## Open question (needs-user, 2026-12-18)

The verifier passed every mechanism check (partial build, serial no-pool, gate refusal, `ab --full` gate paths) and failed only the last Done when line: "The Result gives full vs partial Stage A builds per worktree over the next day of workers". Those numbers cannot exist before this branch is merged: workers only build partial once `partialstage.py` is on main, and the verifier will not let the follow-up [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md) carry part of this task's Done when. No worker session can close this alone. Please pick one:

1. **Change this task's Done when** (recommended): drop the last line here; the post-merge measurement becomes [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md)'s own requirement (promote it once this merges). Then set `task_state: open` here and the next worker sets `done` with the Result as it is.
2. **Merge without the verifier** by hand (`session.py finish worktree-partial-stage-a`), then let this task stay open until a later session adds the day's numbers to its Result.

Tried: nothing more can be measured in this worktree; its own builds (DS1 region 27: 42.8 s / 44.9 s partial vs 1,088.6 s full median) are already in the Result.

Still open (2026-12-18, resumed session): no answer to the choice above was found (main's copy of this file and the worker logs have none). The `task_state: open` came from workers.py's automatic finish refusal (below), not from the user. Pick 1 or 2.

Still open (2026-12-18, third session, after Gate failure 1): again no answer (main's copy of this file has none; `task_state: open` came from the gate failure). This session fixed the gate's cause, the merge conflict with main: `build_pool` now takes main's `slot`/`max_workers` (Stage B, stage-b-no-pool-slot) and this branch's `serial`; the board was regenerated. `py_compile`, `partialstage.py --selftest` and `buildstamp.py --selftest` pass after the merge. The same Done-when question is open on [stage-b-no-pool-slot](/tasks/stage-b-no-pool-slot.md); one answer can settle both.

About Finish refusal 1: after the needs-user session, workers.py gated (`receipts needed for no game`) and ran `finish` itself (a needs-user commit is merged without a verifier). Finish then found the DS1 receipt stale, most likely because main moved between the gate and finish. Its `--gate` retry runs main's workers.py, which predates this branch: it does not know the `PARTIAL BUILD` refusal and never rebuilds with `--full`, so on the verifier's partial region-27 DS1 src the retry could only fail. This bootstrap problem ends once this branch is merged. In this session `build_game.py ab --full` rebuilt DS1 in full (exit 0; Stage A waited 17.3 min for a pool slot, Stage B 65.0 s, 32 areas). Afterwards `buildstamp.stale(full=True)` is `None` for ds1 and ds2, and `receipt.check('main', <branch>, ...)` now reports no problem for ds1 or ds2.

Still open (2026-12-18, fourth session, after Finish refusal 2): again no answer (main's copy of this file has none; the `open` came from workers.py's refusal handler). Cause of refusal 2: the gate (log `w5-20261218-101305-gate.log`) ran 127 min (DS2 Stage A 6,152.9 s, 1,800.5 s of it pool wait) and passed both games at 12:20:19; meanwhile main merged dialog-portrait-switch (676d4a70, 12:01:37), so finish at 12:22 found both receipts stale. workers.py's `handle_finish_refusal` then reran `harness.py --gate` in the worktree without merging main first, so the retry gated the same old HEAD and finish refused again. `session.py start` has now merged main (1625b61e), so the next gate keys the right tree. The retry gap is filed as [finish-retry-merge-main](/tasks/finish-retry-merge-main.md). Pick 1 or 2 above.

Still open (2026-12-18, fifth session, after Gate failure 2): again no answer. Neither main's copy of this file nor stage-b-no-pool-slot (still needs-user) has one. The `open` came from the gate-failure handler. Cause of gate failure 2: the gate (log `w5-20261218-122442-gate.log`) built and passed DS1, then rebuilt DS2 Stage A (6,654.4 s, 1,800.4 s of it pool wait) from HEAD 91cf8541. During that build, at 13:50, main was merged into this branch as b5a4d33b. It used git's default message `Merge branch 'main' into ...`, so it came from neither `session.py reconcile` nor the gate itself. That merge changed DS2 Stage A inputs (`tools/build_ds2.py`, `paths.py`, `resources.py`, `translate/bafbuild.py`), so when the DS2 gate ran, the Stage A it had just built was already stale. No code in this branch is at fault. Main has moved again since (8112d245), so the next gate rebuilds both games either way. This shows how costly a full DS2 gate is (about 2 h): the less main moves during it, the better. Pick 1 or 2 above.

Still open (2026-12-18, sixth session, after Finish refusal 3): again no answer (main's copy of this file and stage-b-no-pool-slot, still needs-user, have none). The `open` that resumed this session came from workers.py's refusal handler, which reran `harness.py --gate` without merging main ([finish-retry-merge-main](/tasks/finish-retry-merge-main.md)), so finish found the DS2 receipt of 15:50:38 stale again. `session.py start` merged main (70b2ec43); after it `py_compile` of the touched tools and `partialstage.py`, `buildstamp.py` and `workers.py --selftest` pass. Each such loop costs a ~2 h gate; please answer 1 or 2 above (or set this task `parked`) so workers stop reclaiming it.

Still open (2026-12-18, seventh session, after Finish refusal 4): again no answer; pick 1 or 2 above. This session found the real cause of refusals 3 and 4, and it was deterministic, not main moving. Finish runs main's `receipt.check`. Main's `buildstamp.game_modules` walks every import, including ones inside functions, and main's `NOT_BUILD` does not list `partialstage.py` yet. So the walk followed `partialstage.task_scenarios`' `import receipt` and added 13 tool modules (`session.py`, `receipt.py`, `kb.py`, ...) to ds1/ds2 (82/88 modules against the branch's 69/75). Every receipt of this branch was therefore keyed `0fece0fc...` at finish against `f092d4d6...` in the worktree. The fix (commit after 288685ea) loads `receipt` with `importlib.import_module`, which the AST walk does not follow. Afterwards main's and the branch's `key(..., game='ds1')` are both `f092d4d6...`, the same as the existing receipt. Main's `receipt.check('main', <branch>, ...)` now prints `problems []`, where before it printed both "is stale" lines. `partialstage.py --selftest` passes. The walk's gap (it uses the running code's `NOT_BUILD`, not the keyed tree's) is filed as [receipt-walk-tree-not-build](/tasks/receipt-walk-tree-not-build.md).

## Finish

### Finish refusal 1 (2026-12-18)

Reason: --gate retry failed for ds1,ds2 (originally:  (nothing merged), the suite gate (finish-suite-gate): ds1: the suite receipt of 2026-12-18 08:44:57 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a` in the worktree (after its build), c)

## Gate

### Gate failure 1 (2026-12-18)

Reason: `session.py gate worktree-partial-stage-a --missing` exit 3, output in D:\Downloads\gemrb\dsport\work\worker-logs\w5-20261218-101130-gate.log, its end: GATE worktree-partial-stage-a: merging main failed: Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Auto-merging tools/build_game.py CONFLICT (content): Merge conflict in tools/build_game.py Automatic merge failed; fix conflicts and then commit the result. RECONCILE FIRST: in the worktree run `git merge main`, resolve .okf/tasks/index.md, tools/build_game.py, commit, then run the gate again

### Finish refusal 2 (2026-12-18)

Reason: after --gate retry, finish refused:  is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a` in the worktree (after its build), commit, then finish again ds2: the suite receipt of 2026-12-18 12:22:37 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a --ds2` in the worktree (after its build), commit, then finish again

### Gate failure 2 (2026-12-18)

Reason: `session.py gate worktree-partial-stage-a --missing` exit 1, output in D:\Downloads\gemrb\dsport\work\worker-logs\w5-20261218-122442-gate.log, its end:  D:\Downloads\gemrb\dsport\.claude\worktrees\worktree-partial-stage-a\work\ds2\merged\baf 467 CRE names compiled 141 areas from D:\Downloads\gemrb\dsport\.claude\worktrees\worktree-partial-stage-a\work\ds2\merged\areas packed area art into 141 BIFC archives compiled 11 stores 4 pregens 99 DS2 creature spells 16 DS2 monster powers dialog.tlk: 13738 strings anims: every creature animation has all its stance BAMs timing: ds2 Stage B 101.5 s (1 workers): dialogs 40.1, scripts 18.0, areas 14.2, area-art-pack 12.9, check-anims 8.3, assets 5.2, merge 2.0, stores-pregens-spells 0.7, start-gui-cfg 0.1, pool-wait 0.0 built D:\Downloads\gemrb\dsport\.claude\worktrees\worktree-partial-stage-a\build\ds2 | start area D2RG32 | cfg D:\Downloads\gemrb\dsport\.claude\worktrees\worktree-partial-stage-a\build\darksun-ds2.cfg GATE ds2: tools\harness.py --gate worktree-partial-stage-a --ds2 STALE BUILD (ds2): Stage A inputs changed since Stage A (91cf8541): tools/build_ds2.py, tools/paths.py, tools/resources.py, tools/translate/bafbuild.py rebuild: D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe tools/build_ds2.py ab --full (or pass --stale-ok to run anyway) GATE worktree-partial-stage-a: failed: ds2

### Finish refusal 3 (2026-12-18)

Reason: after --gate retry, finish refused:  is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a` in the worktree (after its build), commit, then finish again ds2: the suite receipt of 2026-12-18 15:50:38 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a --ds2` in the worktree (after its build), commit, then finish again

### Finish refusal 4 (2026-12-18)

Reason: after --gate retry, finish refused:  is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a` in the worktree (after its build), commit, then finish again ds2: the suite receipt of 2026-12-18 15:54:51 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate worktree-partial-stage-a --ds2` in the worktree (after its build), commit, then finish again

## User answer (2026-12-18)
**1** (user): the last Done when line is dropped; the post-merge full vs partial count is [partial-stage-a-usage-measure](/tasks/partial-stage-a-usage-measure.md), promoted now. The code was already merged (2d76fd8f); the Result stands as written.
