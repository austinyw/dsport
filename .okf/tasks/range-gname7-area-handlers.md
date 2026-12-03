---
type: task
title: 'Translate RANGE(gname[5|6], gname[7]) in area-owned handlers'
description: 'RANGE(gname[5], gname[7]) (42 TODO lines) and RANGE(gname[6], gname[7]) (16) in DS1 BAFs still raise "RANGE between objects the owner is not one of".'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Translate RANGE(gname[5|6], gname[7]) in area-owned handlers

## Goal
Find what `gname[7]` resolves to in these handlers (the handler's object? the trigger's other object?) and give `core.range_formula` a translation for each case, or record why none exists in GemRB 0.9.5.

**Result (2026-12-03):** in LOOK/USE handlers of non-actor info points gname[7] is the clicked object and gname[5]/[6] the PC who clicked, who walked up first, so `range_formula` folds these RANGEs to a constant (distance 0-1 DS cell; `_click_gname7`), also inside the script dialogs those handlers start (S1379FC7 no longer says "too far away to press the button"). BAF lines with these pairs: 78 → 27 (main's build vs this branch). The rest are actor-hosted (door ATTACK GPL 138, 12) and USEWITH handlers (GPL 149 / 124, 15), where gname[7] is not known to be the clicked object: GPL 149 says "too far away" when RANGE < 4. Filed as [range-gname6-actor-handlers](/tasks/range-gname6-actor-handlers.md). Scenario `range_click_owner` (the D1RG03 well's LOOK handler now asks to climb down).

## Context
- Left over from [range-owner-self-name](/tasks/range-owner-self-name.md) (2026-12-02 count after build): `grep -rh "RANGE between" work/ds1/src/baf | grep -o "RANGE([^;]*" | sort | uniq -c | sort -rn`.
- `gname[6]`/`gname[7]` map from `env['_owner']` (bafbuild `InitBuilder`, `env0['_owner']`); area hosts have no position, so a distance needs a mirror ([range-party-distance](/tasks/range-party-distance.md)) or a click-arrival assumption (`_click_owner`, as in `nextto_formula`).
- Name/name pairs belong to [range-creature-pair](/tasks/range-creature-pair.md).

## Done when
The `gname[7]` lines in that count are 0 (or each remaining kind is documented as untranslatable) after a build, and all scenarios pass.
