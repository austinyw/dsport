---
type: task
title: 'Seed worktrees from main''s last good Stage A, so only tasks that change Stage A inputs rebuild it'
description: 'Two thirds of worker sessions rebuild Stage A, though only a third of tasks change a Stage A input: main''s Stage A is mostly mid-rebuild or older than HEAD. Keep a last-good copy and let a task that touches no Stage A input build only Stage B on it.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/session.py, tools/build_game.py, tools/build_ds2.py, tools/buildstamp.py, tools/buildlock.py, .okf/pipeline/plaintext-sources-pipeline.md, .okf/project/task-workflow.md, .okf/project/working-rules.md, .okf/project/pitfalls.md]
verify: [ds1_default_party, ds2_allegiance]
tags: [build, memory, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:30:00Z
---

# Stage A only when a task needs it

**Opened (user, 2026-12-12):** from the "20 workers" discussion after [build-pool-wait-log](/tasks/build-pool-wait-log.md): Stage A builds are the longest builds and the biggest memory users, so building Stage A only when a task changes its inputs is the main lever for running more workers.

## Context
- Measured 2026-12-12 (scratch scripts, history since 2026-12-01): of 924 task merges, 34% changed a Stage A input (a `tools/` build module); 66% did not (10% Stage B inputs only, 15% scenarios or run tools only, 41% no build input).
- Of 351 worker sessions 2026-12-10..12, only 70 seeded Stage A from main (`SEEDED work/...`). `session.seed_work` refused 135 because main's Stage A was being rebuilt (build lock held, never waited for) and 46 because main's Stage A stamp predates HEAD's `tools/` blobs. With ~28 Stage-A-changing merges a day, main's Stage A is almost always mid-rebuild or behind HEAD.
- A refused seed means a full `ab`: DS2 Stage A held a pool slot for 26 min in the build-pool-wait-log gate (6 workers), DS1 11-18 min; Stage B alone is ~1 min (DS1) / ~1.5 min (DS2).
- `buildstamp.stale()` asks for `ab` when any `tools/` build input differs from the Stage A stamp, so even a copied older Stage A would be rebuilt at once.

## Approach
1. **Last-good copy**: main's Stage A build (mainbuild.py serve, `build_game.py`/`build_ds2.py` a) writes into a staging folder and swaps it in when done, keeping `work/<game>/src` (and its stamp) whole and readable while a rebuild runs. Seeding takes the build lock only for the swap, not for the whole Stage A.
2. **Seed when the task does not change Stage A**: `seed_work` copies the last-good Stage A whenever the worktree's own changes (against its fork point) touch no Stage A input, even if main's stamp predates HEAD's tools. The worktree records which commit its Stage A came from.
3. **Stage A staleness against the task, not HEAD**: in a worktree, `buildstamp.stale()` asks for `ab` only when the branch changed a Stage A input since the fork point (or the demo inputs differ), not when main moved on before the fork. Main's own rebuild keeps today's strict check.
4. **Finish gate**: a branch that changed a Stage A input still gates on its own full `ab`; others gate on the seeded Stage A plus their Stage B. Main's rebuild and baseline after the merge stay the check for interactions with Stage A changes merged in between (as for the 18 baseline-regression tasks so far).
5. Docs: plaintext-sources-pipeline.md (build time), task-workflow.md (start output), pitfalls if a stale-Stage-A false fail shows up.

## Justification
Stage A is the long, memory-heavy part of every build (about 15 GB for DS2 at full width), and two thirds of sessions run it while only one third need it. Cutting the needless rebuilds frees build-pool slots and commit, which are what limit how many workers can run.

## Done when
- A worker session whose task changes no Stage A input seeds Stage A while main's Stage A is being rebuilt, and its first build is `b` (start output and its build log).
- A task that changes a Stage A input still builds `ab`.
- Post-merge measurement (owned by the follow-up [stage-a-seed-share-check](/tasks/stage-a-seed-share-check.md), not a gate for this task): after a day of workers, the share of sessions that seeded (`SEEDED` lines in work/worker-logs) is compared with the share of tasks that change no Stage A input, against 70 of 351 before. Measured 2026-12-12 05:50-14:55 (stage-a-seed-share-check): 30 of 30 fresh claims seeded both games (60 of 60 SEEDED lines, 0 "not copied" or `ab` notes; the 8 adopted resumes don't seed, by design). 11 of the 23 merged sessions changed no Stage A input. One false gate fail came from a seed older than the fork (pitfalls.md).

## Result
**Result (2026-12-12, done):** worktrees seed main's last good Stage A unless the branch itself changes a Stage A input.
- `buildlock.stage_a` (`WORK/.stage-a.lock`): `build_game.extract`, `build_ds2` Stage A and `refresh_rules` hold it only while they swap/rewrite `work/<game>/src` and its stamp; `session.seed_work` copies under it (waits up to 120 s) instead of the whole-build `.build.lock` (approach 1: the `src.next` staging swap already existed).
- `seed_work` seeds whenever the branch's `tools/` changes since `git merge-base HEAD main` touch no file in main's Stage A stamp, even if the stamp predates HEAD, and writes `work/<game>/seed.json` (`a`: stamp id, `from`: main's commit, `fork`). `SEEDED` lines add `fork <sha>` when the stamp is older than the fork.
- `buildstamp.stale()`: with a seed record whose stamp id matches, only tools/ paths whose current blob differs from the fork's ask for `ab`; no record (main) or a rebuilt stamp keeps the strict rule. Gate and harness both use `stale()`, so a non-Stage-A task gates on seeded A + its own B (approach 3, 4); `mainbuild` unchanged (main has no seed record).
- Checked in a scratch worktree at main (`git worktree add --detach`, removed after): seed of DS1 and DS2 from a 64b8f59c stamp with fork 0cfc0105 -> `SEEDED ... fork 0cfc0105`; stale() with a stamp predating the fork on `tools/rules.py` -> only `b` (no game stamp); branch edit of `tools/rules.py` or `tools/actors.py` -> `ab` "the branch changed Stage A inputs since its fork"; `seed.json` removed -> strict `ab`; branch edit before seeding -> seed refused; seed while another process held `.build.lock` -> SEEDED (3 s); seed while `.stage-a.lock` held with wait=2 -> refused with the swap-lock note, then seeded once free.
- Done-when item 1, real run (2026-12-12, after verifier fail 1): a `git clone --shared` of this branch with its branch renamed `main` (D:\Downloads\gemrb\seed-clone, removed after), so a fresh worktree `task/demo` forks from a `main` that holds this code and changes no Stage A input, which is what a worker sees after the merge. At 04:31:06 main's real `work/.build.lock` was held by a running build of main (a probe with `timeout=0` got TimeoutError; `work/ds1/src.next` present); `session.seed_work(demo, DS1)` (DS_WORK = main's work) printed `SEEDED work/ds1/src from main's Stage A (57ce75b3, fork 00d65f55, 5 s): build the game with build_game.py b ...`, with seed.json `{"a": "4e65519ceed1987c", "from": "57ce75b3", "fork": "00d65f55..."}`. In the demo worktree `buildstamp.stale()` -> `{'stage': 'b', 'why': 'no game stamp ...'}` (the stamp is 57ce75b3, older than the fork, yet no `ab`); `build_game.py b` -> exit 0, `built ...\demo\build\ds1 | start area D1RG2A` (it waited 30 min for a busy build pool and ran serial); `stale()` afterwards -> None.
- Done-when item 3 is a post-merge measurement, owned by [stage-a-seed-share-check](/tasks/stage-a-seed-share-check.md) (proposed), which also checks seeded worktrees for false gate fails.

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: Done-when items 1 and 3 are not met on this branch; they were moved into the proposed follow-up stage-a-seed-share-check, which is this task's own Done when, not new scope. The author should either show item 1 with a real run (a worktree whose branch changes no Stage A input, seeded while main's `.build.lock` is held, with its start output and a first build of `b` in build/build.log) and reword item 3 as a post-merge measurement that the follow-up owns, or keep this task open (not done) until those runs exist; as it stands the task is marked done with two of its three Done-when items unproven.

- check-done-when: fail - Only item 2 is supported, by this branch's gate log (`GATE ds1: building (tools changed since Stage A (64b8f59c): tools/build_ds2.py, tools/build_game.py)`); items 1 and 3 have no run behind them, the task's Result defers both to a follow-up, and my own test of seeded `stale()` was blocked by the permission classifier.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty, so the branch adds or changes no scenario.
- check-loosened: n/a - `git diff main...HEAD -- tests/` is empty, so no expect, wait or timeout changed.
- check-todo-delta: n/a - This is build-infrastructure work (`tools/session.py`, `buildstamp`, `buildlock`, builders), not a ds1_/ds2_ translator task.
- check-followups: fail - The new task `stage-a-seed-share-check.md` says it covers "The parent's done-when items 1 and 3", so it is this task's own "Done when" moved out, not new scope.
