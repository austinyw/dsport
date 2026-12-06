---
type: task
title: 'DS2 new game: where Thy''rokh''s 47 HP and the 5,000 gold come from'
description: 'Find in DS2 DSUN.EXE or the start GPL where a new game takes Thy''rokh''s current HP 47 (record stores 72) and the party gold 5,000, and replace the capture constants with that source.'
status: draft
task_state: proposed
parent: ds2-default-party-start-state
priority: 7
size: S
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/build_game.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 new game: where Thy'rokh's 47 HP and the 5,000 gold come from

**Opened (agent, 2026-12-06):** follow-up of [ds2-default-party-start-state](/tasks/ds2-default-party-start-state.md), which set both from the captures ([DS2 captures](/reference/ds2-captures.md) "Default party"): `parties_ds2.txt` `hp_now: 47` and `build_game.DS2_START_GOLD = 5000`.

## What was checked
- CHARSAVE.GFF CHAR 42 (Thy'rokh): the 66-byte record +8 = 72 and the combat block +0 = 72; no byte 47 (0x2F) in either. Record +10 is 84 (Ar'Anda 102, Terrannus 50, Gerakis 123): meaning not known, not 47.
- 5,000 (0x1388): the only hit in CHARSAVE.GFF is inside CHAR 52 (an NPC); none in DARKRUN.GFF / DARKSAVE.GFF. DSUN.EXE has `88 13 00 00` at file 0x1BA43, 0x4CF2F and 0x81305 (not looked at).

## Do
- Look at the DSUN.EXE new-game path (the three 0x1388 sites) and the start region's GPL for a gold set and an HP change on Thy'rokh (or on thri-kreen / druids).
- If a rule is found, apply it instead of the constants; if the source is a script, translate it.

## Done when
The source of both values is written down (here and in the data-formats page), and the port takes them from it or keeps the constants with that reason.
