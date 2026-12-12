---
type: task
title: 'Check the Stage A seed share after a day of workers'
description: 'After stage-a-last-good-seed merges, count SEEDED lines in work/worker-logs against tasks that change no Stage A input, and look for false fails from an older seeded Stage A.'
status: draft
task_state: proposed
parent: stage-a-last-good-seed
priority: 3
size: S
depends_on: []
touches: [.okf/tasks/stage-a-last-good-seed.md, .okf/project/pitfalls.md]
tags: [build, workers]
verify_none: 'measurement and docs only: no build input, scenario or run tool'
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Stage A seed share after a day of workers

## Approach
1. After a day of workers on the merged change, count `SEEDED work/` lines vs "not copied"/"the first build is ... ab" notes in main's `work/worker-logs` (before: 70 of 351 seeded, 2026-12-10..12), and the share of those sessions' tasks that change a Stage A input (`buildstamp.build_modules`).
2. Confirm at least one session seeded while main's rebuild held `.build.lock` and its first build was `b` (its start output and `build/build.log`).
3. Grep gate failures in worktrees with a `fork` in their SEEDED line for fails that pass on main's next baseline (a false fail from an older seeded Stage A); add a pitfall if any.

## Justification
The parent's done-when items 1 and 3 can only be measured on live worker sessions after its merge; this is the check that the build-pool savings are real.

## Done when
- Seeded share and Stage-A-changing share reported with counts; any stale-Stage-A false fail recorded in pitfalls.md.
