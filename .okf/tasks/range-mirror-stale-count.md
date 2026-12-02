---
type: task
title: 'Keep RANGE mirror counts right when the party leaves the creature''s area'
description: 'A DSRG<oid>_<r> count of a multiply placed creature stays at 1 after the party leaves its area (its script stops), and readers of such creatures have no InMyArea guard.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/range-party-distance-port.md]
touches: [tools/translate/bafbuild.py, tools/translate/driver.py]
tags: [conditions, translator, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Keep RANGE mirror counts right when the party leaves the creature's area

## Goal
`GlobalGT("DSRG<oid>_<r>","GLOBAL",0)` is false whenever no copy of the creature is near the party, also after the party left the creature's area.

## Context
- See "RANGE mirrors" in [Translator internals](/translation/translator-internals.md). `bafbuild.mirror_blocks` counts copies; a copy counted when the party walks out of its area keeps LOCALS 1 / GLOBAL 1 (GemRB runs no script of an area without the party), until the party comes back.
- Objects placed once are safe: `driver.Ctx.range_mirror` adds `InMyArea` + not dead. Copies (placed more than once, CLONE/TRANSFORM templates) get only the count (e.g. DSRG283_57, read by 15 creature scripts).
- Options: reset the GLOBALs of the area's mirrored creatures in the area script on the party's arrival (and the LOCALS stay consistent since each copy re-counts), or guard with `InMyArea` of every copy's script name.

## Done when
A scenario leaves the area while near a multiply placed mirrored creature and shows its count back at 0 (or the read false) in the next area.
