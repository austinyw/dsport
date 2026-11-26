---
type: task
title: 'Portraits (DS1 and DS2 sets)'
description: 'Extract DS1 and DS2 portrait art to GemRB portrait BMPs, both sets selectable, even in the DS1 game.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/, gemrb/override/*.bmp]
tags: [art, chargen]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:00:00Z
---

# Portraits (DS1 and DS2 sets)

## Goal
Result (2026-11-26): tools/portraits.py (run by build_game.py) writes 290 portraits as D1Pnnn/D2Pnnn{L 3x, M 2x, S 1x}.bmp (nnn = PORT id) and lists them in the native pictures.2da; scenario `portraits` loads D1P001 and D2P001 in all sizes and shows them (shot). Giving pregens a portrait moves to [DS1 party creation](/tasks/ds1-party-chargen.md); gender tags to [Portrait gender tags](/tasks/portrait-gender-tags.md).

User decision (2026-11-26): use DS1 and DS2 portraits for now. Going forward, every kind of art offers both DS1 and DS2 versions, even in the base DS1 game ([Port decisions](/decisions/port-decisions.md), art sets).

## Approach
- Find where each game keeps portraits (the GFF/resource readers and format notes in [RE resources](/reference/index.md)); extract to plaintext/PNG under `work/`, then compile to GemRB small/large portrait BMPs, upscaled per the art decision.
- Name the sets so a chooser can tell them apart (e.g. a DS1/DS2 prefix), and list them in a native table so chargen can offer both.
- If DS2 data is not installed, stop and mark the DS2 half `needs-user`.

## Done when
Both sets build from the installer stage; a pregen shows a DS1 portrait and a DS2 portrait in a scenario screenshot.

## Depends on
- Nothing: this task can start now.
