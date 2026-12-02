---
type: task
title: 'DS2 region entry speech'
description: 'Extract Dregoth''s INTRn.VOC transition lines from the DS2 CD image, convert to WAV and play the destination region''s line on entry.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/music-and-sound.md]
touches: [tools/cdimage_intr.py, tools/translate/actions.py]
tags: [audio, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T20:00:00Z
---

# DS2 region entry speech

## Goal
Entering a DS2 region plays Dregoth's transition line for it, as the original does during its loading screen, but without blocking play (the user finds the original's wait tedious). A new game's first area plays INTR49.

**Result (2026-12-02):** the line is chosen by the scripts, not by the region: DS2 `REQUEST 39, who, ?, n` stores INTRn right before a `TELEPORT`, and the region change plays it (disassembly in [Area transition screens](/engine/area-transition-screens.md)). The translator maps a literal n (26 of 36 sites) to `PlaySoundNotRanged("INTRn")`, and `tools/cdimage_intr.py` has `extract_intr(img, out)` (checked: all 43 lines from the GOG image). No DS2 build exists yet, so the scenario check moved to [ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md). Computed lines: [ds2-transition-line-computed](/tasks/ds2-transition-line-computed.md).

## Context
- [Area transition screens](/engine/area-transition-screens.md): the lines are `INTR1.VOC`–`INTR41.VOC` on the GOG CD image `game.gog` (confirmed by ear 2026-12-01; not the SPCH files). `tools/cdimage_intr.py` (a first cut) extracts them from the ISO 9660 data track. A GemRB load is far shorter, so the line plays on area entry, not on the load screen.
- Unknown: which INTR id each region change plays. Find it in the presentation orchestrator (`FUN_7000_ca93(region)` and the speech service, which plays `INTRn.VOC` for ids under 50) rather than guessing from the numbers; 41 lines for fewer regions suggests per-transition (from/to) or story-stage lines.
- [Music and sound](/tasks/music-and-sound.md) does the general VOC conversion (`tools/voc.py` already turns VOC into WAV).

## Approach
Map INTR ids to region changes from the disassembly. Fold `cdimage_intr.py` into Stage A (input: the user's `game.gog`), convert to WAV, and have the area's entry script (or the area-change hook) play the line once per entry, over the game (not blocking).

## Done when
A DS2 scenario that enters a region with a line logs the sound starting (GemRB.log) and the game carries on.

## Depends on
- [Music and sound](/tasks/music-and-sound.md)
- The DS2 port as a whole: DS1 comes first ([Port decisions](/decisions/port-decisions.md)).
