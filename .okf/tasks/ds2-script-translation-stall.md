---
type: task
title: 'DS2 script translation stalls after 194 scripts'
description: 'bafbuild.translate_inits over all DS2 regions writes 194 .baf files in a few minutes, then runs for over 30 minutes without writing more; find the region and the path explosion.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translation, performance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T18:30:00Z
---

# DS2 script translation stalls after 194 scripts

## Goal
A full DS2 translation (dialogs, then `bafbuild.translate_inits` over every region) finishes in a time a DS2 build can afford.

## Context
- Found in [ds2-transition-line-computed](/tasks/ds2-transition-line-computed.md): a scratch script (`region.Game(paths.DS2_DATA)`, `rgn2area.convert` per region, `driver.Ctx` with `items.converted_ids` stubbed to `{}` since DS2 has no IT1R, then `driver.translate_regions` and `bafbuild.translate_inits`) wrote the 169 dialogs in a few minutes and 194 `.baf` files, then ran past 20 and 30 minutes with no new output (killed twice). One region alone (`translate_inits(ctx, [0x34], ...)`) finishes in a few minutes.
- Path explosion shows in counts too: the partial run had `PlaySoundNotRanged("INTR14")` 17472 times.
- DS2 has no build yet ([ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md)).

## Approach
Translate regions one at a time with a timer to find the slow one, then find its chunk and the forks that multiply (`RAND_FORK`, SEARCH splits, assumed-true conditions); cap or merge them as DS1 does.

## Done when
Every DS2 region's scripts translate, and the slow one is fixed or explained here.
