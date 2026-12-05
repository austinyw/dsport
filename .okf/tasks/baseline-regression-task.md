---
type: task
title: 'mainbuild: file a P1 task when a merge makes main''s baseline lose a scenario'
description: 'After a merge, when run_baseline finds a scenario failing that passed in the previous baseline, write a P1 task naming the merged slug(s).'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/mainbuild.py, tools/session.py]
tags: [workflow, testing, audit]
verify_none: workflow tooling, checked by a self-test, not a game scenario
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# mainbuild: file a P1 task when a merge makes main's baseline lose a scenario

**Opened (agent, 2026-12-04):** step 5 of [finish-suite-gate](/tasks/finish-suite-gate.md), split off so the gate itself could land first.

## Context
- `finish-suite-gate` makes `session.py finish` require a passing suite receipt, but a receipt is made in the worktree against main as it was at `start`; two merges that each pass alone can still break main together.
- `mainbuild.run_baseline` (tools/mainbuild.py) already writes `build/baseline[-ds2].json` with `failed` and `flaky` after each rebuild.

## Approach
1. Before overwriting the baseline file, keep the previous one's `failed` set and its key; after the run, `lost = failed_now - failed_before` (ignoring `flaky`).
2. `finish` records each merged slug with main's HEAD in `work/merges.log` (or mainbuild reads `git log --merges` between the two baseline keys' commits) so the task can name the slugs merged since the previous baseline.
3. For a non-empty `lost`: write `.okf/tasks/baseline-regression-<date>-<n>.md` (priority 1, `task_state: open`, the scenarios, the slugs, the report paths from `baseline.txt`), regenerate the board and commit it in main under the board lock that `finish` uses (no commit while a merge is in progress).
4. Self-test with a faked previous/now baseline pair.

## Done when
- A baseline that loses a scenario produces exactly one new P1 task naming the scenario and the merged slug(s); an unchanged or improved baseline produces none.

## Outcome (2026-12-04)
- `mainbuild.run_baseline` now also saves `passed` and main's `head` in `baseline[-ds2].json`, reads the previous file
  before overwriting it, and calls `report_regression`: `lost_scenarios` = failing now but passed before (a scenario new
  since the previous baseline, failing or flaky before, or flaky now, is not lost; an older baseline without `passed`
  counts every non-failing, non-flaky one as passed; another game's baseline is never compared).
- Slugs come from `git log --merges --first-parent prev_head..head` ("Merge branch 'task/<slug>'"), so no
  `work/merges.log` is needed; an old baseline without `head` falls back to its stamp's build commit.
- `write_regression_task` writes `.okf/tasks/baseline-regression-<date>-<n>.md` (P1, open, `verify:` the lost
  scenarios, slugs, both baselines' summaries, report paths); `commit_task` regenerates the board and commits the two
  files with a pathspec commit under `session.Lock` (the lock `finish` merges under), refusing while `MERGE_HEAD` exists.
  Errors are logged to `rebuild.log` and never fail the baseline.
- Checked: `mainbuild.py --selftest` (faked previous/now pairs: lost, unchanged, improved, new scenario, flaky, other
  game, old format; two files on the same day get -1/-2); `merged_slugs` on real main history; the generated file
  loads on the board with no `okf_tasks.check` errors; `commit_task` committed a sample task signed in the worktree
  (commit then reset).
