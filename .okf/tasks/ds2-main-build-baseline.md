---
type: task
title: 'Main builds DS2 and its baseline runs the DS2 scenarios'
description: 'Main has no build/ds2 and the baseline is harness.py --all for DS1 only, so the DS2 scenarios never run after a merge.'
status: draft
task_state: done
priority: 1
size: M
depends_on: []
touches: [tools/mainbuild.py, tools/session.py, tools/build_ds2.py]
tags: [workflow, ds2, testing, audit]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T05:50:00Z
---

# Main builds DS2 and its baseline runs the DS2 scenarios

**Opened (agent, 2026-12-04):** from [audit-2026-12-04](/tasks/audit-2026-12-04.md).

## Context
- 2026-12-04: `build/` in main holds only DS1; `mainbuild.run_baseline` runs `harness.py --all` (130 DS1 scenarios). The 17 `"game": "ds2"` scenarios only ever ran in worktrees, often on a one-region build (`build_ds2.py a 44`), which is how `ds2_death_give` was merged with an expect that fails on the full build ([ds2-death-give-handler-id](/tasks/ds2-death-give-handler-id.md)).

## Approach
- mainbuild: when the DS2 data is present, build DS2 in full (`build_ds2.py ab`, all regions) after DS1 when its inputs changed (`buildstamp.py --ds2`), then run `harness.py --all --ds2`; store both results in `baseline.json` (one entry per game) and print both in `session.py start` and `status`.
- `session.py start` seeds a worktree's `work/ds2/src` from main like DS1's, so a DS2 task tests on the full build by default; a partial-region build is for iteration only and its receipt does not count ([finish-suite-gate](/tasks/finish-suite-gate.md)).
- File one task per DS2 scenario that fails on the first full baseline.

## Done when
`session.py status` shows a DS2 baseline line with counts, made from a full-region build, and a task exists for every DS2 scenario failing in it.

## Outcome (2026-12-04)
- `mainbuild.py` builds DS2 in full and runs `harness.py --all --ds2` into a separate `baseline-ds2.json` (deviation: not one `baseline.json` with an entry per game, so DS1's file format stays); `session.py start` / `status` print `BASELINE DS2` / `baseline DS2:`; `work/ds2/src` is seeded into worktrees.
- Fixed on the way: the full DS2 build crashed in the translator's pool workers (`KeyError: 'IT1R'`, DS2 item types fell back to GPLDATA's). A baseline run without a `passed in` line is now recorded as `incomplete (killed?)`.
- First full baselines (worktree build): DS1 131/131; DS2 14/17. Failing: `ds2_allegiance` ([ds2-allegiance-full-build](/tasks/ds2-allegiance-full-build.md)), `ds2_death_give` ([ds2-death-give-handler-id](/tasks/ds2-death-give-handler-id.md)), `ds2_journal_end` ([ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md)).
