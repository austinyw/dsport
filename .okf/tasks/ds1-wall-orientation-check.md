---
type: task
title: 'A regression check for DS1 WALL frame orientation'
description: 'Add a small check (check_anims-style or a build step) that the known rim frame D1RG02 WALL 9 comes out flipped and D1RG03 WALL 17 stays as decoded under dsimg.wall_upright, so a later orientation change cannot quietly turn walls upside down again.'
status: draft
task_state: proposed
priority: 4
size: S
parent: ds1-canyon-edges-upside-down
depends_on: [ds1-canyon-edges-upside-down]
touches: [tools/dsimg.py]
tags: [ds1, art, areas, test]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# A regression check for DS1 WALL frame orientation

**Why:** [ds1-canyon-edges-upside-down](/tasks/ds1-canyon-edges-upside-down.md) found that DS1 WALL frames mix both row orders with no flag, and that `dsimg.wall_upright` decides per frame by foot-row width. There is no test, so the rule can regress silently (image-orientation-by-encoding changed it before).

## Do
- Once the user has confirmed the rule (the parent's questions), add a check that runs with the build or the tools checks: D1RG02 (`GPLDATA WALL 208`) flips, D1RG03 (`WALL 316`) does not, plus any frames the user names.

## Done when
The check runs in the normal tools check path and fails when `wall_upright` is reverted to a blanket rule.
