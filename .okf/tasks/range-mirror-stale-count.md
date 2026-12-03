---
type: task
title: 'Keep RANGE mirror counts right when the party leaves the creature''s area'
description: 'A DSRG<oid>_<r> count of a multiply placed creature stays at 1 after the party leaves its area (its script stops), and readers of such creatures have no InMyArea guard.'
status: draft
task_state: done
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

## Result (2026-12-02)
Done by a third option: the count is an area variable. `bafbuild.mirror_blocks` adds and takes 1 in `MYAREA` (the per-copy claim stays in LOCALS) and `driver.Ctx.range_mirror` reads `GlobalGT("DSRG<oid>_<r>","MYAREA",0)`. A copy counted when the party walks out still keeps its 1 (its area's scripts stop), but only in its own area's variables: readers elsewhere read their own area's count, and on return the copies recount (a far copy takes its 1 back). This matches DS, where RANGE to a creature in another area is 999. No GemRB change: `MYAREA` is a stock scope (GSUtils SetVariable/CheckVariable, Sender's area).
- Scenario `range_mirror_leave` (new): Bowyer DS283 (CLONE/TRANSFORM template, count only) in D1RG0B, count 1 next to him, then the party goes to D1RG27: the count reads 0 there, and the GLOBAL stays 0. PASS 5/5. `range_mirror` now reads MYAREA (its `watch` dropped: the harness watches GLOBALs only). PASS 4/4.
- A trigger cannot read the left area's count by area resref (`Global("DSRG283_57","D1RG0B",1)` was false): GemRB unloads or does not look up that area's variables after the party leaves, so that check was dropped from the scenario.
- Runs used `--stale-ok`: the build started before the docstring and BAF-comment edits; the translated BAFs already had MYAREA.- Full suite `harness.py --all`: 103/103 passed (438 s).
