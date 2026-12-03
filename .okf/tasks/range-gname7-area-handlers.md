---
type: task
title: 'Translate RANGE(gname[5|6], gname[7]) in area-owned handlers'
description: 'RANGE(gname[5], gname[7]) (42 TODO lines) and RANGE(gname[6], gname[7]) (16) in DS1 BAFs still raise "RANGE between objects the owner is not one of".'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Translate RANGE(gname[5|6], gname[7]) in area-owned handlers

## Goal
Find what `gname[7]` resolves to in these handlers (the handler's object? the trigger's other object?) and give `core.range_formula` a translation for each case, or record why none exists in GemRB 0.9.5.

## Context
- Left over from [range-owner-self-name](/tasks/range-owner-self-name.md) (2026-12-02 count after build): `grep -rh "RANGE between" work/ds1/src/baf | grep -o "RANGE([^;]*" | sort | uniq -c | sort -rn`.
- `gname[6]`/`gname[7]` map from `env['_owner']` (bafbuild `InitBuilder`, `env0['_owner']`); area hosts have no position, so a distance needs a mirror ([range-party-distance](/tasks/range-party-distance.md)) or a click-arrival assumption (`_click_owner`, as in `nextto_formula`).
- Name/name pairs belong to [range-creature-pair](/tasks/range-creature-pair.md).

## Done when
The `gname[7]` lines in that count are 0 (or each remaining kind is documented as untranslatable) after a build, and all scenarios pass.
