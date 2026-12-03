---
type: task
title: 'DS2 script translation stalls after 194 scripts'
description: 'bafbuild.translate_inits over all DS2 regions writes 194 .baf files in a few minutes, then runs for over 30 minutes without writing more; find the region and the path explosion.'
status: draft
task_state: done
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

**Result (2026-12-03):** done. The stall was no script path explosion but the dialogs that region 37's scripts start: DS2's GPL 256@0x38d → 245@0x511..0x680 → 256@0x38d loop branches on a runtime value each pass, so `DialogBuilder.run` nested once per pass (G2560001: 6659 levels, ~10 actions each) until RecursionError, and each level rescanned the whole action list with a regex (99% of 2 min per try; 87 such dialogs, up to 5 tries each). Now the per-action scan is cached, and nesting past `MAX_NEST` = 1000 (DS1's deepest is 467) raises `TooDeep`, a TooBig the driver does not retry. Full DS2 run (per-region scratch timing): dialogs 55 s (169, 4 TOO BIG), scripts ~545 s for all 19 regions (01: 390 s, 37: 67 s, the rest under 13 s each), 846 `.baf` files. DS1 dialog and script sources are byte-identical before and after (full `translate_regions` + `translate_inits` diff), so `harness.py --all` was not rerun. Follow-ups: [ds2-loop-dialogs-too-deep](/tasks/ds2-loop-dialogs-too-deep.md) (translate those 88 dialogs), [ds2-region01-dialog-cost](/tasks/ds2-region01-dialog-cost.md) (region 01's 390 s).

## Context
- Found in [ds2-transition-line-computed](/tasks/ds2-transition-line-computed.md): a scratch script (`region.Game(paths.DS2_DATA)`, `rgn2area.convert` per region, `driver.Ctx` with `items.converted_ids` stubbed to `{}` since DS2 has no IT1R, then `driver.translate_regions` and `bafbuild.translate_inits`) wrote the 169 dialogs in a few minutes and 194 `.baf` files, then ran past 20 and 30 minutes with no new output (killed twice). One region alone (`translate_inits(ctx, [0x34], ...)`) finishes in a few minutes.
- Path explosion shows in counts too: the partial run had `PlaySoundNotRanged("INTR14")` 17472 times.
- DS2 has no build yet ([ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md)).

## Approach
Translate regions one at a time with a timer to find the slow one, then find its chunk and the forks that multiply (`RAND_FORK`, SEARCH splits, assumed-true conditions); cap or merge them as DS1 does.

## Done when
Every DS2 region's scripts translate, and the slow one is fixed or explained here.
