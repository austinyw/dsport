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
2. Grep gate failures in worktrees with a `fork` in their SEEDED line for fails that pass on main's next baseline (a false fail from an older seeded Stage A, the risk the parent accepted in its approach step 4); add a pitfall if any, and propose tightening `buildstamp.stale()` if they are frequent.

## Justification
The parent proved the mechanism on one run before its merge (seed under a held `.build.lock`, first build `b`); whether it pays off across real workers, and whether seeding an older Stage A causes false gate fails, shows only in a day of worker logs after the merge. The false-fail check is new scope: the parent does not cover it.

## Done when
- Seeded share and Stage-A-changing share reported with counts (the parent's post-merge measurement); any stale-Stage-A false fail recorded in pitfalls.md.
