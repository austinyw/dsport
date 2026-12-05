---
type: task
title: 'harness combat expects can match an exact attack result'
description: 'A combat expect "result": "Hit" also matches "Critical Hit", so bout_pacing cannot cap a non-critical rampager hit at 12 (2d6).'
status: draft
task_state: proposed
parent: bout-pacing-seeded
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, tests/scenarios/bout_pacing.json, .okf/testing/scenario-format.md]
tags: [testing, harness, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T03:30:00Z
---

# harness combat expects can match an exact attack result

**Opened (agent, 2026-12-05):** from [bout-pacing-seeded](/tasks/bout-pacing-seeded.md).

## Context
- `eval_combat_expect` in `tools/harness.py` matches `result` by substring, so `"Hit"` also matches `Critical Hit` and `"Miss"` matches `Critical Miss`. bout_pacing therefore caps rampager hits at 24 (a critical 2d6 x2) and cannot say "no plain hit above 12", which is the tighter check on an enemy damage multiplier (difficulty DMG row: +25 % Hard gives 13-15 on 2d6 >= 11).
- The game log's results are `Hit`, `Critical Hit`, `Missed`, `Critical Miss`.

## Approach
- Add an option (for example `"result_exact": true`, or a list item prefixed with `=`) that compares the whole result case-insensitively; document it in `.okf/testing/scenario-format.md`.
- In bout_pacing, add `{"attacker": "Rampager", "result_exact": true, "result": "Hit", "min_damage": 13, "min_count": 0, "max_count": 0}`.

## Done when
`harness.py bout_pacing` passes with the new expect, and an `--all` run stays green.
